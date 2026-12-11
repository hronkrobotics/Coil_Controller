"""Coil control system top grill: printed blank, thermoformed tile, and split thermoform mold.

All mold relationships are taken from CNC_Controller cad/Fan_Grill_Parts.step and referenced to the
frame's inner opening I (the mesh window):
  mesh outline       H = I + 2.5   (mesh overlaps the frame by 2.5)
  pin holes          dia 2.6 at the corners of H
  clamp window       W = I + 1.0
  clamp counterbore  C = frame outline + 0.2, depth 4.2 (frame is 4.0)
  clamp outline      K = I + 16.0, 20 thick
  tray pocket        P = K + 1.2, 12 deep, 2.8 x 45 deg lead-in, 10 floor, 2.8 walls
  dome               plateau Q = I - 16.74, 5.5 high, R17.5 roll -> base sits 4.0 inside I
v2 (2026-12-10): the frame opening and everything derived from it (clamp window W, mesh outline H)
  now have R(16.74 + d) corners, i.e. they are offsets of the dome plateau Q. That fills the frame corners
  with pads (the formed mesh was already flat there) and makes room for an M3 hole at each corner,
  concentric with the R8 plate corner. Pins, counterbore, tray and dome are unchanged.
Units: mm. Tile-local frame: outer edge at x=0, seam edge at x=TILE_X, frame bottom at z=0.
"""
import math
import cadquery as cq
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffsetShape
from OCP.BRepOffset import BRepOffset_Skin
from OCP.GeomAbs import GeomAbs_Arc

# ---------------- parameters ----------------
PLATE_X, PLATE_Y = 350.0, 250.0
SEAM_GAP = 0.5
TILE_X, TILE_Y = (PLATE_X - SEAM_GAP) / 2, PLATE_Y          # 174.75 x 250
CORNER_R = 8.0                                               # plate corner radius
BORDER = 6.0                                                 # frame border width
T_FRAME, T_MESH = 4.0, 3.0
PIN_D = 2.6
I_X0, I_X1, I_Y0, I_Y1 = BORDER, TILE_X - BORDER, BORDER, TILE_Y - BORDER
I_R = CORNER_R - BORDER                                      # 2.0 on the outer side, seam side sharp

CLAMP_T, CB_DEPTH = 20.0, 4.2
TRAY_FLOOR, POCKET_DEPTH, CHAMFER = 10.0, 12.0, 2.8
TRAY_H = TRAY_FLOOR + POCKET_DEPTH                           # 22
DOME_H, DOME_R = 5.5, 17.5
Q_INSET = 16.74

OFF = dict(H=2.5, F=BORDER, C=BORDER + 0.2, W=1.0, K=16.0, P=17.2, T=20.0)

SPLIT_Y = TILE_Y / 2                                         # mold split plane
DOWEL_D, DOWEL_DEPTH = PIN_D, 8.0


# ---------------- 2D outlines ----------------
def tile_outline(d, z=0.0):
    """Offset of I by d: rounded (R = I_R + d) on the outer side (x small), sharp on the seam side."""
    x0, x1, y0, y1 = I_X0 - d, I_X1 + d, I_Y0 - d, I_Y1 + d
    r = max(I_R + d, 0.0)
    V = lambda x, y: cq.Vector(x, y, z)
    e = []
    if r > 1e-9:
        e.append(cq.Edge.makeLine(V(x0 + r, y0), V(x1, y0)))
        e.append(cq.Edge.makeLine(V(x1, y0), V(x1, y1)))
        e.append(cq.Edge.makeLine(V(x1, y1), V(x0 + r, y1)))
        c = (x0 + r, y1 - r)
        e.append(cq.Edge.makeThreePointArc(V(x0 + r, y1), V(c[0] - r / math.sqrt(2), c[1] + r / math.sqrt(2)), V(x0, y1 - r)))
        e.append(cq.Edge.makeLine(V(x0, y1 - r), V(x0, y0 + r)))
        c = (x0 + r, y0 + r)
        e.append(cq.Edge.makeThreePointArc(V(x0, y0 + r), V(c[0] - r / math.sqrt(2), c[1] - r / math.sqrt(2)), V(x0 + r, y0)))
    else:
        pts = [V(x0, y0), V(x1, y0), V(x1, y1), V(x0, y1), V(x0, y0)]
        e = [cq.Edge.makeLine(pts[i], pts[i + 1]) for i in range(4)]
    return cq.Wire.assembleEdges(e)


Q_X0, Q_X1, Q_Y0, Q_Y1 = I_X0 + Q_INSET, I_X1 - Q_INSET, I_Y0 + Q_INSET, I_Y1 - Q_INSET


