# Project context

The previous camera-based Visual Tracking project is discontinued. Do not reuse visual tracking, cameras, object detection, unrelated source or paper material. This is a new project.

Objective: an IMU mounted on the final horn of a pan-tilt assembly should maintain a specified orientation within the two-joint mechanism's limits while its supporting base moves. The final device is the STM32F103C6T6A (32 KB flash, 10 KB SRAM) with two nominal 300-degree PDI positional servos. The user identified the first servo as JX PDI-6225MG-300. Its bench supply and control limits are pending verification. Exactly one IMU (MPU-6500, measured WHO_AM_I 0x70) is permitted. The ESP8266 was used for calibration and can remain a temporary bench instrument. No other IMUs are to be introduced.

The supervisor wants mathematical understanding, actual experimental actuator characterization and delay analysis, followed by an investigation of model-based disturbance estimation and predictive compensation. A model may estimate actuator movement, but the true actuator and base motions need not be independently observable from payload-only sensing. Do not assume commanded position equals actual position or that arbitrary 3D rotations can be subtracted as scalars. No absolute yaw guarantee with six-axis inertial sensing; no independent three-axis or translational stabilization.

User: final-year Electronics and Computer Science student with Honours in Robotics. Explain engineering from first principles; avoid opaque firmware dumps. Work in small independently verified steps, distinguish measurements from hypotheses, and preserve reproducibility.

Immediate scope: verify the STM32 pulse output and characterize the first servo's settled angle with its base fixed. Use VS Code with PlatformIO and ST-Link V2. Check the existing IMU calibration and communication after remounting, before using the IMU for later motion measurements. Hardware trials remain pending.
