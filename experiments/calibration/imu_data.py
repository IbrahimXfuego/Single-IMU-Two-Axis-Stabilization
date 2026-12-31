"""MPU-6050 and MPU-6500 stream format and calibration units."""
from dataclasses import dataclass
import json
import math
from pathlib import Path

AXES = "xyz"
MPU6050 = "MPU-6050"
MPU6500 = "MPU-6500"
MODELS_BY_ID = {0x68: MPU6050, 0x70: MPU6500}
CALIBRATION_FORMATS = {MPU6050: "mpu6050_raw_v1", MPU6500: "mpu6500_raw_v1"}
ACCEL_COUNTS_PER_G = 16384.0
GYRO_COUNTS_PER_DPS = 131.0
STANDARD_GRAVITY = 9.80665
COUNTER_MASK = (1 << 32) - 1
RAW_FIELDS = (
    "sequence", "mcu_us",
    *(f"accel_{axis}_counts" for axis in AXES),
    *(f"gyro_{axis}_counts" for axis in AXES),
    "temperature_counts",
)
CSV_FIELDS = (
    *RAW_FIELDS, "host_received_unix_ns", "interval_us", "missed_samples",
    *(f"accel_{axis}_m_s2" for axis in AXES),
    *(f"gyro_{axis}_deg_s" for axis in AXES),
    "temperature_c", "sensor_model",
)


@dataclass(frozen=True)
class Calibration:
    gyro_bias_deg_s: tuple[float, ...] | None = None
    accel_offset_g: tuple[float, ...] | None = None
    accel_scale: tuple[float, ...] | None = None
    sensor_model: str | None = None

    @classmethod
    def from_file(cls, path: Path) -> "Calibration":
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            raise ValueError("Unsupported calibration format")
        file_format = data.pop("format", None)
        model = next((model for model, name in CALIBRATION_FORMATS.items()
                      if name == file_format), None)
        if model is None:
            raise ValueError("Unsupported calibration format")
        for field in ("gyro_bias_deg_s", "accel_offset_g", "accel_scale"):
            values = data.get(field)
            if values is not None:
                if (
                    not isinstance(values, list) or len(values) != 3
                    or not all(type(value) in (int, float) and math.isfinite(value)
                               for value in values)
                ):
                    raise ValueError(f"Invalid calibration field {field}")
                data[field] = tuple(values)
        if (data.get("accel_offset_g") is None) != (data.get("accel_scale") is None):
            raise ValueError("Accelerometer offsets and scales are required together")
        if any(value <= 0 for value in data.get("accel_scale") or ()):
            raise ValueError("Accelerometer scale factors must be positive")
        return cls(sensor_model=model, **data)

    def corrected(self, counts: tuple[int, ...]) -> tuple[float | str, ...]:
        accel_counts = counts[2:5]
        gyro_counts = counts[5:8]
        accel = ("", "", "")
        gyro = ("", "", "")
        if self.accel_offset_g is not None and self.accel_scale is not None:
            accel = tuple(
                (raw / ACCEL_COUNTS_PER_G - offset) * scale * STANDARD_GRAVITY
                for raw, offset, scale in zip(
                    accel_counts, self.accel_offset_g, self.accel_scale, strict=True
                )
            )
        if self.gyro_bias_deg_s is not None:
            gyro = tuple(
                raw / GYRO_COUNTS_PER_DPS - bias
                for raw, bias in zip(gyro_counts, self.gyro_bias_deg_s, strict=True)
            )
        return (*accel, *gyro)


def parse_sample(line: bytes) -> tuple[int, ...]:
    values = tuple(int(part) for part in line.split(b","))
    if (
        len(values) not in (len(RAW_FIELDS), len(RAW_FIELDS) + 1)
        or any(not 0 <= value <= COUNTER_MASK for value in values[:2])
        or any(not -32768 <= value <= 32767 for value in values[2:len(RAW_FIELDS)])
        or (len(values) > len(RAW_FIELDS) and values[-1] not in MODELS_BY_ID)
    ):
        raise ValueError("Invalid IMU data row")
    return values


def timing(previous: tuple[int, ...], current: tuple[int, ...]) -> tuple[int, int]:
    steps = (current[0] - previous[0]) & COUNTER_MASK
    delta_us = (current[1] - previous[1]) & COUNTER_MASK
    if not (0 < steps < (1 << 31) and 0 < delta_us < (1 << 31)):
        raise ValueError("Stream restarted or sample order is invalid")
    return delta_us, steps - 1


def temperature_c(counts: int, sensor_model: str = MPU6050) -> float:
    if sensor_model == MPU6500:
        return counts / 333.87 + 21.0
    return counts / 340.0 + 36.53
