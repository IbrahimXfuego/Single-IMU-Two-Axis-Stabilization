import random, unittest
from actuator import PAN,TILT,Axis,analytical

class Check(unittest.TestCase):
    def test_sign_delay(self):
        for model,step in [(PAN,1470),(TILT,1500)]:
            m=Axis(model,0)
            m.applied(0,step)
            self.assertEqual(m.advance(model[1]),0)
            self.assertAlmostEqual(m.advance(3000000),model[0]*(step-1520),places=5)
    def test_overlapping_commands(self):
        for model in PAN,TILT:
            rng=random.Random(28)
            m=Axis(model,0)
            events=[]
            for t in range(0,2500000,3030):
                if rng.random()<.65:
                    ticks=rng.choice([1500,1510,1520])
                    events.append((t,ticks))
                    m.applied(t,ticks)
                self.assertAlmostEqual(m.advance(t+173),analytical(model,events,t+173),places=10)
    def test_limits(self):
        a=Axis(PAN,50)
        with self.assertRaises(ValueError):a.advance(49)
        with self.assertRaises(ValueError):a.applied(50,0)
        for i in range(16):a.applied(100+i,1470 if i%2==0 else 1520)
        with self.assertRaises(ValueError):a.applied(116,1470)
    def test_partition(self):
        for model in PAN,TILT:
            a=Axis(model,0)
            a.applied(0,1500)
            for t in range(0,300000,14007):a.advance(t)
            self.assertAlmostEqual(a.advance(300000),analytical(model,[(0,1500)],300000),places=11)
if __name__=='__main__':unittest.main()
