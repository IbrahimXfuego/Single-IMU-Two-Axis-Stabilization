import csv,sys,unittest
from pathlib import Path
from math import radians,sin,cos
from verify import Reference,delta
from eskf import Filter
class BoundaryTests(unittest.TestCase):
    def test_recorded_case(self):
        path=Path(__file__).parent/"regression.csv"
        ref=Reference();prev=None;count=0;peak=0
        with path.open() as f:
            for r in csv.DictReader(f):
                u=int(r["us"]);dt=0 if prev is None else (u-prev)%2**32;prev=u
                vals=[int(r[k]) for k in "ax ay az gx gy gz temp".split()]
                state,g,p,t=ref.update(dt,vals,int(r["used"]))
                self.assertEqual(state,int(r["state"]))
                if not state:continue
                self.assertEqual(g,int(r["used"]))
                count+=ref.boundary_reconciled
                peak=max(peak,abs(delta(int(r["pan_mdeg"])/1000,p)),abs(int(r["tilt_mdeg"])/1000-t))
        print("Captured regression: precision boundary cases",count,"max error deg",peak)
        self.assertEqual(count,1)
        self.assertLess(peak,.001)
    def test_nonboundary_rejection(self):
        for a,reported in [([1.2,0,0],1),([0,1,0],1),([1,0,0],0)]:
            with self.subTest(a=a,reported=reported):
                f=Filter([1,0,0],[0,0,0])
                with self.assertRaisesRegex(ValueError,"outside precision band"):f.step([0,0,0],a,.04,reported)
    def test_angular_boundary_both_directions(self):
        for angle,flag in [(2.00001,1),(1.99999,0)]:
            f=Filter([1,0,0],[0,0,0])
            a=[cos(radians(angle)),sin(radians(angle)),0]
            self.assertEqual(f.step([0,0,0],a,.04,flag),bool(flag))
            self.assertTrue(f.boundary_reconciled)
    def test_ordinary_path(self):
        f=Filter([1,0,0],[0,0,0])
        self.assertTrue(f.step([0,0,0],[1,0,0],.04,1))
        self.assertFalse(f.boundary_reconciled)
if __name__=="__main__":unittest.main()
