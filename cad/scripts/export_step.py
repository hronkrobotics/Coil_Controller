"""Export the finished Coil Controller CAD as STEP (AP214, names + colours), split like CNC_Controller/cad."""
import os
import glob, json, os, time
import cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
import grill2 as G
from OCP.STEPControl import STEPControl_Writer, STEPControl_Controller
from OCP.Interface import Interface_Static

T0 = time.time()
STEPControl_Controller.Init_s(); _w = STEPControl_Writer()
assert Interface_Static.SetIVal_s("write.surfacecurve.mode", 0)   # no pcurves: ~2.5x smaller, still exact B-rep
B = "out/brep"
OUT = "out/cad"
os.makedirs(OUT, exist_ok=True)
REP = json.load(open("out/build_report.json"))


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def load(fn):
    s = TopoDS_Shape(); BRepTools.Read_s(s, fn, BRep_Builder()); return cq.Shape.cast(s)


C = dict(
    alu=cq.Color(0.80, 0.81, 0.82), petg=cq.Color(0.93, 0.93, 0.91), brass=cq.Color(0.83, 0.64, 0.33),
    nickel=cq.Color(0.72, 0.73, 0.75), red=cq.Color(0.75, 0.08, 0.08), black=cq.Color(0.06, 0.06, 0.06),
    pcb_green=cq.Color(0.10, 0.42, 0.20), pcb_red=cq.Color(0.55, 0.06, 0.06), pcb_black=cq.Color(0.04, 0.04, 0.04),
    tray=cq.Color(0.93, 0.55, 0.18), clamp=cq.Color(0.22, 0.55, 0.72), mesh=cq.Color(0.86, 0.86, 0.84),
)


def save(assy, fn):
    path = f"{OUT}/{fn}"
    assy.export(path, exportType="STEP", mode="default", write_pcurves=False)
    log(fn, round(os.path.getsize(path) / 1e6, 2), "MB")


# ------------------------------------------------------------------ RPi parts with names (read first)
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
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


roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
top = TDF_LabelSequence(); st.GetComponents_s(roots.Value(1), top)
rpi_parts = []
for i in range(1, top.Length() + 1):
    ref = TDF_Label(); st.GetReferredShape_s(top.Value(i), ref)
    if "RASPBERRY" in lname(ref).upper():
        leaves(top.Value(i), TopLoc_Location(), rpi_parts)
log("RPi leaves:", len(rpi_parts))

# ------------------------------------------------------------------ Hardware.step
hw = cq.Assembly(name="Coil_Controller_Hardware")
hw.add(load(f"{B}/Base_Plate.brep"), name="Base_Plate_350x250x5_Al", color=C["alu"])
hw.add(load(f"{B}/GX16_Bracket.brep"), name="GX16_Panel_Bracket_PETG", color=C["petg"])
hw.add(load(f"{B}/Driver_End_Bracket_A.brep"), name="MDD10A_End_Bracket_A_PETG", color=C["petg"])
hw.add(load(f"{B}/Driver_End_Bracket_B.brep"), name="MDD10A_End_Bracket_B_PETG", color=C["petg"])
groups = {
    "Grill": ("Standoffs_Grill_M3x70", C["brass"]),
    "MDD10A_stack": ("Standoffs_MDD10A_Stack_M3x18", C["brass"]),
    "ProtoFull": ("Standoffs_ProtoFull_M3x5", C["brass"]),
    "RaspberryPi": ("Standoffs_RaspberryPi_M2.5x5", C["brass"]),
}
for key, (gname, col) in groups.items():
    g = cq.Assembly(name=gname)
    for i, fn in enumerate(sorted(glob.glob(f"{B}/Standoff_{key}_*.brep"), key=lambda f: int(f.rsplit("_", 1)[1][:-5]))):
        g.add(load(fn), name=f"{gname}_{i + 1}", color=col)
    hw.add(g)
