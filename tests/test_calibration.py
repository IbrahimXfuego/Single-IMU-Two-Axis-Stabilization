"""Synthetic checks only. No measurements from a physical sensor."""
import csv
from io import BytesIO, StringIO
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.calibration.analyze import analyze, integrate
from src.calibration.calibrate import read_capture, six_face_fit, stationary_bias
from src.calibration.imu_data import (
    CSV_FIELDS, MPU6050, MPU6500, RAW_FIELDS, Calibration, parse_sample, timing,
)
from src.calibration.log_imu import capture


class SyntheticSerial(BytesIO):
    def read_until(self, size: int) -> bytes:
        return self.readline(size)


class PhaseOneTests(TestCase):
    def test_parse_signed_counts_and_timestamp_wrap(self):
        raw = parse_sample(b"4294967295,4294960000,-32768,0,16384,131,-262,0,0")
        following = parse_sample(b"1,12704,-32768,0,16384,131,-262,0,0")
        self.assertEqual(timing(raw, following), (20000, 1))
        with self.assertRaises(ValueError):
            timing(following, raw)
        with self.assertRaises(ValueError):
            parse_sample(b"0,0,-32769,0,0,0,0,0,0")

    def test_capture_csv_and_analysis(self):
        serial_input = SyntheticSerial(
            b"# stream=mpu6050_raw_v1\n"
            b"0,10000,0,0,16384,130,-262,0,0\n"
            b"1,20000,0,0,16384,132,-262,0,0\n"
            b"2,30000,0,0,16384,131,-262,0,0\n"
        )
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(CSV_FIELDS)
        calibration = Calibration(gyro_bias_deg_s=(1, -2, 0))
        with patch("src.calibration.log_imu.time.monotonic",
                   side_effect=[100, 100, 100, 100, 100, 100, 116]):
            self.assertEqual(capture(serial_input, writer, calibration, 15), (3, 0))
        output.seek(0)
        rows = list(csv.DictReader(output))
        self.assertEqual(rows[0]["interval_us"], "")
        self.assertEqual(rows[1]["interval_us"], "10000")
        self.assertGreater(int(rows[0]["host_received_unix_ns"]), 0)
        self.assertEqual(float(rows[2]["gyro_x_deg_s"]), 0)
        self.assertEqual(stationary_bias(rows), [1, -2, 0])
        summary, _ = analyze(rows, calibration)
        self.assertEqual(summary["observed_sample_rate_hz"], 100)
        self.assertAlmostEqual(summary["corrected_gyro_deg_s"]["x"]["mean"], 0)
        self.assertAlmostEqual(summary["raw_specific_force_norm_m_s2"], 9.80665)

    def test_six_position_offset_and_scale(self):
        with TemporaryDirectory() as directory:
            paths = []
            for axis in range(3):
                for direction in (1, -1):
                    path = Path(directory) / f"{axis}_{direction}.csv"
                    paths.append(path)
                    with path.open("w", newline="") as out:
                        counts = [128, 128, 128]
                        counts[axis] += 16000 * direction
                        writer = csv.writer(out)
                        writer.writerow(RAW_FIELDS)
                        for index in range(3):
                            writer.writerow((index, index * 10000, *counts, 0, 0, 0, 0))
            offset, scale = six_face_fit(paths)
            self.assertEqual(offset, [128 / 16384] * 3)
            self.assertEqual(scale, [16384 / 16000] * 3)
            rows = read_capture(paths[0])
            sample = tuple(int(rows[0][field]) for field in RAW_FIELDS)
            calibrated = Calibration(accel_offset_g=tuple(offset), accel_scale=tuple(scale))
            self.assertAlmostEqual(calibrated.corrected(sample)[0], 9.80665)
            with self.assertRaises(ValueError):
                six_face_fit([paths[1], paths[0], *paths[2:]])

    def test_mpu6500_capture_identifies_model_without_startup_banner(self):
        payload = b"0,10000,0,0,16384,131,0,0,0,112\n1,20000,0,0,16384,131,0,0,1,112\n"
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(CSV_FIELDS)
        with patch("src.calibration.log_imu.time.monotonic",
                   side_effect=[100, 100, 100, 100, 116]):
            capture(SyntheticSerial(payload), writer, Calibration(), 15)
        output.seek(0)
        rows = list(csv.DictReader(output))
        self.assertEqual(rows[0]["sensor_model"], MPU6500)
        self.assertEqual(float(rows[0]["temperature_c"]), 21.0)
        report, _ = analyze(rows, Calibration())
        self.assertEqual(report["sensor_model"], MPU6500)
        self.assertEqual(report["temperature_c"]["min"], 21.0)
        with self.assertRaisesRegex(ValueError, "Calibration is for"):
            analyze(rows, Calibration(sensor_model=MPU6050))
        with self.assertRaisesRegex(ValueError, "Calibration is for"):
            capture(SyntheticSerial(payload), writer, Calibration(sensor_model=MPU6050), 15)

    def test_integration_stops_at_gap(self):
        angles = integrate([2, 4, 8, 4], [0.5, 1, 0.5], [True, False, True])
        self.assertEqual(angles[:2], [0, 1.5])
        self.assertTrue(all(math.isnan(angle) for angle in angles[2:]))
