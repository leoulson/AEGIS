"""Shared SQLite catalog for the CLI and the local launcher."""
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import warnings
from uuid import uuid4
from . import cards, lookup, integrity

DB_DEFAULT = Path.home() / ".local/share/aegis/library.sqlite3"
DEMO = Path(__file__).resolve().parents[1] / "content/demo.json"
DENGUE = DEMO.parent / "infectologia" / "dengue.json"
INFECTOLOGIA = DENGUE.with_name("infectologia.json")
CARDIOLOGIA = DEMO.parent / "cardiologia" / "cardiologia.json"
PNEUMOLOGIA = DEMO.parent / "pneumologia" / "pneumologia.json"
ENDOCRINOLOGIA = DEMO.parent / "endocrinologia" / "endocrinologia.json"
NEUROLOGIA = DEMO.parent / "neurologia" / "neurologia.json"
GASTRO = DEMO.parent / "gastroenterologia" / "gastroenterologia.json"
NEFRO = DEMO.parent / "nefrologia" / "nefrologia.json"
HEMATO = DEMO.parent / "hematologia" / "hematologia.json"
BUNDLED = (DENGUE, INFECTOLOGIA, CARDIOLOGIA, PNEUMOLOGIA, ENDOCRINOLOGIA, NEUROLOGIA, GASTRO, NEFRO, HEMATO) + tuple(
    DEMO.parent / area / (area + ".json")
    for area in ("reumatologia", "dermatologia", "pediatria", "psiquiatria"))
FIELDS = ("id", "title", "category", "source", "reviewed", "body")


@contextmanager
def exclusive(path):
    """Coordinate replacement of files on Linux with other AEGIS processes."""
    import fcntl
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("AEGIS em uso. Feche a instância aberta e tente novamente.") from None
        yield


def connect(path, mode="ro"):
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=" + mode, uri=True)
    connection.execute("PRAGMA foreign_keys=ON")
    connection.row_factory = sqlite3.Row
    return connection


def initialize(database, source=DEMO):
    path = Path(database)
    docs = json.loads(Path(source).read_text(encoding="utf-8"))
    if not isinstance(docs, list) or not docs:
        raise ValueError("Catálogo vazio ou inválido.")
    seen = set()
    for doc in docs:
        if not isinstance(doc, dict) or any(
            not isinstance(doc.get(k), str) or not doc[k].strip() for k in FIELDS
        ):
            raise ValueError("Cada documento precisa de " + ", ".join(FIELDS))
        if doc["id"] in seen:
            raise ValueError("Identificador duplicado no catálogo.")
        seen.add(doc["id"])
    return write(path, docs=docs)


def write(path, *, docs=None, package=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path, "rwc")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
            source TEXT NOT NULL, reviewed TEXT NOT NULL, body TEXT NOT NULL)""")
        cards.migrate(db)
        lookup.ensure_markers(db)
        db.execute("CREATE TABLE IF NOT EXISTS favorites (id TEXT PRIMARY KEY)")
        if package is not None:
            changed = cards.store(db, package)
            lookup.refresh(db)
            return changed
        if any(db.execute("SELECT 1 FROM cards WHERE id=?", (doc["id"],)).fetchone() for doc in docs):
            raise ValueError("Use o importador de fichas para atualizar documentos estruturados.")
        db.executemany("""INSERT INTO documents (id,title,category,source,reviewed,body)
            VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
            title=excluded.title, category=excluded.category, source=excluded.source,
            reviewed=excluded.reviewed, body=excluded.body""",
            [tuple(doc[k] for k in FIELDS) for doc in docs])
        lookup.refresh(db)
    return len(docs)


def inspect_db(path, *, packages=None, report=None, structural_only=False):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Falha de integridade do banco.")
        db.execute("SELECT id,title,category,source,reviewed,body FROM documents LIMIT 0")
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='favorites'").fetchone():
            db.execute("SELECT id FROM favorites LIMIT 0")
        if not structural_only:
            if packages is None:
                packages = integrity.load_all(BUNDLED)
            result = integrity.audit(db, packages.values())
            if report is not None:
                report.update(result)
            integrity.require_valid(result)
        return db.execute("SELECT count(*) FROM documents").fetchone()[0]


def prepare(path, *, bundled=(), validated=None):
    if not path.exists():
        initialize(path)
    if validated is None:
        validated = integrity.load_all(bundled)
        inspect_db(path, packages=validated)
    with closing(connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS favorites (id TEXT PRIMARY KEY)")
        cards.migrate(db)
        lookup.ensure_markers(db)
        from . import study
        study.migrate(db)
        for source in bundled:
            package = validated[source]
            # A separate import may already have installed a newer editorial revision.
            current = db.execute("SELECT version FROM packages WHERE id=?",
                                 (package["package"],)).fetchone()
            if current and current["version"] >= package["version"]:
                continue
            try:
                # A legacy document or another package may already own a card ID.
                db.execute("SAVEPOINT bundled_content")
                cards.store(db, package)
            except ValueError as error:
                db.execute("ROLLBACK TO bundled_content")
                warnings.warn(f"Pacote {package['package']} ignorado: {error}", RuntimeWarning)
            finally:
                db.execute("RELEASE bundled_content")
        lookup.refresh(db)
        return db.execute("SELECT count(*) FROM documents").fetchone()[0]


def search(database, query):
    with closing(connect(database)) as db:
        db.execute("BEGIN")
        return lookup.find(db, query, 50)


def read(database, document_id):
    with closing(connect(database)) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        if lookup.exists(db, "favorites"):
            result["saved"] = bool(db.execute("SELECT 1 FROM favorites WHERE id=?", (document_id,)).fetchone())
        if lookup.exists(db, "cards"):
            card = cards.details(db, document_id)
            if card:
                result["card"] = card
        return result


def favorite(path, identifier, saved):
    if not isinstance(identifier, str) or type(saved) is not bool:
        raise ValueError("Favorito inválido.")
    with closing(connect(path, "rw")) as db, db:
        if not db.execute("SELECT 1 FROM documents WHERE id=?", (identifier,)).fetchone():
            raise ValueError("Documento ausente.")
        if saved:
            db.execute("INSERT OR IGNORE INTO favorites VALUES (?)", (identifier,))
        else:
            db.execute("DELETE FROM favorites WHERE id=?", (identifier,))


def snapshot(source, destination, *, structural_only=False):
    """Publish a verified SQLite snapshot, including committed WAL pages."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        temporary = Path(folder) / "snapshot.db"
        with closing(connect(source)) as original, closing(connect(temporary, "rwc")) as copy:
            original.backup(copy)
            copy.execute("PRAGMA journal_mode=DELETE")
        inspect_db(temporary, structural_only=structural_only)
        temporary.chmod(0o600)
        os.replace(temporary, destination)


def restore(database, source):
    if source.resolve() == database.resolve():
        raise ValueError("Selecione outro arquivo como backup.")
    if any(Path(str(database) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise RuntimeError("Banco com diário ativo. Feche os clientes e verifique o diário antes de restaurar.")
    inspect_db(source)
    previous = None
    if database.exists():
        previous = database.with_name(database.name + ".anterior-" + uuid4().hex)
        shutil.copy2(database, previous)
    snapshot(source, database)
    return previous
