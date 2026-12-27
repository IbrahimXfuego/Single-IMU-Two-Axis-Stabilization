# STM32 remounted IMU diagnostic

Separate PlatformIO project for the STM32F103C6T6A. Uses libopencm3, nominal 8 MHz HSI and TIM2 microsecond timestamps. PA6/PA7 are floating inputs; TIM3 is unused. Keep external servo power off.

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
