"""Measure the six controlled transitions in a version 3 PA7 bench log."""
import argparse
import json
from pathlib import Path
from statistics import mean, median, stdev

from .analyze import analyze, integrate
from .analyze_tilt_step import signed_seconds
from .calibrate import read_capture
from .imu_data import Calibration
from .manual_tilt import angle
from .tilt_bench import check_cutoff, frame_interval


def transition_times(events):
    states = [(e["tilt"], int(e["ticks"])) for e in events]
    expected = [("info", 1520)] + [("step", 1500), ("back", 1520)] * 3
    if states[:3] == [("info", 0), ("hold", 1520), ("info", 1520)]:
        if len({e["update_us"] for e in events[1:4]}) != 1:
            raise ValueError("Hold changed during power-up")
        states = states[3:]
        events = events[3:]
    if states != expected + [("timeout", 0), ("info", 0)]:
        raise ValueError("Expected exactly three loaded step/return pairs and cutoff")
    if any(e.get("v") != "3" or e.get("ready") != "1" for e in events):
        raise ValueError("Expected ready version 3 firmware")
    if any(e.get("pa7") != "0" for e in events[-2:]):
        raise ValueError("PA7 low unconfirmed")
    stamps = [int(e["update_us"]) for e in events]
    for i in range(6):
        elapsed = frame_interval(stamps[i], stamps[i+1])
        if not 1000000 <= elapsed < (60000000 if i == 0 else 3000000):
            raise ValueError("Unexpected dwell")
    check_cutoff(stamps[-3], stamps[-2])
    if stamps[-1] != stamps[-2]:
        raise ValueError("Unexpected output update after timeout")
    return stamps[1:-1]


def sustained(times, matches, duration):
    start = None
    for t, valid in zip(times, matches, strict=True):
        if not valid:
            start = None
        elif start is None:
            start = t
        elif t - start >= duration:
            return start
    return None


def measure(rows, events, calibration, plot=None):
    stamps = transition_times(events)
    summary, series = analyze(rows, calibration)
    if not all(series["usable"]) or any(summary["clipped_counts"].values()):
        raise ValueError("Discontinuous or clipped capture")
    time = [signed_seconds(int(r["mcu_us"]), stamps[0]) for r in rows]
    edges = [signed_seconds(stamp, stamps[0]) for stamp in stamps]
    if time[0] > -0.8 or time[-1] < edges[-1] + 1:
        raise ValueError("Missing initial or final samples")

    def values(axis, lo, hi):
        return [x for t, x in zip(time, axis, strict=True) if lo <= t < hi]

    def gravity(lo, hi):
        return [mean(values(v, lo, hi)) for v in series["corrected_accel"]]

    # Bias from the quiet part before each command. This leaves the gyro
    # displacement independent of accelerometer measurements at both ends.
    raw = series["corrected_rates"][2]
    moves, curves = [], []
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        if end-start < 1.5:
            raise ValueError("Not enough dwell for the selected angle windows")
        rest = values(raw, start-0.7, start-0.1)
        bias = mean(rest)
        rates = [v-bias for v in raw]
        theta = integrate(rates, series["intervals_s"], series["usable"])
        zero = mean(values(theta, start-0.2, start))
        change = mean(values(theta, start+0.8, start+1.4)) - zero
        g0 = gravity(start-0.7, start-0.1)
        g1 = gravity(start+0.8, start+1.4)
        t = [s-start for s in time if start <= s < end]
        z = [v-zero for v in values(theta, start, end)]
        speed = values(rates, start, end)
        sign = 1 if change >= 0 else -1
        threshold = max(1.0, 5*stdev(rest))
        onset = next((t[j] for j in range(len(t)-1)
                      if min(sign*speed[j], sign*speed[j+1]) >= threshold), None)
        ticks = -20 if i % 2 == 0 else 20
        moves.append({
            "pair": i//2 + 1, "delta_ticks": ticks, "update_us": stamps[i],
            "gyro_z_deg": change, "gravity_separation_deg": angle(g0, g1),
            "gain_deg_per_tick": change/ticks, "bias_z_deg_s": bias,
            "rate_threshold_deg_s": threshold, "rate_onset_s": onset,
            "one_degree_s": sustained(t, [sign*x >= 1 for x in z], 0.1),
            "settling_s": sustained(t, [abs(x-change) <= 0.25 for x in z], 0.3),
            "peak_abs_rate_deg_s": max(map(abs, speed)),
        })
        curves.append((t, z))

    def direction(group):
        def middle(key):
            data = [m[key] for m in group]
            return median(data) if None not in data else None

        return {"mean_gyro_z_deg": mean(m["gyro_z_deg"] for m in group),
                "mean_gain_deg_per_tick": mean(m["gain_deg_per_tick"] for m in group),
                "median_rate_onset_s": middle("rate_onset_s"),
                "median_one_degree_s": middle("one_degree_s"),
                "median_settling_s": middle("settling_s")}

    off = edges[-1]
    if plot:
        draw(curves, plot)
    return {
        "moves": moves, "to_1500": direction(moves[::2]), "to_1520": direction(moves[1::2]),
        "return_vs_initial_gravity_deg": [
            angle(gravity(-0.7, -0.1), gravity(e+0.8, e+1.4)) for e in edges[1::2]],
        "after_cutoff_gravity_deg": angle(gravity(off-0.25, off), gravity(off+0.3, off+1)),
        "peak_after_cutoff_z_deg_s": max(map(abs, values(rates, off, off+1))),
        "last_dwell_us": (stamps[-1]-stamps[-2]) % (1 << 32),
    }


def draw(curves, path):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=(10.2, 4.1), layout="constrained")
    FigureCanvasAgg(fig)
    panels = fig.subplots(1, 2, sharey=True)
    fig.suptitle("Loaded tilt   /   Three round trips on PA7", weight="bold", color="#17334b")
    for i, ax in enumerate(panels):
        for j, (t, z) in enumerate(curves[i::2]):
            ax.plot(t, z, label=f"Pair {j+1}", color=["#007c77", "#c05720", "#5d51a2"][j], lw=2)
        ax.set(title=["1,520 → 1,500 ticks", "1,500 → 1,520 ticks"][i],
               xlabel="Seconds from first changed pulse", xlim=(0, 1.4))
        ax.axhline(0, color="#798a99", lw=0.8)
        ax.grid(alpha=0.18)
        ax.spines[["right", "top"]].set_visible(False)
    panels[0].set_ylabel("Gyro Z rotation from each start (°)")
    panels[0].legend(frameon=False, loc="lower right")
    fig.savefig(path, dpi=135)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    lines = args.capture.with_suffix(".events.txt").read_text().splitlines()
    events = [dict(part.split("=") for part in line.split()[1:]) for line in lines]
    data = measure(read_capture(args.capture), events, Calibration.from_file(args.calibration), args.plot)
    print(json.dumps(dict(capture=str(args.capture), calibration=str(args.calibration), **data),
                     indent=2, allow_nan=False))
