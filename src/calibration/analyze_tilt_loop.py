"""Audit controller telemetry and compare user-marked stationary poses."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean

from .analyze import analyze
from .calibrate import read_capture
from .imu_data import Calibration
from .manual_tilt import angle


def audit(rows, cal):
    summary, series = analyze(rows, cal)
    if not all(series["usable"]) or any(summary["clipped_counts"].values()):
        raise ValueError("Missing, irregular or clipped data")
    modes = [int(r["mode"]) for r in rows]
    path = [v for i, v in enumerate(modes) if i == 0 or v != modes[i-1]]
    if path not in ([0, 2, 3, 0], [0, 1, 2, 4, 0], [0, 1, 2, 5, 0]):
        raise ValueError(f"Unexpected mode transitions: {path}")
    mode = path[-2]
    active = [r for r in rows if int(r["mode"]) == mode]
    t0 = int(active[0]["mcu_us"])
    t = [((int(r["mcu_us"])-t0) % 2**32)/1e6 for r in active]
    z = [int(r["angle_mdeg"])/1000 for r in active]
    req = [int(r["requested_ticks"]) for r in active]
    pwm = [int(r["active_ticks"]) for r in active]
    if not 34.0 <= t[-1] <= 34.5:
        raise ValueError("Incomplete timed run")
    if not all(1500 <= ticks <= 1520 for ticks in req):
        raise ValueError("Requested command outside limits")
    changes = 0
    for i, r in enumerate(rows):
        ticks = int(r["active_ticks"])
        if modes[i] == 0 or mode == 3:
            if ticks or int(r["pa7"]):
                raise ValueError("Expected PA7 off")
        elif modes[i] == 5:
            if ticks != int(r["requested_ticks"]) or not 1500 <= ticks <= 1520:
                raise ValueError("Feedback output mismatch")
        elif ticks != 1510:
            raise ValueError("Reference changed")
        if i and ticks != int(rows[i-1]["active_ticks"]):
            old = rows[i-1]
            if int(old["active_ticks"]):
                elapsed = (int(r["update_us"]) - int(old["update_us"])) % 2**32
                phase = elapsed % 3030
                if min(phase, 3030-phase) > 10:
                    raise ValueError("Off-frame PWM change")
                if ticks:
                    if abs(ticks-int(old["active_ticks"])) != 1:
                        raise ValueError("Slew limit exceeded")
                    changes += 1
    report = dict(mode=mode, samples=len(active), duration_s=t[-1],
                  angle_deg=[min(z), max(z)], requested_ticks=[min(req), max(req)],
                  active_ticks=[min(pwm), max(pwm)], correction_updates=changes,
                  final_active_ticks=int(rows[-1]["active_ticks"]))
    return report, active, t, z, pwm


def pose(rows, times, angles, pwm, start, end):
    if not 0 <= start < end <= times[-1]:
        raise ValueError("Pose window outside timed run")
    indices = [i for i, t in enumerate(times) if start <= t < end]
    if len(indices) < 10:
        raise ValueError("Too few samples")
    g = [mean(float(rows[i][f"accel_{a}_m_s2"]) for i in indices) for a in "xyz"]
    return dict(window_s=[start, end], mean_deg=mean(angles[i] for i in indices),
                rms_deg=math.sqrt(mean(angles[i]**2 for i in indices)),
                peak_deg=max(abs(angles[i]) for i in indices),
                mean_ticks=mean(pwm[i] for i in indices), force_m_s2=g)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("--calibration", type=Path, required=True)
    p.add_argument("--hold", type=float, nargs=2)
    args = p.parse_args()
    report, rows, t, z, pwm = audit(read_capture(args.capture), Calibration.from_file(args.calibration))
    if args.hold:
        report["initial"] = pose(rows, t, z, pwm, 0, 2)
        report["hold"] = pose(rows, t, z, pwm, *args.hold)
        report["gravity_separation_deg"] = angle(report["initial"]["force_m_s2"],
                                                 report["hold"]["force_m_s2"])
    print(json.dumps(dict(capture=str(args.capture), **report), indent=2, allow_nan=False))
