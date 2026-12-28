# Single-IMU Two-Axis Inertial Stabilization

New, independent project seed. The previous Visual Tracking project is not part of this project. The only inherited material is the existing MPU-6500 calibration, its measurement evidence, associated ESP8266 acquisition firmware and Python tooling.

**First powered tilt comparison complete.** The [folded-paper trial](results/tilt-loop-comparison-20261227.png) gave 0.752° fixed versus 0.350° feedback RMS error during the hold. Repeat twice more to check consistency. See the [controller procedure](firmware/stm32/imu_diagnostic/TILT_LOOP.md).

## Hardware and components

| Qty | Component | Role |
|---:|---|---|
| 1 | STM32F103C6T6A Blue Pill | IMU interface, control loop and servo PWM |
| 1 | MPU-6500 six-axis IMU | Sole operational sensor, mounted on the tilt horn |
| 2 | JX PDI-6225MG-300 positional servos | Pan and tilt |
| 2 | Servo horns | The pan horn supports the tilt servo. The tilt horn carries the IMU. |
| 1 set | Moving base plate, fasteners and sensor mount | Mechanical support |
| 1 | External servo power supply | Capacity for simultaneous loaded operation still needs verification |
| 1 | ST-Link V2 | Programming and debugging |
| 1 | CP2102 USB-to-serial adapter | Bench measurements |
| As needed | USB data cables and interconnects | Programming, logging and signal connections |

The ESP8266 NodeMCU was used for [earlier calibration](hardware/phase1_bom.md). The same IMU is used on the STM32 assembly. See the [calibration summary](docs/calibration/summary.md) for its measured identity.

Read [PROJECT_STATUS.md](PROJECT_STATUS.md), [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), [AGENTS.md](AGENTS.md), and [ROADMAP.md](ROADMAP.md) before proceeding. The [calibration summary](docs/calibration/summary.md) explains the measured values. The [original experiment log](EXPERIMENT_LOG.md) records their provenance.

Use the [single-servo bench procedure](docs/single-servo-characterization.md) for the remounted IMU check and actuator tests. Record new sessions in the [characterization log](docs/servo-experiment-log.md).

Open [the STM32 signal-check folder](firmware/stm32/servo_signal_check/) as a separate VS Code PlatformIO project. It uses ST-Link V2 to program the STM32F103C6 and generates a fixed pulse for measurement with the servo disconnected.

The [STM32 IMU diagnostic](firmware/stm32/imu_diagnostic/README.md) provides serial and SWD acquisition with servo outputs inactive. The optional [PA7 bench build](firmware/stm32/imu_diagnostic/README.md#pa7-tilt-bench) records single steps or three bounded round trips. The December 25 captures are under `data/raw/`, with the corresponding reports under `results/`.

## Existing ESP8266 calibration tooling

- Python dependencies: `python -m pip install -r requirements.txt`.
- Software-only tests: `python -m unittest discover -s tests -v`.
- Existing PlatformIO environments: `i2c_scanner` and `imu_stream` (NodeMCU ESP8266, not STM32). These are preserved for calibration reproduction.
- Historical wiring: `hardware/phase1_bom.md`. Historical sensor procedure: `docs/calibration/phase1.md`.
- Canonical calibration constants: `data/processed/imu-full-20261215-234125.json`.
- Raw captures (including excluded/unaccepted calibration attempts), fitted parameters, original diagnostic JSON and plots are preserved and deliberately not gitignored. Do not alter raw captures. Check the experiment log and fit report to distinguish accepted from rejected runs.

The designated GitHub remote is [IbrahimXfuego/stabilization](https://github.com/IbrahimXfuego/stabilization). Check [PROJECT_STATUS.md](PROJECT_STATUS.md) for publication status. Exclude credentials, build outputs and local caches.
