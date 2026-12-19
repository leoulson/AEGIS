import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from test_launcher import aegis as launcher, SOURCE

library = launcher.library
local = launcher.local


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.db = self.root / "acervo teste.sqlite3"
        library.prepare(self.db)

    def test_cli_and_loopback_use_same_database(self):
        with local.session(SOURCE / "app", self.db, lambda: {"ready": True}) as url:
            base = url.rsplit("/", 1)[0] + "/"
            origin = "http://" + urlsplit(url).netloc
            for name in local.ASSETS:
                with urlopen(base + name, timeout=3) as response:
                    self.assertEqual(response.read(), (SOURCE / "app" / name).read_bytes())
            with urlopen(base + "books?q=criterios") as response:
                self.assertEqual(json.load(response)["rows"][0]["id"], "curation")
            with urlopen(base + "read?id=welcome") as response:
                self.assertEqual(json.load(response), library.read(self.db, "welcome"))
            for resource in [origin + "/books", base + "../aegis.py"]:
                with self.assertRaises(HTTPError):
                    urlopen(resource)
            data = json.dumps({"id": "welcome", "saved": True}).encode()
            request = Request(base + "favorite", data, {"Content-Type": "application/json"})
            with self.assertRaises(HTTPError):
                urlopen(request)
            request.add_header("Origin", origin)
            with urlopen(request) as response:
                self.assertTrue(json.load(response)["ok"])
        library.initialize(self.db)
        library.prepare(self.db)
        self.assertEqual(local.catalog(self.db, {"view": "saved"})["rows"][0]["id"], "welcome")

    def test_card_endpoint_rejects_foreign_origin_and_invalid_updates(self):
        with local.session(SOURCE / "app", self.db, lambda: {}) as url:
            base = url.rsplit("/", 1)[0] + "/"
            sample = (SOURCE.parent / "content/exemplo-fichas.json").read_bytes()
            headers = {"Content-Type": "application/json", "Origin": "https://example.org"}
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(base + "import", sample, headers))
            self.assertEqual(error.exception.code, 403)
            headers["Origin"] = "http://" + urlsplit(url).netloc
            with urlopen(Request(base + "import", sample, headers)) as response:
                self.assertEqual(json.load(response)["changed"], 1)
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(base + "import", sample.replace(b"pending", b"reviewed"), headers))
            self.assertEqual(error.exception.code, 400)
            with urlopen(base + "read?id=aegis.tutorial.leitura") as response:
                self.assertEqual(json.load(response)["card"]["status"], "pending")

    def test_snapshot_restore_preserves_bad_database_and_favorites(self):
        library.favorite(self.db, "offline", True)
        backup = self.root / "backup.db"
        library.snapshot(self.db, backup)
        self.db.write_bytes(b"damaged")
        previous = library.restore(self.db, backup)
        self.assertEqual(previous.read_bytes(), b"damaged")
        self.assertEqual(library.inspect_db(self.db), 3)
        self.assertEqual(local.catalog(self.db, {"view": "saved"})["rows"][0]["id"], "offline")
        with self.assertRaises(sqlite3.Error):
            library.restore(self.db, previous)
        self.assertEqual(library.inspect_db(self.db), 3)

    def test_invalid_import_preserves_documents(self):
        source = self.root / "bad.json"
        doc = dict(library.read(self.db, "welcome"), title="Mudança")
        source.write_text(json.dumps([doc, doc]))
        with self.assertRaises(ValueError):
            library.initialize(self.db, source)
        self.assertNotEqual(library.read(self.db, "welcome")["title"], doc["title"])

    def test_cli_damaged_database_and_failed_diagnostics(self):
        self.db.write_bytes(b"damaged")
        for args in [["-m", "aegis", "--db", str(self.db), "search", "offline"],
                     [str(SOURCE / "aegis.py"), "--db", str(self.db), "--check"]]:
            run = subprocess.run([sys.executable, *args], cwd=SOURCE.parent, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn(b"Traceback", run.stderr)
            self.assertIn(b"--restore", run.stderr + run.stdout)

    def test_broken_command_not_accepted(self):
        with patch.object(launcher.shutil, "which", return_value="/missing/browser"), \
                patch.object(launcher.subprocess, "run", side_effect=OSError):
            self.assertIsNone(launcher.browser_path())

    def test_upgrade_preserves_old_files_and_autostart(self):
        target = self.root / "installed"
        menu = self.root / "menu.desktop"
        start = self.root / "start.desktop"
        with patch.object(launcher, "locations", return_value=(target, menu, start)), \
                patch.object(launcher, "require_linux"), \
                patch.object(launcher, "browser_path", return_value="/browser"), \
                patch.object(library, "DB_DEFAULT", self.db):
            launcher.install()
            launcher.autostart(True)
            original = start.read_bytes()
            (target / "old").touch()
            launcher.install(True)
            self.assertEqual(original, start.read_bytes())
            self.assertTrue(next(self.root.glob("installed-anterior-*/old")).exists())
            self.assertEqual(library.inspect_db(next(self.root.glob("backup-*"))), 3)
            (target / "app/library.js").write_text("alterado")
            result = subprocess.run([sys.executable, str(target / "aegis.py"),
                                     "--check", "--db", str(self.db)], capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("library.js", str(json.loads(result.stdout)["erros"]))

    def test_kiosk_limits_restarts_and_respects_normal_exit(self):
        with patch.object(launcher, "require_linux"), \
                patch.object(launcher, "locations", return_value=(self.root / "app", self.root / "menu.desktop", None)), \
                patch.object(launcher, "diagnostics", return_value={"erros": [], "navegador": "browser"}), \
                patch.object(launcher.time, "sleep"), \
                patch.object(launcher.subprocess, "call", side_effect=[1, 1, 1, 0]) as call:
            with self.assertRaises(RuntimeError):
                launcher.launch(True, self.db)
            self.assertEqual(call.call_count, 3)
            self.assertEqual(launcher.launch(True, self.db), 0)
            self.assertEqual(call.call_count, 4)
            self.assertTrue(call.call_args.args[0][-1].startswith("http://127.0.0.1:"))
