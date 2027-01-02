"""Keep diagnostics on Linux. Only an explicit export may write to bootfs."""
from collections import deque
import os
from pathlib import Path
import platform
import re
import time

EVENTS = {
    "BOOT": "Linux iniciado", "AUTO": "Inicio automatico", "NATIVE": "GTK manual",
    "SAFE": "Interface nova, video compativel", "CLASSIC": "Interface classica, video compativel",
    "LEAN": "Painel leve, video compativel",
    "X11": "Servidor X aberto", "APP": "Lancador",
    "VERIFY": "Verificando acervo", "GTK": "Carregando GTK", "WEB": "Carregando WebKit",
    "PAINT": "Quadro GTK pronto, aguardando Enter", "READY": "Aplicativo pronto",
    "EXIT": "Sessao encerrada", "FAIL": "Abertura interrompida",
    "TIMEOUT": "Tempo de abertura esgotado", "UNSEEN": "Sem confirmacao visual",
    "STALL": "GTK deixou de responder", "TEXT": "Leitor sem X11",
    "RESCUE": "Leitor automatico apos falha ou interrupcao",
    "TEXTERR": "Falha ao abrir o leitor. Confira o acervo com 2.",
    "CANCEL": "Leitor automatico cancelado. Use 8 para abrir.",
    "NOACK": "Encerramento sem pulso de confirmacao GTK",
    "STARTERR": "Falha ao iniciar a supervisao ou o X11"
}
RUN = Path("/run/aegis-log")
STATE = Path("/var/lib/aegis-log")
BOOT = Path("/boot/firmware")


OPENINGS = {"SAFE", "CLASSIC", "AUTO", "NATIVE", "LEAN"}
ADVICE = {
    "UNSEEN": "Não houve confirmação visual. Confira HDMI e experimente 7 ou 8.",
    "NOACK": "O GTK não confirmou a sessão. Tente 7 ou leia com 8.",
    "STALL": "O GTK parou de responder. Use 8 e verifique a memória com 2.",
    "FAIL": "Verifique o aplicativo com 2 e os detalhes do vídeo em D.",
    "TIMEOUT": "O prazo de abertura expirou. Verifique o acervo com 2.",
    "STARTERR": "Confira espaço disponível e detalhes do vídeo antes de tentar de novo.",
    "EXIT": "A sessão foi encerrada normalmente.",
}


def micro_sd(sysfs=Path("/sys/class")):
    """Read only fixed sysfs fields. Block flags cannot attest to media health."""
    device = sysfs/"block/mmcblk0"

    def field(path):
        try:
            with (device/path).open("rb") as stream:
                return stream.readline(32).strip()
        except OSError:
            return b""

    if field("device/type") not in (b"SD", b"SDcombo"):
        return "microSD sem dados SD em mmcblk0"
    sectors = field("size")
    # Linux exports the size in sectors of 512 bytes, even with larger blocks.
    capacity = (f"{int(sectors) // 2048} MiB" if re.fullmatch(rb"[1-9][0-9]{0,14}", sectors)
                else "capacidade indisponivel")
    mode = {b"1": "RO=1", b"0": "RO=0"}.get(field("ro"), "RO=?")
    return f"microSD mmcblk0, {capacity}, {mode} (nao mede saude fisica)"


def video(sysfs=Path("/sys/class")):
    """Snapshot kernel-reported connector state, without EDID or device IDs."""
    def read(file):
        try:
            with file.open("rb") as source:
                return source.readline(64).decode("ascii", "replace").strip()
        except OSError:
            return ""

    parts = []
    try:
        ports = sorted((sysfs/"drm").glob("card*-HDMI-*"))[:4]
    except OSError:
        ports = []
    for index, port in enumerate(ports, 1):
        status = {"connected": "conectado", "disconnected": "desconectado"}
        state = status.get(read(port/"status"), "indisponivel")
        mode = read(port/"modes")
        if state == "conectado" and re.fullmatch(r"[0-9]{2,5}x[0-9]{2,5}", mode):
            state += ", primeiro modo anunciado " + mode
        parts.append(f"HDMI {index} {state}")
    if not parts:
        parts.append("HDMI sem dados DRM")
    size = read(sysfs/"graphics/fb0/virtual_size")
    if re.fullmatch("[0-9]{2,5},[0-9]{2,5}", size):
        parts.append("fb0 virtual " + size.replace(",", "x"))
    return " | ".join(parts)


