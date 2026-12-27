# STM32 remounted IMU diagnostic

Separate PlatformIO project for the STM32F103C6T6A. Uses libopencm3, nominal 8 MHz HSI and TIM2 microsecond timestamps. In the two diagnostic builds PA6 and PA7 are floating inputs and TIM3 is unused. Both the optional tilt_bench environment below and the separate [tilt_loop controller](TILT_LOOP.md) can drive PA7. The controller needs a two-way UART connection, including adapter TX to PA10. Keep external servo power off.

Wiring: MPU-6500 breakout 3.3 V, common ground, PB6 SCL, PB7 SDA. Open-drain GPIO I2C requires pull-ups to 3.3 V (verify breakout pull-ups). Address 0x68 only; requires WHO_AM_I 0x70. USART1 TX PA9 to 3.3 V USB-UART adapter RX, common ground; leave adapter VCC and TX disconnected. ST-Link is for SWD programming. Keep BOOT0 low for normal execution.

Matches historical register settings: nominal 100 Hz data-ready, +/-250 deg/s, +/-2 g, gyro/accel filter configuration 3, 115200 baud, raw packet sequence/timestamp/accel/gyro/temperature/identity. Uses software I2C with nominal 5 us half-cycle plus software overhead; bus speed and HSI accuracy are unmeasured. Polling timestamps represent observed ready status. Sequence gaps indicate failed sample reads, and long intervals can indicate missed sensor updates. Startup validates identity and readback of settings, and retries on errors.

Build the serial-streaming diagnostic with `pio run -d firmware/stm32/imu_diagnostic -e imu_diagnostic`. If the STM32 is already streaming, capture directly. For serial upload, leave servo power off, connect the adapter TX to PA10 in addition to the receive path, set BOOT0 high and BOOT1 low, reset into the bootloader, then use `pio run -d firmware/stm32/imu_diagnostic -e imu_diagnostic -t upload --upload-port PORT` with the actual port. Set BOOT0 low and reset to run the uploaded diagnostic. For an ST-Link upload of the same serial-streaming image, build it as described above and program its ELF over SWD after identifying the target.

From the repository root, replace COMx with the actual adapter port. Record mounting pose and axis nearest tilt shaft, then hold still. Use a unique run ID and capture:

```powershell
$run = Get-Date -Format yyyyMMdd-HHmmss
$cal = 'data/processed/imu-full-20261215-234125.json'
$csv = "data/raw/imu-remounted-$run.csv"
python -m src.calibration.log_imu COMx $csv --seconds 15 --calibration $cal
python -m src.calibration.analyze $csv --calibration $cal --origin measured | Set-Content "results/imu-remounted-$run.json"
```

Open a 115200 baud terminal and reset to see the address/identity banner and stream before capture; close it before running the logger. Inspect any errors. An identity reading alone does not establish stationary bias or mechanical alignment. Compare stationary statistics against the historical z-plus check; investigate changes in temperature, mounting, wiring, timing and bias before deciding on recalibration.

On Linux, select the enumerated `/dev/ttyUSB*` device and use a Python environment with PySerial. For the same MPU-6500 used in the December 25 run, compare with `data/processed/imu-bench-calibration-candidate-20261225.json` as a separate bench candidate. The December 25 UART stream delivered about 71–72 samples/s even though the IMU was configured for 100 Hz. Use the recorded MCU intervals for integration.

## Preferred bench path: ST-Link only (SWD)

`imu_swd` uses a 256-record circular SRAM buffer. Each 24-byte record contains raw sensor values and sequence/timestamp. The producer publishes a count after writing each record; the host reads small batches through OpenOCD while the target runs, detects overrun, and writes the same CSV columns as the serial logger. Host timestamps are batch receipt times; analysis uses MCU timestamps. At 100 Hz the ring holds about 2.56 s, so host reads must keep up. No USB-UART adapter or PA9/PA10 connection is needed. PA6/PA7 stay floating inputs. SWD uses PA13 (SWDIO), PA14 (SWCLK), GND and the appropriate target supply/reference connection.

Build and upload the `imu_swd` environment only after confirming the target chip and flash capacity:

```powershell
pio run -d firmware/stm32/imu_diagnostic -e imu_swd
pio run -d firmware/stm32/imu_diagnostic -e imu_swd -t upload
```

Close any other debugger sessions. Leave the target running, keep both servos unpowered, document the physical pose, then capture and analyze from the repository root:

```powershell
$run = Get-Date -Format yyyyMMdd-HHmmss
$cal = 'data/processed/imu-full-20261215-234125.json'
$csv = "data/raw/imu-remounted-swd-$run.csv"
python -m src.calibration.log_imu_swd $csv --seconds 15 --calibration $cal
python -m src.calibration.analyze $csv --calibration $cal --origin measured | Set-Content "results/imu-remounted-swd-$run.json"
```

