"""Offline Linux recovery menu. Run it from a healthy package if the installed code is broken."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from . import library, updates, integrity


def candidates(parent, pattern, directories):
    items = [p for p in parent.glob(pattern) if not p.is_symlink()
             and (p.is_dir() if directories else p.is_file())]
    return sorted(items, key=lambda p: p.stat().st_mtime, reverse=True)


def verified_copy(source, destination):
    manifest = source / "manifest.json"
    if manifest.is_symlink():
        raise ValueError("Manifesto inválido.")
    raw = manifest.read_bytes()
    data = json.loads(raw)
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
        required.update({"app/brand.png", "app/brand-light.png"})
    if not required <= files.keys():
        raise ValueError("Aplicativo incompleto.")
    for name, expected in files.items():
        rel = Path(name)
        if (rel.is_absolute() or ".." in rel.parts or not rel.parts
                or (source / rel).resolve() != source.resolve() / rel):
            raise ValueError("Caminho inválido no manifesto.")
        contents = (source / rel).read_bytes()
        if sha256(contents).hexdigest() != expected:
            raise ValueError("Arquivo danificado. Confira " + name)
        path = destination / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(contents)
    (destination / "manifest.json").write_bytes(raw)
    return data["version"]


def rollback(target, source):
    prefix = target.name + "-anterior-"
    if (source.parent != target.parent or not source.name.startswith(prefix)
            or source.is_symlink() or target.is_symlink() or not source.is_dir()):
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
            target.rename(old)
        try:
            staged.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
    updates.record(state, "Versão recuperada", release)
    return release, old if old.exists() else None


def arm(staged, previous, target):
    """Tie one startup attempt to the exact installation being replaced."""
    info = dict(previous=previous.name, digest=sha256((target / "manifest.json").read_bytes()).hexdigest())
    (staged / "first-start.json").write_text(json.dumps(info), encoding="utf-8")


def trial_source(target, release):
    trial = target / "first-start.json"
    if trial.is_file():
        info = json.loads(trial.read_bytes())
        source = target.parent / info["previous"]
        if (source.parent != target.parent or not source.name.startswith(target.name + "-anterior-")
                or source.is_symlink() or sha256((source / "manifest.json").read_bytes()).hexdigest() != info["digest"]):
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
    if action not in ("1", "2"):
        return
    db = action == "1"
    options = (candidates(database.parent, "backup-*.sqlite3", False) if db
               else candidates(target.parent, target.name + "-anterior-*", True))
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
