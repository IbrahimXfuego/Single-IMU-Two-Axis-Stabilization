import json
import unittest
from pathlib import Path
from analyze import analyze
from experiments.calibration.calibrate import read_capture, six_face_fit, stationary_bias

ROOT = Path(__file__).resolve().parents[1]

class Evidence(unittest.TestCase):
    def test_final_trial(self):
        result = analyze(ROOT / 'evidence/trials/extended-v2-wide-loaded-20261231-134750.csv')
        self.assertTrue(result['model_replay_pass'])
        self.assertEqual(result['active']['samples'], 1532)
        self.assertEqual(result['active']['peak_abs_deg'], [7.559, 8.516])

    def test_calibration(self):
        base = ROOT / 'experiments/calibration'
        saved = json.loads((base / 'data/processed/imu-full-20261215-234125.json').read_text())
        report = json.loads((base / 'results/accel-six-face-20261215-234125.json').read_text())
        paths = [base / report['fit_faces'][axis]['file'] for axis in ('X+', 'X-', 'Y+', 'Y-', 'Z+', 'Z-')]
        rows = read_capture(base / 'data/raw/gyro-stationary-fit-20261215-233157.csv')
        self.assertEqual(stationary_bias(rows), saved['gyro_bias_deg_s'])
        off, scale = six_face_fit(paths, 'MPU-6500')
        self.assertEqual(off, saved['accel_offset_g'])
        self.assertEqual(scale, saved['accel_scale'])