pc = cq.Assembly(name="Panel_Connectors_simplified")
for i in range(1, 5):
    pc.add(load(f"{B}/GX16-8P_{i}.brep"), name=f"GX16-8P_socket_{i}", color=C["nickel"])
pc.add(load(f"{B}/Banana_red.brep"), name="Banana_jack_plus_red", color=C["red"])
pc.add(load(f"{B}/Banana_black.brep"), name="Banana_jack_minus_black", color=C["black"])
hw.add(pc)
save(hw, "Hardware.step")

# ------------------------------------------------------------------ Electronics.step


def rpi_color(n):
    u = n.upper()
    if "PLATE_RASPBERRY" in u: return C["pcb_green"]
    if any(k in u for k in ("USB", "ETHERNET_PORT", "HDMI", "METAL_PLATE", "STOCK", "SLOT_CARD", "BROADCOM")): return C["nickel"]
    return C["black"]


el = cq.Assembly(name="Coil_Controller_Electronics")
rp = cq.Assembly(name="Raspberry_Pi_5_on_5mm_standoffs")
used = {}
for n, s in rpi_parts:
    k = n.replace(" ", "_").strip(".") or "part"
    used[k] = used.get(k, 0) + 1
    rp.add(s.translate(cq.Vector(0, 0, REP["rpi_dz"])), name=f"{k}_{used[k]}", color=rpi_color(n))
el.add(rp)
dr = cq.Assembly(name="Cytron_MDD10A_x8")
mdd = load(f"{B}/MDD10A_1.brep")                                     # one definition, eight instances
y0 = mdd.BoundingBox().ymin
for i in range(1, 9):
    yi = load(f"{B}/MDD10A_{i}.brep").BoundingBox().ymin
    dr.add(mdd, name=f"MDD10A_{i}", color=C["pcb_red"], loc=cq.Location(cq.Vector(0, yi - y0, 0)))
el.add(dr)
el.add(load(f"{B}/Proto-Full.brep"), name="PTSolns_Proto-Full_v2.1", color=C["pcb_black"])
save(el, "Electronics.step")

# ------------------------------------------------------------------ Grill_Parts.step
P = {n: load(f"parts2_{n}.brep") for n in ["frame", "mesh_flat", "mesh_formed", "tray_a", "tray_b", "clamp_a", "clamp_b"]}


def tile(name, mesh, mesh_name):
    a = cq.Assembly(name=name)
    a.add(P["frame"], name="Grill_Frame", color=C["petg"])
    a.add(P[mesh], name=mesh_name, color=C["mesh"])
    return a


Z = 70.0
gp = cq.Assembly(name="Coil_Grill_Parts")
gp.add(tile("Thermoformed_Grill_West", "mesh_formed", "Grill_Mesh_Thermoformed"), loc=cq.Location(cq.Vector(0, 1, Z)))
gp.add(tile("Thermoformed_Grill_East", "mesh_formed", "Grill_Mesh_Thermoformed"),
       loc=cq.Location(cq.Vector(G.PLATE_X, 1 + G.PLATE_Y, Z), cq.Vector(0, 0, 1), 180))
DX, DY = 420.0, 1.0
mold = cq.Assembly(name="Thermoform_Mold")
mold.add(P["tray_a"], name="Mold_Tray_Half_1", color=C["tray"])
mold.add(P["tray_b"], name="Mold_Tray_Half_2", color=C["tray"])
mold.add(P["clamp_a"], name="Mold_Clamp_Half_1", color=C["clamp"], loc=cq.Location(cq.Vector(0, 0, 62)))
mold.add(P["clamp_b"], name="Mold_Clamp_Half_2", color=C["clamp"], loc=cq.Location(cq.Vector(0, 0, 62)))
gp.add(tile("Printed_Grill_Blank", "mesh_flat", "Grill_Mesh_Printed_Flat"), loc=cq.Location(cq.Vector(DX, DY, 38)))
gp.add(mold, loc=cq.Location(cq.Vector(DX, DY, 0)))
save(gp, "Grill_Parts.step")
log("done")
