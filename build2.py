import math, json
import cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder
import grill2 as G

frame = G.frame()
mesh_flat = G.mesh_flat()
mesh_formed = G.mesh_formed()
clamp = G.clamp()
tray = G.tray()
tray_a, tray_b = G.split(tray, G.TRAY_DOWELS)
clamp_a, clamp_b = G.split(clamp, G.CLAMP_DOWELS)

report = {}
def vol(s):
    return round(s.Volume(), 3) if s is not None else 0.0
def common(a, b):
    try:
        c = a.intersect(b)
        return round(sum(x.Volume() for x in c.Solids()), 3)
    except Exception as e:
        return f"err {e}"

# ---- part sizes / validity ----
for n, s in dict(frame=frame, mesh_flat=mesh_flat, mesh_formed=mesh_formed, tray_a=tray_a, tray_b=tray_b,
                 clamp_a=clamp_a, clamp_b=clamp_b).items():
    bb = s.BoundingBox()
    report[n] = dict(valid=s.isValid(), vol=vol(s), size=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)])
report["halves_sum_ok"] = dict(tray=round(tray_a.Volume() + tray_b.Volume() - tray.Volume(), 1),
                               clamp=round(clamp_a.Volume() + clamp_b.Volume() - clamp.Volume(), 1))

# ---- forming-position fit checks (tray floor at z=10) ----
up = lambda s, dz: s.translate(cq.Vector(0, 0, dz))
F_clamp = up(clamp, G.TRAY_FLOOR)
F_frame = up(frame, G.TRAY_FLOOR)
F_mesh = up(mesh_formed, G.TRAY_FLOOR)
report["forming_overlap_mm3"] = {
    "clamp_vs_tray": common(F_clamp, tray),
    "frame_vs_clamp": common(F_frame, F_clamp),
    "frame_vs_tray": common(F_frame, tray),
    "formed_mesh_vs_tray(dome)": common(F_mesh, tray),
    "formed_mesh_vs_clamp": common(F_mesh, F_clamp),
}
# printed blank resting on the dome before pressing: frame sits on dome top
report["flat_blank_rests_at_z"] = G.TRAY_FLOOR + G.DOME_H

# dome profile spot checks: section widths of the dome along x at y=125
def x_extent_at(solid, z, y=125.0):
    sec = solid.intersect(G.box(-50, 250, y - 0.01, y + 0.01, z - 0.005, z + 0.005))
    xs = [v.X for v in sec.Vertices()]
    return (round(min(xs), 2), round(max(xs), 2)) if xs else None
report["dome_x_extent"] = {f"z={z}": x_extent_at(G.dome_solid(G.TRAY_FLOOR, G.DOME_R, G.TRAY_FLOOR + G.DOME_H, G.TRAY_FLOOR), z)
                           for z in (10.005, 12.0, 15.49)}

# ---- clearances in plan (2D) ----
report["clearances"] = {
    "frame_in_counterbore_per_side": round(G.OFF["C"] - G.OFF["F"], 2),
    "counterbore_depth_minus_frame": round(G.CB_DEPTH - G.T_FRAME, 2),
    "clamp_in_tray_pocket_per_side": round(G.OFF["P"] - G.OFF["K"], 2),
    "window_beyond_frame_opening": G.OFF["W"],
    "dome_base_inside_window": round(G.OFF["W"] + G.Q_INSET - math.sqrt(G.DOME_R**2 - (G.DOME_R - G.DOME_H)**2), 2),
    "mesh_overlap_into_frame": G.OFF["H"],
}
json.dump(report, open("report2.json", "w"), indent=1)
print(json.dumps(report, indent=1))

# save solids for the next steps
for n, s in dict(frame=frame, mesh_flat=mesh_flat, mesh_formed=mesh_formed, tray_a=tray_a, tray_b=tray_b,
                 clamp_a=clamp_a, clamp_b=clamp_b, tray=tray, clamp=clamp).items():
    BRepTools.Write_s(s.wrapped, f"parts2_{n}.brep")
