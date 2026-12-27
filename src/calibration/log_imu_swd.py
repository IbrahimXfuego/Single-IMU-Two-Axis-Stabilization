"""Read the running STM32 IMU diagnostic ring over OpenOCD SWD."""
import argparse
import csv
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

from .imu_data import CSV_FIELDS, MPU6500, Calibration, temperature_c, timing

CAPACITY = 256
RECORD = struct.Struct("<II7hH")
SYMBOLS = ("imu_ring", "imu_published", "imu_identity", "imu_ready", "imu_errors")


class OpenOCD:
    def __init__(self, connection):
        self.connection = connection
        self.stream = connection.makefile("rb")

    def read_words(self, address, count):
        self.connection.sendall(f"read_memory 0x{address:x} 32 {count}\x1a".encode())
        response = bytearray()
        while True:
            char = self.stream.read(1)
            if char == b"\x1a":
                break
            if not char:
                raise OSError("OpenOCD disconnected")
            response.extend(char)
        try:
            words = [int(value, 0) for value in response.decode().split()]
        except ValueError as error:
            raise OSError(f"OpenOCD memory read failed: {response.decode(errors='replace')}") from error
        if len(words) != count:
            raise OSError(f"Expected {count} words, received {len(words)}")
        return words


def addresses(nm, elf):
    output = subprocess.check_output([str(nm), "--defined-only", str(elf)], text=True)
    symbols = {parts[-1]: int(parts[0], 16) for line in output.splitlines()
               if len(parts := line.split()) == 3 and parts[-1] in SYMBOLS}
    if set(symbols) != set(SYMBOLS):
        raise ValueError("ELF is missing SWD diagnostic symbols; build imu_swd")
    return symbols


def capture(debug, symbols, writer, calibration, duration):
    def value(name):
        return debug.read_words(symbols[name], 1)[0]

    deadline = time.monotonic() + 10
    while value("imu_ready") != 1 or value("imu_identity") != 0x70:
        if time.monotonic() > deadline:
            raise ValueError(f"IMU initialization not verified; WHO_AM_I=0x{value('imu_identity'):02x}")
        time.sleep(0.1)
    print("I2C 0x68, WHO_AM_I 0x70, configuration readback passed")
    initial_errors = value("imu_errors")
    cursor = value("imu_published")
    first = previous = None
    saved = lost = 0
    deadline = time.monotonic() + duration + 10
    while time.monotonic() < deadline:
        if value("imu_ready") != 1 or value("imu_identity") != 0x70:
            raise ValueError("IMU lost readiness during capture")
        published = value("imu_published")
        if not 0 <= published - cursor < CAPACITY:
            raise ValueError("SWD ring overflow or target reset; samples cannot be recovered")
        count = min(published - cursor, 32, CAPACITY - cursor % CAPACITY)
        if not count:
            time.sleep(0.025)
            continue
        address = symbols["imu_ring"] + (cursor % CAPACITY) * RECORD.size
        words = debug.read_words(address, count * RECORD.size // 4)
        received_ns = time.time_ns()
        # Reject data if the producer could have overwritten any slot while reading it.
        after = value("imu_published")
        if after < published or after - cursor >= CAPACITY:
            raise ValueError("SWD ring overwritten during memory read")
        data = struct.pack(f"<{len(words)}I", *words)
        for record in RECORD.iter_unpack(data):
            sample = record[:-1]
            if first is None:
                first = sample[1]
            interval, missed = timing(previous, sample) if previous is not None else ("", 0)
            writer.writerow((*sample, received_ns, interval, missed,
                             *calibration.corrected(sample), temperature_c(sample[-1], MPU6500), MPU6500))
            previous = sample
            saved += 1
            lost += missed
            if ((sample[1] - first) & 0xffffffff) >= duration * 1_000_000:
                print(f"Saved {saved} samples; sequence gaps={lost}; "
                      f"firmware read errors={value('imu_errors') - initial_errors}")
                return
        cursor += count
    raise ValueError("Timed out before collecting the requested MCU duration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=float, default=15)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--elf", type=Path, default=Path(
        "firmware/stm32/imu_diagnostic/.pio/build/imu_swd/firmware.elf"))
    parser.add_argument("--platformio-home", type=Path,
                        default=Path(os.environ.get("PLATFORMIO_CORE_DIR", Path.home() / ".platformio")))
    args = parser.parse_args()
    if not 0 < args.seconds <= 3600:
        parser.error("--seconds must be between 0 and 3600")
    packages = args.platformio_home / "packages"
    openocd = packages / "tool-openocd"
    exe = ".exe" if os.name == "nt" else ""
    try:
        calibration = Calibration.from_file(args.calibration)
        if calibration.sensor_model != MPU6500:
            raise ValueError("SWD diagnostic requires the MPU-6500 calibration")
        symbols = addresses(packages / "toolchain-gccarmnoneeabi/bin" / f"arm-none-eabi-nm{exe}", args.elf)
        command = [str(openocd / "bin" / f"openocd{exe}"), "-s", str(openocd / "openocd/scripts"),
                   "-f", "interface/stlink.cfg", "-f", "target/stm32f1x.cfg",
                   "-c", "adapter speed 1000; bindto 127.0.0.1; tcl_port 6671; telnet_port disabled; gdb_port disabled; init"]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(CSV_FIELDS)
            with subprocess.Popen(command) as process:
                try:
                    deadline = time.monotonic() + 8
                    while True:
                        if process.poll() is not None or time.monotonic() > deadline:
                            raise OSError("OpenOCD could not connect to ST-Link/target")
                        try:
                            connection = socket.create_connection(("127.0.0.1", 6671), timeout=3)
                            break
                        except OSError:
                            time.sleep(0.1)
                    with connection:
                        capture(OpenOCD(connection), symbols, writer, calibration, args.seconds)
                finally:
                    process.terminate()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"SWD capture failed: {error}. Any partial CSV is preserved; do not treat it as a completed run.\n")


if __name__ == "__main__":
    main()
