import math
import unittest
from orbitlab import State, acceleration, initial, invariants, simulate, benchmark

class OrbitTests(unittest.TestCase):
    def test_circular_initial(self):
        self.assertEqual(initial(0),State(1,0,0,1))
        self.assertEqual(invariants(initial(0)),(-.5,1))
    def test_elliptical_energy(self):
        for e in (0,.2,.5,.8):
            self.assertAlmostEqual(invariants(initial(e))[0],-.5)
    def test_circular_return(self):
        r=benchmark(0,1,(1024,))
        for row in r:
            self.assertLess(row["position_closure_error"],.001)
    def test_convergence(self):
        for method in ("verlet","rk4"):
            r=[x for x in benchmark(.3,1,(128,256,512)) if x["method"]==method]
            self.assertGreater(r[0]["position_closure_error"],r[1]["position_closure_error"])
            self.assertGreater(r[1]["position_closure_error"],r[2]["position_closure_error"])
    def test_verlet_momentum(self):
        rows=list(simulate(.5,2048,2,"verlet"))
        self.assertLess(rows[-1]["max_relative_momentum_error"],1e-10)
    def test_time_and_count(self):
        rows=list(simulate(0,128,.5))
        self.assertEqual(len(rows),129)
        self.assertAlmostEqual(rows[-1]["t"],math.pi)
    def test_noninteger_period_no_closure_claim(self):
        self.assertIsNone(benchmark(0,.5,(128,))[0]["position_closure_error"])
    def test_reject_invalid(self):
        for kw in ({"e":1},{"e":float("nan")},{"steps":0},{"periods":-1},{"method":"bad"}):
            with self.assertRaises(ValueError): list(simulate(**kw))
        with self.assertRaises(ValueError): acceleration(0,0)
if __name__=="__main__":
    unittest.main()
