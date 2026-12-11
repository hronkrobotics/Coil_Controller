import sys, math
import cadquery as cq
import vtk
from cadquery import Vector as V
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder
import cnc_fig as C

THEMES = {
    "light": dict(bg=(1, 1, 1), bg_hex="#ffffff", fg="#111111", muted="#555555", grid="#e3e3e3",
                  frame3d=(0.16, 0.16, 0.17), mesh3d=(0.66, 0.68, 0.70), frame2d="#222224", mesh2d="#9aa0a6",
                  edge3d=(0.08, 0.08, 0.08), poly_edge="#000000"),
    "dark": dict(bg=(11 / 255, 11 / 255, 12 / 255), bg_hex="#0b0b0c", fg="#efefea", muted="#a9adb3", grid="#26262a",
                 frame3d=(0.90, 0.90, 0.88), mesh3d=(0.52, 0.55, 0.58), frame2d="#e9e9e4", mesh2d="#8b9197",
                 edge3d=(0.05, 0.05, 0.05), poly_edge="#0b0b0c"),
}
TRAY, CLAMP = (0.93, 0.55, 0.18), (0.25, 0.56, 0.74)


def load(fn):
    s = TopoDS_Shape(); BRepTools.Read_s(s, fn, BRep_Builder()); return cq.Shape.cast(s)


def actor(shape, color, edge=(0.08, 0.08, 0.08), tol=0.15, opacity=1.0, feature=35):
    verts, tris = shape.tessellate(tol, 0.3)
    pts = vtk.vtkPoints()
    for v in verts:
        pts.InsertNextPoint(v.x, v.y, v.z)
    cells = vtk.vtkCellArray()
    for t in tris:
        cells.InsertNextCell(3)
        for i in t:
            cells.InsertCellPoint(i)
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(feature); n.SplittingOn(); n.Update()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    p = a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetAmbient(0.28); p.SetDiffuse(0.72); p.SetSpecular(0.12)
    fe = vtk.vtkFeatureEdges(); fe.SetInputData(pd); fe.BoundaryEdgesOff(); fe.FeatureEdgesOn()
    fe.SetFeatureAngle(feature); fe.ManifoldEdgesOff(); fe.NonManifoldEdgesOff(); fe.Update()
    em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff()
    ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(*edge); ea.GetProperty().SetLineWidth(1.2)
    return [a, ea]


def render(items, fn, cam_pos, focal, bg, up=(0, 0, 1), size=(1500, 1050), zoom=1.0):
    ren = vtk.vtkRenderer(); ren.SetBackground(*bg)
    for it in items:
        for a in it:
            ren.AddActor(a)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    win.SetMultiSamples(8)
    cam = ren.GetActiveCamera(); cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*up)
    cam.SetViewAngle(22); ren.ResetCamera(); cam.Zoom(zoom)
    light = vtk.vtkLight(); light.SetLightTypeToCameraLight(); light.SetPosition(0.3, 0.6, 1); ren.AddLight(light)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(fn); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()


# ---------- geometry ----------
mesh_formed = load("cnc_mesh_formed.brep")
frame = load("cnc_frame.brep")
mesh_flat = load("cnc_mesh_flat.brep")
tray_F = load("cnc_tray.brep")
clamp_F = load("cnc_clamp.brep")

grill_left = [C.tf(frame, C.M_LOCAL_TO_BOX), C.tf(mesh_formed, C.M_LOCAL_TO_BOX)]
grill_right = [s.mirror("YZ", (112.5, 0, 0)) for s in grill_left]

hw = cq.importers.importStep(C.CAD + "Hardware.step").solids().vals()
ex = cq.importers.importStep(C.CAD + "Extrusions.step").solids().vals()
el = cq.importers.importStep(C.CAD + "Electronics.step").solids().vals()


def hw_color(i):
    if i in (1, 2):
        return (0.62, 0.63, 0.65)          # outer side frames
    if i in (6, 7):
        return (0.94, 0.94, 0.93)          # inner side panels
    if i in (3, 4, 5, 8):
        return (0.88, 0.88, 0.87)          # front, lid, top, rear
    if i == 0:
        return (0.30, 0.30, 0.32)
    return (0.74, 0.74, 0.75)              # brackets


def check_installed():
    out = {}
    hwc = cq.Compound.makeCompound(hw)
    for name, parts in (("left", grill_left), ("right", grill_right)):
        g = cq.Compound.makeCompound(parts)
        out[name] = round(sum(s.Volume() for s in g.intersect(hwc).Solids()), 3)
        bb = g.BoundingBox()
        out[name + "_bbox"] = [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)]
    return out


def renders(theme):
    T = THEMES[theme]
    box = [actor(s, hw_color(i), edge=(0.25, 0.25, 0.27)) for i, s in enumerate(hw)]
    box += [actor(s, (0.20, 0.21, 0.23), edge=(0.05, 0.05, 0.05)) for s in ex]
    box += [actor(s, (0.17, 0.18, 0.20), edge=(0.05, 0.05, 0.05)) for s in el]
    gr = []
    for g in (grill_left, grill_right):
        gr += [actor(g[0], T["frame3d"], edge=T["edge3d"]), actor(g[1], T["mesh3d"], edge=T["edge3d"])]
    render(box + gr, f"cnc_{theme}_installed.png", (-560, 330, 300), (112, 166, 62), T["bg"], zoom=1.30)
    # exploded mold stack in local coords: tray 0..22, printed grill 38..42, clamp 62..82
    up = lambda s, dz: s.translate(V(0, 0, dz))
    stack = [actor(up(tray_F, 10), TRAY, edge=(0.25, 0.14, 0.04)),
             actor(up(frame, 38), T["frame3d"], edge=T["edge3d"]),
             actor(up(mesh_flat, 38), T["mesh3d"], edge=T["edge3d"]),
             actor(up(clamp_F, 62), CLAMP, edge=(0.05, 0.15, 0.22))]
    render(stack, f"cnc_{theme}_stack.png", (143 + 430, 71 - 520, 380), (143, 71, 40), T["bg"], zoom=1.30)


if __name__ == "__main__":
    print(check_installed())
    for th in sys.argv[1:] or ["light", "dark"]:
        renders(th)
        print("rendered", th)
