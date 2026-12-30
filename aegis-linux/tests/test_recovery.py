from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_launcher import aegis
from aegis import library, recovery, study


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.app = self.root / "app"
        self.db = self.root / "catalog.db"
        self.previous = self.root / "app-anterior-test"

    def menu(self, *keys):
        with patch("builtins.input", side_effect=keys), redirect_stdout(io.StringIO()):
            recovery.menu(self.app, self.db)

    def test_recover_data_only_after_confirmation(self):
        library.prepare(self.db)
        study.change(self.db, {"action":"backup"})
        self.db.write_bytes(b"corrupt")
        self.menu("1", "1", "")
        self.assertEqual(self.db.read_bytes(), b"corrupt")
        self.menu("1", "1", "RESTAURAR")
        library.inspect_db(self.db)
        self.assertEqual(next(self.root.glob("catalog.db.anterior-*")).read_bytes(), b"corrupt")

    def test_unusable_backup_does_not_replace_live_database(self):
        library.prepare(self.db)
        (self.root / "backup-invalid.sqlite3").write_bytes(b"invalid")
        with self.assertRaises((ValueError, aegis.sqlite3.Error, RuntimeError)):
            self.menu("1", "1", "RESTAURAR")
        library.inspect_db(self.db)

    def test_recover_application_and_pause_auto(self):
        aegis.stage(self.previous, self.app)
        (self.previous / "extra.py").write_text("unlisted")
        self.app.mkdir()
        (self.app / "aegis.py").write_text("broken")
        state = self.root / "app-updates"
        state.mkdir()
        (state / "auto").touch()
        self.menu("2", "1", "RESTAURAR")
        self.assertFalse((state / "auto").exists())
        self.assertFalse((self.app / "extra.py").exists())
        self.assertEqual((self.app / "aegis.py").read_bytes(), (self.previous / "aegis.py").read_bytes())
        self.assertEqual(next(self.root.glob("app-preservado-*/aegis.py")).read_text(), "broken")

    def test_corruption_and_symlinks_are_rejected(self):
        aegis.stage(self.previous, self.app)
        script = self.previous / "aegis.py"
        copy = self.root / "copy.py"
        copy.write_bytes(script.read_bytes())
        script.write_text("corrupt")
        with self.assertRaises(ValueError):
            recovery.rollback(self.app, self.previous)
        script.unlink()
        script.symlink_to(copy)
        with self.assertRaises(ValueError):
            recovery.rollback(self.app, self.previous)
        self.assertFalse(self.app.exists())

    def test_manifest_missing_required_file_cannot_replace_app(self):
        import json
        aegis.stage(self.previous, self.app)
        manifest = self.previous / "manifest.json"
        data = json.loads(manifest.read_text())
        del data["files"]["app/study.js"]
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "incompleto"):
            recovery.rollback(self.app, self.previous)
        self.assertFalse(self.app.exists())

    def test_repair_menu_requires_confirmation(self):
        from contextlib import closing
        library.prepare(self.db, bundled=library.BUNDLED)
        with closing(library.connect(self.db, "rw")) as db, db:
            db.execute("UPDATE sections SET body='x' WHERE card='neurologia.avc'")
        self.menu("3", "")
        with self.assertRaisesRegex(ValueError, "neurologia.avc"):
            library.inspect_db(self.db)
        self.menu("3", "REPARAR")
        self.assertEqual(library.inspect_db(self.db), 103)
        self.assertEqual(len(list(self.root.glob("*.antes-do-reparo-*"))), 1)
