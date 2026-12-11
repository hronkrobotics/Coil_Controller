"""Thermoforming figure for the coil grill, in the same style as CNC_Controller docs.md/images/diagram-thermoform.png."""
import sys
import cadquery as cq
import vtk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Patch
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont, ImageChops
_src = open('cnc_render.py').read().split('# ---------- geometry ----------')[0]
exec(_src)
import grill2 as G

T = THEMES["light"]
BG = tuple(round(c * 255) for c in T["bg"])


def render(items, fn, cam_pos, focal, size=(1600, 1100), zoom=1.0, angle=22):
    ren = vtk.vtkRenderer(); ren.SetBackground(*T["bg"])
    for it in items:
        for a in it:
            ren.AddActor(a)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    win.SetMultiSamples(8)
    cam = ren.GetActiveCamera(); cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(0, 0, 1)
    cam.SetViewAngle(angle); ren.ResetCamera(); cam.Zoom(zoom)
    light = vtk.vtkLight(); light.SetLightTypeToCameraLight(); light.SetPosition(0.3, 0.6, 1); ren.AddLight(light)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(fn); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()


B = "out/brep"
P = {n: load(f"parts2_{n}.brep") for n in ["frame", "mesh_flat", "mesh_formed", "tray_a", "tray_b", "clamp_a", "clamp_b", "tray", "clamp"]}

# ---------------- installed view
light_grey, mid_grey, dark = (0.90, 0.90, 0.89), (0.74, 0.75, 0.76), (0.18, 0.19, 0.21)
items = [actor(load(f"{B}/Base_Plate.brep"), (0.80, 0.81, 0.83), edge=(0.35, 0.35, 0.37))]
for n in ("GX16_Bracket", "Driver_End_Bracket_A", "Driver_End_Bracket_B"):
    items.append(actor(load(f"{B}/{n}.brep"), light_grey, edge=(0.3, 0.3, 0.32)))
import glob
for fn in glob.glob(f"{B}/Standoff_Grill_*.brep"):
    items.append(actor(load(fn), (0.80, 0.64, 0.33), edge=(0.35, 0.27, 0.1)))
for n in ["Proto-Full", "Raspberry_Pi_5"] + [f"MDD10A_{i}" for i in range(1, 9)]:
    items.append(actor(load(f"{B}/{n}.brep"), dark, edge=(0.05, 0.05, 0.05), tol=0.4))
for side in ("West", "East"):
    items.append(actor(load(f"{B}/Grill_Frame_{side}.brep"), T["frame3d"], edge=T["edge3d"]))
    items.append(actor(load(f"{B}/Grill_Mesh_{side}.brep"), T["mesh3d"], edge=T["edge3d"]))
render(items, "thermo_installed.png", (175 + 380, 126 - 470, 400), (175, 126, 35), zoom=1.25)

# ---------------- exploded mold stack (tile-local): tray 0..22, printed blank 38..42, clamp 62..82
up = lambda s, dz: s.translate(cq.Vector(0, 0, dz))
stack = [actor(P["tray_a"], TRAY, edge=(0.25, 0.14, 0.04)), actor(P["tray_b"], TRAY, edge=(0.25, 0.14, 0.04)),
         actor(up(P["frame"], 38), T["frame3d"], edge=T["edge3d"]), actor(up(P["mesh_flat"], 38), T["mesh3d"], edge=T["edge3d"]),
         actor(up(P["clamp_a"], 62), CLAMP, edge=(0.05, 0.15, 0.22)), actor(up(P["clamp_b"], 62), CLAMP, edge=(0.05, 0.15, 0.22))]
render(stack, "thermo_stack.png", (87 + 420, 125 - 560, 420), (87, 125, 40), zoom=1.3)

# ---------------- section in the forming position (tray floor z = 10), cut across the tile at y = 80
Y_CUT = 80.0
parts = [("Tray", P["tray"], "tray"), ("Clamp", up(P["clamp"], G.TRAY_FLOOR), "clamp"),
         ("Formed mesh", up(P["mesh_formed"], G.TRAY_FLOOR), "mesh"), ("Grill frame", up(P["frame"], G.TRAY_FLOOR), "frame")]
plane = cq.Face.makePlane(2000, 2000, basePnt=cq.Vector(0, Y_CUT, 0), dir=cq.Vector(0, 1, 0))
sections = {}
for name, s, key in parts:
    polys = []
    for f in s.intersect(plane).Faces():
        for w in [f.outerWire()] + f.innerWires():
            polys.append([(p.x, p.z) for p in w.sample(900)[0]])
    sections[name] = (polys, key)

for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
FONT = font_manager.findfont(font_manager.FontProperties(family="Inter"))
col = dict(tray="#ee8c2e", clamp="#3f8fbd", frame=T["frame2d"], mesh=T["mesh2d"])
plt.rcParams.update({"font.family": "Inter", "font.size": 15, "text.color": T["fg"], "axes.labelcolor": T["fg"],
                     "xtick.color": T["muted"], "ytick.color": T["muted"], "axes.edgecolor": T["grid"]})
fig = plt.figure(figsize=(20, 10.6), facecolor=T["bg_hex"])
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.25], width_ratios=[1.05, 1], hspace=0.38, wspace=0.12)
ax_full = fig.add_subplot(gs[0, :]); ax_det = fig.add_subplot(gs[1, 0]); ax_txt = fig.add_subplot(gs[1, 1])
for ax, xl in ((ax_full, (-20, 195)), (ax_det, (-16, 30))):
    ax.set_facecolor(T["bg_hex"])
    for name, (polys, key) in sections.items():
        for pts in polys:
            ax.add_patch(Polygon(pts, closed=True, fc=col[key], ec=T["poly_edge"], lw=0.7))
    ax.set_xlim(*xl); ax.set_ylim(-2, 33)
    ax.set_aspect("equal"); ax.grid(color=T["grid"], lw=0.8)
    for sp in ax.spines.values():
        sp.set_color(T["grid"])
    ax.set_xlabel("across the tile (mm)", fontsize=15); ax.set_ylabel("height (mm)", fontsize=15)
    ax.tick_params(labelsize=14)
