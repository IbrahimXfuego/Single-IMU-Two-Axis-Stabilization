"""Native controller checks and measured telemetry regression."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from src.calibration.analyze_tilt_loop import audit, pose
from src.calibration.calibrate import read_capture
from src.calibration.imu_data import Calibration

ROOT = Path(__file__).resolve().parents[1]


class TiltLoopTest(unittest.TestCase):
    def test_native_control(self):
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "tilt_control"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-Ifirmware/stm32/imu_diagnostic/src", "tests/tilt_control_test.c",
                            "-o", exe], cwd=ROOT, check=True)
            subprocess.run([exe], check=True)

    def test_shadow_keeps_output_disabled(self):
        rows = read_capture(ROOT / "data/raw/tilt-loop-shadow-20261227-223234.csv")
        cal = Calibration.from_file(
            ROOT / "data/processed/imu-tilt-horn-calibration-candidate-20261227.json")
        report, _, _, z, _ = audit(rows, cal)
        self.assertEqual(report["active_ticks"], [0, 0])
        self.assertEqual(report["requested_ticks"], [1500, 1520])
        self.assertLess(min(z), -2)
        self.assertGreater(max(z), 2)
        rows[-2]["active_ticks"] = "1510"
        with self.assertRaisesRegex(ValueError, "PA7 off"):
            audit(rows, cal)

    def test_interrupted_baselines_are_excluded(self):
        cal = Calibration.from_file(
            ROOT / "data/processed/imu-tilt-horn-calibration-candidate-20261227.json")
        for suffix in ("223703", "223917"):
            with self.subTest(suffix=suffix):
                rows = read_capture(ROOT / f"data/raw/tilt-loop-fixed-20261227-{suffix}.csv")
                with self.assertRaisesRegex(ValueError, "Unexpected mode transitions"):
                    audit(rows, cal)

    def test_folded_paper_pair(self):
        cal = Calibration.from_file(
            ROOT / "data/processed/imu-tilt-horn-calibration-candidate-20261227.json")
        for name, mode, bounds, updates, rms in (
                ("fixed-20261227-224207", 4, [1510, 1510], 0, 0.7521),
                ("feedback-20261227-224335", 5, [1500, 1510], 20, 0.3497)):
            with self.subTest(name=name):
                rows = read_capture(ROOT / f"data/raw/tilt-loop-{name}.csv")
                report, active, t, z, pwm = audit(rows, cal)
                self.assertEqual(report["mode"], mode)
                self.assertEqual(report["active_ticks"], bounds)
                self.assertEqual(report["correction_updates"], updates)
                self.assertEqual(report["final_active_ticks"], 0)
                self.assertAlmostEqual(pose(active, t, z, pwm, 24, 33)["rms_deg"], rms, places=4)
                if mode == 5:
                    change = next(r for r in rows if int(r["active_ticks"]) == 1509)
                    change["update_us"] = str(int(change["update_us"]) + 500)
                    with self.assertRaisesRegex(ValueError, "Off-frame"):
                        audit(rows, cal)
