# Single-servo characterization log

## 2026-12-16 · Calibration replay and bench planning

- Verified the SHA-256 hashes of all 40 inherited files. All five synthetic tests passed. Refit the preserved stationary gyro run and the six accepted accelerometer faces. The fitted coefficients matched the canonical JSON at full precision.
- Replayed the historical `Z+` stationary and independent tilted captures with the canonical calibration. They contained 1,503 and 1,203 samples at 100.113 and 100.112 Hz respectively, with zero sequence gaps or irregular intervals. The `Z+` corrected gyro means were (−0.02097, −0.02401, −0.01302) °/s. The corrected mean specific-force magnitudes were 1.01409 g for `Z+` and 1.01196 g for the tilted pose. The `Z+` capture is independent of the gyro fit and was used in the six-face accelerometer fit.
- Prepared the [bench procedure](single-servo-characterization.md). Hardware tests and firmware rebuild are pending. No serial device, servo specifications, or measured servo results were available in this session.

See the [original experiment log](../EXPERIMENT_LOG.md) for the conditions of the inherited measurements.

## 2026-12-16 · Servo identification

- The user identified the first servo as JX PDI-6225MG-300. Added the published ratings and the conflicting travel figures to the [bench procedure](single-servo-characterization.md).
- The advertised 6 V speed translates to approximately 286 °/s over 60°, above the existing gyro range of ±250 °/s. Added a range check for the motion trials. This is a calculation from catalog data. No hardware test was performed.
- Bench supply capability, pulse source, fixture clearance, and angle and timing references remain to be confirmed.

## 2026-12-16 · Servo-first signal check build

- The user selected VS Code with PlatformIO and ST-Link V2, confirmed the STM32F103C6T6A marking, and reported a 5 V, 1 A servo supply and no oscilloscope.
- Built the disconnected-servo signal check in debug mode using PlatformIO Core 6.2.0, `ststm32@20.1.0`, and CMSIS. PlatformIO reported 424 bytes of flash usage and 36 bytes of static RAM usage. The ELF contains `measured_high_ticks` and `measured_frame_ticks`.
- The firmware is configured for a nominal high interval of 1,520 ticks and a frame of 3,030 ticks. Both timers share the same nominal 8 MHz clock. The PA8-to-PA0 capture has yet to be measured on hardware. No upload or powered servo test was performed.

## 2026-12-16 · First STM32 hardware loopback attempt

- The user confirmed the JX servo was unplugged and connected the STM32 to the laptop through ST-Link V2. OpenOCD reported approximately 3.27 V at the target and detected the 32 KiB STM32 over SWD. USB access initially required a temporary per-device ACL.
- Backed up the existing target flash locally and programmed and verified the signal-check image from commit `f55c27c`. TIM1's configured frame and high interval read back as 3,030 and 1,520 ticks. These are timer settings.
- The two loopback values stayed zero both before and after reseating the jumper. With PA8 forced low and then high, the GPIO readback changed on PA8 but remained low on PA0. PA0 read high with its internal pull-up enabled. The user identified that the jumper was on A6 and A0 during this attempt.

## 2026-12-16 · Verified PA6-to-PA0 hardware loopback

- Moved the PWM output to TIM3 channel 1 on PA6, retaining TIM2 capture on PA0. Built the revised firmware in PlatformIO debug mode and programmed and verified it through ST-Link V2 at 480 kHz SWD. The user left the servo unplugged.
- The first two reads and three additional reads after reset all showed 1,519 high ticks and 3,029 frame ticks. The verification accepted deviations up to one tick from the configured 1,520 and 3,030 counts. Both timers use the same nominal clock, so this verifies the pulse reaching PA0 in timer counts. Absolute timing and the servo's angle remain unmeasured.

## 2026-12-16 · First powered pan observation

- The user connected the pan servo signal to PA6, unplugged the tilt servo electrically, and kept the tilt assembly attached mechanically. On applying power, the user observed the pan servo rotate the assembly. This is a motion observation with the tilt assembly attached.
- The flashed firmware's nominal command is 1,520 high ticks per 3,030-tick frame. A live verification attempt was blocked by USB permissions. No angle value or settling behavior was reported for this observation.
- The user secured the pan servo to a fixed base and chose the attachment as the stationary reference. Align a moving index with a mark on the attachment at the settled position to establish local zero. Capture the next angle against those marks with the same fixture and supply.

## 2026-12-16 · Powered pan baseline check

- The user supplied front and oblique overhead photos of the fixed-base fixture at the initial pan position. The photos document the attached tilt assembly and cable arrangement. They show one commanded pose from different angles, so they provide no measured angular displacement. Use this pose as the local zero.
- Read the running TIM3 configuration over ST-Link V2 at 480 kHz SWD. PA6 was enabled. The prescaler divided by eight, the programmed high interval was 1,520 counts, and the programmed frame was 3,030 counts. OpenOCD reported about 3.27 V at the STM32 target. This is the debugger's target-voltage reading. Servo supply voltage under motion was not measured.
- The bench remains at the initial command. The next measurements need a visible fixed reference and moving index in the same overhead view at each settled pose.

