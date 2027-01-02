"""Offline Linux recovery menu. Run it from a healthy package if the installed code is broken."""
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from . import library, updates, integrity


def candidates(parent, pattern, directories):
    items = [p for p in parent.glob(pattern) if not p.is_symlink()
             and (p.is_dir() if directories else p.is_file())]
    return sorted(items, key=lambda p: p.stat().st_mtime, reverse=True)


def backups(database):
    """Only show real copies from the local recovery directory, never the live DB."""
    result = []
    for path in candidates(database.parent, "backup-*.sqlite3", False):
        try:
            if database.exists() and path.samefile(database):
                continue
            info = path.stat()
            stamp = datetime.fromtimestamp(info.st_mtime).strftime("%d/%m/%Y %H:%M")
        except (OSError, ValueError, OverflowError):
            continue
        result.append(dict(name=path.name, date=stamp, size=info.st_size,
                           automatic=bool(library.AUTO_BACKUP.fullmatch(path.name))))
    return result


def inspect_backup(database, name):
    """Read only a listed local backup. Do not replace data or expose its contents."""
    from contextlib import closing
    from . import lookup
    if not isinstance(name, str) or not any(row["name"] == name for row in backups(database)):
        raise ValueError("Cópia indisponível. Atualize a lista.")
    path = database.parent / name
    before = library._restore_target(path)
    if not before:
        raise ValueError("A cópia foi removida.")
    auto = library.AUTO_BACKUP.fullmatch(name)
    if auto and library.file_digest(path) != auto[3]:
        raise ValueError("Cópia automática modificada.")
    count = library.inspect_db(path)
    with closing(library.connect(path)) as db:
        def total(table):
            if not lookup.exists(db, table):
                return 0
            return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        def quantity(number, one, many):
            return f"{number} {one if number == 1 else many}"
        detail = " · ".join((quantity(count, "documento", "documentos"),
                             quantity(total("favorites"), "favorito", "favoritos"),
                             quantity(total("study_progress"), "cartão avaliado", "cartões avaliados")))
    if library._restore_target(path) != before:
        raise ValueError("Cópia alterada durante a leitura.")
    return {"message": "Cópia verificada · " + detail}


def require_auto_backup(database, path):
    """Check the published backup on the destination before switching application trees."""
    if path is None or path.parent != database.parent:
        raise ValueError("Não foi possível confirmar o backup antes de instalar.")
    match = library.AUTO_BACKUP.fullmatch(path.name)
    database_id = sha256(os.fsencode(database.name)).hexdigest()[:12]
    stamp = library._restore_target(path)
    if (not match or match[1] != database_id or not stamp or path.samefile(database)
            or library.file_digest(path) != match[3] or library._restore_target(path) != stamp):
        raise ValueError("Backup automático inválido. A versão instalada foi mantida.")


