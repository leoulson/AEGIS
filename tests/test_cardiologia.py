from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aegis import cards, library, local


class CardiologiaTests(unittest.TestCase):
    def test_upgrade_and_manual_import_preserve_infectologia(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "acervo.db"
            library.prepare(db, bundled=(library.DENGUE, library.INFECTOLOGIA))
            library.favorite(db, "infectologia.hiv", True)
            library.prepare(db, bundled=library.BUNDLED)
            self.assertEqual(library.inspect_db(db), 123)
            self.assertEqual(library.write(db, package=cards.load(library.CARDIOLOGIA)), 0)
            self.assertEqual(local.catalog(db, {"view": "saved"})["rows"][0]["id"], "infectologia.hiv")
            items = local.catalog(db, {"category": "Cardiologia"})["rows"]
            self.assertEqual(len(items), 5)
            for key, term in [
                ("hipertensao", "hipertensao avental"), ("insuficiencia-cardiaca", "ortopneia fracao"),
                ("sindrome-coronariana", "sindrome troponina"), ("fibrilacao-atrial", "fibrilacao cardioversao"),
                ("parada-cardiorrespiratoria", "gasping compressoes")
            ]:
                self.assertEqual([r["id"] for r in library.search(db, term)], ["cardiologia." + key])

    def test_references_and_case_navigation(self):
        for card in cards.load(library.CARDIOLOGIA)["cards"]:
            with self.subTest(card=card["id"]):
                self.assertEqual(card["status"], "pending")
                sections = {s["id"]: s for s in card["sections"]}
                self.assertFalse(any(s.get("calculator") for s in sections.values()))
                self.assertEqual({r["id"] for r in card["sources"]},
                                 {ref for s in sections.values() for ref in s["sources"]})
                self.assertTrue(any("pubmed.ncbi.nlm.nih.gov/" in r["url"] for r in card["sources"]))
                for start, dest in (("inicio", "caso"), ("caso", "resposta"), ("resposta", "inicio")):
                    self.assertIn(dest, [c["target"] for c in sections[start]["choices"]])
