"""Local reading history, home preferences and case-based flashcards."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
import warnings
from uuid import uuid4

from . import library, reviews

ACTIONS = ("cards", "history", "calculator", "saved", "search", "updates", "wifi", "practice", "clinical", "learning")
DEFAULTS = dict(font=100, shortcuts=["cards", "history", "calculator"], remember=True)


def migrate(db):
    db.execute("CREATE TABLE IF NOT EXISTS study_settings (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("""CREATE TABLE IF NOT EXISTS recent_reads (
        seq INTEGER PRIMARY KEY, doc TEXT UNIQUE NOT NULL, opened TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS study_progress (
        doc TEXT PRIMARY KEY, digest TEXT NOT NULL, grade TEXT NOT NULL)""")
    reviews.migrate(db)
    from . import practice
    practice.migrate(db)
    from . import notebook
    notebook.migrate(db)
    from . import learning
    learning.migrate(db)
    db.execute("""CREATE TABLE IF NOT EXISTS study_organizer (
        doc TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
        folder TEXT NOT NULL DEFAULT '', review INTEGER NOT NULL CHECK(review IN (0,1)))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reading_positions (
        seq INTEGER PRIMARY KEY, doc TEXT UNIQUE NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        revision TEXT NOT NULL, position REAL NOT NULL CHECK(position > 0 AND position <= 1))""")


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


def _resume(db, identifier):
    row = db.execute("""SELECT p.position FROM reading_positions p
        JOIN documents d ON d.id=p.doc LEFT JOIN cards c ON c.id=d.id
        WHERE p.doc=? AND p.revision=coalesce(c.digest,d.reviewed)""", (identifier,)).fetchone()
    return row[0] if row else 0.0


def reading_position(path, identifier):
    """A single document lookup for the native reader. Skip obsolete editions."""
    with closing(library.connect(path)) as db:
        db.execute("BEGIN")
        return _resume(db, identifier) if settings(db)["remember"] else 0.0


def _organizer(db):
    db.execute("BEGIN")
    remember = settings(db)["remember"]
    rows = db.execute("""SELECT d.id,d.title,d.category,f.id IS NOT NULL AS saved,
        CASE WHEN f.id IS NULL THEN '' ELSE coalesce(o.folder,'') END AS folder,
        coalesce(o.review,0) AS review,coalesce(p.position,0.0) AS position
        FROM documents d LEFT JOIN favorites f ON f.id=d.id
        LEFT JOIN study_organizer o ON o.doc=d.id
        LEFT JOIN cards c ON c.id=d.id
        LEFT JOIN reading_positions p ON ? AND p.doc=d.id AND p.revision=coalesce(c.digest,d.reviewed)
        WHERE f.id IS NOT NULL OR o.review=1 OR p.doc IS NOT NULL
        ORDER BY d.title COLLATE NOCASE,d.id""", (remember,))
    items = [dict(r, saved=bool(r["saved"]), review=bool(r["review"])) for r in rows]
    folders = sorted({r["folder"] for r in items if r["folder"]}, key=str.casefold)
    suggestions = []
    if remember:
        # Personalize from at most 20 local reads. Never load the full card text.
        suggestions = [dict(row) for row in db.execute("""WITH interests AS (
            SELECT d.category, count(*) AS visits, max(r.seq) AS latest
            FROM recent_reads r JOIN documents d ON d.id=r.doc GROUP BY d.category)
            SELECT d.id,d.title,d.category,f.id IS NOT NULL AS saved
            FROM interests i JOIN documents d ON d.category=i.category
            JOIN cards c ON c.id=d.id LEFT JOIN favorites f ON f.id=d.id
            WHERE d.id NOT IN (SELECT doc FROM recent_reads)
            ORDER BY i.visits DESC,i.latest DESC,d.title COLLATE NOCASE,d.id LIMIT 3""")]
    return dict(items=items, folders=folders, suggestions=suggestions)


def read(path, page):
    with closing(library.connect(path)) as db:
        if page == "reviews":
            return reviews.summary(db)
        if page == "organizer":
            return _organizer(db)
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


def backup_before_update(path):
    """Keep three exact, verified automatic copies per database. Caller serializes updates."""
    if not path.exists():
        return None
    key = sha256(os.fsencode(path.name)).hexdigest()[:12]
    copies = []
    for item in path.parent.glob(f"backup-auto-{key}-*.sqlite3"):
        match = library.AUTO_BACKUP.fullmatch(item.name)
        if match and not item.is_symlink() and item.is_file() and item != path:
            copies.append((int(match[2]), item, match[3]))
    copies.sort(reverse=True)
    number = copies[0][0] + 1 if copies else 1
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / "backup.db"
        library.snapshot(path, staged)
        target = path.with_name(f"backup-auto-{key}-{number}-{library.file_digest(staged)}.sqlite3")
        library.publish_copy(staged, target)
    # Never delete manual, legacy or altered copies. No clock or network is needed.
    if len(copies) >= 3:
        verified = 1
        for _, item, digest in copies:
            try:
                if item.is_symlink() or library.has_journal(item) or library.file_digest(item) != digest:
                    continue
                verified += 1
                if verified > 3:
                    item.unlink()
            except OSError as error:
                warnings.warn(f"Cópia anterior mantida: {error}", RuntimeWarning)
    return target


def _organize(db, identifier, folder, review):
    if not isinstance(folder, str) or type(review) is not bool:
        raise ValueError("Pasta ou marcação inválida.")
    folder = normalize("NFC", folder.strip())
    if len(folder) > 48 or not folder.isprintable():
        raise ValueError("Use até 48 caracteres visíveis no nome da pasta.")
    if not db.execute("SELECT 1 FROM documents WHERE id=?", (identifier,)).fetchone():
        raise ValueError("Documento ausente.")
    if folder:
        db.execute("INSERT OR IGNORE INTO favorites VALUES (?)", (identifier,))
    if folder or review:
        db.execute("INSERT OR REPLACE INTO study_organizer(doc,folder,review) VALUES (?,?,?)",
                   (identifier, folder, review))
    else:
        db.execute("DELETE FROM study_organizer WHERE doc=?", (identifier,))


def _position(db, identifier, position):
    if type(position) not in (float, int) or not 0 <= position <= 1:
        raise ValueError("Posição inválida.")
    if not settings(db)["remember"]:
        return
    row = db.execute("""SELECT coalesce(c.digest,d.reviewed) AS revision,p.position FROM documents d
        LEFT JOIN cards c ON c.id=d.id LEFT JOIN reading_positions p
        ON p.doc=d.id AND p.revision=coalesce(c.digest,d.reviewed) WHERE d.id=?""", (identifier,)).fetchone()
    if not row:
        raise ValueError("Documento ausente.")
    if not position:
        db.execute("DELETE FROM reading_positions WHERE doc=?", (identifier,))
        return
    if row["position"] == position:
        return
    db.execute("""INSERT OR REPLACE INTO reading_positions(doc,revision,position)
        VALUES (?,?,?)""", (identifier, row["revision"], position))
    db.execute("""DELETE FROM reading_positions WHERE seq NOT IN
        (SELECT seq FROM reading_positions ORDER BY seq DESC LIMIT 20)""")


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
            if not body["value"]["remember"]:
                db.execute("DELETE FROM search_terms")
        elif action == "reading-time" and set(body) == {"action", "seconds"}:
            from . import learning
            learning.reading_time(db, body["seconds"])
        elif action == "search" and set(body) == {"action", "term"}:
            from . import learning
            learning.remember(db, body["term"])
        elif action == "clear" and len(body) == 1:
            db.execute("DELETE FROM search_terms")
            db.execute("DELETE FROM recent_reads")
            db.execute("DELETE FROM reading_positions")
        elif (action == "organize" and set(body) == {"action", "id", "folder", "review"}
              and isinstance(body["id"], str)):
            _organize(db, body["id"], body["folder"], body["review"])
        elif (action == "position" and set(body) == {"action", "id", "position"}
              and isinstance(body["id"], str)):
            _position(db, body["id"], body["position"])
        elif action == "open" and set(body) == {"action", "id"} and isinstance(body["id"], str):
            if settings(db)["remember"]:
                db.execute("""INSERT OR REPLACE INTO recent_reads(doc,opened)
                    SELECT id,strftime('%Y-%m-%dT%H:%M:%fZ','now') FROM documents WHERE id=?""",
                           (body["id"],))
                db.execute("DELETE FROM recent_reads WHERE seq NOT IN (SELECT seq FROM recent_reads ORDER BY seq DESC LIMIT 20)")
                return {"ok": True, "position": _resume(db, body["id"])}
            return {"ok": True, "position": 0.0}
        elif (action == "grade" and set(body) == {"action", "id", "digest", "grade"}
              and isinstance(body["grade"], str) and body["grade"] in reviews.INITIAL
              and isinstance(body["id"], str) and isinstance(body["digest"], str)):
            return reviews.record(db, body["id"], body["digest"], body["grade"])
        else:
            raise ValueError("Opção inválida.")
    return {"ok": True}
