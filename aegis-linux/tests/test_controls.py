"""Do not change the host's network, clock or audio in tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from test_launcher import SOURCE, aegis
from aegis import control, desktop, local


class Simulated:
    def __init__(self):
        self.commands = []
        self.level = 55
        self.bt = True
        self.ntp = "yes"

    def __call__(self, *args):
        self.commands.append(args)
        if args[:2] == ("amixer", "scontrols"):
            return "Simple mixer control 'Master',0"
        if args[:2] == ("amixer", "sget"):
            return f"Playback [{self.level}%]"
        if args[:2] == ("amixer", "sset"):
            self.level = int(args[-1][:-1])
            return ""
        if args[:2] == ("bluetoothctl", "show"):
            return "Powered: " + ("yes" if self.bt else "no")
        if args[:2] == ("bluetoothctl", "power"):
            self.bt = args[2] == "on"
            return "Changing power succeeded"
        if args[0] == "brightnessctl":
            return "panel,backlight,64,50%,128"
        if args[0] == "nmcli":
            return "ethernet:connected"
        if args[0] == "timedatectl" and args[1] == "show":
            return self.ntp if args[3] == "NTP" else "America/Sao_Paulo"
        return ""


class ControlsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.database = self.folder / "library.db"
        self.database.touch()
        self.run = Simulated()
        self.image = self.folder / "image-version"
        self.controls = control.Controls(self.database, self.folder, self.run, self.image)

    def change(self, key, value):
        return self.controls.request(dict(action=key, value=value, confirm=True))

    def test_first_setup_and_persistence(self):
        self.image.write_text("0.4.0\n")
        self.assertFalse(self.controls.settings()["setup"])
        self.change("theme", "dark")
        self.change("setup", True)
        state = self.controls.settings()
        self.assertEqual(state["image"], "0.4.0")
        self.assertEqual(state["theme"], "dark")
        self.assertTrue(state["setup"])
        self.assertFalse(self.run.commands)
        (self.folder/"display.json").write_text("bad")
        self.assertEqual(self.controls.settings()["theme"], "system")

    def test_rejects_unsafe_and_unconfirmed(self):
        for key, value in (("brightness", 0), ("volume", 101), ("bluetooth", 1), ("volume", False),
                           ("zone", "../etc"), ("time", "2026-02-31T14:30"), ("layout", "us;sh"),
                           ("theme", "red"), ("setup", False), ("exec", "true")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.change(key, value)
        with self.assertRaises(ValueError):
            self.controls.request(dict(action="ntp", value=False))
        self.assertFalse(self.run.commands)

    def test_hardware_actions(self):
        data = self.controls.snapshot()
        self.assertEqual(data["ethernet"], "Conectada")
        self.assertEqual(data["volume"], 55)
        self.assertEqual(data["brightness"], 50)
        self.assertTrue(data["bluetooth"])
        self.change("bluetooth", False)
        self.change("volume", 15)
        self.change("brightness", 75)
        self.assertIn(("brightnessctl","-c","backlight","set","75%"), self.run.commands)
        self.assertFalse(self.controls.snapshot()["bluetooth"])
        self.assertEqual(self.controls.snapshot()["volume"], 15)

    def test_missing_devices(self):
        self.controls.run = lambda *args: None
        data = self.controls.snapshot()
        for key in ("brightness", "volume", "bluetooth", "ntp"):
            self.assertIsNone(data[key])
        self.assertIn("error", self.change("brightness", 80))
        self.assertIn("error", self.change("volume", 80))

    def test_clock_and_keymap(self):
        self.assertIn("error", self.change("time", "2026-12-19T18:00"))
        self.run.ntp = "no"
        self.assertTrue(self.change("time", "2026-12-19T18:00")["ok"])
        self.assertEqual(self.run.commands[-1][-1], "2026-12-19 18:00:00")
        self.change("zone", "America/Manaus")
        with patch.dict(control.os.environ, DISPLAY=":0", WAYLAND_DISPLAY=""):
            self.change("layout","us")
        self.assertEqual(self.run.commands[-1], ("setxkbmap","-layout","us"))

    def test_private_route(self):
        with local.session(SOURCE/"app", self.database, lambda:{}, controls=self.controls) as url:
            payload = json.dumps(dict(action="status")).encode()
            req = Request(url.rsplit("/", 1)[0]+"/control", payload, {"Content-Type":"application/json"})
            with self.assertRaises(HTTPError) as error:
                urlopen(req)
            self.assertEqual(error.exception.code,403)
            req.add_header("Origin","http://"+urlsplit(url).netloc)
            with urlopen(req) as response:
                self.assertTrue(json.load(response)["bluetooth"])

    def test_viewer_local_only(self):
        local_url = "http://127.0.0.1:12345/secret/index.html"
        self.assertTrue(desktop.session_url(local_url))
        for url in ("file:///etc/hosts", "https://example.com/index.html", "http://127.0.0.1.example.com:80/index.html"):
            self.assertFalse(desktop.session_url(url))
        launch = aegis.command(SOURCE,"WebKitGTK",True,self.folder,local_url)
        self.assertEqual(launch[-2:], [local_url,"kiosk"])
        self.assertTrue(Path(launch[1]).is_file())
