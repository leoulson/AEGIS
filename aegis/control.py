"""Bounded local controls for the active Linux session. Never invoke a shell or sudo."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import __version__, readiness, startup

IMAGE = Path("/etc/aegis/image-version")
KEYBOARDS = ("br", "us", "pt", "es")
THEMES = ("system", "light", "dark")
ZONES = ("America/Sao_Paulo", "America/Manaus", "America/Rio_Branco", "America/Recife",
         "America/Noronha", "America/Belem", "America/Fortaleza", "America/Cuiaba",
         "America/Bahia", "America/Campo_Grande", "Europe/Lisbon", "UTC")
AUDIO = ("Master", "PCM", "Headphone", "Speaker", "Digital", "HDMI")
TOOLS = {"amixer", "brightnessctl", "bluetoothctl", "timedatectl", "setxkbmap", "nmcli"}


def execute(tool, *args):
    if tool not in TOOLS:
        raise ValueError("Ferramenta desconhecida.")
    try:
        result = subprocess.run(["/usr/bin/" + tool, *args], capture_output=True, timeout=5,
                                stdin=subprocess.DEVNULL, text=True, errors="replace",
                                env=dict(os.environ, LC_ALL="C"), check=True)
        return result.stdout
    except (OSError, subprocess.SubprocessError):
        return None


def percentage(text):
    match = re.search(r"\b(\d{1,3})%", text or "")
    return int(match[1]) if match and int(match[1]) <= 100 else None


def ethernet(run):
    rows = run("nmcli", "-t", "-f", "TYPE,STATE", "device", "status")
    if rows is None:
        return "Indisponível"
    states = [line.split(":", 1)[1] for line in rows.splitlines() if line.startswith("ethernet:")]
    return "Conectada" if "connected" in states else "Desconectada" if states else "Ausente"


def preferences(folder):
    try:
        data = json.loads((folder / "display.json").read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("theme") in THEMES and data.get("layout") in KEYBOARDS:
            return dict(theme=data["theme"], layout=data["layout"], setup=data.get("setup") is True)
    except (OSError, ValueError, RecursionError):
        pass
    return dict(theme="system", layout="br", setup=False)


class Controls:
    def __init__(self, database, folder=None, run=execute, image=IMAGE):
        self.database = database
        self.folder = folder or Path.home() / ".config/aegis"
        self.run = run
        self.image = image
        self.lock = Lock()
        self.manager = None

    def settings(self):
        return dict(**preferences(self.folder), image=readiness.read(self.image)[:32],
                    version=__version__, zones=ZONES, embedded=startup.view()=="webkit")

    def audio(self):
        available = self.run("amixer", "scontrols") or ""
        for name in AUDIO:
            if "'" + name + "',0" in available:
                value = percentage(self.run("amixer", "sget", name))
                if value is not None:
                    return name, value
        return None, None

    def snapshot(self):
        disk = shutil.disk_usage(self.database.parent)
        audio, volume = self.audio()
        bt = self.run("bluetoothctl", "show") or ""
        enabled = re.search(r"Powered:\s+(yes|no)", bt)
        zone = (self.run("timedatectl", "show", "-p", "Timezone", "--value") or "").strip()
        ntp = (self.run("timedatectl", "show", "-p", "NTP", "--value") or "").strip()
        return dict(**self.settings(), audio=audio, volume=volume, zone=zone,
                    ntp=ntp if ntp in ("yes", "no") else None,
                    brightness=percentage(self.run("brightnessctl", "-c", "backlight", "-m", "info")),
                    bluetooth=enabled[1] == "yes" if enabled else None,
                    manager=Path("/usr/bin/blueman-manager").is_file(),
                    ethernet=ethernet(self.run), storage=dict(total=disk.total, free=disk.free,
                    database=self.database.stat().st_size), hardware=readiness.hardware(),
                    keyboard=bool(os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY")
                                  and Path("/usr/bin/setxkbmap").is_file()))

    def request(self, body):
        if not self.lock.acquire(False):
            return {"error": "Outra ação está em andamento. Tente novamente."}
        try:
            return self.handle(body)
        except (OSError, subprocess.SubprocessError):
            return {"error": "O Linux não concluiu a operação. Confira o dispositivo e as permissões."}
        finally:
            self.lock.release()

    def handle(self, body):
        action = body.get("action")
        if set(body) == {"action"}:
            if action == "settings":
                return self.settings()
            if action == "status":
                return self.snapshot()
        if set(body) != {"action", "value", "confirm"} or body["confirm"] is not True:
            raise ValueError("Confirme a alteração.")
        value = body["value"]
        if action in ("theme", "layout", "setup"):
            data = preferences(self.folder)
            if action == "layout" and value in KEYBOARDS:
                if (not os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
                        or self.run("setxkbmap", "-layout", value) is None):
                    return {"error": "O teclado requer uma sessão X11 com setxkbmap."}
            elif not (action == "theme" and value in THEMES or action == "setup" and value is True):
                raise ValueError("Preferência inválida.")
            data[action] = value
            self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            with TemporaryDirectory(dir=self.folder) as tmp:
                file = Path(tmp) / "display.json"
                file.write_text(json.dumps(data), encoding="utf-8")
                file.replace(self.folder / file.name)
            return self.settings()
        if action == "volume" and type(value) is int and 0 <= value <= 100:
            mixer, _ = self.audio()
            result = self.run("amixer", "sset", mixer, f"{value}%") if mixer else None
        elif action == "brightness" and type(value) is int and 5 <= value <= 100:
            result = self.run("brightnessctl", "-c", "backlight", "set", f"{value}%")
        elif action == "bluetooth" and type(value) is bool:
            result = self.run("bluetoothctl", "power", "on" if value else "off")
            if result is not None and "succeeded" not in result.lower():
                result = None
        elif action == "pair" and value is True:
            if self.manager is None or self.manager.poll() is not None:
                self.manager = subprocess.Popen(["/usr/bin/blueman-manager"], stdin=subprocess.DEVNULL,
                                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True}
        elif action == "zone" and value in ZONES:
            try:
                ZoneInfo(value)
            except ZoneInfoNotFoundError:
                return {"error": "Fuso indisponível neste Linux."}
            result = self.run("timedatectl", "--no-ask-password", "set-timezone", value)
        elif action == "ntp" and type(value) is bool:
            result = self.run("timedatectl", "--no-ask-password", "set-ntp", "true" if value else "false")
        elif action == "time" and isinstance(value, str) and re.fullmatch(r"20[2-9][0-9]-\d\d-\d\dT\d\d:\d\d", value):
            stamp = datetime.strptime(value, "%Y-%m-%dT%H:%M")
            if (self.run("timedatectl", "show", "-p", "NTP", "--value") or "").strip() != "no":
                return {"error": "Desative a sincronização automática antes do ajuste manual."}
            result = self.run("timedatectl", "--no-ask-password", "set-time", stamp.strftime("%Y-%m-%d %H:%M:00"))
        else:
            raise ValueError("Valor ou operação inválida.")
        if result is None:
            return {"error": "A alteração não foi confirmada. Confira o hardware e as permissões no Linux."}
        return {"ok": True}