def summary(path):
    """Summarize only allowlisted event codes and numbers, never raw X output."""
    try:
        with path.open("rb") as stream:
            lines = stream.read(8192).splitlines()
    except OSError:
        return "Registro indisponível."
    start, last, outcome, lowest, text = None, None, None, None, ""
    for line in lines:
        fields = line.decode("ascii", "replace").split()
        if len(fields) < 5 or not fields[0].endswith("s") or fields[1] not in EVENTS:
            continue
        try:
            seconds, mb = float(fields[0][:-1]), int(fields[-3])
        except ValueError:
            continue
        if not 0 <= seconds < 1e10 or not -1 <= mb < 1e9:
            continue
        stage = fields[1]
        if stage in OPENINGS:
            start, profile = seconds, stage
            lowest, outcome, text = None, None, ""
            paint = ready = None
        if stage in ("RESCUE", "TEXT", "TEXTERR", "CANCEL"):
            text = EVENTS[stage]
            continue
        if start is None or outcome or seconds < start:
            continue
        if mb >= 0:
            lowest = min(lowest, mb) if lowest is not None else mb
        if stage in ADVICE:
            outcome = stage
        else:
            last, elapsed = stage, seconds - start
            # Subsequent READY signals may come from an application update.
            # Keep the first timings in this attempt, independent of wall time.
            if stage == "PAINT" and paint is None and ready is None:
                paint = elapsed
            if stage == "READY" and ready is None:
                ready = elapsed
    if start is None:
        return text or "Sem tentativa gráfica registrada."
    result = [f"{profile} · última etapa {last} (+{elapsed:.1f} s)"]
    if profile != "AUTO":
        if paint is not None:
            result.append(f"Primeiro quadro GTK (PAINT) em {paint:.1f} s")
        else:
            result.append("Sem registro separado de primeiro quadro (PAINT).")
    if ready is not None:
        result.append(f"Aplicativo pronto (READY) em {ready:.1f} s desde a tentativa")
        if paint is not None and ready >= paint:
            result.append(f"Intervalo entre PAINT e READY, incluindo confirmação: {ready-paint:.1f} s")
    else:
        result.append("Sem registro de aplicativo pronto (READY).")
    if lowest is not None:
        result.append(f"Menor memória disponível nas etapas registradas: {lowest} MiB")
    if outcome:
        result.append(f"{outcome} · {ADVICE[outcome]}")
    else:
        result.append("Sem registro de encerramento. Verifique a última etapa.")
    if text:
        result.append(text)
    return "\n".join(result)


def memory(path=Path("/proc/meminfo")):
    try:
        with path.open("rb") as source:
            for line in source:
                match = re.fullmatch(rb"MemAvailable:\s+([0-9]{1,15})\s+kB\s*", line)
                if match:
                    return int(match[1]) // 1024
    except OSError:
        pass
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


def persist(path, data, previous_size):
    """Append only the new line and sync it. Replace on rotation or after an error."""
    if previous_size:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
        try:
            if os.fstat(fd).st_size == previous_size:
                line = data[previous_size:]
                if os.write(fd, line) == len(line):
                    os.fdatasync(fd)
                    return
        finally:
            os.close(fd)
    save(path, data)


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
    header = "AEGIS OS 0.5.0-alpha | " + platform.machine() + " | segundos desde o boot | " + video() + " | " + micro_sd()
    lines = deque(maxlen=32)
    data = (header + "\r\n").encode("ascii")
    persisted = 0
    event = "BOOT"
    while event:
        try:
            if event in EVENTS:
                if len(lines) == lines.maxlen:
                    persisted = 0
                lines.append(f"{time.monotonic():.1f}s  {event}  {EVENTS[event]}  {memory()} MiB disponiveis")
                data = ("\r\n".join([header, *lines]) + "\r\n").encode("ascii")
                save(run/"AEGIS.TXT", data)
                # Preserve the last observed stage even if power fails before PAINT.
                # No periodic heartbeats, X11 output or user input go to the card.
                persist(current, data, persisted)
                persisted = len(data)
            elif event == "EXPORT":
                result = "OK"
                try:
                    export(boot, state, data)
                except OSError as exc:
                    print("Falha ao exportar", exc, flush=True)
                    result = "ERROR"
                save(run/"result", f"{result} {time.monotonic_ns()}".encode("ascii"))
        except OSError as exc:
            persisted = 0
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
