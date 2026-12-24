import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from experiment import run_experiment
import cr3bp
ROOT=Path(__file__).resolve().parent

class Experiments(unittest.TestCase):
    def payload(self):
        c=cr3bp.catalog(json.loads((ROOT/"examples/jpl-earth-moon.json").read_text()))
        row=c["records"][0]
        return {"system":"earth-moon","state":[row[k] for k in cr3bp.FIELDS[:6]],"duration":.4,"rtol":1e-9,"samples":64}
    def test_matches_direct_solver(self):
        p=self.payload();r=run_experiment(p)
        direct=cr3bp.propagate(r["result"]["mass_ratio"],p["state"],p["duration"],
            rtol=p["rtol"],atol=p["rtol"]*.01,samples=p["samples"],variational=True)
        self.assertEqual(r["result"]["final_state"],direct["final_state"])
        self.assertEqual(r["result"]["state_transition_matrix"],direct["state_transition_matrix"])
        digest=hashlib.sha256(json.dumps(r["parameters"],sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
        self.assertEqual(r["parameters_sha256"],digest)
        self.assertEqual(len(r["result"]["trajectory"]),65)
    def test_changed_input_changes_result(self):
        p=self.payload();a=run_experiment(p);p["state"][4]+=.001;b=run_experiment(p)
        self.assertNotEqual(a["parameters_sha256"],b["parameters_sha256"])
        self.assertNotEqual(a["result"]["final_state"],b["result"]["final_state"])
    def test_reject_bad_parameters(self):
        for change in ({"system":"../../README.md"},{"state":[0]*5},{"state":[False]*6},{"state":[float("nan")]*6},
                       {"samples":True},{"samples":8193},{"rtol":1e-20},{"duration":100},{"unexpected":1}):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):run_experiment({**self.payload(),**change})
    def test_integration_budget(self):
        p=self.payload()
        with self.assertRaisesRegex(ValueError,"attempt budget"):
            cr3bp.propagate(.01215,p["state"],.4,samples=64,attempt_limit=1)
        with self.assertRaisesRegex(ValueError,"time budget"):
            cr3bp.propagate(.01215,p["state"],.4,samples=64,deadline=0)

if __name__=="__main__":unittest.main()
