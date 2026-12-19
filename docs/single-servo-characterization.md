# Single-servo bench characterization

The goal is to measure how one positional servo responds to changes in control pulse width with its base fixed. Start with the STM32 output check, then measure settled horn position against a pointer and scale. The IMU is unnecessary for these first two tests.

## 1. Identify the hardware and operating bounds

The first servo is the **JX PDI-6225MG-300**, identified by the user. The product listing gives speed ratings of 0.25 s per 60° at 4.8 V and 0.21 s per 60° at 6.0 V. It lists a nominal 1,520 µs pulse and 330 Hz frame rate. Its stated 300° maximum conflicts with the 320° given in the same listing for 500–2,500 µs. A distributor gives 295° and lists a different deadband. Treat these as published specifications with discrepancies and establish the usable travel on the actual fixture. [JX product listing](https://www.reacherbrushless.com/product/product-6-423.html) · [Distributor specifications](https://www.asiatees.com/display?c=product-int&id=165768)

- Check the label and any unit-specific instructions for the connector pinout, logic level, accepted frame periods and peak current requirements. The listed voltages are test points for the quoted performance. Confirm the bench supply and command source before choosing the operating settings.
- The available servo supply is nominally 5 V, 1 A. Record its voltage at the servo during the unloaded trial and note any current limiting, reset, or unexpected motion. Suitability for loaded or repeated moves remains to be established.
- Record the available supply and its current capability, pulse source, fixture, angle reference, and waveform capture equipment. Check signal compatibility, the supply return connection, and how servo power can be cut quickly.
- Fix the servo body to a stationary fixture. Begin with the horn clear of linkages and hard stops. Choose an interior command interval based on the confirmed specification and fixture clearance before applying power. Use a separately regulated servo supply with verified current capacity and a common ground with the STM32. Stop if the horn binds or the supply dips enough to reset the electronics.

## 2. Verify the STM32 output with the servo disconnected

Open the folder containing [the signal-check project](../firmware/stm32/servo_signal_check/platformio.ini) in VS Code with PlatformIO. It targets the STM32F103C6T6A with CMSIS and selects ST-Link for programming and debugging. Connect SWDIO to PA13, SWCLK to PA14, and ground to ground. Connect NRST if available. Use the ST-Link adapter to power the target only if its documentation identifies a regulated 3.3 V output. The original ST-LINK/V2 uses a target-voltage reference input and expects the STM32 board to be powered separately. [PlatformIO board profile](https://docs.platformio.org/en/latest/boards/ststm32/genericSTM32F103C6.html) · [ST-LINK/V2 manual](https://www.st.com/resource/en/user_manual/dm00026748-st-link-v2-in-circuit-debugger-programmer-for-stm8-and-stm32-stmicroelectronics.pdf)

With the servo unplugged, fit a jumper from PA6 (TIM3 channel 1 output) to PA0 (TIM2 capture input). In PlatformIO, build and launch **Debug** for the `servo_signal_check` environment. Debug loads the firmware via ST-Link. Continue past the initial breakpoint, wait briefly, then pause and inspect the two globals in **Watch**.

| Watch expression | Expected count | Meaning |
| --- | ---: | --- |
| `measured_high_ticks` | About 1,520 | Time from rising to falling edge |
| `measured_frame_ticks` | About 3,030 | Time between successive rising edges |

The width is the command and the period controls how often it repeats. TIM3 and TIM2 count nominal microseconds using the same internal oscillator. The bench run read 1,519 ticks high and 3,029 ticks per frame, one tick below each configured value. This verifies that the signal reached PA0. Measure absolute timing accuracy and voltage with an independent instrument if needed. Record the observed counts and remove the jumper after the check. The firmware generates only this fixed test waveform. Use the verification and the servo's input requirements to choose the first powered test command. [STM32F103C6 pinout](https://www.st.com/resource/en/datasheet/stm32f103c6.pdf#page=26) · [STM32F1 reference manual](https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)

## 3. Measure settled angle versus pulse width

With the signal and power arrangement verified, secure a lightweight pointer to the horn and align a stationary protractor with the shaft. Record a reference mark and the smallest readable angle increment. Start with one verified interior pulse width, let the horn settle, and record the measured angle. Repeat with one nearby interior pulse width. Record the actual pulse at the servo input if the equipment allows. Keep the fixture and load fixed, and record supply voltage and command approach direction. Repeat in both directions before adding more points within the verified interval.

If the first powered motion happened before an angle scale was aligned, use the settled pose as a local zero. Align a mark on the fixed base with a pointer or straight edge on the rotating stage. Keep the marks in place for the second command. For pan with the tilt bracket attached, record its orientation and keep it fixed relative to the rotating stage between commands. The second reading is an angular displacement from this baseline. Record the measurement resolution and sign convention.

For a short photo-based pan sweep, position the camera directly above the pan axis and keep the fixed reference and moving index in view. Keep the camera and fixture in the same position for each shot. After confirming clearance, a candidate sequence is 1,520 → 1,570 → 1,520 → 1,470 → 1,520 nominal timer ticks. Change one command at a time and take a photo after the stage settles at each command. Keep the frame fixed at 3,030 ticks. Label every photo with its command and step number. The two off-center readings estimate the local slope. The two approaches back to 1,520 show any observed difference in the return position. Record the angle-reading resolution with the results.

Pulse width is the input and measured horn angle is the output. Their local slope, change in angle divided by change in pulse width, gives degrees per microsecond over the tested interval. Scatter across repeats gives repeatability. Comparing the same command approached from each direction can reveal direction dependence. A difference alone cannot identify the internal cause. Keep angles continuous across the reference wrap if the tested interval crosses it.

## 4. Check the remounted MPU-6500 before IMU-based timing

Leave servo power disconnected. Rigidly mount the calibrated module and record the fixture, the intended joint-axis direction in sensor coordinates, and the mounting pose. Run the existing ESP8266 `imu_stream` firmware. Check startup diagnostics for I²C address `0x68`, identity `0x70` and a clean `mpu6500_raw_v1` stream. Record the serial port, firmware revision, warm-up time and any I²C diagnostics. The previous breadboard connections lost contact during repositioning, so verify strain relief before collecting data.

After the mounted sensor settles, collect about 15 seconds in a known, still pose. Use a new run ID for each capture. From the project root, set `PORT` to the observed device path and run:

```bash
RUN_ID=$(TZ=Asia/Kolkata date +%Y%m%d-%H%M%S)
CAL=data/processed/imu-full-20261215-234125.json
CAPTURE="data/raw/servo-imu-remount-${RUN_ID}.csv"
python3 -m src.calibration.log_imu "$PORT" "$CAPTURE" --seconds 15 --calibration "$CAL" &&
  python3 -m src.calibration.analyze "$CAPTURE" --calibration "$CAL" --origin measured \
    > "results/servo-imu-remount-${RUN_ID}.json"
```

Look for a continuous stream near 100 Hz with zero sequence gaps, irregular intervals, and clipped axes. At rest, the mean corrected gyro rates should be near zero and the mean corrected specific-force magnitude close to 1 g. Record the force direction relative to the fixture. Compare the gyro means, variability and temperature with the inherited stationary check, and the force magnitude with the inherited flat and tilted results. These earlier readings are comparison points at their recorded poses and temperatures. Document and investigate any material change before collecting powered data. A second known, still pose can help check axis signs without repeating the six-face calibration.

## 5. Measure response to a timed step

Use the first valid waveform capture to decide which timing metrics the apparatus can resolve. Record the first changed pulse at the servo input and the motion measurement on a shared timebase, or use a shared event with a measured alignment uncertainty. A measurement of command issue time can be retained separately to quantify scheduling delay. Define motion onset against the stationary rate noise using a documented threshold and persistence rule. Record command-to-detected-motion delay, peak rate, and the time to enter and stay inside a declared band around final position when the data supports it. Repeat in both directions and keep per-run values.

For the next pan run, use the attached tilt assembly in the same pose and keep the 3,030-tick frame. With a pointer and a fixed angle scale centered on the pan shaft, record three round trips between 1,520 and 1,470 high ticks in one video. Pause at each endpoint until the pointer is stable. Read the settled angle and spread at each endpoint and count frames from first detectable motion to settling. The prior roughly 4° photo result gives the expected scale for framing. The calibrated pointer readings from this run establish the physical angle change.

If the video also shows an LED or other marker synchronized with the first changed command pulse, use marker-to-motion frames to estimate command-to-motion delay. Record the video frame rate and the marker-to-pulse timing uncertainty. For measurements without a command marker, report motion duration from first visible motion and leave command latency pending. The camera can serve as a bench measurement for this test before the IMU is remounted.

For the standalone pan timing run, use the PlatformIO `pan_delay` environment. It uses the board's active-low PC13 user LED and keeps the servo signal on PA6. Leave servo power off while flashing and checking the LED. Put the LED and pointer in the same phone shot, preferably near the same image row and at the highest available recording frame rate. The LED is off at 1,520 ticks and on at 1,470 ticks. A running SWD write to `requested_high_ticks` selects one of those two settings. The firmware changes the LED after the timer rollover that starts the first new PWM pulse and records the elapsed timer count in `marker_after_update_ticks`. Check that count and the applied command on each step. Use the first frame with the new LED state and the first frame with sustained pointer motion to estimate delay. Report the recording's frame spacing and the direction of each step. This definition starts at the leading edge of the first changed pulse. [STM32F1 timer reference](https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107-advanced-armbased-32-bit-mcus-stmicroelectronics.pdf#page=375)

For rotation about a fixed joint axis, project the bias-corrected gyro vector onto the signed unit vector of that axis in sensor coordinates. Integrating the projected rate over the measured intervals estimates relative angle. The static angle reference establishes absolute horn angle within the fixture. Check for clipping at the inherited ±250 °/s gyro range and assess drift and alignment against the settled angle reference. During motion, acceleration from the rotating fixture can contaminate a gravity-based angle estimate.

The two catalog speed figures correspond to average rates of approximately 240 °/s and 286 °/s over 60°. A fast move can therefore exceed the inherited gyro range. Use the inherited range for the stationary remount check, then verify headroom for the initial motion trials. If higher range is needed, validate the matching count conversion and stationary correction before comparing motion runs.

The inherited ESP8266 stream observes data-ready at roughly 10 ms sample intervals. The timestamp represents a poll event, and the sensor filter and onset rule can delay detection. USB receipt times include transport and buffering. Record the measurement resolution and uncertainty with the delay. Use a verified faster or independently timed motion measurement if those limits obscure the delay of interest.

## Reuse the fixture for standalone tilt

Reuse the `pan_delay` firmware, pointer fixture and PC13 marker for a standalone tilt servo of the same model. With the 5 V servo supply off, unplug pan and connect only tilt to PA6, the separate servo supply and the shared ground. Center the protractor on the tilt shaft. After confirming clearance, verify the 1,520-tick command before applying servo power and record the three marked round trips in one clip. Record the shaft orientation and load to distinguish this bench condition from the installed tilt axis carrying the payload.

## Deadline demo comparison

For the first loaded feedback test, mount the MPU-6500 on the payload and keep pan fixed. Capture a small tilt step within the verified mechanical and electrical limits before closing the loop. For the feedback comparison, mark the base's start and end positions. Use those marks and a similar hand motion for three paired trials at fixed PWM and with feedback. Keep the payload, target angle and capture window consistent.

Log timestamps, estimated payload pitch, requested pulse width and the operating mode. Compare peak error and RMS error over each matched window. Note visible oscillation, saturation, missing samples or resets. Report the observed repeatability of the hand disturbance with the results. The setup measures payload error using one IMU. It does not independently measure the base angle unless an external bench reference is recorded.

## Run records

Keep per-run observations in [the characterization log](servo-experiment-log.md). Record the run ID, hardware and firmware, calibration file, fixture and axis, angle reference and resolution, supply and load, commanded and observed pulses where available, timing method, and measurement limitations. Store new raw captures under `data/raw/` and analysis under `results/`. Keep the raw capture for any interrupted or rejected run and explain its disposition.
