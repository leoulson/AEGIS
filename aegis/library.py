"""Shared SQLite catalog for the CLI and the local launcher."""
from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from time import monotonic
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
    for area in ("reumatologia", "dermatologia", "pediatria", "psiquiatria",
                 "ginecologia", "ortopedia", "emergencia", "oftalmologia",
                 "urologia", "otorrino", "geriatria", "mfc",
                 "oncologia", "cirurgia", "intensiva", "alergia",
                 "neurocirurgia", "vascular", "anestesiologia", "radiologia", "legal", "trabalho"))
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


def import_cards(path, package):
    """Install a validated editorial edition. Caller holds the catalogue lock."""
    from . import study
    if path.exists():
        with closing(connect(path)) as db:
            if lookup.exists(db, "packages"):
                old = db.execute("SELECT * FROM packages WHERE id=?", (package["package"],)).fetchone()
                if old and not cards.newer(old, package):
                    return 0
        study.backup_before_update(path)
    return write(path, package=package)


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


def read(database, document_id, *, view="full"):
    """Read one consistent snapshot. Plain documents always include their body."""
    if view not in ("full", "text", "sections"):
        raise ValueError("Formato de leitura desconhecido.")
    with closing(connect(database)) as db:
        db.execute("BEGIN")
        # The browser renders sections. Avoid materializing another copy of
        # all their text in Python just to discard it before serialization.
        columns = "id,title,category,source,reviewed" if view == "sections" else "*"
        row = db.execute(f"SELECT {columns} FROM documents WHERE id=?", (document_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        if lookup.exists(db, "favorites"):
            result["saved"] = bool(db.execute("SELECT 1 FROM favorites WHERE id=?", (document_id,)).fetchone())
        # GTK and the rescue reader use the complete pre-rendered body.
        if view != "text" and lookup.exists(db, "cards"):
            card = cards.details(db, document_id)
            if card:
                result["card"] = card
        if view == "sections" and "card" not in result:
            result["body"] = db.execute("SELECT body FROM documents WHERE id=?", (document_id,)).fetchone()[0]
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
            if lookup.exists(db, "study_organizer"):
                db.execute("DELETE FROM study_organizer WHERE doc=? AND review=0", (identifier,))
                db.execute("UPDATE study_organizer SET folder='' WHERE doc=?", (identifier,))


AUTO_BACKUP = re.compile(r"backup-auto-([0-9a-f]{12})-([0-9]{1,16})-([0-9a-f]{64})\.sqlite3")


def file_digest(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def has_journal(path):
    return any(os.path.lexists(str(path) + suffix) for suffix in ("-wal", "-shm", "-journal"))


def _sync_folder(folder):
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish_copy(staged, target):
    """Install a private, durable backup on the same filesystem as its staging area."""
    staged.chmod(0o600)
    with staged.open("rb") as stream:
        os.fsync(stream.fileno())
    if os.path.lexists(target) or has_journal(target):
        raise FileExistsError("Escolha um novo arquivo de backup.")
    os.replace(staged, target)
    _sync_folder(target.parent)


def snapshot(source, destination, *, structural_only=False):
    """Publish a verified SQLite snapshot, including committed WAL pages."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        temporary = Path(folder) / "snapshot.db"
        with closing(connect(source)) as original, closing(connect(temporary, "rwc")) as copy:
            # Connection.timeout does not bound backup() retries on a locked source.
            deadline = monotonic() + 10

            def progress(status, remaining, total):
                # SQLITE_BUSY and SQLITE_LOCKED on Python 3.9+ (named from 3.11).
                if status in (5, 6) and monotonic() >= deadline:
                    raise RuntimeError("Banco ocupado. Feche os outros clientes e tente novamente.")

            original.backup(copy, pages=64, progress=progress)
            copy.execute("PRAGMA journal_mode=DELETE")
            if copy.execute("PRAGMA integrity_check(1)").fetchone()[0] != "ok":
                raise ValueError("Falha de integridade da cópia do banco.")
            # Older catalogues may lack these tables. Existing tables must remain readable.
            for table, columns in (("study_settings", "id,data"), ("recent_reads", "seq,doc,opened"),
                                   ("study_progress", "doc,digest,grade"),
                                   ("review_schedule", "doc,digest,attempts,errors,interval,due_at"),
                                   ("review_days", "day,answers"),
                                   ("exams", "seq,token,category,contents,score,total,seconds,finished"),
                                   ("mistakes", "doc,digest"),
                                   ("learning_notes", "doc,note,highlight"),
                                   ("learning_goal", "id,goal"),
                                   ("exam_areas", "area,attempts,correct"),
                                   ("exam_days", "day,attempts,correct,seconds,sessions"),
                                   ("search_terms", "seq,term"),
                                   ("reading_days", "day,seconds"),
                                   ("study_organizer", "doc,folder,review"),
                                   ("reading_positions", "seq,doc,revision,position")):
                if lookup.exists(copy, table):
                    copy.execute(f"SELECT {columns} FROM {table} LIMIT 0")
        inspect_db(temporary, structural_only=structural_only)
        publish_copy(temporary, destination)


def _restore_target(database):
    if database.is_symlink() or (database.exists() and not database.is_file()):
        raise ValueError("O destino precisa ser um arquivo local regular.")
    if has_journal(database):
        raise RuntimeError("Banco com diário ativo. Feche os clientes e verifique o diário antes de restaurar.")
    if database.exists():
        info = database.stat()
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def restore(database, source):
    if source.is_symlink() or not source.is_file():
        raise ValueError("Selecione um arquivo de backup regular.")
    original = _restore_target(database)
    if source.resolve() == database.resolve() or (original and source.samefile(database)):
        raise ValueError("Selecione outro arquivo como backup.")
    automatic = AUTO_BACKUP.fullmatch(source.name)
    if automatic and (has_journal(source) or file_digest(source) != automatic[3]):
        raise ValueError("Cópia automática modificada. Selecione outro backup.")
    database.parent.mkdir(parents=True, exist_ok=True)
    previous = None
    with tempfile.TemporaryDirectory(dir=database.parent) as folder:
        staged = Path(folder) / "restore.db"
        # Validate the exact copy to install before retaining or replacing any live data.
        snapshot(source, staged)
        if automatic and (source.is_symlink() or has_journal(source) or file_digest(source) != automatic[3]):
            raise ValueError("Cópia automática modificada durante a leitura.")
        if original:
            previous = database.with_name(database.name + ".anterior-" + uuid4().hex)
            preserved = Path(folder) / "previous.db"
            # Raw copy deliberately preserves even an unreadable SQLite database.
            shutil.copyfile(database, preserved)
            if file_digest(preserved) != file_digest(database):
                raise RuntimeError("Falha ao verificar a cópia do banco anterior.")
            publish_copy(preserved, previous)
        if _restore_target(database) != original:
            raise RuntimeError("Banco alterado durante a restauração. Tente novamente.")
        os.replace(staged, database)
        _sync_folder(database.parent)
    return previous
