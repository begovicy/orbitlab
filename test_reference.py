import math
import unittest
from orbitlab import kepler_reference, initial, invariants, simulate, benchmark

class ReferenceTests(unittest.TestCase):
    def test_initial_conditions(self):
        for e in (0,.1,.5,.9):
            a,b=kepler_reference(e,0),initial(e)
            for key in vars(a):
                self.assertAlmostEqual(getattr(a,key),getattr(b,key),places=13)
    def test_circular_quarter_period(self):
        r=kepler_reference(0,math.pi/2)
        for actual,expected in zip(vars(r).values(),(0,1,-1,0)):
            self.assertAlmostEqual(actual,expected,places=13)
    def test_apoapsis(self):
        for e in (.1,.5,.9):
            s=kepler_reference(e,math.pi)
            self.assertAlmostEqual(s.x,-1-e)
            self.assertAlmostEqual(s.y,0)
            self.assertAlmostEqual(s.vy,-math.sqrt((1-e)/(1+e)))
    def test_invariants_across_orbit(self):
        for e in (0,.3,.8,.9):
            for i in range(101):
                s=kepler_reference(e,2*math.pi*i/100)
                E,L=invariants(s)
                self.assertAlmostEqual(E,-.5,places=12)
                self.assertAlmostEqual(L,math.sqrt(1-e*e),places=12)
    def test_velocity_matches_position_derivative(self):
        h=1e-5
        for e in (0,.3,.8):
            for t in (.2,1.,3.,5.):
                a,b,c=(kepler_reference(e,u) for u in (t-h,t,t+h))
                self.assertAlmostEqual((c.x-a.x)/(2*h),b.vx,places=7)
                self.assertAlmostEqual((c.y-a.y)/(2*h),b.vy,places=7)
    def test_periodicity_and_negative_time(self):
        a=kepler_reference(.7,-.4)
        b=kepler_reference(.7,2*math.pi-.4)
        for x,y in zip(vars(a).values(),vars(b).values()):
            self.assertAlmostEqual(x,y,places=12)
    def test_expected_convergence_order(self):
        rows=benchmark(.3,1,(256,512,1024))
        for method,bounds in (("verlet",(1.8,2.2)),("rk4",(3.6,4.6))):
            r=[v for v in rows if v["method"]==method][-1]
            self.assertTrue(bounds[0]<r["observed_position_order"]<bounds[1],r)
    def test_error_metrics(self):
        rows=list(simulate(.3,256,.5,"rk4"))
        self.assertEqual(rows[0]["position_error"],0)
        self.assertLessEqual(rows[-1]["rms_position_error"],rows[-1]["max_position_error"])
        self.assertTrue(all(a["max_position_error"]<=b["max_position_error"] for a,b in zip(rows,rows[1:])))
    def test_invalid_input(self):
        for e,t in ((True,0),(-1,0),(.9,float("inf"))):
            with self.assertRaises(ValueError):
                kepler_reference(e,t)
        with self.assertRaises(ValueError):
            benchmark(0,1,(256,128))

if __name__=="__main__":
    unittest.main()
