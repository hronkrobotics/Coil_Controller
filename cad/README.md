# CAD

STEP assemblies for Fusion 360, Shapr3D or SolidWorks. All three files share one coordinate system (plate top at z = 0, plate x 0 to 350 mm, y 1 to 251 mm), so importing them into one design gives the full box.

| File | Contents |
| --- | --- |
| [`Hardware.step`](Hardware.step) | Aluminium base plate with all 27 holes, printed GX16 bracket (with the grill pillar), MDD10A end brackets, every hex standoff, simplified GX16-8P and banana jacks |
| [`Electronics.step`](Electronics.step) | Raspberry Pi 5 on its standoff height, 8 × Cytron MDD10A, PTSolns Proto-Full v2.1 |
| [`Grill_Parts.step`](Grill_Parts.step) | Both thermoformed grill tiles in place, the printed (flat) tile, and the split thermoform mold: tray and clamp halves |
| [`Base_Plate_Drawing.pdf`](Base_Plate_Drawing.pdf) | A3 drilling drawing: page 1 is a 1:1 template, page 2 the hole list |
| [`Base_Plate.dxf`](Base_Plate.dxf) | Plate outline and holes, 1:1 in mm, for a waterjet, laser or CNC |
| [`scripts/`](scripts/) | Python scripts that generated the STEP files, drawings, diagrams and renders |

The grill mesh is modelled as a solid 3 mm sheet, the same as the CNC Controller fan grills. The connector models are simplified stand-ins for the renders.

STEP AP214, units millimetres, written without p-curves to keep the files small.