## 2026-12-16 · Pan sweep, first positive command

- Changed the live PA6 command from 1,520 to 1,570 high ticks while holding the frame at 3,030 ticks. ST-Link readback confirmed the new compare value. The target stayed running without a reset or firmware upload.
- The user reported no visible pan movement. Read-only SWD diagnostics confirmed that TIM3 was counting, the high interval was still configured at 1,570 ticks, and PA6 read both logic states across 40 asynchronous samples (24 high, 16 low). This checks the MCU pin. Pulse shape at the servo connector, common ground, and servo supply voltage under load remain unverified. No calibrated angle measurement was taken.
- The user subsequently confirmed the PA6 signal lead and shared ground were connected. The pan servo was holding its position quietly, with no visible movement. Supply voltage at the servo and pulse shape at the connector were not measured.
- A subsequent SWD read found the running PA6 command at 1,520 high ticks in the same 3,030-tick frame. The user reported no visible movement at the baseline check. No angle or repeatability result was recorded.
- Applied the opposite step from 1,520 to 1,470 high ticks with the frame held at 3,030 ticks. ST-Link readback confirmed 1,470. The user reported slight visible movement. The direction and magnitude remain unmeasured. Held the command for a photo to compare against a matching overhead view at 1,520 ticks.
- The user supplied the 1,470-tick photo. The moving servo housing and fixed table are visible from an oblique viewpoint. Returned PA6 to 1,520 high ticks in the same frame and verified the setting over ST-Link. The matching 1,520-tick photo and angular comparison are pending.

## 2026-12-16 · Pan return, photographic comparison

- The user confirmed motion on the return from 1,470 to 1,520 high ticks and supplied a photo at each command. Registered the photos using 296 tabletop feature matches with 1.32 px RMS residual in the 452 × 800 px images.
- Compared two long edges of the red label on the moving servo housing after registration. The apparent changes were 4.16° and 3.73° counterclockwise in the registered 1,520-tick image. This gives approximately 4° of image-plane rotation. Local tabletop registration subsets yielded changes of the same sign and similar magnitude.
- The camera viewed the assembly obliquely, and the label was elevated above the tabletop registration plane. Foreshortening and parallax leave the true rotation about the shaft uncalibrated. Retain the result as photographic evidence of motion. A physical angle reference is needed before fitting an angle-versus-pulse slope.

## 2026-12-17 · Standalone pan sweep with protractor

- The user removed the tilt assembly and fitted a pointer and protractor to the pan fixture. The initial photo documents the new load condition. It is separate from the previous trial with the tilt assembly attached.
- Verified PA6 at 1,520 high ticks per 3,030-tick frame before the user powered the servo. The user observed a move on power-up. With the user recording, applied three round trips to 1,470 high ticks and back to 1,520. The first step followed a 3 s wait and the command was held about 2.2 s at each endpoint. ST-Link readback matched all six commands. The final command was 1,520.
- Analyzed the private 23.6 s video using decoded frame timestamps (typically 34 ms apart, with gaps up to 101 ms). Registered the fixed protractor and housing landmarks across frames and fitted the wooden pointer direction. The near-overhead view supports approximate relative angles. The camera moved slightly, so small differences between repeated readings include tracking uncertainty.

| Round trip | Stable 1,470-tick video window (s) | Stable return at 1,520 ticks (s) | Paired angle difference (°) | Return 20–80% motion time (s) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 3.40–4.50 | 5.40–6.80 | 2.3 | ~0.07 |
| 2 | 8.05–8.95 | 9.60–10.90 | 2.7 | ~0.20 |
| 3 | 12.05–13.38 | 14.30–17.90 | 1.9 | ~0.07 |

- Paired differences use each stable window's median pointer direction. The mean difference was approximately 2.3° per 50 ticks, giving a local magnitude of about 0.046° per tick with the tilt assembly removed. The three return positions differed by about 0.5° in the image-based measurements. This spread includes measurement noise and camera movement.
- Return motion times use the first sustained crossings of 20% and 80% of travel in a five-frame median-filtered trace. These are coarse visible movement estimates. Some transitions span only a few frames, and a precise settling time or command-to-motion delay was not measured. There was no command-synchronized marker in the footage.

## 2026-12-17 · PC13 marker preflight

- Built both PlatformIO environments and flashed and verified `pan_delay` with the servo supply off. An SWD command changes the PA6 pulse width at a timer rollover. The firmware then updates the onboard PC13 LED so the video can show the first changed pulse and the pointer motion on a common timebase.
- Applied and verified 1,470 and 1,520 high ticks with 3,030 ticks per frame. PC13 read low at 1,470 and high at 1,520. TIM3 read 3 ticks immediately after the marker write in both directions. Returned the firmware to the 1,520-tick baseline for the powered recording.

## 2026-12-17 · PC13-marked pan sweep

- After the user started recording, applied three round trips on the standalone pan fixture with a 3 s lead-in and about 2.2 s per endpoint. PA6 command readback was 1,470, 1,520, 1,470, 1,520, 1,470 and 1,520 high ticks in a 3,030-tick frame.
- Verified the PC13 output state on each command. Marker counter readings were 4, 4, 4, 3, 4 and 3 nominal microsecond ticks after timer rollover. The final command was 1,520.

