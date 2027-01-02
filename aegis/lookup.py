"""Offline substring search with curated title aliases and an optional FTS5 index."""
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


# Navigation shortcuts, restricted to exact query tokens and known title phrases.
# Never substitute a lone "derrame", "pressão", "alta" or an ambiguous two-letter code.
_ALIASES = {
    "sop": "sindrome dos ovarios policisticos",
    "lca": "lesao do ligamento cruzado anterior",
    "dmri": "degeneracao macular relacionada a idade",
    "gravidez ectopica": "gestacao ectopica",
    "derrame cerebral": "avc",
    "acidente vascular cerebral": "avc",
    "pressao alta": "hipertensao arterial sistemica",
    "has": "hipertensao arterial sistemica",
    "doenca de hansen": "hanseniase",
    "mal de hansen": "hanseniase",
    "lepra": "hanseniase",
    "sarna": "escabiose",
    "migranea": "enxaqueca",
    "artrose": "osteoartrite",
    "osteoartrose": "osteoartrite",
    "pedra nos rins": "litiase urinaria",
    "calculo renal": "litiase urinaria",
    "drc": "doenca renal cronica",
    "lra": "lesao renal aguda",
    "dm2": "diabetes tipo 2",
    "drge": "refluxo gastroesofagico",
    "tep": "embolia pulmonar",
    "doenca pulmonar obstrutiva cronica": "dpoc",
}


def alias_title(text):
    return _ALIASES.get(" ".join(text.split()), text)


def _split_aliases(words):
    terms, aliases = [], []
    i = 0
    while i < len(words):
        for n in range(min(4, len(words) - i), 0, -1):
            phrase = words[i:i+n]
            title = _ALIASES.get(" ".join(phrase))
            if title:
                aliases.append((tuple(phrase), title))
                i += n
                break
        else:
            terms.append(words[i])
            i += 1
    return list(dict.fromkeys(terms)), list(dict.fromkeys(aliases))


def _index_filter(terms):
    # Trigrams need three letters. For shorter tokens reuse the normalized text.
    long = [t for t in terms if len(t) >= 3]
    short = [t for t in terms if len(t) < 3]
    filters, values = [], []
    if long:
        filters.append("document_index MATCH ?")
        values.append(" AND ".join('"' + t.replace('"', '""') + '"' for t in long))
    filters.extend("instr(content,?)>0" for _ in short)
    values.extend(short)
    return "d.rowid IN (SELECT rowid FROM document_index WHERE " + " AND ".join(filters) + ")", values


def find(db, query, limit, offset=0, category="", saved=False):
    words = fold(query).split()
    if len(set(words)) > 32 or len(query) > 512 or "\x00" in query:
        raise ValueError("Use no máximo 32 termos e 512 caracteres.")
    terms, aliases = _split_aliases(words)
    favorites = exists(db, "favorites")
    join = "LEFT JOIN favorites f ON f.id=d.id" if favorites else ""
    marked = "f.id IS NOT NULL" if favorites else "0"
    status = ("(SELECT status FROM cards c WHERE c.id=d.id)" if exists(db, "cards") else "NULL")
    clauses = ["(?='' OR d.category=?)", f"(?=0 OR {marked})"]
    params = [category, category, saved]
    # Keep literal hits even when the words occur separately in an imported document.
    # Prioritize canonical titles before pagination, independent of index availability.
    order = "d.title,d.id"
    if aliases:
        db.create_function("fold_title", 1, fold)
        order = "instr(fold_title(d.title),?)=1 DESC," + order
    if (terms or aliases) and exists(db, "pending_index") and exists(db, "document_index") and not db.execute(
            "SELECT 1 FROM pending_index LIMIT 1").fetchone():
        try:
            db.execute("SELECT rowid FROM document_index LIMIT 0")
        except sqlite3.OperationalError:
            pass
        else:
            if terms:
                clause, values = _index_filter(terms)
                clauses.append(clause)
                params.extend(values)
            for phrase, title in aliases:
                clause, values = _index_filter(phrase)
                clauses.append(f"(instr(fold_title(d.title),?)=1 OR {clause})")
                params.extend([title, *values])
            terms = None
    if terms is not None and (terms or aliases):
        # Stale index or SQLite without trigram support. Normalize each row once.
        def contains_all(title, text):
            value = fold(text)
            return all(term in value for term in terms) and all(
                fold(title).startswith(target) or all(word in value for word in phrase)
                for phrase, target in aliases)

        db.create_function("contains_all", 2, contains_all)
        clauses.append("contains_all(d.title,d.title || ' ' || d.category || ' ' || d.source || ' ' || d.body)")
    if aliases:
        params.append(aliases[0][1])
    return [dict(row) for row in db.execute(f"""
        SELECT d.id,d.title,d.category,d.source,d.reviewed,{marked} AS saved,{status} AS status
        FROM documents d {join} WHERE {" AND ".join(clauses)}
        ORDER BY {order} LIMIT ? OFFSET ?""", [*params, limit, offset])]
