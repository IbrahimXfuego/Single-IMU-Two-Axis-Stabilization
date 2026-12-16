# Single-servo characterization log

## 2026-12-16 · Calibration replay and bench planning

- Verified the SHA-256 hashes of all 40 inherited files. All five synthetic tests passed. Refit the preserved stationary gyro run and the six accepted accelerometer faces. The fitted coefficients matched the canonical JSON at full precision.
- Replayed the historical `Z+` stationary and independent tilted captures with the canonical calibration. They contained 1,503 and 1,203 samples at 100.113 and 100.112 Hz respectively, with zero sequence gaps or irregular intervals. The `Z+` corrected gyro means were (−0.02097, −0.02401, −0.01302) °/s. The corrected mean specific-force magnitudes were 1.01409 g for `Z+` and 1.01196 g for the tilted pose. The `Z+` capture is independent of the gyro fit and was used in the six-face accelerometer fit.
- Prepared the [bench procedure](single-servo-characterization.md). Hardware tests and firmware rebuild are pending. No serial device, servo specifications, or measured servo results were available in this session.

See the [original experiment log](../EXPERIMENT_LOG.md) for the conditions of the inherited measurements.

## 2026-12-16 · Servo identification

- The user identified the first servo as JX PDI-6225MG-300. Added the published ratings and the conflicting travel figures to the [bench procedure](single-servo-characterization.md).
- The advertised 6 V speed translates to approximately 286 °/s over 60°, above the existing gyro range of ±250 °/s. Added a range check for the motion trials. This is a calculation from catalog data. No hardware test was performed.
- Bench supply capability, pulse source, fixture clearance, and angle and timing references remain to be confirmed.

## 2026-12-16 · Servo-first signal check build

- The user selected VS Code with PlatformIO and ST-Link V2, confirmed the STM32F103C6T6A marking, and reported a 5 V, 1 A servo supply and no oscilloscope.
- Built the disconnected-servo signal check in debug mode using PlatformIO Core 6.2.0, `ststm32@20.1.0`, and CMSIS. PlatformIO reported 424 bytes of flash usage and 36 bytes of static RAM usage. The ELF contains `measured_high_ticks` and `measured_frame_ticks`.
- The firmware is configured for a nominal high interval of 1,520 ticks and a frame of 3,030 ticks. Both timers share the same nominal 8 MHz clock. The PA8-to-PA0 capture has yet to be measured on hardware. No upload or powered servo test was performed.
