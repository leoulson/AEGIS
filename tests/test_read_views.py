"""Check equivalence of the optimized offline readers with the combined document."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from aegis import library


class ReadViews(TestCase):
    def test_native_and_web_keep_the_expected_fields(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "library.db"
            library.prepare(path, bundled=library.BUNDLED)
            key = "pediatria.bronquiolite"
            library.favorite(path, key, True)
            before = path.read_bytes()
            doc = library.read(path, key)
            with patch.object(library.cards, "details", side_effect=AssertionError):
                plain = library.read(path, key, view="text")
            self.assertEqual(plain, {k: v for k, v in doc.items() if k != "card"})
            self.assertTrue(plain["saved"])
            structured = library.read(path, key, view="sections")
            self.assertEqual(structured, {k: v for k, v in doc.items() if k != "body"})
            for view in ("text", "sections"):
                self.assertIsNone(library.read(path, "missing", view=view))
                self.assertEqual(library.read(path, "welcome", view=view), library.read(path, "welcome"))
            self.assertEqual(path.read_bytes(), before)
            with self.assertRaises(ValueError):
                library.read(path, key, view="invalid")

    def test_structured_http_omits_only_the_redundant_body(self):
        import json
        from urllib.request import urlopen
        from aegis import local
        with TemporaryDirectory() as folder:
            path = Path(folder) / "library.db"
            library.prepare(path, bundled=library.BUNDLED)
            with local.session(Path(folder), path, lambda: {}) as url:
                base = url.rsplit("/", 1)[0] + "/read?id="
                for key in ("welcome", "pediatria.bronquiolite"):
                    expected = library.read(path, key)
                    with urlopen(base + key, timeout=3) as raw:
                        self.assertEqual(json.load(raw), expected)
                    if "card" in expected:
                        del expected["body"]
                    with urlopen(base + key + "&structured=1", timeout=3) as raw:
                        self.assertEqual(json.load(raw), expected)
