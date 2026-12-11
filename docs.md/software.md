# Software

**Under development.** No firmware or host software is in this repository yet.

Hardware wiring: [hardware.md](hardware.md). Build order: [instructions.md](../instructions.md).

## Planned split

From the system design:

| Layer | Runs on | Job |
| --- | --- | --- |
| Host | User's PC, LabVIEW | Experiment control and logging |
| Gateway | Raspberry Pi 5, Linux (Debian or Ubuntu, not chosen yet) | Link to the PC, the four cameras and the two fans, link to the Teensy |
| Real-time I/O | Teensy 4.1 | 16 PWM + 16 DIR outputs to the eight MDD10A drivers, the four Hall sensors on I²C (pins 18 / 19) |

This page will cover the Teensy firmware, the Pi services and the LabVIEW interface once they exist.
