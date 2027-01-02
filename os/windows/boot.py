"""Boot the exported card on the Windows runner, exercising USB through QMP."""
import hashlib
import json
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
from threading import Thread
import time

from PIL import Image, ImageChops, ImageStat

import launcher


class Monitor:
    def __init__(self, process):
        self.process = process
        self.lines = Queue()
        def receive():
            for line in process.stdout:
                self.lines.put(line)
            self.lines.put(None)
        Thread(target=receive, daemon=True).start()
        self.wait_for("QMP")
        self.request("qmp_capabilities")

    def wait_for(self, field):
        while True:
            line = self.lines.get(timeout=60)
            if line is None:
                raise RuntimeError("QEMU exited")
            result = json.loads(line)
            if "error" in result:
                raise RuntimeError(result)
            if field in result:
                return result[field]

    def request(self, name, **params):
        msg = {"execute": name, "arguments": params}
        self.process.stdin.write((json.dumps(msg) + "\n").encode("ascii"))
        self.process.stdin.flush()
        return self.wait_for("return")

    def key(self, code):
        self.request("send-key", keys=[dict(type="qcode", data=code)])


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


def check(vm, reports):
    started = time.monotonic()
    monitor = Monitor(vm)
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
            if predicate(frame):
                frame.save(reports / f"{name}.png")
                print(name, round(time.monotonic()-started, 1), "s", flush=True)
                return frame
        raise TimeoutError(name)

    until("confirmacao", confirm_bar, 870)
    monitor.key("ret")
    home = until("biblioteca", lambda f: not confirm_bar(f) and ImageStat.Stat(f).mean[0] > 110, 28)
    monitor.key("f6")
    exam = until("simulado", lambda f: distance(home, f) > 7, 55)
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
    launcher.profile(root, tools)
    args = launcher.command(tools, initrd) + [
        "-display", "none", "-qmp", "stdio", "-serial", "file:serial.log", "-snapshot"]
    vm = subprocess.Popen(args, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        check(vm, reports)
    finally:
        if vm.poll() is None:
            vm.kill()
            vm.wait(timeout=30)
        log = root / "serial.log"
        if log.is_file():
            shutil.copyfile(log, reports / "serial.log")
            lines = log.read_text(errors="replace").splitlines()
            for line in lines:
                if "QEMU USB" in line:
                    print(line, flush=True)
            print("\n".join(lines[-10:]), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
