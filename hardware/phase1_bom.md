# Phase 1 hardware

| Quantity | Component | Role |
| ---: | --- | --- |
| 1 | ESP8266 NodeMCU, provisionally ESP-12E | I²C host, serial stream, timing |
| 1 | MPU-6050 or MPU-6500 breakout | Three-axis specific force, angular rate, die temperature |
| 1 | USB data cable | Power and serial connection to laptop |
| 4 | Jumper wires | Power, ground, SDA, SCL |
| 1 | Laptop | Firmware build, logging, and analysis |
| 1 | Flat block or fixture | Repeatable support for six static orientations |

## Wiring

| NodeMCU | IMU breakout | Function |
| --- | --- | --- |
| 3V3 | VCC or appropriately labeled 3.3 V input | Power, subject to breakout requirements |
| GND | GND | Common ground |
| D2 (GPIO4) | SDA | I²C data |
| D1 (GPIO5) | SCL | I²C clock |
| GND, if selectable | AD0 | Select 7-bit I²C address `0x68` |
| USB | Laptop USB | Board power and serial data |

Check the breakout markings and ensure its I²C pull-ups go to 3.3 V. Both supported models can respond on `0x69` with AD0 high. The interrupt pin can remain unconnected because the firmware polls the data-ready status over I²C.
