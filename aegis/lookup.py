"""Literal substring search, including on SQLite builds without FTS5 trigram."""
from unicodedata import normalize, combining
import sqlite3


def fold(value):
    return "".join(c for c in normalize("NFD", value.casefold()) if not combining(c))


def exists(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()


def ensure_markers(db):
    if not exists(db, "pending_index"):
        return
    # UPSERT on documents can override INSERT OR IGNORE in older triggers.
    for event, alias in (("INSERT", "new"), ("UPDATE", "new"), ("DELETE", "old")):
        name = "mark_" + event
        row = db.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name=?", (name,)).fetchone()
        if row and "INSERT OR IGNORE INTO pending_index" in row[0]:
            db.execute(f"DROP TRIGGER {name}")
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS {name} AFTER {event} ON documents
            WHEN NOT EXISTS (SELECT 1 FROM pending_index WHERE id={alias}.rowid)
            BEGIN INSERT INTO pending_index VALUES ({alias}.rowid); END""")


def refresh(db):
    # Ordinary triggers only mark modified rows. A v0.2 writer can still use this DB.
    new = not exists(db, "document_index")
    try:
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS document_index USING fts5(content, tokenize='trigram')")
        db.execute("SELECT rowid FROM document_index LIMIT 0")
    except sqlite3.OperationalError as error:
        if "module" in str(error) or "tokenizer" in str(error):
            return
        raise
    db.execute("CREATE TABLE IF NOT EXISTS pending_index (id INTEGER PRIMARY KEY)")
    ensure_markers(db)
    if new:
        db.execute("INSERT OR IGNORE INTO pending_index SELECT rowid FROM documents")
    if not db.execute("SELECT 1 FROM pending_index LIMIT 1").fetchone():
        return
    db.create_function("fold", 1, fold)
    db.execute("DELETE FROM document_index WHERE rowid IN (SELECT id FROM pending_index)")
    db.execute("""INSERT INTO document_index(rowid,content)
        SELECT rowid,fold(title || ' ' || category || ' ' || source || ' ' || body)
        FROM documents WHERE rowid IN (SELECT id FROM pending_index)""")
    db.execute("DELETE FROM pending_index")


def find(db, query, limit, offset=0, category="", saved=False):
    terms = list(dict.fromkeys(fold(query).split()))
    if len(terms) > 32 or len(query) > 512 or "\x00" in query:
        raise ValueError("Use no máximo 32 termos e 512 caracteres.")
    favorites = exists(db, "favorites")
    join = "LEFT JOIN favorites f ON f.id=d.id" if favorites else ""
    marked = "f.id IS NOT NULL" if favorites else "0"
    status = ("(SELECT status FROM cards c WHERE c.id=d.id)" if exists(db, "cards") else "NULL")
    clauses = ["(?='' OR d.category=?)", f"(?=0 OR {marked})"]
    params = [category, category, saved]
    indexed = [t for t in terms if len(t) >= 3]
    if indexed and exists(db, "pending_index") and exists(db, "document_index") and not db.execute(
            "SELECT 1 FROM pending_index LIMIT 1").fetchone():
        try:
            db.execute("SELECT rowid FROM document_index LIMIT 0")
        except sqlite3.OperationalError:
            pass
        else:
            clauses.append("d.rowid IN (SELECT rowid FROM document_index WHERE document_index MATCH ?)")
            params.append(" AND ".join('"' + t.replace('"', '""') + '"' for t in indexed))
            terms = [t for t in terms if t not in indexed]
    db.create_function("fold", 1, fold)
    for term in terms:
        clauses.append("instr(fold(d.title || ' ' || d.category || ' ' || d.source || ' ' || d.body),?)>0")
        params.append(term)
    return [dict(row) for row in db.execute(f"""
        SELECT d.id,d.title,d.category,d.source,d.reviewed,{marked} AS saved,{status} AS status
        FROM documents d {join} WHERE {" AND ".join(clauses)}
        ORDER BY d.title,d.id LIMIT ? OFFSET ?""", [*params, limit, offset])]
