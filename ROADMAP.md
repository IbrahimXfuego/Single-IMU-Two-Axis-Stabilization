# Roadmap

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
