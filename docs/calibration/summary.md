# Recovered MPU-6500 calibration — 2026-12-15

Source: previous local Visual Tracking project, reproduced byte-for-byte in the selected files; source SHA-256 list is in source_sha256.json. No visual-tracking project files were imported. The legacy documentation and source directory names sometimes say MPU6050; the observed identity in the hardware logs is 0x70 (MPU-6500), not 0x68 (MPU-6050). Sensor I2C address was 0x68; it is distinct from WHO_AM_I.

## Canonical values
See the original full-precision JSON: ../../data/processed/imu-full-20261215-234125.json.

| Parameter | X | Y | Z |
|---|---:|---:|---:|
| Gyro bias (deg/s) | 1.486172693 | 1.208280640 | -0.138958724 |
| Accel offset (g) | 0.012227731 | 0.005929872 | 0.142929926 |
| Accel scale (dimensionless) | 1.010522948 | 1.006024961 | 1.009726700 |

Original raw acquisition: MPU-6500 format, nominal 100 Hz, ±250 deg/s, ±2 g, 115200 serial. The ESP8266 data-ready polling timestamps are not ground-truth sensor acquisition timestamps. See phase1.md for configuration.

## Evidence
- Stationary fit: 1,503 samples, 15.003 s, 100.112 Hz, no gaps; die temp 32.34–32.50 C.
- Separate stationary check: corrected mean rates (-0.02097, -0.02401, -0.01302) deg/s; similar temperature.
- Six-face calibration: 7,518 accepted samples; one misaligned pose was excluded. The independent tilted magnitude was 1.11550 g raw and 1.01196 g corrected.
- Stationary drift: 30.007 s, 3,005 samples, no gaps; raw integrated X/Y/Z (+44.139,+35.273,-5.088) deg, corrected (-0.457,-0.983,-0.918) deg.
- Manual nominal quarter-turn: +88.139 deg raw and +89.579 deg corrected at pause; residual after return +1.691 raw and +4.551 corrected. Manual marks and off-axis motion prevent ground-truth accuracy claims.
- Breadboard wiring lost contact during repositioning. Calibration conditions are limited; check repeatability, stability at new mounting, and temperature sensitivity. No new calibration or hardware test conducted to prepare this package.

Historical log: ../../EXPERIMENT_LOG.md. Original raw data, fit and independent check reports and diagnostic PNGs are retained. Do not repeat calibration by default; do a sanity check when remounting and recalibrate if evidence indicates it is necessary.
