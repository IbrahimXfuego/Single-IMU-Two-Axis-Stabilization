"""Summarize a raw IMU capture and optionally generate diagnostic plots."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean, median, stdev, variance

from .calibrate import capture_model, gyro_axes, read_capture
from .imu_data import (
    ACCEL_COUNTS_PER_G, AXES, RAW_FIELDS, STANDARD_GRAVITY, Calibration, temperature_c, timing,
)


def statistics(values: list[float]) -> dict[str, float]:
    return {
        "mean": mean(values),
        "std": stdev(values),
        "variance": variance(values),
        "peak_to_peak": max(values) - min(values),
    }


def integrate(rates: list[float], intervals_s: list[float], usable: list[bool]) -> list[float]:
    angles = [0.0]
    for index, (interval, continuous) in enumerate(zip(intervals_s, usable, strict=True), 1):
        if not continuous or not math.isfinite(angles[-1]):
            angles.append(math.nan)
            continue
        angles.append(angles[-1] + (rates[index - 1] + rates[index]) * interval / 2)
    return angles


def analyze(rows: list[dict[str, str]], calibration: Calibration) -> tuple[dict, dict]:
    sensor_model = capture_model(rows)
    if calibration.sensor_model not in (None, sensor_model):
        raise ValueError(f"Calibration is for {calibration.sensor_model}, capture is {sensor_model}")
    packets = [tuple(int(row[field]) for field in RAW_FIELDS) for row in rows]
    steps = [timing(previous, current) for previous, current in zip(packets, packets[1:])]
    intervals_us, gaps = zip(*steps)
    typical_interval = median(intervals_us)
    intervals_s = [interval / 1e6 for interval in intervals_us]
    usable = [gap == 0 and interval < 2 * typical_interval
              for interval, gap in steps]
    elapsed = [0.0]
    for interval in intervals_s:
        elapsed.append(elapsed[-1] + interval)
    rates = gyro_axes(rows)
    temperature = [temperature_c(packet[-1], sensor_model) for packet in packets]
    raw_accel = [[packet[index] / ACCEL_COUNTS_PER_G * STANDARD_GRAVITY
                  for packet in packets] for index in range(2, 5)]
    corrected = [calibration.corrected(packet) for packet in packets]
    corrected_accel = None
    corrected_rates = None
    if calibration.accel_scale is not None:
        corrected_accel = list(zip(*(sample[:3] for sample in corrected)))
    if calibration.gyro_bias_deg_s is not None:
        corrected_rates = list(zip(*(sample[3:] for sample in corrected)))

    summary = {
        "sensor_model": sensor_model,
        "sample_count": len(packets),
        "duration_s": elapsed[-1],
        "observed_sample_rate_hz": len(steps) / elapsed[-1],
        "interval_us": dict(
            statistics(list(intervals_us)) if len(steps) > 1 else {},
            min=min(intervals_us), median=typical_interval, max=max(intervals_us),
        ),
        "sequence_gaps": sum(gaps),
        "irregular_intervals": usable.count(False),
        "clipped_counts": {
            field: sum(packet[index] in (-32768, 32767) for packet in packets)
            for index, field in enumerate(RAW_FIELDS[2:8], 2)
        },
        "raw_gyro_deg_s": dict(zip(AXES, map(statistics, rates), strict=True)),
        "raw_specific_force_norm_m_s2": mean(math.hypot(*sample) for sample in zip(*raw_accel)),
        "temperature_c": {"min": min(temperature), "max": max(temperature)},
    }
    if corrected_rates is not None:
        summary["corrected_gyro_deg_s"] = dict(
            zip(AXES, map(statistics, corrected_rates), strict=True)
        )
    if corrected_accel is not None:
        summary["corrected_specific_force_norm_m_s2"] = mean(
            math.hypot(*sample) for sample in zip(*corrected_accel)
        )
    series = {
        "elapsed": elapsed,
        "intervals_us": intervals_us,
        "intervals_s": intervals_s,
        "usable": usable,
        "rates": rates,
        "corrected_rates": corrected_rates,
        "raw_accel": raw_accel,
        "corrected_accel": corrected_accel,
        "temperature": temperature,
    }
    return summary, series


def plot(series: dict, destination: Path, title: str) -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    fig = Figure(figsize=(14, 13), layout="constrained")
    FigureCanvasAgg(fig)
    fig.suptitle(title)
    panels = fig.subplots(4, 2).ravel()
    elapsed = series["elapsed"]
    corrected = series["corrected_rates"]
    corrected_accel = series["corrected_accel"]
    for index, axis in enumerate(AXES):
        color = f"C{index}"
        raw = series["rates"][index]
        panels[0].plot(elapsed, raw, color=color, label=axis.upper())
        panels[1].plot(
            elapsed, raw if corrected is None else corrected[index],
            color=color, label=axis.upper(),
        )
        panels[2].plot(elapsed, series["raw_accel"][index], color=color, label=f"{axis} raw")
        if corrected_accel is not None:
            panels[2].plot(elapsed, corrected_accel[index], "--",
                           color=color, label=f"{axis} corrected")
        panels[3].plot(elapsed, integrate(raw, series["intervals_s"], series["usable"]),
                       color=color, label=f"{axis} raw")
        if corrected is not None:
            panels[3].plot(
                elapsed, integrate(corrected[index], series["intervals_s"], series["usable"]),
                "--", color=color, label=f"{axis} corrected",
            )
        average = mean(raw)
        panels[5].hist([value - average for value in raw], bins=30, histtype="step",
                       color=color, label=axis.upper())
        temperature = series["temperature"]
        for start in range(0, len(raw) - 99, 100):
            stop = start + 100
            panels[6].scatter(mean(temperature[start:stop]), mean(raw[start:stop]), s=8,
                              color=color, label=axis.upper() if start == 0 else None)

    panels[4].hist([interval / 1000 for interval in series["intervals_us"]], bins=30)
    panels[7].plot(elapsed, series["temperature"])
    labels = (
        ("Raw gyroscope", "Elapsed time (s)", "Rate (°/s)"),
        ("Corrected gyroscope" if corrected is not None else "Gyroscope (raw, no bias supplied)",
         "Elapsed time (s)", "Rate (°/s)"),
        ("Specific force", "Elapsed time (s)", "Specific force (m/s²)"),
        ("Relative angles (until first timing gap)", "Elapsed time (s)", "Angle (°)"),
        ("Observed sampling intervals", "Interval (ms)", "Samples"),
        ("Gyroscope deviations from run mean", "Rate deviation (°/s)", "Samples"),
        ("100-sample means (bias proxy for stationary runs)", "Sensor temperature (°C)", "Rate (°/s)"),
        ("Temperature over time", "Elapsed time (s)", "Sensor temperature (°C)"),
    )
    for panel, (name, x_label, y_label) in zip(panels, labels, strict=True):
        panel.set(title=name, xlabel=x_label, ylabel=y_label)
        if panel.get_legend_handles_labels()[0]:
            panel.legend()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--origin", required=True, choices=("measured", "synthetic"))
    args = parser.parse_args()
    try:
        calibration = Calibration.from_file(args.calibration) if args.calibration else Calibration()
        summary, series = analyze(read_capture(args.capture), calibration)
        if args.plot:
            plot(series, args.plot, f"{summary['sensor_model']} · {args.capture.stem} · {args.origin}")
    except (OSError, ImportError, TypeError, ValueError) as error:
        parser.exit(1, f"Analysis failed: {error}\n")
    print(json.dumps({"origin": args.origin, **summary}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
