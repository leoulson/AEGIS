"""Check local handoff integrity without modifying any installed release or key."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_launcher import aegis
from aegis import recovery, updates


class Recovery046(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.target = self.root / "app"
        self.previous = self.root / "app-anterior-local"
        aegis.stage(self.previous, self.target)
        self.manifest = self.previous / "manifest.json"
        self.info = json.loads(self.manifest.read_bytes())

    def test_manifest_cannot_omit_runtime_or_documentation(self):
        for name in ("aegis/reading_tools.py", "aegis/__main__.py", "LEIA-ME.md",
                     "app/vendor/LICENSE-lucide", "origem.json"):
            with self.subTest(name=name):
                data = dict(self.info, files=self.info["files"].copy())
                del data["files"][name]
                self.manifest.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "incompleto"):
                    recovery.rollback(self.target, self.previous)
                self.assertFalse(self.target.exists())

    def test_manifest_version_and_duplicates_are_checked_before_swap(self):
        self.target.mkdir()
        app = self.target / "aegis.py"
        app.write_bytes(b"preservar")
        self.manifest.write_text('{"version":"9.9.9",' + json.dumps(self.info)[1:])
        with self.assertRaisesRegex(ValueError, "repetidos"):
            recovery.rollback(self.target, self.previous)
        self.info["version"] = "9.9.9"
        self.manifest.write_text(json.dumps(self.info))
        with self.assertRaisesRegex(ValueError, "versão"):
            recovery.rollback(self.target, self.previous)
        self.assertEqual(app.read_bytes(), b"preservar")

    def test_previous_045_layout_still_accepted(self):
        self.info["version"] = "0.4.5"
        del self.info["files"]["aegis/reading_tools.py"]
        init = self.previous / "aegis/__init__.py"
        init.write_bytes(b"__version__ = '0.4.5'\n")
        self.info["files"]["aegis/__init__.py"] = sha256(init.read_bytes()).hexdigest()
        self.manifest.write_text(json.dumps(self.info))
        self.assertEqual(recovery.rollback(self.target, self.previous), ("0.4.5", None))
        self.assertFalse((self.target / "aegis/reading_tools.py").exists())

    def test_public_key_replacement_during_read(self):
        key = self.root / 'trusted.pem'
        replacement = self.root / 'next.pem'
        for file in (key, replacement):
            file.write_bytes(b"fixture")
            file.chmod(0o644)
        original = os.fstat

        def provision(fd):
            attrs = original(fd)
            replacement.replace(key)
            return attrs

        with patch.object(updates, "PUBLIC_KEY", key):
            with patch.object(os, "fstat", side_effect=provision):
                with self.assertRaises(updates.SignatureError):
                    updates.trusted_key()
            link = self.root / 'link.pem'
            key.rename(link)
            key.symlink_to(link)
            with self.assertRaises(updates.SignatureError):
                updates.trusted_key()
