"""Versioned educational cards. Package input is data, never executable markup."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import urlopen

LIMIT = 4 * 1024 * 1024
FORMAT = "aegis.cards.v1"
REVIEWS = {"pending": "Revisão pendente", "reviewed": "Revisão declarada pelo editor"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys()
            and obj.keys() <= set(required).union(optional),
            "Confira os campos obrigatórios e desconhecidos em " + ", ".join(required))


def text(value):
    require(isinstance(value, str) and value.strip() and "\x00" not in value, "Texto inválido.")
    value.encode("utf-8")
    return value


def code(value):
    require(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,95}", text(value)), "Identificador inválido.")
    return value


def version(value):
    require(type(value) is int and 0 < value <= 2147483647, "Versão inteira positiva obrigatória.")


def indexed(items):
    require(isinstance(items, list) and items, "Lista vazia ou inválida.")
    result = {}
    for item in items:
        require(isinstance(item, dict), "Registro inválido.")
        key = code(item.get("id"))
        require(key not in result, "Identificador duplicado: " + key)
        result[key] = item
    return result


def validate_card(card):
    fields(card, ("id", "title", "category", "summary", "version", "license", "status",
                  "sources", "sections"), ("reviewer", "reviewed"))
    for field in ("title", "category", "summary", "license"):
        text(card[field])
    version(card["version"])
    require(text(card["status"]) in REVIEWS, "Estado de revisão inválido.")
    if card["status"] == "reviewed":
        text(card.get("reviewer"))
        date.fromisoformat(text(card.get("reviewed")))
    else:
        require("reviewer" not in card and "reviewed" not in card, "Ficha pendente com revisão declarada.")
    sources = indexed(card["sources"])
    for ref in sources.values():
        fields(ref, ("id", "citation", "url", "accessed"))
        text(ref["citation"])
        date.fromisoformat(text(ref["accessed"]))
        url = urlsplit(text(ref["url"]))
        require(url.scheme == "https" and url.hostname and not url.username and not url.password
                and not any(c.isspace() for c in ref["url"]), "Use uma referência HTTPS válida.")
    sections = indexed(card["sections"])
    for section in sections.values():
        fields(section, ("id", "title", "body", "sources"), ("choices", "calculator"))
        text(section["title"])
        text(section["body"])
        refs = section["sources"]
        require(isinstance(refs, list) and refs and all(code(k) in sources for k in refs),
                "Seção sem referência válida.")
        require(len(set(refs)) == len(refs), "Referência repetida na seção.")
        require(type(section.get("calculator", False)) is bool, "Atalho de calculadora inválido.")
        choices = section.get("choices", [])
        require(isinstance(choices, list), "Opções inválidas.")
        for choice in choices:
            fields(choice, ("label", "target"))
            text(choice["label"])
            require(code(choice["target"]) in sections, "Destino de navegação ausente.")


def unique_pairs(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Chave JSON duplicada.")
    return obj


def decode(raw, expected=None):
    require(0 < len(raw) <= LIMIT, "Pacote vazio ou maior que 4 MiB.")
    if expected is not None:
        require(sha256(raw).hexdigest() == expected.lower(), "SHA-256 divergente.")
    try:
        package = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_pairs)
    except RecursionError:
        raise ValueError("JSON excessivamente aninhado.") from None
    fields(package, ("format", "package", "version", "cards"))
    require(package["format"] == FORMAT, "Formato de pacote incompatível.")
    code(package["package"])
    version(package["version"])
    for card in indexed(package["cards"]).values():
        validate_card(card)
    return package


def load(source, expected=None):
    if str(source).startswith("https://"):
        require(expected and re.fullmatch(r"[a-fA-F0-9]{64}", expected),
                "Para baixar, informe --sha256 obtido de uma fonte confiável.")
        with urlopen(source, timeout=20) as stream:
            require(urlsplit(stream.geturl()).scheme == "https", "O endereço final deve usar HTTPS.")
            raw = stream.read(LIMIT + 1)
    else:
        with Path(source).open("rb") as stream:
            raw = stream.read(LIMIT + 1)
    return decode(raw, expected)


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS packages (
        id TEXT PRIMARY KEY, version INTEGER NOT NULL, digest TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS cards (
        id TEXT PRIMARY KEY REFERENCES documents(id), package TEXT NOT NULL REFERENCES packages(id),
        version INTEGER NOT NULL, digest TEXT NOT NULL, status TEXT NOT NULL,
        reviewer TEXT, license TEXT NOT NULL, summary TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS sections (
        card TEXT REFERENCES cards(id), position INTEGER, id TEXT NOT NULL,
        title TEXT NOT NULL, body TEXT NOT NULL, choices TEXT NOT NULL,
        calculator INTEGER NOT NULL, PRIMARY KEY(card,id), UNIQUE(card,position))""")
    db.execute("""CREATE TABLE IF NOT EXISTS sources (
        card TEXT REFERENCES cards(id), id TEXT, citation TEXT NOT NULL, url TEXT NOT NULL,
        accessed TEXT NOT NULL, PRIMARY KEY(card,id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS citations (
        card TEXT, section TEXT, source TEXT, PRIMARY KEY(card,section,source),
        FOREIGN KEY(card,section) REFERENCES sections(card,id),
        FOREIGN KEY(card,source) REFERENCES sources(card,id))""")


