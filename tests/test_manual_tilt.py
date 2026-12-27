"""Synthetic checks for the offline manual-tilt replay."""
import math
import unittest

from src.calibration.manual_tilt import manual_tilt


class ManualTiltTest(unittest.TestCase):
    def setUp(self):
        # Trapezoidal integration of each two-second triangle gives 15 degrees.
        t = [i / 10 for i in range(101)]
        rates = [15 * (max(0, 1 - abs(x - 3)) - max(0, 1 - abs(x - 7))) for x in t]
        tilt = [math.radians(15) if 4 <= x <= 6 else 0 for x in t]
        self.series = {
            "elapsed": t, "intervals_s": [0.1] * 100, "usable": [True] * 100,
            "corrected_rates": [[0.2 - v for v in rates], [0.1] * 101, [0.0] * 101],
            "corrected_accel": [[0] * 101, [-math.sin(a) for a in tilt],
                                [math.cos(a) for a in tilt]],
        }
        self.windows = [(0, 2), (4, 6), (8, 10)]

    def test_signed_rotation_with_bias(self):
        result = manual_tilt(self.series, self.windows)
        self.assertEqual(result["outbound_positive_unit_xyz"], [-1, 0, 0])
        self.assertAlmostEqual(result["projected_outbound_deg"], 15)
        self.assertAlmostEqual(result["projected_return_deg"], -15)
        self.assertAlmostEqual(result["projected_final_offset_deg"], 0)
        self.assertAlmostEqual(result["gravity_outbound_deg"], 15)

    def test_reject_overlapping_windows(self):
        with self.assertRaisesRegex(ValueError, "disjoint"):
            manual_tilt(self.series, [(0, 3), (2, 6), (8, 10)])

    def test_reject_gap(self):
        self.series["usable"][35] = False
        with self.assertRaisesRegex(ValueError, "timing gaps"):
            manual_tilt(self.series, self.windows)

    def test_reject_stationary(self):
        self.series["corrected_rates"] = [[0] * 101] * 3
        with self.assertRaisesRegex(ValueError, "zero vector"):
            manual_tilt(self.series, self.windows)
