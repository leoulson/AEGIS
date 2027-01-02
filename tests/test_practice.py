"""Exercise the shared offline question bank, revision queue and study notebook."""
from contextlib import closing
from datetime import date, datetime
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from aegis import cards, library, notebook, practice, study
from aegis.more_questions import EXTRA

QUESTIONS = practice.catalog()


def answer(question):
    return question["options"].index(QUESTIONS[question["id"]][1][0][0])


class PracticeTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        library.prepare(self.path, bundled=library.BUNDLED)
        self.doc = next(iter(QUESTIONS))

    def test_complete_bank_and_correction_match_card_revisions(self):
        bank = practice.overview(self.path)
        self.assertEqual((len(QUESTIONS), bank["total"], len(bank["areas"])), (200, 200, 30))
        self.assertEqual(sum(area["total"] for area in bank["areas"]), 200)
        deck = {c["id"]: c for c in study.read(self.path, "cards")}
        exam = practice.start(self.path, limit=200)
        questions = exam["questions"]
        self.assertEqual(len(questions), 200)
        self.assertEqual({q["id"] for q in questions}, set(QUESTIONS))
        for question in questions:
            self.assertEqual(set(question), {"id", "question", "options"})
            key = question["id"]
            doc = practice.document(key)
            card = deck[doc]
            self.assertEqual(card["digest"], QUESTIONS[key][0])
            self.assertEqual(question["question"], card["question"] if key == doc else EXTRA[doc][1])
            self.assertEqual(len(set(question["options"])), 3)
        choices = [answer(q) for q in questions]
        result = practice.finish(self.path, exam["session"], choices, 123)
        self.assertEqual((result["score"], result["total"], len(result["items"])), (200, 200, 200))
        for question, item, choice in zip(questions, result["items"], choices):
            key = question["id"]
            self.assertEqual((item["id"], item["options"]), (key, question["options"]))
            self.assertEqual((item["answer"], item["selected"]), (choice, choice))
            self.assertEqual(item["explanation"], deck[key]["answer"] if "#" not in key else EXTRA[practice.document(key)][2])
            self.assertEqual(dict(zip(item["options"], item["reasons"])), dict(QUESTIONS[key][1]))
            self.assertTrue(all(reason.strip() for reason in item["reasons"]))
        self.assertFalse(practice.overview(self.path)["errors"])
        with closing(library.connect(self.path)) as db:
            self.assertIsNone(db.execute("SELECT contents FROM exams").fetchone()[0])

    def test_mistakes_revisit_without_duplicates_and_reject_replay(self):
        area = practice.overview(self.path)["areas"][0]
        initial = practice.start(self.path, category=area["category"], limit=200)
        self.assertEqual(len(initial["questions"]), area["total"])
        selected = [answer(q) for q in initial["questions"]]
        selected[0] = (selected[0] + 1) % 3
        key = initial["questions"][0]["id"]
        now = int(datetime(2026, 12, 28, 12).timestamp())
        with patch("aegis.reviews.time", return_value=now) as clock:
            result = practice.finish(self.path, initial["session"], selected, 0)
            self.assertEqual(result["score"], area["total"] - 1)
            with self.assertRaises(ValueError):
                practice.finish(self.path, initial["session"], selected, 0)
            mistake, = practice.overview(self.path)["errors"]
            self.assertEqual((mistake["id"], mistake["category"]), (key, area["category"]))
            retry = practice.start(self.path, errors=True)
            self.assertEqual([q["id"] for q in retry["questions"]], [key])
            skipped = practice.finish(self.path, retry["session"], [None], 15)
            self.assertIsNone(skipped["items"][0]["selected"])
            self.assertEqual(practice.overview(self.path)["errors"], [mistake])
            self.assertEqual(study.read(self.path, "reviews")["due"], 0)
            clock.return_value = now + 600
            reviews = study.read(self.path, "reviews")
            self.assertEqual((reviews["due"], reviews["queue"][0]["id"]), (1, practice.document(key)))
            self.assertEqual(reviews["difficult"][0]["errors"], 2)
            last = practice.start(self.path, errors=True)
            practice.finish(self.path, last["session"], [answer(last["questions"][0])], 8)
            self.assertFalse(practice.overview(self.path)["errors"])
            with self.assertRaises(ValueError):
                practice.start(self.path, errors=True)

    def test_bad_input_keeps_session_open_without_scoring(self):
        for params in (dict(limit=True), dict(limit=0), dict(limit=201), dict(limit=2.5),
                       dict(errors=1), dict(category=None), dict(category="ausente")):
            with self.assertRaises(ValueError):
                practice.start(self.path, **params)
        exam = practice.start(self.path, limit=1)
        for choices, seconds in (([], 1), ([0, 0], 0), ([True], 3), (["1"], 0), ([3], 1),
                                 ([-1], 1), ([1], -1), ([1], False), ([1], 31536001)):
            with self.assertRaises(ValueError):
                practice.finish(self.path, exam["session"], choices, seconds)
        self.assertFalse(practice.overview(self.path)["history"])
        self.assertFalse(practice.overview(self.path)["errors"])
        practice.finish(self.path, exam["session"], [None], 10)

    def test_replacing_a_case_invalidates_session_without_partial_grades(self):
        exam = practice.start(self.path, limit=2)
        key = practice.document(exam["questions"][-1]["id"])
        for source in library.BUNDLED:
            package = cards.load(source)
            card = next((c for c in package["cards"] if c["id"] == key), None)
            if card:
                package["version"] += 1
                card["version"] += 1
                library.write(self.path, package=package)
                break
        self.assertEqual(practice.overview(self.path)["total"], 198 if key in EXTRA else 199)
        with self.assertRaises(ValueError):
            practice.finish(self.path, exam["session"], [None, None], 5)
        self.assertFalse(practice.overview(self.path)["errors"])
        self.assertFalse(practice.overview(self.path)["history"])
        self.assertFalse(study.read(self.path, "reviews")["difficult"])

    def test_incomplete_session_and_invalid_permutations_do_not_produce_grades(self):
        exam = practice.start(self.path, limit=2)
        with closing(library.connect(self.path)) as db:
            first, second = json.loads(db.execute("SELECT contents FROM exams").fetchone()[0])
        for data in (None, "{", "[]", json.dumps([first]), json.dumps([first, first]),
                     json.dumps([first, [*second[:2], [0, 1, True]]]),
                     json.dumps([first, [*second[:2], [1, 1, 0]]])):
            with closing(library.connect(self.path, "rw")) as db, db:
                db.execute("UPDATE exams SET contents=?", (data,))
            with self.assertRaises(ValueError):
                practice.finish(self.path, exam["session"], [None, None], 1)
        self.assertFalse(practice.overview(self.path)["history"])
        self.assertFalse(practice.overview(self.path)["errors"])

    def test_active_and_completed_history_limits_are_independent(self):
        sessions = [practice.start(self.path, limit=1) for _ in range(6)]
        with self.assertRaises(ValueError):
            practice.finish(self.path, sessions[0]["session"], [0], 0)
        for seconds in range(21):
            exam = practice.start(self.path, limit=1)
            practice.finish(self.path, exam["session"], [answer(exam["questions"][0])], seconds)
        data = practice.overview(self.path)
        self.assertEqual([h["seconds"] for h in data["history"]], list(range(20, 0, -1)))
        with closing(library.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM exams WHERE finished IS NOT NULL").fetchone()[0], 20)

    def test_notebook_validates_values_deletes_empty_notes_and_exports_private_text(self):
        values = dict(doc=self.doc, goal=12, note="Rever\ncapítulo 1", highlight="Estudo")
        notebook.change(self.path, values)
        with self.assertRaises(ValueError):
            notebook.change(self.path, {"export": 1})
        self.assertFalse(list(self.path.parent.glob("caderno-*.txt")))
        for changes in (dict(goal=0), dict(goal=101), dict(goal=True), dict(note="a"*1501),
                        dict(highlight="a"*241), dict(highlight="a\nb"), dict(note="a\0"),
                        dict(doc="welcome"), dict(note=None), dict(extra="field")):
            with self.assertRaises(ValueError):
                notebook.change(self.path, dict(values, **changes))
        data = notebook.read(self.path)
        self.assertEqual((data["goal"], len(data["items"])), (12, 150))
        item = data["items"][0]
        self.assertEqual((item["id"], item["note"], item["highlight"]), (self.doc, "Rever\ncapítulo 1", "Estudo"))
        export = Path(notebook.change(self.path, {"export": True})["file"])
        self.assertEqual(export.parent, self.path.parent)
        self.assertEqual(export.stat().st_mode & 0o077, 0)
        self.assertIn(item["title"] + "\nEstudo\nRever\ncapítulo 1", export.read_text(encoding="utf-8"))
        notebook.save(self.path, self.doc, "", "", 1)
        self.assertEqual(notebook.read(self.path)["goal"], 1)
        with closing(library.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM learning_notes").fetchone()[0], 0)

    def test_activity_window_handles_year_boundary_and_missing_days(self):
        with closing(library.connect(self.path, "rw")) as db, db:
            db.executemany("INSERT INTO review_days VALUES (?,?)", [
                ("2026-12-26", 30), ("2026-12-27", 1), ("2026-12-31", 10),
                ("2027-01-02", 5), ("2027-01-03", 2)])
        with patch("aegis.notebook.date") as calendar:
            calendar.today.return_value = date(2027, 1, 2)
            days = notebook.read(self.path)["week"]
        self.assertEqual([d["count"] for d in days], [1, 0, 0, 0, 10, 0, 5])
        self.assertEqual((days[0]["day"], days[-1]["day"]), ("27/12", "02/01"))

    def test_restoring_backup_preserves_notebook_exam_and_review(self):
        notebook.save(self.path, self.doc, "Meu texto", "Tema", 7)
        exam = practice.start(self.path, limit=1)
        practice.finish(self.path, exam["session"], [None], 10)
        missed = exam["questions"][0]["id"]
        record = practice.overview(self.path)
        copy = study.backup_before_update(self.path)
        notebook.save(self.path, self.doc, "", "", 5)
        attempt = practice.start(self.path, errors=True)
        practice.finish(self.path, attempt["session"], [answer(attempt["questions"][0])], 5)
        previous = library.restore(self.path, copy)
        self.assertEqual(notebook.read(previous)["goal"], 5)
        library.prepare(self.path, bundled=library.BUNDLED)
        notes = notebook.read(self.path)
        self.assertEqual(notes["goal"], 7)
        self.assertEqual(notes["items"][0]["note"], "Meu texto")
        self.assertEqual(practice.overview(self.path), record)
        self.assertEqual(study.read(self.path, "reviews")["difficult"][0]["id"], practice.document(missed))

    def test_older_optional_tables_migrate_but_malformed_copies_do_not_install(self):
        legacy = self.path.with_name("older.db")
        library.snapshot(self.path, legacy)
        tables = ("exams", "mistakes", "learning_notes", "learning_goal")
        with closing(library.connect(legacy, "rw")) as db, db:
            for table in tables:
                db.execute(f"DROP TABLE {table}")
        library.restore(self.path, legacy)
        library.prepare(self.path, bundled=library.BUNDLED)
        self.assertEqual(practice.overview(self.path)["total"], 200)
        self.assertEqual(notebook.read(self.path)["goal"], 5)
        before = library.file_digest(self.path)
        for table in tables:
            with closing(library.connect(legacy, "rw")) as db, db:
                db.execute(f"CREATE TABLE {table}(id INTEGER)")
            with self.assertRaises(sqlite3.Error):
                library.restore(self.path, legacy)
            self.assertEqual(library.file_digest(self.path), before)
            with closing(library.connect(legacy, "rw")) as db, db:
                db.execute(f"DROP TABLE {table}")