def verified_copy(source, destination):
    manifest = source / "manifest.json"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > updates.CHUNK:
        raise ValueError("Manifesto inválido.")
    raw = manifest.read_bytes()
    data = json.loads(raw, object_pairs_hook=updates.unique_fields)
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ValueError("Manifesto incompleto.")
    version = updates.version(data.get("version"))
    files = data["files"]
    required = {"aegis.py", "aegis/__init__.py", "aegis/library.py", "app/index.html"}
    if version >= (0, 3, 5):
        required.update({"aegis/local.py", "aegis/cards.py", "aegis/lookup.py", "aegis/device.py",
                         "aegis/updates.py", "aegis/study.py", "aegis/recovery.py",
                         "app/library.js", "app/study.js", "app/study.css", "app/medication-core.js",
                         "app/medication-sources.js", "app/medication-ui.js", "app/medication.css",
                         "content/demo.json", "app/vendor/icons.js"})
        # Freeze the 0.3.5 baseline so future new bundles cannot invalidate older backups.
        required.add("content/infectologia/dengue.json")
        for area in ("infectologia", "cardiologia", "pneumologia", "endocrinologia",
                     "neurologia", "gastroenterologia"):
            required.add(f"content/{area}/{area}.json")
    if version >= (0, 3, 6):
        required.add("aegis/integrity.py")
    if version >= (0, 3, 7):
        required.update({"aegis/wifi.py", "aegis/readiness.py", "app/wifi.js", "app/wifi.css",
                         "content/nefrologia/nefrologia.json", "content/hematologia/hematologia.json"})
    if version >= (0, 3, 9):
        for area in ("reumatologia", "dermatologia", "pediatria", "psiquiatria"):
            required.add(f"content/{area}/{area}.json")
    if version >= (0, 4, 0):
        required.update({"aegis/control.py", "aegis/desktop.py", "app/control.js", "app/control.css"})
    if version >= (0, 4, 1):
        required.update({"aegis/native.py", "aegis/reader.py", "aegis/medication.py", "aegis/startup.py"})
    if version >= (0, 4, 3):
        required.update({"aegis/dashboard.py", "aegis/panel.py", "aegis/visual.py"})
    if version >= (0, 4, 4):
        required.update({"aegis/settings.py", "aegis/network_page.py", "aegis/hardware_page.py", "aegis/hardware.py", "aegis/artwork.py"})
    if version >= (0, 4, 5):
        required.update({"app/brand.png", "app/brand-light.png", "aegis/__main__.py",
                         "app/vendor/LICENSE-lucide", "LEIA-ME.md", "origem.json"})
    if version >= (0, 4, 6):
        required.add("aegis/reading_tools.py")
    if version >= (0, 4, 7):
        required.add("aegis/reviews.py")
        for area in ("ginecologia", "ortopedia", "emergencia", "oftalmologia"):
            required.add(f"content/{area}/{area}.json")
    if version >= (0, 4, 8):
        required.update({"aegis/notebook.py", "app/notebook.js", "aegis/practice.py", "aegis/questions.py", "aegis/clinical.py", "aegis/workbench.py"})
        for area in ("urologia", "otorrino", "geriatria", "mfc"):
            required.add(f"content/{area}/{area}.json")
    if version >= (0, 4, 9):
        required.add("aegis/learning.py")
        for area in ("oncologia", "cirurgia", "intensiva", "alergia"):
            required.add(f"content/{area}/{area}.json")
    if version >= (0, 5, 0):
        required.add("aegis/more_questions.py")
        for area in ("neurocirurgia", "vascular", "anestesiologia", "radiologia", "legal", "trabalho"):
            required.add(f"content/{area}/{area}.json")
    if not required <= files.keys():
        raise ValueError("Aplicativo incompleto.")
    remaining = updates.EXPANDED
    root = source.resolve()
    for name, expected in files.items():
        rel = Path(name)
        origin = source / rel
        if (rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.as_posix() != name
                or name == "manifest.json" or not origin.is_file() or origin.resolve() != root / rel):
            raise ValueError("Caminho inválido no manifesto.")
        path = destination / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        digest = sha256()
        with origin.open("rb") as src, path.open("xb") as stream:
            while chunk := src.read(updates.CHUNK):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError("Cópia excede o limite de instalação.")
                digest.update(chunk)
                stream.write(chunk)
        if digest.hexdigest() != expected:
            raise ValueError("Arquivo danificado. Confira " + name)
    if version >= (0, 4, 5):
        init = destination / "aegis/__init__.py"
        if init.stat().st_size > updates.CHUNK:
            raise ValueError("Declaração de versão excessiva.")
        updates.check_version(init.read_bytes(), data["version"])
    (destination / "manifest.json").write_bytes(raw)
    return data["version"]


def exchange(staged, target, previous):
    """Swap same-volume directories without ever unbinding the launcher path.

    Move the staged directory *out* of the temporary workspace first. The
    exchange then puts the old app in its permanent backup slot in one syscall.
    A shutdown before that point leaves the original installed and runnable.
    """
    import ctypes
    if (previous.parent != target.parent or os.path.lexists(previous)
            or any(p.is_symlink() or not p.is_dir() for p in (staged, target))):
        raise ValueError("Destino inválido para a troca de versões.")
    try:
        swap = ctypes.CDLL(None, use_errno=True).renameat2
    except (AttributeError, ImportError) as exc:
        raise RuntimeError("Linux sem troca atômica de pastas. Instalação mantida.") from exc
    swap.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    swap.restype = ctypes.c_int
    for folder, _, files in os.walk(staged, topdown=False):
        for name in files:
            with (Path(folder) / name).open("rb") as stream:
                os.fsync(stream.fileno())
        library._sync_folder(Path(folder))
    staged.rename(previous)
    library._sync_folder(target.parent)
    at_fdcwd, rename_exchange = -100, 2
    if swap(at_fdcwd, os.fsencode(target), at_fdcwd, os.fsencode(previous), rename_exchange):
        error = ctypes.get_errno()
        previous.rename(staged)
        raise OSError(error, "Troca atômica indisponível. Instalação mantida.")
    library._sync_folder(target.parent)


def _uncommitted(path):
    """The staged copy names its own backup slot until the exchange occurs."""
    marker = path / "first-start.json"
    try:
        if marker.is_symlink() or marker.stat().st_size > updates.CHUNK:
            return True
        return json.loads(marker.read_bytes()).get("previous") == path.name
    except FileNotFoundError:
        return False
    except (AttributeError, ValueError, OSError, RecursionError):
        return True


