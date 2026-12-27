"""Plot one complete fixed/feedback pair on their own MCU time axes."""
import argparse
from pathlib import Path

from .analyze_tilt_loop import audit, pose
from .calibrate import read_capture
from .imu_data import Calibration


def compare(fixed, feedback, calibration, window, output):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    fig = Figure(figsize=(10, 6), dpi=140)
    FigureCanvasAgg(fig)
    angle, command = fig.subplots(2, 1, sharex=True, height_ratios=[2, 1])
    fig.subplots_adjust(left=.105, right=.966, top=.79, bottom=.16, hspace=.22)
    fig.text(.105, .925, "Tilt error with the same folded paper", fontsize=19,
             color="#172d45", weight="bold")
    start, end = window
    fig.text(.105, .865, f"One manual trial per mode   /   Shading shows the {start:g}–{end:g} s hold"
             "   /   Lower absolute error is better", fontsize=10, color="#445466")
    for ax in (angle, command):
        ax.axvspan(start, end, color="#e4f1ef", lw=0)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        ax.grid(axis="y", color="#ced8e2", lw=.6)
        ax.tick_params(length=0, pad=6, colors="#405368", labelsize=9)
    for path, mode, name, color in ((fixed, 4, "Fixed", "#ad501d"),
                                     (feedback, 5, "Feedback", "#006b83")):
        report, rows, t, z, ticks = audit(read_capture(path), calibration)
        if report["mode"] != mode:
            raise ValueError(f"Wrong mode for {name}")
        hold = pose(rows, t, z, ticks, start, end)
        angle.plot(t, z, lw=1.5, color=color,
                   label=f"{name}    {hold['rms_deg']:.3f}° RMS in hold")
        command.step(t, ticks, where="post", lw=1.5, color=color,
                     linestyle="--" if mode == 4 else "-", zorder=6-mode)
    angle.legend(frameon=False, loc="lower right", fontsize=10)
    angle.set_ylabel("Payload tilt error (°)", color="#172d45")
    command.set_ylabel("PA7 (ticks)", color="#172d45")
    command.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
    command.ticklabel_format(axis="y", useOffset=False)
    command.set_xlabel("Seconds from start of timed mode", color="#172d45")
    command.set_xlim(0, 35)
    fig.text(.105, .035, "MPU-6500 on tilt horn   •   Separate insertions at different times"
             "   •   Base angle was not independently measured", color="#445466", fontsize=9)
    fig.savefig(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixed", type=Path)
    parser.add_argument("feedback", type=Path)
    parser.add_argument("--calibration", required=True, type=Path)
    parser.add_argument("--hold", type=float, nargs=2, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compare(args.fixed, args.feedback, Calibration.from_file(args.calibration),
            args.hold, args.output)
