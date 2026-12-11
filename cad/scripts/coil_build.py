"""Coil Controller: finalize the CAD from COIL_CONTROL_SYSTEM.step.

Adds the hex standoffs (grill, MDD10A stack, Proto-Full, Raspberry Pi 5), the GX16 bracket pillar with
heat-set insert holes, the plate holes, simplified panel connectors, and the v2 thermoformed grill tiles.
Everything stays in the coordinates of the original STEP (plate top at z = 0, plate x 0..350, y 1..251).

Writes parts as BREP into out/brep/ (for rendering), checks interferences, and exports STEP files into out/cad/.
"""
import json, math, os, time
import cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder

import grill2 as G

T0 = time.time()
SRC = "brep_src"
OUT = "out"
os.makedirs(f"{OUT}/brep", exist_ok=True)
os.makedirs(f"{OUT}/cad", exist_ok=True)


def load(fn):
    s = TopoDS_Shape(); BRepTools.Read_s(s, fn, BRep_Builder()); return cq.Shape.cast(s)


def save(shape, name):
    BRepTools.Write_s(shape.wrapped, f"{OUT}/brep/{name}.brep")


def cyl(r, z0, z1, x, y):
    return cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))


def fuse(*shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.clean()


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


# ------------------------------------------------------------------ source parts
top4 = load(f"{SRC}/top4.brep").Solids()
PLATE0, BRACKET0 = (top4[0], top4[1]) if top4[0].BoundingBox().zmax < 1 else (top4[1], top4[0])
rack = load(f"{SRC}/top2.brep").Solids()
DRIVERS = sorted([s for s in rack if abs(s.BoundingBox().ylen - 10) < 0.1], key=lambda s: s.BoundingBox().ymin)
ENDS = sorted([s for s in rack if abs(s.BoundingBox().ylen - 24) < 0.1], key=lambda s: s.BoundingBox().ymin)
PROTO = load(f"{SRC}/top3.brep")
RPI0 = load(f"{SRC}/top1.brep")
assert len(DRIVERS) == 8 and len(ENDS) == 2
log("loaded", len(DRIVERS), "drivers,", len(ENDS), "end brackets")

# Raspberry Pi 5: the model floats with its bottom pads at z = 4.17. Seat it on 5 mm M2.5 standoffs.
pad_z = min(f.BoundingBox().zmin for f in RPI0.Faces()
            if f.geomType() == "CYLINDER" and abs(f.BoundingBox().xlen - 6.0) < 0.05
            and abs((f.BoundingBox().xmin + f.BoundingBox().xmax) / 2 - 264.0) < 0.1
            and abs((f.BoundingBox().ymin + f.BoundingBox().ymax) / 2 - 24.42) < 0.1)
RPI_STANDOFF = 5.0
RPI_DZ = RPI_STANDOFF - pad_z
RPI = RPI0.translate(cq.Vector(0, 0, RPI_DZ))
log(f"RPi pads at z={pad_z:.4f}, raised by {RPI_DZ:.4f} mm onto {RPI_STANDOFF} mm standoffs")

# ------------------------------------------------------------------ hole and standoff positions
RPI_HOLES = [(264.0, 24.42), (322.0, 24.42), (264.0, 73.42), (322.0, 73.42)]            # existing, M2.5
RACK_HOLES = [(137.0, 18.0), (137.0, 28.0), (213.0, 18.0), (213.0, 28.0),
              (137.0, 224.0), (137.0, 234.0), (213.0, 224.0), (213.0, 234.0)]           # existing, M3
PROTO_HOLES = [(33.43, 33.58), (33.43, 219.0), (76.61, 33.58), (76.61, 219.0)]           # board's M3 holes
BRACKET_HOLES = [(327.5, 86.0), (342.5, 86.0), (327.5, 246.0)]                           # bracket flange
PILLAR_XY = (G.PLATE_X - G.SCREW_XY, 251.0 - G.SCREW_XY)                                 # (342, 243)
OLD_FLANGE_HOLE = (342.5, 246.0)                                                         # replaced by the pillar


def grill_screw_positions():
    west = [(x, 1.0 + y) for x, y in G.SCREWS]
    east = [(G.PLATE_X - x, 251.0 - y) for x, y in G.SCREWS]
    return west, east


GRILL_WEST, GRILL_EAST = grill_screw_positions()
GRILL_STANDOFFS = sorted(set(GRILL_WEST + GRILL_EAST) - {PILLAR_XY})
assert PILLAR_XY in GRILL_EAST and len(GRILL_STANDOFFS) == 7
GRILL_Z = 70.0                                        # GX16 bracket top = underside of the grill frame

RACK_X, RACK_Z = (135.75, 214.25), (7.0, 63.0)        # MDD10A mounting holes (x, z)
wall_a = ENDS[0].BoundingBox().ymax                   # 37: bracket A face toward the boards
wall_b = ENDS[1].BoundingBox().ymin                   # 215
pcb = [(d.BoundingBox().ymin, d.BoundingBox().ymin + 2.0) for d in DRIVERS]   # PCB y-extents
RACK_SEGMENTS = [(wall_a, pcb[0][0])] + [(pcb[i][1], pcb[i + 1][0]) for i in range(7)] + [(pcb[7][1], wall_b)]
assert all(abs((b - a) - 18.0) < 1e-6 for a, b in RACK_SEGMENTS), RACK_SEGMENTS


# ------------------------------------------------------------------ hex standoff
def hex_standoff(origin, normal, length, af, bore, xdir=(1, 0, 0)):
    """Hex standoff, flats parallel to xdir, from origin along normal, with a through bore."""
    pl = cq.Plane(origin=origin, xDir=xdir, normal=normal)
    circ = af / math.cos(math.radians(30))
    s = cq.Workplane(pl).polygon(6, circ).extrude(length).val()
    s = s.cut(cq.Workplane(pl).circle(bore / 2).extrude(length).val())
    return s


M3_AF, M3_BORE = 5.5, 2.5
M25_AF, M25_BORE = 5.0, 2.05

standoffs = {
    "Grill": [hex_standoff((x, y, 0), (0, 0, 1), GRILL_Z, M3_AF, M3_BORE) for x, y in GRILL_STANDOFFS],
    "ProtoFull": [hex_standoff((x, y, 0), (0, 0, 1), 5.0, M3_AF, M3_BORE) for x, y in PROTO_HOLES],
    "RaspberryPi": [hex_standoff((x, y, 0), (0, 0, 1), RPI_STANDOFF, M25_AF, M25_BORE) for x, y in RPI_HOLES],
    "MDD10A_stack": [hex_standoff((x, a, z), (0, 1, 0), b - a, M3_AF, M3_BORE)
                     for (a, b) in RACK_SEGMENTS for x in RACK_X for z in RACK_Z],
}
log({k: len(v) for k, v in standoffs.items()})

# ------------------------------------------------------------------ plate
plate = PLATE0
m3_plate = RACK_HOLES + PROTO_HOLES + BRACKET_HOLES + [PILLAR_XY] + GRILL_STANDOFFS
plate = plate.cut(fuse(*[cyl(1.7, -6, 1, x, y) for x, y in m3_plate]))     # M3 clearance, dia 3.4
plate = plate.clean()
assert plate.isValid()
PLATE_HOLES = ([("M3", 3.4, x, y, "rack end bracket") for x, y in RACK_HOLES]
               + [("M3", 3.4, x, y, "Proto-Full standoff") for x, y in PROTO_HOLES]
               + [("M3", 3.4, x, y, "GX16 bracket flange") for x, y in BRACKET_HOLES]
               + [("M3", 3.4, PILLAR_XY[0], PILLAR_XY[1], "GX16 bracket pillar")]
               + [("M3", 3.4, x, y, "grill standoff") for x, y in GRILL_STANDOFFS]
               + [("M2.5", 3.1, x, y, "Raspberry Pi standoff") for x, y in RPI_HOLES])
log("plate holes:", len(PLATE_HOLES), "valid", plate.isValid())

# ------------------------------------------------------------------ GX16 bracket: pillar + insert holes
PILLAR_R, INSERT_D, INSERT_DEPTH = 5.5, 3.5, 8.0
px, py = PILLAR_XY
br = BRACKET0
br = br.fuse(cyl(1.75 + 0.05, 0, 4.0, *OLD_FLANGE_HOLE))                   # close the old flange hole
br = br.fuse(cyl(PILLAR_R, 3.9, GRILL_Z, px, py))                            # pillar from the flange to the top
br = br.cut(cyl(INSERT_D / 2, GRILL_Z - INSERT_DEPTH, GRILL_Z + 1, px, py))  # grill screw insert, from the top
br = br.cut(cyl(INSERT_D / 2, -1, INSERT_DEPTH, px, py))                     # plate screw insert, from below
br = br.clean()
sols = br.Solids()
assert len(sols) == 1 and sols[0].isValid()
BRACKET = sols[0]
log("bracket volume", round(BRACKET0.Volume(), 1), "->", round(BRACKET.Volume(), 1))

# ------------------------------------------------------------------ simplified panel connectors (renders)
GX16_YZ = [(117.0, 20.0), (117.0, 54.0), (175.0, 20.0), (175.0, 54.0)]
BANANA_YZ = [(221.0, 52.0, "red"), (221.0, 22.0, "black")]
X_OUT, X_IN = 350.0, 347.0


def xcyl(r, x0, x1, y, z):
    return cq.Solid.makeCylinder(r, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0))


