"""Offline integration checks for the complementary pack, not clinical validation."""
from pathlib import Path
import tempfile
import unittest

from aegis import cards, library, local


class InfectologiaTests(unittest.TestCase):
    queries = {
        "infectologia.tuberculose": "tuberculose granuloma",
        "infectologia.hanseniase": "hanseniase neurite",
        "infectologia.sifilis": "sifilis prozona",
        "infectologia.hiv": "hiv reservatorios",
    }

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "biblioteca.db"
        self.package = cards.load(library.INFECTOLOGIA)

    def test_upgrade_from_dengue_and_reopen(self):
        library.prepare(self.db, bundled=(library.DENGUE,))
        key = "infectologia.dengue"
        library.favorite(self.db, key, True)
        original = library.read(self.db, key)
        for _ in range(2):
            library.prepare(self.db, bundled=(library.DENGUE, library.INFECTOLOGIA))
        self.assertEqual(library.read(self.db, key), original)
        saved = local.catalog(self.db, {"view": "saved"})
        self.assertEqual([row["id"] for row in saved["rows"]], [key])
        self.assertEqual(library.inspect_db(self.db), 8)
        items = local.catalog(self.db, {"category": "Infectologia"})["rows"]
        self.assertEqual({row["id"] for row in items}, set(self.queries) | {key})
        self.assertEqual(library.write(self.db, package=self.package), 0)
        for key, query in self.queries.items():
            self.assertEqual([r["id"] for r in library.search(self.db, query)], [key])

    def test_manual_import_and_bundled_copy(self):
        library.prepare(self.db)
        self.assertEqual(library.write(self.db, package=self.package), 4)
        library.prepare(self.db, bundled=(library.DENGUE, library.INFECTOLOGIA))
        self.assertEqual(library.inspect_db(self.db), 8)
        self.assertEqual(library.write(self.db, package=self.package), 0)

    def test_conflict_rolls_back_only_the_complement(self):
        key = self.package["cards"][-1]["id"]
        library.write(self.db, docs=[dict.fromkeys(library.FIELDS, key)])
        with self.assertWarnsRegex(RuntimeWarning, "ignorado"):
            library.prepare(self.db, bundled=(library.DENGUE, library.INFECTOLOGIA))
        self.assertEqual(library.inspect_db(self.db), 2)
        self.assertEqual(library.read(self.db, key)["body"], key)
        self.assertEqual(library.read(self.db, "infectologia.dengue")["category"], "Infectologia")

    def test_pending_cards_have_references_and_working_case_links(self):
        self.assertEqual({c["id"] for c in self.package["cards"]}, set(self.queries))
        for card in self.package["cards"]:
            with self.subTest(card=card["id"]):
                self.assertEqual(card["status"], "pending")
                self.assertEqual(card["category"], "Infectologia")
                sections = {s["id"]: s for s in card["sections"]}
                self.assertFalse(any(s.get("calculator") for s in sections.values()))
                self.assertEqual({r["id"] for r in card["sources"]},
                                 {ref for s in sections.values() for ref in s["sources"]})
                for host in ("www.gov.br", "pubmed.ncbi.nlm.nih.gov"):
                    self.assertTrue(any(r["url"].startswith("https://" + host + "/")
                                        for r in card["sources"]))
                for start, dest in (("inicio", "caso"), ("caso", "resposta"), ("resposta", "inicio")):
                    self.assertIn(dest, [c["target"] for c in sections[start]["choices"]])
