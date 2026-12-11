# Coil Controller build scripts

These scripts generated the files in `cad/` and `docs.md/images/` (STEP files, plate drawing, diagrams, renders) from your `COIL_CONTROL_SYSTEM.step`. You don't need them to build the box; they're here so the CAD and images can be regenerated after a change.

## Run order

Run the scripts from `cad/scripts/`. Put `COIL_CONTROL_SYSTEM.step` there (or set the `COIL_STEP` environment variable to its path), then run in this order:

| Step | Script | Makes |
| --- | --- | --- |
| 1 | `dump_step.py` | `brep_src/top1-4.brep`: Raspberry Pi, MDD10A rack, Proto-Full, plate + GX16 bracket |
| 2 | `grill2.py` | Grill tile, mesh and mold geometry (parametric; edit the constants at the top) |
| 3 | `build2.py` | `parts2_*.brep` (tile, mesh, tray and clamp halves) and fit checks in the forming position |
| 4 | `coil_build.py` | Standoffs, bracket pillar, plate holes, panel connectors; interference checks; `out/brep/`, `out/build_report.json` |
| 5 | `export_step.py` | `out/cad/Hardware.step`, `Electronics.step`, `Grill_Parts.step` |
| 6 | `plate_drawing.py` | `out/cad/Base_Plate_Drawing.pdf`, `Base_Plate.dxf`, `out/images/plate-holes.png` |
| 7 | `wiring_diagram.py` | `out/images/diagram-system.png` |
| 8 | `thermo_fig.py` | `out/images/diagram-thermoform.png` (uses `cnc_render.py`) |
| 9 | `export_meshes.py` | `out/mesh/*.npz` for the renders, including the grill lattice |
| 10 | `render_blender.py hero 01-plate 02-boards 03-driver-stack 04-panel 05-grill-exploded 06-installed-rear` | `out/renders/*.png` (Cycles; `--samples N`, `--scale S`) |

`preview.py` makes quick VTK previews of `out/brep/`.

## Dependencies

Python with `cadquery` (OCP), `numpy`, `vtk`, `matplotlib`, `ezdxf`, `pillow`, `trimesh`, and Blender's `bpy` module for step 10 (`pip install bpy` needs the Python version that bpy release is built for). The diagrams use the Inter font if it is installed.

`out/build_report.json` and `out/cad/plate_holes.json` are the last run's hole positions, clearances and standoff counts.
