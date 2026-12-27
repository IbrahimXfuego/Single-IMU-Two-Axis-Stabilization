"""Estimate a manual tilt direction from three user-selected pose windows."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean

from .analyze import analyze, integrate
from .calibrate import read_capture
from .imu_data import Calibration


def difference(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def unit(v):
    length = math.hypot(*v)
    if length < 1e-9:
        raise ValueError("Cannot infer direction from a zero vector")
    return [x / length for x in v]


def angle(a, b):
    return math.degrees(math.acos(max(-1, min(1, dot(unit(a), unit(b))))))


def manual_tilt(series, windows):
    """Treat the hand movement as approximately fixed-axis. Outbound is positive."""
    times = series["elapsed"]
    if not all(series["usable"]):
        raise ValueError("Cannot integrate across timing gaps")
    if series["corrected_rates"] is None or series["corrected_accel"] is None:
        raise ValueError("Full calibration required")
    if len(windows) != 3:
        raise ValueError("Provide three pose windows")
    poses = []
    last = 0
    for start, end in windows:
        if not last <= start < end <= times[-1]:
            raise ValueError("Pose windows must be ordered, disjoint and within the capture")
        indices = [i for i, t in enumerate(times) if start <= t < end]
        if len(indices) < 2:
            raise ValueError("Too few samples in a pose window")
        poses.append(indices)
        last = end

    def average(axes, indices):
        return [mean(axis[i] for i in indices) for axis in axes]

    # Remove a local residual using only the initial still pose.
    residual = average(series["corrected_rates"], poses[0])
    angles = [
        integrate([v - bias for v in axis], series["intervals_s"], series["usable"])
        for axis, bias in zip(series["corrected_rates"], residual, strict=True)
    ]
    start, hold, end = [average(angles, pose) for pose in poses]
    g0, g1, g2 = [average(series["corrected_accel"], pose) for pose in poses]
    out, back = difference(hold, start), difference(end, hold)
    axis = unit(difference(out, back))
    return {
        "pose_windows_s": windows,
        "initial_residual_xyz_deg_s": residual,
        "outbound_xyz_deg": out,
        "return_xyz_deg": back,
        "outbound_positive_unit_xyz": axis,
        "opposition_error_deg": angle(out, [-v for v in back]),
        "projected_outbound_deg": dot(out, axis),
        "projected_return_deg": dot(back, axis),
        "projected_final_offset_deg": dot(difference(end, start), axis),
        "gravity_outbound_deg": angle(g0, g1),
        "gravity_return_deg": angle(g1, g2),
        "gravity_final_separation_deg": angle(g0, g2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    for pose in ("start", "hold", "end"):
        parser.add_argument("--" + pose, type=float, nargs=2, required=True, metavar=("FROM", "TO"))
    args = parser.parse_args()
    summary, series = analyze(read_capture(args.capture), Calibration.from_file(args.calibration))
    if any(summary["clipped_counts"].values()):
        parser.error("Clipped IMU samples")
    result = manual_tilt(series, [args.start, args.hold, args.end])
    print(json.dumps(dict(capture=str(args.capture), calibration=str(args.calibration), **result),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
