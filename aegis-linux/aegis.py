#!/usr/bin/env python3
"""AEGIS Linux launcher."""
import argparse
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import sqlite3
import tempfile
import time
from uuid import uuid4
from hashlib import sha256

ROOT = Path(__file__).resolve().parent
BASE = ROOT if (ROOT / "aegis/__init__.py").exists() else ROOT.parent
sys.path.insert(0, str(BASE))
from aegis import __version__, device, library, local, updates, recovery, integrity, wifi, readiness, control, startup

APP_ID = "aegis-prototipo"
BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")


def locations():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    if not data.is_absolute() or not config.is_absolute():
        raise RuntimeError("XDG_DATA_HOME e XDG_CONFIG_HOME devem ser caminhos absolutos.")
    return data / APP_ID, data / "applications" / (APP_ID + ".desktop"), config / "autostart" / (APP_ID + ".desktop")


def browser_path():
    if startup.view() == "native":
        try:
            import gi
            gi.require_version("Gtk", "3.0")
            return "GTK3"
        except (ValueError, ImportError):
            return None
    if startup.view() == "webkit":
        try:
            import gi
            gi.require_version("Gtk", "3.0")
            gi.require_version("WebKit2", "4.1")
            return "WebKitGTK"
        except (ValueError, ImportError):
            pass
    for name in BROWSERS:
        path = shutil.which(name)
        if path:
            try:
                probe = subprocess.run([path, "--version"], timeout=5, capture_output=True)
                if probe.returncode == 0 and b"chrom" in probe.stdout.lower():
                    return path
            except (OSError, subprocess.TimeoutExpired):
                continue
    return None


def require_linux():
    if platform.system() != "Linux":
        raise RuntimeError("Execute esta operação no Linux. No Windows, abra app/index.html para ver a interface.")
    if os.geteuid() == 0:
        raise RuntimeError("Execute com seu usuário normal, sem sudo.")


def desktop_arg(value):
    """Escape an Exec argument at the Desktop Entry string and quoting levels."""
    value = str(value)
    if any(ord(c) < 32 for c in value):
        raise RuntimeError("Caminho com caractere de controle não suportado.")
    value = value.replace("%", "%%")
    escaped = "".join("\\" + c if c in '\\"`$' else c for c in value)
    return '"' + escaped.replace("\\", "\\\\") + '"'


def desktop_entry(root, kiosk=False):
    args = [sys.executable, str(root / "aegis.py")]
    if kiosk:
        args.append("--kiosk")
    return ("[Desktop Entry]\nType=Application\nName=AEGIS — Protótipo\n"
            "Comment=Biblioteca AEGIS: interface de demonstração local\n"
            "Exec=" + " ".join(desktop_arg(arg) for arg in args) + "\n"
            "Icon=accessories-dictionary\nTerminal=false\nCategories=Education;\n"
            "X-AEGIS-Prototype=true\n")


def payload():
    files = {name: ROOT / name for name in ("aegis.py", "LEIA-ME.md", "origem.json")}
    for name in (*local.ASSETS, "vendor/LICENSE-lucide"):
        files["app/" + name] = ROOT / "app" / name
    for name in ("__init__.py", "__main__.py", "library.py", "local.py", "cards.py", "lookup.py", "updates.py", "device.py",
                 "study.py", "recovery.py", "integrity.py", "wifi.py", "readiness.py", "control.py", "desktop.py",
                 "native.py", "medication.py", "startup.py", "reader.py", "panel.py", "dashboard.py", "visual.py",
                 "settings.py", "network_page.py", "hardware_page.py", "hardware.py", "artwork.py", "reading_tools.py", "reviews.py",
                 "learning.py", "notebook.py", "practice.py", "questions.py", "more_questions.py", "clinical.py", "workbench.py"):
        files["aegis/" + name] = BASE / "aegis" / name
    files["content/demo.json"] = library.DEMO
    for source in library.BUNDLED:
        files[source.relative_to(BASE).as_posix()] = source
    return files


