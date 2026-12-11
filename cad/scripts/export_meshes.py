"""Tessellate the finished CAD into per-part .npz meshes (mm) with per-triangle material classes and smooth
per-face vertex normals, for the Blender renders. Also builds the perforated (lattice) formed grill mesh."""
import glob, json, math, os, sys, time
import numpy as np
import cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
import grill2 as G

T0 = time.time()
ONLY = [p for p in os.environ.get('ONLY', '').split(',') if p]


def want(n):
    return not ONLY or any(n.startswith(p) for p in ONLY)

B = "out/brep"
OUT = "out/mesh"
os.makedirs(OUT, exist_ok=True)
REP = json.load(open("out/build_report.json"))
MATS = ["alu", "petg", "brass", "pcb_green", "pcb_red", "pcb_black", "black", "gold", "nickel", "red_plastic",
        "alu_dark", "white_plastic", "tray", "clamp"]
MI = {m: i for i, m in enumerate(MATS)}


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def load(fn):
    s = TopoDS_Shape(); BRepTools.Read_s(s, fn, BRep_Builder()); return cq.Shape.cast(s)


def tessellate(shape, mat_of_face, lin=0.03, ang=0.25):
    """Returns V (n,3), N (n,3), F (m,3), M (m,) with per-face (unshared) vertices and surface normals."""
    sh = shape.wrapped
    BRepMesh_IncrementalMesh(sh, lin, False, ang, True)
    Vs, Ns, Fs, Ms = [], [], [], []
    off = 0
    exp = TopExp_Explorer(sh, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        exp.Next()
        if tri is None:
            continue
        if not tri.HasNormals():
            BRepLib_ToolTriangulatedShape.ComputeNormals_s(face, tri)
        trsf = loc.Transformation()
        n = tri.NbNodes()
        V = np.empty((n, 3)); N = np.empty((n, 3))
        for i in range(1, n + 1):
            p = tri.Node(i); V[i - 1] = (p.X(), p.Y(), p.Z())
            d = tri.Normal(i); N[i - 1] = (d.X(), d.Y(), d.Z())
        if not loc.IsIdentity():
            Rm = np.array([[trsf.Value(r, c) for c in (1, 2, 3)] for r in (1, 2, 3)])
            tv = np.array([trsf.Value(r, 4) for r in (1, 2, 3)])
            V = V @ Rm.T + tv
            N = N @ Rm.T
        m = tri.NbTriangles()
        F = np.empty((m, 3), dtype=np.int64)
        rev = face.Orientation() == TopAbs_REVERSED
        for i in range(1, m + 1):
            a, b, c = tri.Triangle(i).Get()
            F[i - 1] = (a - 1, c - 1, b - 1) if rev else (a - 1, b - 1, c - 1)
        if rev:
            N = -N
        mat = mat_of_face(cq.Face(face))
        Vs.append(V); Ns.append(N); Fs.append(F + off); Ms.append(np.full(m, MI[mat], dtype=np.int8))
        off += n
    if not Vs:
        return None
    return np.vstack(Vs), np.vstack(Ns), np.vstack(Fs), np.concatenate(Ms)


def write(name, parts):
    parts = [p for p in parts if p is not None]
    V = np.vstack([p[0] for p in parts]).astype(np.float32)
    N = np.vstack([p[1] for p in parts]).astype(np.float32)
    offs = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
    F = np.vstack([p[2] + o for p, o in zip(parts, offs)]).astype(np.int32)
    M = np.concatenate([p[3] for p in parts])
    np.savez_compressed(f"{OUT}/{name}.npz", V=V, N=N, F=F, M=M)
    return len(F)


def const(mat):
    return lambda f: mat


# ------------------------------------------------------------------ simple parts
simple = {"Base_Plate": "alu", "GX16_Bracket": "petg", "Driver_End_Bracket_A": "petg", "Driver_End_Bracket_B": "petg",
          "Grill_Frame_West": "petg", "Grill_Frame_East": "petg", "Proto-Full": "pcb_black",
          "Banana_red": "red_plastic", "Banana_black": "black"}
for n, m in simple.items():
    if not want(n):
        continue
    k = write(n, [tessellate(load(f"{B}/{n}.brep"), const(m), lin=0.02 if "Grill" in n else 0.03)])
    log(n, k)
for i in (range(1, 5) if want('GX16') else []):
    def gx_mat(f):
        bb = f.BoundingBox()
        return "gold" if (bb.ylen < 1.3 and bb.zlen < 1.3 and bb.xmin > 350.5) else "nickel"
    write(f"GX16-8P_{i}", [tessellate(load(f"{B}/GX16-8P_{i}.brep"), gx_mat)])
std = [write(os.path.basename(fn)[:-5], [tessellate(load(fn), const("brass"), lin=0.02)])
       for fn in sorted(glob.glob(f"{B}/Standoff_*.brep")) if want('Standoff')]
log("standoffs", len(std))
# solid formed meshes (used for the section / CAD-style views)
for n in (("Grill_Mesh_West", "Grill_Mesh_East") if want("Grill_Mesh") else ()):
    write(n + "_solid", [tessellate(load(f"{B}/{n}.brep"), const("petg"), lin=0.02, ang=0.15)])


# ------------------------------------------------------------------ MDD10A: colour by height above the PCB
def mdd_mat(f):
    bb = f.BoundingBox()
    y0, y1 = bb.ymin, bb.ymax
    base = math.floor((y0 - 55.0 + 0.5) / 20.0) * 20.0 + 55.0          # this board's PCB back face
    top = y1 - (base + 2.0)
    if top <= 0.05:
        return "pcb_red"
    if f.geomType() in ("CYLINDER", "TORUS") and bb.xlen > 8 and bb.zlen > 8:
        return "alu_dark"                                         # electrolytic caps (R5)
    if top > 5.5:
        return "black"
    return "black"


mdd_tris = [write(f"MDD10A_{i}", [tessellate(load(f"{B}/MDD10A_{i}.brep"), mdd_mat)]) for i in range(1, 9) if want("MDD10A")]
log("MDD10A", mdd_tris[:2])

# ------------------------------------------------------------------ Raspberry Pi 5 (names from the source STEP)
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name

doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True)
r.ReadFile(os.environ.get("COIL_STEP", "COIL_CONTROL_SYSTEM.step")); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())


