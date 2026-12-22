"""Keep diagnostics on Linux. Only an explicit export may write to bootfs."""
from collections import deque
import os
from pathlib import Path
import platform
import time

EVENTS = {
    "BOOT": "Linux iniciado", "AUTO": "Inicio automatico", "NATIVE": "GTK manual",
    "SAFE": "Interface nova, video compativel", "CLASSIC": "Interface classica, video compativel",
    "X11": "Servidor X aberto", "APP": "Lancador",
    "VERIFY": "Verificando acervo", "GTK": "Carregando GTK", "WEB": "Carregando WebKit",
    "PAINT": "Quadro GTK pronto, aguardando Enter", "READY": "Aplicativo pronto",
    "EXIT": "Sessao encerrada", "FAIL": "Abertura interrompida",
    "TIMEOUT": "Tempo de abertura esgotado", "UNSEEN": "Sem confirmacao visual",
    "STALL": "GTK deixou de responder", "TEXT": "Leitor sem X11"
}
RUN = Path("/run/aegis-log")
STATE = Path("/var/lib/aegis-log")
BOOT = Path("/boot/firmware")


def memory():
    with open("/proc/meminfo") as source:
        for line in source:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    return -1


def save(path, data):
    # Fixed filenames in service-owned directories. Never follow a stale temp link.
    temp = path.with_suffix(".TMP")
    temp.unlink(missing_ok=True)
    with temp.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    temp.replace(path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def export(boot, state, data):
    if not boot.is_mount():
        raise OSError("bootfs ausente")
    previous = state/"ANTERIOR.TXT"
    old = previous.read_bytes() if previous.exists() else b"Sem registro anterior.\r\n"
    for name, body in (("ANTERIOR.TXT", old), ("AEGIS.TXT", data)):
        save(boot/name, body)
        if (boot/name).read_bytes() != body:
            raise OSError("Falha na leitura")


def events(pipe, run=RUN, state=STATE, boot=BOOT):
    current = state/"AEGIS.TXT"
    try:
        if current.is_file():
            current.replace(state/"ANTERIOR.TXT")
    except OSError as exc:
        print("Falha ao preservar registro anterior", exc, flush=True)
    header = "AEGIS OS 0.4.4 | " + platform.machine() + " | segundos desde o boot"
    lines = deque(maxlen=32)
    event = "BOOT"
    while event:
        try:
            if event in EVENTS:
                lines.append(f"{time.monotonic():.1f}s  {event}  {EVENTS[event]}  {memory()} MiB disponiveis")
                data = ("\r\n".join([header, *lines]) + "\r\n").encode("ascii")
                save(run/"AEGIS.TXT", data)
                # Preserve the last observed stage even if power fails before PAINT.
                # No periodic heartbeats, X11 output or user input go to the card.
                save(current, data)
            elif event == "EXPORT":
                result = "OK"
                try:
                    export(boot, state, data)
                except OSError as exc:
                    print("Falha ao exportar", exc, flush=True)
                    result = "ERROR"
                save(run/"result", f"{result} {time.monotonic_ns()}".encode("ascii"))
        except OSError as exc:
            print("Falha no registro local", exc, flush=True)
        time.sleep(.1)
        raw = pipe.readline(64)
        if not raw:
            break
        event = raw.strip().decode("ascii", "replace") or "?"


def main():
    fifo = RUN/"events"
    fifo.unlink(missing_ok=True)
    os.mkfifo(fifo, 0o620)
    os.chmod(fifo, 0o620)
    with os.fdopen(os.open(fifo, os.O_RDWR), "rb") as pipe:
        events(pipe)


if __name__ == "__main__":
    main()