def stage(folder, target, files=None, version=__version__):
    hashes = {}
    for name, source in (payload() if files is None else files).items():
        destination = folder / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        hashes[name] = sha256(destination.read_bytes()).hexdigest()
    manifest = {"version": version, "files": hashes}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    command = shlex.join([sys.executable, str(target / "aegis.py"), "--kiosk"])
    (folder / "inicio-labwc.txt").write_text(command + " &\n", encoding="utf-8")
    probe = subprocess.run([sys.executable, "-I", "-B", str(folder / "aegis.py"), "--version"],
                           check=True, timeout=15, capture_output=True, text=True)
    if probe.stdout.strip() != version:
        raise RuntimeError("A versão do aplicativo diverge do manifesto.")


def managed_version(target, menu):
    if target.is_symlink() or menu.is_symlink():
        raise RuntimeError("Destino simbólico. Instalação cancelada.")
    if not target.exists() and not menu.exists():
        return None
    if not (target / "aegis.py").is_file() or not menu.is_file():
        raise RuntimeError("Instalação ou atalho incompleto. Confira o diretório e o menu do Linux.")
    entry = menu.read_text(encoding="utf-8")
    if "X-AEGIS-Prototype=true" not in entry.splitlines() or desktop_arg(target / "aegis.py") not in entry:
        raise RuntimeError("Atalho de instalação desconhecido.")
    try:
        manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
        release = manifest["version"]
        updates.version(release)
        return release
    except (KeyError, OSError, ValueError, TypeError, RecursionError):
        raise RuntimeError("Manifesto local inválido. Confira a instalação em Recuperação.") from None


def install(upgrade=False, database=None, pending=None):
    require_linux()
    if not browser_path():
        raise RuntimeError("Instale um Chromium/Chrome funcional.")
    target, menu, _ = locations()
    if target.is_symlink() or menu.is_symlink():
        raise RuntimeError("Destino simbólico. Instalação cancelada.")
    if upgrade:
        if (pending is None and ROOT == target.resolve()) or not (target / "aegis.py").is_file():
            raise RuntimeError("Execute --upgrade a partir da nova cópia, com o AEGIS já instalado.")
        if ("X-AEGIS-Prototype=true" not in menu.read_text(encoding="utf-8").splitlines()
                or desktop_arg(target / "aegis.py") not in menu.read_text(encoding="utf-8")):
            raise RuntimeError("Atalho de instalação desconhecido.")
    elif target.exists() or menu.exists():
        raise RuntimeError("Instalação existente. Use --upgrade para atualizar.")
    target.parent.mkdir(parents=True, exist_ok=True)
    menu.parent.mkdir(parents=True, exist_ok=True)
    database = database or library.DB_DEFAULT
    size = (updates.staging_bytes(pending[1]) if pending is not None
            else sum(source.stat().st_size for source in payload().values()))
    updates.require_space(target.parent, size, database)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch) / "release"
        version = __version__
        if pending is None:
            stage(staged, target)
        else:
            version, data = pending
            if updates.version(version) <= updates.version(__version__):
                raise RuntimeError("A atualização exige uma versão superior.")
            files = updates.unpack(data, Path(scratch) / "incoming")
            stage(staged, target, files, version)
            subprocess.run([sys.executable, "-I", "-B", str(staged / "aegis.py"),
                            "--db", str(database), "--check"], check=True, timeout=45, capture_output=True)
        if database.exists():
            from aegis import study
            backup = study.backup_before_update(database)
            recovery.require_auto_backup(database, backup)
            print("Backup do acervo em", backup)
        if upgrade:
            previous = target.with_name(target.name + "-anterior-" + uuid4().hex)
            recovery.arm(staged, previous, target)
            recovery.exchange(staged, target, previous)
            print("Instalação anterior em", previous)
        else:
            with menu.open("x", encoding="utf-8", newline="\n") as stream:
                try:
                    stream.write(desktop_entry(target))
                    stream.flush()
                    staged.rename(target)
                except OSError:
                    menu.unlink()
                    raise
    updates.record(target.parent / (APP_ID + "-updates"),
                   "Atualização instalada" if upgrade else "Instalação inicial", version)
    print("AEGIS", version, "instalado em", target)


