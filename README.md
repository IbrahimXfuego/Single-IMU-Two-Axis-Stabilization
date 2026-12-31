# STM32 Pan–Tilt Stabilizer

A two-axis gimbal uses one MPU-6500 on the tilt horn to hold a relative orientation as the base moves. An STM32F103C6T6A estimates attitude, predicts the effect of delayed servo commands and drives both joints. A Python terminal supervises the run, checks telemetry and logs samples.

## Powered trial · 31 December 2026

During 62.56 seconds of active wide-mode control, the board reported 1,532 samples at 24.47 Hz. The operator ended the run with STOP. The log contains no faults or sequence gaps.

| Estimated payload error | Pan | Tilt |
|---|---:|---:|
| RMS over active interval | 2.69° | 2.10° |
| Peak magnitude | 7.56° | 8.52° |
| Mean during final second | +0.12° | −0.20° |

![Payload errors, modelled actuator angles and predictive lead during the powered trial](results/Wide_Trial.png)

Pan came within 0.44° of its cutoff. This single hand-driven trial includes quiet periods. It cannot establish repeatability, absolute yaw accuracy or the improvement due to prediction. See the [raw trial](evidence/trials/extended-v2-wide-loaded-20261231-134750.csv), [metrics](results/metrics.json) and [experiment log](docs/experiments.md).

## Reproduce the results without hardware

From the repository root, use Python 3.11. Only the last two commands require Matplotlib.

```sh
python -m unittest discover -s tests -v
python experiments/models/test_axis.py
python experiments/models/replay.py
python analyze.py evidence/trials/extended-v2-wide-loaded-20261231-134750.csv
python range_report.py
python -m pip install matplotlib
python results/plot.py
```

For the native controller tests, run on a host with GCC.

```sh
gcc -I. -std=c11 -Wall -Wextra -Werror -O2 tests/test_extended.c -lm -o test_extended
./test_extended
```

## Hardware and operation

Open this folder directly in PlatformIO. The only environment is `dual_extended`. The STM32 has 32 KB flash and 10 KB SRAM. The sensor uses I²C address 0x68 and returns WHO_AM_I 0x70.

| STM32 pin | Connection |
|---|---|
| PB6 / PB7 | MPU-6500 SCL / SDA, sensor powered from 3.3 V |
| PA6 / PA7 | Pan / tilt positional servo signal |
| PA9 / PA10 | CP2102 RX / TX, 3.3 V logic, 115200 baud |
| GND | Common reference for board, IMU, adapter and separate servo supplies |

Read the [bench procedure](docs/bench.md) before powering either servo. Keep a physical cutoff accessible. The controller needs a live host heartbeat. Removing PWM does not isolate motor power.

## Implementation

- [Firmware](src/main.c) acquires the IMU, handles the serial protocol, schedules decisions and checks PWM on the MCU pins.
- [Error-state Kalman filter](src/eskf.c) estimates quaternion attitude and gyro bias. Gravity constrains tilt. Relative heading drifts over time.
- [Prediction](src/prediction.h) uses timestamped commands and [measured curves](src/wide_map.h) to approximate joint motion. The inferred base motion depends on the actuator model.
- [Wide controller](src/extended.h) combines PI feedback, bounded lead, reversal compensation and a shared travel budget.
- [Supervisor](control.py) records new trials in a local captures directory. Archived evidence stays separate.
