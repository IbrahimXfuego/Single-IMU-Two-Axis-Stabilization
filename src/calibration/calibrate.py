"""Fit an IMU calibration from a stationary recording and optional six faces."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from .imu_data import (
    ACCEL_COUNTS_PER_G, AXES, CALIBRATION_FORMATS, GYRO_COUNTS_PER_DPS, MPU6050, RAW_FIELDS,
)

POSES = tuple(f"{axis}{sign}" for axis in AXES for sign in ("+", "-"))


def read_capture(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as capture:
        reader = csv.DictReader(capture)
        if not set(RAW_FIELDS).issubset(reader.fieldnames or ()):
            raise ValueError(f"Invalid capture header in {path}")
        rows = list(reader)
    if len(rows) < 2:
        raise ValueError(f"Need at least two samples in {path}")
    return rows


def gyro_axes(rows: list[dict[str, str]]) -> list[list[float]]:
    return [
        [int(row[f"gyro_{axis}_counts"]) / GYRO_COUNTS_PER_DPS for row in rows]
        for axis in AXES
    ]


def capture_model(rows: list[dict[str, str]]) -> str:
    models = {row.get("sensor_model", MPU6050) for row in rows}
    if len(models) != 1 or not models.issubset(CALIBRATION_FORMATS):
        raise ValueError("Capture must contain a single supported sensor model")
    return models.pop()


def stationary_bias(rows: list[dict[str, str]]) -> list[float]:
    rates = gyro_axes(rows)
    if any(stdev(axis) > 1.0 for axis in rates):
        raise ValueError("Gyro standard deviation exceeds the 1 deg/s stationary check")
    return [mean(axis) for axis in rates]


def six_face_fit(paths: list[Path], sensor_model: str = MPU6050) -> tuple[list[float], list[float]]:
    offsets, scales = [], []
    for axis, positive, negative in zip(AXES, paths[::2], paths[1::2], strict=True):
        face_means = []
        for sign, path in ((1, positive), (-1, negative)):
            rows = read_capture(path)
            if capture_model(rows) != sensor_model:
                raise ValueError(f"{path}: sensor model differs from the stationary recording")
            stationary_bias(rows)
            for measured_axis in AXES:
                column = [
                    int(row[f"accel_{measured_axis}_counts"]) / ACCEL_COUNTS_PER_G
                    for row in rows
                ]
                average = mean(column)
                if stdev(column) > 0.03:
                    raise ValueError(f"Acceleration varies too much in {path}")
                if measured_axis == axis:
                    if not 0.8 <= average * sign <= 1.2:
                        raise ValueError(f"{path}: expected gravity along {axis} with sign {sign}")
                    face_means.append(average)
                elif abs(average) > 0.25:
                    raise ValueError(f"{path}: check face alignment on {measured_axis}")
        high, low = face_means
        offsets.append((high + low) / 2)
        scales.append(2 / (high - low))
    return offsets, scales


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stationary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--faces", type=Path, nargs=6, metavar=POSES)
    args = parser.parse_args()
    try:
        rows = read_capture(args.stationary)
        sensor_model = capture_model(rows)
        parameters = {
            "format": CALIBRATION_FORMATS[sensor_model],
            "gyro_bias_deg_s": stationary_bias(rows),
        }
        if args.faces:
            offsets, scales = six_face_fit(args.faces, sensor_model)
            parameters.update(accel_offset_g=offsets, accel_scale=scales)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as output:
            json.dump(parameters, output, indent=2, allow_nan=False)
            output.write("\n")
    except (OSError, TypeError, ValueError) as error:
        parser.exit(1, f"Calibration failed: {error}\n")
    print(f"Saved calibration to {args.output}")


if __name__ == "__main__":
    main()
