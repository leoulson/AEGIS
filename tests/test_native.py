from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aegis import library, medication as med, reader, startup

ROOT = Path(__file__).resolve().parents[1]


class NativeTests(unittest.TestCase):
    def test_view(self):
        for machine, expected in [("armv6l","native"), ("armv7l","webkit")]:
            with patch("platform.machine", return_value=machine), patch.dict(os.environ, AEGIS_VIEW="auto"):
                self.assertEqual(startup.view(), expected)
                os.environ["AEGIS_VIEW"] = "native"
                self.assertEqual(startup.view(), "native")

    def test_armv6_without_image_environment(self):
        with patch("platform.machine", return_value="armv6l"), patch.dict(os.environ, clear=True):
            self.assertEqual(startup.view(), "native")
            os.environ["AEGIS_VIEW"] = "webkit"
            self.assertEqual(startup.view(), "native")

    def test_text(self):
        with TemporaryDirectory() as folder:
            db = Path(folder)/"db"
            library.prepare(db, bundled=library.BUNDLED)
            before = db.read_bytes()
            with patch("builtins.input", side_effect=["bronquiolite apneia", "1", "q", "/sair"]), patch("builtins.print") as out:
                reader.main(db)
            self.assertIn("Bronquiolite", str(out.call_args_list))
            self.assertEqual(before, db.read_bytes())

    def test_benchmark_and_short_queries(self):
        from aegis import lookup
        from contextlib import closing
        with TemporaryDirectory() as folder:
            path = Path(folder)/"db"
            library.prepare(path, bundled=library.BUNDLED)
            before = path.read_bytes()
            with patch("builtins.print") as out:
                reader.benchmark(path)
            self.assertIn("SQLite", str(out.call_args_list))
            self.assertEqual(before, path.read_bytes())
            with closing(library.connect(path)) as db:
                for term in ["Á", "de", "in fó", "dengue á", "% _", "br apneia"]:
                    actual = lookup.find(db, term, 500)
                    original = lookup.exists
                    def without_index(conn, table):
                        return table != "document_index" and original(conn, table)
                    with patch.object(lookup, "exists", without_index):
                        self.assertEqual(actual, lookup.find(db, term, 500))

    def test_manual(self):
        data = dict(dose="30", frequency="3", unit="mg-kg-day", weight="12,5",
                    age="48", adult=False, strength="100", volume="5")
        self.assertIn("6,25 mL", med.calculate(**data))
        for bad in (dict(volume="0"), dict(strength=""), dict(frequency="1,5"), dict(dose="1e3"),
                    dict(unit="mcg"), dict(adult=True), dict(dose="0,000000001"),
                    dict(drug="ibuprofen", choice=5), dict(drug="paracetamol", special=True, reviewed=True)):
            with self.assertRaises(ValueError):
                med.calculate(**dict(data, **bad))

    @unittest.skipUnless(shutil.which("node"), "Node needed to verify two engines")
    def test_parity(self):
        cases = list(product(med.DRUGS, [0,1,3,3.1,24,60,72,143,144,215,216,1440],
                             [8,20,49,50,78], [5,10,200,400], [1,3,4]))
        js = """
        const c = require('./aegis-linux/app/medication-core');
        const cases = JSON.parse(require('fs').readFileSync(0,'utf8'));
        console.log(JSON.stringify([c.sources,cases.map(([drug,age,weight,choice,f])=>{
          try {
            let r=c.reference(drug,age,weight,choice,f,false);
            const out=c.calculate({...r,weight});
            return [out.mg, out.daily];
          } catch {return null;}
        })]));
        """
        sources, expected = json.loads(subprocess.check_output(["node","-e",js],cwd=ROOT,
                                        input=json.dumps(cases).encode()))
        self.assertEqual(med.SOURCES, sources)
        for args, target in zip(cases, expected):
            drug, age, weight, choice, frequency = args
            try:
                result = med.calculate(drug=drug, age=age, adult=age>=216, weight=weight,
                                       choice=choice, frequency=frequency, reviewed=True)
            except ValueError:
                self.assertIsNone(target, args)
            else:
                self.assertEqual([float(s.split()[0].replace(",", ".")) for s in result.splitlines()[:2]], target, args)
