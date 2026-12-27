"""Replay one PA7 hold-to-step capture, separating motion after signal loss."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean, stdev

from .analyze import analyze, integrate
from .calibrate import read_capture
from .imu_data import Calibration
from .manual_tilt import angle


def signed_seconds(timestamp, reference):
    return ((timestamp - reference + 2**31) % 2**32 - 2**31) / 1e6


def step_response(rows, events, calibration, plot=None):
    states = [(e["tilt"], int(e["ticks"])) for e in events]
    if states != [("info", 1520), ("step", 1500), ("timeout", 0), ("info", 0)]:
        raise ValueError("Expected a single loaded step bracketed by hold and timeout")
    summary, series = analyze(rows, calibration)
    if not all(series["usable"]) or any(summary["clipped_counts"].values()):
        raise ValueError("Incomplete or clipped IMU capture")
    origin = int(events[1]["update_us"])
    off = signed_seconds(int(events[2]["update_us"]), origin)
    t = [signed_seconds(int(r["mcu_us"]), origin) for r in rows]
    if not (t[0] <= -1.2 and 3 <= off < 3.05 and t[-1] > off + 0.3):
        raise ValueError("Missing baseline, step or post-timeout data")

    def segment(values, lo, hi):
        return [v for s, v in zip(t, values, strict=True) if lo <= s < hi]

    def average(values, lo, hi):
        return mean(segment(values, lo, hi))

    before = (-1.2, -0.1)
    settled = (0.75, 2.75)
    rates, angles, delta = [], [], []
    for raw in series["corrected_rates"]:
        bias = average(raw, *before)
        rate = [v - bias for v in raw]
        theta = integrate(rate, series["intervals_s"], series["usable"])
        zero = average(theta, -0.2, 0)
        theta = [v - zero for v in theta]
        rates.append(rate)
        angles.append(theta)
        delta.append(average(theta, *settled))

    # Select the dominant channel from integrated motion before timeout.
    k = max(range(3), key=lambda i: abs(delta[i]))
    if abs(delta[k]) < 0.2:
        raise ValueError("Insufficient angular displacement to infer direction")
    direction = math.copysign(1, delta[k])
    theta, rate = angles[k], rates[k]
    active = [i for i, s in enumerate(t) if 0 <= s < off]
    threshold = max(1.0, 5 * stdev(segment(rate, *before)))
    onset = next((t[i] for i in active[:-1]
                  if min(direction * rate[j] for j in (i, i+1)) >= threshold), None)

    def sustained(condition, duration):
        start = None
        for i in active:
            if not condition(theta[i]):
                start = None
            elif start is None:
                start = t[i]
            elif t[i] - start >= duration:
                return start
        return None

    def gravity(window):
        return [average(axis, *window) for axis in series["corrected_accel"]]

    pre_off, post_off = (off-0.25, off), (off+0.3, t[-1])
    if plot:
        draw(plot, t, theta, delta[k], off, "XYZ"[k])
    return {
        "step_update_us": origin, "timeout_s": off,
        "sample_before_after_s": [t[active[0]-1], t[active[0]]],
        "gyro_delta_xyz_deg": delta, "dominant_axis": "XYZ"[k],
        "gravity_separation_deg": angle(gravity(before), gravity(settled)),
        "local_deg_per_tick": delta[k] / (1500 - 1520),
        "rate_threshold_deg_s": threshold, "two_sample_rate_onset_s": onset,
        "one_degree_sustained_100ms_s": sustained(lambda x: direction*x >= 1, 0.1),
        "within_025deg_for_300ms_s": sustained(lambda x: abs(x-delta[k]) <= 0.25, 0.3),
        "within_1deg_for_300ms_s": sustained(lambda x: abs(x-delta[k]) <= 1, 0.3),
        "peak_abs_rate_deg_s": max(abs(rate[i]) for i in active),
        "post_timeout_delta_deg": average(theta, *post_off) - average(theta, *pre_off),
        "pre_timeout_force_xyz_m_s2": gravity(pre_off),
        "post_timeout_force_xyz_m_s2": gravity(post_off),
        "post_timeout_gravity_separation_deg": angle(gravity(pre_off), gravity(post_off)),
        "post_timeout_peak_abs_rate_deg_s": max(abs(v) for s, v in zip(t, rate) if s >= off),
    }


def draw(path, times, trace, final, off, axis):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10.8, 4.3), layout="constrained")
    FigureCanvasAgg(fig)
    left, right = fig.subplots(1, 2)
    fig.suptitle(f"Loaded tilt  /  Integrated gyro {axis} relative to the starting pose",
                 fontsize=15, weight="bold", color="#172e45")
    for ax, origin, title, limits, color in (
        (left, 0, "1,520 → 1,500 ticks", (-0.1, 0.85), "#007871"),
        (right, off, "After the PWM signal stopped", (-0.15, 0.43), "#b64923"),
    ):
        pairs = [(s-origin, y) for s, y in zip(times, trace) if limits[0] <= s-origin <= limits[1]]
        ax.plot(*zip(*pairs), color=color, lw=2.2, marker=".", ms=5)
        ax.axvline(0, color="#748393", ls="--", lw=1.1)
        ax.axhline(final, color="#007871", ls=":", lw=1.2)
        ax.set_xlim(*limits)
        ax.set_title(title, color=color, loc="left", weight="bold", pad=10)
        ax.set_xlabel("Seconds from " + ("step" if ax is left else "signal cutoff"))
        ax.set_ylabel("Rotation (°)")
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["right", "top"]].set_visible(False)
        ax.margins(y=0.18)
    fig.savefig(path, dpi=135)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    lines = args.capture.with_suffix(".events.txt").read_text().splitlines()
    events = [dict(part.split("=") for part in line.split()[1:]) for line in lines]
    result = step_response(read_capture(args.capture), events, Calibration.from_file(args.calibration), args.plot)
    print(json.dumps(dict(capture=str(args.capture), calibration=str(args.calibration), **result),
                     indent=2, allow_nan=False))
