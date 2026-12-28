"""Exercise the real updater without a network connection or a real installation."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile

from test_launcher import SOURCE, aegis

updates = aegis.updates
library = aegis.library


def archive(extra=None):
    raw = BytesIO()
    with ZipFile(raw, "w") as z:
        for name, path in aegis.payload().items():
            data = path.read_bytes()
            if name == "aegis/__init__.py":
                data = data.replace(aegis.__version__.encode(), b"9.0.0")
            z.writestr(str(path.relative_to(SOURCE.parent)), data)
        if extra:
            z.writestr(extra, b"bad")
    return raw.getvalue()


def manifest(data, version="9.0.0"):
    return dict(version=version, size=len(data), sha256=sha256(data).hexdigest())


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "db"
        self.state = self.root / "settings"
        self.data = archive()
        self.calls = []
        self.up = updates.Updater(self.state, True, self.download)

    def download(self, name, limit):
        self.calls.append(name)
        if name == "update.json":
            return json.dumps(manifest(self.data)).encode()
        return self.data

    def settle(self, action):
        result = self.up.request(action)
        end = monotonic() + 5
        while result["busy"] and monotonic() < end:
            sleep(.01)
            result = self.up.request("status")
        self.assertFalse(result["busy"])
        return result

    def test_optional_release_notes_follow_only_verified_package(self):
        self.assertEqual(updates.package_notes(self.data), "")
        raw = BytesIO(self.data)
        with ZipFile(raw, "a") as package:
            package.writestr("aegis-linux/NOVIDADES.txt", "Teste\n  de revisão")
        self.data = raw.getvalue()
        self.assertEqual(self.settle("check")["notes"], "Teste de revisão")
        self.assertEqual(self.settle("cancel")["notes"], "")
        for text in ("x"*321, "x"*1025, b"\xff", "oculto\u202e"):
            raw = BytesIO()
            with ZipFile(raw, "w") as package:
                package.writestr("aegis-linux/NOVIDADES.txt", text)
            self.assertEqual(updates.package_notes(raw.getvalue()), "")

    def test_no_network_until_opt_in_and_no_downgrade(self):
        self.settle("tick")
        updates.Updater(self.state, False, self.download).request("tick")
        self.assertEqual(self.calls, [])
        for v in ("0.0.1", aegis.__version__):
            self.assertIsNone(updates.available(json.dumps(manifest(self.data, v))))
        self.assertGreater(updates.version("0.10.0"), updates.version("0.9.9"))
        for v in ("0.3", "v1.0.0", "2.0.0-rc1", "2.0.0/../x"):
            with self.assertRaises(ValueError):
                updates.available(json.dumps(manifest(self.data, v)))

    def test_offline_then_connected_and_cancel(self):
        self.up.download = lambda *args: self.offline()
        self.assertTrue(self.settle("enable")["retry"])
        self.assertTrue(updates.Updater(self.state, True).auto)
        self.up.download = self.download
        self.settle("tick")
        self.assertEqual(self.calls, [])
        self.up.next_check = 0
        self.assertTrue(self.settle("tick")["pending"])
        self.settle("check")
        self.assertEqual(self.calls, ["update.json", updates.PACKAGE])
        self.assertFalse(self.settle("cancel")["pending"])
        self.settle("disable")
        self.assertFalse(updates.Updater(self.state, True).auto)

    def offline(self):
        raise OSError("offline")

    def test_reject_corruption_and_paths(self):
        for data in (self.data[:-1], b"!" + self.data[1:]):
            with self.assertRaises(ValueError):
                updates.verify(data, manifest(self.data))
        for name in ("../escape", "/absolute", "app/../../escape", "dir\\file"):
            data = archive(name)
            with self.assertRaises(ValueError):
                updates.verify(data, manifest(data))
        bad = dict(manifest(self.data), url="https://example.invalid/new.zip")
        with self.assertRaises(ValueError):
            updates.available(json.dumps(bad))

    def test_loopback_requires_same_origin_and_fixed_action(self):
        with aegis.local.session(SOURCE / "app", self.db, lambda: {}, self.up) as url:
            target = url.rsplit("/", 1)[0] + "/update"
            headers = {"Content-Type": "application/json", "Origin": "https://example.invalid"}
            data = b'{"action":"check"}'
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(target, data, headers), timeout=3)
            self.assertEqual(err.exception.code, 403)
            headers["Origin"] = "http://" + urlsplit(url).netloc
            with self.assertRaises(HTTPError):
                urlopen(Request(target, b'{"action":"check","url":"other"}', headers), timeout=3)
            self.assertEqual(self.calls, [])
            with urlopen(Request(target, data, headers), timeout=3) as result:
                self.assertTrue(json.load(result)["busy"])
            self.assertTrue(self.settle("status")["pending"])

    def test_install_verified_release_and_preserve_data(self):
        target = self.root / "installed"
        menu = self.root / "menu.desktop"
        start = self.root / "autostart.desktop"
        browser = self.root / "chromium"
        browser.write_text("#!/bin/sh\necho Chromium\n")
        browser.chmod(0o700)
        library.prepare(self.db, bundled=library.BUNDLED)
        library.favorite(self.db, "cardiologia.hipertensao", True)
        with patch.object(aegis, "locations", return_value=(target, menu, start)), \
                patch.dict(os.environ, DISPLAY=":0", PATH=str(self.root) + os.pathsep + os.environ["PATH"]):
            aegis.install()
            aegis.autostart(True)
            saved = start.read_bytes()
            self.settle("check")
            with self.assertRaises(RuntimeError):
                aegis.install(True, self.db, ("9.0.1", self.data))
            self.assertEqual(json.loads((target / "manifest.json").read_text())["version"], aegis.__version__)
            aegis.install(True, self.db, self.up.pending)
            self.assertEqual(json.loads((target / "manifest.json").read_text())["version"], "9.0.0")
            self.assertEqual(start.read_bytes(), saved)
            self.assertEqual(len(list(self.root.glob("installed-anterior-*"))), 1)
            backup = next(self.root.glob("backup-*.sqlite3"))
            for db in (backup, self.db):
                self.assertEqual(aegis.local.catalog(db, {"view": "saved"})["rows"][0]["id"],
                                 "cardiologia.hipertensao")
