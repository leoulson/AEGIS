"""Search the existing offline catalog without changing the source cards."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aegis import library, local, lookup


class SearchAliases(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        library.prepare(self.path, bundled=library.BUNDLED)

    def test_title_shortcuts_and_extra_terms(self):
        for query, expected in [
            ("DERRAME cerebral penumbra", "neurologia.avc"),
            ("Pressão  alta", "cardiologia.hipertensao"),
            ("doença de Hansen neurite", "infectologia.hanseniase"),
            ("pedra nos rins", "nefrologia.litiase"),
            ("DRC", "nefrologia.drc"),
            ("artrose", "reumatologia.artrose"),
            ("migrânea", "neurologia.enxaqueca"),
            ("sarna", "dermatologia.escabiose"),
            ("SOP", "ginecologia.sop"), ("LCA", "ortopedia.lca"),
            ("DMRI", "oftalmologia.dmri"), ("gravidez ectópica", "ginecologia.ectopica"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(library.search(self.path, query)[0]["id"], expected)
        self.assertEqual([r["id"] for r in library.search(self.path, "derrame cerebral")],
                         ["neurologia.avc"])
        self.assertFalse(library.search(self.path, "pressao alta semresultadozz"))
        for word in ("derrame", "alta", "altas", "sarnaz", "ar", "av"):
            self.assertFalse(lookup._split_aliases([word])[1])
        for query in ("x" * 513, " ".join(map(str, range(33))), "has\x00"):
            with self.assertRaises(ValueError):
                library.search(self.path, query)

    def test_new_matches_keep_literal_results_and_pagination(self):
        library.write(self.path, docs=[dict(id="literal", title="A leitura", category="Teste",
                     reviewed="v1", source="Fonte", body="Pedra, textos nos arquivos sobre rins")])
        with closing(library.connect(self.path, "rw")) as db:
            phrase = "pedra nos rins"
            rows = lookup.find(db, phrase, 100)
            self.assertIn("literal", [row["id"] for row in rows])
            self.assertEqual(rows, lookup.find(db, phrase, 1) + lookup.find(db, phrase, 99, 1))
            db.execute("UPDATE documents SET body='sem termos' WHERE id='literal'")
            self.assertNotIn("literal", [r["id"] for r in lookup.find(db, phrase, 100)])
        library.favorite(self.path, "nefrologia.litiase", True)
        result = local.catalog(self.path, dict(view="saved", q=phrase, category="Nefrologia"))
        self.assertEqual([r["id"] for r in result["rows"]], ["nefrologia.litiase"])
        self.assertEqual(local.catalog(self.path, dict(q=phrase, category="Cardiologia"))["rows"], [])

    def test_indexed_and_plain_sqlite_agree(self):
        original = lookup.exists

        def without_index(db, table):
            return table != "document_index" and original(db, table)

        with closing(library.connect(self.path)) as db:
            for search in ("HAS", "mal de hansen", "derrame cerebral", "DRC e", "pressão alta",
                           "doença pulmonar obstrutiva crônica", "HAS " * 120, 'HAS "foo', "Sarna prurido"):
                indexed = lookup.find(db, search, 500)
                with patch.object(lookup, "exists", without_index):
                    self.assertEqual(indexed, lookup.find(db, search, 500))
