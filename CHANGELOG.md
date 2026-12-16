# Changelog

## 2026-12-16 · Verified servo bench loopback

- Moved the STM32 pulse output to PA6 and verified its loopback to PA0 on hardware using ST-Link, with the servo unplugged.

## 2026-12-16 · First STM32 servo bench build

- Added a standalone PlatformIO project for the STM32F103C6 using ST-Link V2. It generates a fixed test pulse and exposes hardware loopback counts over SWD when PA8 is wired to PA0.
- Built the firmware in debug mode and reordered the bench procedure to measure the servo's settled position before using the IMU for timing.

## 2026-12-16 · GitHub import

- Verified access to the private repository and prepared the project import as a continuation of its original `main` commit.
- Reran the five synthetic calibration tests before publishing the import.

## 2026-12-16 · Servo and repository identification

- Recorded the JX PDI-6225MG-300 model, the published specifications and their implications for the gyro range.
- Configured the designated GitHub remote. Commit and publication remain pending local author configuration and GitHub authentication.

## 2026-12-16 · Single-servo bench preparation

- Verified the inherited calibration files against their checksums and reproduced the saved fit from the original samples.
- Documented the remount check, settled-angle measurement and timed step response in the [bench procedure](docs/single-servo-characterization.md).
- Initialized local Git on `main`. The hardware run and GitHub publication are pending.

## 2026-12-16
- Created independent project seed with new direction and handoff docs.
- Imported only calibration-specific original ESP8266 firmware, Python analysis/test tooling, bench notes, captured data and results.
- No visual tracking specs, paper, old Git history, build caches or unrelated files imported.
- No new hardware test performed; servo characterization pending.
