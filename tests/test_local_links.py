"""Report link status without probing an external service or recording identities."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from aegis import readiness, wifi


class LocalLinksTests(TestCase):
    def test_physical_links_only_with_operstate_fallback(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("ethernet-private", "virtual", "wl-private", "wl-secondary"):
                device = root / name
                device.mkdir()
                (device / "type").write_text("1")
                (device / "carrier").write_text("1" if name in ("virtual", "wl-secondary") else "0")
                if name.startswith("wl"):
                    (device / "wireless").mkdir()
            cable = root / "ethernet-private"
            (cable / "device").mkdir()
            self.assertEqual(readiness.local_links(root), {
                "ethernet": "Sem conexão", "wifi": "Conectado", "internet": "Não testada"})
            (cable / "carrier").unlink()
            self.assertEqual(readiness.local_links(root)["ethernet"], "Indisponível")
            (cable / "operstate").write_text("up\n")
            self.assertEqual(readiness.local_links(root)["ethernet"], "Conectado")

    def test_disconnected_and_unavailable(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(readiness.local_links(root)["wifi"], "Não detectado")
            self.assertEqual(readiness.local_links(root / "absent")["wifi"], "Indisponível")

    def test_no_probe_or_network_identifiers(self):
        with patch.object(wifi, "Bus", side_effect=OSError("secret")), \
                patch("socket.socket", side_effect=AssertionError("unexpected socket")):
            report = readiness.survey()
        self.assertEqual(report["rede_local"]["internet"], "Não testada")
        self.assertNotIn("secret", str(report))
        self.assertEqual(set(report["rede_local"]), {"ethernet", "wifi", "internet"})
