# Experiment log and model notes

**15 December 2026 · Calibration.** An ESP8266 recorded the same MPU-6500 at nominal 100 Hz, ±2 g and ±250°/s. The [fit report](../experiments/calibration/results/accel-six-face-20261215-234125.json) identifies the six accepted faces. The adjusted short-edge A replaces a misaligned reading. The independent tilted magnitude changed from 1.11550 to 1.01196 g. The firmware uses those accelerometer offsets and scales and estimates gyro bias at startup from a stationary interval of about three seconds. Recheck communication, gravity magnitude and axis signs after remounting.

**27–28 December · Actuators.** [Discrete replay](../experiments/models/replay.py) uses fixed-base steps. The old and new pan inputs correspond to 20 and 50 ticks. The smaller step transferred poorly. The tilt trace predates reindexing. Retain these fits for delay analysis only. They differ from the final controller parameters.

**29–30 December · Integration.** The embedded estimator was compared with host calculations. Intermittent sensor acquisition, serial errors, resets and unexpected motion interrupted some runs. Verify strain relief and supplies before repeating. The IMU was flipped for clearance. Do not infer axis signs from early captures.

**31 December · Range.** The [raw sweeps](../evidence/raw) include interrupted sessions. The last accepted outward checkpoints were pan 1070 and 1820 ticks and tilt 1060 and 1710. The moving 1010 tilt point ended in a cross-axis fault. The tilt horn was later reindexed. Run range_report.py for settled sweep windows. The two measured JSON files summarize the earlier centered steps. Endpoints are relative payload estimates with the base held fixed.

| Axis | Center | Wide pulse bounds | Approximate map at bounds | Model time constant | Lead horizon |
|---|---:|---:|---:|---:|---:|
| Pan | 1495 | 1120–1770 | −51.54° to +35.54° | 290 ms | 120 ms |
| Tilt | 1510 | 1110–1660 | −55.69° to +21.04° | 160 ms | 100 ms |

The 3030-tick frame uses nominal microsecond ticks. Each joint uses a fraction of its directional span. Their sum cannot exceed one. Commands move at most six ticks per decision. These software bounds do not establish collision-free simultaneous travel.

**Controller.** After 60 ms of model delay, each model angle moves toward the interpolated command by a fraction dt/(tau + dt). Subtracting this estimate from the local payload error gives an approximate disturbance per axis. The filtered rate produces up to 1.5° of lead. This local approximation cannot separate arbitrary base and joint rotations. Wide PI gains are 0.65 pan and 0.80 tilt with integral gain 0.9/s. When lead and accumulated correction share a sign and exceed 0.4° and 2° respectively, the controller subtracts four times lead times dt from the integral to release the old correction.

**Validation.** The tests directory includes regression fixtures for a precision boundary and a timing fault. In evidence/trials, 122010 is a local baseline and 131150 a dry check. Runs 124009 and 130044 ended at pan and tilt limits respectively during tuning. The 134750 run reached STOP with both pulse commands zero. The v2 banner spans multiple edits. Report the source revision alongside future captures. The plot uses active mode 7 only, includes quiet samples and reports the last second before STOP. Median computation was 16.27 ms. This includes estimator and service time. Physical actuation delay requires a separate measurement.
