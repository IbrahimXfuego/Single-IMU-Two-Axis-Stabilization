"""Compare two measured PA7 shutdowns with the same time windows and scale."""
import argparse
import json
from pathlib import Path
from statistics import mean

from .analyze import analyze, integrate
from .analyze_tilt_step import signed_seconds, step_response
from .calibrate import read_capture
from .imu_data import Calibration
from .manual_tilt import angle


def cutoff(path, calibration):
    rows = read_capture(path)
    lines = path.with_suffix(".events.txt").read_text().splitlines()
    events = [dict(field.split("=") for field in line.split()[1:]) for line in lines]
    step = step_response(rows, events, calibration)
    if step["dominant_axis"] != "Z":
        raise ValueError("This comparison assumes tilt about sensor Z")
    origin = int(events[2]["update_us"])
    times = [signed_seconds(int(row["mcu_us"]), origin) for row in rows]
    if times[-1] < 0.42:
        raise ValueError("Need 420 ms after cutoff")
    _, series = analyze(rows, calibration)

    def average(axis, lo, hi):
        return mean(v for t, v in zip(times, axis, strict=True) if lo <= t < hi)

    before, after = (-0.25, 0), (0.30, 0.42)
    rates = series["corrected_rates"][2]
    # Match the step report's pre-command baseline, well before pulse cutoff.
    bias = average(rates, -step["timeout_s"]-1.2, -step["timeout_s"]-0.1)
    gyro = integrate([v-bias for v in rates], series["intervals_s"], series["usable"])
    zero = average(gyro, *before)
    force = [[average(axis, *window) for axis in series["corrected_accel"]]
             for window in (before, after)]
    elapsed = (origin - step["step_update_us"]) % (1 << 32)
    result = {
        "capture": str(path),
        "step_to_cutoff_us": elapsed,
        "elapsed_modulo_3030_ticks": elapsed % 3030,
        "gyro_z_change_deg": average(gyro, *after) - zero,
        "gravity_direction_change_deg": angle(*force),
        "samples_after_in_window": sum(after[0] <= t < after[1] for t in times),
    }
    return result, [(t*1000, v-zero) for t, v in zip(times, gyro) if -0.25 <= t <= 0.42]


def main():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    parser.add_argument("--plot", required=True, type=Path)
    args = parser.parse_args()
    calibration = Calibration.from_file(args.calibration)
    fig = Figure(figsize=(9, 4.5), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.axvline(0, color="#667887", lw=1.2, ls="--")
    ax.text(8, 9.3, "PWM off", fontsize=10, color="#536474")
    ax.axvspan(300, 420, color="#edf3f8")
    reports = []
    for path, name, color in [(args.original, "Original", "#b3471c"),
                              (args.revised, "Revised", "#007973")]:
        result, trace = cutoff(path, calibration)
        reports.append(result)
        ax.plot(*zip(*trace), lw=2.5, color=color, marker=".", ms=4, label=name)
        ax.text(355, result["gyro_z_change_deg"] + 0.45,
                f"{result['gyro_z_change_deg']:+.2f}°", color=color, weight="bold", ha="center")
    ax.set(xlabel="Time from PWM cutoff (ms)", ylabel="Change in Z angle (°)",
           xlim=(-250, 420), ylim=(-0.8, 10.1))
    ax.set_title("Tilt after the last pulse   /   Same 1,520 → 1,500 tick command",
                 size=14, loc="left", color="#16334a", pad=14, weight="bold")
    ax.grid(axis="y", alpha=0.24)
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(args.plot, dpi=140)
    print(json.dumps({"calibration": str(args.calibration), "baseline_ms": [-250, 0],
                      "comparison_ms": [300, 420], "runs": reports}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