The logger uses the `imu_swd` ELF symbol addresses, so flash the corresponding image before capture. OpenOCD communicates via local Tcl port 6671. A failed/partial recording stays on disk and must be excluded from completed runs. Sustained live SRAM-read throughput, sensor communication, and timing remain hardware checks.

## PA7 tilt bench

The explicit `tilt_bench` environment adds USART1 RX on PA10 and TIM3 channel 2 on PA7. PA6 remains an input. Use regulated board power, common ground, CP2102 RXD to PA9 and 3.3 V logic TXD to PA10. Avoid competing power sources. Keep pan unplugged and servo power off for programming. With BOOT1 low, set BOOT0 high and reset for serial programming. Return BOOT0 low and reset for normal operation.

Build with `pio run -d firmware/stm32/imu_diagnostic -e tilt_bench`. Use the corresponding binary and a serial uploader with readback verification. The application uses 115200 8N1. Bootloader communication uses 115200 8E1 here.

**Do not rely on pulse cutoff to hold position.** Version 1 could truncate the last pulse. A loaded test showed an additional 8.7° of rotation, which did not recur in the first version 2 trial. Support the mechanism so it cannot fall if the servo loses torque. The separate supply switch removes motor power. Firmware cannot disconnect that supply.

- At startup CCR2 is zero. Commands are ASCII with LF only. The default host action `inspect` sends `!INFO` and expects zero ticks. `disconnected-check` actively generates pulses and requires the PA7 servo lead removed.
- After 25 good samples, `!HOLD` selects 1,520 ticks for at most about 60 s. The host `hold` action ends while this signal is still active. A separate `!STEP` request is accepted only after at least 1 s at hold. It selects 1,500 ticks and times out to zero after about 3 s unless a return is requested. The frame is 3,030 nominal microseconds. There is no automatic return move.
- `!STOP`, sensor faults and invalid complete commands disable pulses. The watchdog starts on the first hold. After a stall the MCU may reset. Neither a reset nor cutting PWM guarantees a stationary load.
- For hold and step, `update_us` estimates the first changed frame start from TIM2 time minus TIM3 phase at the update event. The firmware checks the PA7 input level early in the high interval and shortly after the compare. It cannot independently verify the oscillator, pulse width or signal voltage at the servo. Version 2 stages a zero compare on stop, fault or timeout. The in-progress pulse finishes and the first empty frame starts at the next natural rollover. The stop timestamp marks that rollover. A hardware reset or loss of power can still interrupt a pulse. `now_us` is report time.

A read-only status check with a new output filename from the repository root uses

```bash
python3 -m src.calibration.tilt_bench /dev/ttyUSB0 data/raw/tilt-status-NEW.csv \
  --calibration data/processed/imu-tilt-horn-calibration-candidate-20261227.json
```

The logger accepts versions 2 and 3 for single-step tests and requires version 3 for round trips. After a step it checks the time to cutoff against an integer number of frames (within 10 timer ticks for timestamp uncertainty), checks the low PA7 readback and continues logging for 1.2 s. The logger keeps a sibling `.events.txt` file. Inspect and step recordings have different event sequences. Replay only a complete single-step pair with the procedure in the [experiment log](../../../docs/servo-experiment-log.md).

### Version 3 return test

After a full second at 1,500 ticks, `!BACK` may restore 1,520 at the next frame boundary. Each position following the initial hold times out after 3 s. No more than three STEP commands are accepted per hold session. The final return expires through the same zero-compare path. Only an explicit new hold can start another sequence.

- `roundtrip-check` requires PA7 physically disconnected and both servo supplies off. It tests BACK at idle, three pairs, fourth STEP rejection and final cutoff.
- For loaded tests prefer `supervised` from an interactive Linux terminal. Start with both motors off, pan unplugged, the marked fixture secure, tilt on PA7 and all travel clear. Log through power-up over the same CP2102 connection. After the confirmed 1,520 reference, apply tilt power with hands clear. Enter `GO` only if steady. Any other response cancels. Abort on binding, repeated jerks, buzzing or reset by cutting motor power. The host waits up to 50 s for confirmation, rechecks the hold and requests three pairs at roughly 1.7 s intervals. Switch off immediately after the test.
- `roundtrip` requires an existing active 1,520 reference. It cannot observe faults between sessions. Use `supervised` to avoid that gap. Each action needs a fresh CSV path. Preserve partial captures separately and exclude them from response estimates.

Replay the complete run with the matching events as described in the [experiment log](../../../docs/servo-experiment-log.md).
