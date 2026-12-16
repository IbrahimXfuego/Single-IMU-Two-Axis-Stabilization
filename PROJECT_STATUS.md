# Project status — 2026-12-16

## Inherited, evidenced
- MPU-6500 sensor identity 0x70, I2C 0x68. Original firmware and logs preserved.
- Gyroscope stationary bias, six-face accelerometer offsets/scales, independent stationary check, tilted check, 30 s drift capture and manual quarter-turn/return capture available.
- Calibration was completed on an ESP8266 NodeMCU; previous builds and hardware captures were recorded in the original experiment log.
- A breadboard connection failed during movement and was restored by reseating. Confirm reliability after rigid mounting. Calibration was validated only under the recorded conditions; temperature and arbitrary-pose/cross-axis accuracy remain open.

## Session verification
- On 2026-12-16, all 40 inherited files matched their SHA-256 manifest, all five synthetic Python tests passed, and the saved fit parameters were reproduced exactly from the recorded samples.
- Reanalysis of the historical stationary and tilted captures is recorded in the [characterization log](docs/servo-experiment-log.md). A firmware rebuild and remounted hardware check are still pending.
- The standalone STM32 signal-check project built in PlatformIO debug mode using `ststm32@20.1.0` and the `genericSTM32F103C6` board profile. The ELF exposes both loopback readings for SWD debugging.
- Programmed and verified the signal-check image over ST-Link. The hardware loopback reported zero captures before and after reseating the jumper. PA8 switched low and high while PA0 stayed low. PA0 responded to its internal pull-up. Verify the header pins and jumper continuity before a powered trial. See the [characterization log](docs/servo-experiment-log.md).

## Pending
- The user identified the first servo as JX PDI-6225MG-300. Published travel figures conflict, and the bench supply, control signal and mechanical bounds still need verification. See the [bench procedure](docs/single-servo-characterization.md).
- Check the STM32 pulse waveform with ST-Link and the servo disconnected. Verify the bench supply and fixture before connecting the servo.
- The user confirmed the STM32F103C6T6A marking, a 5 V, 1 A servo supply, and no oscilloscope. Use the PA8-to-PA0 loopback and SWD watches for the first signal check. Confirm whether the ST-Link adapter has a regulated target-power output before using it to power the board. The servo supply's behavior on this fixture remains unmeasured.
- Remounted IMU sanity check before later IMU-based motion and timing measurements.
- Characterize a single servo. No servo test data, parameters or latency measurements exist in this seed.
- STM32 migration, two-axis controller, disturbance estimation and prediction are not implemented.

## Repository
- The private [GitHub repository](https://github.com/IbrahimXfuego/stabilization) uses `main`. The project import builds on the original repository commit `b2ad2a9`.

## Next task
Start with the servo in the [bench procedure](docs/single-servo-characterization.md). Verify the STM32 output with the servo disconnected, then use a horn pointer and protractor to measure settled angles at two verified interior pulse widths. Check the IMU separately before using it for timing.