def lname(lab):
    a = TDataStd_Name()
    return a.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), a) else "part"


def leaves(lab, loc, out):
    if st.IsReference_s(lab):
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
        leaves(ref, loc.Multiplied(st.GetLocation_s(lab)), out); return
    if st.IsAssembly_s(lab):
        seq = TDF_LabelSequence(); st.GetComponents_s(lab, seq)
        for i in range(1, seq.Length() + 1):
            leaves(seq.Value(i), loc, out)
        return
    out.append((lname(lab), cq.Shape.cast(st.GetShape_s(lab).Moved(loc))))


if not want('Raspberry'):
    sys.exit(0) if not want('Grill_Lattice') else None
roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
top = TDF_LabelSequence(); st.GetComponents_s(roots.Value(1), top)
rpi = []
for i in range(1, top.Length() + 1):
    ref = TDF_Label(); st.GetReferredShape_s(top.Value(i), ref)
    if "RASPBERRY" in lname(ref).upper():
        leaves(top.Value(i), TopLoc_Location(), rpi)
DZ = REP["rpi_dz"]
parts = []
for n, s in rpi:
    u = n.upper()
    s = s.translate(cq.Vector(0, 0, DZ))
    for sol in (s.Solids() or [s]):
        bb = sol.BoundingBox()
        if "PLATE_RASPBERRY" in u:
            m = "pcb_green"
        elif "PIN_HEADER" in u:
            m = "gold" if max(bb.xlen, bb.ylen) < 1.0 else "black"
        elif "USB_3" in u:
            m = "nickel" if sol.Volume() > 40 else "black"
        elif any(k in u for k in ("USB", "ETHERNET_PORT", "HDMI", "METAL_PLATE", "STOCK", "SLOT_CARD", "BROADCOM")):
            m = "nickel"
        elif "CAMERA_DISPLAY" in u:
            m = "white_plastic" if sol.Volume() > 30 else "black"
        else:
            m = "black"
        parts.append(tessellate(sol, const(m), lin=0.02))
log("RPi tris", write("Raspberry_Pi_5", parts))


# ------------------------------------------------------------------ perforated formed grill (render only)
g = G.membrane_geometry()
CZ, R, T = G.DOME_H - G.DOME_R, G.DOME_R, G.T_MESH


def dist_q(x, y):
    dx = np.maximum(np.maximum(G.Q_X0 - x, 0), x - G.Q_X1)
    dy = np.maximum(np.maximum(G.Q_Y0 - y, 0), y - G.Q_Y1)
    return np.hypot(dx, dy)


def z_bot(d):
    z = np.where(d <= g["tx"], CZ + np.sqrt(np.maximum(R ** 2 - d ** 2, 0)), 0.0)
    ramp = (d > g["tx"]) & (d < g["px"])
    z = np.where(ramp, g["tz"] * (g["px"] - d) / (g["px"] - g["tx"]), z)
    return np.where(d >= g["px"], 0.0, z)


def z_top(d):
    z = np.where(d <= g["tox"], CZ + np.sqrt(np.maximum((R + T) ** 2 - d ** 2, 0)), T)
    ramp = (d > g["tox"]) & (d < g["box"])
    return np.where(ramp, T + (g["toz"] - T) * (g["box"] - d) / (g["box"] - g["tox"]), z)


