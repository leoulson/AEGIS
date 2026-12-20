"""Run startx in the foreground tty and supervise only this startup."""
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

STAGES = {"X11", "APP", "VERIFY", "GTK", "WEB", "READY"}
X = ["startx", "/usr/local/lib/aegis/session", "--", ":0", "vt1", "-keeptty", "-nolisten", "tcp"]


def record(stage):
    try:
        fd = os.open("/run/aegis-log/events", os.O_WRONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            os.write(fd, (stage + "\n").encode("ascii"))
        finally:
            os.close(fd)
    except OSError:
        pass


def children(pid):
    try:
        return [int(c) for c in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]
    except OSError:
        return []


def terminate_tree(pid, sig):
    for child in children(pid):
        terminate_tree(child, sig)
    try:
        os.kill(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def supervise(mode, command=X, timeout=120):
    folder = Path.home()/".local/state/aegis"
    folder.mkdir(parents=True, exist_ok=True)
    print("\n[1/3] Iniciando vídeo ·", mode, "· limite", timeout, "s", flush=True)
    record(mode.upper())
    safe = mode == "safe"
    args = command + (["-config", "aegis-safe.conf", "-extension", "GLX"] if safe else [])
    with TemporaryDirectory() as tmp, (folder/"x11.log").open("w") as log:
        marker = Path(tmp)/"stage"
        env = dict(os.environ, AEGIS_VIEW="native" if safe else mode, AEGIS_SAFE=str(int(safe)),
                   AEGIS_STAGE=str(marker))
        task = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, env=env)
        deadline = time.monotonic() + timeout
        last = ""
        while task.poll() is None:
            try:
                stage = marker.read_text().strip()
            except OSError:
                stage = ""
            if stage in STAGES and last != stage:
                last = stage
                record(last)
            if last == "READY":
                task.wait()
                break
            if time.monotonic() >= deadline:
                record("TIMEOUT")
                terminate_tree(task.pid, signal.SIGTERM)
                try:
                    task.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    terminate_tree(task.pid, signal.SIGKILL)
                    task.wait(timeout=4)
                print("Tempo de abertura esgotado. Última etapa:", last or "STARTX")
                print("Tente 7 para vídeo seguro ou 8 para ler sem interface gráfica.")
                return 1
            time.sleep(0.25)
        ok = task.returncode == 0 and last == "READY"
        record("EXIT" if ok else "FAIL")
        if not ok:
            print("Abertura interrompida em", last or "STARTX", "· código", task.returncode)
            print("Use d para diagnóstico, 7 para modo seguro ou 8 para leitura em texto.")
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(supervise(sys.argv[1]))
