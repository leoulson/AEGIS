"""Regression tests for manual checks from an extracted Linux package and installed sessions."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import unittest
from unittest.mock import patch

from test_launcher import aegis
from test_updates import archive, manifest
from aegis import library, updates


class UpdateButtonTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.target = root / "installed"
        self.menu = root / "menu.desktop"
        self.database = root / "acervo.db"
        self.state = root / "state"
        self.zip = archive()
        self.calls = []
        self.up = updates.Updater(self.state, False, self.download)
        for mock in [patch.object(aegis, "locations", return_value=(self.target,self.menu,root/"desktop")),
                     patch.object(aegis, "require_linux"),
                     patch.object(updates, "PUBLIC_KEY", root/"key.pem")]:
            mock.start()
            self.addCleanup(mock.stop)
        browser = root / "chromium"
        browser.write_text("#!/bin/sh\necho Chromium\n")
        browser.chmod(0o700)
        env = patch.dict(os.environ, DISPLAY=":0", PATH=str(root)+os.pathsep+os.environ["PATH"])
        env.start()
        self.addCleanup(env.stop)

    def download(self, name, limit):
        self.calls.append(name)
        if name == "update.json":
            return json.dumps(manifest(self.zip)).encode()
        return self.zip

    def check(self):
        self.assertTrue(self.up.request("check")["busy"])
        deadline = monotonic()+5
        while monotonic() < deadline:
            result = self.up.request("status")
            if not result["busy"]:
                return result
            sleep(.01)
        self.fail("Timeout")

    def test_extracted_checks_without_automatic_install_or_download_at_boot(self):
        self.state.mkdir()
        (self.state/"auto").touch()
        self.up = updates.Updater(self.state, False, self.download)
        for action in ("tick","online","status"):
            status = self.up.request(action)
            self.assertTrue(status["enabled"])
            self.assertFalse(status["auto"])
        self.assertEqual(self.calls, [])
        with self.assertRaises(ValueError):
            self.up.request("enable")
        self.assertTrue(self.check()["pending"])
        self.assertEqual(self.calls, ["update.json",updates.PACKAGE])
        self.assertFalse(aegis.finish_update(self.up,self.database))
        self.assertFalse(self.target.exists())

    def test_extracted_verified_release_installs_only_when_confirmed(self):
        library.prepare(self.database, bundled=library.BUNDLED)
        library.favorite(self.database,"welcome",True)
        with self.assertRaises(ValueError):
            self.up.request("apply")
        self.assertEqual(self.check()["release"], "9.0.0")
        with self.assertRaises(ValueError):
            self.up.request("install-local")
        self.assertTrue(self.up.request("apply")["reopen"])
        self.assertTrue(aegis.finish_update(self.up,self.database))
        self.assertEqual(aegis.managed_version(self.target,self.menu),"9.0.0")
        copy, = self.target.parent.glob("backup-*.sqlite3")
        self.assertTrue(library.read(copy,"welcome")["saved"])
        self.assertTrue(library.read(self.database,"welcome")["saved"])

    def test_install_current_copy_once_without_network(self):
        self.assertTrue(self.up.request("status")["local"])
        self.up.request("install-local")
        self.assertTrue(aegis.finish_update(self.up,self.database))
        self.assertEqual(self.calls,[])
        again = aegis.prepare_updater(self.target,self.menu)
        self.assertFalse(again.request("status")["local"])
        with self.assertRaises(ValueError):
            again.request("install-local")

    def test_signature_policy_and_unrecognized_directory_cannot_be_overwritten(self):
        updates.PUBLIC_KEY.touch()
        self.assertFalse(self.up.request("status")["local"])
        with self.assertRaises(ValueError):
            self.up.request("install-local")
        updates.PUBLIC_KEY.unlink()
        self.target.mkdir()
        note = self.target / "personal.txt"
        note.write_text("keep")
        guarded = aegis.prepare_updater(self.target,self.menu)
        self.assertTrue(guarded.request("status")["blocked"])
        with self.assertRaises(ValueError):
            guarded.request("install-local")
        self.assertEqual(note.read_text(),"keep")

    def test_newer_installed_copy_blocks_older_release(self):
        self.up.target_version = "10.0.0"
        result = self.check()
        self.assertFalse(result["pending"])
        self.assertFalse(result["local"])
        self.assertEqual(self.calls,["update.json"])
        self.assertIn("10.0.0",result["message"])

    def test_expired_worker_does_not_block_check_or_replace_new_result(self):
        release = Event()
        started = Event()
        def slow(name,limit):
            started.set()
            release.wait(5)
            return self.download(name,limit)
        self.up.download = slow
        self.up.request("check")
        self.assertTrue(started.wait(3))
        self.up.deadline = monotonic()-1
        self.assertFalse(self.up.request("tick")["busy"])
        self.up.download = lambda *args: json.dumps(manifest(self.zip,"0.0.1")).encode()
        self.assertFalse(self.check()["pending"])
        release.set()
        self.assertIn("Nenhuma versão",self.up.request("status")["message"])

    def test_automatic_install_on_normal_exit_preserved(self):
        aegis.install()
        self.up = updates.Updater(self.state, True, self.download)
        self.assertTrue(self.check()["pending"])
        self.assertFalse(aegis.finish_update(self.up,self.database))
        self.assertEqual(aegis.managed_version(self.target,self.menu),"9.0.0")
