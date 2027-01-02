"""Updates from the project's main branch. Optional detached manifest signature anchored outside the installation."""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
import json
import os
import subprocess
import ssl
from urllib.error import HTTPError
from pathlib import Path, PurePosixPath
import re
from shutil import copyfileobj, disk_usage
from stat import S_IFMT, S_IFREG
from threading import Lock, Thread
from time import monotonic
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED
from zlib import error as CompressionError

from . import __version__

ROOT = "https://raw.githubusercontent.com/leoulson/AEGIS/main/downloads/"
PACKAGE = "AEGIS-Linux-atualizado.zip"
LIMIT = 8 * 1024 * 1024
EXPANDED = 32 * 1024 * 1024
RETRY = 300
INTERVAL = 6 * 3600


PUBLIC_KEY = Path("/etc/aegis/update.pem")
CHUNK = 64 * 1024
# RFC 8410, sections 3 and 4: canonical DER SubjectPublicKeyInfo for Ed25519.
ED25519_PREFIX = bytes.fromhex("302a300506032b6570032100")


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


def trusted_key():
    """Snapshot the locally provisioned public key, never a key from the package."""
    if not requires_signature():
        return None
    try:
        # Inspect the opened file, even if provisioning replaced the path after lstat.
        fd = os.open(PUBLIC_KEY, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            attrs = os.fstat(fd)
            if S_IFMT(attrs.st_mode) != S_IFREG or attrs.st_mode & 0o022:
                raise SignatureError("Confira o arquivo e as permissões da chave de atualização.")
            key = stream.read(4097)
            current = PUBLIC_KEY.lstat()
            if (not os.path.samestat(attrs, current) or attrs.st_ctime_ns != current.st_ctime_ns):
                raise SignatureError("Chave alterada durante a leitura. Tente novamente.")
    except OSError:
        raise SignatureError("Não foi possível ler a chave de atualização.") from None
    if not 0 < len(key) <= 4096:
        raise SignatureError("Chave pública de atualização inválida.")
    return key


def verify_signature(raw, signature, *, key=None):
    if key is None:
        key = trusted_key()
    if key is None or len(signature) != 64 or not 0 < len(raw) <= 4096:
        raise SignatureError("Assinatura inválida.")
    with TemporaryDirectory() as folder:
        manifest = Path(folder) / "update.json"
        detached = Path(folder) / "update.sig"
        public = Path(folder) / "public.der"
        manifest.write_bytes(raw)
        detached.write_bytes(signature)
        try:
            der = subprocess.run(["/usr/bin/openssl", "pkey", "-pubin", "-outform", "DER"],
                                 input=key, capture_output=True, check=True, timeout=10).stdout
            if len(der) != len(ED25519_PREFIX) + 32 or not der.startswith(ED25519_PREFIX):
                raise SignatureError("A chave de atualização precisa ser Ed25519.")
            public.write_bytes(der)
            subprocess.run(["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-rawin",
                            "-keyform", "DER", "-inkey", str(public), "-in", str(manifest),
                            "-sigfile", str(detached)],
                           capture_output=True, check=True, timeout=10, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            raise SignatureError("A assinatura da atualização não pôde ser confirmada.") from None


def _manifest(download, key):
    raw = download("update.json", 4096)
    if key is not None:
        try:
            verify_signature(raw, download("update.sig", 64), key=key)
        except (OSError, HTTPException, ValueError) as exc:
            raise SignatureError("Assinatura ausente ou inválida. Atualização bloqueada.") from exc
    if trusted_key() != key:
        raise SignatureError("A chave mudou durante a consulta. Consulte novamente.")
    return available(raw)


def checked_manifest(download):
    return _manifest(download, trusted_key())


@contextmanager
def _media_reader(folder):
    """Pin one directory on removable media. Never block on a FIFO or follow an entry link."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        root = os.open(folder, flags | os.O_DIRECTORY)
    except OSError as error:
        raise ValueError("Não foi possível abrir a pasta da mídia.") from error

    def read(name, limit):
        if name not in ("update.json", "update.sig", PACKAGE):
            raise ValueError("Arquivo de atualização desconhecido.")
        try:
            fd = os.open(name, flags, dir_fd=root)
            with os.fdopen(fd, "rb") as stream:
                entry = os.fstat(fd)
                if S_IFMT(entry.st_mode) != S_IFREG or not 0 < entry.st_size <= limit:
                    raise ValueError("Arquivo de mídia inválido — " + name)
                data = stream.read(limit + 1)
                if len(data) != entry.st_size or os.fstat(fd).st_ctime_ns != entry.st_ctime_ns:
                    raise ValueError("A mídia foi alterada durante a leitura.")
                return data
        except OSError as error:
            raise ValueError("Arquivo ausente ou inválido — " + name) from error

    try:
        yield read
    finally:
        os.close(root)


def offline_update(folder):
    key = trusted_key()
    if key is None:
        raise ValueError("Atualização por mídia requer chave pública configurada em /etc/aegis/update.pem.")
    with _media_reader(folder) as read:
        info = _manifest(read, key)
        if not info:
            raise ValueError("A versão precisa ser mais recente que a instalada.")
        data = read(PACKAGE, info["size"])
    verify(data, info)
    if trusted_key() != key:
        raise SignatureError("A chave mudou durante a verificação. Tente novamente.")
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
    if not isinstance(value, str) or not re.fullmatch(r"(0|[1-9]\d{0,5})(\.(0|[1-9]\d{0,5})){2}(?:-alpha)?", value, re.ASCII):
        raise ValueError("Versão inválida.")
    base, _, suffix = value.partition("-")
    return (*map(int, base.split(".")), int(not suffix))


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Campos repetidos no manifesto.")
    return fields


def available(raw):
    if not 0 < len(raw) <= 4096:
        raise ValueError("Tamanho inválido do manifesto.")
    info = json.loads(raw, object_pairs_hook=unique_fields)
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
                or item.compress_type not in (ZIP_DEFLATED, ZIP_STORED)
                or S_IFMT(item.external_attr >> 16) not in (0, S_IFREG)):
            raise ValueError("Entrada de pacote inválida.")
        seen.add(path)
    if not {"aegis-linux/aegis.py", "aegis/__init__.py", "aegis-linux/app/index.html"} <= set(archive.namelist()):
        raise ValueError("Aplicativo incompleto.")
    return entries


def check_version(raw, release):
    declared = re.findall(rb"""^__version__\s*=\s*['"]([0-9.]+(?:-alpha)?)['"]\s*$""", raw, re.M)
    if declared != [release.encode("ascii")]:
        raise ValueError("A versão do aplicativo diverge do manifesto.")


def verify(data, info):
    if len(data) != info["size"] or sha256(data).hexdigest() != info["sha256"]:
        raise ValueError("Arquivo divergente.")
    with ZipFile(BytesIO(data)) as archive:
        entries = members(archive)
        # Check version before the launcher's isolated smoke test executes any package code.
        init = archive.getinfo("aegis/__init__.py")
        if init.file_size > CHUNK:
            raise ValueError("Declaração de versão excessiva.")
        check_version(archive.read(init), info["version"])
        # Reading to EOF validates each CRC without testzip's 1 MiB read buffer.
        for entry in entries:
            if entry != init:
                with archive.open(entry) as stream:
                    while stream.read(CHUNK):
                        pass


def package_notes(data):
    """Read a short, optional plain-text description from the verified ZIP."""
    with ZipFile(BytesIO(data)) as archive:
        try:
            entry = archive.getinfo("aegis-linux/NOVIDADES.txt")
        except KeyError:
            return ""
        if entry.file_size > 1024:
            return ""
        try:
            text = " ".join(archive.read(entry).decode("utf-8").split())
        except UnicodeError:
            return ""
        return text if text.isprintable() and len(text) <= 320 else ""


def release_preview(download, info, key):
    """Optional text for this exact edition. Old channels may lack the extra file."""
    try:
        raw = download("preview.json", 2048)
        if key is not None:
            verify_signature(raw, download("preview.sig", 64), key=key)
        obj = json.loads(raw, object_pairs_hook=unique_fields)
        if (isinstance(obj, dict) and obj.get("package") == info and isinstance(obj.get("notes"), str)
                and obj["notes"].isprintable() and len(obj["notes"]) <= 320):
            return obj["notes"]
    except (ValueError, OSError, HTTPException, RecursionError):
        pass
    return ""


class StorageError(ValueError):
    """A local storage issue must not be reported as a network failure."""


def staging_bytes(data):
    with ZipFile(BytesIO(data)) as archive:
        # Unpacked files and their staged copies coexist until installation.
        return 2 * sum(entry.file_size for entry in members(archive))


def require_space(parent, app_bytes, database=None):
    """Budget one snapshot (including WAL) and app files by filesystem."""
    try:
        while not parent.exists() and parent != parent.parent:
            parent = parent.parent
        # Allow for directory entries, block rounding, metadata and logs.
        needed = app_bytes + 2 * 1024 * 1024
        if database is not None and database.is_file():
            wal = database.with_name(database.name + "-wal")
            backup = database.stat().st_size + (wal.stat().st_size if wal.is_file() else 0) + CHUNK
            if database.parent.stat().st_dev == parent.stat().st_dev:
                needed += backup
            elif disk_usage(database.parent).free < backup:
                raise StorageError("Espaço insuficiente para o backup do acervo.")
        if disk_usage(parent).free < needed:
            raise StorageError("Espaço insuficiente para o aplicativo e o backup. Libere espaço e tente novamente.")
    except OSError as exc:
        raise StorageError("Não foi possível conferir o espaço livre. Verifique o armazenamento.") from exc


def unpack(data, folder):
    """Map only runtime files into a private staging directory."""
    files = {}
    with ZipFile(BytesIO(data)) as archive:
        entries = members(archive)
        # The incoming copy and the staged installation coexist until the swap.
        if disk_usage(folder.parent).free < 2 * sum(entry.file_size for entry in entries):
            raise ValueError("Espaço insuficiente para preparar a atualização.")
        for entry in entries:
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
            with archive.open(entry) as source, destination.open("xb") as stream:
                copyfileobj(source, stream, length=CHUNK)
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
    def __init__(self, state, installed, download=fetch, *, database=None):
        self.state = Path(state)
        self.database = database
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
        self.notes = ""
        self.pending_key = None
        self.pending_hash = None
        self.source = None
        self.preview = None
        self.signed = requires_signature()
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
        return (not self.installed and not self.blocked and not self.signed and not requires_signature()
                and (not self.target_version or version(self.target_version) < version(__version__)))

    def prepare_media(self, folder):
        """GTK passes a user-selected directory locally. No arbitrary paths in the HTTP API."""
        with self.lock:
            if not self.installed or self.blocked or self.busy or self.pending or self.stopping:
                raise ValueError("Abra a instalação ativa e conclua ou cancele a consulta anterior.")
            if not requires_signature():
                raise ValueError("A mídia exige uma chave pública configurada em /etc/aegis/update.pem.")
            self._begin(Path(folder))
        return self.request("status")

    def _begin(self, media=None, *, inspect_only=False):
        consent = self.preview if media is None and not inspect_only else None
        self.busy = True
        self.retry = False
        self.transfer = self.preview = None
        self.deadline = monotonic() + 75
        self.generation += 1
        self.message = "Consultando o GitHub…" if media is None else "Verificando mídia assinada…"
        try:
            args = (self.generation,)
            if media is not None or inspect_only or consent:
                args += (media, inspect_only, consent)
            Thread(target=self._check, args=args, daemon=True).start()
        except RuntimeError:
            self.busy = False
            self.message = "Não foi possível iniciar a consulta. Tente novamente."

    def request(self, action):
        with self.lock:
            if action not in ("status", "enable", "disable", "check", "consultar", "cancel", "tick", "online",
                              "apply", "install-local"):
                raise ValueError("Ação inválida.")
            if self.busy and self.deadline and monotonic() >= self.deadline:
                self.generation += 1
                self.busy = False
                self.next_check = monotonic() + RETRY
                self.transfer = self.preview = None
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
                    self.transfer = self.preview = None
                    self.next_check = monotonic() + INTERVAL
                    self.message = "Consulta cancelada. A versão atual foi mantida."
                    record(self.state, "Consulta cancelada", __version__)
                elif action == "cancel" and self.preview:
                    self.preview = None
                    self.message = "Consulta encerrada. Nenhum pacote foi baixado."
                    self.next_check = monotonic() + INTERVAL
                elif action == "cancel" and not self.busy and (self.pending or self.retry):
                    if self.pending:
                        record(self.state, "Instalação cancelada", self.pending[0])
                    self.message = "Instalação cancelada." if self.pending else "Nova tentativa cancelada."
                    self.retry = False
                    self.pending = None
                    self.pending_key = None
                    self.transfer = self.preview = None
                    self.next_check = monotonic() + INTERVAL
                if action in ("apply", "install-local"):
                    if (self.busy or self.blocked or (action == "apply" and not self.pending)
                            or (action == "install-local" and (self.pending or not self.can_install_local()))):
                        raise ValueError("Não há instalação disponível.")
                    self.reopen = True
                    self.stopping = True
                    self.message = "Instalação confirmada. Se a janela permanecer aberta, feche com Alt+F4. O AEGIS será reaberto."
                due = (self.auto or self.retry) and monotonic() >= self.next_check
                if not self.stopping and not self.busy and not self.pending and (
                        action in ("check", "consultar") or
                        (action in ("tick", "enable", "online") and not self.preview and due)):
                    self._begin(inspect_only=action == "consultar")
            return dict(enabled=not self.stopping, installed=self.installed, target=self.target_version,
                        local=self.can_install_local(), blocked=self.blocked, reopen=self.reopen,
                        transfer=self.transfer, auto=self.auto, busy=self.busy, history=history(self.state), github=self.github,
                        pending=bool(self.pending), release=self.pending[0] if self.pending else None,
                        notes=self.notes if self.pending or (self.preview and not self.busy) else "",
                        size=len(self.pending[1]) if self.pending else None,
                        sha256=self.pending_hash if self.pending else None,
                        signed=bool(self.pending and self.pending_key is not None),
                        signature_required=self.signed or requires_signature(),
                        source=self.source if self.pending else None,
                        preview=dict(self.preview) if self.preview else None,
                        retry=self.retry, message=self.message, version=__version__)

    def finish(self):
        # Freeze the decision before leaving the loopback session. Late downloads cannot install.
        with self.lock:
            self.generation += 1
            self.stopping = True
            if self.pending:
                try:
                    if trusted_key() != self.pending_key:
                        raise SignatureError("A chave de atualização mudou.")
                except SignatureError:
                    record(self.state, "Chave alterada ou inválida · instalação cancelada", self.pending[0])
                    self.pending = self.pending_key = None
                    return None, False
            if self.reopen or (self.installed and self.pending and self.source != "media"):
                return self.pending, self.reopen
            return None, False

    def _check(self, generation=None, media=None, inspect_only=False, consent=None):
        pending = preview = None
        notes = ""
        github = "unavailable"
        info = None
        key = None
        message = "Falha na verificação. A versão atual foi mantida."
        retry = False
        try:
            key = trusted_key()
            if self.signed and key is None:
                raise SignatureError("Chave pública ausente. Atualização bloqueada.")
            if media is not None and key is None:
                raise SignatureError("Chave pública ausente. Atualização por mídia bloqueada.")
            with (_media_reader(media) if media is not None else nullcontext(self.download)) as download:
                info = _manifest(download, key)
                github = "connected" if media is None else self.github
                if info is None:
                    message = ("A mídia precisa conter uma versão mais recente." if media is not None else
                               f"Nenhuma versão mais recente no GitHub para a v{__version__}.")
                elif not self.installed and self.target_version and version(info["version"]) <= version(self.target_version):
                    message = f"A versão instalada já é a v{self.target_version}. Abra o AEGIS pelo menu do Linux."
                elif self.blocked:
                    message = f"Versão {info['version']} disponível. Confira a instalação local."
                else:
                    # Bind manual confirmation to this exact advertised package.
                    # The original three-field manifest remains readable by older installations.
                    candidate = dict(release=info["version"], size=info["size"],
                                     signed=key is not None, sha256=info["sha256"])
                    if inspect_only or (consent is not None and consent != candidate):
                        preview = candidate
                        if download is fetch:
                            notes = release_preview(download, info, key)
                        message = ("Confira os dados e selecione Baixar." if inspect_only else
                                   "O pacote anunciado mudou. Confira os dados antes de baixar.")
                        return
                    # The compatible manifest only gives compressed bytes. Repeat
                    # with the actual expanded budget as soon as the ZIP is verified.
                    require_space(self.state.parent, 2 * info["size"], self.database)
                    with self.lock:
                        if generation is not None and generation != self.generation:
                            return
                        self.preview = candidate
                        verb = "Lendo a mídia e verificando a versão " if media is not None else "Baixando e verificando a versão "
                        self.message = verb + info["version"] + "…"
                    start = monotonic()
                    def progress(received):
                        with self.lock:
                            if generation is not None and generation != self.generation:
                                raise InterruptedError("Consulta encerrada.")
                            self.transfer = dict(received=received, total=info["size"],
                                                 rate=int(received / max(.001, monotonic() - start)))

                    progress(0)
                    if download is fetch:
                        data = fetch(PACKAGE, info["size"], progress)
                    else:
                        data = download(PACKAGE, info["size"])
                    progress(len(data))
                    verify(data, info)
                    require_space(self.state.parent, staging_bytes(data), self.database)
                    if trusted_key() != key:
                        raise SignatureError("A chave mudou durante a transferência. Consulte novamente.")
                    notes = package_notes(data)
                    pending = (info["version"], data)
                    message = "Versão " + info["version"] + " verificada. " + (
                        "Confirme a instalação da mídia." if media is not None else
                        "Será instalada ao fechar normalmente. Você também pode instalar e reabrir agora."
                        if self.installed else "Confirme a instalação no Linux. A pasta extraída será preservada.")
        except StorageError as error:
            github = "storage"
            message = str(error)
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
            if inspect_only or consent or media is not None:
                retry = False
                if media is not None:
                    message = "Falha na leitura da mídia. Confira os arquivos e tente novamente."
            else:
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
                        events = {"storage": "Falha na verificação de espaço", "invalid": "Pacote rejeitado",
                                  "rejected": "Assinatura rejeitada",
                                  "unavailable": message.split(".")[0]}
                        if github in events:
                            record(self.state, events[github], info["version"] if info else __version__)
                    if media is None:
                        self.github = github if github in ("connected", "unavailable") else "unknown"
                    self.preview = preview
                    self.source = ("media" if media is not None else "github") if pending else None
                    self.pending_hash = info["sha256"] if pending else None
                    self.busy = False
                    self.message = message
                    self.pending = pending
                    self.notes = notes
                    self.pending_key = key if pending else None
                    self.signed = self.signed or key is not None
                    self.retry = retry
                    self.next_check = monotonic() + (RETRY if retry else INTERVAL)
