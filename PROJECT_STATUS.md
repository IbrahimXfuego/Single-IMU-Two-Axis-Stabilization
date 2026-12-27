# Project status — 2026-12-27

## Inherited, evidenced
- MPU-6500 sensor identity 0x70, I2C 0x68. Original firmware and logs preserved.
- Gyroscope stationary bias, six-face accelerometer offsets/scales, independent stationary check, tilted check, 30 s drift capture and manual quarter-turn/return capture available.
- Calibration was completed on an ESP8266 NodeMCU; previous builds and hardware captures were recorded in the original experiment log.
- A breadboard connection failed during movement and was restored by reseating. Confirm reliability after rigid mounting. Calibration was validated only under the recorded conditions; temperature and arbitrary-pose/cross-axis accuracy remain open.

## Session verification
- On 2026-12-16, all 40 inherited files matched their SHA-256 manifest, all five synthetic Python tests passed, and the saved fit parameters were reproduced exactly from the recorded samples.
- Reanalysis of the historical stationary and tilted captures is recorded in the [characterization log](docs/servo-experiment-log.md).
- The standalone STM32 signal-check project built in PlatformIO debug mode using `ststm32@20.1.0` and the `genericSTM32F103C6` board profile. The ELF exposes both loopback readings for SWD debugging.
- Programmed and verified the PA6 signal-check image over ST-Link. Three PA6-to-PA0 loopback reads after reset each reported 1,519 ticks high and 3,029 ticks per frame, within one tick of the configured intervals. The servo stayed unplugged. See the [characterization log](docs/servo-experiment-log.md).
- The user observed pan motion on power-up with its signal connected to PA6 and the tilt assembly attached but electrically disconnected. The pan servo is secured to a fixed base that the user chose as the angular reference. The angle and settling behavior have yet to be recorded.
- The supplied fixture photos document the initial position. Readback from the running PA6 timer confirmed a 1,520-tick high interval and a 3,030-tick frame. The initial position is the local angular zero.
- The first command change to 1,570 high ticks produced no visible pan motion according to the user. TIM3 was running and PA6 toggled on MCU pin readback. Servo voltage under load remains unmeasured.
- The user confirmed slight movement at 1,470 high ticks and a return at the verified 1,520-tick command. Registered photos show about 4° of image-plane rotation between the two poses. Physical shaft angle remains uncalibrated because the images were oblique. See the [characterization log](docs/servo-experiment-log.md).
- On 2026-12-17, three standalone pan round trips between 1,520 and 1,470 high ticks produced paired differences of approximately 2.3°, 2.7° and 1.9°. The local mean was about 2.3° per 50 ticks and the observed return-position spread was about 0.5°, including camera measurement uncertainty.
- Built and flashed the `pan_delay` environment. With the servo supply off, ST-Link verified the two command values and PC13 marker states. The marker readback was 3 timer ticks after the first new pulse started for both directions.
- Analyzed the six-step PC13-marked sweep. The standalone pan reached the 1° motion threshold about 67–101 ms after the first changed pulse, with a median of about 100 ms and typical 34 ms frame spacing. Five steps settled in about 0.17–0.24 s within ±1°. The first took about 0.60 s. This completes the local standalone pan bench characterization.
- Completed the standalone tilt sweep between 1,470 and 1,520 ticks. Three video-measured round trips averaged about 5.1° per 50 ticks and the return positions spanned about 0.3° in the measurements. The median marker-to-detectable-motion delay was about 67 ms, with frame spacing about 33 ms. Settling within ±1° took about 0.30–0.37 s toward 1,470 and 0.17–0.20 s toward 1,520.
- Recovered and replayed the December 25 STM32 UART captures from the handoff. Both STM32 IMU diagnostic environments build here. The December 25 gyro-bias candidate preserved the original accelerometer calibration.
- Two captures from the current tilt-horn mount ran at 70.19 Hz with zero gaps or clipping. Corrected specific-force magnitude was about 1.011 g. A new gyro-bias candidate fitted on the first run left less than 0.011 °/s mean residual on each axis of the independent repeat. The result applies to the tested mount and temperature.
- The user confirmed a rightward lean facing the tilt horn screw. The gyro measured +17.1° and the accelerometer direction changed by 17.4°. The [manual axis estimate](results/imu-tilt-horn-manual-20261227-205426-axis.json) is (−0.934, +0.358, −0.016) in sensor XYZ for right-positive motion. This describes the hand movement only. The powered step below supersedes it for joint selection.

