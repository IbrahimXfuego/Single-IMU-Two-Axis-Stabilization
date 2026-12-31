import unittest
from wide_map import PAN,TILT,angle,wide_bounds
from analyze import Model
from control import completed_capture
from pathlib import Path
from tempfile import TemporaryDirectory
class WideTests(unittest.TestCase):
    def test_map_and_bounds(self):
        for curve in (PAN,TILT):
            for (u,a),(v,b) in zip(curve,curve[1:]):
                self.assertAlmostEqual(angle(curve,u),a)
                self.assertGreater(b,a)
                self.assertAlmostEqual(angle(curve,(u+v)/2),(a+b)/2)
        self.assertTrue(wide_bounds(1120,1510))
        self.assertTrue(wide_bounds(1495,1110))
        self.assertFalse(wide_bounds(1120,1110))
        self.assertFalse(wide_bounds(1120,1511))
    def test_delayed_map(self):
        m=Model(0,wide=True)
        m.event(20000,1120,1510)
        m.advance(40000,0,0)
        self.assertEqual(m.qp,0)
        m.advance(80000,0,0)
        self.assertLess(m.qp,0)
        for t in range(120000,5200000,40000):m.advance(t,0,0)
        self.assertAlmostEqual(m.qp,angle(PAN,1120),places=3)
    def test_commission_capture(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"check.csv"
            p.write_text("fault,mode,pan_ticks,tilt_ticks,us\n0,7,1495,1510,1000\n0,7,1495,1510,15001000\n0,3,0,0,15041000\n")
            self.assertTrue(completed_capture(p,7))
            self.assertFalse(completed_capture(p,6))
            p.write_text(p.read_text().replace("0,3,0,0","4,4,0,0"))
            self.assertFalse(completed_capture(p,7))
if __name__=="__main__":unittest.main()
