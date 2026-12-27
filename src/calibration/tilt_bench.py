"""Capture PA7 PWM events and IMU data on the same STM32 timebase."""
import argparse
import csv
from pathlib import Path
import time

from .imu_data import CSV_FIELDS, MPU6500, Calibration, parse_sample, temperature_c, timing


def run(port, writer, events, calibration, action):
    """Run one command, or the full disconnected pin check. Fail closed."""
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
            command("INFO", "info", 1520 if action == "step" else 0)
            if action == "disconnected-check":
                command("STEP", "rejected", 0)
            if action in ("hold", "disconnected-check"):
                command("HOLD", "hold", 1520)
                read_for(1.5)
                command("INFO", "info", 1520)
            if action in ("step", "disconnected-check"):
                read_for(0.8)
                step = command("STEP", "step", 1500)
                off = read_for(3.6, ("timeout", 0))
                if not 3000000 <= (off - step) % (1 << 32) < 3050000:
                    raise ValueError("Unexpected step timeout")
                command("INFO", "info", 0)
        read_for(0.4)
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
                        choices=("inspect", "disconnected-check", "hold", "step", "stop"),
                        help="Disconnected check emits PWM. Hold leaves 1520 active for up to 60 s.")
    args = parser.parse_args()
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
