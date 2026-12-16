# Phase 1 MPU6050 calibration

## Measurement model

The gyroscope measures angular rate about its three body axes. At rest, the true rate is approximately zero at this sensor's resolution. Let `omega_measured` be a reading in degrees per second (°/s) and `bias` its stationary mean on the same axis. Use `omega_corrected = omega_measured - bias`. The remaining random noise and time- or temperature-dependent bias can still accumulate into drift.

The accelerometer measures specific force, modeled as body-frame translational acceleration minus gravity. A stationary surface supplies a support force opposite gravity, so a stationary sensor sees approximately one standard gravity in magnitude (9.80665 m/s²). With a positive axis pointing up, its stationary signed reading should be approximately +1 g. With that axis pointing down, it should be approximately −1 g.

For each axis, let `r_plus` and `r_minus` be the measured mean in g on the positive and negative faces. Estimate the offset `b = (r_plus + r_minus) / 2` in g and the dimensionless scale correction `s = 2 / (r_plus - r_minus)`. Apply `a_corrected = (a_raw - b) * s * 9.80665` in m/s². This diagonal model assumes well-aligned static poses, stable temperature, and negligible cross-axis coupling. Local gravity and fixture alignment affect the fit.

## Sensor configuration and timing

| Register | Value | Purpose |
| --- | --- | --- |
| `WHO_AM_I` (`0x75`) | `0x68` or `0x70` | Verify the model separately from the I²C address |
| `PWR_MGMT_1` (`0x6B`) | reset, then `0x01` | Wake and select gyro PLL clock |
| `PWR_MGMT_2` (`0x6C`) | `0x00` | Enable all axes |
| `CONFIG` (`0x1A`) | `0x03` | Digital low-pass filter, about 44 Hz accelerometer and 42 Hz gyro |
| `SMPLRT_DIV` (`0x19`) | `0x09` | 1 kHz internal rate divided by 10, nominal 100 Hz |
| `GYRO_CONFIG` (`0x1B`) | `0x00` | ±250 °/s, nominal 131 counts per °/s |
| `ACCEL_CONFIG` (`0x1C`) | `0x00` | ±2 g, nominal 16,384 counts per g |
| `INT_PIN_CFG` / `INT_ENABLE` | `0x00` / `0x01` | Enable the polled data-ready status |

The bandwidths in the table apply to the MPU-6050. The firmware also supports the MPU-6500 signature, `WHO_AM_I=0x70`, with the same acceleration and gyro ranges and a model-specific accelerometer filter (`ACCEL_CONFIG2` at `0x1D` set to `0x03`, 41 Hz). The logger records the sensor model and applies its die-temperature conversion. The MPU-6500 conversion is raw counts divided by 333.87 plus 21 °C. [MPU-6500 register map](https://www.dessy.ru/include/images/ware/pdf/m/MPU-6500-Register-Map.pdf) · [Product specification](https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/mpu-6500-datasheet2.pdf#page=12)

The raw values are signed 16-bit counts. One count is about 0.00763 °/s or 0.0000610 g at these ranges. This is the quantization step. Effective resolution depends on noise. Higher ranges accommodate faster or larger motion with fewer counts per physical unit. Inspect the report's clipping counts before accepting a run.

At 100 Hz the nominal interval is 10 ms and the Nyquist frequency is 50 Hz. The sensor's low-pass filter attenuates high-frequency motion and noise that can alias into lower frequencies. Its attenuation is gradual. The ESP8266 checks data-ready on an approximately 1 ms polling schedule. Its timestamp records when it observed the ready flag and includes polling and I²C timing uncertainty. Each successful sample carries a sequence number. Failed reads can produce sequence gaps, and missed sensor updates can also appear as long intervals without a sequence gap. The laptop's Unix timestamp measures receipt. It cannot establish end-to-end latency without clock synchronization. See the [manufacturer register map](https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Register-Map.pdf#page=13).

## Bench procedure

1. Check the [wiring](../../hardware/phase1_bom.md) and use a USB data cable. Run `python -m serial.tools.list_ports -v`. On Linux, if the device appears but access is denied, check its owning group and your session's group membership. A Linux user added to `dialout` usually needs to sign out and back in.
2. Upload the scanner in PlatformIO and verify repeatable acknowledgement. Upload `imu_stream` and confirm the identity and a clean stream. At rest, expect roughly one g across the three acceleration channels and angular rates near zero. Gently tilt the sensor and check that gravity shifts between axes. Rotate it briefly and check that the corresponding gyro channel responds.
3. Leave the module still on a stable surface. Start after the readings settle, record the warm-up time, and capture at least 15 seconds for bias fitting. Capture an independent check run. Repeat stationary captures at different operating times and temperatures before interpreting the temperature plot. Record room conditions if available. The reported temperature is the sensor die estimate.
4. For six-face calibration, hold each marked sensor axis vertically up and down in order `X+, X−, Y+, Y−, Z+, Z−`. Use the raw sign and magnitude to verify the sensor's axis markings. Wait for the sensor and cable to settle at every pose, then collect at least 10 seconds per face. Use separate static recordings to check corrected gravity magnitude and residuals.
5. Analyze stationary and slow manual-rotation runs with measured intervals. Integrating rates from zero estimates relative angle. The analysis uses the trapezoidal rule, adding the average of adjacent rates times the interval in seconds. It stops the integrated trace at the first indicated gap to avoid extrapolating across missing motion. Integrate only one approximately fixed rotation axis at a time for this exercise. Arbitrary three-dimensional attitude needs a rotation representation and frame-aware integration. Absolute yaw requires an independent reference. A constant residual rate of 0.1 °/s would accumulate to 6° after a minute.

For the drift check, leave the board still for about 30 seconds and compare the unwrapped integrated angles at the end of the run. For a simple manual yaw check, keep the component face up, use an L-shaped visual reference on the table, rotate the whole breadboard by approximately a quarter-turn, wait at the second mark, and return to the first mark. Leave some slack in the USB cable. Compare sensor-Z angles during the intermediate pause and after the return. These measurements are relative angular estimates. Tilt, imperfect alignment with the marks, and rotation on other sensor axes limit the accuracy of a one-axis model. Use a rigid fixture and an independent angle reference for quantitative accuracy tests.

From the project root, fit both sensors with the stationary gyro recording and the six corresponding capture files in the order shown.

```bash
python -m src.calibration.calibrate data/raw/stationary-fit.csv data/processed/imu-full.json \
  --faces data/raw/x-plus.csv data/raw/x-minus.csv data/raw/y-plus.csv data/raw/y-minus.csv data/raw/z-plus.csv data/raw/z-minus.csv
```

The JSON stores bias in °/s, acceleration offsets in g, and dimensionless acceleration scale corrections. Its format field identifies the sensor model. Keep calibration files with the physical module that produced them. The CSV stores the sensor model, raw counts, and both clocks. Its corrected columns are empty until the corresponding calibration is supplied. Serial diagnostic lines start with `#` and are sent to the terminal. The analysis reports observed rate, interval statistics, missing sequences, extrema at the configured ranges, gyro standard deviation, variance, peak-to-peak, and gravity-vector magnitudes. An exactly zero mean on the fitting run is a consequence of the fit. Use independent recordings to assess repeatability.

Record physical run details in [EXPERIMENT_LOG.md](../../EXPERIMENT_LOG.md). Keep all measurements pending until the observed hardware output and captured data have been checked.
