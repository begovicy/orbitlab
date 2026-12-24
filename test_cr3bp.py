import json
import math
from pathlib import Path
import unittest
import cr3bp as c

ROOT=Path(__file__).resolve().parent
def fixture(name):
    return c.catalog(json.loads((ROOT/"examples"/("jpl-"+name+".json")).read_text()))

class ThreeBodyTests(unittest.TestCase):
    def test_equilateral_equilibrium(self):
        mu=.01215
        state=[.5-mu,math.sqrt(3)/2,0,0,0,0]
        self.assertLess(max(map(abs,c.rhs(mu,state))),1e-14)
        result=c.propagate(mu,state,1.,samples=16)
        self.assertLess(result["position_return_error"],1e-12)
    def test_catalog_closure_and_conservation(self):
        for name in ("earth-moon","saturn-titan"):
            with self.subTest(system=name):
                r=c.check_record(fixture(name),0,samples=128)
                self.assertLess(r["initial_jacobi_error"],1e-12)
                self.assertLess(r["position_return_error"],1e-8)
                self.assertLess(r["velocity_return_error"],1e-8)
                self.assertLess(r["max_jacobi_drift"],1e-9)
                self.assertLess(r["symplectic_defect"],1e-5)
                self.assertEqual(len(r["trajectory"]),129)
                self.assertEqual(r["trajectory"][-1]["t"],r["duration"])
    def test_variational_finite_difference(self):
        mu=.01215
        state=[.7,.15,.1,.02,.12,-.04]
        r=c.propagate(mu,state,.4,rtol=1e-12,atol=1e-14,samples=12,variational=True)
        phi=r["state_transition_matrix"]
        eps=1e-6
        for j in range(6):
            plus=state[:];minus=state[:]
            plus[j]+=eps;minus[j]-=eps
            a=c.propagate(mu,plus,.4,rtol=1e-12,atol=1e-14,samples=12)["final_state"]
            b=c.propagate(mu,minus,.4,rtol=1e-12,atol=1e-14,samples=12)["final_state"]
            for i in range(6):
                self.assertAlmostEqual((a[i]-b[i])/(2*eps),phi[i][j],delta=2e-7)
    def test_reversal(self):
        def reverse(s):return [s[0],-s[1],s[2],-s[3],s[4],-s[5]]
        state=[.7,.15,.1,.02,.12,-.04]
        forward=c.propagate(.01215,state,.5,samples=32)["final_state"]
        back=reverse(c.propagate(.01215,reverse(forward),.5,samples=32)["final_state"])
        self.assertLess(math.dist(back,state),1e-9)
    def test_refinement(self):
        data=fixture("earth-moon")
        loose=c.check_record(data,0,rtol=1e-6,atol=1e-8,samples=32)
        tight=c.check_record(data,0,rtol=1e-11,atol=1e-13,samples=32)
        self.assertLess(tight["position_return_error"],loose["position_return_error"]/100)
        self.assertLess(tight["max_jacobi_drift"],loose["max_jacobi_drift"]/100)
    def test_bad_parameters(self):
        for mu in (0,-1,0.6,float("nan")):
            with self.assertRaises(ValueError):c.propagate(mu,[.5,.2,0,0,0,0],1)
        for opts in ({"samples":0},{"samples":8193},{"rtol":0},{"atol":float("nan")}):
            with self.assertRaises(ValueError):c.propagate(.01,[.5,.2,0,0,0,0],1,**opts)
        with self.assertRaises(ValueError):c.propagate(.01,[-.01,0,0,0,0,0],1)
    def test_catalog_validation(self):
        p=json.loads((ROOT/"examples/jpl-earth-moon.json").read_text())
        p["signature"]["version"]="2.0"
        with self.assertRaises(ValueError):c.catalog(p)
        p["signature"]["version"]="1.0";p["count"]=2
        with self.assertRaises(ValueError):c.catalog(p)
        p["count"]=1;p["data"][0][0]="NaN"
        with self.assertRaises(ValueError):c.catalog(p)
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):json.loads('{"a":1,"a":2}',object_pairs_hook=c.unique)

if __name__=="__main__":unittest.main()
