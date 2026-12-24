import unittest,math,json
from pathlib import Path
from experiment import compare_tolerances
import cr3bp
class RefinementTests(unittest.TestCase):
    def payload(self):
        c=cr3bp.catalog(json.loads((Path(__file__).parent/"examples/jpl-earth-moon.json").read_text()))
        return {"system":"earth-moon","state":[c["records"][0][k] for k in cr3bp.FIELDS[:6]],"duration":.4,"rtol":1e-8,"samples":64}
    def test_shared_samples(self):
        r=compare_tolerances(self.payload())
        self.assertEqual(len(r["samples"]),65)
        self.assertEqual(r["samples"][0]["position_difference_lu"],0)
        self.assertAlmostEqual(r["fine"]["parameters"]["rtol"],1e-9)
        self.assertEqual(r["max_position_difference_lu"],max(x["position_difference_lu"] for x in r["samples"]))
    def test_bounds(self):
        with self.assertRaises(ValueError):compare_tolerances({**self.payload(),"rtol":1e-11})