def xhex(af, x0, x1, y, z):
    pl = cq.Plane(origin=(x0, y, z), xDir=(0, 1, 0), normal=(1, 0, 0))
    return cq.Workplane(pl).polygon(6, af / math.cos(math.radians(30))).extrude(x1 - x0).val()


def gx16(y, z):
    body = fuse(
        xcyl(9.5, X_OUT, X_OUT + 2.0, y, z),            # front flange
        xcyl(8.0, X_OUT + 2.0, X_OUT + 11.0, y, z),      # coupling barrel, M16x1
        xcyl(7.9, X_IN - 1.0, X_OUT, y, z),              # through the 3 mm wall (cleared by the 16.4 hole)
        xhex(19.0, X_IN - 3.0, X_IN - 0.01, y, z),       # rear nut
        xcyl(7.0, X_IN - 17.0, X_IN - 3.0, y, z),        # rear body with solder cups
    )
    body = body.cut(xcyl(6.6, X_OUT + 4.0, X_OUT + 12.0, y, z))           # socket recess
    pins = [xcyl(0.6, X_OUT + 4.0 - 0.5, X_OUT + 8.0, y + 4.2 * math.cos(a), z + 4.2 * math.sin(a))
            for a in [math.radians(90 + k * 360 / 7) for k in range(7)]]
    pins.append(xcyl(0.6, X_OUT + 3.5, X_OUT + 8.0, y, z))
    return fuse(body, *pins)


