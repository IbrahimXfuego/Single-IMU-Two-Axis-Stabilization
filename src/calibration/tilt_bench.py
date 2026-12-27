"""Capture PA7 PWM events and IMU data on the same STM32 timebase."""
import argparse
import csv
from pathlib import Path
import time
import sys

from .imu_data import CSV_FIELDS, MPU6500, Calibration, parse_sample, temperature_c, timing


def frame_interval(start, end):
    elapsed = (end - start) % (1 << 32)
    phase = elapsed % 3030
    if min(phase, 3030 - phase) > 10:
        raise ValueError("Change outside frame boundary")
    return elapsed


def check_cutoff(step, off):
    """The first empty frame must follow a whole number of 3030-tick frames."""
    elapsed = (off - step) % (1 << 32)
    if not 3000000 <= elapsed < 3050000:
        raise ValueError("Unexpected step timeout")
    frame_interval(step, off)


def run(port, writer, events, calibration, action):
    """Run one command, or the full disconnected pin check. Fail closed."""
    paired = action in ("roundtrip", "roundtrip-check", "supervised")
    previous = None
    count = 0

    def read_for(seconds, expect=None):
        nonlocal previous, count
        deadline = time.monotonic() + seconds
        start_count = count
        while time.monotonic() < deadline:
            line = port.read_until(size=256)
            received_ns = time.time_ns()
            if not line:
                raise ValueError("UART stream stopped")
            if line.startswith(b"#"):
                message = line.decode("ascii").strip()
                print(message, flush=True)
                print(message, file=events, flush=True)
                if not message.startswith("# tilt="):
                    raise ValueError("Unexpected firmware restart or diagnostic")
                fields = dict(item.split("=") for item in message.split()[1:])
                if (fields["tilt"], int(fields["ticks"])) != expect or fields["ready"] != "1":
                    raise ValueError(f"Unexpected board state, expected {expect}")
                if action not in ("stop", "inspect") and fields.get("v") not in ("2", "3"):
                    raise ValueError("PA7 bench firmware v2 required before enabling PWM")
                if paired and fields.get("v") != "3":
                    raise ValueError("Return command requires PA7 bench firmware v3")
                if (fields.get("v") in ("2", "3") and fields["ticks"] == "0"
                        and fields.get("pa7") != "0"):
                    raise ValueError("PA7 low readback missing while PWM should be off")
                return int(fields["update_us"])
            packet = parse_sample(line)
            if len(packet) != 10 or packet[-1] != 0x70:
                raise ValueError("Expected MPU-6500 packets")
            sample = packet[:-1]
            dt, missed = ("", "") if previous is None else timing(previous, sample)
            if missed or (dt and dt > 50000):
                raise ValueError("Sample continuity lost")
            writer.writerow((*sample, received_ns, dt, missed, *calibration.corrected(sample),
                             temperature_c(sample[-1], MPU6500), MPU6500))
            previous = sample
            count += 1
        if expect:
            raise ValueError(f"No response for {expect}")
        if count - start_count < 2:
            raise ValueError("Insufficient samples")

    def command(name, event, ticks):
        port.write(f"!{name}\n".encode("ascii"))
        return read_for(0.6, (event, ticks))

    try:
        # Opening a live UART can leave a plausible nine-field suffix of
        # a ten-field packet. Synchronize on LF before parsing any counts.
        if action == "stop":
            port.write(b"!STOP\n")
        sync = port.read_until(size=256)
        if not sync.endswith(b"\n"):
            raise ValueError("Cannot synchronize to the UART stream")
        if action == "stop":
            if not sync.startswith(b"# tilt=off ticks=0 "):
                read_for(0.6, ("off", 0))
            else:
                print(sync.decode("ascii").strip(), file=events)
            command("INFO", "info", 0)
        else:
            read_for(0.6)
            initial = command("INFO", "info", 1520 if action in ("step", "roundtrip") else 0)
            if action == "roundtrip-check":
                command("BACK", "rejected", 0)
            if action == "disconnected-check":
                command("STEP", "rejected", 0)
            if action in ("hold", "disconnected-check", "roundtrip-check", "supervised"):
                initial = command("HOLD", "hold", 1520)
                read_for(1.5)
                command("INFO", "info", 1520)
            if action == "supervised":
                import select
                print("Reference active. Enter GO after steady power-up, or STOP to abort.", flush=True)
                deadline = time.monotonic() + 50
                while time.monotonic() < deadline:
                    read_for(0.2)
                    if select.select([sys.stdin], [], [], 0)[0]:
                        if sys.stdin.readline().strip() != "GO":
                            raise ValueError("Operator cancelled")
                        break
                else:
                    raise ValueError("No operator confirmation")
                if command("INFO", "info", 1520) != initial:
                    raise ValueError("Reference changed at startup")
                read_for(0.6)
            if paired:
                read_for(0.8)
                last = initial
                for index in range(3):
                    step = command("STEP", "step", 1500)
                    elapsed = frame_interval(last, step)
                    if not 1000000 <= elapsed < (60000000 if index == 0 else 3000000):
                        raise ValueError("Unexpected hold duration")
                    read_for(1.7)
                    last = command("BACK", "back", 1520)
                    if not 1000000 <= frame_interval(step, last) < 3000000:
                        raise ValueError("Unexpected step duration")
                    if index < 2:
                        read_for(1.7)
                if action == "roundtrip-check":
                    read_for(1.2)
                    command("STEP", "rejected", 1520)
                off = read_for(3.6, ("timeout", 0))
                check_cutoff(last, off)
                command("INFO", "info", 0)
            elif action in ("step", "disconnected-check"):
                read_for(0.8)
                step = command("STEP", "step", 1500)
                off = read_for(3.6, ("timeout", 0))
                check_cutoff(step, off)
                command("INFO", "info", 0)
        read_for(1.2 if paired or action in ("step", "disconnected-check") else 0.4)
    except BaseException:
        if action != "inspect":
            port.write(b"!STOP\n")
        raise
    return count


def main():
    import serial
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("output", type=Path, help="New CSV path, events go beside it")
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--action", default="inspect",
                        choices=("inspect", "disconnected-check", "hold", "step", "stop",
                                 "roundtrip-check", "roundtrip", "supervised"),
                        help="Both checks emit PWM with PA7 disconnected. Roundtrip performs three pairs.")
    args = parser.parse_args()
    if args.action == "supervised" and (not sys.stdin.isatty() or sys.platform != "linux"):
        parser.error("Supervised capture needs an interactive Linux terminal")
    calibration = Calibration.from_file(args.calibration)
    if calibration.sensor_model != MPU6500:
        parser.error("MPU-6500 calibration required")
    with args.output.open("x", newline="") as output, \
            args.output.with_suffix(".events.txt").open("x") as events, \
            serial.Serial(args.port, 115200, timeout=0.2, write_timeout=0.3, exclusive=True) as port:
        writer = csv.writer(output)
        writer.writerow(CSV_FIELDS)
        count = run(port, writer, events, calibration, args.action)
    print(f"Saved {count} samples to {args.output}")


if __name__ == "__main__":
    main()
