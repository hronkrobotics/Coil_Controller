"""Base plate drilling drawing: A3 1:1 PDF template + hole table, DXF, and a README PNG."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, PathPatch
from matplotlib.path import Path
from matplotlib import font_manager
import ezdxf

OUT_CAD, OUT_IMG = "out/cad", "out/images"
os.makedirs(OUT_CAD, exist_ok=True); os.makedirs(OUT_IMG, exist_ok=True)
for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 9})

REP = json.load(open("out/build_report.json"))
W, H, R = 350.0, 250.0, 8.0
Y0 = 1.0                                              # CAD y of the plate's lower edge

GROUPS = [  # key, label, colour, matcher on the 'for' field
    ("A", "Grill standoff, M3 x 70", "#c8901e", "grill standoff"),
    ("B", "GX16 bracket, M3 (B4: pillar insert)", "#2f6fb0", "GX16 bracket"),
    ("C", "MDD10A end bracket, M3", "#b0302f", "rack end bracket"),
    ("D", "Proto-Full standoff, M3 x 5", "#3a3a3a", "Proto-Full standoff"),
    ("E", "Raspberry Pi standoff, M2.5 x 5", "#2c8a4a", "Raspberry Pi standoff"),
]
holes = []
for key, label, col, match in GROUPS:
    hs = [h for h in REP["plate_holes"] if h[4].startswith(match)]
    hs.sort(key=lambda h: (round(h[2]), round(h[3])))
    for i, (thr, d, x, y, what) in enumerate(hs, 1):
        holes.append(dict(id=f"{key}{i}", thread=thr, d=d, x=round(x, 2), y=round(y - Y0, 2), group=key, col=col, what=what))
assert len(holes) == len(REP["plate_holes"]) == 27
json.dump(holes, open(f"{OUT_CAD}/plate_holes.json", "w"), indent=1)

FOOT = [  # part footprints for context (plate coordinates)
    ("Proto-Full", 25.78, 25.93 - Y0, 84.18, 226.63 - Y0),
    ("Raspberry Pi 5", 260.35, 19.73 - Y0, 349.39, 76.92 - Y0),
    ("MDD10A stack", 132.75, 13.0 - Y0, 217.25, 239.0 - Y0),
    ("GX16 bracket", 320.0, 81.0 - Y0, 350.0, 251.0 - Y0),
]


def outline_path():
    t = np.linspace(0, np.pi / 2, 16)
    pts = []
    for cx, cy, a0 in ((W - R, R, -np.pi / 2), (W - R, H - R, 0), (R, H - R, np.pi / 2), (R, R, np.pi)):
        pts += [(cx + R * np.cos(a0 + a), cy + R * np.sin(a0 + a)) for a in t]
    pts.append(pts[0])
    return Path(pts, [Path.MOVETO] + [Path.LINETO] * (len(pts) - 2) + [Path.CLOSEPOLY])


def draw_plate(ax, scale_text=True, labels=True, lw=0.6):
    ax.add_patch(PathPatch(outline_path(), fc="#f1f1ee", ec="#111111", lw=lw * 1.6))
    for name, x0, y0, x1, y1 in FOOT:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#b9b9b4", lw=lw, ls=(0, (4, 3))))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, name, ha="center", va="center", color="#9a9a95", fontsize=8,
                rotation=90 if (y1 - y0) > 2.2 * (x1 - x0) else 0)
    for h in holes:
        r = h["d"] / 2
        ax.add_patch(Circle((h["x"], h["y"]), r, fc="white", ec=h["col"], lw=lw * 1.5))
        ax.plot([h["x"] - r - 2, h["x"] + r + 2], [h["y"], h["y"]], color=h["col"], lw=lw * 0.6)
        ax.plot([h["x"], h["x"]], [h["y"] - r - 2, h["y"] + r + 2], color=h["col"], lw=lw * 0.6)
        if labels:
            dx = 4.2 if h["x"] < W - 20 else -4.2
            dy = 3.6 if h["y"] < H - 12 else -5.5
            ha = "left" if dx > 0 else "right"
            if h["id"] in ("B1", "B2"):
                dx, ha = -4.2, "right"
            if h["id"] in ("B3", "B4"):
                dx, dy, ha = 0.0, (-9.0 if h["id"] == "B3" else -10.0), "center"
            ax.text(h["x"] + dx, h["y"] + dy, h["id"], ha=ha, va="bottom",
                    color=h["col"], fontsize=7.5, fontweight="bold")
    ax.set_aspect("equal"); ax.axis("off")


# ------------------------------------------------------------------ A3 1:1 PDF
A3 = (420 / 25.4, 297 / 25.4)
with PdfPages(f"{OUT_CAD}/Base_Plate_Drawing.pdf") as pdf:
    fig = plt.figure(figsize=A3)
    ax = fig.add_axes([10 / 420, 17 / 297, 400 / 420, 270 / 297])
    ax.set_xlim(-25, 375); ax.set_ylim(-10, 260)
    draw_plate(ax)
    # origin and overall dims
    ax.annotate("", xy=(0, -6), xytext=(W, -6), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(W / 2, -8.5, "350", ha="center", va="top", fontsize=8)
    ax.annotate("", xy=(-6, 0), xytext=(-6, H), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(-8.5, H / 2, "250", ha="right", va="center", fontsize=8, rotation=90)
    ax.plot([0], [0], marker="o", ms=4, color="#111")
    ax.text(-1.5, -1.5, "0,0", fontsize=7, ha="right", va="top")
    # 100 mm scale check
    ax.plot([255, 355], [-6, -6], color="#111", lw=1.2)
    ax.text(305, -4.5, "100 mm at 100 % print scale", ha="center", va="bottom", fontsize=7)
    fig.text(10 / 420, 8 / 297, "Coil Controller, base plate: 350 x 250 x 5 mm aluminium, R8 corners. All 27 holes go through. "
             "X and Y in mm from the lower-left corner (the GX16 bracket sits on the right edge). Print on A3 at 100 % for a 1:1 "
             "drilling template; check the 100 mm bar first. Hole list on page 2.", fontsize=8, color="#333")
    pdf.savefig(fig); plt.close(fig)

    fig = plt.figure(figsize=A3)
    fig.text(0.05, 0.93, "Base plate holes (mm from the lower-left corner)", fontsize=14, fontweight="bold")
    cols = ["ID", "X", "Y", "Drill", "Fastener", "What it holds"]
    rows = [[h["id"], f"{h['x']:.2f}", f"{h['y']:.2f}", f"Ø{h['d']:.1f}", h["thread"], h["what"]] for h in holes]
    tb = fig.add_axes([0.05, 0.08, 0.9, 0.82]); tb.axis("off")
    t = tb.table(cellText=rows, colLabels=cols, loc="upper left", colLoc="left", cellLoc="left",
                 colWidths=[0.07, 0.1, 0.1, 0.1, 0.12, 0.51])
    t.auto_set_font_size(False); t.set_fontsize(9); t.scale(1, 1.25)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#dddddd")
        if r == 0:
            cell.set_text_props(fontweight="bold"); cell.set_facecolor("#f1f1ee")
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ README PNG
fig = plt.figure(figsize=(15.2, 6.6), dpi=150)
ax = fig.add_axes([0.01, 0.04, 0.58, 0.92])
ax.set_xlim(-12, 362); ax.set_ylim(-14, 262)
draw_plate(ax, lw=0.8)
ax.text(W / 2, -10, "350 mm", ha="center", va="center", fontsize=9, color="#444")
ax.text(-9, H / 2, "250 mm", ha="center", va="center", fontsize=9, color="#444", rotation=90)
ax.plot([0], [0], marker="o", ms=4, color="#111"); ax.text(-2, -3, "0,0", fontsize=8, ha="right", va="top")
tx = fig.add_axes([0.605, 0.04, 0.39, 0.92]); tx.axis("off")
yy = 0.98
tx.text(0, yy, "Plate holes (5 mm aluminium, all through)", fontsize=12, fontweight="bold", va="top"); yy -= 0.07
for key, label, col, match in GROUPS:
    hs = [h for h in holes if h["group"] == key]
    tx.text(0, yy, f"{key}1-{key}{len(hs)}", color=col, fontweight="bold", fontsize=10, va="top")
    tx.text(0.2, yy, f"{label}  ·  Ø{hs[0]['d']:.1f}", fontsize=10, va="top"); yy -= 0.05
    ents = [f"{h['id']} ({h['x']:g}, {h['y']:g})" for h in hs]
    for k in range(0, len(ents), 3):
        tx.text(0.2, yy, "   ".join(e.ljust(17) for e in ents[k:k + 3]).rstrip(), fontsize=8.4, color="#444", va="top",
                family="DejaVu Sans Mono"); yy -= 0.036
    yy -= 0.025
tx.text(0, yy - 0.01, "X, Y in mm from the lower-left corner.\nFull list and a 1:1 A3 template: cad/Base_Plate_Drawing.pdf",
        fontsize=8.6, color="#555", va="top")
fig.savefig(f"{OUT_IMG}/plate-holes.png", facecolor="white"); plt.close(fig)

# ------------------------------------------------------------------ DXF (1:1 mm)
doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.MM
msp = doc.modelspace()
doc.layers.add("OUTLINE", color=7); doc.layers.add("HOLES_M3", color=1); doc.layers.add("HOLES_M2.5", color=3)
msp.add_line((R, 0), (W - R, 0), dxfattribs={"layer": "OUTLINE"})
msp.add_line((W, R), (W, H - R), dxfattribs={"layer": "OUTLINE"})
msp.add_line((W - R, H), (R, H), dxfattribs={"layer": "OUTLINE"})
msp.add_line((0, H - R), (0, R), dxfattribs={"layer": "OUTLINE"})
for cx, cy, a0 in ((W - R, R, 270), (W - R, H - R, 0), (R, H - R, 90), (R, R, 180)):
    msp.add_arc((cx, cy), R, a0, a0 + 90, dxfattribs={"layer": "OUTLINE"})
for h in holes:
    msp.add_circle((h["x"], h["y"]), h["d"] / 2, dxfattribs={"layer": "HOLES_M2.5" if h["thread"] == "M2.5" else "HOLES_M3"})
doc.saveas(f"{OUT_CAD}/Base_Plate.dxf")
print("holes", len(holes), "->", f"{OUT_CAD}/Base_Plate_Drawing.pdf", f"{OUT_CAD}/Base_Plate.dxf", f"{OUT_IMG}/plate-holes.png")
for h in holes:
    print(h["id"], h["x"], h["y"], h["d"], h["what"])
