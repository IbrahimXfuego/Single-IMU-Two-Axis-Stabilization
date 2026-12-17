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
