"""Package contracts and migration from the three original bundles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aegis import cards, library, local


class AcervoTests(unittest.TestCase):
    def test_new_cards_and_sources(self):
        for source in (library.PNEUMOLOGIA, library.ENDOCRINOLOGIA, *library.BUNDLED[-12:]):
            package = cards.load(source)
            self.assertEqual(len(package["cards"]), 5)
            for c in package["cards"]:
                with self.subTest(card=c["id"]):
                    self.assertEqual(c["status"], "pending")
                    sections = {s["id"]: s for s in c["sections"]}
                    self.assertGreaterEqual(len(sections), 10)
                    self.assertFalse(any(s.get("calculator") for s in sections.values()))
                    self.assertTrue(any(r["url"].startswith("https://pubmed.ncbi.nlm.nih.gov/")
                                        for r in c["sources"]))
                    for start, dest in (("inicio", "caso"), ("caso", "resposta"), ("resposta", "inicio")):
                        self.assertIn(dest, [x["target"] for x in sections[start]["choices"]])

    def test_import_preserves_old_data_and_search(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "db"
            library.prepare(db, bundled=library.BUNDLED[:3])
            self.assertEqual(library.inspect_db(db), 13)
            library.favorite(db, "cardiologia.hipertensao", True)
            library.prepare(db, bundled=library.BUNDLED)
            self.assertEqual(library.inspect_db(db), 123)
            for name in ("Pneumologia", "Endocrinologia", "Cardiologia", "Infectologia"):
                self.assertEqual(len(local.catalog(db, {"category": name})["rows"]), 5)
            self.assertEqual(local.catalog(db, {"view": "saved"})["rows"][0]["id"], "cardiologia.hipertensao")
            for source in (library.PNEUMOLOGIA, library.ENDOCRINOLOGIA):
                self.assertEqual(library.write(db, package=cards.load(source)), 0)
            self.assertEqual(library.search(db, "kussmaul")[0]["id"], "endocrinologia.cetoacidose")
