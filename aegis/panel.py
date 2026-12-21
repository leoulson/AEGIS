"""Read-only GTK home data and small, per-user appearance preferences."""
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

from . import library, lookup

NET = Path("/sys/class/net")


def _config():
    root = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    if not root.is_absolute():
        root = Path.home() / ".config"
    return root / "aegis" / "panel.json"


def _valid(theme, font):
    return theme in ("light", "dark") and type(font) is int and 14 <= font <= 22


def load_settings():
    try:
        with _config().open("rb") as stream:
            raw = stream.read(1025)
        if len(raw) <= 1024:
            data = json.loads(raw)
            if isinstance(data, dict) and _valid(data.get("theme"), data.get("font")):
                return dict(theme=data["theme"], font=data["font"])
    except (OSError, ValueError, RuntimeError):
        pass
    return dict(theme="light", font=16)


def save_settings(theme, font):
    if not _valid(theme, font):
        return False
    temp = None
    try:
        target = _config()
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as out:
            temp = Path(out.name)
            json.dump(dict(theme=theme, font=font), out)
            out.flush()
            os.fsync(out.fileno())
        temp.replace(target)
        return True
    except (OSError, ValueError, RuntimeError):
        if temp:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
        return False


def _link():
    """A local link is not proof of internet access."""
    try:
        interfaces = list(NET.iterdir())
    except OSError:
        return "Rede indisponível"
    ethernet = False
    for interface in interfaces:
        if interface.name == "lo":
            continue
        try:
            try:
                connected = (interface / "carrier").read_text().strip() == "1"
            except OSError:
                connected = (interface / "operstate").read_text().strip() == "up"
            if not connected:
                continue
            if interface.name.startswith("wl") or (interface / "wireless").is_dir():
                return "Wi-Fi"
            if interface.name.startswith(("en", "eth")):
                ethernet = True
        except (OSError, UnicodeError):
            continue
    return "Ethernet" if ethernet else "Sem rede"


def system_status(database):
    try:
        path = Path(database).resolve()
        free = shutil.disk_usage(path.parent).free
        unit, scale = ("GB", 10**9) if free >= 10**9 else ("MB", 10**6)
        label = f"{free / scale:.1f} {unit} livres".replace(".", ",")
    except (OSError, ValueError, RuntimeError):
        label = "Espaço indisponível"
    return _link(), label


def summary(database):
    """Read all counters and recent titles in one SQLite snapshot, without loading bodies."""
    with closing(library.connect(database)) as db:
        db.execute("BEGIN")
        categories = [(row[0], row[1]) for row in db.execute(
            "SELECT category, count(*) FROM documents GROUP BY category ORDER BY category COLLATE NOCASE")]
        result = dict(categories=categories, total=sum(count for _, count in categories),
                      favorites=0, cards=0, recent=[])
        if lookup.exists(db, "favorites"):
            result["favorites"] = db.execute(
                "SELECT count(*) FROM favorites f JOIN documents d ON d.id=f.id").fetchone()[0]
        if lookup.exists(db, "cards") and lookup.exists(db, "sections"):
            # Count only flashcards with a question and answer, as in study.read.
            result["cards"] = db.execute("""SELECT count(*) FROM cards c
                JOIN documents d ON d.id=c.id
                JOIN sections q ON q.card=c.id AND q.id='caso'
                JOIN sections a ON a.card=c.id AND a.id='resposta'""").fetchone()[0]
        if lookup.exists(db, "recent_reads"):
            result["recent"] = [dict(row) for row in db.execute("""SELECT d.id,d.title,d.category
                FROM recent_reads r JOIN documents d ON d.id=r.doc ORDER BY r.seq DESC LIMIT 3""")]
        return result
