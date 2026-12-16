# Project status — 2026-12-16

## Inherited, evidenced
- MPU-6500 sensor identity 0x70, I2C 0x68. Original firmware and logs preserved.
- Gyroscope stationary bias, six-face accelerometer offsets/scales, independent stationary check, tilted check, 30 s drift capture and manual quarter-turn/return capture available.
- Calibration was completed on an ESP8266 NodeMCU; previous builds and hardware captures were recorded in the original experiment log.
- A breadboard connection failed during movement and was restored by reseating. Confirm reliability after rigid mounting. Calibration was validated only under the recorded conditions; temperature and arbitrary-pose/cross-axis accuracy remain open.

## Session verification
- On 2026-12-16, all 40 inherited files matched their SHA-256 manifest, all five synthetic Python tests passed, and the saved fit parameters were reproduced exactly from the recorded samples.
- Reanalysis of the historical stationary and tilted captures is recorded in the [characterization log](docs/servo-experiment-log.md). A firmware rebuild and remounted hardware check are still pending.

## Pending
- The user identified the first servo as JX PDI-6225MG-300. Published travel figures conflict, and the bench supply, control signal and mechanical bounds still need verification. See the [bench procedure](docs/single-servo-characterization.md).
- Safe servo bench arrangement and short IMU sanity check.
- Characterize a single servo. No servo test data, parameters or latency measurements exist in this seed.
- STM32 migration, two-axis controller, disturbance estimation and prediction are not implemented.

## Repository
- The private [GitHub repository](https://github.com/IbrahimXfuego/stabilization) uses `main`. The project import builds on the original repository commit `b2ad2a9`.

## Next task
Follow the [bench procedure](docs/single-servo-characterization.md). Confirm the available bench equipment and the unit's electrical requirements. With servo power disconnected, check the remounted IMU with the existing streamer and canonical calibration. Review the hardware limits and stationary capture before defining the first powered step.
