import sys, glob, os, vtk, cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder
def load(fn):
    s = TopoDS_Shape(); BRepTools.Read_s(s, fn, BRep_Builder()); return cq.Shape.cast(s)
COL = {"Base_Plate": (0.75,0.76,0.78), "GX16_Bracket": (0.92,0.92,0.9), "Driver_End": (0.92,0.92,0.9),
       "Proto": (0.1,0.1,0.1), "Raspberry": (0.15,0.5,0.25), "MDD10A": (0.6,0.15,0.15), "Grill_Frame": (0.95,0.95,0.93),
       "Grill_Mesh": (0.85,0.85,0.83), "Standoff": (0.8,0.62,0.25), "GX16-8P": (0.7,0.7,0.72), "Banana_red": (0.8,0.1,0.1), "Banana_black": (0.1,0.1,0.1)}
def color(n):
    for k, c in COL.items():
        if n.startswith(k): return c
    return (0.5,0.5,0.5)
def actor(shape, c, tol=0.2, opacity=1.0):
    vs, ts = shape.tessellate(tol, 0.4)
    pts = vtk.vtkPoints(); [pts.InsertNextPoint(v.x, v.y, v.z) for v in vs]
    cells = vtk.vtkCellArray()
    for t in ts:
        cells.InsertNextCell(3); [cells.InsertCellPoint(i) for i in t]
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35); n.Update()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*c); p.SetOpacity(opacity)
    p.SetAmbient(0.3); p.SetDiffuse(0.7); p.SetSpecular(0.1)
    return a
def render(names, fn, pos, focal, up=(0,0,1), size=(1400,950), zoom=1.0, skip=(), opac={}):
    ren = vtk.vtkRenderer(); ren.SetBackground(0.84,0.83,0.8)
    for n in names:
        if any(n.startswith(s) for s in skip): continue
        ren.AddActor(actor(load(f"out/brep/{n}.brep"), color(n), opacity=opac.get(n.split('_')[0]+'_'+n.split('_')[1] if '_' in n else n, 1.0)))
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    cam = ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*up)
    ren.ResetCamera(); cam.Zoom(zoom); win.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(win); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(fn); wr.SetInputConnection(w.GetOutputPort()); wr.Write(); print("wrote", fn)
names = [os.path.basename(f)[:-5] for f in sorted(glob.glob("out/brep/*.brep")) if not os.path.basename(f).startswith("_")]
render(names, "pv_iso_nogrill.png", (-250,-420,420), (175,126,30), skip=("Grill",))
render(names, "pv_iso_grill.png", (-250,-420,420), (175,126,30))
render(names, "pv_corner.png", (420,330,150), (335,235,55), zoom=3.0, skip=("Grill",))
