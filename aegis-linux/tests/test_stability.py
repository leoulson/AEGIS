"""0.3.9 regression coverage without network, real credentials or power actions."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from test_launcher import aegis
from test_updates import archive, manifest
from aegis import library, recovery, updates


class StabilityTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.target = self.root / "app"
        self.state = self.root / "app-updates"

    def test_bounded_stream_and_progress(self):
        data = b"abc" * 16000
        def response():
            stream = BytesIO(data)
            stream.status = 200
            stream.geturl = lambda: updates.ROOT + updates.PACKAGE
            return stream
        with patch.object(updates, "build_opener") as opener:
            opener.return_value.open.side_effect = lambda *a, **kw: response()
            progress = []
            self.assertEqual(updates.fetch(updates.PACKAGE, len(data), progress.append), data)
            self.assertEqual(progress, [16384, 32768, len(data)])
            with self.assertRaises(ValueError):
                updates.fetch(updates.PACKAGE, len(data)-1)

    def test_cancel_blocks_late_response(self):
        ready, resume, finished = Event(), Event(), Event()
        data = archive()
        def slow(name, limit):
            if name == "update.json":
                return json.dumps(manifest(data)).encode()
            ready.set()
            resume.wait(4)
            return data
        up = updates.Updater(self.state, True, slow)
        check = up._check
        def worker(generation):
            try:
                check(generation)
            finally:
                finished.set()
        up._check = worker
        up.request("check")
        self.assertTrue(ready.wait(3))
        self.assertEqual(up.request("status")["transfer"]["total"], len(data))
        self.assertFalse(up.request("cancel")["busy"])
        resume.set()
        self.assertTrue(finished.wait(3))
        state = up.request("status")
        self.assertFalse(state["pending"])
        self.assertIsNone(state["transfer"])
        self.assertIn("cancelada", state["message"])

    def test_completed_and_rejected_transfers(self):
        data = archive()
        info = manifest(data)
        up = updates.Updater(self.state, True, lambda n, size: data if n == updates.PACKAGE else json.dumps(info).encode())
        up._check()
        progress = up.request("status")["transfer"]
        self.assertEqual(progress["received"], len(data))
        self.assertGreater(progress["rate"], 0)
        up.request("cancel")
        info["sha256"] = sha256(b"invalid").hexdigest()
        up._check()
        self.assertFalse(up.pending)
        self.assertIsNone(up.request("status")["transfer"])
        self.assertEqual(updates.history(self.state)[0]["event"], "Pacote rejeitado")

    def test_first_start_uses_only_bound_backup(self):
        previous = self.root / "app-anterior-one"
        staged = self.root / "release"
        staged.mkdir()
        aegis.stage(self.target, self.target)
        recovery.arm(staged, previous, self.target)
        self.target.rename(previous)
        staged.rename(self.target)
        self.assertEqual(recovery.trial_source(self.target, "9.0.0"), previous)
        (previous / "manifest.json").write_text("{}")
        with self.assertRaises(ValueError):
            recovery.trial_source(self.target, "9.0.0")

    def test_no_rollback_on_regular_launch(self):
        self.target.mkdir()
        updates.record(self.state, "Inicialização confirmada", "0.3.9")
        self.assertIsNone(recovery.trial_source(self.target, "0.3.9"))

    def test_update_pauses_only_the_gtk_heartbeat_and_preserves_exit_state(self):
        stage = self.root / "stage"
        db = self.root / "db.sqlite3"
        for watched, reopen, expected in (("1", False, "READY"), ("1", True, "APP"), ("0", True, "READY")):
            with self.subTest(watched=watched, reopen=reopen):
                stage.write_text("READY")
                updater = updates.Updater(self.state, True)
                updater.pending = ("9.0.0", b"mock")
                updater.reopen = reopen

                def install(*args):
                    self.assertEqual(stage.read_text(), "VERIFY" if watched == "1" else "READY")

                with patch.dict(aegis.os.environ, AEGIS_STAGE=str(stage), AEGIS_WATCH=watched), \
                        patch.object(aegis, "managed_version", return_value=updater.target_version), \
                        patch.object(aegis, "install", side_effect=install) as mock_install:
                    self.assertEqual(aegis.finish_update(updater, db), reopen)
                    mock_install.assert_called_once()
                self.assertEqual(stage.read_text(), expected)

    def test_idle_and_failed_install_do_not_publish_false_ready(self):
        stage = self.root / "stage"
        db = self.root / "db.sqlite3"
        with patch.dict(aegis.os.environ, AEGIS_STAGE=str(stage), AEGIS_WATCH="1"):
            idle = updates.Updater(self.state, True)
            self.assertFalse(aegis.finish_update(idle, db))
            self.assertFalse(stage.exists())
            updater = updates.Updater(self.state, True)
            updater.pending = ("9.0.0", b"mock")
            with patch.object(aegis, "managed_version", return_value=updater.target_version), \
                    patch.object(aegis, "install", side_effect=OSError), self.assertRaises(OSError):
                aegis.finish_update(updater, db)
            self.assertEqual(stage.read_text(), "VERIFY")
            self.assertTrue((self.state / "failed").is_file())

    def test_all_new_cases_have_review_state_and_references(self):
        for path in library.BUNDLED[-4:]:
            pack = library.cards.load(path)
            self.assertEqual(len(pack["cards"]), 5)
            for card in pack["cards"]:
                self.assertEqual(card["status"], "pending")
                self.assertTrue(any(s["url"].startswith("https://pubmed.ncbi.nlm.nih.gov/") for s in card["sources"]))
                self.assertTrue({"caso", "resposta"} <= {s["id"] for s in card["sections"]})
                self.assertTrue(all(s["sources"] for s in card["sections"]))
