# Coil Controller

A bench controller for driving electromagnetic coils: a Raspberry Pi 5 and a Teensy 4.1 run eight dual-channel 10 A H-bridges, read four Hall-effect sensors, and report to a LabVIEW PC.

![Coil Controller with the thermoformed grill installed](docs.md/images/hero.jpg)

Everything sits on one **350 × 250 × 5 mm aluminium plate**. A **Teensy 4.1** on a PTSolns Proto-Full board drives **8 × Cytron MDD10A** (16 channels), stacked on hex standoffs between two printed end brackets. A **Raspberry Pi 5** links the Teensy, four cameras and two fans to the user's PC. Four GX16-8P sockets and a banana pair sit on a printed **GX16 panel bracket**, and two **thermoformed PETG grill tiles** cover the whole plate on 70 mm standoffs, formed with the same mold method as the [CNC Controller](https://github.com/hronkrobotics/CNC_Controller) fan grills.

|           |                                                                                              |
| --------- | -------------------------------------------------------------------------------------------- |
| Base      | 350 × 250 × 5 mm aluminium plate, R8 corners, 27 drilled holes                               |
| Control   | Teensy 4.1 on a PTSolns Proto-Full v2.1, 8 driver headers (2 × PWM + 2 × DIR each)           |
| Drive     | 8 × Cytron **MDD10A**, 2 × 10 A each, stacked on M3 × 18 standoffs                           |
| Sensing   | 4 × I²C Hall sensors through a 3.3 V to 5 V level shifter (Teensy pins 18 / 19)              |
| Host link | Raspberry Pi 5 (Linux) to the user's PC (LabVIEW); 4 cameras and 2 fans on the Pi            |
| Panel     | Printed GX16 bracket: 4 × GX16-8P and a banana + / − pair                                    |
| Cover     | 2 thermoformed PETG grill tiles on 7 × M3 × 70 standoffs and one heat-set insert              |

**Build this:** [instructions](instructions.md) · **Wiring & mechanics:** [hardware](docs.md/hardware.md) · **Software:** [under development](docs.md/software.md) · **CAD:** [cad/](cad/)

![System architecture and wiring](docs.md/images/diagram-system.png)

The diagram is redrawn from the design sketch. The link types between the PC, the Pi and the Teensy, and the pin-out of the GX16 panel connectors, are not fixed yet; see [hardware](docs.md/hardware.md).

---

## Hex standoffs and fasteners

Every standoff in the CAD, by where it goes. Positions are in the [plate drawing](cad/Base_Plate_Drawing.pdf).

| Where                         | Standoff                                   | Qty | Fasteners                                                                  |
| ----------------------------- | ------------------------------------------ | --- | -------------------------------------------------------------------------- |
| Grill tiles to the plate      | M3 × 70 hex, F-F (or 40 F-F + 30 M-F)      | 7   | M3 × 10 up through the plate, M3 × 8 down through the grill frame          |
| Grill tile on the GX16 bracket | none: M3 heat-set insert in the bracket pillar (Ø3.5 hole) | 1 | M3 × 8 down through the grill frame |
| MDD10A stack, board to board  | M3 × 18 hex: 4 F-F + 32 M-F                | 36  | 8 × M3 × 8 through the end-bracket walls                                   |
| Proto-Full board              | M3 × 5 hex, M-F (male end up)              | 4   | 4 × M3 × 8 up through the plate, 4 × M3 nut on top of the board            |
| Raspberry Pi 5                | M2.5 × 5 hex, M-F (male end up)            | 4   | 4 × M2.5 × 8 up through the plate, 4 × M2.5 nut on top of the board        |

Other hardware on the plate:

| Part                                                       | Qty | Notes                                                              |
| ---------------------------------------------------------- | --- | ------------------------------------------------------------------ |
| M3 heat-set insert, Ø3.5 hole                              | 5   | GX16 bracket: 3 in the flange, 2 in the corner pillar (top, foot)  |
| M3 × 8, under the plate into the bracket flange inserts    | 3   | Holes B1 to B3                                                     |
| M3 × 10, under the plate into the pillar foot insert       | 1   | Hole B4                                                            |
| M3 × 12 + nut, MDD10A end brackets to the plate            | 8   | Holes C1 to C8                                                     |
| Stick-on rubber feet, 4 mm or taller                       | 4   | Screw heads sit under the plate                                    |

## Parts

| Part                                              | Qty | Notes                                                       |
| ------------------------------------------------- | --- | ----------------------------------------------------------- |
| Aluminium plate, 350 × 250 × 5 mm                 | 1   | Drill from [`Base_Plate_Drawing.pdf`](cad/Base_Plate_Drawing.pdf) or cut from [`Base_Plate.dxf`](cad/Base_Plate.dxf) |
| Raspberry Pi 5                                    | 1   | Linux host for the cameras, fans and PC link                |
| Teensy 4.1                                        | 1   | Driver PWM / DIR and the I²C bus                            |
| PTSolns Proto-Full v2.1                           | 1   | Carries the Teensy, level shifter and the 8 driver headers  |
| Cytron MDD10A dual 10 A motor driver              | 8   | One per driver header                                       |
| 3.3 V to 5 V level shifter (2 channels or more)   | 1   | SDA / SCL between the Teensy and the 5 V I²C bus            |
| I²C Hall-effect sensor                            | 4   | SCL, SDA, VCC, GND, INT                                     |
| Camera                                            | 4   | On the Pi                                                   |
| Fan                                               | 2   | On the Pi                                                   |
| GX16-8P panel socket                              | 4   | In the GX16 bracket                                         |
| Banana jack, red and black                        | 2   | In the GX16 bracket                                         |

### PETG prints

| Part                                   | Qty | Notes                                                                         |
| -------------------------------------- | --- | ----------------------------------------------------------------------------- |
| GX16 panel bracket                     | 1   | Includes the corner pillar for the grill insert ([`Hardware.step`](cad/Hardware.step)) |
| MDD10A end bracket                     | 2   | A and B, one at each end of the stack                                         |
| Grill tile (frame + mesh, printed flat) | 2   | Then thermoformed ([`Grill_Parts.step`](cad/Grill_Parts.step))               |
| Thermoform mold: tray and clamp        | 1 set | Each printed in two halves joined at y = 125 with Ø2.6 dowels              |

---

## Safety

Each MDD10A channel can switch 10 A into a coil, and a coil is an inductive load. Switch off the supply before you plug or unplug a coil, fuse the supply that feeds the banana jacks, and keep the grill on while the box is powered.

---

## Credits

- **[Uncle Jessy](https://www.youtube.com/@UncleJessy)**: [heat-gun mesh thermoforming](https://www.youtube.com/watch?v=TsG89NgZJO8) tutorial, used for the grill tiles as on the CNC Controller

This project was made possible by collaboration and support from the **University of Waterloo SMART LAB**. Credit to **Professor Hamed Shahsavan**.

Design and prototype: **Haroon Khalid**.

---

## License

[MIT](LICENSE)
