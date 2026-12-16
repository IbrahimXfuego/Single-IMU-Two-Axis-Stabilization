"""Capture the raw IMU stream at 115200 baud into a new CSV file."""
import argparse
import csv
from pathlib import Path
import sys
import time

from .imu_data import (
    CSV_FIELDS, MODELS_BY_ID, MPU6050, RAW_FIELDS, Calibration, parse_sample, temperature_c, timing,
)


def capture(port, writer, calibration: Calibration, duration_s: float) -> tuple[int, int]:
    previous = None
    sensor_model = None
    saved = 0
    lost = 0
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        line = port.read_until(size=256)
        received_ns = time.time_ns()
        if not line.endswith(b"\n"):
            continue
        if line.startswith(b"#"):
            print(line.decode(errors="replace").strip(), file=sys.stderr)
            if previous is not None and line.startswith(b"# stream="):
                raise ValueError("Sensor restarted during capture")
            continue
        try:
            sample = parse_sample(line)
        except ValueError:
            continue
        received_model = MODELS_BY_ID[sample[-1]] if len(sample) > len(RAW_FIELDS) else MPU6050
        sample = sample[:len(RAW_FIELDS)]
        if previous is None:
            if calibration.sensor_model not in (None, received_model):
                raise ValueError(f"Calibration is for {calibration.sensor_model}, received {received_model}")
            sensor_model = received_model
            interval_us, missed = "", ""
            deadline = time.monotonic() + duration_s
        else:
            if received_model != sensor_model:
                raise ValueError("Sensor model changed during capture")
            interval_us, missed = timing(previous, sample)
            lost += missed
        writer.writerow((
            *sample, received_ns, interval_us, missed,
            *calibration.corrected(sample), temperature_c(sample[-1], received_model), received_model,
        ))
        previous = sample
        saved += 1
    if saved < 2:
        raise ValueError("Received fewer than two samples. Check the port and firmware diagnostics.")
    return saved, lost


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=float, default=15)
    parser.add_argument("--calibration", type=Path)
    args = parser.parse_args()
    if not 0 < args.seconds <= 3600:
        parser.error("--seconds must be between 0 and 3600")
    try:
        import serial
    except ImportError:
        parser.exit(1, "Install PySerial before capturing data.\n")
    try:
        calibration = Calibration.from_file(args.calibration) if args.calibration else Calibration()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with serial.Serial(args.port, 115200, timeout=0.25, exclusive=True) as port:
            with args.output.open("x", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(CSV_FIELDS)
                try:
                    samples, lost = capture(port, writer, calibration, args.seconds)
                except (OSError, ValueError, KeyboardInterrupt):
                    print(f"Capture did not complete. Discard partial file {args.output}.",
                          file=sys.stderr)
                    raise
    except (OSError, ValueError, TypeError, KeyboardInterrupt) as error:
        parser.exit(1, f"Capture failed: {error}\n")
    print(f"Saved {samples} samples with {lost} sequence gaps to {args.output}")


if __name__ == "__main__":
    main()
