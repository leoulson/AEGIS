"""Headless acceptance test for the installed AEGIS inside a disposable VM."""
import os
from pathlib import Path
import platform
import pwd
import signal
import sqlite3
import subprocess
from time import monotonic
import sys
from tempfile import TemporaryDirectory


def report(message):
    print("AEGIS-PROBE", message, flush=True)


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def guest(version):
    uname = platform.uname()
    report(f"kernel={uname.release} machine={uname.machine}")
    # MemTotal excludes RAM reserved by the guest kernel and video hardware.
    rows = Path("/proc/meminfo").read_text().splitlines()
    kib = int(next(row for row in rows if row.startswith("MemTotal:")).split()[1])
    report(f"guest_MemTotal_KiB={kib}")
    model = Path("/proc/device-tree/model").read_bytes().rstrip(b"\0").decode("ascii", "replace")
    report(f"guest_dt={model}")
    check(uname.system == "Linux" and uname.machine == "armv6l", "expected Linux ARMv6")
    check(150 * 1024 <= kib <= 512 * 1024, "unexpected guest memory")
    check(pwd.getpwuid(os.geteuid()).pw_name == "aegis", "expected aegis user")
    check(Path.home() == Path("/home/aegis"), "unexpected home directory")
    image = Path("/etc/aegis/image-version").read_text().strip()
    report(f"image={image}")
    check(image == version, "image version mismatch")


def installed(version):
    root = Path.home() / ".local/share/aegis-prototipo"
    check(root.resolve() == root and (root / "aegis.py").is_file(), "missing installation")
    sys.path.insert(0, str(root))
    import aegis
    check(Path(aegis.__file__).resolve() == root / "aegis/__init__.py", "wrong import path")
    check(aegis.__version__ == version, "application version mismatch")
    from aegis import library, readiness, study
    for source in (library.DEMO, *library.BUNDLED):
        check(source.resolve().is_relative_to(root), "external content source")
    report(f"app={version} path={root}")
    return library, readiness, study


def exercise(library, study, expected):
    with TemporaryDirectory(prefix="aegis-probe-") as tmp:
        db = Path(tmp) / "catalog.sqlite3"
        count = library.prepare(db, bundled=library.BUNDLED)
        report(f"documents={count}")
        check(count == expected and library.inspect_db(db) == expected, "catalog mismatch")
        key = "pediatria.bronquiolite"
        started = monotonic()
        matches = library.search(db, "bronquiolite apneia")
        check(matches and matches[0]["id"] == key, "unexpected search result")
        searched = monotonic()
        check(library.read(db, key, view="text")["body"], "empty document")
        report(f"sqlite_search_ms={1000*(searched-started):.1f} sqlite_read_ms={1000*(monotonic()-searched):.1f}")
        library.favorite(db, key, True)
        deck = study.read(db, "cards")
        check(len(deck) == expected - 3, "flashcard count mismatch")
        card = next(row for row in deck if row["id"] == key)
        check(card["question"] and card["answer"] and not card["grade"], "invalid flashcard")
        report(f"flashcards={len(deck)} offline_search=OK")
        result = study.change(db, dict(action="grade", id=key, digest=card["digest"], grade="known"))
        check(result["ok"] and result["interval"] == 3 * 86400, "wrong review interval")
        del deck
        # All calls close their SQLite handles. Re-run startup on the same temporary file.
        library.prepare(db, bundled=library.BUNDLED)
        check(library.read(db, key, view="text")["saved"], "favorite lost")
        restored = next(row for row in study.read(db, "cards") if row["id"] == key)
        check(restored["grade"] == "known", "grade lost")
        stats = study.read(db, "reviews")
        check(sum(g["correct"] for g in stats["categories"]) == 1, "review count mismatch")
        report("reopened=OK favorite=OK grade=OK")
        if expected in (103, 123, 153):
            from aegis import clinical, practice, notebook
            tools, questions, areas = {153: (18, 200, 30), 123: (12, 100, 24), 103: (8, 50, 20)}[expected]
            check(len(clinical.tools()) == tools, "tools missing")
            check("22,22" in clinical.calculate("imc", dict(age="30", weight="72", height="180")), "IMC")
            bank = practice.overview(db)
            check(bank["total"] == questions and len(bank["areas"]) == areas, "question bank")
            test = practice.start(db, limit=1)
            check(practice.finish(db, test["session"], [None], 7)["score"] == 0, "empty answer")
            notebook.save(db, key, "Exercício", "Revisar", 7)
            snapshot = Path(tmp) / "backup.sqlite3"
            library.snapshot(db, snapshot)
            check(notebook.read(snapshot)["goal"] == 7, "study goal lost")
            check(len(practice.overview(snapshot)["errors"]) == 1, "mistake history lost")
            report(f"questions={questions} areas={areas} calculators={tools} IMC=OK exam=OK notebook=OK backup=OK")
            if expected >= 123:
                interrupted_transaction(db, library, key)


def interrupted_transaction(db, library, key):
    # The child dies in a private database with dirty pages and an open journal.
    code = """
import os, signal, sqlite3, sys
connection = sqlite3.connect(sys.argv[1])
connection.execute("PRAGMA cache_size=4")
connection.execute("BEGIN IMMEDIATE")
connection.execute("DELETE FROM favorites")
connection.execute("CREATE TABLE incomplete (contents BLOB)")
connection.execute("INSERT INTO incomplete VALUES (zeroblob(131072))")
os.kill(os.getpid(), signal.SIGKILL)
"""
    child = subprocess.run([sys.executable, "-I", "-c", code, db], timeout=50)
    check(child.returncode == -signal.SIGKILL, "transaction interruption failed")
    with sqlite3.connect(db) as connection:
        check(connection.execute("PRAGMA integrity_check").fetchone() == ("ok",), "invalid recovery")
        check(not connection.execute("SELECT 1 FROM sqlite_master WHERE name='incomplete'").fetchone(),
              "partial schema after interruption")
    connection.close()
    check(library.read(db, key, view="text")["saved"], "favorite lost after interruption")
    report("sqlite_interruption=OK")


def main():
    version, total = sys.argv[1:3]
    check((version, total) in {("0.4.7", "83"), ("0.4.8", "103"), ("0.4.9", "123"), ("0.5.0-alpha", "153")}, "unknown image profile")
    guest(version)
    library, readiness, study = installed(version)
    hardware = readiness.hardware()
    report(f"bits={hardware['bits_python']}")
    check(hardware["pi1_b_plus"] and hardware["bits_python"] == 32, "unexpected DT or ABI")
    if sys.argv[3:] == ["after-cut"]:
        from aegis import practice
        check(library.inspect_db(library.DB_DEFAULT) == int(total), "catalog after interruption")
        history = practice.overview(library.DB_DEFAULT)["history"]
        check(history and history[0]["total"] == 5, "interactive result lost")
        report("POWER-CYCLE PASS")
        return
    exercise(library, study, int(total))
    report("PASS")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        report(f"FAIL {type(error).__name__} {error}")
        raise
