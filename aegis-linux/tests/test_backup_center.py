from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from test_launcher import aegis
from aegis import library, recovery, study


class BackupCenter(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / 'library.db'
        library.prepare(self.db)

    def test_list_and_verify_without_replacing(self):
        library.favorite(self.db, 'welcome', True)
        copy = study.backup_before_update(self.db)
        library.favorite(self.db, 'welcome', False)
        before = self.db.read_bytes()
        listed, = recovery.backups(self.db)
        self.assertTrue(listed['automatic'])
        self.assertEqual(listed['size'], copy.stat().st_size)
        out = StringIO()
        with patch('builtins.input', side_effect=['4', '1']), redirect_stdout(out):
            recovery.menu(self.db.parent / 'app', self.db)
        self.assertIn('1 favorito ·', out.getvalue())
        self.assertEqual(self.db.read_bytes(), before)
        self.assertFalse(list(self.db.parent.glob('*.anterior-*')))
        library.favorite(copy, 'welcome', False)
        with self.assertRaisesRegex(ValueError, 'modificada'):
            recovery.inspect_backup(self.db, copy.name)

    def test_only_listed_regular_files(self):
        alias = self.db.with_name('backup-alias.sqlite3')
        alias.symlink_to(self.db)
        self.assertFalse(recovery.backups(self.db))
        for name in (alias.name, 'library.db', '../backup-alias.sqlite3', str(alias), None):
            with self.assertRaises(ValueError):
                recovery.inspect_backup(self.db, name)
