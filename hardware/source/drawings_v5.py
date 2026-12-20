"""Dimensioned drawing set for Pulse Box v5 + PULSE HAT v1 (multi-page PDF) and a 1:1 HAT check template."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch
from PIL import Image
import pulsebox_v5 as V
import hat as H

A4L = (11.69, 8.27)
INK, DIM, RED, GRN, BLU = "#1b1d22", "#2256a8", "#c0392b", "#1e7a4c", "#2256a8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})

def frame(fig, title, sheet, n):
    fig.patches.append(Rectangle((0.015, 0.02), 0.97, 0.96, transform=fig.transFigure, fill=False, lw=1.2, ec=INK))
    fig.text(0.03, 0.955, title, fontsize=14, weight="bold", color=INK)
    fig.text(0.97, 0.955, f"MORSE DYNAMICS  ·  Pulse Box v5 / PULSE HAT v1  ·  sheet {sheet}/{n}", ha="right", fontsize=8.5, color="#555")
    fig.text(0.97, 0.03, "All dimensions in mm.  Frame: X from the Uno's USB edge, Y from the Uno's power-header edge, Z up from the box bottom.",
             ha="right", fontsize=7, color="#666")

def dim(ax, p1, p2, text, off=0.0, horiz=None, fs=7, color=DIM, ext=True):
    """Linear dimension between p1 and p2, offset perpendicular by `off`."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    if horiz is None:
        horiz = abs(p2[0] - p1[0]) >= abs(p2[1] - p1[1])
    if horiz:
        y = max(p1[1], p2[1]) + off if off >= 0 else min(p1[1], p2[1]) + off
        a, b = (p1[0], y), (p2[0], y)
        if ext:
            for p in (p1, p2):
                ax.plot([p[0], p[0]], [p[1], y + np.sign(off or 1) * 0.8], lw=0.4, color=color)
        ax.annotate("", a, b, arrowprops=dict(arrowstyle="<|-|>", lw=0.6, color=color, shrinkA=0, shrinkB=0, mutation_scale=6))
        ax.text((a[0] + b[0]) / 2, y + (0.6 if off >= 0 else -0.6), text, ha="center", va="bottom" if off >= 0 else "top",
                fontsize=fs, color=color, bbox=dict(fc="white", ec="none", pad=0.3))
    else:
        x = max(p1[0], p2[0]) + off if off >= 0 else min(p1[0], p2[0]) + off
        a, b = (x, p1[1]), (x, p2[1])
        if ext:
            for p in (p1, p2):
                ax.plot([p[0], x + np.sign(off or 1) * 0.8], [p[1], p[1]], lw=0.4, color=color)
        ax.annotate("", a, b, arrowprops=dict(arrowstyle="<|-|>", lw=0.6, color=color, shrinkA=0, shrinkB=0, mutation_scale=6))
        ax.text(x + (0.6 if off >= 0 else -0.6), (a[1] + b[1]) / 2, text, ha="left" if off >= 0 else "right", va="center",
                rotation=90, fontsize=fs, color=color, bbox=dict(fc="white", ec="none", pad=0.3))

def rrect(ax, x0, y0, x1, y1, r, **kw):
    ax.add_patch(FancyBboxPatch((x0 + r, y0 + r), x1 - x0 - 2 * r, y1 - y0 - 2 * r, boxstyle=f"round,pad={r}", **kw))

def table(fig, rect, rows, col_w, fs=7.2, header=True):
    ax = fig.add_axes(rect); ax.axis("off")
    n = len(rows); h = 1.0 / n
    xs = np.concatenate([[0], np.cumsum(col_w)]) / sum(col_w)
    for i, row in enumerate(rows):
        y = 1 - (i + 1) * h
        if header and i == 0:
            ax.add_patch(Rectangle((0, y), 1, h, fc="#e9edf3", ec="none"))
        for j, cell in enumerate(row):
            ax.text(xs[j] + 0.006, y + h / 2, str(cell), va="center", fontsize=fs,
                    weight="bold" if (header and i == 0) else "normal", color=INK)
        ax.plot([0, 1], [y, y], lw=0.3, color="#bbb")
    return ax

