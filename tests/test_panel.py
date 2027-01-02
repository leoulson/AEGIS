import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aegis import library, lookup, panel, study


class PanelTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.root / "acervo.db"

    def test_summary_matches_catalog_and_preserves_database(self):
        library.prepare(self.db, bundled=library.BUNDLED)
        for key in ["welcome", "pediatria.bronquiolite", "offline", "curation", "offline"]:
            study.change(self.db, {"action": "open", "id": key})
        library.favorite(self.db, "welcome", True)
        before = self.db.read_bytes()
        data = panel.summary(self.db)
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual((data["total"], data["cards"], data["favorites"]), (153, 150, 1))
        self.assertEqual(len(data["categories"]), 33)
        self.assertIn(("Pediatria", 5), data["categories"])
        self.assertEqual([item["id"] for item in data["recent"]], ["offline", "curation", "pediatria.bronquiolite"])
        self.assertEqual(set(data["recent"][0]), {"id", "title", "category"})
        db = library.connect(self.db)
        self.addCleanup(db.close)
        for category, count in data["categories"]:
            self.assertEqual(count, len(lookup.find(db, "", 500, category=category)))

    def test_landing_only_reads_three_entries(self):
        library.prepare(self.db, bundled=library.BUNDLED)
        first = panel.summary(self.db, home=True)
        self.assertEqual(len(first["entries"]), 3)
        self.assertEqual(first["total"], 153)
        self.assertTrue(all(set(x) == {"id", "title", "category"} for x in first["entries"]))
        study.change(self.db, dict(action="open", id="pediatria.bronquiolite"))
        second = panel.summary(self.db, home=True)
        self.assertEqual([x["id"] for x in second["entries"]], ["pediatria.bronquiolite"])
        self.assertEqual(second["progress"], {})
        study.change(self.db, dict(action="position", id="pediatria.bronquiolite", position=.35))
        self.assertEqual(panel.summary(self.db, home=True)["progress"], {"pediatria.bronquiolite": .35})
        study.change(self.db, dict(action="settings", value=dict(study.DEFAULTS, remember=False)))
        self.assertEqual(panel.summary(self.db, home=True)["progress"], {})

    def test_flashcard_list_defers_text_and_respects_digest(self):
        library.prepare(self.db, bundled=library.BUNDLED)
        library.favorite(self.db, "pediatria.bronquiolite", True)
        rows = panel.flashcards(self.db)
        self.assertEqual(len(rows), 150)
        for item, full in zip(rows, study.read(self.db, "cards")):
            self.assertEqual(item, {k:full[k] for k in ("id", "category", "title", "saved", "digest")})
            self.assertEqual(dict(panel.card_text(self.db, item)),
                             {k:full[k] for k in ("question", "answer")})
        self.assertIsNone(panel.card_text(self.db, dict(rows[0], digest="changed")))

    def test_extended_appearance_roundtrip(self):
        with patch.dict(os.environ, XDG_CONFIG_HOME=str(self.root)):
            opts = dict(theme="dark", font=18, contrast=True, scale=110)
            self.assertTrue(panel.save_settings(**opts))
            self.assertFalse(panel.save_settings("dark", 18, scale=97))
            self.assertFalse(panel.save_settings("dark", 18, contrast=1))
            self.assertEqual(panel.load_settings(), opts)

    def test_bare_catalog(self):
        db = sqlite3.connect(self.db)
        with db:
            db.execute("CREATE TABLE documents(id, title, category)")
            db.execute("INSERT INTO documents VALUES ('a', 'A', 'Área')")
        db.close()
        self.assertEqual(panel.summary(self.db), dict(categories=[("Área", 1)], total=1,
                                                       favorites=0, cards=0, recent=[]))

    def test_appearance_roundtrip_and_rollback(self):
        with patch.dict(os.environ, XDG_CONFIG_HOME=str(self.root)):
            self.assertEqual(panel.load_settings(), dict(theme="light", font=16))
            self.assertTrue(panel.save_settings("dark", 22))
            config = self.root/"aegis"/"panel.json"
            self.assertEqual(config.stat().st_mode & 0o077, 0)
            for pair in (("dark", 16.1), ("gray", 16), ("light", 13), ("light", 23)):
                self.assertFalse(panel.save_settings(*pair))
            with patch.object(Path, "replace", side_effect=OSError):
                self.assertFalse(panel.save_settings("light", 14))
            self.assertEqual(panel.load_settings(), dict(theme="dark", font=22))
            self.assertEqual(list(config.parent.iterdir()), [config])
            config.write_bytes(b"\xff\x00")
            self.assertEqual(panel.load_settings(), dict(theme="light", font=16))

    def test_link_and_free_space(self):
        net = self.root/"net"
        for device in ("lo", "eth0", "wlan0", "veth0"):
            (net/device).mkdir(parents=True)
            (net/device/"carrier").write_text("1" if device in ("lo", "veth0") else "0")
        with patch.object(panel, "NET", net), patch.object(panel.shutil, "disk_usage") as usage:
            usage.return_value.free = 2400000000
            self.assertEqual(panel.system_status(self.db), ("Sem rede", "2,4 GB livres"))
            usage.assert_called_once_with(self.root.resolve())
            (net/"eth0"/"carrier").write_text("1\n")
            self.assertEqual(panel.system_status(self.db)[0], "Ethernet")
            (net/"wlan0"/"carrier").unlink()
            (net/"wlan0"/"operstate").write_text("up\n")
            usage.side_effect = OSError
            self.assertEqual(panel.system_status(self.db), ("Wi-Fi", "Espaço indisponível"))
