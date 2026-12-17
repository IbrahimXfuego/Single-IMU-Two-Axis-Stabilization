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
- Programmed and verified the PA6 signal-check image over ST-Link. Three PA6-to-PA0 loopback reads after reset each reported 1,519 ticks high and 3,029 ticks per frame, within one tick of the configured intervals. The servo stayed unplugged. See the [characterization log](docs/servo-experiment-log.md).
- The user observed pan motion on power-up with its signal connected to PA6 and the tilt assembly attached but electrically disconnected. The pan servo is secured to a fixed base that the user chose as the angular reference. The angle and settling behavior have yet to be recorded.
- The supplied fixture photos document the initial position. Readback from the running PA6 timer confirmed a 1,520-tick high interval and a 3,030-tick frame. The initial position is the local angular zero.
- The first command change to 1,570 high ticks produced no visible pan motion according to the user. TIM3 was running and PA6 toggled on MCU pin readback. Servo voltage under load remains unmeasured.
- The user confirmed slight movement at 1,470 high ticks and a return at the verified 1,520-tick command. Registered photos show about 4° of image-plane rotation between the two poses. Physical shaft angle remains uncalibrated because the images were oblique. See the [characterization log](docs/servo-experiment-log.md).
- On 2026-12-17, the user removed the tilt assembly and fitted a pointer and protractor. Three commanded round trips between 1,520 and 1,470 high ticks completed with matching register readback. Video measurements are pending.

## Pending
- The user identified the first servo as JX PDI-6225MG-300. Published travel figures conflict, and the bench supply, control signal and mechanical bounds still need verification. See the [bench procedure](docs/single-servo-characterization.md).
- Verify the servo connector, bench supply and fixture before the first powered trial. The user has a 5 V, 1 A servo supply and no oscilloscope. With the STM32 powered through this ST-Link, OpenOCD reported approximately 3.27 V at the target. The servo supply's behavior on this fixture remains unmeasured.
- Remounted IMU sanity check before later IMU-based motion and timing measurements.
- Measure settled angle versus pulse width on pan. Servo fit parameters and latency have yet to be measured.
- STM32 migration, two-axis controller, disturbance estimation and prediction are not implemented.

## Repository
- The private [GitHub repository](https://github.com/IbrahimXfuego/stabilization) uses `main`. The project import builds on the original repository commit `b2ad2a9`.

## Next task
Analyze the standalone pan video for settled angles, repeatability and motion duration. Keep the earlier roughly 4° photographic change as a separate observation for the tilt-attached setup. Use a synchronized command marker in a later run to measure command-to-motion delay. See the [bench procedure](docs/single-servo-characterization.md).