### Video timing results

Analyzed the private 23.6 s recording using decoded frame timestamps. The blue LED and pointer appear in the same image. For the LED timestamp, used the first visible change, including partially lit or dimmed transition frames. Registered the fixed protractor and housing landmarks before fitting the pointer line. Motion onset was the first frame at least 1° from the pre-step median in the direction of travel, with at least two frames meeting the threshold in the next three-frame window including that frame. Settling was the first frame within ±1° of the endpoint median for at least 0.30 s, using a three-frame median-filtered trace.

| Step | High ticks | LED change (video s) | Detected motion (video s) | Marker-to-motion (ms) | Marker-to-settle (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,470 | 4.161 | 4.261 | 100 | 0.60 |
| 2 | 1,520 | 6.375 | 6.476 | 101 | 0.23 |
| 3 | 1,470 | 8.590 | 8.691 | 100 | 0.20 |
| 4 | 1,520 | 10.804 | 10.905 | 101 | 0.23 |
| 5 | 1,470 | 12.986 | 13.086 | 100 | 0.17 |
| 6 | 1,520 | 15.200 | 15.267 | 67 | 0.23 |

- Detected movement followed the marker by two or three frames. The median was about 0.10 s. Typical frame spacing was 34 ms. Exposure, rolling shutter, the 1° threshold and pointer tracking limit interpretation of faster motion. The marker starts at the leading edge of the first changed PWM pulse, about 1.5 nominal milliseconds before that pulse ends.
- Five of the six visible responses settled in roughly 0.17–0.24 s at the stated band. The first took about 0.60 s. These are standalone pan results at the tested commands and fixture. A loaded timing run is a separate condition.

## 2026-12-17 · PC13-marked standalone tilt sweep

- The user confirmed the tilt servo is also a JX PDI-6225MG-300 and connected it to the same PA6 signal and separate servo supply with the pan unit unplugged. Verified 1,520 high ticks in a 3,030-tick frame and PC13 off before servo power was applied.
- With the user recording, ran three round trips between 1,520 and 1,470 high ticks, with a 3 s lead-in and about 2.2 s per endpoint. ST-Link confirmed all six commanded widths and PC13 states. Marker counter values were 4, 4, 4, 3, 4 and 3 ticks after rollover. The final command was 1,520.

### Video angle and timing results

Analyzed the private 21.7 s clip using 648 decoded video frames with typical spacing of about 33 ms. Registered protractor and stationary servo-body features, fitted the pointer direction, and detected blue LED transitions. Used the same motion and settling criteria as the pan timing run. The angle difference for each round trip is the difference between median pointer directions at the settled 1,470-tick position and its following 1,520-tick return.

| Round trip | Paired angle difference (°) | Delay to 1,470 (ms) | Delay to 1,520 (ms) | Settle at 1,470 (s) | Settle at 1,520 (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.2 | 100 | 33 | 0.37 | 0.20 |
| 2 | 5.1 | 67 | 67 | 0.30 | 0.17 |
| 3 | 5.1 | 68 | 67 | 0.34 | 0.20 |

- Mean settled difference was about 5.1° for 50 ticks, giving a local gain magnitude of about 0.10° per tick. The three settled return angles spanned about 0.3° in the video measurements, including tracking and camera error.
- LED transitions occurred at approximately 4.026, 6.241, 8.455, 10.670, 12.851 and 15.066 s. Detected motion followed one to three frames later. The median was about 67 ms, with resolution limited by video frame spacing and rolling shutter. Onset is the same sustained 1° criterion used for pan. The settling band was ±1° for at least 0.30 s.
- These standalone results apply with a pointer instead of the installed tilt payload. The video file remains outside the repository.

## 2026-12-23 · Installed mechanism, remounted IMU acquisition preflight

- User confirms both installed servos have their external power supply off and the MPU-6500 is wired to the Blue Pill. Pose and nearest tilt-shaft sensor axis are pending confirmation, as are cable clearance and strain relief. No motion commands were sent.
- Added separate `firmware/stm32/imu_diagnostic` project using libopencm3 on the STM32F103C6 board profile. Existing servo and ESP8266 source files preserved. Matches historical sensor settings and packet format; software I2C timing and HSI accuracy require bench validation. PA6/PA7 configured as floating inputs, TIM3 unused.
- PlatformIO build succeeded using ststm32 20.1.0: 4,664/32,768 flash bytes (14.2%) and 132/10,240 static RAM bytes (1.3%, excludes stack). Five synthetic Python tests passed. No target programming or hardware sensor reading took place. Windows screenshot shows ST-Link driver warning; PySerial enumerates no COM ports. Need working SWD target detection and USB-UART receive path.
- Replayed historical z-plus stationary check using the canonical full calibration. 1,503 samples in 15.003 s, 100.113 Hz, zero sequence gaps, irregular intervals and clipping. Corrected gyro means X/Y/Z -0.02097/-0.02401/-0.01302 deg/s and sample std 0.04339/0.04753/0.04496 deg/s. Corrected mean specific-force magnitude 9.94478 m/s² (1.0141 g), temperature 32.421–32.552 C. These are historical measurements; no remounted sample has been acquired. No recalibration decision yet.
- Local restored directory is an archive without `.git`; status/commit history unavailable. No push or remote action.

### ST-Link-only capture path

- User chose SWD acquisition instead of USB-UART. Added `imu_swd` variant with a 256-record (6,144-byte) ring and a host OpenOCD reader (`src/calibration/log_imu_swd.py`). Producer publication counter and host overwrite checks protect against accepting overwritten batches. The CSV uses historical fields/calibration; host timestamps are batch receipt times. Both PWM pins remain floating inputs.
- Both PlatformIO environments built. SWD variant uses 4,224 of 32,768 flash bytes (12.9%) and 6,284 of 10,240 static RAM bytes (61.4%, excludes stack). UART variant rebuilt with prior size. Five existing synthetic tests passed, and an additional synthetic SWD batch decode and calibrated CSV check passed (six records, 50 ms synthetic interval). No hardware data implied.
- OpenOCD access attempt failed with `Error: open failed`. Resolve ST-Link USB driver/access before target identification and programming. No COM port is needed for this path. Hardware streaming throughput, sensor identity, pose, and stationary readings remain unverified.

## 2026-12-25 · STM32 acquisition on the other computer

- Imported the five raw captures and their reports from the user-supplied handoff. The serial acquisition reached 70.72–72.26 Hz over the five runs with zero sequence gaps. Replayed the reports on December 27 and reproduced the sample counts, rates, corrected gyro means and corrected acceleration magnitudes. The original ESP8266 data and calibration matched all 40 recorded file checksums.
- The [December 25 calibration candidate](../data/processed/imu-bench-calibration-candidate-20261225.json) changes only gyro bias. On the independent stationary capture `171357`, the corrected gyro means were (−0.02391, +0.01554, +0.01333) °/s and the mean specific-force magnitude was 9.8526 m/s² at 29.13–29.79 °C.
- The archive includes two stationary captures made with the original calibration, one interrupted manual-motion attempt, and a usable manual tilt-and-return trial. The latter shows an outbound rotation dominated by negative sensor X and positive sensor Y. Establish the signed axis again if the mount orientation changes. These UART results do not verify live SWD ring throughput.

## 2026-12-27 · Current tilt-horn stationary check

- The user reattached the MPU-6500 to the tilt horn and confirmed a steady hold for capture. Recorded the running STM32 diagnostic via CP2102 at 115200 baud. Rebuilt both diagnostic targets in PlatformIO on this computer and ran the five existing synthetic calibration tests. UART used 4,664 bytes of flash and 132 bytes of static RAM. SWD used 4,224 bytes of flash and 6,284 bytes of static RAM. No reflash was needed for the UART capture.
- Run `20261227-204358` captured 1,058 samples over 15.059 s at 70.19 Hz, with zero gaps, irregular intervals or clipping. With the December 25 candidate, corrected gyro means were (−0.20220, +0.16810, +0.23383) °/s. Mean corrected specific force was 9.9108 m/s² at 29.72–30.44 °C. The raw data and report are `data/raw/imu-tilt-horn-stationary-20261227-204358.csv` and `results/imu-tilt-horn-stationary-20261227-204358.json`.
- Repeat run `20261227-204448` also recorded 1,058 samples at 70.19 Hz, with no gaps, irregular intervals or clipping. Corrected gyro means with the December 25 candidate were (−0.20472, +0.15781, +0.23847) °/s and mean specific force was 9.9104 m/s², at 29.78–30.49 °C.
- Fitted a [current-mount gyro-bias candidate](../data/processed/imu-tilt-horn-calibration-candidate-20261227.json) from `204358` alone, preserving the canonical accelerometer terms and both earlier calibration files. Replaying the independent `204448` recording gave residual means (−0.00252, −0.01030, +0.00464) °/s. Use the [validation report](../results/imu-tilt-horn-stationary-20261227-204448-refit-check.json) as the reference for this mount and temperature. Bias outside these conditions remains unverified.

## 2026-12-27 · Manual rightward tilt and return

The MPU-6500 stayed on the tilt horn. The STM32F103C6T6A continued streaming the IMU diagnostic over CP2102 at 115200 baud, with no new firmware or motor commands. The operator was instructed to keep both motors unplugged, grip the lower casing and lean the whole assembly. They confirmed the top moved right first when facing the tilt horn screw. That direction defines positive for this trial.

- [Lead-in](../data/raw/imu-tilt-horn-manual-20261227-205347.csv) before the movement cue recorded 1,978 samples at 70.32 Hz with [no gaps or clipping](../results/imu-tilt-horn-manual-20261227-205347.json). No deliberate tilt was visible. Excluded from the axis fit.
- [Movement capture](../data/raw/imu-tilt-horn-manual-20261227-205426.csv) recorded 3,169 samples over 45.159 s at 70.15 Hz, 29.84–30.66 °C, with [no gaps, irregular intervals or clipping](../results/imu-tilt-horn-manual-20261227-205426.json).
- Used the December 27 candidate and removed the initial mean residual rate. Integrated each gyro channel by trapezoids over STM32 intervals. Averaged integrated angles over the initial, tilted and final windows selected from the trace. Normalized the outbound vector minus the return vector to estimate the common axis. The two directions were within 0.8° of opposite.
- [Replay result](../results/imu-tilt-horn-manual-20261227-205426-axis.json) gives right-positive sensor XYZ (−0.934, +0.358, −0.016). Projecting onto this direction gives +17.09° outbound, −17.40° back and −0.31° final offset. Mean specific-force directions changed by 17.35° outbound and 16.92° back, ending 0.50° from the initial direction. Alternate windows of 14–20, 27.4–28 and 32–34 s give +17.20° outbound.
- This is one hand movement with a nominal 15° target. The two channels share the same IMU. Gravity constrains inclination only. The fitted direction may include off-axis hand movement. A pan-fixed powered step must independently establish joint alignment and the sign of a pulse change before feedback.

Replay from the repository root with times in seconds from the first MCU sample.

```bash
python3 -m src.calibration.manual_tilt data/raw/imu-tilt-horn-manual-20261227-205426.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json \
  --start 16 20 --hold 27.2 28.2 --end 32 36
```

## 2026-12-27 · First loaded PA7 tilt step

The operator selected CP2102 only. STM32 serial bootloader v2.2 reported ID 0x0412. The first 4,664 bytes of a private 32 KiB backup matched the UART diagnostic. Programmed and verified the first seven 1 KiB pages as needed for the [tilt bench build](../firmware/stm32/imu_diagnostic/README.md#pa7-tilt-bench). Readback matched the 6,680-byte application and all bytes outside those pages were unchanged. Binary SHA-256 was `396b3adfd1df41d299c483e14d8501fc18adda74af5a5e2096f991cf9d6978e8`. The build uses 156 bytes of static RAM excluding stack. No backup or private media belongs in Git.

The JX PDI-6225MG-300 carried the horn-mounted MPU-6500 with the base secured, pan unplugged and a separate nominal 5 V, 1 A servo supply sharing ground. Supply voltage and current under load were not instrumented. CP2102 at 115200 baud provided commands and data. Files use `data/raw/tilt-pa7-ACTION-20261227-HHMMSS.csv` and matching `.events.txt` names. Completed runs have summaries under `results/`.

| Time IST | Action | Observation |
| --- | --- | --- |
| 211116 | inspect | Booted with zero output, 74 samples. |
| 211130 | disconnected-check | PA7 lead disconnected. Step rejected at idle, then hold and step accepted. Output timed out after 3.006 s. 456 samples, no sequence gaps. |
| 211222 | hold | Verified 1,520 ticks before the user switched on power. The user reported a substantial startup rotation and a steady hold. |
| 211256 | step | Rejected recording. Header only, no events. The host opened partway through a UART packet and aborted before sending STEP. It sent STOP. The user switched off. The logger now discards the initial fragment through LF. |
| 211345 | inspect | Confirmed zero ticks. Mean gravity direction was about a quarter turn from the initial pose. There is no timed startup trace. |
| 211401 | hold | Reestablished 1,520 ticks. User powered tilt and confirmed it was steady. |
| 211432 | step | [Raw samples](../data/raw/tilt-pa7-step-20261227-211432.csv), [events](../data/raw/tilt-pa7-step-20261227-211432.events.txt), [response](../results/tilt-pa7-step-20261227-211432-response.json) and [plot](../results/tilt-pa7-step-20261227-211432.png). Final status confirmed zero ticks. Operator instructed to cut power. |

The single loaded change was 1,520 → 1,500 ticks at TIM2 time 217,502,158 µs. The IMU gave 343 samples at 69.87 Hz without gaps, irregular intervals or clipping. The nearest samples were 14.70 ms before and 9.59 ms after the update. MCU timing includes sensor filtering and polling. UART event reporting lengthens the surrounding sample interval. Treat timing as approximate.

Applied the December 27 calibration, removed each channel's mean rate over −1.2 to −0.1 s, integrated with trapezoids and zeroed over the last 0.2 s before the step. Mean angles over 0.75–2.75 s were (+0.130, +0.023, +1.663)° XYZ. Mean specific-force direction changed 1.732°. Decreasing the pulse gave positive Z, about −0.083° per tick locally. The hand-lean axis does not represent this joint. Do not infer a physical right/left label or a repeatable gain yet.

- Sustained Z rate began at 67 ms using two consecutive samples above the larger of 1°/s and five baseline standard deviations. One isolated earlier crossing failed persistence. Peak Z rate was 7.82°/s. The 1° displacement threshold held for 100 ms was first crossed at 210 ms. These onset definitions differ.
- First entry maintained for 0.30 s was 167 ms within ±1° and 295 ms within ±0.25°. The tighter band is more informative for this small step.
- PWM stopped at +3.009 s. The operator saw no movement after the tiny step. Comparing the final 250 ms before cutoff to the available data starting 300 ms after cutoff, the IMU indicated another +8.695° Z with gravity direction changing 8.687° and peak absolute rate 68.1°/s. Both channels share the same sensor. These data cannot distinguish horn, mount or base movement or establish the cause. Exclude this interval from commanded response. Check independent marks and support against loss of torque before any further powered test.

Replay from the repository root with the matching event file beside the CSV.

```bash
python3 -m src.calibration.analyze_tilt_step data/raw/tilt-pa7-step-20261227-211432.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json
```

## 2026-12-27 · Hand rotation facing the IMU

The CP2102 status query returned PA7 at zero ticks and the operator confirmed external motor power off. The installed tilt bench firmware from `524e594` continued streaming MPU-6500 samples. No motion commands or firmware changes. Run `211957` was stationary before the cue (2,826 samples, 70.42 Hz). Excluded it from the motion fit.

For [run 212114](../data/raw/imu-tilt-horn-manual-20261227-212114.csv), the cue was to face the red LED side of the board and turn the entire assembly clockwise like a steering wheel. The operator reported no deliberate pause. The [capture](../results/imu-tilt-horn-manual-20261227-212114.json) contains 2,820 samples at 70.26 Hz, 29.71–30.70 °C, without gaps, irregular intervals or clipping. The December 27 calibration and the local 10–14 s gyro residual were applied.

- Used a short window around the integrated Z extremum at 19.455 s in place of a static hold. The [replay](../results/imu-tilt-horn-manual-20261227-212114-axis.json) gives −18.80° Z outbound and +18.70° Z back, ending about −0.10° on Z. The initial and final gravity vectors differed by 0.20°. The turnaround was moving, so its force direction is only a cross-check. The hand paths deviated from exact opposition by 11.3°. This is an axis check, not a precise angle calibration.
- The fitted outbound axis was (+0.017, −0.027, −0.999) in sensor XYZ. Compare each fitted hand axis to the normalized [powered gyro displacement](../results/tilt-pa7-step-20261227-211432-response.json) via the inverse cosine of the absolute dot product. The first hand trial was 85.2° away from the powered axis. This repeat was 5.5° away, with the opposite sign to the 1,520 → 1,500 step. Use Z as the provisional tilt channel. The earlier hand motion remains valid for a different axis.
- The pre-cue pose was consistent with the IMU orientation recorded after the prior PWM cutoff. This passive trial cannot identify the cause of that change. Continue with power off and check physical references before another powered test.

Replay with the middle interval interpreted as a moving turnaround.

```bash
python3 -m src.calibration.manual_tilt data/raw/imu-tilt-horn-manual-20261227-212114.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json \
  --start 10 14 --hold 19.35 19.55 --end 24 26
```

## 2026-12-27 · PA7 frame-boundary cutoff and loaded repeat

Version 1 wrote zero to the preloaded compare register and immediately generated a software update. That action resets the timer even during a high pulse. The original loaded step ran for 3,009,111 nominal µs before shutdown, or 993 complete 3,030-tick frames plus 321 ticks. This puts the stop well inside the 1,500-tick high interval. The disconnected run also stopped during the high interval, at roughly tick 460. These are MCU timing inferences. There was no independent electrical capture of the last pulse or confirmation of how the servo decoded it.

Version 2 stages zero and waits for natural rollover on STOP, timeout and sensor fault. The logger checks the firmware version before enabling PWM, verifies alignment within 10 ticks and checks the PA7 low readback. Backed up version 1 privately and checked it against the previous readback. Verified STM32 ID 0x0412, programmed via CP2102 and verified the binary and unchanged flash above the first seven pages. The build uses 6,684 bytes of flash and 156 bytes of static RAM, excluding stack. SHA-256 was `b37a10ddd0f66402a73be7c79b679e4a9656b505e6b435ba0fabea9ba57fcba2`.

Same hardware, calibration and recording convention as the initial loaded test. The user confirmed the base and reference marks, IMU attachment, cable slack and clearance. Pan remained unplugged. The 5 V supply behavior under load was not instrumented.

| Time IST | Action | Evidence |
| --- | --- | --- |
| 212338 | inspect | Version 1 off. The mean force direction was 0.23° from the previous post-cutoff pose and 8.46° from its pre-cutoff pose. |
| 212605 | disconnected-check | Version 2 rejected STEP from idle. The 1,500-tick interval ended after exactly 994 frames. PA7 read low. 516 samples. |
| 212659 | hold | Reconnected PA7 with servo power off. Verified 1,520 ticks before the operator applied power. 183 samples. |
| 212725 | step | [Raw IMU](../data/raw/tilt-pa7-step-20261227-212725.csv), [MCU events](../data/raw/tilt-pa7-step-20261227-212725.events.txt), [response](../results/tilt-pa7-step-20261227-212725-response.json). 403 samples at 70.78 Hz. No gaps, irregular intervals or clipping. |
| 212906 | inspect | Operator confirmed motor power off. PA7 low and zero ticks. Mean force direction 0.06° from the version 2 post-cutoff mean. |

The user saw a small movement only at power-on. The loaded 1,520 → 1,500 change registered +1.47° Z with a 1.62° gravity-direction change. Two consecutive samples above the rate threshold began at 24 ms. The sustained 1° displacement threshold was reached at 208 ms. Settling within ±0.25° for at least 300 ms took 279 ms. Sampling intervals were about 14 ms, with a 25 ms interval spanning the step. The two trials do not establish a fixed latency.

The first empty frame was 3,002,730 ticks after the step, exactly 991 complete frames. The full report compares the last 250 ms before cutoff with available samples from +300 ms onward. The [matched comparison](../results/tilt-pa7-cutoff-comparison-20261227.json) instead ends both windows at +420 ms. Integrated Z changes were +8.69° originally and −0.02° on the repeat. Gravity-direction changes were 8.69° and 0.08°. The revised trace showed no comparable jump. One repeat supports the truncated-pulse explanation but does not establish causality or future reliability. Fixture handling and cable loading may also matter.

![Matched cutoff traces](../results/tilt-pa7-cutoff-comparison-20261227.png)

Replay from the repository root, with the event files beside the captures.

```bash
cal=data/processed/imu-tilt-horn-calibration-candidate-20261227.json
python3 -m src.calibration.analyze_tilt_step data/raw/tilt-pa7-step-20261227-212725.csv --calibration "$cal"
python3 -m src.calibration.compare_tilt_cutoff data/raw/tilt-pa7-step-20261227-211432.csv \
  data/raw/tilt-pa7-step-20261227-212725.csv --calibration "$cal" --plot results/tilt-pa7-cutoff-comparison-20261227.png
```

## 2026-12-27 · Loaded tilt in both directions

The STM32F103C6T6A ran version 3 of the PA7 tilt bench. Firmware SHA-256 was `a2a05821c762c21090ba7001fd7a9c3e84df8876cde7973048efaf3f42766c0d`. All three PlatformIO environments built. The bench used 6,784 bytes of flash and 160 bytes of static RAM excluding stack. With PA7 disconnected and motors off, the CP2102 bootloader identified 0x0412. The installed version 2 image matched the private backup. Version 3 readback matched the binary, and flash beyond the seven programmed pages was unchanged.

The marked base was secured, pan unplugged, tilt on PA7 and the MPU-6500 attached to the tilt horn. The separate nominal 5 V, 1 A supply was switched by the operator. Voltage and current were not logged. UART ran at 115200 baud. The existing December 27 calibration was applied. Run names use `data/raw/tilt-pa7-ACTION-20261227-HHMMSS.csv` with adjacent event logs.

| Time IST | Action | Outcome |
| --- | --- | --- |
| 213317 | roundtrip-check | PA7 disconnected. BACK rejected at idle, three pairs accepted, fourth STEP rejected and final cutoff aligned. 1,131 samples. |
| 213431 | hold | Initial reference confirmed before power-up. 183 samples. |
| 213506 | roundtrip | Excluded. On reconnect, status already showed zero ticks about 29 s after starting the hold. No STEP sent. The operator saw slight power-up motion and cut power. The connection gap prevents diagnosing the early stop. |
| 213605 | supervised | Continuous capture across startup and all six changes. The operator confirmed steady startup, small moves only and motor power off afterward. PA7 low at completion. |

The [complete capture](../data/raw/tilt-pa7-supervised-20261227-213605.csv) recorded 3,068 samples over 43.69 s at 70.19 Hz and 29.64–30.31 °C, without sequence gaps, irregular intervals or clipping. [MCU events](../data/raw/tilt-pa7-supervised-20261227-213605.events.txt) establish the first new PWM frame for each transition. The three pairs used continuous 3,030-tick frames and about 1.73 s per move. The final reference expired after 993 complete frames. No further motion command followed.

| Pair | To 1,500 (° Z) | Back to 1,520 (° Z) | Rate onset out / back (ms) | Settling out / back (ms) | Returned gravity vs start (°) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | +1.87 | −1.65 | 25 / 39 | 368 / 269 | 0.051 |
| 2 | +1.55 | −1.64 | 25 / 68 | 339 / 298 | 0.069 |
| 3 | +1.70 | −1.77 | 25 / 25 | 495 / 213 | 0.095 |

[Analysis](../results/tilt-pa7-supervised-20261227-213605-response.json) used each move's −0.7 to −0.1 s mean Z rate as residual bias. Integrated by trapezoids, zeroed on the preceding 0.2 s and compared with the mean at +0.8 to +1.4 s. Rate onset requires two consecutive signed samples above the larger of 1°/s and five baseline standard deviations. Settling requires ±0.25° for 300 ms. Median sustained 1° displacement times were 225 and 212 ms, distinct from rate onset. The typical sample interval was 14 ms and the longest about 26 ms. The measured difference between median rate onsets is about one sample.

Mean local slopes were −0.0853 and −0.0844° per tick. These apply only to this small interval and load. Return consistency uses mean gravity vectors, without an independent absolute angle reference. Gravity changed 0.033° from the final 250 ms before cutoff to 0.3–1 s afterward. Peak absolute corrected Z rate after cutoff was 0.18°/s. No recurrence of the earlier 8.7° jump.

![Three loaded round trips](../results/tilt-pa7-supervised-20261227-213605.png)

Replay with the event file beside the raw CSV.

```bash
python3 -m src.calibration.analyze_tilt_roundtrip data/raw/tilt-pa7-supervised-20261227-213605.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json
```

## 2026-12-27 · Tilt controller bring-up and interrupted baseline

Built the [tilt_loop v1 image](../firmware/stm32/imu_diagnostic/TILT_LOOP.md) in PlatformIO for STM32F103C6T6A. Flash use was 9,380 bytes and static RAM was 196 bytes, excluding stack. Programmed through CP2102 with servo power off and PA7 disconnected. Verified the binary by serial bootloader readback. The binary SHA-256 was `80a280b33aea5b965f87da6450c555fd1278165edbebcf1383972ff6875668b2`. Flash outside the first ten 1 KiB pages was unchanged. Booted with BOOT0 low. The single MPU-6500 remained mounted on the tilt horn. All loop captures use the [December 27 calibration](../data/processed/imu-tilt-horn-calibration-candidate-20261227.json) and a local stationary reference.

- [Disconnected sign test](../results/tilt-loop-shadow-20261227-223234-control.json) at 60.84 Hz overall. The estimated Z excursion was −12.15° to +19.42°. The controller requested 1,500 ticks on negative tilt and 1,520 on positive tilt. Applied ticks and sampled PA7 were zero throughout. The timer ended during motion. This checks direction only.
- Reconnected tilt alone on PA7. Pan remained unplugged. Both servos are JX PDI-6225MG-300. The external supply is rated 5 V, 1 A. Voltage and current under load were not measured.
- [22:37:03](../results/tilt-loop-fixed-20261227-223703.json) timed out at the host's 50 s confirmation gate. Only idle and 1,510-tick reference samples were recorded. The empty device event log contains no acknowledgement. The operator switched off before retrying.
- [22:39:17](../results/tilt-loop-fixed-20261227-223917.json) held 1,510 ticks. The card produced roughly −3.5° at 14–20 s after mode 4 began. The last recorded Z rate was +42.3°/s before [a generic fault](../data/raw/tilt-loop-fixed-20261227-223917.events.txt) at about 25.35 s. The operator reported removing the card and saw no obvious servo motion. The triggering sample was not logged, so the exact fault is unknown. A separate UART check showed idle, zero ticks and PA7 low for 32 samples. Neither interrupted recording qualifies as a comparison run. Retain the existing safety thresholds and remove the spacer only with motor power off.

## 2026-12-27 · First powered tilt feedback pair

Used the same upright rig, LED toward the operator, separate motor supply and PC-connected CP2102. A strip of paper folded once replaced the card under the left edge. The opposite edge stayed down. The operator left the paper in place until motor power was off. The fixed run came first. The nine-second window was selected from the fixed run before starting feedback. Time zero is the first sample after stationary zeroing. Both controllers used the same starting command of 1,510 ticks. Each measured error is relative to its own startup pose.

| Trial | Overall Hz | Timed samples | Hold RMS | Hold peak | Peak including insertion | Hold PWM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Fixed](../results/tilt-loop-fixed-20261227-224207-control.json) | 57.99 | 1,954 | 0.752° | 0.798° | 3.026° | 1,510 |
| [Feedback](../results/tilt-loop-feedback-20261227-224335-control.json) | 58.14 | 1,948 | 0.350° | 0.412° | 2.647° | 1,508 |

[Measured angle and command traces](../results/tilt-loop-comparison-20261227.png). The hold RMS over 24–33 s was about 53% lower with feedback in this pair. The filtered estimate settled near −0.35° versus −0.75° with fixed PWM. The controller made 20 single-tick changes and briefly reached the 1,500-tick floor. Both runs completed their timers with zero sequence gaps, irregular intervals or clipped counts. Both returned to idle at zero ticks and PA7 sampled low. The operator confirmed steady feedback and motor power off.

The accelerometer's full three-dimensional gravity separation between the initial and held poses was 0.845° fixed versus 0.611° feedback. This includes off-axis rotation. The controlled angle uses only sensor Z. The insertion transients occurred at different times and the base angle was not measured independently. Variations in the input, friction and servo deadband can affect the comparison. Two additional pairs are needed before assessing repeatability. Motor voltage and current under load remain unknown.

### Reproduce the comparison

Run from the repository root with the dependencies in requirements.txt.

```bash
cal=data/processed/imu-tilt-horn-calibration-candidate-20261227.json
fixed=data/raw/tilt-loop-fixed-20261227-224207.csv
feedback=data/raw/tilt-loop-feedback-20261227-224335.csv
for capture in "$fixed" "$feedback"; do
  python3 -m src.calibration.analyze_tilt_loop "$capture" --calibration "$cal" --hold 24 33
done
python3 -m src.calibration.compare_tilt_loop "$fixed" "$feedback" --calibration "$cal" \
  --hold 24 33 --output results/tilt-loop-comparison-20261227.png
```
