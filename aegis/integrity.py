"""Compare installed educational content with the exact bundled editions, offline."""
from contextlib import closing
import json
import sqlite3
from uuid import uuid4

from . import cards, lookup


def load_all(paths, progress=None):
    # In installed layouts the reference files are covered by the local manifest.
    packages = {}
    manifests = {}
    for path in paths:
        try:
            base = path.parent.parent.parent
            expected = None
            if (base / "aegis.py").is_file() and (base / "aegis/__init__.py").is_file():
                if base not in manifests:
                    manifests[base] = json.loads((base / "manifest.json").read_text(encoding="utf-8"))["files"]
                expected = manifests[base][path.relative_to(base).as_posix()]
                if not isinstance(expected, str) or not expected:
                    raise ValueError("Hash ausente.")
            packages[path] = cards.load(path, expected)
        except (OSError, KeyError, ValueError, TypeError, RecursionError) as error:
            raise ValueError(f"Reinstale o pacote AEGIS — {path.name} ({error})") from error
        if progress:
            progress(len(packages))
    return packages


def projection(db, key):
    for table, field, order in (("documents", "id", "id"), ("cards", "id", "id"),
                                ("sections", "card", "position"), ("sources", "card", "id"),
                                ("citations", "card", "section,source")):
        columns = "id,title,category,source,reviewed,body" if table == "documents" else "*"
        rows = db.execute(f"SELECT {columns} FROM {table} WHERE {field}=? ORDER BY {order}", (key,))
        yield [tuple(row) for row in rows]


def audit(db, bundles):
    """A missing package is normal before first launch. A missing section is not."""
    report = dict(verified=[], pending=[], external=[], damaged=[], conflicts=[])
    installed = lookup.exists(db, "packages")
    with closing(sqlite3.connect(":memory:")) as expected:
        expected.row_factory = sqlite3.Row
        expected.execute("""CREATE TABLE documents (id TEXT PRIMARY KEY, title TEXT, category TEXT,
                            source TEXT, reviewed TEXT, body TEXT)""")
        cards.migrate(expected)
        for pack in bundles:
            name = pack["package"]
            current = db.execute("SELECT version,digest FROM packages WHERE id=?", (name,)).fetchone() if installed else None
            if current and (type(current["version"]) is not int or current["version"] < 1):
                report["conflicts"].append(name)
                continue
            if not current or current["version"] < pack["version"]:
                report["pending"].append(name)
                continue
            if current["version"] > pack["version"]:
                report["external"].append(name)
                continue
            if current["digest"] != cards.digest(pack):
                report["conflicts"].append(name)
                continue
            ids = {c["id"] for c in pack["cards"]}
            owned = {r[0] for r in db.execute("SELECT id FROM cards WHERE package=?", (name,))}
            if owned - ids:
                report["conflicts"].append(name)
                continue
            # Reuse SQLite pages. Only one reference package needs to reside in RAM.
            expected.execute("SAVEPOINT reference_pack")
            cards.store(expected, pack)
            before = len(report["damaged"])
            for card in pack["cards"]:
                key = card["id"]
                if key not in owned and db.execute("SELECT 1 FROM documents WHERE id=?", (key,)).fetchone():
                    report["conflicts"].append(name)
                    break
                if any(left != right for left, right in zip(projection(db, key), projection(expected, key))):
                    report["damaged"].append(key)
            expected.execute("ROLLBACK TO reference_pack")
            expected.execute("RELEASE reference_pack")
            if name not in report["conflicts"] and before == len(report["damaged"]):
                report["verified"].append(name)
    report["foreign_key_error"] = db.execute("PRAGMA foreign_key_check").fetchone() is not None
    return report


def require_valid(report):
    if report["conflicts"]:
        raise ValueError("Pacote divergente. Preserve a cópia local e confira a origem de " +
                         ", ".join(report["conflicts"]))
    if report["damaged"]:
        raise ValueError("Ficha incompleta ou alterada — " + ", ".join(report["damaged"]) +
                         ". Use --recovery, opção 3.")
    if report["foreign_key_error"]:
        raise ValueError("Vínculo ausente no acervo. Use --restore com um backup íntegro.")


def repair(path, bundles, confirm):
    """Repair only the damaged rows of matching revisions. Keep a pre-repair copy."""
    from . import library
    bundles = tuple(bundles)
    with library.exclusive(path.with_suffix(".lock")), closing(library.connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        report = audit(db, bundles)
        if report["conflicts"] or not report["damaged"]:
            require_valid(report)
            return None
        damaged = report["damaged"]
        if not confirm(damaged):
            return None
        previous = path.with_name(path.name + ".antes-do-reparo-" + uuid4().hex)
        # The preservation copy can contain the very defect being repaired.
        library.snapshot(path, previous, structural_only=True)
        lookup.ensure_markers(db)
        for pack in bundles:
            for card in pack["cards"]:
                if card["id"] in damaged:
                    cards.save_card(db, card, pack["package"])
        lookup.refresh(db)
        require_valid(audit(db, bundles))
        return previous
