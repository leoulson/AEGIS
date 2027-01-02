"""Organizer works offline on shared, upgraded and restored libraries."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aegis import library, study


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        library.prepare(self.path, bundled=library.BUNDLED)
        self.doc = "pediatria.bronquiolite"

    def change(self, action, **fields):
        return study.change(self.path, dict(action=action, **fields))

    def organizer(self):
        return study.read(self.path, "organizer")

    def test_folders_and_review_are_independent(self):
        self.change("organize", id=self.doc, folder="  Pediatria  ", review=True)
        self.change("organize", id="welcome", folder="Aulas", review=False)
        self.assertEqual(self.organizer()["folders"], ["Aulas", "Pediatria"])
        self.assertTrue(library.read(self.path, self.doc)["saved"])
        self.change("organize", id="welcome", folder="", review=False)
        self.assertTrue(library.read(self.path, "welcome")["saved"])
        library.favorite(self.path, "welcome", False)
        library.favorite(self.path, self.doc, False)
        record, = self.organizer()["items"]
        self.assertTrue(record["review"])
        self.assertFalse(record["saved"])
        self.assertEqual(record["folder"], "")
        self.assertEqual(self.organizer()["folders"], [])
        self.change("organize", id=self.doc, folder="", review=False)
        self.assertEqual(self.organizer()["items"], [])

    def test_settings_and_history_clear_preserve_marks(self):
        self.change("organize", id=self.doc, folder="Prova", review=True)
        self.change("position", id=self.doc, position=.65)
        self.assertEqual(self.change("open", id=self.doc)["position"], .65)
        self.assertEqual(self.organizer()["items"][0]["position"], .65)
        self.change("settings", value=dict(study.DEFAULTS, remember=False))
        self.change("position", id=self.doc, position=.93)
        self.assertEqual(self.change("open", id=self.doc)["position"], 0.0)
        self.assertEqual(study.reading_position(self.path, self.doc), 0.0)
        self.assertEqual(self.organizer()["items"][0]["position"], 0.0)
        self.assertEqual(self.organizer()["suggestions"], [])
        self.change("settings", value=study.DEFAULTS)
        self.assertEqual(study.reading_position(self.path, self.doc), .65)
        self.change("clear")
        self.assertEqual(study.reading_position(self.path, self.doc), 0.0)
        self.assertEqual(self.organizer()["suggestions"], [])
        item, = self.organizer()["items"]
        self.assertTrue(item["saved"] and item["review"])
        self.assertEqual(item["folder"], "Prova")

    def test_suggestions_exclude_recent_reads(self):
        self.assertFalse(self.organizer()["suggestions"])
        self.change("open", id=self.doc)
        first = self.organizer()["suggestions"]
        self.assertEqual(len(first), 3)
        self.assertTrue(all(r["category"] == "Pediatria" and r["id"] != self.doc for r in first))
        self.change("open", id=first[0]["id"])
        self.assertNotIn(first[0]["id"], [r["id"] for r in self.organizer()["suggestions"]])

    def test_positions_expire_on_revision_and_are_bounded(self):
        for row in study.read(self.path, "cards"):
            self.change("position", id=row["id"], position=.42)
        self.assertEqual(len(self.organizer()["items"]), 20)
        self.change("position", id=self.doc, position=1)
        self.assertEqual(study.reading_position(self.path, self.doc), 1.0)
        self.change("position", id=self.doc, position=0)
        self.assertEqual(study.reading_position(self.path, self.doc), 0.0)
        self.change("position", id=self.doc, position=.5)
        with closing(library.connect(self.path, "rw")) as db, db:
            db.execute("UPDATE cards SET digest='new' WHERE id=?", (self.doc,))
        self.assertEqual(study.reading_position(self.path, self.doc), 0.0)
        self.assertNotIn(self.doc, [row["id"] for row in self.organizer()["items"]])

    def test_invalid_actions_do_not_mark_document(self):
        for value in (False, -1, 2, .0 - .01, float("nan"), float("inf"), ["a"], "0.5"):
            with self.assertRaises(ValueError):
                self.change("position", id=self.doc, position=value)
        for folder in ("A" * 49, "A\nB", "A\0B", 0, None):
            with self.assertRaises(ValueError):
                self.change("organize", id=self.doc, folder=folder, review=False)
        with self.assertRaises(ValueError):
            self.change("organize", id=self.doc, folder="A", review=1)
        with self.assertRaises(ValueError):
            self.change("organize", id="missing", folder="A", review=True)
        with self.assertRaises(ValueError):
            self.change("position", id="missing", position=.4)
        self.assertEqual(self.organizer()["items"], [])

    def test_migrate_current_library_and_restore_both_versions(self):
        library.favorite(self.path, self.doc, True)
        self.change("open", id=self.doc)
        with closing(library.connect(self.path, "rw")) as db, db:
            db.execute("DROP TABLE reading_positions")
            db.execute("DROP TABLE study_organizer")
        old = Path(self.change("backup")["file"])
        self.assertEqual(library.prepare(self.path, bundled=library.BUNDLED), 153)
        self.assertTrue(self.organizer()["items"][0]["saved"])
        self.change("organize", id=self.doc, folder="Leituras", review=True)
        self.change("position", id=self.doc, position=.37)
        modern = Path(self.change("backup")["file"])
        expected = self.organizer()
        library.restore(self.path, old)
        library.prepare(self.path, bundled=library.BUNDLED)
        self.assertEqual(self.organizer()["folders"], [])
        self.assertEqual(study.read(self.path, "history")[0]["id"], self.doc)
        library.restore(self.path, modern)
        library.prepare(self.path, bundled=library.BUNDLED)
        self.assertEqual(self.organizer(), expected)
