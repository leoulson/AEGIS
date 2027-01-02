"""Keep X on the login tty. Watch GTK's main loop, including after first paint."""
import os
from pathlib import Path
import platform
from select import select
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import bootlog

STAGES = {"X11", "APP", "VERIFY", "GTK", "WEB", "PAINT", "READY"}
X = ["startx", "/usr/local/lib/aegis/session", "--", ":0", "vt1", "-keeptty",
     "-nolisten", "tcp", "-s", "0", "-terminate"]
RUNTIME = Path("/run/aegis-log")
TAIL_LIMIT = 32 * 1024
LEAN_THRESHOLD_MIB = 220
VIDEO_REVISION = "050-alpha"


def record(stage):
    try:
        fd = os.open(RUNTIME/"events", os.O_WRONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            return os.write(fd, (stage + "\n").encode("ascii")) == len(stage)+1
        finally:
            os.close(fd)
    except OSError:
        return False


def export():
    reply = RUNTIME/"result"
    before = reply.read_bytes() if reply.is_file() else b""
    if record("EXPORT"):
        for _ in range(80):
            time.sleep(.1)
            if reply.is_file():
                result = reply.read_bytes()
                if result != before:
                    if result.startswith(b"OK "):
                        print("Exportação concluída. Desligue com 6 antes de retirar o cartão.")
                        return 0
                    break
    print("Exportação não confirmada. Use D e fotografe o diagnóstico.")
    return 1


def children(pid):
    try:
        return [int(c) for c in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]
    except OSError:
        return []


def descendants(pid):
    for child in children(pid):
        yield from descendants(child)
        yield child


def stop(task):
    # Let xinit restore the virtual terminal even if the GTK process is stuck.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in [*descendants(task.pid), task.pid]:
            try:
                os.kill(pid, sig)
            except (ProcessLookupError, PermissionError):
                pass
        try:
            task.wait(timeout=6)
            return
        except subprocess.TimeoutExpired:
            pass


def collect(stream, tail, wait):
    """Drain X output without spilling to disk or filling tmpfs with warnings."""
    end = time.monotonic() + wait
    while True:
        left = max(0, end - time.monotonic())
        if not select([stream], [], [], left)[0]:
            return
        block = os.read(stream.fileno(), TAIL_LIMIT)
        if not block:
            time.sleep(left)
            return
        tail.extend(block)
        del tail[:-TAIL_LIMIT]
        if time.monotonic() >= end:
            return


def monitor(task, marker, native, timeout, confirmation, stall, tail, ask=False):
    deadline = time.monotonic() + timeout
    last, pulse = "", None
    while True:
        exited = task.poll() is not None
        now = time.monotonic()
        try:
            stage = marker.read_text().strip()
        except OSError:
            stage = ""
        if stage in STAGES and last != stage:
            last = stage
            record(last)
            if last == "PAINT":
                deadline = now + confirmation
            elif last == "READY":
                deadline = now + stall
            elif last == "VERIFY":
                deadline = now + timeout
        if exited:
            break
        if last == "READY":
            if not native:
                collect(task.stdout, tail, 1)
                continue
            try:
                stamp = marker.with_name("pulse").stat().st_mtime_ns
                if pulse != stamp:
                    pulse, deadline = stamp, now + stall
            except OSError:
                pass
        if now >= deadline:
            reason = {"PAINT": "UNSEEN", "READY": "STALL"}.get(last, "TIMEOUT")
            record(reason)
            stop(task)
            print("Retorno ao menu ·", reason, "· última etapa", last or "STARTX")
            return 1
        # Poll quickly while the display is coming up. During a confirmed
        # session GTK pulses every three seconds, so five polls/s are wasteful.
        interval = min(1.0, stall / 4) if last == "READY" else .2
        collect(task.stdout, tail, min(interval, deadline - now))
    ok = task.returncode == 0 and last == "READY"
    # The native view creates its first pulse in accept(), after the user
    # confirms the rendered window. READY alone can also come from the updater.
    if ok and ask and not marker.with_name("pulse").is_file():
        record("NOACK")
        print("A confirmação da janela não foi registrada.")
        return 1
    record("EXIT" if ok else "FAIL")
    if not ok:
        print("Abertura interrompida em", last or "STARTX", "· código", task.returncode)
    return 0 if ok else 1


def sync_folder(folder):
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def start_attempt(pending):
    """Count incomplete starts, including loss of power. Cap at two for recovery."""
    temp = pending.with_suffix(".new")
    count = 2 if pending.exists() or temp.exists() else 1
    temp.unlink(missing_ok=True)
    with temp.open("x") as handle:
        handle.write(str(count) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(pending)
    sync_folder(pending.parent)


def video_config(dev=Path("/dev")):
    # With a firmware framebuffer alone, the modesetting driver has no DRM node.
    if (dev/"fb0").exists() and not any((dev/"dri").glob("card[0-9]*")):
        return "aegis-fbdev.conf"
    return "aegis-safe.conf"


def supervise(mode, command=X, timeout=120, confirmation=45, stall=30):
    classic = mode == "safe"
    auto_arm = mode == "auto" and platform.machine().startswith("armv6")
    lean = mode == "lean" or (auto_arm and 0 <= bootlog.memory() < LEAN_THRESHOLD_MIB)
    safe = classic or lean or auto_arm
    native = safe or mode == "native"
    folder = Path.home()/".local/state/aegis"
    folder.mkdir(parents=True, exist_ok=True)
    pending = folder/"video-pending"
    # A classic session or an older marker cannot vouch for the new interface.
    profile = "classic" if classic else "lean" if lean else "safe" if safe else mode
    confirmed = folder/f"{profile}-{VIDEO_REVISION}-ok"
    interrupted = pending.exists() or pending.with_suffix(".new").exists()
    if interrupted:
        # Interrupted power can bypass the failure cleanup. A later successful
        # classic trial must not silently re-enable the interrupted panel.
        for name in ("safe", "native", "lean"):
            (folder/f"{name}-{VIDEO_REVISION}-ok").unlink(missing_ok=True)
    ask = native and (classic or interrupted or not confirmed.is_file())
    start_attempt(pending)
    label = "modo leve" if lean else "interface clássica" if classic else "interface nova" if native else mode
    if auto_arm and lean:
        print(f"Modo leve automático · menos de {LEAN_THRESHOLD_MIB} MiB disponíveis.")
    print("\n[1/3] Iniciando vídeo ·", label, flush=True)
    if ask:
        print(f"Quando vir a biblioteca, confirme com Enter em até {confirmation} s.", flush=True)
    record(profile.upper())
    args = command + (["-config", video_config(), "-extension", "GLX"] if safe else [])
    runtime = Path(os.getenv("XDG_RUNTIME_DIR") or "/dev/shm")
    with TemporaryDirectory(dir=runtime) as tmp:
        marker = Path(tmp)/"stage"
        env = dict(os.environ, AEGIS_VIEW="native" if native else mode, AEGIS_SAFE=str(int(safe)),
                   AEGIS_LEAN=str(int(lean)), PYTHONDONTWRITEBYTECODE="1",
                   AEGIS_STAGE=str(marker), AEGIS_WATCH=str(int(native)), AEGIS_CONFIRM=str(int(ask)),
                   AEGIS_SECONDS=str(confirmation), AEGIS_CLASSIC=str(int(classic)))
        if lean:
            # Bound glibc arenas in the low-memory X/GTK process tree.
            env["MALLOC_ARENA_MAX"] = "1"
        tail = bytearray()
        try:
            task = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        except OSError:
            record("STARTERR")
            print("Não foi possível abrir o X11. Consulte D para o diagnóstico.")
            return 1
        with task.stdout:
            result = monitor(task, marker, native, timeout, confirmation, stall, tail, ask)
            collect(task.stdout, tail, .02)
        if runtime != Path("/dev/shm"):
            try:
                (runtime/"aegis-x11.log").write_bytes(tail)
            except OSError:
                print("Registro do X11 indisponível.")
    if result == 0:
        if native and ask:
            confirmed.touch()
        pending.unlink(missing_ok=True)
        # Persist the transition too, so a clean shutdown cannot leave a
        # stale pending flag after an immediate power-off.
        sync_folder(folder)
    else:
        confirmed.unlink(missing_ok=True)
        if b"no screens found" in tail.lower() or b"no devices detected" in tail.lower():
            print("O X11 não encontrou uma tela utilizável. Confira o cabo e a entrada HDMI.")
            print("Vídeo agora ·", bootlog.video())
        print("D mostra o diagnóstico · E exporta · 7 abre a interface clássica · 8 abre o leitor em texto.")
    return result


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("text", "rescue", "texterr", "cancel"):
        record(mode.upper())
        sys.exit(0)
    if mode == "summary":
        print("Inicialização anterior")
        print(bootlog.summary(bootlog.STATE/"ANTERIOR.TXT"))
        print("\nInicialização atual")
        print(bootlog.summary(RUNTIME/"AEGIS.TXT"))
        print("Vídeo agora ·", bootlog.video())
        print("A conexão HDMI informada pelo Linux não confirma uma imagem visível.")
        print("Cartão agora ·", bootlog.micro_sd())
        print("RO=1 indica bloco somente leitura. RO=0 não confirma que a gravação funciona.")
        sys.exit(0)
    if mode == "export":
        sys.exit(export())
    if mode not in ("auto", "safe", "native", "lean"):
        sys.exit(2)
    try:
        sys.exit(supervise(mode))
    except OSError:
        record("STARTERR")
        print("Não foi possível supervisionar a abertura. Confira o armazenamento.")
        sys.exit(1)