ax_det.set_ylim(-1, 32)
ax_full.set_title("Forming position, section across one tile: clamp pressed onto the tray floor, the dome stretches the mesh 5.5 mm",
                  fontsize=18, color=T["fg"], pad=12)
ax_det.set_title("Edge detail (outer edge)", fontsize=18, color=T["fg"], pad=10)
ax_full.legend([Patch(fc=col[k], ec=T["poly_edge"]) for _, (_, k) in sections.items()], list(sections.keys()),
               loc="upper center", ncol=4, fontsize=14, frameon=False, bbox_to_anchor=(0.5, 1.0))
mk = dict(fontsize=14, fontweight="bold", ha="center", va="center", color=T["bg_hex"],
          bbox=dict(boxstyle="circle,pad=0.32", fc=T["fg"], ec=T["fg"], lw=1.0), zorder=10)
lead = dict(arrowstyle="-", color=T["fg"], lw=1.1, shrinkA=9, shrinkB=0)
marks = [("1", (-3.0, 25.0), (-0.2, 14.0)),      # counterbore around the frame
         ("2", (9.0, 27.5), (4.95, 22.0)),       # clamp window wall
         ("3", (-5.0, 31.0), (-10.6, 24.0)),     # clamp to pocket gap
         ("4", (-13.5, 27.5), (-12.6, 20.7)),    # tray lead-in chamfer
         ("5", (25.5, 25.0), (25.5, 15.45)),     # dome plateau
         ("6", (15.0, 25.0), (11.0, 14.2))]      # mesh ramp
for n, txt, tgt in marks:
    ax_det.annotate("", xy=tgt, xytext=txt, arrowprops=lead, zorder=9)
    ax_det.text(*txt, n, **mk)
ax_txt.axis("off"); ax_txt.set_facecolor(T["bg_hex"])
items = [("1", "Clamp counterbore: frame + 0.2 mm per side, 4.2 mm deep"),
         ("2", "Clamp window: frame opening + 1.0 mm per side"),
         ("3", "Clamp in tray pocket: 1.2 mm per side"),
         ("4", "Tray lead-in: 2.8 mm × 45° (10 mm floor, 12 mm pocket)"),
         ("5", "Dome: 5.5 mm rise, R17.5 edge roll"),
         ("6", "Mesh: 3.0 mm, printed flat, runs 2.5 mm into the 4.0 mm frame"),
         (None, "Pins: Ø2.6 mm through all three parts at the four corners"),
         (None, "Tile: 174.75 × 250 mm, two per box; mold halves join at y = 125")]
ax_txt.text(0.02, 0.97, "Key dimensions (same as the CNC box)", transform=ax_txt.transAxes, fontsize=19, fontweight="bold",
            color=T["fg"], va="top")
y = 0.85
for n, t in items:
    if n:
        ax_txt.text(0.045, y, n, transform=ax_txt.transAxes, **{**mk, "fontsize": 13})
    ax_txt.text(0.10, y, t, transform=ax_txt.transAxes, fontsize=15.5, color=T["fg"], va="center")
    y -= 0.097
ax_txt.text(0.02, y - 0.01, "From cad/Grill_Parts.step. Corner pads (R16.74 opening corners) carry the M3 holes\n"
            "for the standoffs; the formed mesh is computed at nominal 3 mm.",
            transform=ax_txt.transAxes, fontsize=12.5, color=T["muted"], va="top")
fig.savefig("thermo_section.png", dpi=100, facecolor=T["bg_hex"], bbox_inches="tight", pad_inches=0.25)
plt.close(fig)


def crop(im):
    bb = ImageChops.difference(im, Image.new("RGB", im.size, BG)).getbbox()
    pad = 24
    return im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.width), min(bb[3] + pad, im.height)))


a = crop(Image.open("thermo_installed.png").convert("RGB"))
b = crop(Image.open("thermo_stack.png").convert("RGB"))
c = Image.open("thermo_section.png").convert("RGB")
W, H = 2000, 640
a = a.resize((int(a.width * H / a.height), H), Image.LANCZOS)
b = b.resize((int(b.width * H / b.height), H), Image.LANCZOS)
gap = W - a.width - b.width
if gap < 40:
    s = (W - 40) / (a.width + b.width)
    a = a.resize((int(a.width * s), int(a.height * s)), Image.LANCZOS)
    b = b.resize((int(b.width * s), int(b.height * s)), Image.LANCZOS)
    gap = W - a.width - b.width
c = c.resize((W, int(c.height * W / c.width)), Image.LANCZOS)
top = 70
out = Image.new("RGB", (W, top + max(a.height, b.height) + 30 + c.height), BG)
out.paste(a, (gap // 3, top)); out.paste(b, (gap // 3 * 2 + a.width, top))
out.paste(c, (0, top + max(a.height, b.height) + 30))
d = ImageDraw.Draw(out)
f = ImageFont.truetype(FONT, 34)
d.text((gap // 3, 18), "Formed grill tiles on standoffs", fill=T["fg"], font=f)
d.text((gap // 3 * 2 + a.width, 18), "Mold stack: clamp / printed tile / tray", fill=T["fg"], font=f)
out = out.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
out.save("out/images/diagram-thermoform.png", optimize=True)
print("thermoform figure", out.size)