def q_outline(rho, z=0.0):
    """Q (sharp rectangle) grown by rho with full-round corners (Minkowski with a disc)."""
    x0, x1, y0, y1, r = Q_X0, Q_X1, Q_Y0, Q_Y1, rho
    V = lambda x, y: cq.Vector(x, y, z)
    s = r / math.sqrt(2)
    e = [
        cq.Edge.makeLine(V(x0, y0 - r), V(x1, y0 - r)),
        cq.Edge.makeThreePointArc(V(x1, y0 - r), V(x1 + s, y0 - s), V(x1 + r, y0)),
        cq.Edge.makeLine(V(x1 + r, y0), V(x1 + r, y1)),
        cq.Edge.makeThreePointArc(V(x1 + r, y1), V(x1 + s, y1 + s), V(x1, y1 + r)),
        cq.Edge.makeLine(V(x1, y1 + r), V(x0, y1 + r)),
        cq.Edge.makeThreePointArc(V(x0, y1 + r), V(x0 - s, y1 + s), V(x0 - r, y1)),
        cq.Edge.makeLine(V(x0 - r, y1), V(x0 - r, y0)),
        cq.Edge.makeThreePointArc(V(x0 - r, y0), V(x0 - s, y0 - s), V(x0, y0 - r)),
    ]
    return cq.Wire.assembleEdges(e)


def prism(wire, z0, z1):
    f = cq.Face.makeFromWires(wire.translate(cq.Vector(0, 0, z0 - wire.Center().z)))
    return cq.Solid.extrudeLinear(f, cq.Vector(0, 0, z1 - z0))


def loft(w0, w1):
    return cq.Solid.makeLoft([w0, w1], ruled=True)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def ball_offset(solid, r):
    mk = BRepOffsetAPI_MakeOffsetShape()
    mk.PerformByJoin(solid.wrapped, r, 1e-6, BRepOffset_Skin, False, False, GeomAbs_Arc, False)
    mk.Build()
    sh = cq.Shape.cast(mk.Shape())
    sols = sh.Solids()
    if sols:
        return sols[0]
    return cq.Solid.makeSolid(cq.Shell.makeShell(sh.Faces()))


def one(shape):
    s = shape.Solids()
    assert len(s) == 1, f"expected 1 solid, got {len(s)}"
    return s[0]


def fuse(*shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.clean()



# ---------------- v2: opening-derived outlines and M3 mounting holes ----------------
def open_outline(d, z=0.0):
    """Frame opening grown by d: straight edges at I + d, R(16.74 + d) corners (an offset of Q)."""
    return q_outline(Q_INSET + d, z)


SCREW_D = 3.4                                                # M3 clearance
SCREW_XY = 8.0                                               # from each tile corner (= R8 corner centre)
SCREWS = [(SCREW_XY, SCREW_XY), (SCREW_XY, TILE_Y - SCREW_XY),
          (TILE_X - SCREW_XY, SCREW_XY), (TILE_X - SCREW_XY, TILE_Y - SCREW_XY)]


def screw_tools(z0, z1, d=SCREW_D):
    return fuse(*[cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0)) for x, y in SCREWS])

# ---------------- pins ----------------
_rp = 5.2 / math.sqrt(2)                     # outer-side pins on the corner bisector, 5.2 from the arc centre
PINS = [
    (I_X1 + 2.5, I_Y0 - 2.5), (I_X1 + 2.5, I_Y1 + 2.5),                      # seam side: corners of H
    (I_X0 + I_R - _rp, I_Y0 + I_R - _rp), (I_X0 + I_R - _rp, I_Y1 - I_R + _rp),  # outer side
]


def pin_tools(z0, z1, d=PIN_D):
    return fuse(*[cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0)) for x, y in PINS])


# ---------------- grill tile ----------------
def frame():
    f = prism(tile_outline(OFF["F"]), 0, T_FRAME).cut(prism(open_outline(0), -1, T_FRAME + 1))
    f = f.cut(pin_tools(-1, T_FRAME + 1)).cut(screw_tools(-1, T_FRAME + 1))
    return one(f)


def mesh_flat():
    m = prism(open_outline(OFF["H"]), 0, T_MESH)
    return one(m.cut(pin_tools(-1, T_MESH + 1)))


def dome_solid(base_z, R, top_z, zmin):
    """(Q-prism (+) ball R) with its top at top_z, kept for z >= zmin."""
    core = box(Q_X0, Q_X1, Q_Y0, Q_Y1, top_z - R - 60, top_z - R)
    d = ball_offset(core, R)
    keep = box(Q_X0 - R - 5, Q_X1 + R + 5, Q_Y0 - R - 5, Q_Y1 + R + 5, zmin, top_z + 5)
    return one(d.intersect(keep))