# ------------------------------------------------------------------ sheet 1: overview
def sheet_overview(pdf, N):
    fig = plt.figure(figsize=A4L)
    frame(fig, "Overview, bill of materials and what was measured", 1, N)
    for i, (name, rect) in enumerate([("v5_hero", [0.03, 0.53, 0.46, 0.39]), ("v5_exploded", [0.52, 0.52, 0.45, 0.41])]):
        ax = fig.add_axes(rect); ax.axis("off")
        im = np.array(Image.open(f"out/{name}.png"))
        nz = np.where(im[..., :3].min(axis=2) < 245)
        im = im[max(nz[0].min() - 10, 0):nz[0].max() + 10, max(nz[1].min() - 10, 0):nz[1].max() + 10]
        ax.imshow(im)
    s = V.summary()
    fig.text(0.04, 0.495, f"Printed shell {s['outer'][0]:.1f} × {s['outer'][1]:.1f} × {s['outer'][2]:.1f} mm (+3 mm feet).  "
             f"v4.3 was 111.9 × 62.1 × 38.8 mm, so v5 is 11.5 mm lower and 4 mm shorter.", fontsize=8.5)
    bom = [["#", "Part", "Qty", "Notes"],
           ["1", "PULSE HAT v1 PCB (Gerbers supplied)", "1", "2-layer FR-4 1.6 mm, 1 oz, HASL, any colour; 57.5 × 53.34 mm"],
           ["2", "Male pin header 2.54 mm, 1 row, 2.5 mm plastic", "32 pins", "break into 1×8, 1×6, 1×10, 1×8 (a 40-pin strip)"],
           ["3", "Female header 2.54 mm 1×6, 8.5 mm tall", "1", "the standard 'Arduino-style' socket height"],
           ["4", "Printed tray + cover (PLA / PETG)", "1 set", "Pulse_Box_v5_A1mini.3mf: 0.2 mm layers, 3 walls, 15 % infill, no supports"],
           ["5", "M3 × 6 pan/button head screw", "8", "4 hold the Uno, 4 hold the AD8232 (self-tap into 2.9 mm printed holes)"],
           ["6", "M3 × 16 pan/button head screw", "4", "from underneath: tray -> cover pillars"],
           ["7", "Feet: 4 × Ø12.8 × 3 mm", "4", "printed pads (in the 3MF) with double-sided tape, or stick-on rubber bumpers Ø ≤ 13 mm"],
           ["-", "Already have: Elegoo Uno R3, SparkFun AD8232 with header soldered pins-up", "", "no changes to either board"]]
    table(fig, [0.04, 0.22, 0.92, 0.26], bom, [0.3, 3.2, 0.7, 5.6])
    meas = [["Input", "Value", "Source"],
            ["AD8232 pins, holes, jack position", "exact", "SparkFun AD8232_Heart_Rate_Monitor.brd"],
            ["Uno mounting holes", "(13.97, 2.54) (15.24, 50.80) (66.04, 7.62) (66.04, 35.56)", "Arduino reference; proven by your v4 print"],
            ["Uno shield headers", "0.1\" grid, 0.16\" D7-D8 offset", "Arduino reference design"],
            ["M  Uno socket height / N  ICSP tip height", "8.6 / 5.2", "your measurement"],
            ["I  AD header plastic / J  AD pin tip", "3.9 / 8.9", "your measurement"],
            ["K  jack nose top / L  jack nose Ø", "5.0 / 4.8  -> jack axis 2.6 above AD8232", "your measurement"]]
    table(fig, [0.04, 0.06, 0.92, 0.15], meas, [3.0, 4.2, 3.2], fs=7)
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ sheet 2: HAT fabrication drawing
def sheet_hat(pdf, N):
    fig = plt.figure(figsize=A4L)
    frame(fig, "PULSE HAT v1: fabrication and hole-position drawing (top view)", 2, N)
    ax = fig.add_axes([0.04, 0.08, 0.60, 0.84]); ax.set_aspect("equal"); ax.axis("off")
    ol = np.array(H.OUTLINE + [H.OUTLINE[0]])
    ax.add_patch(Polygon(ol, fc="#dfeee4", ec=INK, lw=1.0))
    ax.add_patch(Rectangle((0, 0), 68.58, 53.34, fill=False, ec="#999", lw=0.6, ls="--"))
    ax.text(19.8, 55.0, "dashed = Uno R3 outline below", fontsize=6, color="#888", va="top")
    for net, lyr, pts in H.ROUTES:
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], color=RED if lyr == "top" else BLU, lw=1.0, alpha=0.7, solid_capstyle="round")
    for p in H.all_pads():
        c = "#b8862b"
        if p["square"]:
            ax.add_patch(Rectangle((p["x"] - 0.85, p["y"] - 0.85), 1.7, 1.7, fc=c, ec="none"))
        else:
            ax.add_patch(Circle((p["x"], p["y"]), 0.85, fc=c, ec="none"))
        ax.add_patch(Circle((p["x"], p["y"]), 0.5, fc="white", ec="none"))
    for n in ("SCL", "D8", "D7", "D0"):
        x, y = H.UNO_PINS[n]; ax.text(x, y - 1.6, n, ha="center", va="top", fontsize=5.5)
    for n in ("NC", "3V3", "VIN", "A0", "A5"):
        x, y = H.UNO_PINS[n]; ax.text(x, y + 1.5, n, ha="center", va="bottom", fontsize=5.5)
    for n, (x, y) in H.AD_PINS.items():
        ax.text(x + 1.3, y, n, va="center", fontsize=5.5)
    ax.plot([0], [0], "k+", ms=10); ax.text(0.5, -0.8, "origin (0,0)", fontsize=6, va="top")
    # dimensions
    dim(ax, (0, 0), (H.HX0, 0), "19.00", off=-4)
    dim(ax, (H.HX0, 0), (H.TX1, 0), "57.50", off=-7)
    dim(ax, (0, 0), (68.58, 0), "68.58 (Uno)", off=-10)
    dim(ax, (H.HX0, 0), (H.HX0, 53.34), "53.34", off=-4, horiz=False)
    dim(ax, (H.TX1, H.TY0), (H.TX1, H.TY1), "20.30", off=3, horiz=False)
    dim(ax, (H.TX1, 0), (H.TX1, H.TY0), "16.50", off=3, horiz=False)
    dim(ax, (27.94, 2.54), (45.72, 2.54), "7 × 2.54 = 17.78", off=4.5, fs=6)
    dim(ax, (45.72, 2.54), (50.80, 2.54), "5.08", off=7.5, fs=6)
    dim(ax, (21.336, 50.8), (44.196, 50.8), "9 × 2.54 = 22.86", off=-4.5, fs=6)
    dim(ax, (44.196, 50.8), (48.26, 50.8), "4.064", off=-7.5, fs=6)
    dim(ax, (48.26, 50.8), (66.04, 50.8), "7 × 2.54 = 17.78", off=-4.5, fs=6)
    dim(ax, (H.HX0, 50.8), (H.HX0, 2.54), "48.26 row to row", off=-9, horiz=False, fs=6)
    dim(ax, (71.35, 20.32), (71.35, 33.02), "5 × 2.54", off=4.2, horiz=False, fs=6)
    ax.set_xlim(8, 84); ax.set_ylim(-14, 58)
    ax.text(10, -13, "Red = top copper, blue = bottom copper.  Square pad = pin 1 of each header.", fontsize=6.5, color="#444")
    rows = [["Feature", "Position (X, Y)", "Holes / size"],
            ["Power NC..VIN", "27.94 + n·2.54, 2.54", "8 × Ø1.0 / pad Ø1.7"],
            ["Analog A0..A5", "50.80 + n·2.54, 2.54", "6 × Ø1.0 / Ø1.7"],
            ["Digital D8..SCL", "44.196 − n·2.54, 50.80", "10 × Ø1.0 / Ø1.7"],
            ["Digital D0..D7", "66.04 − n·2.54, 50.80", "8 × Ø1.0 / Ø1.7"],
            ["AD8232 GND..SDN", "71.35, 33.02 − n·2.54", "6 × Ø1.0 / Ø1.7"],
            ["Outline", "X 19.00..76.50, Y 0..53.34", "R1.5, tab Y 16.5..36.8"],
            ["Tracks", "OUT/LO± 0.40, 3V3 0.50", "GND 0.80"],
            ["Clearance (checked)", "0.84 Cu-Cu", "1.50 Cu-edge"],
            ["Board", "FR-4 1.6 mm, 1 oz", "HASL, any colour"]]
    table(fig, [0.655, 0.47, 0.33, 0.43], rows, [2.2, 3.4, 2.4], fs=6.4)
    nets = [["Net", "AD8232 pin", "Uno pin", "Layer"],
            ["GND", "GND", "GND (digital row)", "top"],
            ["3V3", "3.3v", "3.3V", "top"],
            ["OUT", "OUTPUT", "A0", "top"],
            ["LO+", "LO+", "D11", "bottom"],
            ["LO−", "LO−", "D10", "bottom"],
            ["SDN", "SDN", "(not connected: pad only)", "-"]]
    table(fig, [0.655, 0.24, 0.33, 0.20], nets, [1.0, 1.4, 2.4, 1.0], fs=6.8)
    fig.text(0.655, 0.20, "Sketch update: LO+ now D11, LO− D10 (emg_button.ino already changed).\n"
             "Order: upload PulseHAT_v1_gerbers.zip, 2 layers, 1.6 mm,\nqty 5 (minimum). Everything else default.", fontsize=7.2, va="top")
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ sheet 3: enclosure plan + ends
def sheet_box(pdf, N):
    fig = plt.figure(figsize=A4L)
    frame(fig, "Printed enclosure: plan, bottom and end views", 3, N)
    ax = fig.add_axes([0.03, 0.40, 0.56, 0.52]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("TOP VIEW (cover transparent)", fontsize=8, loc="left")
    rrect(ax, V.X_L, V.Y_B, V.X_R, V.Y_T, V.R_OUT, fc="#f1f1f1", ec=INK, lw=1.0)
    rrect(ax, V.XI_L, V.YI_B, V.XI_R, V.YI_T, V.R_IN, fc="white", ec="#777", lw=0.5)
    ax.add_patch(Rectangle((0, 0), 68.58, 53.34, fc="#d6ecec", ec="#2a7f86", lw=0.6))
    ax.add_patch(Rectangle((70.08, 8.89), 27.94, 35.56, fc="#f3d2d2", ec="#a33", lw=0.6))
    ax.add_patch(Polygon(np.array(H.OUTLINE), fc="none", ec=GRN, lw=0.8, ls="--"))
    for cx, cy in V.UNO_HOLES:
        ax.add_patch(Circle((cx, cy), V.POST_R, fc="#bbb", ec=INK, lw=0.4)); ax.add_patch(Circle((cx, cy), V.PILOT_R, fc="white", ec=INK, lw=0.4))
    for cx, cy in H.AD_HOLES:
        ax.add_patch(Circle((cx, cy), V.AD_POST_R, fc="#bbb", ec=INK, lw=0.4)); ax.add_patch(Circle((cx, cy), V.PILOT_R, fc="white", ec=INK, lw=0.4))
    for cx, cy in V.PILLARS:
        ax.add_patch(Circle((cx, cy), V.PIL_R, fc="#888", ec=INK, lw=0.4)); ax.add_patch(Circle((cx, cy), V.PILOT_R, fc="white", ec=INK, lw=0.4))
    for bx, by in V.BUMPERS:
        ax.add_patch(Circle((bx, by), 2.5, fc="none", ec="#555", lw=0.5, ls=":"))
    ax.add_patch(Rectangle((V.X_L - 0.3, V.USB_Y - 6.6), 2.5, 13.2, fc="#555"))
    ax.add_patch(Rectangle((V.X_R - 2.5, V.JACK_Y - 3.0), 2.8, 6.0, fc="#555"))
    ax.text(34, 26.7, "Uno R3", ha="center", color="#2a7f86", fontsize=7)
    ax.text(84, 20, "AD8232", ha="center", color="#a33", fontsize=7)
    ax.text(45, 47.5, "HAT outline (dashed)", ha="center", color=GRN, fontsize=6)
    dim(ax, (V.X_L, V.Y_T), (V.X_R, V.Y_T), f"{V.OX:.2f}", off=5)
    dim(ax, (V.X_R, V.Y_B), (V.X_R, V.Y_T), f"{V.OY:.2f}", off=4, horiz=False)
    dim(ax, (V.X_L, V.Y_B), (0, V.Y_B), "6.80", off=-3)
    dim(ax, (0, V.Y_B), (68.58, V.Y_B), "68.58", off=-3)
    dim(ax, (68.58, V.Y_B), (70.08, V.Y_B), "1.50", off=-6.5, fs=6)
    dim(ax, (70.08, V.Y_B), (98.02, V.Y_B), "27.94", off=-3)
    dim(ax, (V.X_L, V.Y_B), (V.X_L, 0), "3.70", off=-3, horiz=False, fs=6)
    dim(ax, (V.X_L, 0), (V.X_L, V.USB_Y), "USB centre 38.00", off=-7, horiz=False, fs=6)
    dim(ax, (V.X_R, 0), (V.X_R, V.JACK_Y), "jack centre 33.91", off=10, horiz=False, fs=6)
    ax.set_xlim(V.X_L - 14, V.X_R + 16); ax.set_ylim(V.Y_B - 14, V.Y_T + 12)
    # hole table
    rows = [["Hole", "X", "Y", "Detail"]]
    for (cx, cy) in V.UNO_HOLES:
        rows.append(["Uno post", f"{cx:.2f}", f"{cy:.2f}", "Ø6.4 post, top Z 8.0, Ø2.9 × 6 deep"])
    for (cx, cy) in H.AD_HOLES:
        rows.append(["AD8232 post", f"{cx:.2f}", f"{cy:.2f}", "Ø5.5 post, top Z 6.1, Ø2.9 × 4.6 deep"])
    for (cx, cy) in V.PILLARS:
        rows.append(["Corner pillar", f"{cx:.2f}", f"{cy:.2f}", "Ø5.6; tray Ø3.4 thru, cover Ø2.9 × 9"])
    for (fx, fy) in V.FOOT_SPOTS:
        rows.append(["Foot recess", f"{fx:.2f}", f"{fy:.2f}", "Ø13.4 × 0.4 deep, underside"])
    table(fig, [0.61, 0.33, 0.37, 0.59], rows, [1.6, 0.9, 0.9, 3.6], fs=6.5)
    # end views
    for k, (title, rect, end) in enumerate([("USB END (from −X)", [0.04, 0.06, 0.27, 0.30], "usb"),
                                              ("SENSOR END (from +X)", [0.33, 0.06, 0.27, 0.30], "jack")]):
        a = fig.add_axes(rect); a.set_aspect("equal"); a.axis("off"); a.set_title(title, fontsize=8, loc="left")
        s = (lambda y: y) if end == "jack" else (lambda y: V.Y_T - (y - V.Y_B))
        a.add_patch(FancyBboxPatch((V.Y_B, 0.0), V.OY, V.TOP, boxstyle="round,pad=0,rounding_size=1.0", fc="#f1f1f1", ec=INK, lw=1.0))
        a.plot([V.Y_B, V.Y_T], [V.SPLIT, V.SPLIT], color="#777", lw=0.6, ls="--")
        a.text(V.Y_T + 1, V.SPLIT, f"split Z {V.SPLIT:.2f}", fontsize=6, va="center")
        if end == "usb":
            yc = s(V.USB_Y)
            a.add_patch(Rectangle((yc - 6.6, V.USB_Z0), 13.2, V.USB_Z1 - V.USB_Z0, fc="white", ec=INK, lw=0.7))
            dim(a, (yc - 6.6, V.USB_Z1), (yc + 6.6, V.USB_Z1), "13.20", off=2.5, fs=6)
            dim(a, (yc + 6.6, V.USB_Z0), (yc + 6.6, V.USB_Z1), f"{V.USB_Z1 - V.USB_Z0:.1f}", off=2, horiz=False, fs=6)
            dim(a, (V.Y_B, 0), (V.Y_B, V.USB_Z0), f"{V.USB_Z0:.1f}", off=-2, horiz=False, fs=6)
            dim(a, (V.Y_T, 0), (yc, 0), f"{V.Y_T - yc:.2f}", off=-3, fs=6)
        else:
            a.add_patch(Circle((V.JACK_Y, V.JACK_Z), V.JACK_CB_R, fc="#e2e2e2", ec=INK, lw=0.5))
            a.add_patch(Circle((V.JACK_Y, V.JACK_Z), V.JACK_HOLE_R, fc="white", ec=INK, lw=0.7))
            a.add_patch(Circle((V.JACK_Y, V.JACK_Z), V.JACK_L / 2, fc="#333", ec="none"))
            dim(a, (V.Y_B, 0), (V.JACK_Y, 0), f"{V.JACK_Y - V.Y_B:.2f}", off=-3, fs=6)
            dim(a, (V.Y_B, 0), (V.Y_B, V.JACK_Z), f"{V.JACK_Z:.2f}", off=-2, horiz=False, fs=6)
            a.text(V.JACK_Y + 6, V.JACK_Z + 6.5, "Ø6.0 thru\nØ10.5 × 1.0 bezel\nnose Ø4.8 sits 0.6 in", fontsize=5.8)
        dim(a, (V.Y_B, V.TOP), (V.Y_T, V.TOP), f"{V.OY:.2f}", off=2.5, fs=6)
        dim(a, (V.Y_T, 0), (V.Y_T, V.TOP), f"{V.TOP:.2f}", off=4.5, horiz=False, fs=6)
        a.set_xlim(V.Y_B - 7, V.Y_T + 13); a.set_ylim(-7, V.TOP + 7)
    fig.text(0.61, 0.28, "Walls 2.2, floor 2.0, top 2.0.  Outer corners R4.0, 1.0 edge chamfers,\n"
             "0.4 seam reveal.  Tongue 1.0 × 1.5 on the tray (long sides), 0.2 gap\n"
             "rebate in the cover.  USB face and jack nose 0.6 behind the outer skin.\n"
             "Barrel jack: hidden pocket (0.7 skin), as in v4.3.\n"
             "3 hold-down pads Ø5.0 stop 0.3 above the HAT (dotted circles).",
             fontsize=7, va="top")
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ sheet 4: stack-up
def sheet_stack(pdf, N):
    fig = plt.figure(figsize=A4L)
    frame(fig, "Vertical stack-up: section through the sensor jack (Y = 33.91)", 4, N)
    ax = fig.add_axes([0.02, 0.42, 0.96, 0.50]); ax.set_aspect("equal"); ax.axis("off")
    # shell
    ax.add_patch(Rectangle((V.X_L, 0), V.OX, V.TOP, fc="#e6e6e6", ec=INK, lw=0.8))
    ax.add_patch(Rectangle((V.XI_L, V.FLOOR), V.XI_R - V.XI_L, V.CEIL - V.FLOOR, fc="white", ec="#777", lw=0.5))
    ax.plot([V.X_L, V.X_R], [V.SPLIT, V.SPLIT], "--", color="#777", lw=0.6)
    for x0, x1, z0, z1, c, lab in [(0, 68.58, V.UNO_BOT, V.UNO_TOP, "#2a7f86", "Uno PCB"),
                                   (-V.USB_OVH, 10, V.UNO_TOP, V.UNO_TOP + V.USB_H, "#aaa", "USB-B"),
                                   (26.6, 64.8, V.UNO_TOP, V.UNO_TOP + V.UNO_SOCKET_H, "#333", "Uno sockets"),
                                   (26.6, 64.8, V.HAT_BOT - V.MALE_PLASTIC, V.HAT_BOT, "#555", "male hdr"),
                                   (H.HX0, H.TX1, V.HAT_BOT, V.HAT_TOP, GRN, "HAT"),
                                   (70.08, 98.02, V.AD_BOT, V.AD_TOP, "#b33", "AD8232"),
                                   (70.08, 72.62, V.AD_TOP, V.AD_TOP + V.AD_HDR_PLASTIC, "#333", ""),
                                   (70.08, 72.62, V.HAT_BOT - V.FEMALE_H, V.HAT_BOT, "#444", "1×6 socket"),
                                   (84.5, 98.02, V.AD_TOP, V.AD_TOP + V.JACK_K, "#222", "jack")]:
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=c, ec="none", alpha=0.85))
        if lab:
            ax.text((x0 + x1) / 2, (z0 + z1) / 2, lab, ha="center", va="center", fontsize=5.5, color="white")
    ax.add_patch(Circle((98.02 + 1.1, V.JACK_Z), V.JACK_L / 2, fc="#222"))
    ax.plot([71.35, 71.35], [V.AD_TOP, V.AD_TOP + V.AD_PIN_TIP], color="#d4a93a", lw=1.2)
    for cx, _ in [(13.97, 0), (66.04, 0)]:
        ax.add_patch(Rectangle((cx - V.POST_R, V.FLOOR), 2 * V.POST_R, V.UNO_STANDOFF, fc="#bbb", ec=INK, lw=0.3))
    for cx in (72.62, 95.48):
        ax.add_patch(Rectangle((cx - V.AD_POST_R, V.FLOOR), 2 * V.AD_POST_R, V.AD_BOT - V.FLOOR, fc="#bbb", ec=INK, lw=0.3))
    levels = [("box bottom", 0.0), ("floor top", V.FLOOR), ("AD8232 bottom", V.AD_BOT), ("AD8232 top", V.AD_TOP),
              ("Uno bottom", V.UNO_BOT), ("Uno top", V.UNO_TOP), ("split = jack axis", V.SPLIT),
              ("HAT bottom", V.HAT_BOT), ("HAT top", V.HAT_TOP), ("ceiling", V.CEIL), ("top", V.TOP)]
    ys, last = [], -99
    for lab, z in levels:
        yl = max(z, last + 2.1); ys.append(yl); last = yl
    shift = max(0, ys[-1] - (V.TOP + 1))
    for (lab, z), yl in zip(levels, ys):
        yl -= shift * (yl - ys[0]) / max(ys[-1] - ys[0], 1)
        ax.plot([V.X_R, V.X_R + 5, V.X_R + 8], [z, z, yl], color=DIM, lw=0.3)
        ax.text(V.X_R + 8.5, yl, f"{lab}  Z {z:.2f}", fontsize=6.2, va="center", color=DIM)
    ax.set_xlim(V.X_L - 3, V.X_R + 40); ax.set_ylim(-4, V.TOP + 4)
    rows = [["Gap", "Value", "Why"],
            ["Uno top -> HAT bottom", f"{V.HAT_BOT - V.UNO_TOP:.1f}", "socket 8.6 (M) + male plastic 2.5"],
            ["HAT bottom -> AD8232 top", f"{V.AD_GAP:.1f}", "1×6 socket 8.5 + AD header 3.9 (I) + 0.6"],
            ["AD pins engaged in socket", f"{V.SOCKET_ENGAGE:.1f}", "J 8.9 − (13.0 − 8.5); ≥ 3 is plenty"],
            ["socket bottom -> AD header plastic", f"{V.SOCKET_TO_PLASTIC:.1f}", "never bottoms out even at ±0.5 print error"],
            ["ICSP tips -> HAT", f"{V.HAT_BOT - V.UNO_TOP - 5.2:.1f}", "N = 5.2, so no cut-out needed"],
            ["USB-B top -> HAT", "outside", "HAT starts at X 19.0, jack ends ≈ X 10"],
            ["HAT top -> ceiling", f"{V.HAT_TOP_CLEAR:.1f}", "pin stubs + solder ≈ 2.0"],
            ["jack axis above AD8232", f"{V.JACK_K - V.JACK_L / 2:.1f}", "K 5.0 − L/2 2.4"],
            ["AD8232 bottom -> floor", f"{V.AD_BOT - V.FLOOR:.1f}", "header tails + jack pegs"],
            ["Uno bottom -> floor", f"{V.UNO_STANDOFF:.1f}", "through-hole leads"]]
    table(fig, [0.03, 0.06, 0.55, 0.34], rows, [3.0, 0.7, 4.3], fs=6.6)
    try:
        im = np.array(Image.open("out/v5_section.png"))
        nz = np.where(im[..., :3].min(axis=2) < 245)
        im = im[max(nz[0].min() - 5, 0):nz[0].max() + 5, max(nz[1].min() - 5, 0):nz[1].max() + 5]
        a = fig.add_axes([0.61, 0.08, 0.37, 0.30]); a.imshow(im); a.axis("off"); a.set_title("rendered section", fontsize=7, loc="left")
    except Exception:
        pass
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ sheet 5: assembly + verification
def sheet_assembly(pdf, N, checks):
    fig = plt.figure(figsize=A4L)
    frame(fig, "Assembly order and verification", 5, N)
    steps = [["#", "Step"],
             ["0", "Before ordering: print the 1:1 template at 100 %, lay it on your Uno, check every hole sits over a socket."],
             ["1", "HAT: male headers from the BOTTOM (plastic under the board, long pins down), solder on top.  Tip: plug them into"],
             ["", "      the Uno first, lay the HAT on, then solder, so they come out perfectly straight."],
             ["2", "HAT: 1×6 female socket on the BOTTOM at the AD8232 pads (the silk says SOCKET THIS SIDE).  Solder on top."],
             ["3", "Tray: AD8232 onto its 4 posts, jack nose into the half-hole, 4 × M3×6.  Leave them one turn loose."],
             ["4", "Tray: Uno onto its 4 posts, USB into the notch, 4 × M3×6 (snug, don't crank: PLA threads strip)."],
             ["5", "Press the HAT straight down: pins into the Uno sockets and the socket onto the AD8232 pins together."],
             ["", "      Now tighten the 4 AD8232 screws."],
             ["6", "Drop the cover straight down (tongue into rebate).  Flip, 4 × M3×16 from underneath."],
             ["7", "Feet into the 4 recesses (tape or rubber bumpers).  Upload emg_button.ino (LO+ = D11, LO− = D10)."]]
    table(fig, [0.03, 0.52, 0.60, 0.40], steps, [0.3, 9.5], fs=7, header=True)
    table(fig, [0.03, 0.06, 0.60, 0.43], checks, [4.6, 0.8, 5.4], fs=6.3)
    try:
        im = np.array(Image.open("out/v5_inside.png"))
        nz = np.where(im[..., :3].min(axis=2) < 245)
        im = im[max(nz[0].min() - 5, 0):nz[0].max() + 5, max(nz[1].min() - 5, 0):nz[1].max() + 5]
        a = fig.add_axes([0.65, 0.50, 0.33, 0.42]); a.imshow(im); a.axis("off"); a.set_title("step 5 done (cover off)", fontsize=7, loc="left")
        im = np.array(Image.open("out/v5_jack.png"))
        nz = np.where(im[..., :3].min(axis=2) < 245)
        im = im[max(nz[0].min() - 5, 0):nz[0].max() + 5, max(nz[1].min() - 5, 0):nz[1].max() + 5]
        a = fig.add_axes([0.65, 0.08, 0.33, 0.38]); a.imshow(im); a.axis("off"); a.set_title("sensor end", fontsize=7, loc="left")
    except Exception:
        pass
    pdf.savefig(fig); plt.close(fig)

