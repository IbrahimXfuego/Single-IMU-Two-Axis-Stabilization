# STM32 Pan–Tilt Stabilizer

A two-axis gimbal keeps a pointer aimed in its starting direction while the operator turns or inclines the base. One MPU-6500 rides on the **moving tilt horn**, so it senses the motion left over after both servos respond. The STM32 estimates that motion, predicts the effects of earlier commands and computes the next correction. The laptop supervises the session and records the evidence.

## Hardware demo

[<img src="docs/stabilization.jpg" width="520" alt="Watch the wooden pointer as the base rotates and tilts on the blue bench.">](https://ibrahimxfuego.github.io/assets/stabilization.mp4)

[Watch the silent demo · 51 seconds](https://ibrahimxfuego.github.io/assets/stabilization.mp4) · [MP4 in this repository](docs/stabilization.mp4)

Watch the wooden pointer as the base rotates and tilts on the blue bench.

**What counts as success?** If the base turns right and the pan joint turns equally far left, the pointer holds its heading. The IMU then reports close to zero pan error even though the servo moved substantially. The same principle applies to tilt. The system holds a relative direction, with no absolute compass heading or independent measurement of the base.

[Architecture](#system-architecture) · [Hardware](#hardware-and-wiring) · [Estimator](#quaternion-based-error-state-kalman-filter) · [Control](#prediction-and-control) · [Results](#powered-trial) · [Bench procedure](docs/bench.md) · [Offline tests](#offline-reproduction)

## System architecture

```mermaid
flowchart TD
    B["Operator moves the base"] --> M["Pan stage carries the tilt stage and pointer"]
    M --> I["Payload IMU measures acceleration and angular rate"]
    subgraph MCU["STM32F103C6T6A"]
        A["Timestamp, calibrate and check samples"] --> Q["QB-ESKF estimates attitude and gyro bias"]
        Q --> E["Compare pointing direction with GO reference"]
        E --> D["Estimate base motion and predictive lead"]
        E --> C["Compute pan and tilt corrections"]
        D --> C
        C --> L["Limit travel and command rate"]
        L --> P["TIM3 applies both pulse widths"]
        P --> J["Delayed servo model"]
        J --> D
    end
    I -->|I2C| A
    P -->|PA6 and PA7| M
    H["Python terminal"] -->|Mode, heartbeat and STOP| C
    Q -->|Telemetry| H
    P -->|Applied pulses and timing| H
```

The control loop closes on the STM32. The PC runs a second estimator on the transmitted samples to check the arithmetic. It never sends a stream of servo setpoints. Disconnecting the PC still stops the session because the board requires a heartbeat.

## Hardware and wiring

| Component | Function and connections |
|---|---|
| STM32F103C6T6A Blue Pill | Cortex-M3, 32 KB flash, 10 KB SRAM. This build uses the nominal 8 MHz clock, PlatformIO and libopencm3. |
| MPU-6500 | One six-axis IMU. Board 3.3 V to sensor supply, GND to GND, PB6 to SCL and PB7 to SDA. I²C address `0x68` and identity register value `0x70`. |
| Pan servo · JX PDI-6225MG-300 | PA6, TIM3 channel 1. The vertical shaft rotates a horizontal horn carrying the entire tilt stage. |
| Tilt servo · JX PDI-6225MG-300 | PA7, TIM3 channel 2. Its horizontal shaft raises and lowers the pointer. The sensor moves rigidly with the horn. |
| CP2102 USB-to-TTL adapter | 3.3 V logic. Adapter TX to PA10, RX to PA9, ground to ground. USART1 at 115200 baud, 8N1 for upload and supervision. |
| External motor supplies | One supply per servo, with a common ground reference to the controller. Keep motor current off the Blue Pill and adapter rails. Verify voltage and available current under load. |
| Base, horns, pointer and wiring | Secure the base to the moving support. Index the pointer forward and level at neutral. Leave strain relief and clearance through combined motion. |

The sensor was flipped for cable clearance and the tilt horn was later reindexed. Recheck axis signs and neutral after remounting. The wire routing matters because loose connections interrupted acquisition during earlier trials. The original ESP8266 collected calibration data only. The final assembly uses the STM32 throughout.

## From raw measurements to pointing error

### Calibration and acquisition

A stationary recording supplied the historical gyro bias. Six static orientations supplied accelerometer offsets and scales. An independent tilted check improved from **1.11550 g to 1.01196 g** in magnitude. The [calibration file](experiments/calibration/data/processed/imu-full-20261215-234125.json) preserves the fit. The running filter re-estimates gyro bias at startup.

| Parameter | X | Y | Z |
|---|---:|---:|---:|
| Accelerometer offset (g) | 0.012228 | 0.005930 | 0.142930 |
| Accelerometer scale | 1.010523 | 1.006025 | 1.009727 |
| Historical gyro bias (°/s) | 1.486173 | 1.208281 | −0.138959 |

[Acquisition firmware](src/main.c) checks the device identity and register settings, polls data-ready over software I²C and reads 14 bytes containing XYZ acceleration, temperature and XYZ gyro counts. At ±2 g and ±250°/s, the conversion for each axis is

$$
a_i=(c_{a,i}/16384-o_i)s_i,\qquad
\omega_i=\frac{c_{\omega,i}}{131}\frac{\pi}{180}.
$$

Acceleration is in g and angular rate in rad/s. Temperature is logged. The IMU generates data at a nominal 100 Hz. The MCU polls at a slower cadence and uses actual elapsed time between observations. The final active loop averaged **24.47 Hz**. The cycle counter timestamps when firmware observes data-ready, so these times carry polling delay.

### Quaternion-based error-state Kalman filter

The **QB-ESKF** in [eskf.c](src/eskf.c) stores a unit quaternion $q$ and three gyro biases $b$. A $6\times6$ covariance tracks uncertainty in a small three-axis rotation error and three bias errors. This lets the filter integrate rotations in 3D while applying small corrections in six coordinates.

1. **Initialize at rest.** Collect about three seconds of data. Reject excessive vibration, implausible gyro means or an unsuitable gravity direction. The mean gyro initializes bias. The mean specific force defines up. Its cross product with the sensor Z axis defines forward after normalization. Up crossed with forward defines left.
2. **Propagate.** Average consecutive gyro readings, subtract bias and integrate over the measured interval. Multiply by the incremental quaternion and normalize. Propagate the covariance with the rotation and bias coupling, then add process noise.
3. **Check gravity.** Compare the acceleration magnitude with the startup value and its direction with predicted up in sensor coordinates. Accept a correction only within 0.04 g and approximately 2°. On rejection, keep the gyro prediction for that sample.
4. **Correct.** Project the direction residual onto two axes perpendicular to predicted up. Apply two scalar Kalman updates, inject the estimated rotation and bias corrections, and transform the covariance into the updated error coordinates.
5. **Extract pointing angles.** Rotate the initial forward vector by $q$. For its forward, left and up components $(x,y,z)$, compute pan and tilt as below. After `GO` and a quiet interval, store the current angles as the hold reference. Subtract that reference and wrap pan error across ±180°.

$$
\Delta\theta_k=\left(\frac{\omega_{k-1}+\omega_k}{2}-b_{k-1}\right)\Delta t,\qquad
q_k^-=\operatorname{normalize}\left(q_{k-1}\otimes\delta q(\Delta\theta_k)\right)
$$

$$
\mathrm{pan}=\operatorname{atan2}(y,x),\qquad
\mathrm{tilt}=\operatorname{atan2}\left(z,\sqrt{x^2+y^2}\right).
$$

Gravity constrains inclination. Rotation about gravity leaves that observation unchanged, so **pan can drift**. Sustained acceleration can also bias tilt. A quaternion keeps the internal rotation representation well behaved, but the heading of a nearly vertical pointer remains poorly defined.

## Prediction and control

### How the servo models were obtained

With the base fixed, the bench firmware timestamped pulse changes and IMU samples on the same MCU clock. [Offline replay](experiments/models/replay.py) compares gyro-derived motion with delayed step responses. Early pan tests averaged **0.18° for 20 ticks** and **3.00° for 50 ticks**. Tilt averaged **1.70° for 20 ticks**. A constant gain fitted to larger pan steps predicted the small steps poorly. Deadband, friction and play are plausible contributors.

The [early fits](experiments/models/actuator.py) used one pole for pan (45.5 ms delay, 193.05 ms time constant) and two equal poles for tilt (27 ms delay, 83.5 ms each). These describe the earlier mounting. The deployed controller uses the following effective parameters and [piecewise-linear curves](src/wide_map.h) from settled [loaded sweeps](evidence/raw).

| Wide-mode setting | Pan | Tilt |
|---|---:|---:|
| Neutral pulse (ticks) | 1495 | 1510 |
| Allowed pulse range (ticks) | 1120–1770 | 1110–1660 |
| Estimated joint angle at those bounds | −51.54° to +35.54° | −55.69° to +21.04° |
| Model input delay | 60 ms | 60 ms |
| First-order time constant | 290 ms | 160 ms |
| Prediction horizon | 120 ms | 100 ms |
| Proportional gain | 0.65 | 0.80 |
| Integral gain | 0.90/s | 0.90/s |
| Active payload error cutoff | 8° | 14° |

**Travel and error measure different things.** A slow 20° base turn can leave only 2° of error if the joint compensates by 18°. A quick 9° pan disturbance can trip the 8° guard before the servo catches up. The table gives single-axis command bounds. Actual travel depends on mounting and load.

### Predicting motion during servo delay

[Prediction code](src/prediction.h) queues pulses at their actual frame update times. On each sample it takes the latest command at least 60 ms old. For each axis, the delayed pulse $u_d$ maps to a target angle $f(u_d)$. The model advances its estimate $j$ of joint motion, then estimates the contribution $d$ from base motion using the measured pointing error $e$.

$$
j_k=j_{k-1}+\frac{\Delta t}{\tau+\Delta t}\left(f(u_d)-j_{k-1}\right),\qquad d_k=e_k-j_k
$$

The controller limits the finite difference of $d$ to ±30°/s and smooths it with a 200 ms time constant. Multiplying that rate by the prediction horizon gives a **lead angle** capped at ±1.5°. This anticipates continuing motion while limiting the effect of noise. One IMU cannot uniquely separate joint motion from base motion. Subtraction is a local approximation that loses accuracy with large coupled rotations or changing servo dynamics.

### Choosing the next command

| Terminal mode | Log mode | Behavior |
|---|---:|---|
| `fixed` | 2 | Keep both pulses at neutral to record a baseline. |
| `feedback` | 5 | Apply proportional correction at 9 pan and 8 tilt ticks per degree. |
| `predict` | 6 | Add lead before applying the local proportional controller. |
| `wide` | 7 | Combine lead, proportional and integral action, then invert the measured angle curves. |

The [local controller](src/feedback.h) limits pan to 1450–1540 and tilt to 1420–1600 ticks. Its predictor uses slopes of 0.10° and 0.13° per tick respectively. The [wide controller](src/extended.h) converts the error into an angle command before mapping to pulses. For error $e$ after a 0.12° deadband and lead $\ell$, the basic update before limiting is

$$
I_k=I_{k-1}-K_i e_k\Delta t,\qquad
j^\star_k=I_k-K_p(e_k+\ell_k).
$$

- **Reversal.** When the stored correction and lead share a sign, with magnitudes above 2° and 0.4° respectively, subtract $4\ell_k\Delta t$ from the integral. This releases the previous correction as the base returns.
- **Shared travel.** Divide each pulse displacement by its available span in that direction. If the fractions sum to more than one, scale both back proportionally. For example, using 60% of pan travel leaves at most 40% for tilt. This budget does not guarantee mechanical clearance.
- **Anti-windup and speed.** Track the constrained target in the integral when a hard bound or shared budget limits the command. Move at most six ticks per axis per decision. If necessary, allow inward motion first to free travel.
- **Output.** Decisions are spaced at least 35 ms apart. TIM3 transfers both pulse widths at a natural frame boundary. A frame lasts 3030 nominal microseconds (about 330 Hz). The board checks that both pins go high and low as expected. Pin readback confirms electrical behavior only.

## Running the system

Open the **repository root** in PlatformIO. Use the `dual_extended` environment and follow the [Windows build, flash and commissioning procedure](docs/bench.md). The serial port used on the original bench was `COM6`. Set BOOT0 low for normal operation.

1. **Dry check.** Disconnect both PWM leads and switch off both motor supplies. Run `control.py COM6 wide --dry` with Python. The firmware still produces pulses at the pins.
2. **Local baseline.** On a previously commissioned fixture, follow the powered procedure with `control.py COM6 predict`. Review the capture and physical response.
3. **Wide operation.** The supervisor requires local successful dry and powered baseline captures of at least 15 active seconds each in `captures/` before `control.py COM6 wide --commission`. A fresh checkout needs fresh checks. Archived evidence belongs in `evidence/`.
4. **Supervise.** Start with both supplies off. For powered sessions, wait for `CENTER CONFIRMED`, apply power to one servo at a time and check for steady behavior. Type `GO` when still. The MCU waits for a quiet reference. Move the base only after `RUNNING`. Type `STOP`, verify `OFF` and cut both supplies. There is no scheduled end to an active session.

**Cut both motor supplies immediately on unexpected movement, binding, sustained buzzing, loss of telemetry or a fault.** A stop disables PWM and may leave the mechanism at an angle. It does not command a return home or isolate power. Check the pose and wiring before resetting.

The board enforces the error limits above, a 60°/s corrected gyro magnitude limit, a 50 ms sample interval limit, a 600 ms heartbeat timeout and a 60 s centering timeout. An independent watchdog covers stalled execution. The limit checks remain active in wide mode.

### Reading a capture

[control.py](control.py) sends start, center, mode, heartbeat and stop commands over USART1. It saves `D2` rows, checks sequence continuity and pulse limits, and compares the MCU output against [verify.py](verify.py) and [eskf.py](eskf.py). The maximum permitted estimator discrepancy is 0.05°. Agreement measures numerical consistency. Physical pointing accuracy requires an independent reference.

| CSV fields | Interpretation |
|---|---|
| `seq`, `us`, `applied_us`, `calc_us` | Sample number, observed sample time, last PWM update and estimator plus service execution time, with times in µs |
| `ax`…`gz`, `temp`, `state`, `used` | Raw counts, observer readiness and whether gravity was used |
| `pan_mdeg`, `tilt_mdeg`, `err_*` | Orientation relative to startup and errors relative to the hold reference, in millidegrees |
| `model_*`, `base_*`, `lead_*` | Estimated joint motion, inferred base contribution and prediction lead, in millidegrees |
| `pan_ticks`, `tilt_ticks`, `mode`, `fault` | Pulse commands and controller status. A clean wide run follows idle 0 → center 1 → wide 7 → done 3. Fault mode is 4. |

## Powered trial

During 62.56 seconds of active wide-mode control, the board reported 1,532 samples at 24.47 Hz. The operator ended the run with STOP. The log contains no faults or sequence gaps.

| Estimated payload error | Pan | Tilt |
|---|---:|---:|
| RMS over active interval | 2.69° | 2.10° |
| Peak magnitude | 7.56° | 8.52° |
| Mean during final second | +0.12° | −0.20° |

![Payload errors, modelled actuator angles and predictive lead during the powered trial](results/Wide_Trial.png)

Pan came within 0.44° of its cutoff. This single hand-driven trial includes quiet periods. It cannot establish repeatability, absolute yaw accuracy or the improvement due to prediction. See the [raw trial](evidence/trials/extended-v2-wide-loaded-20261231-134750.csv), [metrics](results/metrics.json) and [experiment log](docs/experiments.md).

The active commands covered 1361–1676 ticks on pan and 1342–1612 on tilt. The estimator accepted gravity on 1,277 of 1,532 active samples. Median estimator plus service time was 16.27 ms. This measures computation on the MCU. Servo motion also includes the wait for a frame, actuator response and load effects.

## Offline reproduction

From the repository root, use Python 3.11. Only the plot generator needs Matplotlib.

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

## Where the code runs

| Location | Language and purpose |
|---|---|
| [src/](src) | Embedded C. Sensor acquisition, QB-ESKF, prediction, control, PWM and fault handling all run on the STM32. |
| [control.py](control.py), [verify.py](verify.py), [eskf.py](eskf.py), [wide_map.py](wide_map.py) | Host Python. Supervise commands, log data and cross-check the firmware. |
| [experiments/](experiments), [tests/](tests) | Offline calibration, actuator identification, replay and regression tests in Python and C. |
| [evidence/](evidence), [results/](results) | Selected raw records and derived plots and metrics. [analyze.py](analyze.py) checks a capture and [range_report.py](range_report.py) summarizes sweep holds. |

See [project status](PROJECT_STATUS.md) and the [validation roadmap](ROADMAP.md) for the remaining repeatability and independent measurement work.