def membrane_geometry():
    """Taut-membrane profile: straight ramp from the frame edge tangent onto the R17.5 roll."""
    cz = DOME_H - DOME_R                                     # roll centre height (-12)
    px, pz = OFF["F"] - BORDER + Q_INSET, 0.0               # frame inner edge, measured from Q (16.74)
    vx, vz = px - 0.0, pz - cz
    L = math.hypot(vx, vz)
    a = math.atan2(vz, vx)
    phi = a + math.acos(DOME_R / L)                          # upper tangent point angle
    tx, tz = DOME_R * math.cos(phi), cz + DOME_R * math.sin(phi)
    slope = (tz - pz) / (px - tx)                            # rise per mm toward the centre
    nx, nz = math.cos(phi), math.sin(phi)
    tox, toz = tx + T_MESH * nx, tz + T_MESH * nz            # outer surface tangent point
    box_ = tox + (toz - T_MESH) / slope                      # outer ramp meets z = T_MESH
    return dict(cz=cz, px=px, tx=tx, tz=tz, slope=slope, tox=tox, toz=toz, box=box_,
                angle=math.degrees(math.atan(slope)))


def mesh_formed():
    g = membrane_geometry()
    lower = fuse(
        loft(q_outline(g["px"], 0.0), q_outline(g["tx"], g["tz"])),
        dome_solid(0, DOME_R, DOME_H, g["tz"]),
    )
    upper = fuse(
        prism(open_outline(OFF["H"]), 0, T_MESH),
        loft(q_outline(g["box"], T_MESH), q_outline(g["tox"], g["toz"])),
        dome_solid(0, DOME_R + T_MESH, DOME_H + T_MESH, g["toz"]),
    )
    m = upper.cut(lower).intersect(prism(open_outline(OFF["H"]), -1, 20))
    return one(m.cut(pin_tools(-1, 20)))


# ---------------- mold ----------------
def clamp():
    """Clamp frame in forming orientation: counterbore face at z=0 (down), back at z=CLAMP_T."""
    c = prism(tile_outline(OFF["K"]), 0, CLAMP_T)
    c = c.cut(prism(tile_outline(OFF["C"]), -1, CB_DEPTH))
    c = c.cut(prism(open_outline(OFF["W"]), -1, CLAMP_T + 1))
    c = c.cut(pin_tools(-1, CLAMP_T + 1))
    return one(c)


def tray():
    t = prism(tile_outline(OFF["T"]), 0, TRAY_H)
    z_ch = TRAY_H - CHAMFER
    pocket = fuse(
        prism(tile_outline(OFF["P"]), TRAY_FLOOR, z_ch + 0.01),
        loft(tile_outline(OFF["P"], z_ch), tile_outline(OFF["P"] + CHAMFER + 1.0, TRAY_H + 1.0)),
    )
    t = t.cut(pocket)
    t = t.fuse(dome_solid(TRAY_FLOOR, DOME_R, TRAY_FLOOR + DOME_H, TRAY_FLOOR - 0.5)).clean()
    t = t.cut(pin_tools(-1, TRAY_FLOOR + 1))
    return one(t)


def split(solid, dowels, y=SPLIT_Y):
    """Cut at y and bore glue-alignment dowel holes (x, z) into both faces."""
    bb = solid.BoundingBox()
    lo = box(bb.xmin - 1, bb.xmax + 1, bb.ymin - 1, y, bb.zmin - 1, bb.zmax + 1)
    hi = box(bb.xmin - 1, bb.xmax + 1, y, bb.ymax + 1, bb.zmin - 1, bb.zmax + 1)
    holes = fuse(*[
        cq.Solid.makeCylinder(DOWEL_D / 2, 2 * DOWEL_DEPTH, cq.Vector(x, y - DOWEL_DEPTH, z), cq.Vector(0, 1, 0))
        for x, z in dowels])
    a = one(solid.intersect(lo).cut(holes))
    b = one(solid.intersect(hi).cut(holes))
    return a, b


TRAY_DOWELS = [(I_X0 - 1.0, TRAY_FLOOR / 2), ((I_X0 + I_X1) / 2, TRAY_FLOOR / 2), (I_X1 + 1.0, TRAY_FLOOR / 2)]
_rail_o = ((I_X0 - OFF["K"]) + (I_X0 - OFF["W"])) / 2       # outer rail centre x
_rail_s = ((I_X1 + OFF["W"]) + (I_X1 + OFF["K"])) / 2       # seam rail centre x
CLAMP_DOWELS = [(_rail_o, 9.0), (_rail_o, 15.5), (_rail_s, 9.0), (_rail_s, 15.5)]


if __name__ == "__main__":
    g = membrane_geometry()
    print({k: round(v, 3) for k, v in g.items()})
    print("pins", [(round(x, 3), round(y, 3)) for x, y in PINS])
    for name, fn in [("frame", frame), ("mesh_flat", mesh_flat), ("mesh_formed", mesh_formed),
                     ("clamp", clamp), ("tray", tray)]:
        s = fn()
        bb = s.BoundingBox()
        print(f"{name:12s} valid={s.isValid()} vol={s.Volume():10.1f} "
              f"bb=({bb.xmin:.2f},{bb.ymin:.2f},{bb.zmin:.2f})-({bb.xmax:.2f},{bb.ymax:.2f},{bb.zmax:.2f})")
