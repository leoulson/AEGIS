"""Regression tests with synthetic event logs. No VM or privileged mounts."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import batch
from report import result


class Reports(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cycle(self, number, mode):
        suffix = "" if number == 1 else "-" + str(number)
        folder = self.root / ("AEGIS-OS-0.5.0-alpha-serial" + suffix)
        folder.mkdir()
        (folder / "image.txt").write_text("0.5.0-alpha example\n")
        memory = 256 if number % 2 == 0 else 512
        (folder / "qemu.txt").write_text(f"guest_limit={memory}\n")
        (folder / "panel.png").write_bytes(b"first frame")
        (folder / "exam.png").write_bytes(b"second frame")
        text = ("17.3s  PAINT  Quadro GTK pronto, aguardando Enter  233 MiB disponiveis\r\n"
                "29.1s  READY  Aplicativo pronto  222 MiB disponiveis\r\n"
                "AEGIS-PROBE sqlite_search_ms=1.5 sqlite_read_ms=2.0\n"
                "AEGIS-PROBE sqlite_interruption=OK\nAEGIS-PROBE PASS\n"
                "EXAM GRADED 5\nKEYBOARD PASS\n")
        text += f"AEGIS-PROBE guest_MemTotal_KiB={(memory - 40)*1024}\n"
        if mode == "full":
            text += "AEGIS-LAB UPGRADE PASS\n"
        if mode == "power":
            text += "AEGIS-LAB CUT\n"
            (folder / "recovery.log").write_text(
                "AEGIS-PROBE POWER-CYCLE PASS\n25.1s  RESCUE  Leitor  256 MiB disponiveis\n"
                "AEGIS-LAB RECOVERED\n")
        else:
            text += "AEGIS-LAB FINISHED\n"
        (folder / "serial.log").write_text(text)
        (folder / "report.json").write_text(json.dumps(result(folder, mode)))
        return folder

    def test_keyboard_is_not_sufficient(self):
        folder = self.cycle(2, "standard")
        self.assertTrue(result(folder, "standard")["success"])
        self.assertFalse(result(folder, "full")["success"])
        self.assertFalse(result(folder, "power")["success"])
        (folder / "exam.png").write_bytes((folder / "panel.png").read_bytes())
        self.assertFalse(result(folder, "standard")["success"])

    def test_stall_after_ready(self):
        folder = self.cycle(1, "full")
        with (folder / "serial.log").open("a") as stream:
            stream.write("42.1s  STALL  GTK deixou de responder  201 MiB disponiveis\n")
        self.assertFalse(result(folder, "full")["success"])

    def test_batch_checks_underlying_evidence(self):
        for index in range(1, 31):
            last = self.cycle(index, "full" if index <= 5 else "power" if index >= 21 else "standard")
        with redirect_stdout(StringIO()):
            self.assertEqual(batch.main(self.root, "example"), 0)
            self.assertEqual(batch.main(self.root, "different"), 1)
            (last / "recovery.log").unlink()
            self.assertEqual(batch.main(self.root, "example"), 1)


if __name__ == "__main__":
    unittest.main()
