"""Exercise the 0.5.0-alpha update and recovery boundaries in temporary directories."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from test_launcher import SOURCE, aegis
from test_updates import archive, manifest
from aegis import library, recovery, study, updates


class Sandbox(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.public = self.root / "update.pem"
        key = patch.object(updates, "PUBLIC_KEY", self.public)
        key.start()
        self.addCleanup(key.stop)


class Update049(Sandbox):
    def setUp(self):
        super().setUp()
        self.data = archive()
        self.advertised = manifest(self.data)
        self.calls = []
        self.up = updates.Updater(self.root / "state", True, self.download)

    def download(self, name, limit):
        self.calls.append(name)
        if name == "update.json":
            return json.dumps(self.advertised).encode()
        return self.data

    def settle(self, action="status"):
        status = self.up.request(action)
        deadline = monotonic() + 8
        while status["busy"] and monotonic() < deadline:
            sleep(.01)
            status = self.up.request("status")
        self.assertFalse(status["busy"])
        return status

    def test_preview_is_read_only_and_suspends_automation(self):
        preview = self.settle("consultar")["preview"]
        expected = dict(release="9.0.0", signed=False, size=len(self.data),
                        sha256=sha256(self.data).hexdigest())
        self.assertEqual(preview, expected)
        preview.clear()
        for action in ("enable", "tick", "online"):
            self.assertEqual(self.settle(action)["preview"], expected)
        with self.assertRaises(ValueError):
            self.up.request("apply")
        self.assertIsNone(self.settle("cancel")["preview"])
        self.assertEqual(self.calls, ["update.json"])
        self.assertEqual(self.up.finish(), (None, False))

    def test_changed_digest_requires_new_consent_before_download(self):
        self.advertised["sha256"] = "0" * 64
        self.settle("consultar")
        self.advertised = manifest(self.data)
        changed = self.settle("check")
        self.assertFalse(changed["pending"])
        self.assertEqual(changed["preview"]["sha256"], self.advertised["sha256"])
        self.assertEqual(self.calls, ["update.json"] * 2)
        ready = self.settle("check")
        self.assertEqual(self.calls, ["update.json"] * 3 + [updates.PACKAGE])
        self.assertTrue(ready["pending"])
        self.assertIsNone(ready["preview"])
        self.assertEqual(ready["source"], "github")
        self.assertEqual(ready["sha256"], self.advertised["sha256"])
        self.assertEqual(ready["size"], len(self.data))
        self.assertFalse(ready["signed"])
        self.assertTrue(self.up.request("apply")["reopen"])
        self.assertEqual(self.up.finish(), (("9.0.0", self.data), True))

    def test_loopback_can_preview_but_cannot_select_local_paths(self):
        with aegis.local.session(SOURCE / "app", self.root / "db", lambda: {}, self.up) as url:
            endpoint = url.rsplit("/", 1)[0] + "/update"
            headers = {"Content-Type": "application/json", "Origin": "http://" + urlsplit(url).netloc}

            def post(**body):
                request = Request(endpoint, json.dumps(body).encode(), headers)
                with urlopen(request, timeout=3) as result:
                    return json.load(result)

            for body in (dict(action="media"), dict(action="check", folder=str(self.root)),
                         dict(action="consultar", path=str(self.root))):
                with self.assertRaises(HTTPError) as caught:
                    post(**body)
                self.assertEqual(caught.exception.code, 400)
            post(action="consultar")
            self.settle()
            self.assertEqual(post(action="status")["preview"]["release"], "9.0.0")
            self.assertEqual(self.calls, ["update.json"])
            self.assertFalse(post(action="cancel")["pending"])

    def test_legacy_check_still_applies_on_close(self):
        self.assertTrue(self.settle("check")["pending"])
        self.assertEqual(self.up.finish(), (("9.0.0", self.data), False))

    def test_manual_failure_does_not_schedule_unconfirmed_download(self):
        with patch.object(self.up, "download", side_effect=OSError):
            self.assertFalse(self.settle("consultar")["retry"])
        self.settle("consultar")
        with patch.object(self.up, "download", side_effect=OSError):
            self.assertFalse(self.settle("check")["retry"])
        self.assertFalse(self.settle("online")["pending"])
        self.assertEqual(self.calls, ["update.json"])

    def signed_media(self):
        openssl = "/usr/bin/openssl"
        if not Path(openssl).is_file():
            self.skipTest("OpenSSL required for temporary Ed25519 test signatures")
        media = self.root / "usb"
        media.mkdir()
        private = self.root / "private.pem"
        raw = media / "update.json"
        raw.write_bytes(json.dumps(self.advertised).encode())
        (media / updates.PACKAGE).write_bytes(self.data)
        for args in (["genpkey", "-algorithm", "Ed25519", "-out", private],
                     ["pkey", "-in", private, "-pubout", "-out", self.public],
                     ["pkeyutl", "-sign", "-rawin", "-inkey", private,
                      "-in", raw, "-out", media / "update.sig"]):
            subprocess.run([openssl, *args], check=True, capture_output=True, timeout=10)
        private.unlink()
        self.public.chmod(0o644)
        return media

    def test_no_key_or_extracted_installation_rejects_media(self):
        with self.assertRaises(ValueError):
            self.up.prepare_media(self.root)
        self.public.touch()
        portable = updates.Updater(self.root / "portable", False, self.download)
        with self.assertRaises(ValueError):
            portable.prepare_media(self.root)
        with self.assertRaises(ValueError):
            self.up.request(str(self.root))

    def test_media_is_local_and_never_installs_on_close(self):
        self.up.prepare_media(self.signed_media())
        status = self.settle()
        self.assertTrue(status["pending"], status["message"])
        self.assertTrue(status["signed"])
        self.assertEqual(status["source"], "media")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.up.finish(), (None, False))

    def test_signed_media_confirmation_uses_verified_bytes(self):
        media = self.signed_media()
        self.up.prepare_media(media)
        self.assertTrue(self.settle()["pending"])
        (media / updates.PACKAGE).unlink()
        self.up.request("apply")
        self.assertEqual(self.up.finish(), (("9.0.0", self.data), True))

    def test_key_removed_before_installation(self):
        self.up.prepare_media(self.signed_media())
        self.assertTrue(self.settle()["pending"])
        self.up.request("apply")
        self.public.unlink()
        self.assertEqual(self.up.finish(), (None, False))

    def test_bad_media_never_falls_back_to_network(self):
        media = self.signed_media()
        alias = self.root / "link"
        alias.symlink_to(media, target_is_directory=True)
        self.up.prepare_media(alias)
        self.assertFalse(self.settle()["pending"])
        for name in ("update.json", "update.sig", updates.PACKAGE):
            path = media / name
            original = path.read_bytes()
            for fault in ("tamper", "missing", "link", "fifo"):
                with self.subTest(name=name, fault=fault):
                    path.unlink()
                    if fault == "tamper":
                        path.write_bytes(bytes([original[0] ^ 1]) + original[1:])
                    elif fault == "link":
                        saved = self.root / name
                        saved.write_bytes(original)
                        path.symlink_to(saved)
                    elif fault == "fifo":
                        os.mkfifo(path)
                    self.up.prepare_media(media)
                    status = self.settle()
                    self.assertFalse(status["pending"])
                    self.assertFalse(status["retry"])
                    self.assertIsNone(status["preview"])
                    path.unlink(missing_ok=True)
                    path.write_bytes(original)
        self.assertEqual(self.calls, [])


class Recovery049(Sandbox):
    def test_backup_bound_to_database_and_content(self):
        db = self.root / "library.db"
        library.initialize(db)
        backup = study.backup_before_update(db)
        recovery.require_auto_backup(db, backup)
        for database, copy in ((db, None), (self.root / "another.db", backup),
                               (db, self.root.parent / backup.name)):
            with self.assertRaises(ValueError):
                recovery.require_auto_backup(database, copy)
        backup.write_bytes(b"alterado")
        with self.assertRaises(ValueError):
            recovery.require_auto_backup(db, backup)

    def test_failed_backup_prevents_application_swap(self):
        db = self.root / "library.db"
        target = self.root / "app"
        menu = self.root / "app.desktop"
        save = study.backup_before_update

        def tamper(database):
            path = save(database)
            path.write_bytes(b"incompleto")
            return path

        with patch.object(aegis, "locations", return_value=(target, menu, None)), \
                patch.object(aegis, "require_linux"), patch.object(aegis, "browser_path", return_value="GTK3"):
            aegis.install(database=db)
            library.initialize(db)
            before = (target / "manifest.json").read_bytes()
            with patch.object(study, "backup_before_update", side_effect=tamper), \
                    patch.object(recovery, "exchange") as swap:
                with self.assertRaises(ValueError):
                    aegis.install(upgrade=True, database=db)
                swap.assert_not_called()
            self.assertEqual(before, (target / "manifest.json").read_bytes())

    def test_recovery_marker_is_strict_and_pins_original_manifest(self):
        target = self.root / "app"
        previous = self.root / "app-anterior-test"
        target.mkdir()
        previous.mkdir()
        manifest_path = previous / "manifest.json"
        manifest_path.write_bytes(b"{}")
        recovery.arm(target, previous, previous)
        marker = target / "first-start.json"
        raw = marker.read_text()
        self.assertEqual(recovery.trial_source(target, "0.5.0-alpha"), previous)
        for bad in ('{"previous":"extra",' + raw[1:], '{"extra":1,' + raw[1:],
                    raw.replace(previous.name, "../" + previous.name),
                    raw.replace(json.dumps(previous.name), "42"), " " * (updates.CHUNK + 1) + raw):
            marker.write_text(bad)
            with self.assertRaises(ValueError):
                recovery.trial_source(target, "0.5.0-alpha")
        marker.write_text(raw)
        manifest_path.write_bytes(b"{} ")
        with self.assertRaises(ValueError):
            recovery.trial_source(target, "0.5.0-alpha")
        manifest_path.write_bytes(b"{}")
        for path in (manifest_path, marker):
            saved = path.rename(self.root / path.name)
            path.symlink_to(saved)
            with self.assertRaises(ValueError):
                recovery.trial_source(target, "0.5.0-alpha")
            path.unlink()
            saved.rename(path)
