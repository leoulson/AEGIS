"""Local hardware probes. The video trial owns its own restore deadline."""
import json
import os
from pathlib import Path
import re
from select import select
import subprocess
import sys
import time

ROTATIONS = {"normal": "Normal", "left": "90° à esquerda", "right": "90° à direita",
             "inverted": "180°"}
TRIAL = 15


def run(tool, *args):
    if tool not in ("xrandr", "pactl", "amixer"):
        raise ValueError("Ferramenta desconhecida.")
    try:
        return subprocess.run(["/usr/bin/" + tool, *args], check=True, stdin=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True,
                              errors="replace", timeout=4, env=dict(os.environ, LC_ALL="C")).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def parse_video(text):
    """Only edit a single, unreflected output with a known, restorable refresh rate."""
    blocks = re.split(r"(?=^\S)", text, flags=re.M)
    active = [b for b in blocks if re.match(r"\S+ connected (?:primary )?\d+x\d+[+-]", b)]
    if len(active) != 1:
        return None
    head, *rows = active[0].splitlines()
    m = re.match(r"([a-zA-Z0-9][\w.:-]*) connected (?:primary )?(\d+)x(\d+)\+0\+0"
                 r"(?: (left|right|inverted|normal))? \(([^)]*)\)", head)
    if not m:
        return None
    output, w, h, direction, options = m.groups()
    direction = direction or "normal"
    turns = [d for d in ROTATIONS if d in options.split()]
    if direction not in turns:
        return None
    modes = []
    current = None
    for row in rows:
        fields = row.split()
        if not fields or not re.fullmatch(r"\d{3,5}x\d{3,5}", fields[0]):
            continue
        rates = [f for f in fields[1:] if re.fullmatch(r"\d+(?:\.\d+)?[*+]*", f)]
        if not rates:
            continue
        size = fields[0]
        if "*" in row:
            rate = next((r.rstrip("*+") for r in rates if "*" in r), None)
            expected = f"{h}x{w}" if direction in ("left", "right") else f"{w}x{h}"
            if size != expected or rate is None:
                return None
            current = (output, size, direction, rate)
        width, height = map(int, size.split("x"))
        if width >= 640 and height >= 480 and size not in modes:
            modes.append(size)
    if current and current[1] in modes:
        return dict(current=current, modes=modes, rotations=turns)
    return None


def video():
    if os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return parse_video(run("xrandr", "--query") or "")
    return None


def fits(size, rotation):
    width, height = map(int, size.split("x"))
    if rotation in ("left", "right"):
        width, height = height, width
    return width >= 640 and height >= 480


def change(current, size, rotation, approve):
    info = video()
    if not info or current != info["current"] or size not in info["modes"] or rotation not in info["rotations"]:
        return 2
    output, old_size, old_rotation, rate = current
    if not fits(size, rotation) or (size, rotation) == (old_size, old_rotation):
        return 2
    target = ("--output", output, "--mode", size, "--rotate", rotation)
    if run("xrandr", "--dryrun", *target) is None:
        return 2
    keep = False
    try:
        if run("xrandr", *target) is not None:
            observed = video()
            if observed and observed["current"][:3] == (output, size, rotation):
                keep = approve()
    except (OSError, ValueError):
        pass
    finally:
        if not keep:
            run("xrandr", "--output", output, "--mode", old_size, "--rotate", old_rotation, "--rate", rate)
    if keep:
        return 0
    restored = video()
    return 1 if restored and restored["current"] == current else 3


def approval():
    """EOF (app crash), silence and any answer other than 'keep' trigger rollback."""
    deadline = time.monotonic() + TRIAL
    print(deadline, flush=True)
    readable = select([sys.stdin], [], [], TRIAL)[0]
    return bool(readable) and os.read(sys.stdin.fileno(), 16) == b"keep\n" and time.monotonic() < deadline


def start_trial(current, size, rotation):
    # Independent of GTK's event loop. No persistent edits to bootfs or X11.
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), *current, size, rotation]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    if select([proc.stdout], [], [], 16)[0]:
        reply = proc.stdout.readline()
        if reply:
            return proc, float(reply)
    return None, finish_trial(proc, False)


def finish_trial(proc, keep):
    try:
        if keep:
            proc.stdin.write(b"keep\n")
        proc.stdin.close()
    except OSError:
        pass
    proc.stdout.close()
    try:
        return proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        # Never terminate a helper that may still be restoring the display.
        return 3


def outputs():
    """Prefer a real sound server, then the named route on legacy Raspberry Pi ALSA."""
    raw = run("pactl", "--format=json", "list", "sinks")
    if raw:
        try:
            devices = json.loads(raw)
            result = {}
            if isinstance(devices, list):
                for dev in devices:
                    if not isinstance(dev, dict):
                        continue
                    key = dev.get("name")
                    if isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.:-]*", key):
                        result[key] = str(dev.get("description") or key)[:65]
            selected = (run("pactl", "get-default-sink") or "").strip()
            if selected in result:
                return "pulse", result, selected
        except (ValueError, RecursionError):
            pass
    if "bcm2835" in (run("amixer", "info") or "").lower():
        route = run("amixer", "cget", "name=PCM Playback Route") or ""
        value = re.search(r": values=([012])\s*$", route)
        if value and "type=INTEGER" in route and "min=0,max=2" in route:
            return "alsa", {"0": "Automática", "1": "Fone de ouvido", "2": "HDMI"}, value[1]
    return None, {}, None


def select_output(backend, key):
    service, choices, _ = outputs()
    if not service or service != backend or key not in choices:
        return False
    if service == "pulse":
        result = run("pactl", "set-default-sink", key)
    else:
        result = run("amixer", "cset", "name=PCM Playback Route", key)
    return result is not None and outputs()[2] == key


if __name__ == "__main__":
    if len(sys.argv) != 7:
        sys.exit(2)
    sys.exit(change(tuple(sys.argv[1:5]), sys.argv[5], sys.argv[6], approval))
