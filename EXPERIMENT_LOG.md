# Experiment log

## 2026-12-15 · I²C scanner bench check

- Run ID `20261215-232736` (IST). Serial capture `data/raw/i2c-scanner-20261215-232736.log`.
- The CP2102 bridge appeared as `/dev/ttyUSB0`. PlatformIO/esptool identified an ESP8266EX and verified the flash hash after writing the `i2c_scanner` firmware under the `nodemcuv2` environment.
- On the user-wired ESP8266/MPU6050 setup, the firmware probed the I²C bus at 100 kHz. The 115200-baud serial capture showed exactly one acknowledgement at `0x68` on each of four consecutive scans. No I²C error lines appeared during the captured scans.
- This test confirms address-level communication. The MPU6050 identity register and inertial sample data have yet to be checked.

For each completed bench run, record the date, run ID, board and firmware version, wiring, pose, warm-up duration, capture parameters, raw CSV path, test procedure, observations, and measurement limitations.

## 2026-12-15 · Stationary gyro fit

- Run ID `20261215-233157` (IST). The earlier startup capture `data/raw/imu-startup-20261215-232941.log` recorded repeated responses of `WHO_AM_I=0x70` at I²C address `0x68`. The original MPU-6050-only firmware declined initialization. After flashing dual-model firmware, `data/raw/imu-startup-20261215-233157.log` confirmed the same ID followed by successful startup as `mpu6500_raw_v1`. The register response identifies the MPU-6500 profile used for this run.
- Configuration was ±250 °/s at 131 counts per °/s, ±2 g at 16,384 counts per g, nominal output at 100 Hz, and USB serial at 115200 baud. After a 10 s settling window, recorded 1,503 samples across 15.003 s in `data/raw/gyro-stationary-fit-20261215-233157.csv`. The request was to hold the board flat and still. The gyro and accelerometer traces were stable throughout the capture.
- Observed 100.112 Hz using ESP8266 sample timestamps, with zero sequence gaps or clipped samples on any axis. Observed intervals ranged from 9.133 to 10.254 ms, with 0.375 ms sample standard deviation. Timestamps reflect when the ESP8266 observed the polled data-ready flag.
- Fitted mean gyro bias in X/Y/Z order was (+1.48617, +1.20828, −0.13896) °/s. Sample standard deviations were (0.04501, 0.04808, 0.04683) °/s. The die-temperature estimate ranged from 32.34 to 32.50 °C.
- The raw acceleration magnitude averaged 11.22 m/s² (1.144 g), above the expected static magnitude. The accelerometer has yet to be calibrated. This offset in magnitude did not prevent fitting the stationary gyro bias.
- Calibration parameters are stored in `data/processed/gyro-bias-20261215-233157.json`. Full statistics and the raw-versus-corrected fit plot are under `results/gyro-stationary-fit-20261215-233157.*`. The corrected fitting run is centered on zero by construction. Repeatability and drift reduction on an independent capture remain to be verified.

## 2026-12-15 · Independent stationary gyro check and flat accelerometer pose

- Run `20261215-234136` (IST), `data/raw/six-face-20261215-234125/z-plus-20261215-234136.csv`. The user rested the breadboard flat, component side up. The recording contained 1,503 samples at 100.113 Hz, with zero gaps or clipped samples. Die temperature was 32.421–32.552 °C.
- Raw mean acceleration in X/Y/Z was (−0.15431, −0.00058, +1.13330) g. The dominant vertical channel was Z, and all axes met the static-variation and alignment checks for the `Z+` pose.
- Applying the earlier gyro bias to this separate recording gave mean rates of (−0.02097, −0.02401, −0.01302) °/s. The report and plot are `results/gyro-stationary-check-20261215-234136.*`. This checks repeatability between two stationary runs under similar temperature conditions.

## 2026-12-15 · Six-face accelerometer calibration

- Fit run group `20261215-234125` (IST), with CSVs under `data/raw/six-face-20261215-234125/`. Replugging and reseating the breadboard wires restored IMU acquisition after the initial interrupted attempt. The user rotated the entire breadboard with the ESP8266 and MPU-6500 attached. Flat and inverted poses used support, and supported hand holds were used when the USB plug limited clearance.
- Saved one 15-second `Z+` run and five 12-second face runs for 7,518 accepted samples. Each accepted run contained no sequence gaps or clipped samples and passed the static alignment and motion checks. One steady but misaligned `X+` recording was excluded and replaced with an adjusted pose. All fit inputs are listed in `results/accel-six-face-20261215-234125.json`.
- Fitted offsets in sensor X/Y/Z order were (+0.01223, +0.00593, +0.14293) g. Scale multipliers were (1.01052, 1.00602, 1.00973). Saved these and the previously measured gyro bias in `data/processed/imu-full-20261215-234125.json`.
- Separate tilted check `tilted-check-20261215-235156.csv` (1,203 samples, no sequence gaps). Mean acceleration magnitude changed from 1.11550 g (10.9393 m/s²) raw to 1.01196 g (9.9239 m/s²) corrected. This leaves a 1.20% magnitude residual relative to standard gravity for this pose. The board was propped at an approximate angle without an angular reference. The fit corrects each axis independently, and cross-axis alignment and accuracy in arbitrary poses remain unverified.

## 2026-12-15 · Stationary gyro drift

- Run `20261215-235443` (IST), `data/raw/gyro-drift-20261215-235443.csv`. The user placed the breadboard flat, components up, and left it still. Recorded 3,005 samples over 30.007 s at 100.110 Hz with zero sequence gaps, irregular intervals, or clipped samples. Estimated die temperature ranged from 32.38 to 32.56 °C.
- Integrated each gyro axis from zero with the trapezoidal rule and measured ESP8266 intervals. Raw end angles in X/Y/Z order were (+44.139, +35.273, −5.088)°. After applying the saved gyro bias they were (−0.457, −0.983, −0.918)°. These are accumulated angle errors during a stationary interval. Results and plots are `results/gyro-drift-20261215-235443.*`.

## 2026-12-15 · Manual quarter-turn and return

- Run `20261215-235948` (IST), `data/raw/gyro-rotation-20261215-235948.csv`. The user set two approximately perpendicular directions on the table and turned the breadboard counterclockwise viewed from above, paused, and turned clockwise back. An unsuccessful arm after repositioning produced no rotation data. The IMU responded after the user reseated the breadboard wiring and restored serial access.
- Completed 2,087 samples over 20.837 s, with no sequence gaps, irregular intervals, or clipped samples. The recorded quiet window before the return threshold was 10.20 s. The analysis integrated sensor-Z rate from zero using measured intervals, then averaged the estimated angle over 0.5 s centered in the midpoint pause and over the last 0.5 s after the return.
- The estimated angle at the quarter-turn was +88.139° raw and +89.579° corrected. The final residual was +1.691° raw and +4.551° corrected. Raw negative Z bias partially offset the observed positive residual in this run. The return angle is relative to the recording start. Actual closure was set by hand against the visual marks.
- Maximum absolute bias-corrected X/Y/Z rates were 29.72, 26.55, and 89.83 °/s respectively. The off-axis rates and hand-set reference limit interpretation as a pure yaw accuracy test. Full diagnostics and plots are `results/gyro-rotation-20261215-235948.*`.
