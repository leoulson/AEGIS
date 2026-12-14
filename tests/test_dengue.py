"""Integration and editorial checks. Medical review is tracked separately."""
from pathlib import Path
import tempfile
import unittest

from aegis import cards, library, local


class DengueTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "biblioteca.db"
        self.package = cards.load(library.DENGUE)
        self.key = "infectologia.dengue"

    def open_app(self):
        library.prepare(self.db, bundled=(library.DENGUE,))

    def test_existing_catalog_reopen_and_export(self):
        library.prepare(self.db)
        library.favorite(self.db, "welcome", True)
        self.open_app()
        library.favorite(self.db, self.key, True)
        self.open_app()
        self.assertEqual(library.inspect_db(self.db), 4)
        self.assertEqual(library.write(self.db, package=self.package), 0)
        saved = local.catalog(self.db, {"view": "saved"})
        self.assertEqual({row["id"] for row in saved["rows"]}, {self.key, "welcome"})
        self.assertEqual(library.search(self.db, "dengue hemoconcentracao")[0]["id"], self.key)
        self.assertEqual(local.catalog(self.db, {"category": "Infectologia"})["rows"][0]["id"], self.key)
        backup = self.db.with_name("backup.db")
        library.snapshot(self.db, backup)
        self.assertEqual(library.read(backup, self.key), library.read(self.db, self.key))

    def test_newer_import_wins(self):
        self.open_app()
        self.package["version"] = 2
        self.package["cards"][0].update(version=2, title="Edição mais recente")
        library.write(self.db, package=self.package)
        self.open_app()
        self.assertEqual(library.read(self.db, self.key)["title"], "Edição mais recente")

    def test_conflicting_legacy_id_does_not_block_startup(self):
        library.write(self.db, docs=[dict.fromkeys(library.FIELDS, self.key)])
        with self.assertWarnsRegex(RuntimeWarning, "ignorado"):
            self.open_app()
        self.assertEqual(library.read(self.db, self.key)["body"], self.key)
        self.assertEqual(library.inspect_db(self.db), 1)

    def test_pending_review_and_navigation(self):
        self.open_app()
        card = library.read(self.db, self.key)["card"]
        self.assertEqual(card["status"], "pending")
        self.assertIsNone(card["reviewer"])
        sections = {s["id"]: s for s in card["sections"]}
        referenced = {ref for s in sections.values() for ref in s["sources"]}
        self.assertEqual(referenced, {r["id"] for r in card["sources"]})
        self.assertFalse(any(s["calculator"] for s in sections.values()))
        for start, destinations in {
            "classificacao": {"gravidade", "alarme", "risco"},
            "risco": {"grupo-a", "grupo-b"},
            "alarme": {"grupo-c", "gravidade"},
            "gravidade": {"grupo-d"},
            "caso": {"resposta"},
        }.items():
            self.assertTrue(destinations <= {c["target"] for c in sections[start]["choices"]})