def newer(row, obj):
    if row is None:
        return True
    require(obj["version"] >= row["version"], "Versão anterior à instalada.")
    if obj["version"] > row["version"]:
        return True
    require(row["digest"] == digest(obj), "Conteúdo alterado sem nova versão.")
    return False


def store(db, package):
    name = package["package"]
    existing = db.execute("SELECT * FROM packages WHERE id=?", (name,)).fetchone()
    if not newer(existing, package):
        return 0
    db.execute("""INSERT INTO packages VALUES (?,?,?) ON CONFLICT(id)
                  DO UPDATE SET version=excluded.version,digest=excluded.digest""",
               (name, package["version"], digest(package)))
    changed = 0
    for card in package["cards"]:
        key = card["id"]
        old = db.execute("SELECT * FROM cards WHERE id=?", (key,)).fetchone()
        if old:
            require(old["package"] == name, "Ficha pertence a outro pacote.")
        else:
            require(not db.execute("SELECT 1 FROM documents WHERE id=?", (key,)).fetchone(),
                    "ID reservado por um documento existente.")
        if not newer(old, card):
            continue
        save_card(db, card, name)
        changed += 1
    return changed


def save_card(db, card, name):
    key = card["id"]
    refs = {r["id"]: r for r in card["sources"]}
    origin = " · ".join(r["citation"] for r in refs.values())
    status = REVIEWS[card["status"]]
    if card.get("reviewer"):
        status += " · " + card["reviewer"]
    paragraphs = [status, card["summary"]]
    for section in card["sections"]:
        paragraphs.extend([section["title"], section["body"], "Fontes: " + ", ".join(section["sources"])])
    paragraphs.extend(f'[{k}] {r["citation"]} — {r["url"]}' for k, r in refs.items())
    db.execute("""INSERT INTO documents(id,title,category,source,reviewed,body) VALUES(?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET title=excluded.title,category=excluded.category,
        source=excluded.source,reviewed=excluded.reviewed,body=excluded.body""",
        (key, card["title"], card["category"], origin, card.get("reviewed", "Pendente"),
         "\n\n".join(paragraphs)))
    for table in ("citations", "sections", "sources"):
        db.execute(f"DELETE FROM {table} WHERE card=?", (key,))
    db.execute("DELETE FROM cards WHERE id=?", (key,))
    db.execute("INSERT INTO cards VALUES(?,?,?,?,?,?,?,?)",
               (key, name, card["version"], digest(card), card["status"], card.get("reviewer"),
                card["license"], card["summary"]))
    for ref in refs.values():
        db.execute("INSERT INTO sources VALUES(?,?,?,?,?)",
                   (key, ref["id"], ref["citation"], ref["url"], ref["accessed"]))
    for position, section in enumerate(card["sections"]):
        db.execute("INSERT INTO sections VALUES(?,?,?,?,?,?,?)",
                   (key, position, section["id"], section["title"], section["body"],
                    json.dumps(section.get("choices", [])), section.get("calculator", False)))
        db.executemany("INSERT INTO citations VALUES(?,?,?)",
                       [(key, section["id"], ref) for ref in section["sources"]])


def details(db, key):
    row = db.execute("""SELECT c.package,p.version AS package_version,c.version,c.status,
        c.reviewer,c.license,c.summary FROM cards c JOIN packages p ON c.package=p.id
        WHERE c.id=?""", (key,)).fetchone()
    if not row:
        return None
    result = dict(row)
    result["sources"] = [dict(r) for r in db.execute(
        "SELECT id,citation,url,accessed FROM sources WHERE card=? ORDER BY id", (key,))]
    sections = {}
    for item in db.execute("SELECT * FROM sections WHERE card=? ORDER BY position", (key,)):
        sections[item["id"]] = dict(item, choices=json.loads(item["choices"]), sources=[])
    for section, ref in db.execute("SELECT section,source FROM citations WHERE card=?", (key,)):
        sections[section]["sources"].append(ref)
    result["sections"] = list(sections.values())
    return result
