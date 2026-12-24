import json
import math
from pathlib import Path
import unittest
import cr3bp
from shooting import correct,linear_solve

ROOT=Path(__file__).parent
class ShootingTests(unittest.TestCase):
    def test_linear_pivot(self):
        self.assertEqual(linear_solve([[0.,1.],[2.,1.]],[3.,7.]),[2.,3.])
        with self.assertRaises(ValueError):
            linear_solve([[1.,2.],[2.,4.]],[1.,2.])
    def test_earth_moon_perturbed_seed(self):
        cat=cr3bp.catalog(json.loads((ROOT/"examples/jpl-earth-moon.json").read_text()))
        row=cat["records"][0]
        seed=[row["x"]+1e-4,0,row["z"],0,row["vy"]-1e-4,0]
        r=correct(cat["mu"],seed,row["period"]+1e-4)
        self.assertTrue(r["converged"])
        self.assertEqual(r["state"][2],seed[2])
        self.assertLess(r["iterations"][-1]["norm"],1e-9)
        self.assertTrue(all(a["norm"]>b["norm"] for a,b in zip(r["iterations"],r["iterations"][1:])))
        result=cr3bp.propagate(cat["mu"],r["state"],r["period"],rtol=1e-12,atol=1e-14,samples=64)
        self.assertLess(math.dist(r["state"],result["final_state"]),1e-7)
    def test_reject_degenerate_seed(self):
        with self.assertRaises(ValueError):correct(.012,[.8,0,0,0,.1,0],2)
        with self.assertRaises(ValueError):correct(.012,[.8,.1,.2,0,.1,0],2)
if __name__=="__main__":unittest.main()
