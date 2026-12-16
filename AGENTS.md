# Instructions for future coding agents

1. Read README.md, PROJECT_CONTEXT.md, PROJECT_STATUS.md, ROADMAP.md and the calibration summary before acting. Inspect git status and existing files. Do not repeat verified work.
2. This is a new single-IMU inertial stabilization project, not visual tracking. Reuse only the inherited calibration files. Exactly one IMU; no cameras or extra IMUs.
3. Teach concepts first. Work on one small verified experiment at a time. Current task: one-servo characterization. Confirm model and safe bounds before hardware commands.
4. Never fabricate measurements, servo parameters, build success, or test results. Distinguish synthetic tests from hardware tests and record uncertainty.
5. Preserve raw CSV and calibration JSON, keep processed results separate, and document sensor, units, hardware, sample rate, conditions and firmware version.
6. Keep final STM32F103C6T6A memory constraints in mind. The preserved PlatformIO target is for ESP8266 only. Do not overwrite inherited firmware or port untested code as if verified.
7. Update PROJECT_STATUS.md, ROADMAP.md, and experiment documentation each session. Review changes, test as applicable, make descriptive commits and push only to an authorized remote/branch. Never force push. Report actual commit hash and push status; don't claim success without verification. Keep credentials and confidential material out.
