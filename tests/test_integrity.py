from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aegis import cards, integrity, library, study


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "acervo.sqlite3"
        self.key = "neurologia.avc"
        self.packages = integrity.load_all(library.BUNDLED)
        library.prepare(self.db, bundled=library.BUNDLED)

    def modify(self, sql):
        with closing(library.connect(self.db, "rw")) as db, db:
            db.execute(sql, (self.key,))

    def repair(self, confirm=lambda keys: True):
        return integrity.repair(self.db, self.packages.values(), confirm)

    def test_detect_missing_answer_and_restore_without_losing_personal_data(self):
        library.favorite(self.db, self.key, True)
        study.change(self.db, {"action":"open", "id":self.key})
        row = next(c for c in study.read(self.db, "cards") if c["id"] == self.key)
        study.change(self.db, dict(action="grade", id=self.key, digest=row["digest"], grade="known"))
        self.modify("DELETE FROM citations WHERE card=? AND section='resposta'")
        self.modify("DELETE FROM sections WHERE card=? AND id='resposta'")
        self.assertEqual(len(study.read(self.db, "cards")), 119)
        with self.assertRaisesRegex(ValueError, self.key):
            library.inspect_db(self.db)
        with self.assertRaisesRegex(ValueError, self.key):
            study.change(self.db, {"action":"backup"})
        self.assertFalse(list(self.db.parent.glob("backup-*")))
        self.assertIsNone(self.repair(lambda keys: False))
        self.assertEqual(len(study.read(self.db, "cards")), 119)
        old = self.repair()
        self.assertEqual(len(study.read(old, "cards")), 119)
        self.assertEqual(len(study.read(self.db, "cards")), 120)
        self.assertEqual(study.read(self.db, "history")[0]["id"], self.key)
        self.assertTrue(library.read(self.db, self.key)["saved"])
        self.assertEqual(next(c["grade"] for c in study.read(self.db, "cards") if c["id"] == self.key), "known")
        self.assertIsNone(self.repair())

    def test_tampering_with_text_source_or_link_is_detected_even_with_original_digest(self):
        for sql in ("UPDATE sections SET body='outro' WHERE card=? AND id='caso'",
                    "UPDATE sections SET choices='[]' WHERE card=? AND id='inicio'",
                    "UPDATE sources SET url='https://example.org' WHERE card=?",
                    "UPDATE documents SET title='X' WHERE id=?",
                    "DELETE FROM citations WHERE card=?",
                    "UPDATE cards SET status='reviewed' WHERE id=?"):
            with self.subTest(sql=sql):
                self.modify(sql)
                with self.assertRaisesRegex(ValueError, self.key):
                    library.inspect_db(self.db)
                self.repair()
                self.assertEqual(library.inspect_db(self.db), 123)
        self.assertEqual(library.search(self.db, "avc penumbra")[0]["id"], self.key)

    def test_rollback_on_failed_repair(self):
        self.modify("UPDATE sections SET body='bad' WHERE card=?")
        with patch.object(integrity.lookup, "refresh", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                self.repair()
        with self.assertRaisesRegex(ValueError, self.key):
            library.inspect_db(self.db)

    def test_preserve_newer_local_edition(self):
        pack = cards.load(library.NEUROLOGIA)
        pack["version"] += 1
        pack["cards"][0].update(version=2, title="Edição local atualizada")
        library.write(self.db, package=pack)
        report = {}
        library.inspect_db(self.db, report=report)
        self.assertEqual(report["external"], ["aegis.neurologia"])
        self.assertEqual(len(report["verified"]), 24)
        self.assertIsNone(self.repair())
        self.assertEqual(library.read(self.db, self.key)["title"], "Edição local atualizada")

    def test_conflicting_package_and_damaged_backup_cannot_replace_data(self):
        copy = self.db.with_name("candidate.db")
        library.snapshot(self.db, copy)
        with closing(library.connect(copy, "rw")) as db, db:
            db.execute("UPDATE packages SET digest='other' WHERE id='aegis.neurologia'")
        with self.assertRaisesRegex(ValueError, 'divergente'):
            library.restore(self.db, copy)
        with self.assertRaisesRegex(ValueError, 'divergente'):
            integrity.repair(copy, self.packages.values(), lambda keys: True)
        self.assertEqual(library.inspect_db(self.db), 123)