# ------------------------------------------------------------------ 1:1 template (A4 portrait)
def template(path):
    W, Hh = 210.0, 297.0
    fig = plt.figure(figsize=(W / 25.4, Hh / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, Hh); ax.axis("off")
    ox, oy = 30.0, 150.0          # page position of the Uno origin
    T = lambda x, y: (x + ox, y + oy)
    ax.add_patch(Rectangle(T(0, 0), 68.58, 53.34, fill=False, ec="#888", lw=0.5, ls="--"))
    ax.add_patch(Polygon([T(*p) for p in H.OUTLINE], fill=False, ec="k", lw=0.6))
    for p in H.all_pads():
        ax.add_patch(Circle(T(p["x"], p["y"]), 0.85, fill=False, ec="k", lw=0.4))
        ax.add_patch(Circle(T(p["x"], p["y"]), 0.2, fc="k"))
    for cx, cy in V.UNO_HOLES:
        ax.add_patch(Circle(T(cx, cy), 1.6, fill=False, ec="#c00", lw=0.5))
    ax.add_patch(Rectangle(T(70.08, 8.89), 27.94, 35.56, fill=False, ec="#c00", lw=0.5, ls=":"))
    for cx, cy in H.AD_HOLES:
        ax.add_patch(Circle(T(cx, cy), 1.65, fill=False, ec="#c00", lw=0.5))
    ax.add_patch(Rectangle((20, 40), 100, 10, fill=False, ec="k", lw=0.6))
    for i in range(11):
        ax.plot([20 + 10 * i, 20 + 10 * i], [50, 53 if i % 5 else 55], color="k", lw=0.4)
    ax.text(20, 56.5, "100 mm check bar: measure it. If it isn't exactly 100 mm, reprint at 100 % / 'actual size'.", fontsize=7)
    ax.text(15, 280, "PULSE HAT v1: 1:1 check template (A4, print at 100 %)", fontsize=12, weight="bold")
    ax.text(15, 272, "1. Cut along the solid HAT outline.   2. Lay it on the Uno, USB end to the left, dashed box = Uno edges.\n"
                     "3. Every small dot must sit over a socket hole.  Red circles = Uno / AD8232 mounting holes.\n"
                     "4. Dotted red box = where the AD8232 sits next to the Uno (jack pointing right).", fontsize=8, va="top")
    ax.text(ox, oy - 6, "USB / DC end", fontsize=7)
    fig.savefig(path); plt.close(fig)

def build(checks):
    N = 5
    with PdfPages("out/Pulse_Box_v5_drawings.pdf") as pdf:
        sheet_overview(pdf, N); sheet_hat(pdf, N); sheet_box(pdf, N); sheet_stack(pdf, N); sheet_assembly(pdf, N, checks)
    template("out/PULSE_HAT_1to1_template_A4.pdf")

if __name__ == "__main__":
    build([["Check", "Result", "Note"], ["(run verify_v5.py)", "", ""]])