def autostart(enable):
    require_linux()
    target, _, entry = locations()
    if entry.is_symlink():
        raise RuntimeError("A entrada de inicialização é um link simbólico; nada foi alterado.")
    if enable:
        labwc_path = entry.parent.parent / "labwc" / "autostart"
        if labwc_path.exists() and str(target / "aegis.py") in labwc_path.read_text(encoding="utf-8"):
            raise RuntimeError("Desative o início labwc antes de ativar XDG.")
        if not (target / "aegis.py").is_file():
            raise RuntimeError("Execute --install antes de ativar a inicialização automática.")
        if entry.exists():
            raise RuntimeError("Já existe uma entrada de inicialização AEGIS; nada foi substituído.")
        content = desktop_entry(target, kiosk=True)
        entry.parent.mkdir(parents=True, exist_ok=True)
        with entry.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        print("Entrada XDG criada:", entry)
        print("Será usada após login em desktops compatíveis com XDG Autostart.")
    elif entry.exists():
        if "X-AEGIS-Prototype=true" not in entry.read_text(encoding="utf-8").splitlines():
            raise RuntimeError("A entrada não foi identificada como deste protótipo; nada foi removido.")
        entry.unlink()
        print("Inicialização XDG do protótipo desativada.")
    else:
        print("Não há entrada XDG deste protótipo para desativar.")


def labwc(enable):
    """Maintain only the marked line in the user's compositor configuration."""
    require_linux()
    target, _, xdg = locations()
    config = xdg.parent.parent / "labwc" / "autostart"
    if config.is_symlink():
        raise RuntimeError("Configuração labwc simbólica. Edição cancelada.")
    marker = " # AEGIS-autostart"
    content = config.read_text(encoding="utf-8") if config.exists() else ""
    lines = content.splitlines(keepends=True)
    kept = [line for line in lines if not line.rstrip().endswith(marker)]
    if enable:
        if xdg.exists():
            raise RuntimeError("Desative o início XDG antes de ativar labwc.")
        if not (target / "aegis.py").is_file():
            raise RuntimeError("Execute --install primeiro.")
        if any(str(target / "aegis.py") in line for line in kept):
            raise RuntimeError("Já existe uma entrada manual no labwc.")
        command = shlex.join([sys.executable, str(target / "aegis.py"), "--kiosk"])
        if kept and not kept[-1].endswith("\n"):
            kept.append("\n")
        kept.append(command + " &" + marker + "\n")
    elif kept == lines:
        return
    config.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=config.parent) as folder:
        new = Path(folder) / "autostart"
        new.write_text("".join(kept), encoding="utf-8")
        if config.exists():
            shutil.copymode(config, new)
        os.replace(new, config)
    print("Configuração labwc atualizada em", config)


def command(root, browser, kiosk, profile, url=None):
    entry = root / "app/index.html"
    if not entry.is_file():
        raise RuntimeError("Interface app/index.html não encontrada.")
    url = url or entry.as_uri()
    if browser == "WebKitGTK":
        return [sys.executable, str(BASE / "aegis/desktop.py"), url, "kiosk" if kiosk else "window"]
    args = [browser, "--user-data-dir=" + str(profile), "--no-first-run", "--no-default-browser-check"]
    if kiosk:
        args += ["--kiosk", url]
    else:
        args += ["--app=" + url, "--start-maximized"]
    return args


