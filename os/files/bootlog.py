"""Only predefined event codes and kernel counters can reach the FAT partition."""
from collections import deque
import os
from pathlib import Path
import platform
import time

EVENTS = {
    "BOOT": "Linux iniciado", "AUTO": "Inicio automatico", "NATIVE": "GTK manual",
    "SAFE": "Modo seguro", "X11": "Servidor X aberto", "APP": "Lancador",
    "VERIFY": "Verificando acervo", "GTK": "Carregando GTK", "WEB": "Carregando WebKit",
    "READY": "Janela aberta", "EXIT": "Sessao encerrada", "FAIL": "Falha de abertura",
    "TIMEOUT": "Tempo esgotado. Tente a opcao 7 ou 8."
}


def memory():
    with open("/proc/meminfo") as source:
        for line in source:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    return -1


def save(folder, lines):
    temp = folder/"AEGIS.TMP"
    with temp.open("w", encoding="ascii", newline="\r\n") as file:
        file.write("AEGIS OS 0.4.1 | " + platform.machine() + " | segundos desde o boot\n")
        file.write("\n".join(lines) + "\n")
        file.flush()
        os.fsync(file.fileno())
    temp.replace(folder/"AEGIS.TXT")


def main():
    folder = Path("/boot/firmware")
    fifo = "/run/aegis-log/events"
    os.mkfifo(fifo, 0o620)
    os.chmod(fifo, 0o620)
    fd = os.open(fifo, os.O_RDWR)
    current = folder/"AEGIS.TXT"
    if current.is_file():
        current.replace(folder/"ANTERIOR.TXT")
    lines = deque(maxlen=32)
    event = "BOOT"
    with os.fdopen(fd, "rb") as pipe:
        while True:
            if event in EVENTS:
                lines.append(f"{time.monotonic():.1f}s  {event}  {EVENTS[event]}  {memory()} MiB disponiveis")
                save(folder, lines)
                time.sleep(0.25)
            event = pipe.readline(32).strip().decode("ascii", "replace")


if __name__ == "__main__":
    main()
