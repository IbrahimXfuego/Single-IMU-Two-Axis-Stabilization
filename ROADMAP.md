# Roadmap

## December 20 demo plan (IST)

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
- [ ] Verify sensor communication and calibration sanity after mounting, before using the IMU for motion measurements.
- [x] Record local standalone pan step response and marker-to-motion timing.
- [ ] Validate pan response with the intended assembly load.
- [ ] Analyze the measurements and validate a candidate actuator model.
- [ ] Migrate relevant acquisition firmware to STM32F103C6T6A.
- [ ] Establish conventional single-axis stabilization baseline.
- [x] Measure the local standalone tilt response and marker-to-motion timing.
- [ ] Validate loaded tilt response and evaluate dual-axis integration.
- [ ] Investigate model-based estimation and predictive compensation with explicit limitations.
- [ ] Evaluate measured performance and finalize documentation.

Keep every stage marked pending until independently verified. Treat the above as a preliminary roadmap rather than completed work.
