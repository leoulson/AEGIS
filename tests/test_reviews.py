from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from aegis import library, study


class ReviewTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "catalog.db"
        library.prepare(self.db, bundled=library.BUNDLED)
        clock = patch("aegis.reviews.time")
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.clock.return_value = int(datetime(2026, 2, 1, 12).timestamp())
        self.deck = self.summary()["queue"]

    def summary(self):
        return study.read(self.db, "reviews")

    def grade(self, row, value):
        return study.change(self.db, dict(action="grade", id=row["id"], digest=row["digest"], grade=value))

    def test_quick_rounds_prioritize_due_cards_and_leave_future_reviews_alone(self):
        self.assertEqual(self.summary()["new"], len(self.deck))
        self.assertEqual(self.summary()["due"], 0)
        self.assertNotIn("answer", self.deck[0])
        self.assertNotIn("question", self.deck[0])
        self.assertIsNone(self.summary()["categories"][0]["accuracy"])
        for card, grade, interval in zip(self.deck, ("again", "hard", "known", "easy"), (600, 86400, 259200, 604800)):
            result = self.grade(card, grade)
            self.assertEqual(result["interval"], interval)
            self.assertEqual(result["due_at"], self.clock.return_value + interval)
        self.clock.return_value += 599
        self.assertEqual(self.summary()["due"], 0)
        self.clock.return_value += 1
        data = self.summary()
        self.assertEqual((data["due"], data["new"]), (1, len(self.deck) - 4))
        self.assertEqual(data["queue"][0]["id"], self.deck[0]["id"])
        self.assertTrue(data["queue"][0]["due"])
        for size in (5, 10, 20):
            batch = data["queue"][:size]
            self.assertEqual(len({row["id"] for row in batch}), size)
            self.assertTrue(all(r["new"] for r in batch[1:]))

    def test_interval_growth_lapse_cap_stats_and_streak(self):
        card = self.deck[0]
        for grade, span in (("known", 3), ("known", 6), ("easy", 18), ("hard", 23)):
            self.assertEqual(self.grade(card, grade)["interval"], span * 86400)
        for _ in range(4):
            result = self.grade(card, "easy")
        self.assertEqual(result["interval"], 365 * 86400)
        self.assertEqual(self.grade(card, "again")["interval"], 600)
        self.assertEqual(self.grade(card, "hard")["interval"], 86400)
        data = self.summary()
        self.assertEqual((data["today"], data["streak"]), (10, 1))
        area = next(s for s in data["categories"] if s["category"] == card["category"])
        self.assertEqual((area["attempts"], area["correct"], area["accuracy"]), (10, 9, 90))
        self.assertEqual(data["difficult"][0]["id"], card["id"])
        self.clock.return_value += 86400
        self.assertEqual((self.summary()["today"], self.summary()["streak"]), (0, 1))
        self.grade(card, "again")
        self.assertEqual(self.summary()["streak"], 2)
        self.clock.return_value += 2 * 86400
        self.assertEqual(self.summary()["streak"], 0)
        self.grade(card, "known")
        self.assertEqual(self.summary()["streak"], 1)

    def test_migration_preserves_old_answers_without_inventing_dates(self):
        card = self.deck[0]
        with closing(library.connect(self.db, "rw")) as db, db:
            db.execute("DROP TRIGGER review_after_grade")
            db.execute("DROP TABLE review_schedule")
            db.execute("DROP TABLE review_days")
            db.execute("INSERT INTO study_progress VALUES (?,?,'again')", (card["id"], card["digest"]))
        for _ in range(2):
            library.prepare(self.db, bundled=library.BUNDLED)
        data = self.summary()
        self.assertEqual((data["due"], data["today"], data["streak"]), (1, 0, 0))
        self.assertEqual(data["queue"][0]["grade"], "again")
        self.grade(card, "easy")
        data = self.summary()
        self.assertEqual(data["due"], 0)
        self.assertEqual(data["difficult"][0]["errors"], 1)
        self.assertEqual(sum(s["attempts"] for s in data["categories"]), 2)
        backup = Path(study.change(self.db, {"action": "backup"})["file"])
        self.assertEqual(study.read(backup, "reviews"), data)

    def test_legacy_answers_after_rollback_supersede_future_review(self):
        card = self.deck[0]
        self.grade(card, "easy")
        self.assertFalse(self.summary()["due"])
        # Exact statement used by 0.4.6, including another answer with the same grade.
        with closing(library.connect(self.db, "rw")) as db, db:
            for grade in ("again", "again"):
                db.execute("""INSERT OR REPLACE INTO study_progress(doc,digest,grade)
                    SELECT id,digest,? FROM cards WHERE id=? AND digest=?""",
                           (grade, card["id"], card["digest"]))
        for _ in range(2):
            library.prepare(self.db, bundled=library.BUNDLED)
        report = self.summary()
        self.assertEqual((report["due"], report["today"]), (1, 1))
        self.assertEqual(report["queue"][0]["grade"], "again")
        area = next(s for s in report["categories"] if s["category"] == card["category"])
        self.assertEqual((area["attempts"], area["correct"]), (3, 1))
        self.assertEqual(self.grade(card, "known")["interval"], 3 * 86400)

    def test_revised_content_is_new_and_invalid_answers_do_not_count(self):
        card = self.deck[0]
        self.grade(card, "again")
        with closing(library.connect(self.db, "rw")) as db, db:
            db.execute("UPDATE cards SET digest=? WHERE id=?", ("e"*64, card["id"]))
        data = self.summary()
        self.assertEqual(data["new"], len(self.deck))
        self.assertEqual(data["difficult"], [])
        self.assertEqual(sum(s["attempts"] for s in data["categories"]), 0)
        for grade in ("easy", "invalid", [], 12):
            with self.assertRaises(ValueError):
                self.grade(card, grade)
        self.assertEqual(data, self.summary())
        self.grade(next(c for c in data["queue"] if c["id"] == card["id"]), "hard")
        self.assertEqual(sum(s["attempts"] for s in self.summary()["categories"]), 1)
