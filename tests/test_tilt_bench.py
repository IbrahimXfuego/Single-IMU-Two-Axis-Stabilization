"""Synthetic UART and timer checks plus replay of the mounted hardware run."""
import csv
import io
import unittest
from unittest.mock import patch

from src.calibration.imu_data import Calibration
from src.calibration.tilt_bench import check_cutoff, run


class FakePort:
    def __init__(self, ticks=0):
        self.commands = []
        self.index = 0
        self.ticks = ticks
        self.reply = None

    def read_until(self, size):
        if self.reply:
            line, self.reply = self.reply, None
            return line
        self.index += 1
        if self.index == 1:
            return b"14200,10,20,30,40,50,60,70,112\n"
        return f"{self.index},{self.index * 14200},10,20,30,40,50,60,70,112\n".encode()

    def write(self, data):
        self.commands.append(data)
        if data == b"!INFO\n":
            self.reply = f"# tilt=info ticks={self.ticks} update_us=0 now_us=100 ready=1\n".encode()


class TestBench(unittest.TestCase):
    def replay(self, port, action):
        with patch("src.calibration.tilt_bench.time.monotonic", side_effect=(i / 100 for i in range(500))):
            return run(port, csv.writer(io.StringIO()), io.StringIO(), Calibration(), action)

    def test_sync_skips_initial_nine_field_suffix(self):
        port = FakePort()
        self.assertGreater(self.replay(port, "inspect"), 2)
        self.assertEqual(port.commands, [b"!INFO\n"])

    def test_legacy_image_cannot_start_hold(self):
        port = FakePort()
        with self.assertRaisesRegex(ValueError, "v2 required"):
            self.replay(port, "hold")
        self.assertEqual(port.commands, [b"!INFO\n", b"!STOP\n"])

    def test_refuse_unverified_idle_pad(self):
        class MissingPad(FakePort):
            def write(self, data):
                super().write(data)
                if data == b"!INFO\n":
                    self.reply = self.reply.rstrip() + b" v=2\n"

        port = MissingPad()
        with self.assertRaisesRegex(ValueError, "low readback missing"):
            self.replay(port, "hold")
        self.assertEqual(port.commands, [b"!INFO\n", b"!STOP\n"])

    def test_frame_boundary_and_wrap(self):
        start = 2**32 - 50000
        for error in (-1, 0, 1):
            check_cutoff(start, (start + 994 * 3030 + error) % 2**32)
        with self.assertRaisesRegex(ValueError, "outside frame"):
            check_cutoff(217502158, 220511269)
        with self.assertRaisesRegex(ValueError, "timeout"):
            check_cutoff(0, 3030)

    def test_roundtrip_rejects_v2(self):
        class OldBoard(FakePort):
            def write(self, data):
                super().write(data)
                if data == b"!INFO\n":
                    self.reply = self.reply.rstrip() + b" v=2 pa7=0\n"

        port = OldBoard(1520)
        with self.assertRaisesRegex(ValueError, "v3"):
            self.replay(port, "roundtrip")
        self.assertEqual(port.commands, [b"!INFO\n", b"!STOP\n"])

    def test_step_requires_existing_hold(self):
        port = FakePort()
        with self.assertRaisesRegex(ValueError, "Unexpected board state"):
            self.replay(port, "step")
        self.assertEqual(port.commands, [b"!INFO\n", b"!STOP\n"])

    def test_no_hold_while_active(self):
        port = FakePort(1520)
        with self.assertRaisesRegex(ValueError, "Unexpected board state"):
            self.replay(port, "hold")
        self.assertEqual(port.commands, [b"!INFO\n", b"!STOP\n"])


class StepReplayTest(unittest.TestCase):
    def test_mcu_wrap(self):
        from src.calibration.analyze_tilt_step import signed_seconds
        self.assertEqual(signed_seconds(15, 2**32 - 5), 0.000020)
        self.assertEqual(signed_seconds(2**32 - 5, 15), -0.000020)

    def test_measured_step_excludes_signal_loss(self):
        from pathlib import Path
        from src.calibration.analyze_tilt_step import step_response
        from src.calibration.calibrate import read_capture
        root = Path(__file__).resolve().parents[1]
        path = root / "data/raw/tilt-pa7-step-20261227-211432.csv"
        calibration = Calibration.from_file(
            root / "data/processed/imu-tilt-horn-calibration-candidate-20261227.json")
        events = [dict(pair.split("=") for pair in line.split()[1:])
                  for line in path.with_suffix(".events.txt").read_text().splitlines()]
        rows = read_capture(path)
        result = step_response(rows, events, calibration)
        self.assertEqual(result["dominant_axis"], "Z")
        self.assertAlmostEqual(result["gyro_delta_xyz_deg"][2], 1.663, places=3)
        self.assertAlmostEqual(result["post_timeout_delta_deg"], 8.695, places=3)
        self.assertAlmostEqual(result["two_sample_rate_onset_s"], 0.066593)
        with self.assertRaisesRegex(ValueError, "timeout"):
            step_response(rows, events[:-1], calibration)


class LoadedRoundTripTest(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        self.path = root / "data/raw/tilt-pa7-supervised-20261227-213605.csv"
        self.cal = Calibration.from_file(
            root / "data/processed/imu-tilt-horn-calibration-candidate-20261227.json")
        self.events = [dict(pair.split("=") for pair in line.split()[1:])
                       for line in self.path.with_suffix(".events.txt").read_text().splitlines()]

    def test_signed_response_and_cutoff(self):
        from src.calibration.analyze_tilt_roundtrip import measure
        from src.calibration.calibrate import read_capture
        data = measure(read_capture(self.path), self.events, self.cal)
        self.assertEqual(len(data["moves"]), 6)
        self.assertTrue(all(m["delta_ticks"]*m["gyro_z_deg"] < 0 for m in data["moves"]))
        self.assertAlmostEqual(data["to_1500"]["mean_gyro_z_deg"], 1.705, places=3)
        self.assertAlmostEqual(data["to_1520"]["mean_gyro_z_deg"], -1.689, places=3)
        self.assertLess(max(data["return_vs_initial_gravity_deg"]), 0.1)
        self.assertLess(data["after_cutoff_gravity_deg"], 0.05)

    def test_missing_or_mistimed_return(self):
        from src.calibration.analyze_tilt_roundtrip import transition_times
        with self.assertRaisesRegex(ValueError, "three loaded"):
            transition_times(self.events[:5] + self.events[6:])
        back = self.events[5]
        back["update_us"] = str(int(back["update_us"]) + 500)
        with self.assertRaisesRegex(ValueError, "outside frame"):
            transition_times(self.events)
