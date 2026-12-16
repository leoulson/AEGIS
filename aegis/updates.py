"""Updates from the project's main branch. HTTPS is the trust boundary."""
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
import json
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


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Redirecionamento inesperado.")


def fetch(name, limit):
    with build_opener(NoRedirect()).open(ROOT + name, timeout=12) as response:
        if response.status != 200 or response.geturl() != ROOT + name:
            raise ValueError("Origem inesperada.")
        data = response.read(limit + 1)
        if not data or len(data) > limit:
            raise ValueError("Tamanho inválido.")
        return data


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


class Updater:
    """One worker per launcher. No network access until the user opts in."""
    def __init__(self, state, installed, download=fetch):
        self.state = Path(state)
        self.enabled = installed
        self.auto = installed and (self.state / "auto").is_file()
        self.download = download
        self.lock = Lock()
        self.busy = False
        self.pending = None
        self.retry = False
        self.next_check = 0
        self.message = "A consulta usa a internet. A instalação ocorre ao fechar o aplicativo."
        if not installed:
            self.message = "Abra o AEGIS instalado pelo menu do Linux para atualizar. Na primeira instalação, use --install."
        elif (self.state / "failed").exists():
            self.message = "Falha na última instalação. Verifique o espaço livre e tente novamente."
            self.next_check = monotonic() + INTERVAL

    def request(self, action):
        with self.lock:
            if action not in ("status", "enable", "disable", "check", "cancel", "tick"):
                raise ValueError("Ação inválida.")
            if self.enabled:
                if action in ("enable", "disable"):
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
                if action == "cancel" and (self.pending or self.retry):
                    self.retry = False
                    self.pending = None
                    self.message = "Instalação cancelada."
                    self.next_check = monotonic() + INTERVAL
                due = (self.auto or self.retry) and monotonic() >= self.next_check
                if not self.busy and not self.pending and (action == "check" or
                        (action in ("tick", "enable") and due)):
                    self.busy = True
                    self.message = "Consultando o GitHub…"
                    Thread(target=self._check, daemon=True).start()
            return dict(enabled=self.enabled, auto=self.auto, busy=self.busy,
                        pending=bool(self.pending), retry=self.retry, message=self.message, version=__version__)

    def _check(self):
        pending = None
        message = "Falha na verificação. A versão atual foi mantida."
        retry = False
        try:
            info = available(self.download("update.json", 4096))
            if info is None:
                message = "Nenhuma versão mais recente na main."
            else:
                with self.lock:
                    self.message = "Baixando e verificando a versão " + info["version"] + "…"
                data = self.download(PACKAGE, info["size"])
                verify(data, info)
                pending = (info["version"], data)
                message = ("Versão " + info["version"] + " verificada. Feche normalmente (Alt+F4) "
                           "para instalar. Depois, abra o AEGIS novamente.")
        except (OSError, HTTPException):
            retry = True
            message = "GitHub indisponível. Nova tentativa em 5 minutos com o aplicativo aberto."
        except (ValueError, RecursionError, BadZipFile, RuntimeError, CompressionError, EOFError):
            message = "Pacote inválido ou incompleto. A versão atual foi mantida."
        finally:
            with self.lock:
                self.busy = False
                self.message = message
                self.pending = pending
                self.retry = retry
                self.next_check = monotonic() + (RETRY if retry else INTERVAL)
