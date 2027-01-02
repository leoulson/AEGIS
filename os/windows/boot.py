"""Boot the exported card on the Windows runner, exercising USB through QMP."""
import base64
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import Image, ImageChops, ImageStat

import launcher


def confirm_bar(frame):
    if frame.width < 640 or frame.height < 400:
        return False
    # The first GTK frame has a colored, full-width confirmation button.
    band = frame.crop((0, 6, frame.width, 28)).resize((50, 4))
    colored = sum(max(rgb) - min(rgb) > 55 and max(rgb) > 155 for rgb in band.getdata())
    page = frame.crop((frame.width//3, 75, frame.width, frame.height-50)).convert("L")
    return colored > 120 and ImageStat.Stat(page).mean[0] > 130


def distance(a, b):
    delta = ImageChops.difference(a.resize((100, 60)), b.resize((100, 60)))
    return sum(ImageStat.Stat(delta).mean) / 3


def check(vm, reports, serial):
    started = time.monotonic()
    monitor = launcher.Monitor(vm)
    print("QEMU", monitor.request("query-version"), flush=True)
    print("Ponteiro", monitor.request("query-mice"), flush=True)
    frame_path = reports / "frame.ppm"

    def until(name, predicate, timeout):
        remaining = time.monotonic() + timeout
        while time.monotonic() < remaining:
            time.sleep(3)
            monitor.request("screendump", filename=str(frame_path))
            with Image.open(frame_path) as raw:
                frame = raw.convert("RGB")
            frame.save(reports / "ultimo.png")
            try:
                emergency = b"You are in emergency mode" in serial.read_bytes()
            except (FileNotFoundError, PermissionError):
                emergency = False
            if emergency:
                raise RuntimeError("Linux entrou em modo de emergência")
            if name != "confirmacao":
                print(name, "barra", confirm_bar(frame), "RGB",
                      [round(x) for x in ImageStat.Stat(frame).mean], flush=True)
            if predicate(frame):
                frame.save(reports / f"{name}.png")
                print(name, round(time.monotonic()-started, 1), "s", flush=True)
                return frame
        # Preserve a reduced last frame in the log even if artifact upload fails.
        sample = BytesIO()
        frame.resize((400, 240)).save(sample, format="JPEG", quality=75)
        print("Último quadro", base64.b64encode(sample.getvalue()).decode(), flush=True)
        raise TimeoutError(name)

    until("confirmacao", confirm_bar, 1150)
    # Wait for the kiosk to finish mapping the window and accepting input.
    time.sleep(6)
    monitor.key("ret")
    home = until("biblioteca", lambda f: not confirm_bar(f) and ImageStat.Stat(f).mean[0] > 110, 28)
    time.sleep(2)
    monitor.key("f6")
    exam = until("simulado", lambda f: distance(home, f) > 7, 55)
    time.sleep(2)
    monitor.key("esc")
    until("retorno", lambda f: distance(home, f) < distance(exam, f) and distance(home, f) < 6, 55)
    monitor.request("quit")
    vm.wait(timeout=30)
    if vm.returncode != 0:
        raise RuntimeError("QEMU error")
    print("AEGIS-LAB WINDOWS USB ENTER F6 ESC PASS", flush=True)


def main(root, reports):
    root = root.resolve()
    reports = reports.resolve()
    reports.mkdir(exist_ok=True)
    manifest = root / "SHA256SUMS"
    initrd = launcher.verify(root, hashlib.sha256(manifest.read_bytes()).hexdigest())
    tools = launcher.qemu_dir()
    if (root / "perfil.qcow2").exists():
        raise FileExistsError("Use uma base sem perfil para o teste de CI")
    launcher.profile(root, tools)
    args = launcher.command(tools, initrd) + [
        "-display", "none", "-qmp", "stdio", "-serial", "file:serial.log", "-snapshot"]
    if (root / "serial.log").exists():
        raise FileExistsError("serial.log")
    vm = subprocess.Popen(args, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        check(vm, reports, root / "serial.log")
    finally:
        if vm.poll() is None:
            vm.kill()
            vm.wait(timeout=30)
        log = root / "serial.log"
        if log.is_file():
            shutil.move(log, reports / "serial.log")
            lines = (reports / "serial.log").read_text(errors="replace").splitlines()
            for line in lines:
                if any(term in line for term in ("QEMU USB", "input:", "Failed to start", "dwc2", "hid-generic")):
                    print(line, flush=True)
            print("\n".join(lines[-10:]), flush=True)
    (root / "perfil.qcow2").unlink()


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
