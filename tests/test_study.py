from contextlib import closing
from pathlib import Path
import tempfile
import unittest

from aegis import library, study


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        library.prepare(self.path, bundled=library.BUNDLED)
        self.deck = study.read(self.path, "cards")

    def change(self, action, **data):
        return study.change(self.path, dict(action=action, **data))

    def test_cases_match_acervo(self):
        self.assertEqual(len(self.deck), 120)
        self.assertEqual(len({c["category"] for c in self.deck}), 24)
        for row in self.deck:
            self.assertTrue(row["question"] and row["answer"])
            self.assertEqual(row["status"], "pending")
            self.assertIsNone(row["grade"])
        with closing(library.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sections").fetchone()[0], 1248)

    def test_progress_is_bound_to_the_studied_revision(self):
        row = self.deck[0]
        key = dict(id=row["id"], digest=row["digest"])
        self.change("grade", grade="again", **key)
        library.prepare(self.path, bundled=library.BUNDLED)
        self.assertEqual(study.read(self.path, "cards")[0]["grade"], "again")
        self.change("grade", grade="known", **key)
        self.assertEqual(study.read(self.path, "cards")[0]["grade"], "known")
        with closing(library.connect(self.path, "rw")) as db, db:
            db.execute("UPDATE cards SET digest=? WHERE id=?", ("a"*64, row["id"]))
        self.assertIsNone(study.read(self.path, "cards")[0]["grade"])
        with self.assertRaises(ValueError):
            self.change("grade", grade="again", **key)

    def test_history_limit_privacy_and_backup(self):
        for row in self.deck:
            self.change("open", id=row["id"])
        self.change("open", id=self.deck[-2]["id"])
        rows = study.read(self.path, "history")
        self.assertEqual(rows[0]["id"], self.deck[-2]["id"])
        self.assertEqual(len({r["id"] for r in rows}), 20)
        with closing(library.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM recent_reads").fetchone()[0], 20)
        prefs = dict(font=130, shortcuts=["search","cards","updates"], remember=False)
        self.change("settings", value=prefs)
        snap = Path(self.change("backup")["file"])
        self.change("clear")
        self.change("open", id=self.deck[0]["id"])
        self.assertEqual(study.read(self.path, "history"), [])
        self.assertEqual(study.read(snap, "history"), rows)
        self.assertEqual(study.read(snap, "settings"), prefs)

    def test_invalid_preferences(self):
        for value in (None, {"font":150}, dict(study.DEFAULTS, font=200),
                      dict(study.DEFAULTS, remember=1),
                      dict(study.DEFAULTS, shortcuts=["cards"]*3)):
            with self.assertRaises(ValueError):
                self.change("settings", value=value)
        self.assertEqual(study.read(self.path, "settings"), study.DEFAULTS)
