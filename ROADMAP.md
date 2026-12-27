# Roadmap

## December 27 restart

1. Completed the stationary check and [manual rightward tilt](docs/servo-experiment-log.md#2026-12-27--manual-rightward-tilt-and-return) on the current mount. Repeat both if the IMU moves relative to the horn.
2. Completed a disconnected PA7 check and one pan-fixed loaded tilt step. The loaded step was predominantly **sensor Z**, unlike the earlier hand tilt. A 20-tick decrease gave +1.66° Z in this trial. An unpowered repeat facing the IMU like a clock face also isolated Z, with about −18.8° outbound and +18.7° back.
3. Fixed pulse truncation on shutdown. [The marked version 2 repeat](results/tilt-pa7-cutoff-comparison-20261227.json) showed no comparable jump. Check for recurrence on each trial, retain support in case of torque loss and verify the supply under load.
4. Completed [three two-way trials](results/tilt-pa7-supervised-20261227-213605.png). The measured local slope is approximately −0.085° per tick on Z between 1,500 and 1,520 ticks.
5. Built and flashed the [limited tilt loop](firmware/stm32/imu_diagnostic/TILT_LOOP.md). Verified correction sign with outputs disabled. Completed [one fixed/feedback pair](results/tilt-loop-comparison-20261227.png) on the existing 5 V, 1 A supply without a meter. Loaded voltage remains unknown.
6. Next, repeat the same folded-paper pair twice, alternating order. Use the same edge, insertion depth, starting pose and 24–33 s hold window. Record saturation and peak error as well as median hold RMS. Remove paper only after motor power is off. Keep the current limits and verify the supply before increasing travel, gain or load.

## December 20 demo plan (historical, IST)

The deliverable is one measured closed-loop tilt demo on the STM32 with the calibrated MPU-6500 mounted on the payload. Pan stays fixed for the baseline. A short two-axis demo is a stretch goal after the tilt comparison passes.

| When | Step | Evidence to move on |
| --- | --- | --- |
| Dec 19 evening | Assemble the mechanism, secure the MPU-6500 and cable, and bring up STM32 I²C and timestamped acquisition with servo power off. Reuse the existing calibration. | Read `WHO_AM_I = 0x70`, capture a steady stream near 100 Hz for about 15 s, and verify corrected stationary readings and tilt direction with a slow hand move. |
| Dec 20, 09:00–10:30 | Test one small loaded tilt step with pan fixed. Check clearance, direction, supply voltage if measurable, and whether the electronics reset. | The payload moves in the expected direction and settles repeatedly within the tested pulse range. Set conservative pulse limits and choose a verified neutral position. |
| 10:30–12:30 | Estimate payload pitch from the gyro and gravity. Add low-gain proportional feedback with a rate limit on the servo command. | Starting at rest and at low gain, tilt corrections oppose small base disturbances without sustained oscillation, binding, or resets. |
| 13:30–15:00 | Run three paired trials with the same marked base motion. Compare fixed PWM against feedback using payload pitch error. | Save both traces for each pair, along with bounds, sample rate, test conditions, and peak and RMS error. Check whether median RMS error is lower with feedback. |
| 15:00–17:00 | Freeze the verified build and write the demo notes. Try relative pan only if tilt passes, both servos have adequate power, and the baseline is already saved. | A reproducible demo, firmware commit, raw traces and a results table. Report the configuration and which checks passed. |

If STM32 acquisition blocks progress tonight, use the known ESP8266 streamer to diagnose the remounted sensor and keep STM32 integration open. If tilt feedback still fails tomorrow afternoon, use the remaining time to diagnose the loop and package the verified actuator and open-loop data. Keep absolute yaw, loaded dual-axis validation, and predictive compensation open until there is evidence for each.

## Full project milestones

- [x] Recover existing calibration and measurement evidence from previous project.
- [x] Verify the inherited files and replay the saved calibration from raw captures.
- [x] Draft the [single-servo bench procedure](docs/single-servo-characterization.md).
- [x] Obtain the model number of the first servo from the user (JX PDI-6225MG-300).
- [x] Build the standalone STM32 pulse and loopback check in PlatformIO.
- [x] Connect over ST-Link and verify the programmed signal-check image.
- [x] Verify STM32 pulse width and period in timer counts with PA6-to-PA0 loopback and the servo disconnected.
- [ ] Verify bench hardware and safe electrical and mechanical bounds.
- [x] Observe pan motion at the first powered command with tilt electrically disconnected.
- [x] Measure the local settled-angle change and return consistency on standalone pan.
- [x] Verify STM32 sensor communication and calibration sanity on the December 25 mount.
- [x] Verify stationary signal quality and gyro bias on the current horn mount.
- [x] Measure the signed direction of a manual tilt on the current horn mount.
- [x] Log one loaded step, identify its dominant sensor axis and measure timing on the STM32 clock.
- [x] Correct the mid-pulse stop and verify frame timing with a disconnected check and a loaded repeat.
- [x] Check for recurrence and verify direction, delay and local gain on repeated loaded steps both ways.
- [x] Record local standalone pan step response and marker-to-motion timing.
- [ ] Validate pan response with the intended assembly load.
- [ ] Analyze the measurements and validate a candidate actuator model.
- [x] Build the STM32F103C6T6A IMU-only acquisition firmware and verify UART capture.
- [x] Run the first supervised fixed versus feedback tilt comparison.
- [ ] Establish repeatability across three matched pairs.
- [x] Measure the local standalone tilt response and marker-to-motion timing.
- [x] Measure local loaded tilt response in both directions.
- [ ] Evaluate dual-axis integration after tilt feedback and loaded pan tests.
- [ ] Investigate model-based estimation and predictive compensation with explicit limitations.
- [ ] Evaluate measured performance and finalize documentation.

Keep every stage marked pending until independently verified. Treat the above as a preliminary roadmap rather than completed work.
