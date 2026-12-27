"""Supervised tilt-only capture. Default mode never enables PWM."""
import argparse
import csv
from pathlib import Path
import select
import sys
import time

from .imu_data import CSV_FIELDS, MPU6500, Calibration, parse_sample, temperature_c, timing

FIELDS = CSV_FIELDS + ("mode", "angle_mdeg", "requested_ticks", "active_ticks",
                       "update_us", "pa7")
MODES = {"shadow": (3, b"!TEST\n"), "fixed": (4, b"!FIXD\n"), "feedback": (5, b"!LOOP\n")}


def capture(port, writer, events, calibration, action):
    target, start = MODES[action]
    powered = action != "shadow"
    previous = None
    count = 0
    stage = "idle"
    deadline = time.monotonic() + 4
    sync = port.read_until(size=256)
    if not sync.endswith(b"\n"):
        raise ValueError("No stream")
    while time.monotonic() < deadline:
        line = port.read_until(size=256)
        received = time.time_ns()
        if not line.endswith(b"\n"):
            raise ValueError("Incomplete telemetry")
        if line.startswith(b"#"):
            print(line.decode().strip(), file=events, flush=True)
            if stage == "running" and line == b"# loop=timeout\n":
                stage = "verify"
                deadline = time.monotonic() + 2
                continue
            raise ValueError(line.decode().strip())
        parts = line.strip().split(b",")
        if len(parts) != 16:
            raise ValueError("Expected tilt loop telemetry")
        raw = parse_sample(b",".join(parts[:10]))
        if raw[-1] != 112:
            raise ValueError("Wrong IMU identity")
        sample = raw[:-1]
        mode, angle, req, pwm, stamp, pin = map(int, parts[10:])
        dt, missed = ("", "") if previous is None else timing(previous, sample)
        writer.writerow((*sample, received, dt, missed, *calibration.corrected(sample),
                         temperature_c(sample[-1], MPU6500), MPU6500,
                         mode, angle, req, pwm, stamp, pin))
        previous = sample
        count += 1
        if missed or (dt and dt > 50000):
            raise ValueError("Timing discontinuity")
        if pwm and (not powered or not 1500 <= pwm <= 1520):
            raise ValueError("Unsafe output")
        if (not pwm and pin) or (mode == 4 and pwm != 1510) or (mode == 5 and pwm != req):
            raise ValueError("Output mismatch")
        if stage == "idle":
            if mode or pwm:
                raise ValueError("Expected idle")
            if count >= 40:
                port.write(b"!CENT\n" if powered else start)
                stage = "centering" if powered else "zero"
                deadline = time.monotonic() + 5
        elif stage == "centering":
            if mode == 1 and pwm == 1510:
                stage = "waiting"
                deadline = time.monotonic() + 50
                print("CENTER 1510 confirmed. GO after steady power-up.", flush=True)
        elif stage == "waiting":
            if mode != 1 or pwm != 1510:
                raise ValueError("Reference lost")
            if select.select([sys.stdin], [], [], 0)[0]:
                if sys.stdin.readline().strip() != "GO":
                    raise ValueError("Cancelled")
                port.write(start)
                stage = "zero"
                deadline = time.monotonic() + 5
        elif stage == "zero":
            if mode == 2:
                stage = "calibrating"
                print("ZEROING — stay still", flush=True)
        elif stage == "calibrating":
            if mode == target:
                stage = "running"
                deadline = time.monotonic() + 38
                print("RUNNING", action, "at", sample[1], flush=True)
            elif mode != 2:
                raise ValueError("Unexpected mode")
        elif stage == "running":
            if mode != target or not 1500 <= req <= 1520:
                raise ValueError("Unexpected control state")
            if powered and select.select([sys.stdin], [], [], 0)[0]:
                raise ValueError("Operator stop")
        elif stage == "verify":
            if mode != 0 or pwm or pin:
                raise ValueError("Output still active")
            print("OFF confirmed, samples:", count, flush=True)
            return
    raise ValueError("Timeout in " + stage)


def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("output", type=Path)
    parser.add_argument("--action", choices=MODES, default="shadow")
    parser.add_argument("--calibration", type=Path, required=True)
    args = parser.parse_args()
    if args.action != "shadow" and not sys.stdin.isatty():
        parser.error("Powered runs require an interactive terminal")
    cal = Calibration.from_file(args.calibration)
    if cal.sensor_model != MPU6500:
        parser.error("MPU-6500 calibration required")
    with args.output.open("x", newline="", buffering=1) as f, \
            args.output.with_suffix(".events.txt").open("x") as events, \
            serial.Serial(args.port, 115200, timeout=0.3, write_timeout=0.3, exclusive=True) as port:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        try:
            capture(port, writer, events, cal, args.action)
        except BaseException as exc:
            port.write(b"!STOP\n")
            print(f"# host_abort={type(exc).__name__} {exc}", file=events, flush=True)
            raise


if __name__ == "__main__":
    main()
