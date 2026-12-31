# Supervised bench procedure

This build targets the documented mount and two positional servos. The pan servo was identified as JX PDI-6225MG-300. Verify each servo, regulated supply under load, wiring, clearances, horn indexing and rigid sensor attachment on the actual fixture. Do not use the MCU rail for servo power. Support the mechanism and provide a cutoff for both supplies. Do not start from an unknown pose or force a horn.

## Build and upload

From the folder containing platformio.ini on Windows, close other serial monitors. Replace COM6 with the adapter port. Keep both servo supplies off and disconnect PA6 and PA7 before programming.

```powershell
$imuPython = "$env:USERPROFILE\.platformio\penv\Scripts\python.exe"
& $imuPython -m pip install -r requirements.txt
& $imuPython -m platformio run -e dual_extended
```

After a successful build set BOOT0 high, reset, then upload over USART1.

```powershell
& $imuPython -m platformio run -e dual_extended -t upload --upload-port COM6
```

Return BOOT0 low. Reset before each session with both supplies off. Keep the IMU still during reference initialization. The controller starts with PWM inactive.

## Run in order

1. With both leads physically unplugged and supplies off, run `& $imuPython control.py COM6 wide --dry`. Confirm READY and GO only as prompted. Keep still for at least 15 seconds after RUNNING. Any motion should be small and brief. Type STOP and check OFF. Dry mode still generates pulses at the pins.
2. Review the dry log. With both supplies off and the fixture checked, connect the leads. Use `& $imuPython control.py COM6 predict` for the local baseline only after previous powered behavior has been verified. A new fixture needs independent single-axis commissioning first. Keep this session active at least 15 seconds, use only small slow disturbances, then STOP. Cut both supplies.
3. Review both captures before `& $imuPython control.py COM6 wide --commission`. The host requires completed dry and local runs in captures/. Never copy archived runs there to bypass the checks. Recheck after hardware or firmware changes.

For powered sessions confirm the prompts only when true. Wait for CENTER CONFIRMED before applying power to one servo at a time. Check steady motion and clearance, then type GO when stationary. Supervise continuously. Start with small slow base motion on one axis at a time. STOP ends a normal session. Switch off both supplies at the end. Immediately cut physical power on abnormal motion, binding, buzzing, reset, lost communication or fault. Diagnose and verify the pose before any restart.

The running session has no scheduled end. The firmware retains a 60 s center timeout, 600 ms heartbeat guard, independent watchdog and sensor, timing, rate and angle checks. Active error cutoffs are 8° pan and 14° tilt. The corrected gyro magnitude limit is 60°/s. These are protective thresholds, not disturbance targets.
