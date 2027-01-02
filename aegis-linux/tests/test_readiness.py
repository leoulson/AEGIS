import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_launcher import aegis
from test_updates import archive
from aegis import readiness, updates, wifi


class ReadinessTests(unittest.TestCase):
    def test_microsd_snapshot_is_bounded_and_has_no_identifiers(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "AEGIS.TXT"
            unavailable = readiness.micro_sd_at_boot(path)
            self.assertIn("Sem dados", unavailable["estado"])
            for value, expected in (("1", True), ("0", False), ("?", None)):
                path.write_text(f"OS | microSD mmcblk0, 16000 MiB, RO={value} (nao mede saude fisica)\nserial\n")
                info = readiness.micro_sd_at_boot(path)
                self.assertEqual(info["capacidade_mib"], 16000)
                self.assertIs(info["bloco_somente_leitura"], expected)
                self.assertNotIn("serial", str(info))
            path.write_text("OS | microSD mmcblk0, serial, RO=1 (nao mede saude fisica)")
            self.assertEqual(readiness.micro_sd_at_boot(path), unavailable)
            path.write_text("OS | microSD mmcblk0, capacidade indisponivel, RO=? (nao mede saude fisica)")
            self.assertIsNone(readiness.micro_sd_at_boot(path)["capacidade_mib"])

    def test_process_memory_is_optional(self):
        with patch.object(readiness, "read", return_value="VmHWM:  3072 kB\nVmRSS:\t2048 kB"):
            self.assertEqual(readiness.process_memory(), {"rss_mib": 2.0, "pico_mib": 3.0})
        with patch.object(readiness, "read", return_value=""):
            self.assertEqual(readiness.process_memory(), {})

    def test_identify_reference_board(self):
        for model, expected in [
            ("Raspberry Pi Model B Plus Rev 1.2", True),
            ("Raspberry Pi Model B+", True),
            ("Raspberry Pi 1 Model B+ Rev 1.2", True),
            ("Raspberry Pi Model B Rev 2", False),
            ("Raspberry Pi 3 Model B Plus Rev 1.3", False),
            ("", False),
        ]:
            with self.subTest(model=model), patch.object(readiness, "read", return_value=model):
                report = readiness.hardware()
                self.assertEqual(report["pi1_b_plus"], expected)
                self.assertEqual(report["modelo"], model or "Modelo indisponível")

    def test_report_without_networkmanager(self):
        with patch.object(wifi, "Bus", side_effect=wifi.Problem("Indisponível")):
            info = readiness.survey()
            self.assertEqual(info["networkmanager"],"Indisponível")
            self.assertIn("leds", info)
            self.assertIn("microsd_no_boot", info)
            self.assertNotIn("ssid",str(info).lower())

    def test_review_has_every_section_and_no_signoff(self):
        rows = list(csv.reader(io.StringIO(readiness.review_csv()),delimiter=";"))[1:]
        self.assertEqual(len(rows),1548)
        self.assertEqual(len({(r[4],r[6]) for r in rows}),1548)
        self.assertEqual(len({r[4] for r in rows}),150)
        for r in rows:
            self.assertIn("https://",r[9])
            self.assertEqual(r[10: ],["pending","","","",""])
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"review.csv"
            readiness.export_review(out)
            with self.assertRaises(FileExistsError):
                readiness.export_review(out)

    def test_optional_signature_rejects_missing_changed_and_wrong_key(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = root / "key.pem"
            public = root / "trusted.pem"
            data = archive()
            (root/updates.PACKAGE).write_bytes(data)
            manifest = root / "update.json"
            raw = json.dumps(dict(version="9.0.0",size=len(data),sha256=sha256(data).hexdigest())).encode()
            manifest.write_bytes(raw)
            def run(*args):
                subprocess.run(["/usr/bin/openssl",*args],check=True,capture_output=True)
            def generate():
                run("genpkey","-algorithm","ED25519","-out",key)
                run("pkey","-in",key,"-pubout","-out",public)
                public.chmod(0o644)
            with patch.object(updates,"PUBLIC_KEY",public):
                with self.assertRaises(ValueError):
                    updates.offline_update(root)
                generate()
                with self.assertRaises(updates.SignatureError):
                    updates.offline_update(root)
                run("pkeyutl","-sign","-rawin","-inkey",key,"-in",manifest,"-out",root/"update.sig")
                self.assertEqual(updates.offline_update(root),("9.0.0",data))
                up = updates.Updater(root/"state",True,lambda name,limit:(root/name).read_bytes())
                up._check()
                self.assertTrue(up.pending)
                manifest.write_bytes(raw + b" ")
                up._check()
                self.assertFalse(up.pending)
                self.assertIn("Assinatura",up.message)
                manifest.write_bytes(raw)
                generate()
                with self.assertRaises(updates.SignatureError):
                    updates.offline_update(root)