PITCH, BAR = 2.4, 0.6                       # 45-degree grid lattice: 1.8 mm diamond holes
D_MAX = G.Q_INSET + 1.6                     # generate a little past the opening edge (hidden under the frame)


def lattice_tile():
    """Bars along u and v (45 deg) in tile-local coordinates, as quads -> triangles with top, bottom and side walls."""
    s2 = math.sqrt(2.0)
    # bounding range in (u, v): u = (x + y)/sqrt2, v = (x - y)/sqrt2
    xs = [0, G.TILE_X]; ys = [0, G.TILE_Y]
    us = [(x + y) / s2 for x in xs for y in ys]; vs = [(x - y) / s2 for x in xs for y in ys]
    ku = np.arange(math.floor(min(us) / PITCH) - 1, math.ceil(max(us) / PITCH) + 1)
    kv = np.arange(math.floor(min(vs) / PITCH) - 1, math.ceil(max(vs) / PITCH) + 1)
    rects = []                                                         # (u0, u1, v0, v1) material pieces
    for a in ku:
        for b in kv:
            u0, v0 = a * PITCH, b * PITCH
            rects.append((u0, u0 + BAR, v0, v0 + PITCH))               # bar along v
            rects.append((u0 + BAR, u0 + PITCH, v0, v0 + BAR))         # bar along u
    rects = np.array(rects)
    cu = (rects[:, 0] + rects[:, 1]) / 2; cv = (rects[:, 2] + rects[:, 3]) / 2
    cx = (cu + cv) / s2; cy = (cu - cv) / s2
    keep = dist_q(cx, cy) <= D_MAX
    rects = rects[keep]
    # subdivide long bars along their length so the curved surface is followed (<= 0.6 mm segments)
    pieces = []
    for u0, u1, v0, v1 in rects:
        lu, lv = u1 - u0, v1 - v0
        nu = max(1, int(math.ceil(lu / 0.6))); nv = max(1, int(math.ceil(lv / 0.6)))
        for i in range(nu):
            for j in range(nv):
                pieces.append((u0 + lu * i / nu, u0 + lu * (i + 1) / nu, v0 + lv * j / nv, v0 + lv * (j + 1) / nv))
    P = np.array(pieces)
    n = len(P)
    # 4 corners per piece in (u, v) -> (x, y)
    cu = np.stack([P[:, 0], P[:, 1], P[:, 1], P[:, 0]], 1); cv = np.stack([P[:, 2], P[:, 2], P[:, 3], P[:, 3]], 1)
    X = (cu + cv) / s2; Y = (cu - cv) / s2
    D = dist_q(X, Y)
    ZT, ZB = z_top(D), z_bot(D)
    top = np.stack([X, Y, ZT], -1); bot = np.stack([X, Y, ZB], -1)             # (n,4,3)
    V = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)])
    nb = 4 * n
    idx = np.arange(n)[:, None] * 4
    Ft = np.concatenate([idx + [0, 1, 2], idx + [0, 2, 3]])
    Fb = np.concatenate([idx + nb + [0, 2, 1], idx + nb + [0, 3, 2]])
    # side walls only on piece edges that border a hole: approximate by adding all 4 walls of every piece
    walls = []
    for e0, e1 in ((0, 1), (1, 2), (2, 3), (3, 0)):
        walls.append(np.stack([idx[:, 0] + e0, idx[:, 0] + e1, idx[:, 0] + nb + e1], 1))
        walls.append(np.stack([idx[:, 0] + e0, idx[:, 0] + nb + e1, idx[:, 0] + nb + e0], 1))
    F = np.concatenate([Ft, Fb] + walls).astype(np.int64)
    return V, F


V, F = lattice_tile()
log("lattice tile: verts", len(V), "tris", len(F))
for name, (ox, oy, rot) in {"Grill_Lattice_West": (0.0, 1.0, False), "Grill_Lattice_East": (G.PLATE_X, 1.0 + G.PLATE_Y, True)}.items():
    W = V.copy()
    if rot:
        W[:, 0] = ox - V[:, 0]; W[:, 1] = oy - V[:, 1]
    else:
        W[:, 0] = V[:, 0] + ox; W[:, 1] = V[:, 1] + oy
    W[:, 2] = V[:, 2] + 70.0
    np.savez_compressed(f"{OUT}/{name}.npz", V=W.astype(np.float32), N=np.zeros((0, 3), np.float32),
                        F=F.astype(np.int32), M=np.full(len(F), MI["petg"], np.int8))
log("done")
json.dump(MATS, open(f"{OUT}/materials.json", "w"))
