"""Reconstruct decision clock from recorded wall-time proxy and exact sample timestamps."""
import csv,unittest
from pathlib import Path
MASK=0xffffffff
def decisions(rows,use_sample):
    last=None;out=[]
    for r in rows:
        t=int(r["us"])+(0 if use_sample else int(r["calc_us"]))
        if last is None:last=t;continue
        dt=(t-last)&MASK
        if dt>=35000:
            last=t;out.append((int(r["seq"]),dt,dt<=65000))
    return out
class ClockTest(unittest.TestCase):
    def test_actual_recording(self):
        with (Path(__file__).parent/"timing_regression.csv").open() as f:rows=[r for r in csv.DictReader(f) if r["mode"]=="7" or r["fault"]=="2"]
        old=decisions(rows,False);new=decisions(rows,True)
        self.assertNotIn(874,[x[0] for x in old])
        self.assertEqual(old[-1],(875,82051,False))
        self.assertEqual(new[-2:],[(874,40681,True),(875,40667,True)])
        self.assertTrue(all(ok for _,_,ok in new))
        print("Timing proxy: old",old[-1],"sample clock last",new[-2:])
    def test_wrap_and_real_gap(self):
        a=[{"seq":i,"us":str((2**32-20000+t)&MASK),"calc_us":"0"} for i,t in enumerate((0,41000,82000,152000))]
        self.assertEqual(decisions(a,True),[(1,41000,True),(2,41000,True),(3,70000,False)])
if __name__=="__main__":unittest.main()
