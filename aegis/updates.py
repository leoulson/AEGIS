"""Updates from the project's main branch. Optional detached manifest signature anchored outside the installation."""
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
import json
import subprocess
import ssl
from urllib.error import HTTPError
from pathlib import Path, PurePosixPath
import re
from stat import S_IFMT, S_IFREG
from threading import Lock, Thread
from time import monotonic
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import BadZipFile, ZipFile
from zlib import error as CompressionError

from . import __version__

ROOT = "https://raw.githubusercontent.com/leoulson/AEGIS/main/downloads/"
PACKAGE = "AEGIS-Linux-atualizado.zip"
LIMIT = 8 * 1024 * 1024
EXPANDED = 32 * 1024 * 1024
RETRY = 300
INTERVAL = 6 * 3600


PUBLIC_KEY = Path("/etc/aegis/update.pem")


def requires_signature():
    try:
        PUBLIC_KEY.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return True


class SignatureError(ValueError):
    pass


def verify_signature(raw, signature):
    if not 0 < len(signature) <= 1024:
        raise SignatureError("Assinatura inválida.")
    with TemporaryDirectory() as folder:
        manifest = Path(folder) / "update.json"
        detached = Path(folder) / "update.sig"
        manifest.write_bytes(raw)
        detached.write_bytes(signature)
        try:
            subprocess.run(["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-rawin",
                            "-inkey", str(PUBLIC_KEY), "-in", str(manifest), "-sigfile", str(detached)],
                           capture_output=True, check=True, timeout=10, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            raise SignatureError("A assinatura da atualização não pôde ser confirmada.") from None


def checked_manifest(download):
    raw = download("update.json", 4096)
    if requires_signature():
        try:
            verify_signature(raw, download("update.sig", 1024))
        except (OSError, HTTPException, ValueError) as exc:
            raise SignatureError("Assinatura ausente ou inválida. Atualização bloqueada.") from exc
    return available(raw)


def offline_update(folder):
    def read(name, limit):
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Arquivo ausente ou inválido — " + name)
        with path.open("rb") as stream:
            return stream.read(limit + 1)
    if not requires_signature():
        raise ValueError("Atualização por mídia requer chave pública configurada em /etc/aegis/update.pem.")
    info = checked_manifest(read)
    if not info:
        raise ValueError("A versão precisa ser mais recente que a instalada.")
    data = read(PACKAGE, info["size"])
    verify(data, info)
    return info["version"], data


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Redirecionamento inesperado.")


def fetch(name, limit, progress=None):
    with build_opener(NoRedirect()).open(ROOT + name, timeout=12) as response:
        if response.status != 200 or response.geturl() != ROOT + name:
            raise ValueError("Origem inesperada.")
        data = bytearray()
        while len(data) <= limit:
            chunk = response.read(min(16384, limit + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
            if progress:
                progress(len(data))
        if not data or len(data) > limit:
            raise ValueError("Tamanho inválido.")
        return bytes(data)


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"(0|[1-9]\d{0,5})(\.(0|[1-9]\d{0,5})){2}", value, re.ASCII):
        raise ValueError("Versão inválida.")
    return tuple(map(int, value.split(".")))


def available(raw):
    info = json.loads(raw)
    if (not isinstance(info, dict) or set(info) != {"version", "size", "sha256"}
            or type(info["size"]) is not int or not 0 < info["size"] <= LIMIT
            or not isinstance(info["sha256"], str)
            or not re.fullmatch("[0-9a-f]{64}", info["sha256"])):
        raise ValueError("Manifesto inválido.")
    return info if version(info["version"]) > version(__version__) else None


def members(archive):
    entries = archive.infolist()
    if len(entries) > 512 or sum(item.file_size for item in entries) > EXPANDED:
        raise ValueError("Pacote excede os limites.")
    seen = set()
    for item in entries:
        path = PurePosixPath(item.filename)
        if (not path.parts or path.is_absolute() or ".." in path.parts or "\\" in item.filename
                or str(path) != item.orig_filename or path in seen or item.flag_bits & 1
                or S_IFMT(item.external_attr >> 16) not in (0, S_IFREG)):
            raise ValueError("Entrada de pacote inválida.")
        seen.add(path)
    if not {"aegis-linux/aegis.py", "aegis/__init__.py", "aegis-linux/app/index.html"} <= set(archive.namelist()):
        raise ValueError("Aplicativo incompleto.")
    return entries


def verify(data, info):
    if len(data) != info["size"] or sha256(data).hexdigest() != info["sha256"]:
        raise ValueError("Arquivo divergente.")
    with ZipFile(BytesIO(data)) as archive:
        members(archive)
        if archive.testzip():
            raise ValueError("Falha na integridade do ZIP.")


def unpack(data, folder):
    """Map only runtime files into a private staging directory."""
    files = {}
    with ZipFile(BytesIO(data)) as archive:
        for entry in members(archive):
            path = PurePosixPath(entry.filename)
            if path.parts[0] == "aegis-linux":
                path = path.relative_to("aegis-linux")
                if str(path) not in ("aegis.py", "LEIA-ME.md", "origem.json") and path.parts[:1] != ("app",):
                    continue
            elif not ((path.parts[0] == "aegis" and path.suffix == ".py")
                      or (path.parts[0] == "content" and path.suffix == ".json")):
                continue
            destination = folder / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(archive.read(entry))
            files[str(path)] = destination
    return files


def history(state):
    try:
        rows = json.loads((state / "history.json").read_text(encoding="utf-8"))
        if isinstance(rows, list):
            return [r for r in rows[:20] if isinstance(r, dict) and set(r) == {"date", "version", "event"}
                    and all(isinstance(v, str) and len(v) < 100 for v in r.values())]
    except (OSError, ValueError, RecursionError):
        pass
    return []


def record(state, event, release):
    """Best effort, bounded and independent of application replacements."""
    try:
        state.mkdir(parents=True, exist_ok=True)
        item = dict(date=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    event=event, version=release)
        rows = [item, *history(state)[:19]]
        with TemporaryDirectory(dir=state) as folder:
            path = Path(folder) / "history.json"
            path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            path.replace(state / path.name)
    except OSError:
        pass  # A failed log write must not undo or prevent a successful update.


class Updater:
    """Manual checks are allowed from the extracted package. Automation belongs to the installation."""
    def __init__(self, state, installed, download=fetch):
        self.state = Path(state)
        self.installed = installed
        self.target_version = __version__ if installed else None
        self.blocked = ""
        self.auto = installed and (self.state / "auto").is_file()
        self.download = download
        self.transfer = None
        self.lock = Lock()
        self.busy = False
        self.deadline = 0
        self.generation = 0
        self.stopping = False
        self.github = "unknown"
        self.pending = None
        self.reopen = False
        self.retry = False
        self.next_check = 0
        self.message = "Selecione Atualizar AEGIS para consultar o GitHub."
        if installed and not history(self.state):
            record(self.state, "Versão em uso", __version__)
        if (self.state / "failed").exists():
            self.message = "Falha na última instalação. Confira o histórico, o espaço livre e as permissões."
            self.next_check = monotonic() + INTERVAL

    def can_install_local(self):
        return (not self.installed and not self.blocked and not requires_signature()
                and (not self.target_version or version(self.target_version) < version(__version__)))

    def request(self, action):
        with self.lock:
            if action not in ("status", "enable", "disable", "check", "cancel", "tick", "online",
                              "apply", "install-local"):
                raise ValueError("Ação inválida.")
            if self.busy and self.deadline and monotonic() >= self.deadline:
                self.generation += 1
                self.busy = False
                self.next_check = monotonic() + RETRY
                self.transfer = None
                record(self.state, "Tempo de consulta esgotado", __version__)
                self.message = "Tempo de consulta esgotado. Verifique a rede e tente novamente."
            if not self.stopping:
                if action == "online" and self.retry:
                    self.next_check = 0
                if action in ("enable", "disable"):
                    if not self.installed:
                        raise ValueError("Abra a versão instalada para alterar a automação.")
                    self.state.mkdir(parents=True, exist_ok=True)
                    flag = self.state / "auto"
                    if action == "enable":
                        flag.touch(exist_ok=True)
                        self.next_check = 0
                    else:
                        flag.unlink(missing_ok=True)
                        if self.retry:
                            self.message = "Nova tentativa automática desativada."
                        self.retry = False
                    self.auto = flag.exists()
                if action == "cancel" and self.busy:
                    self.generation += 1
                    self.busy = self.retry = False
                    self.transfer = None
                    self.next_check = monotonic() + INTERVAL
                    self.message = "Consulta cancelada. A versão atual foi mantida."
                    record(self.state, "Consulta cancelada", __version__)
                elif action == "cancel" and not self.busy and (self.pending or self.retry):
                    if self.pending:
                        record(self.state, "Instalação cancelada", self.pending[0])
                    self.message = "Instalação cancelada." if self.pending else "Nova tentativa cancelada."
                    self.retry = False
                    self.pending = None
                    self.transfer = None
                    self.next_check = monotonic() + INTERVAL
                if action in ("apply", "install-local"):
                    if (self.busy or self.blocked or (action == "apply" and not self.pending)
                            or (action == "install-local" and (self.pending or not self.can_install_local()))):
                        raise ValueError("Não há instalação disponível.")
                    self.reopen = True
                    self.stopping = True
                    self.message = "Instalação confirmada. Se a janela permanecer aberta, feche com Alt+F4. O AEGIS será reaberto."
                due = (self.auto or self.retry) and monotonic() >= self.next_check
                if not self.stopping and not self.busy and not self.pending and (action == "check" or
                        (action in ("tick", "enable", "online") and due)):
                    self.busy = True
                    self.transfer = None
                    self.deadline = monotonic() + 75
                    self.generation += 1
                    self.message = "Consultando o GitHub…"
                    try:
                        Thread(target=self._check, args=(self.generation,), daemon=True).start()
                    except RuntimeError:
                        self.busy = False
                        self.message = "Não foi possível iniciar a consulta. Tente novamente."
            return dict(enabled=not self.stopping, installed=self.installed, target=self.target_version,
                        local=self.can_install_local(), blocked=self.blocked, reopen=self.reopen,
                        transfer=self.transfer, auto=self.auto, busy=self.busy, history=history(self.state), github=self.github,
                        pending=bool(self.pending), release=self.pending[0] if self.pending else None,
                        retry=self.retry, message=self.message, version=__version__)

    def finish(self):
        # Freeze the decision before leaving the loopback session. Late downloads cannot install.
        with self.lock:
            self.generation += 1
            self.stopping = True
            if self.reopen or (self.installed and self.pending):
                return self.pending, self.reopen
            return None, False

    def _check(self, generation=None):
        pending = None
        github = "unavailable"
        info = None
        message = "Falha na verificação. A versão atual foi mantida."
        retry = False
        try:
            info = checked_manifest(self.download)
            github = "connected"
            if info is None:
                message = f"Nenhuma versão mais recente no GitHub para a v{__version__}."
            elif not self.installed and self.target_version and version(info["version"]) <= version(self.target_version):
                message = f"A versão instalada já é a v{self.target_version}. Abra o AEGIS pelo menu do Linux."
            elif self.blocked:
                message = f"Versão {info['version']} disponível. Confira a instalação local."
            else:
                with self.lock:
                    if generation is not None and generation != self.generation:
                        return
                    self.message = "Baixando e verificando a versão " + info["version"] + "…"
                start = monotonic()
                def progress(received):
                    with self.lock:
                        if generation is not None and generation != self.generation:
                            raise InterruptedError("Consulta encerrada.")
                        self.transfer = dict(received=received, total=info["size"],
                                             rate=int(received / max(.001, monotonic() - start)))

                progress(0)
                if self.download is fetch:
                    data = fetch(PACKAGE, info["size"], progress)
                else:
                    data = self.download(PACKAGE, info["size"])
                progress(len(data))
                verify(data, info)
                pending = (info["version"], data)
                message = "Versão " + info["version"] + " verificada. " + (
                    "Será instalada ao fechar normalmente. Você também pode instalar e reabrir agora."
                    if self.installed else "Confirme a instalação no Linux. A pasta extraída será preservada.")
        except SignatureError as error:
            github = "rejected"
            message = str(error)
        except (OSError, HTTPException) as error:
            github = "unavailable"
            retry = True
            reason = getattr(error, "reason", error)
            if isinstance(reason, ssl.SSLCertVerificationError):
                message = "Certificado HTTPS não validado. Confira data, hora e certificados do Linux."
            elif isinstance(error, HTTPError):
                message = f"Falha HTTP {error.code} ao consultar o GitHub."
            else:
                message = "GitHub indisponível. Confira a conexão com a internet."
            message += " Nova tentativa em 5 minutos com o aplicativo aberto."
        except (ValueError, RecursionError, BadZipFile, RuntimeError, CompressionError, EOFError):
            github = "invalid"
            message = "Pacote inválido ou incompleto. A versão atual foi mantida."
        finally:
            with self.lock:
                if generation is None or generation == self.generation:
                    if pending:
                        record(self.state, "Pacote verificado", pending[0])
                    else:
                        self.transfer = None
                        events = {"invalid": "Pacote rejeitado", "rejected": "Assinatura rejeitada",
                                  "unavailable": message.split(".")[0]}
                        if github in events:
                            record(self.state, events[github], info["version"] if info else __version__)
                    self.github = github if github in ("connected", "unavailable") else "unknown"
                    self.busy = False
                    self.message = message
                    self.pending = pending
                    self.retry = retry
                    self.next_check = monotonic() + (RETRY if retry else INTERVAL)