def temperature():
    try:
        return round(int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
    except (ValueError, OSError):
        return None


def diagnostics(database, validated=None, step=None):
    errors = []
    browser = browser_path()
    graphical = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    if not graphical:
        errors.append("Sessão gráfica ausente")
    if not browser:
        errors.append("Interface gráfica selecionada indisponível. Verifique GTK ou o navegador.")
    if platform.system() != "Linux" or sys.version_info < (3, 9) or getattr(os, "geteuid", lambda: 0)() == 0:
        errors.append("Use Linux, Python 3.9+ e usuário comum")
    files = payload()
    packages = {}
    audit = {}
    try:
        if step:
            total = len(library.BUNDLED)
            packages = integrity.load_all(library.BUNDLED, lambda n: step(
                n / (total + 4), f"Pacotes verificados · {n} de {total}"))
        else:
            packages = integrity.load_all(library.BUNDLED)
        if validated is not None:
            validated.update(packages)
    except ValueError as error:
        errors.append(str(error))
    try:
        manifest = ROOT / "manifest.json"
        hashes = {}
        if ROOT == BASE:
            hashes = json.loads(manifest.read_text(encoding="utf-8"))["files"]
        for name, path in files.items():
            if path in packages:  # integrity.load_all has already checked these same bytes.
                continue
            if not path.is_file() or (ROOT == BASE and sha256(path.read_bytes()).hexdigest() != hashes.get(name)):
                errors.append("Reinstale o pacote AEGIS — " + name)
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        errors.append("Falha ao verificar o manifesto da instalação")
    if step and not errors:
        step((total + 1) / (total + 4), "Conferindo o banco de estudos…")
    count = None
    state = "Inicialização pendente"
    if database.exists():
        try:
            count = library.inspect_db(database, packages=packages, report=audit)
            state = "Verificado" if packages else "Verificação incompleta"
            if audit["pending"]:
                state = "Pacotes pendentes"
            elif audit["external"]:
                state = "Com edições externas"
        except (sqlite3.Error, ValueError, OSError) as error:
            state = "Falha de leitura ou integridade"
            errors.append(f"Verifique o acervo ou use --restore ({error})")
    base = next(p for p in database.parents if p.exists())
    if not os.access(base, os.W_OK) or (database.exists() and not os.access(database, os.W_OK)):
        errors.append("Sem permissão de escrita no acervo")
    try:
        memory = next(int(line.split()[1]) // 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                      if line.startswith("MemAvailable:"))
    except (OSError, ValueError, StopIteration, IndexError):
        memory = None
    return {"dispositivo": readiness.hardware(), "versao": __version__, "sistema": platform.system(), "arquitetura": platform.machine(),
            "python": platform.python_version(), "navegador": browser,
            "sessao_grafica_linux": graphical, "interface_encontrada": (ROOT / "app/index.html").is_file(),
            "acervo": state, "pacotes": audit, "documentos": count, "temperatura_c": temperature(),
            "memoria_livre_mib": memory, "disco_livre_mib": shutil.disk_usage(base).free // 1048576,
            "erros": errors}


def prepare_updater(target, menu, database=None):
    installed = ROOT == target.resolve()
    updater = updates.Updater(target.parent / (APP_ID + "-updates"), installed, database=database)
    try:
        updater.target_version = managed_version(target, menu)
        if installed and updater.target_version != __version__:
            raise RuntimeError("A versão em execução diverge da instalação. Reinicie o AEGIS.")
    except (OSError, ValueError, RuntimeError) as error:
        updater.blocked = str(error)
    return updater


def finish_update(updater, database):
    pending, reopen = updater.finish()
    if not pending and not reopen:
        return False
    # GTK has stopped pulsing. The staged --check may take 45 s on its own.
    # VERIFY gives the install a bounded 120 s even with the 0.4.3 supervisor.
    watched = os.getenv("AEGIS_WATCH") == "1"
    if watched:
        startup.mark("VERIFY")
    target, menu, _ = locations()
    updater.state.mkdir(parents=True, exist_ok=True)
    marker = updater.state / "failed"
    marker.touch()
    release = pending[0] if pending else __version__
    try:
        with library.exclusive(database.with_suffix(".lock")):
            existing = managed_version(target, menu)
            if existing != updater.target_version:
                raise RuntimeError("A instalação mudou. Reabra o AEGIS e tente novamente.")
            if existing and updates.version(existing) >= updates.version(release):
                raise RuntimeError("A versão instalada já é igual ou mais recente.")
            if pending is None and updates.requires_signature():
                raise RuntimeError("Esta instalação exige um pacote assinado.")
            install(existing is not None, database, pending)
    except Exception:
        updates.record(updater.state, "Falha na instalação", release)
        raise
    marker.unlink(missing_ok=True)
    if watched:
        # A clean exit must end on READY. A replacement process must earn
        # READY again after exec and its first frame.
        startup.mark("APP" if reopen else "READY")
    return reopen


def launch(kiosk, database, trial=None):
    started = time.monotonic()
    require_linux()
    startup.mark("VERIFY")
    step = None
    if startup.view() == "native" and os.getenv("AEGIS_STAGE") and browser_path() == "GTK3":
        from aegis import native
        step = native.splash()
    validated = {}
    report = diagnostics(database, validated, step)
    if report["erros"]:
        raise RuntimeError(" | ".join(report["erros"]))
    if step:
        step(1 - 2 / (len(library.BUNDLED) + 4), "Preparando a pesquisa local…")
    # Use the packages and integrity check from this same launch, then release them.
    count = library.prepare(database, bundled=library.BUNDLED, validated=validated or None)
    if not report.setdefault("pacotes", {}) or report["pacotes"]["pending"]:
        library.inspect_db(database, packages=validated or None, report=report["pacotes"])
    validated.clear()
    audit = report["pacotes"]
    state = "Pacotes pendentes" if audit["pending"] else (
        "Com edições externas" if audit["external"] else "Verificado")
    report.update(documentos=count, acervo=state)
    elapsed = round((time.monotonic() - started) * 1000)
    initial = [report]

    def status():
        if initial and trial and trial["source"]:
            (target / "first-start.json").unlink(missing_ok=True)
            trial["source"] = None
            updates.record(updater.state, "Inicialização confirmada", __version__)
        current = initial.pop() if initial else diagnostics(database)
        current["preparo_ms"] = elapsed
        return current

    target, menu, _ = locations()
    profile = target.parent / (APP_ID + "-perfil")
    profile.mkdir(parents=True, exist_ok=True)
    updater = prepare_updater(target, menu, database)
    if report["navegador"] == "GTK3":
        startup.mark("GTK")
        from aegis import native

        if step:
            step(1 - 1 / (len(library.BUNDLED) + 4), "Abrindo a biblioteca…")
            step(1, "")

        def ready():
            status()
            startup.mark("READY")

        native.main(database, updater, ready, kiosk)
    else:
        startup.mark("WEB")
        with local.session(ROOT / "app", database, status, updater, device.Power(updater), wifi.Wifi(), control.Controls(database)) as url:
            args = command(ROOT, report["navegador"], kiosk, profile, url)
            attempts = 3 if kiosk else 1
            for attempt in range(attempts):
                result = subprocess.call(args)
                if result == 0:
                    break
                print("Interface encerrou com código", result, file=sys.stderr)
                if attempt + 1 < attempts:
                    time.sleep(2)
            else:
                raise RuntimeError("Falha ao abrir o AEGIS. Execute --check e verifique o registro do Linux.")
    if finish_update(updater, database):
        # exec closes the non-inheritable session lock. The new launcher acquires it afresh.
        args = [sys.executable, str(target / "aegis.py"), "--db", str(database)]
        if kiosk:
            args.append("--kiosk")
        os.execv(sys.executable, args)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--db", type=Path, default=library.DB_DEFAULT)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Diagnóstico sem alterar arquivos")
    group.add_argument("--verify-library", action="store_true",
                       help="Confere fichas e fontes offline, sem precisar de sessão gráfica")
    group.add_argument("--device-report", action="store_true", help="Diagnóstico Linux sem interface gráfica")
    group.add_argument("--export-review", type=Path, help="Cria CSV para revisão clínica dos pacotes incluídos")
    group.add_argument("--update-from", type=Path, help="Diretório com ZIP, manifesto e assinatura")
    group.add_argument("--install", action="store_true", help="Instala o protótipo para o usuário atual")
    group.add_argument("--enable-autostart", action="store_true", help="Ativa início após login via XDG")
    group.add_argument("--disable-autostart", action="store_true", help="Desativa início via XDG")
    group.add_argument("--enable-labwc", action="store_true", help="Ativa início no labwc")
    group.add_argument("--disable-labwc", action="store_true", help="Desativa início no labwc")
    group.add_argument("--kiosk", action="store_true", help="Abre em tela cheia; Alt+F4 para sair")
    group.add_argument("--upgrade", action="store_true", help="Atualiza a instalação por usuário")
    group.add_argument("--backup", type=Path, help="Exporta o banco para um arquivo novo")
    group.add_argument("--restore", type=Path, help="Recupera o banco e preserva o anterior")
    group.add_argument("--recovery", action="store_true", help="Menu de recuperação offline no terminal")
    args = parser.parse_args()
    if (args.restore or args.recovery) and args.db.is_symlink():
        raise ValueError("Use o caminho real do banco para recuperar os dados.")
    database = args.db.resolve()
    if args.device_report:
        report = diagnostics(database)
        report["dispositivo"] = readiness.survey()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    if args.export_review:
        readiness.export_review(args.export_review)
        print("Planilha para revisão criada em", args.export_review)
        return 0
    if args.verify_library:
        report = {}
        try:
            count = library.inspect_db(database, report=report)
        except (ValueError, sqlite3.Error, OSError) as error:
            print(json.dumps(dict(report, erro=str(error)), ensure_ascii=False, indent=2))
            return 1
        print(json.dumps(dict(report, documentos=count), ensure_ascii=False, indent=2))
        return int(bool(report["pending"] or report["external"]))
    if args.check:
        report = diagnostics(database)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return int(bool(report["erros"]))
    require_linux()
    target, _, _ = locations()
    with library.exclusive(target.parent / (APP_ID + ".lock")):
        if args.recovery:
            recovery.menu(target, database)
        elif args.update_from:
            if ROOT != target.resolve():
                raise RuntimeError("Execute --update-from pelo lançador já instalado.")
            with library.exclusive(database.with_suffix(".lock")):
                install(True, database, updates.offline_update(args.update_from))
        elif args.install or args.upgrade:
            if args.upgrade and updates.requires_signature():
                raise RuntimeError("Use o lançador instalado com --update-from e o pacote assinado.")
            with library.exclusive(database.with_suffix(".lock")):
                install(args.upgrade, database)
        elif args.enable_autostart or args.disable_autostart:
            autostart(args.enable_autostart)
        elif args.enable_labwc or args.disable_labwc:
            labwc(args.enable_labwc)
        elif args.backup:
            if args.backup.exists() or args.backup.is_symlink():
                raise RuntimeError("Escolha um arquivo novo para o backup.")
            library.snapshot(database, args.backup)
            print("Backup verificado em", args.backup)
        elif args.restore:
            with library.exclusive(database.with_suffix(".lock")):
                previous = library.restore(database, args.restore)
            print("Banco restaurado em", database)
            if previous:
                print("Cópia anterior em", previous)
        else:
            trial = {"source": None}
            state = target.with_name(target.name + "-updates")
            if ROOT == target.resolve() and not target.is_symlink():
                try:
                    trial["source"] = recovery.trial_source(target, __version__)
                except (ValueError, TypeError, KeyError, OSError, RecursionError):
                    updates.record(state, "Falha na conferência da cópia anterior", __version__)
            try:
                return launch(args.kiosk, database, trial)
            except (RuntimeError, OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
                print("Falha na sessão.", error, file=sys.stderr)
                updates.record(state, "Falha na sessão · " + type(error).__name__, __version__)
                if trial["source"] and browser_path() and (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
                    # A failed first startup must never overwrite the user's database.
                    release, _ = recovery.rollback(target, trial["source"])
                    print("Versão recuperada", release, file=sys.stderr)
                    restart = [sys.executable, str(target / "aegis.py"), "--db", str(database)]
                    if args.kiosk:
                        restart.append("--kiosk")
                    os.execv(sys.executable, restart)
                print("Recuperação offline:", shlex.join([sys.executable, str(ROOT / "aegis.py"),
                                                         "--db", str(database), "--recovery"]), file=sys.stderr)
                if not os.getenv("AEGIS_STAGE") and sys.stdin and sys.stdin.isatty() and input("Abrir recuperação? [s/N] ").strip().lower() == "s":
                    recovery.menu(target, database)
                return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, ValueError, sqlite3.Error, subprocess.SubprocessError, EOFError, updates.BadZipFile, updates.CompressionError, RecursionError) as error:
        print("AEGIS:", error, file=sys.stderr)
        sys.exit(1)
