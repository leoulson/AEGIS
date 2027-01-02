"""Regression tests for the local study report, private history and update preview."""
from contextlib import closing
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from aegis import integrity, learning, library, practice, study, updates


class ProgressTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "catalog.db"
        library.prepare(self.path, bundled=library.BUNDLED)

    def test_totals_survive_history_limit_and_focus_is_restricted(self):
        with self.assertRaises(ValueError):
            practice.start(self.path, focus=True)
        area = practice.overview(self.path)["areas"][0]["category"]
        pool = practice.start(self.path, category=area, limit=100)["questions"]
        for _ in range(21):
            exam = practice.start(self.path, category=area, limit=1)
            practice.finish(self.path, exam["session"], [None], 7)
        data = learning.summary(self.path)
        self.assertEqual((len(data["series"]), len(data["calendar"])), (30, 7))
        self.assertEqual(data["totals"]["sessions"], 21)
        self.assertEqual(sum(day["seconds"] for day in data["series"][-7:]), 147)
        self.assertEqual(data["areas"], [dict(area=area, correct=0, accuracy=0, attempts=21)])
        focus = practice.start(self.path, limit=100, focus=True)
        self.assertEqual({q["id"] for q in pool}, {q["id"] for q in focus["questions"]})
        with self.assertRaises(ValueError):
            practice.start(self.path, category=area, focus=True)

    def test_privacy_preferences_and_csv(self):
        def log():
            study.change(self.path, dict(action="reading-time", seconds=75))
            study.change(self.path, dict(action="search", term="Árvore fictícia"))
        log()
        with closing(library.connect(self.path)) as db:
            self.assertIn("Árvore fictícia", learning.search_terms(db, "arvo"))
        study.change(self.path, dict(action="settings", value=dict(study.DEFAULTS, remember=False)))
        log()
        with closing(library.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM search_terms").fetchone()[0], 0)
        with self.assertRaises(ValueError):
            study.change(self.path, dict(action="reading-time", seconds=1801))
        self.assertEqual(learning.summary(self.path)["totals"]["reading"], 75)
        out = self.path.parent / learning.export(self.path)["file"]
        with out.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual(len(rows), 32)
        self.assertEqual(rows[-1][-1], "75")
        self.assertNotIn("fictícia", str(rows))

    def test_editorial_import_backs_up_only_on_change(self):
        package = next(iter(integrity.load_all(library.BUNDLED).values()))
        with library.exclusive(self.path.with_suffix(".lock")):
            self.assertEqual(library.import_cards(self.path, package), 0)
            self.assertFalse(list(self.path.parent.glob("backup-auto-*")))
            package = dict(package, version=package["version"] + 1)
            library.import_cards(self.path, package)
        backup, = self.path.parent.glob("backup-auto-*.sqlite3")
        self.assertEqual(library.inspect_db(backup), 153)

    def test_preview_requires_matching_package_and_clean_text(self):
        info = {"version": "1.2.3", "sha256": "a" * 64, "size": 300}
        doc = dict(package=info, notes="Atualização do acervo")
        def fetch(name, limit):
            return json.dumps(doc).encode()
        self.assertEqual(updates.release_preview(fetch, info, None), doc["notes"])
        self.assertEqual(updates.release_preview(fetch, dict(info, size=20), None), "")
        doc["notes"] = "a" * 321
        self.assertEqual(updates.release_preview(fetch, info, None), "")

    def test_plan_uses_due_cards_and_real_activity(self):
        with closing(library.connect(self.path)) as db:
            self.assertTrue(any(t.startswith("AVC") for t in learning.search_terms(db, "derrame cerebral")))
        self.assertEqual(learning.summary(self.path)["weekly"]["current"]["attempts"], 0)
        test = practice.start(self.path, limit=1)
        practice.finish(self.path, test["session"], [None], 9)
        key = practice.document(test["questions"][0]["id"])
        with closing(library.connect(self.path, "rw")) as db, db:
            db.execute("UPDATE review_schedule SET due_at=1 WHERE doc=?", (key,))
        data = learning.summary(self.path)
        self.assertEqual(data["plan"]["readings"][0]["id"], key)
        self.assertEqual(data["plan"]["due"], 1)
        self.assertEqual(data["weekly"]["current"]["seconds"], 9)
        self.assertEqual(data["weekly"]["previous"]["seconds"], 0)
        self.assertEqual(data["errors"], 1)