def rollback(target, source):
    prefix = target.name + "-anterior-"
    if (source.parent != target.parent or not source.name.startswith(prefix)
            or source.is_symlink() or target.is_symlink() or not source.is_dir() or _uncommitted(source)):
        raise ValueError("Origem ou destino inválido.")
    if target.exists() and (not target.is_dir() or not (target / "manifest.json").is_file()
                            and not (target / "aegis.py").is_file()):
        raise ValueError("Destino de instalação desconhecido.")
    old = target.with_name(target.name + "-preservado-" + uuid4().hex)
    state = target.with_name(target.name + "-updates")
    with TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch) / "app"
        staged.mkdir()
        release = verified_copy(source, staged)
        # Prevent the restored version from immediately installing the failed release.
        flag = state / "auto"
        if flag.is_file():
            flag.replace(state / ("auto-pausado-" + uuid4().hex))
        if target.exists():
            exchange(staged, target, old)
        else:
            staged.rename(target)
    updates.record(state, "Versão recuperada", release)
    return release, old if old.exists() else None


def _trial_digest(folder):
    manifest = folder / "manifest.json"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size > updates.CHUNK:
        raise ValueError("Manifesto anterior inválido.")
    return library.file_digest(manifest)


def arm(staged, previous, target):
    """Tie one startup attempt to the exact installation being replaced."""
    info = dict(previous=previous.name, digest=_trial_digest(target))
    (staged / "first-start.json").write_text(json.dumps(info), encoding="utf-8")


def trial_source(target, release):
    trial = target / "first-start.json"
    if os.path.lexists(trial):
        if trial.is_symlink() or not trial.is_file() or trial.stat().st_size > updates.CHUNK:
            raise ValueError("Marcador de recuperação inválido.")
        info = json.loads(trial.read_bytes(), object_pairs_hook=updates.unique_fields)
        if (not isinstance(info, dict) or set(info) != {"previous", "digest"}
                or not isinstance(info["previous"], str) or not info["previous"]
                or Path(info["previous"]).name != info["previous"]):
            raise ValueError("Marcador de recuperação inválido.")
        source = target.parent / info["previous"]
        if (source.parent != target.parent or not source.name.startswith(target.name + "-anterior-")
                or source.is_symlink() or _trial_digest(source) != info["digest"]):
            raise ValueError("Origem da recuperação alterada.")
        return source

    # The 0.3.8 launcher had no trial marker. Only accept a known 0.3.8 payload
    # (local install or downloaded ZIP) immediately after it installed 0.3.9.
    rows = updates.history(target.with_name(target.name + "-updates"))
    if (release != "0.3.9" or not rows or rows[0]["version"] != release
            or rows[0]["event"] != "Atualização instalada" or updates.requires_signature()):
        return None
    for source in candidates(target.parent, target.name + "-anterior-*", True):
        try:
            data = json.loads((source / "manifest.json").read_bytes())
            digest = sha256(json.dumps(data["files"], sort_keys=True).encode()).hexdigest()
            if data["version"] == "0.3.8" and digest in {
                "9d4349ef5a096473bb3281d9774c00d954bc6ffc252aad6534b352d8d25927c1",
                "0dc69dbc732bd1a950ba654ad910c0534de399dce913084ece45028e11523e50",
            }:
                return source
        except (ValueError, TypeError, KeyError, OSError):
            continue
    return None


def menu(target, database):
    print("Recuperação offline do AEGIS")
    print("1  Restaurar o banco de um backup local")
    print("2  Voltar a uma instalação anterior e pausar atualizações automáticas")
    print("3  Verificar e reparar fichas dos pacotes incluídos")
    print("4  Verificar um backup sem restaurar")
    print("0  Sair")
    action = input("Escolha uma opção > ").strip()
    if action == "3":
        def confirm(keys):
            print("Banco", database)
            print("Regravar apenas estas fichas da mesma edição", ", ".join(keys))
            return input("Digite REPARAR para confirmar > ").strip() == "REPARAR"
        packs = integrity.load_all(library.BUNDLED)
        old = integrity.repair(database, packs.values(), confirm)
        if old:
            print("Fichas recuperadas. Banco anterior em", old)
        else:
            print("Nenhuma ficha alterada.")
        return
    if action not in ("1", "2", "4"):
        return
    db = action in ("1", "4")
    options = ([database.parent / item["name"] for item in backups(database)] if db
               else [p for p in candidates(target.parent, target.name + "-anterior-*", True)
                     if not _uncommitted(p)])
    if not options:
        print("Nenhuma cópia encontrada. Para um backup externo, use --restore CAMINHO.")
        return
    for index, path in enumerate(options, 1):
        date = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        print(index, date, path.name)
    choice = input("Número da cópia ou Enter para sair > ").strip()
    if choice not in {str(i) for i in range(1, len(options) + 1)}:
        return
    source = options[int(choice) - 1]
    if db:
        print(inspect_backup(database, source.name)["message"])
        if action == "4":
            return
    print("Origem", source)
    print("Destino", database if db else target)
    if input("Digite RESTAURAR para confirmar > ").strip() != "RESTAURAR":
        print("Operação cancelada.")
        return
    if db:
        with library.exclusive(database.with_suffix(".lock")):
            old = library.restore(database, source)
        print("Banco recuperado.")
    else:
        release, old = rollback(target, source)
        print("Versão recuperada", release)
    if old:
        print("Cópia preservada em", old)
