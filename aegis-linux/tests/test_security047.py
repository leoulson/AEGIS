"""Space preflight, Linux atomic handoff and interruption tests in isolated directories."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_launcher import aegis
from test_updates import archive, manifest
from aegis import library, recovery, updates


class Update047Tests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.target = self.root / "app"
        self.staged = self.root / "stage"
        self.previous = self.root / "app-anterior-test"
        self.db = self.root / "library" / "db"
        self.db.parent.mkdir()
        self.db.write_bytes(b"catalog")

    def test_space_before_download_and_after_verification(self):
        data = archive()
        calls = []

        def fetch(name, limit):
            calls.append(name)
            return data if name == updates.PACKAGE else json.dumps(manifest(data)).encode()

        up = updates.Updater(self.root/"updates", True, fetch, database=self.db)
        for free, expected in (([0], ["update.json"]), ([10**9, 0], ["update.json", updates.PACKAGE])):
            calls.clear()
            with patch.object(updates, "disk_usage", side_effect=[SimpleNamespace(free=n) for n in free]):
                up._check()
            self.assertEqual(calls, expected)
            result = up.request("status")
            self.assertFalse(result["retry"] or result["pending"])
            self.assertIn("Espaço insuficiente", result["message"])

    def test_shared_budget_includes_backup_and_wal(self):
        (self.db.parent/"db-wal").write_bytes(b"x"*4096)
        with patch.object(updates, "disk_usage") as disk:
            disk.return_value.free = 2*1024*1024 + updates.CHUNK + 1024
            updates.require_space(self.root, 100)
            with self.assertRaises(updates.StorageError):
                updates.require_space(self.root, 100, self.db)

    def test_check_backup_volume_separately(self):
        original = Path.stat

        def separate(path, **kwargs):
            return SimpleNamespace(st_dev=-1) if path == self.db.parent else original(path, **kwargs)

        with patch.object(Path, "stat", separate), patch.object(updates, "disk_usage") as disk:
            disk.side_effect = lambda path: SimpleNamespace(free=0 if path == self.db.parent else 10**9)
            with self.assertRaisesRegex(updates.StorageError, "backup"):
                updates.require_space(self.root, 512, self.db)

    def test_local_install_shortage_preserves_data(self):
        menu = self.root/"desktop"
        with patch.object(aegis, "locations", return_value=(self.target, menu, None)), \
                patch.object(aegis, "require_linux"), patch.object(aegis, "browser_path", return_value="GTK3"), \
                patch.object(updates, "disk_usage", return_value=SimpleNamespace(free=0)), \
                patch.object(aegis, "stage") as stage:
            with self.assertRaises(updates.StorageError):
                aegis.install(database=self.db)
            stage.assert_not_called()
        self.assertEqual(self.db.read_bytes(), b"catalog")
        self.assertFalse(self.target.exists() or menu.exists())

    def test_interruptions_before_and_after_atomic_swap(self):
        for path, value in ((self.target, "original"), (self.staged, "replacement")):
            path.mkdir()
            (path/"manifest.json").write_text(value)
        recovery.arm(self.staged, self.previous, self.target)
        sync = library._sync_folder
        for after in (False, True):
            def interrupt(folder):
                if folder == self.root and after == ((self.target/"manifest.json").read_text() == "replacement"):
                    raise KeyboardInterrupt
                sync(folder)
            with patch.object(library, "_sync_folder", side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
                recovery.exchange(self.staged, self.target, self.previous)
            self.assertEqual(self.db.read_bytes(), b"catalog")
            if not after:
                self.assertEqual((self.target/"manifest.json").read_text(), "original")
                with self.assertRaisesRegex(ValueError, "inválido"):
                    recovery.rollback(self.target, self.previous)
                self.previous.rename(self.staged)
        self.assertEqual((self.target/"manifest.json").read_text(), "replacement")
        self.assertEqual((self.previous/"manifest.json").read_text(), "original")
        self.assertEqual(recovery.trial_source(self.target, "0.4.7"), self.previous)

    def test_unsupported_exchange_does_not_move_active_app(self):
        self.target.mkdir()
        self.staged.mkdir()
        (self.target/"aegis.py").write_text("original")
        with patch("ctypes.CDLL") as libc:
            libc.return_value.renameat2.return_value = -1
            with self.assertRaisesRegex(OSError, "Troca atômica"):
                recovery.exchange(self.staged, self.target, self.previous)
        self.assertEqual((self.target/"aegis.py").read_text(), "original")
        self.assertFalse(self.previous.exists())
        self.assertTrue(self.staged.exists())
