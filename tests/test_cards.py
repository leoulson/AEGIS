import copy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from aegis import cards, library, local, lookup

SAMPLE = Path(__file__).resolve().parents[1] / "content/exemplo-fichas.json"


class CardTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "acervo.sqlite3"
        self.data = cards.load(SAMPLE)
        self.card = self.data["cards"][0]
        self.key = self.card["id"]
        library.prepare(self.path)

    def install(self):
        validated = cards.decode(json.dumps(self.data).encode())
        return library.write(self.path, package=validated)

    def test_migrate_old_database_and_favorites(self):
        old = self.path.with_name("legacy.db")
        with sqlite3.connect(old) as db:
            db.execute("CREATE TABLE documents(id TEXT PRIMARY KEY,title,category,source,reviewed,body)")
            db.execute("INSERT INTO documents VALUES('abc','Tema','História','Livro','2024','Experiência')")
            db.execute("CREATE TABLE favorites(id TEXT PRIMARY KEY)")
            db.execute("INSERT INTO favorites VALUES('abc')")
        self.assertEqual(library.search(old, "experiencia")[0]["id"], "abc")
        library.prepare(old)
        library.prepare(old)
        library.write(old, package=self.data)
        self.assertEqual(local.catalog(old, {"view": "saved"})["rows"][0]["id"], "abc")
        self.assertEqual(library.read(old, "abc")["body"], "Experiência")

    def test_versions_sources_and_restore(self):
        self.assertEqual(self.install(), 1)
        self.assertEqual(self.install(), 0)
        library.favorite(self.path, self.key, True)
        self.card.update(version=2, summary="Um resumo diferente", status="reviewed",
                         reviewed="2026-12-13", reviewer="Editor de teste")
        self.data["version"] = 2
        self.assertEqual(self.install(), 1)
        copy_path = self.path.with_name("backup.db")
        library.snapshot(self.path, copy_path)
        library.restore(self.path, copy_path)
        saved = local.catalog(self.path, {"view": "saved"})["rows"]
        self.assertEqual(saved[0]["status"], "reviewed")
        restored = library.read(self.path, self.key)["card"]
        self.assertEqual(restored["version"], 2)
        self.assertEqual(restored["sections"][0]["sources"], ["guia"])
        self.assertEqual(restored["sources"], self.card["sources"])
        self.assertEqual(library.search(self.path, "diferente")[0]["id"], self.key)
        self.data["version"] = 1
        with self.assertRaises(ValueError):
            self.install()

    def test_conflict_rolls_back_all_cards(self):
        self.install()
        self.data["version"] = 2
        self.card.update(version=2, summary="Revisão cancelada")
        self.data["cards"].append(dict(self.card, id="welcome"))
        with self.assertRaises(ValueError):
            self.install()
        doc = library.read(self.path, self.key)
        self.assertEqual(doc["card"]["version"], 1)
        self.assertEqual(doc["card"]["package_version"], 1)
        self.assertEqual(library.search(self.path, "cancelada"), [])

    def test_reject_modified_same_version_and_legacy_overwrite(self):
        self.install()
        self.card["title"] = "Alterado"
        with self.assertRaises(ValueError):
            self.install()
        self.data["version"] = 2
        with self.assertRaises(ValueError):
            self.install()
        legacy = self.path.with_name("legacy.json")
        legacy.write_text(json.dumps([dict.fromkeys(library.FIELDS, self.key)]))
        with self.assertRaises(ValueError):
            library.initialize(self.path, legacy)

    def test_invalid_cards(self):
        for change in ({"status": "reviewed"}, {"sources": []}, {"version": True},
                       {"status": "unknown"}, {"license": " "}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                cards.validate_card(dict(self.card, **change))
        for key, value in [("sources", ["missing"]), ("choices", [{"target": "missing", "label": "X"}])]:
            bad = copy.deepcopy(self.card)
            bad["sections"][0][key] = value
            with self.assertRaises(ValueError):
                cards.validate_card(bad)
        self.card["sources"][0]["url"] = "javascript:invalid"
        with self.assertRaises(ValueError):
            self.install()
        with self.assertRaises(ValueError):
            cards.decode(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            cards.decode(b" " * (cards.LIMIT + 1))

    def test_online_requires_matching_hash(self):
        raw = SAMPLE.read_bytes()
        url = "https://example.org/pacote.json"
        with patch.object(cards, "urlopen") as get:
            with self.assertRaises(ValueError):
                cards.load(url)
            get.assert_not_called()
            get.return_value = BytesIO(raw)
            get.return_value.geturl = lambda: url
            self.assertEqual(cards.load(url, hashlib.sha256(raw).hexdigest()), self.data)
        with self.assertRaises(ValueError):
            cards.load(SAMPLE, "0" * 64)

    def test_search_consistent_with_and_without_index(self):
        self.install()
        def check():
            for query in ("medica navegacao", "aç", "calcula", 'teste" OR *', "%%", "Guia"):
                cli = library.search(self.path, query)
                self.assertEqual(cli, local.catalog(self.path, {"q": query})["rows"])
                if query in ("medica navegacao", "calcula", "Guia"):
                    self.assertIn(self.key, [r["id"] for r in cli])
        check()
        with sqlite3.connect(self.path) as db:
            if lookup.exists(db, "document_index"):
                db.execute("DROP TABLE document_index")
        check()
        library.prepare(self.path)
        check()

    def test_dirty_index_does_not_hide_legacy_changes(self):
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE documents SET body='Árvore' WHERE id='welcome'")
        self.assertEqual(library.search(self.path, "arvore")[0]["id"], "welcome")
        library.prepare(self.path)
        self.assertEqual(library.search(self.path, "arvore")[0]["id"], "welcome")
