"""Local reading history, home preferences and case-based flashcards."""
from contextlib import closing
import json
from uuid import uuid4

from . import library

ACTIONS = ("cards", "history", "calculator", "saved", "search", "updates", "wifi")
DEFAULTS = dict(font=100, shortcuts=["cards", "history", "calculator"], remember=True)


def migrate(db):
    db.execute("CREATE TABLE IF NOT EXISTS study_settings (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("""CREATE TABLE IF NOT EXISTS recent_reads (
        seq INTEGER PRIMARY KEY, doc TEXT UNIQUE NOT NULL, opened TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS study_progress (
        doc TEXT PRIMARY KEY, digest TEXT NOT NULL, grade TEXT NOT NULL)""")


def valid(p):
    return (isinstance(p, dict) and p.keys() in (DEFAULTS.keys(), set(DEFAULTS) | {"contrast"})
            and type(p.get("contrast", False)) is bool
            and type(p["font"]) is int and p["font"] in (100, 115, 130, 150)
            and type(p["remember"]) is bool and isinstance(p["shortcuts"], list)
            and len(p["shortcuts"]) == 3 and all(x in ACTIONS for x in p["shortcuts"])
            and len(set(p["shortcuts"])) == 3)


def settings(db):
    row = db.execute("SELECT data FROM study_settings WHERE id=1").fetchone()
    if row:
        try:
            data = json.loads(row[0])
            if valid(data):
                return data
        except (ValueError, RecursionError):
            pass
    return DEFAULTS


def read(path, page):
    with closing(library.connect(path)) as db:
        if page == "settings":
            return settings(db)
        if page == "history":
            rows = db.execute("""SELECT d.id,d.title,d.category,r.opened,
                f.id IS NOT NULL AS saved FROM recent_reads r JOIN documents d ON d.id=r.doc
                LEFT JOIN favorites f ON f.id=d.id ORDER BY r.seq DESC LIMIT 20""")
        elif page == "cards":
            rows = db.execute("""SELECT c.id,d.title,d.category,c.digest,c.status,
                q.body AS question,a.body AS answer,p.grade,f.id IS NOT NULL AS saved
                FROM cards c JOIN documents d ON d.id=c.id
                JOIN sections q ON q.card=c.id AND q.id='caso'
                JOIN sections a ON a.card=c.id AND a.id='resposta'
                LEFT JOIN study_progress p ON p.doc=c.id AND p.digest=c.digest
                LEFT JOIN favorites f ON f.id=c.id
                ORDER BY d.category,d.title""")
        else:
            raise ValueError("Página desconhecida.")
        return [dict(r) for r in rows]


def change(path, body):
    action = body.get("action")
    if action == "backup" and len(body) == 1:
        target = path.with_name("backup-" + uuid4().hex + ".sqlite3")
        with library.exclusive(path.with_suffix(".lock")):
            library.snapshot(path, target)
        return {"file": str(target)}
    with closing(library.connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if action == "settings" and set(body) == {"action", "value"} and valid(body["value"]):
            db.execute("INSERT OR REPLACE INTO study_settings VALUES (1,?)", (json.dumps(body["value"]),))
        elif action == "clear" and len(body) == 1:
            db.execute("DELETE FROM recent_reads")
        elif action == "open" and set(body) == {"action", "id"} and isinstance(body["id"], str):
            if settings(db)["remember"]:
                db.execute("""INSERT OR REPLACE INTO recent_reads(doc,opened)
                    SELECT id,strftime('%Y-%m-%dT%H:%M:%fZ','now') FROM documents WHERE id=?""",
                           (body["id"],))
                db.execute("DELETE FROM recent_reads WHERE seq NOT IN (SELECT seq FROM recent_reads ORDER BY seq DESC LIMIT 20)")
        elif (action == "grade" and set(body) == {"action", "id", "digest", "grade"}
              and body["grade"] in ("again", "known")
              and isinstance(body["id"], str) and isinstance(body["digest"], str)):
            saved = db.execute("""INSERT OR REPLACE INTO study_progress(doc,digest,grade)
                SELECT id,digest,? FROM cards WHERE id=? AND digest=?""",
                               (body["grade"], body["id"], body["digest"]))
            if not saved.rowcount:
                raise ValueError("Ficha alterada. Reabra os flashcards.")
        else:
            raise ValueError("Opção inválida.")
    return {"ok": True}
