"""Exercise signing, handoff and staging using isolated temporary files."""
import importlib.util
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import BadZipFile

from test_launcher import SOURCE, aegis
from test_updates import archive, manifest, updates

spec = importlib.util.spec_from_file_location("package045", SOURCE / "package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class Update045Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.build = self.root / "build"
        self.public = self.root / "trusted.pem"
        self.private = self.root / "test-private.pem"
        self.contents = self.build / "downloads"
        for mock in (patch.object(updates, "PUBLIC_KEY", self.public),
                     patch.object(package, "ROOT", self.build),
                     patch.object(package, "__version__", "9.0.0")):
            mock.start()
            self.addCleanup(mock.stop)

    def keypair(self, algorithm="ED25519"):
        for args in (["genpkey", "-algorithm", algorithm, "-out", self.private],
                     ["pkey", "-in", self.private, "-pubout", "-out", self.public]):
            subprocess.run(["/usr/bin/openssl", *args], capture_output=True, check=True, timeout=10)
        self.public.chmod(0o644)

    def signed(self, provide_key=True):
        self.keypair()
        files = []
        for name in ("aegis-linux/aegis.py", "aegis-linux/app/index.html", "aegis/__init__.py"):
            file = self.build / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text('__version__ = "9.0.0"\n', encoding="utf-8")
            files.append(file)
        with patch.object(package, "sources", return_value=files):
            package.build(self.private, self.public if provide_key else None)
        return (self.contents / updates.PACKAGE).read_bytes()

    def download(self, name, limit):
        data = (self.contents / name).read_bytes()
        self.assertLessEqual(len(data), limit)
        return data

    def test_round_trip_and_rejection_of_changed_zip_or_signature(self):
        data = self.signed()
        self.assertEqual(updates.offline_update(self.contents), ("9.0.0", data))
        up = updates.Updater(self.root / "state", True, self.download)
        up._check()
        self.assertEqual(up.finish(), (("9.0.0", data), False))
        for name in ("update.sig", "update.json", updates.PACKAGE):
            path = self.contents / name
            raw = path.read_bytes()
            path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            with self.assertRaises(ValueError):
                updates.offline_update(self.contents)
            path.write_bytes(raw)

    def test_rotation_after_download_or_removal_before_check(self):
        self.signed(provide_key=False)
        up = updates.Updater(self.root / "state", True, self.download)
        up._check()
        self.assertTrue(up.pending)
        self.keypair()
        self.assertEqual(up.finish(), (None, False))
        self.assertIn("cancelada", updates.history(up.state)[0]["event"])
        up = updates.Updater(self.root / "state", True, self.download)
        self.public.unlink()
        up._check()
        self.assertFalse(up.pending)
        self.assertIn("bloqueada", up.message)

    def test_unsigned_legacy_download_stops_if_a_key_is_provisioned(self):
        data = archive()
        calls = []
        def fetch(name, limit):
            calls.append(name)
            return data if name == updates.PACKAGE else json.dumps(manifest(data)).encode()
        up = updates.Updater(self.root / "state", True, fetch)
        up._check()
        self.assertEqual(calls, ["update.json", updates.PACKAGE])
        self.assertEqual(up.pending, ("9.0.0", data))
        self.keypair()
        self.assertEqual(up.finish(), (None, False))

    def test_other_algorithm_unsafe_key_or_wrong_signature_size(self):
        self.keypair("X25519")
        with self.assertRaisesRegex(updates.SignatureError, "Ed25519"):
            updates.verify_signature(b"{}", bytes(64))
        self.public.chmod(0o666)
        with self.assertRaises(updates.SignatureError):
            updates.trusted_key()
        self.public.chmod(0o644)
        with patch.object(updates.subprocess, "run") as run:
            for size in (0, 63, 65):
                with self.assertRaises(updates.SignatureError):
                    updates.verify_signature(b"{}", bytes(size))
            run.assert_not_called()

    def test_rejected_build_preserves_last_signed_release(self):
        self.signed()
        before = {p.name: p.read_bytes() for p in self.contents.iterdir()}
        second = self.root / "other.pem"
        self.public.rename(second)
        self.keypair()
        with patch.object(package, "sources", return_value=list(self.build.glob("aegis*/**/*.*"))):
            with self.assertRaises(updates.SignatureError):
                package.build(self.private, second)
            with self.assertRaises(ValueError):
                package.build()
            with self.assertRaises(ValueError):
                package.build(self.build / "private.pem")
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.contents.iterdir()})

    def test_reject_duplicate_fields_unexpected_version_and_bad_crc(self):
        data = archive()
        duplicate = '{"version": "1.2.3", ' + json.dumps(manifest(data))[1:]
        with self.assertRaises(ValueError):
            updates.available(duplicate)
        with self.assertRaisesRegex(ValueError, "versão"):
            updates.verify(data, manifest(data, "9.0.1"))
        # The fixture stores its entries uncompressed. Change one without updating the ZIP's CRC.
        modified = data.replace(b"__version__", b"__obsolete_", 1)
        self.assertNotEqual(data, modified)
        with self.assertRaises(BadZipFile):
            updates.verify(modified, manifest(modified))

    def test_shortage_of_space_stops_before_staging_and_archive_can_be_streamed(self):
        data = archive()
        out = self.root / "incoming"
        with patch.object(updates, "disk_usage") as space:
            space.return_value.free = 0
            with self.assertRaisesRegex(ValueError, "Espaço"):
                updates.unpack(data, out)
        self.assertFalse(out.exists())
        files = updates.unpack(data, out)
        self.assertEqual(set(files), set(aegis.payload()))
        self.assertEqual(files["aegis.py"].read_bytes(), (SOURCE / "aegis.py").read_bytes())
