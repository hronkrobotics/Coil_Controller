"""System architecture / wiring diagram for the Coil Controller, drawn from the Nov 26 2026 sketch."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
from matplotlib import font_manager

for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 10, "svg.fonttype": "none"})
os.makedirs("out/images", exist_ok=True)

INK, MUTED, LINE = "#16161a", "#62656b", "#2b2d31"
C_PC, C_PI, C_BOARD, C_TEENSY = "#eef0f3", "#e3f1e6", "#f4f4f1", "#e6eef8"
C_DRV, C_SENS, C_PANEL, C_I2C = "#f8e6e4", "#fbf0dc", "#ecebf6", "#c8901e"
PWM, DIR, BUS, LEAD = "#2f6fb0", "#b0302f", "#6b6e75", "#8a2b28"
DASH = (0, (4, 3))

fig = plt.figure(figsize=(16, 10.4), dpi=150)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 104); ax.axis("off")


def box(x, y, w, h, fc, title=None, sub=None, ec=LINE, lw=1.1, r=1.2, tsize=11, ssize=8.6, tcol=INK, z=2, ty=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))
    cy = y + h / 2 if ty is None else ty
    if title:
        ax.text(x + w / 2, cy + (1.3 if sub else 0), title, ha="center", va="center", fontsize=tsize,
                fontweight="bold", color=tcol, zorder=z + 1)
    if sub:
        ax.text(x + w / 2, cy - 1.6, sub, ha="center", va="center", fontsize=ssize, color=MUTED, zorder=z + 1)


def line(pts, col=LINE, lw=1.4, ls="-", z=1):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round", zorder=z)


def text(x, y, s, col=MUTED, size=8.4, ha="center", va="center", **kw):
    ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=col, zorder=6, **kw)


# ------------------------------------------------------------------ title
ax.text(3, 100.6, "Coil Controller: system architecture and wiring", fontsize=17, fontweight="bold", color=INK, va="center")
ax.text(3, 97.6, "Drawn from the Nov 26 2026 sketch. Solid lines are connections the sketch names; dashed lines are links "
        "it draws without naming the interface.", fontsize=9.5, color=MUTED, va="center")

# ------------------------------------------------------------------ top row
box(3, 81, 21, 11, C_PC, "User's PC", "LabVIEW")
box(32, 80, 30, 13, C_PI, "Raspberry Pi 5", "Linux (Debian or Ubuntu, TBD)")
line([(24, 86.5), (32, 86.5)], ls=DASH)
# cameras group
gx, gy, gw, gh = 71, 80, 34, 13
box(gx, gy, gw, gh, "#fafafa", ec="#a3a6ab", lw=0.9)
text(gx + gw / 2, gy + gh - 2.0, "4 x camera", col=INK, size=9.5, fontweight="bold")
for i in range(4):
    box(gx + 1.6 + i * 8.0, gy + 1.6, 6.8, 6.4, C_PC, f"Cam {i + 1}", tsize=7.6, lw=0.8, r=0.7)
# fans group
fx, fy, fw, fh = 108, 80, 18, 13
box(fx, fy, fw, fh, "#fafafa", ec="#a3a6ab", lw=0.9)
text(fx + fw / 2, fy + fh - 2.0, "2 x fan", col=INK, size=9.5, fontweight="bold")
for i in range(2):
    box(fx + 1.6 + i * 7.6, fy + 1.6, 6.8, 6.4, C_PC, f"Fan {i + 1}", tsize=7.6, lw=0.8, r=0.7)
line([(62, 86.5), (71, 86.5)], ls=DASH)
line([(66, 86.5), (66, 95.2), (117, 95.2), (117, 93)], ls=DASH)
# front panel
px, py, pw, ph = 131, 79, 26, 14.5
box(px, py, pw, ph, C_PANEL, ec="#6e6a9a")
text(px + pw / 2, py + ph - 2.0, "Front panel (GX16 bracket)", col=INK, size=9.5, fontweight="bold")
for i in range(4):
    cx = px + 4.6 + (i % 2) * 6.2
    cy = py + 8.0 - (i // 2) * 4.7
    ax.add_patch(Circle((cx, cy), 2.0, fc="#ffffff", ec=LINE, lw=1.0, zorder=3))
    text(cx, cy, "8P", col=INK, size=6.4)
for k, (c, s) in enumerate((("#c0392b", "+"), ("#1c1c1c", "−"))):
    cy = py + 8.0 - k * 4.7
    ax.add_patch(Circle((px + 19.6, cy), 1.2, fc=c, ec=LINE, lw=0.8, zorder=3))
    text(px + 22.2, cy, s, col=INK, size=9)
text(px + pw / 2, py - 1.7, "4 x GX16-8P + banana; pin-out not in the sketch yet", size=7.2)

# ------------------------------------------------------------------ Proto-Full board
bx, by, bw, bh = 3, 26, 154, 46
box(bx, by, bw, bh, C_BOARD, ec="#8b8d92", lw=1.2, r=1.6, z=0)
ax.text(bx + bw - 1.5, by + bh - 2.3, "PTSolns Proto-Full v2.1", fontsize=11, fontweight="bold", color=INK, va="center", ha="right")
ax.text(bx + bw - 1.5, by + bh - 4.6, "solderable breadboard on 5 mm standoffs", fontsize=8.6, color=MUTED, va="center", ha="right")
box(7, 47, 21, 16, C_TEENSY, "Teensy 4.1", "600 MHz Cortex-M7", tsize=12)
line([(40, 80), (40, 68), (17.5, 68), (17.5, 63)], ls=DASH)
text(41, 69.8, "link type not in the sketch (usually USB)", size=8, ha="left")
# I2C: pins 18/19 -> level shifter -> I2C
box(7, 36.5, 21, 6.5, "#ffffff", "3.3 V to 5 V", "level shifter", tsize=9, ssize=7.8)
box(7, 29, 21, 5, "#ffffff", "I²C bus (5 V)", tsize=9)
for xx, pin, name in ((11.5, "18", "SDA"), (23.5, "19", "SCL")):
    line([(xx, 47), (xx, 43)], col=C_I2C, lw=1.7)
    line([(xx, 36.5), (xx, 34)], col=C_I2C, lw=1.7)
    text(xx - 1.3 if pin == "18" else xx + 1.3, 45.0, pin, col=C_I2C, size=8, fontweight="bold",
         ha="right" if pin == "18" else "left")
    text(xx + 1.0 if pin == "18" else xx - 1.0, 45.0, name, col=C_I2C, size=7.2, ha="left" if pin == "18" else "right")

# GPIO bus and the eight driver headers in one row
HX0, HW, HP, HY, HH = 36.0, 13.2, 15.2, 31.0, 16.5
BUS_Y = 52.0
line([(28, 55.0), (33, 55.0), (33, BUS_Y), (HX0 + 7 * HP + HW / 2, BUS_Y)], col=BUS, lw=2.6)
text(34.5, 56.6, "32 GPIO = 8 x (PWM1, PWM2, DIR1, DIR2)", col=BUS, size=8.2, ha="left")
pins = [("GND", INK), ("PWM2", PWM), ("PWM1", PWM), ("DIR2", DIR), ("DIR1", DIR), ("VCC", "#c0392b"), ("GND", INK)]
for k in range(8):
    x = HX0 + k * HP
    line([(x + HW / 2, BUS_Y), (x + HW / 2, HY + HH)], col=BUS, lw=1.6)
    ax.add_patch(FancyBboxPatch((x, HY), HW, HH, boxstyle="round,pad=0,rounding_size=0.8", fc="#ffffff", ec=LINE, lw=1.0, zorder=2))
    text(x + HW / 2, HY + HH - 1.7, f"Header #{k + 1}", col=INK, size=8.2, fontweight="bold")
    text(x + 2.1, HY + HH - 3.6, "probe", size=5.8)
    for i, (p, col) in enumerate(pins):
        py_ = HY + HH - 5.4 - i * 1.62
        power = i >= 5
        ax.add_patch(Circle((x + 2.1, py_), 0.42, fc=col if power else "#ffffff", ec=col if power else MUTED, lw=0.8, zorder=3))
        ax.add_patch(Circle((x + 4.2, py_), 0.42, fc=col if power else "#ffffff", ec=col, lw=0.9, zorder=3))
        ax.text(x + 5.4, py_, p, fontsize=7.0, color=col, va="center", zorder=3)

# ------------------------------------------------------------------ drivers, one under each header
DY, DH = 6.0, 12.0
for k in range(8):
    x = HX0 + k * HP
    line([(x + HW / 2, HY), (x + HW / 2, DY + DH)], col=LEAD, lw=1.6)
    box(x, DY, HW, DH, C_DRV, f"MDD10A #{k + 1}", "Cytron, 2 x 10 A", tsize=8.6, ssize=7.0)
text(HX0 + (7 * HP + HW) / 2, 2.4, "Header pins GND, PWM2, PWM1, DIR2, DIR1 go to the MDD10A control input (GND, PWM2, DIR2, PWM1, DIR1). "
     "VCC and GND rows are doubled on the header.", size=8.2)

# ------------------------------------------------------------------ hall sensors (2 x 2) on the I2C bus
TR = 16.5
line([(11.5, 29), (11.5, 26.8), (TR, 26.8)], col=C_I2C, lw=1.7)
line([(23.5, 29), (23.5, 26.8), (TR, 26.8)], col=C_I2C, lw=1.7)
line([(TR, 26.8), (TR, 6.8)], col=C_I2C, lw=2.4)
text(TR + 0.8, 25.0, "SDA / SCL", col=C_I2C, size=7.4, ha="left")
for i in range(4):
    left = i % 2 == 0
    x = 1.8 if left else 18.6
    y = 14.6 if i < 2 else 3.8
    box(x, y, 12.4, 8.8, C_SENS, f"Hall sensor {i + 1}", "SCL SDA VCC GND INT", tsize=8.0, ssize=6.0)
    line([(TR, y + 4.4), (x + 12.4 if left else x, y + 4.4)], col=C_I2C, lw=1.5)

fig.savefig("out/images/diagram-system.png", facecolor="white")
fig.savefig("out/images/diagram-system.svg", facecolor="white")
print("ok")
