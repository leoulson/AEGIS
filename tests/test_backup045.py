"""Offline backup and restore regressions, including interrupted writes."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aegis import library, study


class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "dados.sqlite3"
        library.prepare(self.db)

    def test_rotation_is_per_database_and_independent_of_clock(self):
        other = self.root / "outro.sqlite3"
        self.assertIsNone(study.backup_before_update(other))
        library.prepare(other)
        manual = Path(study.change(self.db, {"action": "backup"})["file"])
        external = self.root / "backup-auto-pessoal.sqlite3"
        external.write_bytes(b"preservar")
        second = study.backup_before_update(other)
        generated = []
        for i in range(5):
            copy = study.backup_before_update(self.db)
            os.utime(copy, (20100 - i, 20100 - i))
            generated.append(copy)
        self.assertEqual([p for p in generated if p.exists()], generated[-3:])
        for p in [manual, second, *generated[-3:]]:
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertEqual(library.inspect_db(p), 3)
        self.assertEqual(external.read_bytes(), b"preservar")

    def test_rotation_preserves_changed_copies_and_skips_symlink(self):
        generated = [study.backup_before_update(self.db) for _ in range(3)]
        changed, link, valid = generated
        library.favorite(changed, "welcome", True)
        self.assertEqual(library.inspect_db(changed), 3)
        link.unlink()
        link.symlink_to(self.db)
        fresh = study.backup_before_update(self.db)
        self.assertTrue(link.is_symlink())
        self.assertTrue(valid.exists())
        self.assertTrue(fresh.exists())
        before = self.db.read_bytes()
        with self.assertRaisesRegex(ValueError, "modificada"):
            library.restore(self.db, changed)
        with self.assertRaises(ValueError):
            library.restore(self.db, link)
        self.assertEqual(self.db.read_bytes(), before)

    def test_changed_source_during_restore_is_rejected(self):
        source = study.backup_before_update(self.db)
        original = self.db.read_bytes()
        take = library.snapshot

        def change_while_copying(path, target):
            library.favorite(path, "welcome", True)
            take(path, target)

        with patch.object(library, "snapshot", side_effect=change_while_copying):
            with self.assertRaisesRegex(ValueError, "durante a leitura"):
                library.restore(self.db, source)
        self.assertEqual(self.db.read_bytes(), original)
        self.assertFalse(list(self.root.glob("*.anterior-*")))

    def test_backup_failure_keeps_all_prior_copies(self):
        generated = {study.backup_before_update(self.db) for _ in range(3)}
        with patch.object(library.os, "fsync", side_effect=OSError("cartão cheio")):
            with self.assertRaises(OSError):
                study.backup_before_update(self.db)
        self.assertEqual(set(self.root.glob("backup-*")), generated)
        self.assertFalse(any(item.is_dir() for item in self.root.iterdir()))
        with self.assertRaises(FileExistsError):
            library.snapshot(self.db, next(iter(generated)))

    def test_backup_includes_committed_wal_and_can_be_restored(self):
        with closing(library.connect(self.db, "rw")) as writer:
            self.assertEqual(writer.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
            writer.execute("INSERT INTO favorites VALUES ('welcome')")
            writer.commit()
            writer.execute("INSERT INTO favorites VALUES ('offline')")
            auto = study.backup_before_update(self.db)
            self.assertTrue(library.read(auto, "welcome")["saved"])
            self.assertFalse(library.read(auto, "offline")["saved"])
            with self.assertRaisesRegex(RuntimeError, "diário"):
                library.restore(self.db, auto)
            writer.rollback()
        self.db.write_bytes(b"dados danificados")
        old = library.restore(self.db, auto)
        self.assertEqual(old.read_bytes(), b"dados danificados")
        self.assertEqual(old.stat().st_mode & 0o777, 0o600)
        self.assertTrue(library.read(self.db, "welcome")["saved"])

    def test_corrupt_study_schema_and_aliases_do_not_replace_database(self):
        candidate = self.root / "manual.db"
        library.snapshot(self.db, candidate)
        before = self.db.read_bytes()
        with closing(library.connect(candidate, "rw")) as other, other:
            other.execute("DROP TABLE recent_reads")
            other.execute("CREATE TABLE recent_reads (seq INTEGER)")
        with self.assertRaises(sqlite3.Error):
            library.restore(self.db, candidate)
        alias = self.root / "alias.db"
        os.link(self.db, alias)
        with self.assertRaises(ValueError):
            library.restore(self.db, alias)
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(list(self.root.glob("*.anterior-*")), [])

    def test_restore_aborts_if_live_data_changes_or_preservation_is_incomplete(self):
        source = study.backup_before_update(self.db)
        original = self.db.read_bytes()
        with patch.object(library.shutil, "copyfile", side_effect=lambda _src, dst: dst.write_bytes(b"x")):
            with self.assertRaisesRegex(RuntimeError, "banco anterior"):
                library.restore(self.db, source)
        self.assertEqual(self.db.read_bytes(), original)
        self.assertEqual(list(self.root.glob("*.anterior-*")), [])

        publish = library.publish_copy

        def concurrent(staged, target):
            publish(staged, target)
            if ".anterior-" in target.name:
                library.favorite(self.db, "welcome", True)

        with patch.object(library, "publish_copy", side_effect=concurrent):
            with self.assertRaisesRegex(RuntimeError, "alterado"):
                library.restore(self.db, source)
        self.assertTrue(library.read(self.db, "welcome")["saved"])
        self.assertFalse(library.read(source, "welcome")["saved"])