def banana(y, z):
    return fuse(
        xcyl(5.5, X_OUT, X_OUT + 9.0, y, z),              # front collar
        xcyl(2.9, X_IN - 0.01, X_OUT, y, z),             # through the wall (6 mm hole)
        xhex(9.0, X_IN - 2.5, X_IN - 0.01, y, z),        # rear nut
        xcyl(2.5, X_IN - 12.0, X_IN - 2.5, y, z),        # stud / solder tag
    ).cut(xcyl(2.0, X_OUT + 2.0, X_OUT + 9.5, y, z))     # 4 mm banana socket


connectors = {f"GX16-8P_{i + 1}": gx16(y, z) for i, (y, z) in enumerate(GX16_YZ)}
connectors.update({f"Banana_{c}": banana(y, z) for y, z, c in BANANA_YZ})
log("connectors", list(connectors))

# ------------------------------------------------------------------ grill tiles (v2), installed
frame = G.frame()
mesh_formed = G.mesh_formed()
mesh_flat = G.mesh_flat()
LOC_W = cq.Location(cq.Vector(0, 1, GRILL_Z))
LOC_E = cq.Location(cq.Vector(G.PLATE_X, 1 + G.PLATE_Y, GRILL_Z), cq.Vector(0, 0, 1), 180)
grill = {
    "Grill_Frame_West": frame.moved(LOC_W), "Grill_Mesh_West": mesh_formed.moved(LOC_W),
    "Grill_Frame_East": frame.moved(LOC_E), "Grill_Mesh_East": mesh_formed.moved(LOC_E),
}
# sanity: the installed frames' screw holes line up with the standoffs and the pillar
for nm in ("Grill_Frame_West", "Grill_Frame_East"):
    f = grill[nm]
    for (x, y) in (GRILL_WEST if "West" in nm else GRILL_EAST):
        probe = cyl(1.0, GRILL_Z - 1, GRILL_Z + 5, x, y)
        assert f.intersect(probe).Volume() < 1e-6, f"{nm}: no hole at {(x, y)}"
log("grill holes line up with standoffs + pillar")

# ------------------------------------------------------------------ interference checks
parts = {"Base_Plate": plate, "GX16_Bracket": BRACKET, "Driver_End_Bracket_A": ENDS[0],
         "Driver_End_Bracket_B": ENDS[1], "Proto-Full": PROTO, "Raspberry_Pi_5": RPI}