- Flashed the [tilt bench image](firmware/stm32/imu_diagnostic/README.md#pa7-tilt-bench) over CP2102 and verified flash and unloaded PA7 logic. One loaded 1,520 → 1,500 tick step measured +1.66° about **sensor Z**, with 67 ms sustained rate onset and 295 ms settling within ±0.25°. [Trace and timing](results/tilt-pa7-step-20261227-211432-response.json).
- PA7 returned to zero ticks. The IMU then registered a further 8.7° rotation. The operator saw only the small step. This first run used the version 1 forced cutoff. See the repeat below.
- With the motor supply off, [a repeat hand turn facing the IMU](results/imu-tilt-horn-manual-20261227-212114-axis.json) gave −18.8° Z out and +18.7° Z back. Its axis was within 5.5° of the powered step axis, with opposite sign. No stationary hold at reversal. The repeat supports using sensor Z.
- Fixed a PA7 shutdown defect that could truncate the last pulse. Version 2 was flashed over CP2102 and verified with a disconnected check and one loaded repeat. At 300–420 ms after cutoff, Z changed by −0.02° versus +8.69° previously. The user reported slight movement on power-up only. The original cause is plausible but unproven. [Matched traces](results/tilt-pa7-cutoff-comparison-20261227.png) and [repeat results](results/tilt-pa7-step-20261227-212725-response.json).
- The operator confirmed power off. The final readback showed PA7 low and zero ticks. The version 2 loaded step gave +1.47° Z for −20 ticks and settled in 279 ms within ±0.25° for 300 ms.

- [Three loaded round trips](results/tilt-pa7-supervised-20261227-213605-response.json) on version 3 gave mean Z changes of +1.71° toward 1,500 ticks and −1.69° toward 1,520. The local slope is about −0.085° per tick. The starting and returned gravity directions agreed within 0.10° on all three trials. No comparable cutoff jump. PA7 ended low and the operator confirmed motor power off.

## First powered tilt feedback

- Verified the [tilt_loop v1](firmware/stm32/imu_diagnostic/TILT_LOOP.md) image via CP2102. The disconnected sign test kept output off. A host timeout and a fault during card removal excluded two attempts. See the [experiment log](docs/servo-experiment-log.md#2026-12-27--tilt-controller-bring-up-and-interrupted-baseline).
- [First complete pair](results/tilt-loop-comparison-20261227.png) with a two-layer paper strip. Sensor Z hold error over seconds 24–33 was 0.752° RMS fixed and 0.350° RMS with feedback. The controller briefly reached 1,500 ticks, then held 1,508. Both captures ended at zero ticks and PA7 low. The operator confirmed a steady rig and motor power off.
- The sensor measures payload orientation relative to each starting pose. Manual insertion, cross-axis movement and unknown base tilt limit this comparison. The roughly 53% lower hold RMS is a single observation.

## Pending
- The user identified the first servo as JX PDI-6225MG-300. Published travel figures conflict, and the bench supply, control signal and mechanical bounds still need verification. See the [bench procedure](docs/single-servo-characterization.md).
- Verify servo supply behavior and fixture clearance with the intended load. The user has a 5 V, 1 A servo supply and no oscilloscope. OpenOCD reported approximately 3.27 V at the STM32 target powered through ST-Link. Servo supply voltage during loaded motion remains unmeasured.
- Validate loaded pan separately. An initial tilt hold went inactive before the first attempt. Its cause is unknown. Keep UART logging continuous through startup to diagnose recurrence.
- Combined PWM and IMU logging works over UART. Live SWD ring logging, repeatability of tilt feedback and prediction remain pending.

## Repository
- The private [GitHub repository](https://github.com/IbrahimXfuego/stabilization) uses `main`. The project import builds on the original repository commit `b2ad2a9`.

## Next task
Repeat the folded-paper comparison twice with the same gain and bounds, alternating run order. Mark the paper insertion depth and leave it in until external power is off. Compare three paired holds before tuning. Keep pan unplugged and verify the loaded supply before expanding the tests. See the [roadmap](ROADMAP.md#december-27-restart).
