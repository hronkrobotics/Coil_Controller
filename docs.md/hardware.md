# Hardware

Electrical and mechanical design of the Coil Controller. Build order: [instructions.md](../instructions.md). Software: [software.md](software.md). STEP files and the plate drawing: [cad/](../cad/).

## What this box is

A **coil driver on a plate**: a Teensy 4.1 generates PWM and direction signals for eight Cytron MDD10A dual H-bridges (16 channels of up to 10 A), reads four I²C Hall-effect sensors, and answers to a Raspberry Pi 5. The Pi runs Linux, handles four cameras and two fans, and talks to a PC running LabVIEW.

## System diagram

![System architecture and wiring](images/diagram-system.png)

Redrawn from the design sketch (Nov 26 2026). Solid lines are connections the sketch names. Dashed lines are links the sketch draws without naming the interface:

| Link | Status |
| --- | --- |
| PC (LabVIEW) to Raspberry Pi 5 | Interface not chosen yet |
| Raspberry Pi 5 to Teensy 4.1 | Not named in the sketch; USB serial is the usual choice for a Teensy |
| Raspberry Pi 5 to the cameras and fans | Not named in the sketch |
| GX16-8P sockets and banana jacks | Pin-out not assigned yet ([front panel](#front-panel)) |

## Signal paths

```
User's PC (LabVIEW)  - - -  Raspberry Pi 5 (Linux)  - - -  4 x camera, 2 x fan
                                   |
                              Teensy 4.1 (on the Proto-Full)
                     pin 18 SDA |  | pin 19 SCL              32 GPIO
                    3.3 V to 5 V level shifter         8 x (PWM1, PWM2, DIR1, DIR2)
                                |                               |
                         I2C bus (5 V)                  8 driver headers
                                |                               |
                 4 x Hall sensor (SCL SDA VCC GND INT)   8 x Cytron MDD10A (2 x 10 A)
```

- **I²C:** Teensy 4.1 pins 18 and 19 are SDA0 and SCL0 (`Wire`). The Teensy is 3.3 V and its pins are not 5 V tolerant, so SDA and SCL go through a bidirectional 3.3 V to 5 V shifter before the 5 V sensor bus. All four sensors share the bus, so they need four different I²C addresses (or a multiplexer on the bus). Each sensor also has an INT line for the Teensy.
- **Drivers:** each MDD10A takes 2 × PWM + 2 × DIR, so the eight boards use 32 Teensy GPIO, 16 of them PWM-capable.

## Proto-Full board

A PTSolns Proto-Full v2.1 (solderable breadboard, 4 × M3 mounting holes) on four 5 mm standoffs at the left end of the plate. As sketched, it carries:

- the Teensy 4.1 on the left,
- the 3.3 V to 5 V level shifter and the I²C breakout under it,
- eight driver headers, #1 to #8, in two rows of four on the right.

## Driver headers

Each header is two columns by seven rows: the signal column, and a column the sketch labels Probe (test points for a meter or scope). The VCC and GND rows are doubled.

| Header row | Signal | Goes to MDD10A control pin |
| --- | --- | --- |
| 1 | GND | GND (pin 1) |
| 2 | PWM2 | PWM2 (pin 2) |
| 3 | PWM1 | PWM1 (pin 4) |
| 4 | DIR2 | DIR2 (pin 3) |
| 5 | DIR1 | DIR1 (pin 5) |
| 6 | VCC (×2) | not on the MDD10A input header |
| 7 | GND (×2) | GND |

The MDD10A 5-pin control header is GND, PWM2, DIR2, PWM1, DIR1 (Cytron numbering). Its inputs read 3 V and up as high (0.5 V and below as low) and take PWM up to 20 kHz, so the PWM and DIR lines run straight from the 3.3 V Teensy. The sketch labels the drivers "MD10A" and the headers "MD10C"; the boards in the CAD are 84.5 × 62 mm with two PWM / DIR pairs, which is the dual-channel **MDD10A**.

## Front panel

The printed GX16 bracket on the right edge holds 4 × GX16-8P sockets (16.4 mm holes) and a banana pair (red + above black −). The sketch does not say what each GX16 pin carries; fill in this table when the panel is wired:

| Socket | Pin 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GX16 #1 | | | | | | | | |
| GX16 #2 | | | | | | | | |
| GX16 #3 | | | | | | | | |
| GX16 #4 | | | | | | | | |
| Banana + / − | | | | | | | | |

## Mechanical

Everything bolts to one 350 × 250 × 5 mm aluminium plate (R8 corners). The plate's top face is z = 0 in the CAD.

| Assembly | Mounting | Height |
| --- | --- | --- |
| Proto-Full v2.1 | 4 × M3 × 5 M-F standoffs (D1 to D4) | board at 5 mm |
| Raspberry Pi 5 | 4 × M2.5 × 5 M-F standoffs (E1 to E4) | board at 5 mm |
| MDD10A stack | 2 printed end brackets (C1 to C8); boards on 36 × M3 × 18 standoffs | brackets 66 mm tall |
| GX16 bracket | 3 flange inserts + the corner pillar (B1 to B4) | top at 70 mm |
| Grill tiles | 7 × M3 × 70 standoffs (A1 to A7) + the pillar insert | underside at 70 mm |

### Grill

Two identical tiles, 174.75 × 250 mm each with a 0.5 mm seam, cover the whole plate at the height of the GX16 bracket. Each tile is a 4 mm PETG frame with a 3 mm mesh, printed flat and thermoformed into a 5.5 mm dome with the mold in [`Grill_Parts.step`](../cad/Grill_Parts.step). The mold keeps the CNC Controller tolerances: counterbore +0.2 mm per side and 4.2 mm deep, clamp window +1.0 mm, 1.2 mm clamp-to-pocket gap, R17.5 dome roll, Ø2.6 locating pins at the corners.

The frame opening has R16.74 corners, matching the formed mesh's ramp. That leaves a solid pad in each corner for an M3 hole, concentric with the tile's R8 corner, so every tile corner lands 8 mm in from both plate edges. Seven of the eight tile corners sit on standoffs; the eighth, over the GX16 bracket, screws into a heat-set insert in the bracket's pillar.

### GX16 bracket pillar

The bracket gained a Ø11 mm pillar at its back corner, from the flange to the top (70 mm), concentric with the plate corner. It carries the grill tile corner that lands on the bracket:

- top: Ø3.5 × 8 mm hole for an M3 heat-set insert (grill screw),
- foot: Ø3.5 × 8 mm hole from underneath for an M3 heat-set insert (plate screw, hole B4).

The pillar covers the bracket's old back-right flange hole, so that hole moved 3 mm onto the pillar axis. The other three flange holes are unchanged.

### MDD10A stack

The boards stand on edge at a 20 mm pitch between the walls of end brackets A and B (178 mm apart). The stack is 9 × 18 mm standoffs plus 8 board thicknesses; with Cytron's 2.0 mm board model that is exactly 178 mm. **Measure a board before drilling the plate:** with 1.6 mm boards the stack is 3.2 mm shorter, and the holes for end bracket B (C3, C4, C7, C8) should move 3.2 mm toward the drivers.

### Changes from the original CAD

- Added every hex standoff, plus the plate holes they and the GX16 bracket need: 15 new holes, 27 in all. The existing Ø3.1 M3 holes for the end brackets are opened to Ø3.4 so every M3 hole is one drill size.
- Raised the Raspberry Pi 0.83 mm so it sits on 5 mm standoffs.
- Added the GX16 bracket pillar and its two insert holes.
- Added the grill corner pads and M3 holes; the clamp window corners follow the new opening.
- Added simplified GX16-8P and banana jack models for the renders (`Panel_Connectors_simplified` in `Hardware.step`).

## Plate holes

![Hole map](images/plate-holes.png)

Coordinates in mm from the plate's lower-left corner (GX16 bracket on the right edge). The 1:1 drilling template and the full list are in [`Base_Plate_Drawing.pdf`](../cad/Base_Plate_Drawing.pdf); the outline and holes are also in [`Base_Plate.dxf`](../cad/Base_Plate.dxf).

| Holes | Drill | Fastener | Holds |
| --- | --- | --- | --- |
| A1 to A7 | Ø3.4 | M3 | Grill standoffs |
| B1 to B4 | Ø3.4 | M3 | GX16 bracket flange (B1 to B3) and pillar foot (B4) |
| C1 to C8 | Ø3.4 | M3 | MDD10A end brackets |
| D1 to D4 | Ø3.4 | M3 | Proto-Full standoffs |
| E1 to E4 | Ø3.1 | M2.5 | Raspberry Pi standoffs |
