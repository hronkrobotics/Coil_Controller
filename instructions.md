# Instructions

Build the box from the bare plate to the grill. Electrical reference: [hardware](docs.md/hardware.md). Wiring: [system diagram](docs.md/images/diagram-system.png). CAD: [cad/](cad/). Software is [under development](docs.md/software.md).

**Do not power the drivers until the wiring check in step 5 is done.** Fit the GX16 sockets and banana jacks to the printed bracket **before** you screw the bracket to the plate.

The stills are renders of the CAD in [`cad/`](cad/). Every part sits in the same coordinates, so `Hardware.step`, `Electronics.step` and `Grill_Parts.step` line up when you import them into one design.

---

## 1. Drill the base plate

The plate is 350 × 250 × 5 mm aluminium with R8 corners. It takes 27 through holes: Ø3.4 for M3 and Ø3.1 for the four M2.5 Pi holes.

- [`Base_Plate_Drawing.pdf`](cad/Base_Plate_Drawing.pdf): page 1 is a 1:1 drilling template (print on A3 at 100 % and check the 100 mm bar), page 2 lists every hole.
- [`Base_Plate.dxf`](cad/Base_Plate.dxf): outline and holes for a waterjet, laser or CNC.

![Hole map](docs.md/images/plate-holes.png)

![Drilled plate](docs.md/images/01-plate.jpg)

**Before you drill C3, C4, C7 and C8:** measure an MDD10A board. Those four holes hold end bracket B, and their position assumes the 2.0 mm board in Cytron's model with 18 mm standoffs. If your boards are 1.6 mm, the stack comes out 3.2 mm shorter, so move those four holes 3.2 mm toward the drivers (Y = 219.8 and 229.8).

---

## 2. Board standoffs, Proto-Full and Raspberry Pi

- **Proto-Full:** four M3 × 5 M-F standoffs, male end up. M3 × 8 from under the plate into each standoff (holes D1 to D4), then the board on top with an M3 nut on each post.
- **Raspberry Pi 5:** four M2.5 × 5 M-F standoffs, male end up, the same way (holes E1 to E4, M2.5 × 8 from below, M2.5 nuts on top).

![Proto-Full and Pi on their standoffs; grill standoffs at the corners](docs.md/images/02-boards.jpg)

Solder the Teensy 4.1, the level shifter and the eight driver headers to the Proto-Full before it goes on the posts; the layout is in [hardware](docs.md/hardware.md#proto-full-board).

---

## 3. MDD10A driver stack

The eight MDD10A boards stand on edge at a 20 mm pitch, held through their four corner holes by M3 × 18 hex standoffs between two printed end brackets.

1. End bracket A: an M3 × 8 through each of the four wall holes into an **F-F** standoff.
2. Board 1 onto the four standoffs, then an **M-F** standoff through each corner hole into the one below it.
3. Repeat for boards 2 to 8, all facing the same way.
4. End bracket B goes on last, with M3 × 8 through its wall into the last four standoffs.
5. Screw both end brackets to the plate (holes C1 to C8, M3 × 12 from below with a nut on top of the bracket base).

![MDD10A stack between the end brackets](docs.md/images/03-driver-stack.jpg)

The wall holes in the end brackets are Ø3.0 in the CAD. Drill them out to Ø3.4 first, so each M3 × 8 pulls its standoff tight against the wall instead of threading into the plastic. Square the stack on the plate before you tighten the end brackets, so the standoffs are not bent.

---

## 4. GX16 panel bracket

1. Press M3 heat-set inserts into the bracket: the three flange holes, the top of the corner pillar (for the grill) and the foot of the pillar (from underneath). All five holes are Ø3.5.
2. Fit the four GX16-8P sockets and the banana jacks (red + on top, black − below). Solder their leads now, while the back of the panel is easy to reach.
3. Screw the bracket to the plate from below: M3 × 8 into the flange inserts (B1 to B3), M3 × 10 into the pillar foot (B4).

![Panel side: GX16-8P sockets, banana jacks, Pi ports](docs.md/images/04-panel.jpg)

The pillar at the back corner carries the grill: that tile corner lands on the bracket instead of a standoff.

---

## 5. Wire it

Follow the [system diagram](docs.md/images/diagram-system.png) and the [header pin-out](docs.md/hardware.md#driver-headers).

- [ ] Each driver header goes to its own MDD10A control input: GND, PWM1, DIR1, PWM2, DIR2
- [ ] Teensy pin 18 (SDA) and pin 19 (SCL) go through the 3.3 V to 5 V level shifter before the I²C bus
- [ ] Each Hall sensor gets SCL, SDA, VCC, GND and its INT line
- [ ] One ground: Teensy, Pi, level shifter, sensors and every MDD10A logic GND tied together
- [ ] Driver supply on the MDD10A power terminals is fused and switched off while you wire
- [ ] Nothing above 3.3 V reaches a Teensy pin

The GX16 pin-out is not fixed yet; record it in [hardware](docs.md/hardware.md#front-panel) when you wire the panel.

---

## 6. Thermoform and fit the grill

The cover is two identical tiles, each a PETG frame and mesh **printed flat, then formed over a mold with a heat gun**, the same way as the [CNC Controller fan grills](https://github.com/hronkrobotics/CNC_Controller/blob/main/instructions.md#9-thermoform-the-fan-grills). Tiles and mold: [`cad/Grill_Parts.step`](cad/Grill_Parts.step).

![Thermoforming the grill tiles: tiles on the box, the mold stack, and a section through the mold in the forming position](docs.md/images/diagram-thermoform.png)

The mold uses the same tolerances as the CNC grills: the flat print (4 mm frame, 3 mm mesh) sits between the **tray** and the **clamp**, located by Ø2.6 mm pins at the four corners, and the tray's dome stretches the heated mesh **5.5 mm** up through the clamp window. Tray and clamp are each printed in two halves; glue them at y = 125 with Ø2.6 dowels.

Follow **[Uncle Jessy](https://www.youtube.com/@UncleJessy)**'s *[I Printed This Flat Then Bent It Into 3D!](https://www.youtube.com/watch?v=TsG89NgZJO8)* for heat, distance and how hard to press. Keep the gun on low and moving, and let each tile cool on the mold so the curve sets.

Then fit the tiles:

1. Seven M3 × 70 standoffs (holes A1 to A7), each with an M3 × 10 from under the plate. If you stack a 40 F-F and a 30 M-F, check each stack is 70 mm.
2. Lay both tiles on top, seam in the middle. Each tile has an M3 hole in every corner pad, concentric with the R8 corner.
3. M3 × 8 through each corner into the standoffs, and into the bracket-pillar insert at the GX16 corner.

![Grill tiles above their standoffs](docs.md/images/05-grill-exploded.jpg)

![Installed, from the back](docs.md/images/06-installed-rear.jpg)

---

## 7. Software

Software is under development. See [software](docs.md/software.md).