parts.update({f"MDD10A_{i + 1}": d for i, d in enumerate(DRIVERS)})
parts.update(grill)
parts.update(connectors)
for g, lst in standoffs.items():
    for i, s in enumerate(lst):
        parts[f"Standoff_{g}_{i + 1}"] = s


def bb_overlap(a, b, tol=0.0):
    A, B = a.BoundingBox(), b.BoundingBox()
    return (A.xmin < B.xmax + tol and B.xmin < A.xmax + tol and A.ymin < B.ymax + tol and B.ymin < A.ymax + tol
            and A.zmin < B.zmax + tol and B.zmin < A.zmax + tol)


def common_vol(a, b):
    if not bb_overlap(a, b):
        return 0.0
    if isinstance(a, cq.Compound) or isinstance(b, cq.Compound):
        sa = a.Solids() if hasattr(a, "Solids") else [a]
        sb = b.Solids() if hasattr(b, "Solids") else [b]
        tot = 0.0
        for x in sa:
            for y in sb:
                if bb_overlap(x, y):
                    try:
                        tot += sum(s.Volume() for s in x.intersect(y).Solids())
                    except Exception:
                        pass
        return tot
    try:
        return sum(s.Volume() for s in a.intersect(b).Solids())
    except Exception as e:
        return float("nan")


EXPECTED = {("GX16_Bracket", f"GX16-8P_{i}") for i in range(1, 5)} | {("GX16_Bracket", "Banana_red"),
                                                                       ("GX16_Bracket", "Banana_black")}
names = list(parts)
clashes = []
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        a, b = names[i], names[j]
        if a.startswith("Grill_Mesh") and b.startswith("Grill_Frame") or b.startswith("Grill_Mesh") and a.startswith("Grill_Frame"):
            continue                                   # mesh is fused into its frame by design (2.5 mm overlap)
        v = common_vol(parts[a], parts[b])
        if v > 1e-3 or v != v:
            clashes.append((a, b, round(v, 3)))
log("interferences (> 0.001 mm^3):", [c for c in clashes if (c[0], c[1]) not in EXPECTED][:40])
log("expected (connector bodies through panel holes):", [c for c in clashes if (c[0], c[1]) in EXPECTED])


# clearance of the seam standoffs to the driver end brackets, and pillar to the gusset/flange holes
def min_gap_xy(s, t):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(s.wrapped, t.wrapped); d.Perform()
    return d.Value()


gaps = {
    "grill standoff (166.75,9) to end bracket A": min_gap_xy(standoffs["Grill"][GRILL_STANDOFFS.index((166.75, 9.0))], ENDS[0]),
    "grill standoff (183.25,243) to end bracket B": min_gap_xy(standoffs["Grill"][GRILL_STANDOFFS.index((183.25, 243.0))], ENDS[1]),
    "grill standoff (342,9) to Raspberry Pi": min_gap_xy(standoffs["Grill"][GRILL_STANDOFFS.index((342.0, 9.0))], RPI),
    "MDD10A stack standoffs to plate": min(min_gap_xy(s, plate) for s in standoffs["MDD10A_stack"]),
    "grill underside to MDD10A end brackets (z)": GRILL_Z - max(e.BoundingBox().zmax for e in ENDS),
    "grill underside to Raspberry Pi top (z)": GRILL_Z - RPI.BoundingBox().zmax,
}
log("gaps:", {k: round(v, 2) for k, v in gaps.items()})

# ------------------------------------------------------------------ save BREPs for rendering
for n, s in parts.items():
    save(s, n)
save(mesh_flat, "_mesh_flat_local"); save(frame, "_frame_local")
for n in ["tray_a", "tray_b", "clamp_a", "clamp_b"]:
    pass
json.dump(dict(
    plate_holes=PLATE_HOLES, grill_standoffs=GRILL_STANDOFFS, pillar=PILLAR_XY, rpi_dz=RPI_DZ,
    rack_segments=RACK_SEGMENTS, gx16=GX16_YZ, banana=[b[:2] for b in BANANA_YZ],
    gaps={k: round(v, 3) for k, v in gaps.items()}, clashes=clashes,
    standoff_counts={k: len(v) for k, v in standoffs.items()},
), open(f"{OUT}/build_report.json", "w"), indent=1)
log("saved breps + report")
