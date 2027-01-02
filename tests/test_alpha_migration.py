"""Compatibility of the alpha with numeric releases and pre-alpha study data."""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from aegis import learning, library, practice, study, updates
from aegis.more_questions import BASE, EXTRA
from aegis.questions import QUESTIONS


class VersionTests(TestCase):
    def test_release_order_and_manifest(self):
        def manifest(version):
            return json.dumps(dict(version=version, size=1, sha256="c" * 64))

        with patch.object(updates, "__version__", "0.5.0-alpha"):
            for older in ("0.4.9", "0.4.99", "0.5.0-alpha"):
                self.assertIsNone(updates.available(manifest(older)))
            self.assertEqual(updates.available(manifest("0.5.0"))["version"], "0.5.0")
            for malformed in ("0.5-alpha", "0.5.0-alpha.1", "0.5.0alpha", "0.5.0-alpha-alpha"):
                with self.assertRaises(ValueError):
                    updates.available(manifest(malformed))

    def test_alpha_payload_cannot_be_declared_as_stable(self):
        source = b"__version__ = '0.5.0-alpha'\n"
        updates.check_version(source, "0.5.0-alpha")
        with self.assertRaises(ValueError):
            updates.check_version(source, "0.5.0")


class CaseMigrationTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "library.db"
        library.prepare(self.path, bundled=library.BUNDLED)
        self.doc = next(iter(EXTRA))
        self.second = self.doc + "#2"
        self.bank = practice.catalog()

    def correct(self, item):
        return item["options"].index(self.bank[item["id"]][1][0][0])

    def test_banks_do_not_shadow_old_cases(self):
        self.assertTrue(set(BASE).isdisjoint(QUESTIONS))
        self.assertTrue(set(EXTRA) <= QUESTIONS.keys())
        self.assertEqual(len(self.bank), len(BASE) + len(EXTRA) + len(QUESTIONS))
        for doc, (digest, *_) in EXTRA.items():
            self.assertEqual(QUESTIONS[doc][0], digest)

    def test_existing_mistake_remains_single_and_only_original_is_retried(self):
        # The old client stored the document ID directly as the mistake key.
        with closing(library.connect(self.path, "rw")) as db, db:
            db.execute("INSERT INTO mistakes VALUES (?,?)", (self.doc, QUESTIONS[self.doc][0]))
        library.prepare(self.path, bundled=library.BUNDLED)
        retry = practice.start(self.path, errors=True)
        self.assertEqual([q["id"] for q in retry["questions"]], [self.doc])
        practice.finish(self.path, retry["session"], [self.correct(retry["questions"][0])], 2)
        self.assertEqual(learning.summary(self.path)["errors"], 0)

    def test_two_errors_schedule_one_card_and_allow_independent_retry(self):
        session = practice.start(self.path, limit=200)
        missed = {self.doc, self.second}
        answers = [None if q["id"] in missed else self.correct(q) for q in session["questions"]]
        practice.finish(self.path, session["session"], answers, 90)
        self.assertEqual(learning.summary(self.path)["errors"], 2)
        difficult, = study.read(self.path, "reviews")["difficult"]
        self.assertEqual((difficult["id"], difficult["errors"]), (self.doc, 1))
        backup = self.path.with_name("snapshot.sqlite3")
        library.snapshot(self.path, backup)
        retry = practice.start(backup, errors=True)
        self.assertEqual({item["id"] for item in retry["questions"]}, missed)
        choices = [self.correct(q) if q["id"] == self.doc else None for q in retry["questions"]]
        practice.finish(backup, retry["session"], choices, 2)
        self.assertEqual(learning.summary(backup)["errors"], 1)
        self.assertEqual(learning.summary(self.path)["errors"], 2)
        focus = practice.start(backup, limit=1, focus=True)
        self.assertEqual(focus["questions"][0]["id"], self.second)
        practice.finish(backup, focus["session"], [self.correct(focus["questions"][0])], 4)
        self.assertEqual(learning.summary(backup)["errors"], 0)
