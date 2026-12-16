# Single-servo bench characterization

The goal is to measure how one positional servo responds to changes in control pulse width with its base fixed. Work through the steps in order and review the evidence from each before moving on. The immediate experiment is the unpowered-servo IMU check.

## 1. Identify the hardware and operating bounds

The first servo is the **JX PDI-6225MG-300**, identified by the user. The product listing gives speed ratings of 0.25 s per 60° at 4.8 V and 0.21 s per 60° at 6.0 V. It lists a nominal 1,520 µs pulse and 330 Hz frame rate. Its stated 300° maximum conflicts with the 320° given in the same listing for 500–2,500 µs. A distributor gives 295° and lists a different deadband. Treat these as published specifications with discrepancies and establish the usable travel on the actual fixture. [JX product listing](https://www.reacherbrushless.com/product/product-6-423.html) · [Distributor specifications](https://www.asiatees.com/display?c=product-int&id=165768)

- Check the label and any unit-specific instructions for the connector pinout, logic level, accepted frame periods and peak current requirements. The listed voltages are test points for the quoted performance. Confirm the bench supply and command source before choosing the operating settings.
- Record the available supply and its current capability, pulse source, fixture, angle reference, and waveform capture equipment. Check signal compatibility, the supply return connection, and how servo power can be cut quickly.
- Fix the servo body to a stationary fixture. Begin with the horn clear of linkages and hard stops. Secure the IMU and provide cable slack for the planned motion. Choose an interior command interval based on the confirmed specification and fixture clearance before applying power. Stop if the horn binds or the supply dips enough to reset the electronics.

## 2. Check the remounted MPU-6500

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

## 3. Measure settled angle versus pulse width

After confirming the hardware and remount check, start with a small step between two documented interior pulse widths. Measure the actual pulse at the servo input if the equipment allows. Read settled horn angle against a marked scale or other independent fixture reference. Record the zero reference, angle resolution, supply voltage, load and command approach direction. Repeat the step in both directions before adding more points within the verified interval.

Pulse width is the input and measured horn angle is the output. Their local slope, change in angle divided by change in pulse width, gives degrees per microsecond over the tested interval. Scatter across repeats gives repeatability. Comparing the same command approached from each direction can reveal direction dependence. A difference alone cannot identify the internal cause. Keep angles continuous across the reference wrap if the tested interval crosses it.

## 4. Measure response to a timed step

Use the first valid waveform capture to decide which timing metrics the apparatus can resolve. Record the first changed pulse at the servo input and the motion measurement on a shared timebase, or use a shared event with a measured alignment uncertainty. A measurement of command issue time can be retained separately to quantify scheduling delay. Define motion onset against the stationary rate noise using a documented threshold and persistence rule. Record command-to-detected-motion delay, peak rate, and the time to enter and stay inside a declared band around final position when the data supports it. Repeat in both directions and keep per-run values.

For rotation about a fixed joint axis, project the bias-corrected gyro vector onto the signed unit vector of that axis in sensor coordinates. Integrating the projected rate over the measured intervals estimates relative angle. The static angle reference establishes absolute horn angle within the fixture. Check for clipping at the inherited ±250 °/s gyro range and assess drift and alignment against the settled angle reference. During motion, acceleration from the rotating fixture can contaminate a gravity-based angle estimate.

The two catalog speed figures correspond to average rates of approximately 240 °/s and 286 °/s over 60°. A fast move can therefore exceed the inherited gyro range. Use the inherited range for the stationary remount check, then verify headroom for the initial motion trials. If higher range is needed, validate the matching count conversion and stationary correction before comparing motion runs.

The inherited ESP8266 stream observes data-ready at roughly 10 ms sample intervals. The timestamp represents a poll event, and the sensor filter and onset rule can delay detection. USB receipt times include transport and buffering. Record the measurement resolution and uncertainty with the delay. Use a verified faster or independently timed motion measurement if those limits obscure the delay of interest.

## Run records

Keep per-run observations in [the characterization log](servo-experiment-log.md). Record the run ID, hardware and firmware, calibration file, fixture and axis, angle reference and resolution, supply and load, commanded and observed pulses where available, timing method, and measurement limitations. Store new raw captures under `data/raw/` and analysis under `results/`. Keep the raw capture for any interrupted or rejected run and explain its disposition.
