# Supervised single-axis tilt controller

Build the separate `tilt_loop` PlatformIO environment. The diagnostic images and version 3 bench sequence remain available. The loop image uses USART1 over CP2102 and the existing PA7 hardware PWM channel. Keep pan unplugged. Program and reset with both motors off and the PA7 lead disconnected. Set BOOT0 low for normal operation.

## Scope and limits

The December 27 loaded tests found about −0.085° per tick on sensor Z for this mount. Choose 1,510 ticks as an initial midpoint. A positive Z angle calls for a longer pulse. With a conservative proportional gain of 6 ticks per degree, the nominal static loop gain magnitude is about 0.51. That is a design estimate. The tested pulse limits of 1,500 to 1,520 give only about 0.85° of available correction either way. The internal servo deadband, delay and load can reduce this. Keep the same mounting and wiring.

The firmware estimates a relative angle about sensor Z. A 1.6 s stationary interval estimates Z gyro bias and a reference specific-force direction in the XY plane, using the December 27 accelerometer calibration. It integrates the gyro by trapezoids and blends in the local gravity angle with a 0.65 s time constant. The small-angle approximation uses the ratio of cross and dot products with the reference. Gravity updates need an XY magnitude of 0.9–1.1 g. This method assumes predominantly one-axis motion and cannot separate sustained linear acceleration from tilt.

Each control change is limited to one tick with at least 30 ms between software decisions. The switch threshold is 0.7 tick from the current command. Changes transfer at the next natural frame boundary. A timeout, sensor error, excessive angle or rate, or STOP removes PWM. The independent watchdog runs after centering. There is no hardware power disconnect. Support the mechanism and cut external power on binding, continuous buzzing, repeated jerks, resets or loss of telemetry.

## Running one trial

Use the same 115200 baud, 3.3 V logic UART as the bench. Connect CP2102 TX to PA10, RX to PA9 and ground to ground. Keep the existing board supply and common ground. From the repository root, use an unused path for every run.

```bash
python3 -m src.calibration.log_tilt_loop /dev/ttyUSB0 data/raw/tilt-loop-NEW.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json --action shadow
```

- `shadow` sends `!TEST` with PA7 inactive. Verify the requested pulse sign by rotating the unpowered assembly about the measured axis, keeping the IMU face toward the observer.
- `fixed` and `feedback` are powered bench modes. Start with the motor supply off. With a secure fixture, known clearance and accessible cutoff, connect only tilt to PA7 and its separate supply with common ground. The logger requests `!CENT` and waits for a 1,510-tick reference. Apply external power only after confirmation. Check for steady startup. Only then type `GO` in the interactive logging terminal. Any other input cancels. The reference times out after 60 s, and the host waits up to 50 s.
- Keep still during zeroing. After RUNNING, slide the same thin spacer just under one edge of the bottom base on a flat surface, keeping the opposite edge down. Avoid touching the moving horn or wires. Leave the spacer in place until the run ends and external motor power is switched off. Abrupt withdrawal can cause a safety stop. Use a thin two-layer paper strip for a small disturbance, with the IMU LED facing the operator and the spacer just under the left edge. Repeat with the same placement for both modes. Never force the spacer under a sticking or unstable base.
- `!FIXD` holds the reference. `!LOOP` allows bounded correction. Both expire 36 s after the request, including zeroing. Powered trials stop above 8° estimated tilt or 60°/s. Shadow mode allows 20°. Cut motor power at the end, even if firmware has stopped pulses.

Each row includes the raw IMU counts, timestamps, corrected values, mode (0 idle, 1 reference, 2 zeroing, 3 shadow, 4 fixed, 5 feedback), estimated angle in millidegrees, requested and applied pulse ticks, the MCU timestamp of the latest PWM change and sampled PA7 level. Replaying a complete capture with `python3 -m src.calibration.analyze_tilt_loop` checks state transitions and command bounds. The optional `--hold START END` window is in seconds from the first timed mode sample. No second IMU measures base angle.
