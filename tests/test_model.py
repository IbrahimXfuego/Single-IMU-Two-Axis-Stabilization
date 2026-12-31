import unittest
from analyze import Model
class ModelTests(unittest.TestCase):
    def test_delay_sign_and_bounds(self):
        m=Model(0);m.event(20000,1540,1420)
        m.advance(40000,0,0);self.assertEqual(m.qp,0)
        m.advance(80000,0,0);self.assertGreater(m.qp,0);self.assertLess(m.qt,0)
        for t in range(120000,800001,40000):m.advance(t,2,-2)
        self.assertLess(m.qp,4.5);self.assertGreater(m.qt,-11.7)
        self.assertAlmostEqual(m.bp+m.qp,2);self.assertAlmostEqual(m.bt+m.qt,-2)
        self.assertLessEqual(abs(m.lp),1.5);self.assertLessEqual(abs(m.lt),1.5)
    def test_wrap_and_timing_fault(self):
        m=Model(2**32-20000);m.advance(20000,0,0)
        with self.assertRaises(ValueError):m.advance(100000,0,0)
if __name__=="__main__":unittest.main()
