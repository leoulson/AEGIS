"""Offline examples for the common calculator contract. Synthetic data only."""
from itertools import product
import json
import unittest

from aegis.clinical import calculate, tools


BODY = dict(age="30", weight="72", height="180")
CURB = dict(age="64", confusion="0", urea="7", rr="29", sbp="90", dbp="61")


class TestClinical(unittest.TestCase):
    def test_catalogue(self):
        catalogue = tools()
        self.assertEqual(len(catalogue), 8)
        self.assertEqual({t["id"] for t in catalogue},
                         {"imc", "mosteller", "ckd_epi", "cockcroft", "glasgow",
                          "curb65", "cha2ds2_vasc", "unidades"})
        self.assertEqual(json.loads(json.dumps(catalogue)), catalogue)
        for t in catalogue:
            for prop in ("title", "formula", "source", "population", "limits", "fields"):
                self.assertTrue(t[prop])
            self.assertTrue(t["url"].startswith("https://"))
            self.assertEqual(t["date"], "2026-12-29")
            self.assertEqual(len({f["id"] for f in t["fields"]}), len(t["fields"]))
            for field in t["fields"]:
                self.assertTrue(field["label"])
                for value, label in field.get("options", []):
                    self.assertIsInstance(value, str)
                    self.assertTrue(label)
        catalogue[0]["fields"][0]["label"] = ""
        self.assertTrue(tools()[0]["fields"][0]["label"])

    def test_body(self):
        self.assertIn("22,22 kg/m²", calculate("imc", BODY))
        self.assertIn("20,13 kg/m²", calculate("imc", dict(BODY, age="20", weight="80,50", height="200")))
        self.assertIn("2,00 m²", calculate("mosteller", dict(BODY, age="18", weight="80")))
        self.assertIn("1,90 m²", calculate("mosteller", BODY))

    def test_ckd_epi_below_at_and_above_kappa(self):
        for sex, age, cr, expected in [
            ("M", "43", "0.5", "129,8"), ("M", "70", "0,9", "91,9"), ("M", "50", "1", "91,7"),
            ("F", "65", "0,65", "97,6"), ("F", "35", "0,7", "115,6"), ("F", "88", "1.8", "26,8")
        ]:
            with self.subTest(sex=sex, cr=cr):
                result = calculate("ckd_epi", dict(age=age, sex=sex, cr=cr))
                self.assertIn(f"· {expected} mL/min/1,73 m²", result)

    def test_cockcroft(self):
        for sex, expected in [("F", "61,2"), ("M", "72,0")]:
            result = calculate("cockcroft", dict(age="68", sex=sex, weight="72", cr="1"))
            self.assertTrue(result.endswith(f"· {expected} mL/min"))
        for age in ("18", "92"):
            self.assertTrue(calculate("cockcroft", dict(age=age, sex="F", weight="55", cr="1,2")))

    def test_glasgow(self):
        for e, v, m in product(range(1, 5), range(1, 6), range(1, 7)):
            result = calculate("glasgow", dict(eye=str(e), verbal=str(v), motor=str(m)))
            self.assertIn(f"· {e + v + m}/15 · O{e} V{v} M{m}", result)
        for field in ("eye", "verbal", "motor"):
            values = dict(eye="4", verbal="5", motor="6")
            values[field] = "NT"
            result = calculate("glasgow", values)
            self.assertIn("Sem total", result)
            self.assertNotIn("/15", result)

    def test_curb65_thresholds(self):
        self.assertIn("· 0/5", calculate("curb65", CURB))
        for change in (dict(age="65"), dict(confusion="1"), dict(urea="7,00001"), dict(rr="30"),
                       dict(sbp="89"), dict(dbp="60"), dict(sbp="89", dbp="60")):
            self.assertIn("· 1/5", calculate("curb65", dict(CURB, **change)))
        high = dict(age="65", confusion="1", urea="8", rr="30", sbp="89", dbp="60")
        self.assertIn("· 5/5", calculate("curb65", high))

    def test_cha2ds2_vasc_all_combinations(self):
        factors = ("hf", "htn", "dm", "stroke", "vascular")
        for age, years in [("64", 0), ("65", 1), ("74", 1), ("75", 2)]:
            for sex, *bits in product("MF", *["01"] * len(factors)):
                values = dict(zip(factors, bits), age=age, sex=sex)
                expected = years + int(sex == "F") + bits.count("1") + int(values["stroke"])
                self.assertIn(f"· {expected}/9", calculate("cha2ds2_vasc", values))

    def test_units(self):
        for value, src, dest, expected in [
            ("0,000000001", "µg", "kg", "0,000000000000000001"), ("0", "mm", "cm", "0"),
            ("0.003", "g", "mg", "3"), ("1,5", "mL", "µL", "1500"), ("1", "m", "cm", "100"),
            ("0,03", "L", "L", "0,03"), ("999999999999", "kg", "µg", "999999999999000000000"),
        ]:
            result = calculate("unidades", {"value": value, "from": src, "to": dest})
            self.assertTrue(result.endswith(f"= {expected} {dest}"), result)
        for src, dest in (("kg", "mL"), ("µL", "cm"), ("m", "g"), ("kg", "lbs")):
            with self.assertRaises(ValueError):
                calculate("unidades", {"from": src, "to": dest, "value": "1"})

    def test_malformed(self):
        with self.assertRaises(ValueError):
            calculate("unknown", {})
        for bad in (None, [], {}, dict(BODY, extra="1")):
            with self.assertRaises(ValueError):
                calculate("imc", bad)
        for bad in ("", " ", "NaN", "Inf", "-1", "1e2", "1.2,3", "2_0", "80kg", "0" * 100, 70, True, None):
            with self.assertRaises(ValueError):
                calculate("imc", dict(BODY, weight=bad))

    def test_out_of_range(self):
        for key, data in [
            ("imc", dict(BODY, age="19")), ("imc", dict(BODY, age="121")),
            ("imc", dict(BODY, age="20,5")), ("imc", dict(BODY, height="0")),
            ("mosteller", dict(BODY, age="17")), ("mosteller", dict(BODY, height="281")),
            ("mosteller", dict(BODY, weight="601")), ("cockcroft", dict(age="93", sex="M", weight="72", cr="1")),
            ("ckd_epi", dict(age="17", sex="F", cr="1")), ("ckd_epi", dict(age="18", sex="", cr="1")),
            ("ckd_epi", dict(age="50", sex="M", cr="0")), ("ckd_epi", dict(age="50", sex="M", cr="51")),
            ("glasgow", dict(eye="5", verbal="3", motor="4")), ("curb65", dict(CURB, rr="29,9")),
            ("curb65", dict(CURB, dbp="90")), ("curb65", dict(CURB, sbp="55")),
            ("curb65", dict(CURB, confusion="yes")), ("curb65", dict(CURB, urea="0")),
        ]:
            with self.subTest(key=key, data=data), self.assertRaises(ValueError):
                calculate(key, data)
