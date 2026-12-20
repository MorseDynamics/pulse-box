"""
Morse Dynamics  PULSE HAT v1  --  Arduino Uno R3 shield that carries the SparkFun AD8232 connection.

Coordinates (mm), top view, same frame as the enclosure:
    X from the Uno's USB/DC-jack edge, Y from the Uno's power/analog-header edge.
Uno R3 header positions: Arduino reference design (0.1" grid, 0.16" offset between D7 and D8).
AD8232 geometry: SparkFun AD8232_Heart_Rate_Monitor.brd (JP3 pads, STANDOFF1-4, JP2 jack).

Writes RS-274X Gerbers + Excellon drill for any PCB fab (JLCPCB / PCBWay / OSH Park ...).
"""
import os, math, json, zipfile
import numpy as np

OUT = "out/gerbers"
os.makedirs(OUT, exist_ok=True)

# ---------------- Uno R3 shield pin map (x, y) ----------------
P = 2.54
UNO_POWER = {n: (27.94 + i * P, 2.54) for i, n in
             enumerate(["NC", "IOREF", "RESET", "3V3", "5V", "GND1", "GND2", "VIN"])}
UNO_ANALOG = {f"A{i}": (50.80 + i * P, 2.54) for i in range(6)}
UNO_DLOW = {f"D{i}": (66.04 - i * P, 50.80) for i in range(8)}                   # D0 .. D7
UNO_DHIGH = {n: (44.196 - i * P, 50.80) for i, n in
             enumerate(["D8", "D9", "D10", "D11", "D12", "D13", "GND3", "AREF", "SDA", "SCL"])}
UNO_PINS = {**UNO_POWER, **UNO_ANALOG, **UNO_DLOW, **UNO_DHIGH}
UNO_HEADERS = [("J1 power 1x8", list(UNO_POWER)), ("J2 analog 1x6", list(UNO_ANALOG)),
               ("J3 digital 1x10", list(UNO_DHIGH)), ("J4 digital 1x8", list(UNO_DLOW))]

# ---------------- AD8232 placement ----------------
# SparkFun board frame (bx, by): header row JP3 at by = 1.27, jack JP2 on the by = 27.94 edge.
# Placed component-side up, header edge towards the Uno, jack pointing +X:
#   X = AD_X0 + by ,  Y = AD_YR - bx
UNO_L = 68.58
AD_X0 = UNO_L + 1.50                 # 1.5 mm gap between the Uno's end and the AD8232
AD_YR = 26.67 + 35.56 / 2            # AD8232 centred on the Uno's centreline -> 44.45
def ad(bx, by):
    return (AD_X0 + by, AD_YR - bx)
AD_PIN_BX = {"GND": 11.43, "3V3": 13.97, "OUT": 16.51, "LO-": 19.05, "LO+": 21.59, "SDN": 24.13}
AD_PINS = {n: ad(bx, 1.27) for n, bx in AD_PIN_BX.items()}
AD_HOLES = [ad(2.54, 2.54), ad(33.02, 2.54), ad(2.54, 25.40), ad(33.02, 25.40)]
AD_JACK = ad(10.541, 27.94 + 2.25)   # nose tip, jack axis

# ---------------- HAT outline ----------------
HX0, HX1, HY0, HY1 = 19.0, UNO_L, 0.0, 53.34
TX1, TY0, TY1 = 76.5, 16.5, 36.8     # tab that reaches over the AD8232's header
FILLET = 1.5
OUTLINE_PTS = [(HX0, HY0), (HX1, HY0), (HX1, TY0), (TX1, TY0), (TX1, TY1), (HX1, TY1), (HX1, HY1), (HX0, HY1)]

PAD_D, DRILL_D = 1.70, 1.00          # header pads
TRACE_W = {"OUT": 0.40, "3V3": 0.50, "GND": 0.80, "LO+": 0.40, "LO-": 0.40}

# ---------------- nets & routing ----------------
NET_OF_PAD = {("AD", "GND"): "GND", ("AD", "3V3"): "3V3", ("AD", "OUT"): "OUT",
              ("AD", "LO-"): "LO-", ("AD", "LO+"): "LO+", ("AD", "SDN"): "SDN",
              ("UNO", "GND3"): "GND",
              ("UNO", "3V3"): "3V3", ("UNO", "A0"): "OUT", ("UNO", "D11"): "LO+", ("UNO", "D10"): "LO-"}

def chamfer_path(pts, c=1.2):
    """45-degree chamfer every corner of an orthogonal path."""
    out = [pts[0]]
    for a, b, d in zip(pts, pts[1:], pts[2:]):
        a, b, d = map(np.array, (a, b, d))
        u1 = (b - a) / np.linalg.norm(b - a)
        u2 = (d - b) / np.linalg.norm(d - b)
        cc = min(c, np.linalg.norm(b - a) / 2, np.linalg.norm(d - b) / 2)
        out += [tuple(b - u1 * cc), tuple(b + u2 * cc)]
    out.append(pts[-1])
    return out

ax, ay = AD_PINS["OUT"]; X_AD = ax
ROUTES = [  # (net, layer, polyline)
    ("OUT", "top", chamfer_path([AD_PINS["OUT"], (50.80, AD_PINS["OUT"][1]), UNO_PINS["A0"]])),
    ("3V3", "top", chamfer_path([AD_PINS["3V3"], (35.56, AD_PINS["3V3"][1]), UNO_PINS["3V3"]])),
    ("GND", "top", chamfer_path([AD_PINS["GND"], (UNO_PINS["GND3"][0], AD_PINS["GND"][1]), UNO_PINS["GND3"]])),
    ("LO+", "bot", chamfer_path([AD_PINS["LO+"], (56.0, AD_PINS["LO+"][1]), (56.0, 45.0),
                                 (UNO_PINS["D11"][0], 45.0), UNO_PINS["D11"]])),
    ("LO-", "bot", chamfer_path([AD_PINS["LO-"], (59.0, AD_PINS["LO-"][1]), (59.0, 47.0),
                                 (UNO_PINS["D10"][0], 47.0), UNO_PINS["D10"]])),
]
def all_pads():
    pads = []
    for n, (x, y) in UNO_PINS.items():
        pads.append(dict(ref="UNO", pin=n, x=x, y=y, net=NET_OF_PAD.get(("UNO", n), f"nc_{n}"),
                         square=n in ("NC", "A0", "D8", "D7")))
    for n, (x, y) in AD_PINS.items():
        pads.append(dict(ref="AD", pin=n, x=x, y=y, net=NET_OF_PAD[("AD", n)], square=n == "GND"))
    return pads

# ---------------- outline with fillets ----------------
def filleted_outline(pts, r, n=12):
    pts = [np.array(p, float) for p in pts]
    out = []
    N = len(pts)
    for i in range(N):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % N]
        u1 = (b - a) / np.linalg.norm(b - a)
        u2 = (c - b) / np.linalg.norm(c - b)
        p1, p2 = b - u1 * r, b + u2 * r
        cross = u1[0] * u2[1] - u1[1] * u2[0]           # >0 left turn (convex for CCW)
        # centre of the fillet circle
        nrm = np.array([-u1[1], u1[0]]) if cross > 0 else np.array([u1[1], -u1[0]])
        cen = p1 + nrm * r
        a0 = math.atan2(p1[1] - cen[1], p1[0] - cen[0])
        a1 = math.atan2(p2[1] - cen[1], p2[0] - cen[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            t = a0 + da * k / n
            out.append((cen[0] + r * math.cos(t), cen[1] + r * math.sin(t)))
    return out

OUTLINE = filleted_outline(OUTLINE_PTS, FILLET)

# ---------------- silkscreen text -> polygons ----------------
def text_polys(s, x, y, cap, align="left", mirror=False, rot=0):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    import matplotlib
    fp = FontProperties(fname=os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"))
    tp = TextPath((0, 0), s, size=cap / 0.729, prop=fp)
    polys = [np.array(p) for p in tp.to_polygons()]
    ext = tp.get_extents()
    w = ext.x1 - ext.x0
    dx = {"left": -ext.x0, "center": -(ext.x0 + w / 2), "right": -ext.x1}[align]
    out = []
    for p in polys:
        q = p.copy(); q[:, 0] += dx; q[:, 1] -= cap / 2           # anchor: vertical centre of caps
        if mirror:
            q[:, 0] = -q[:, 0]
        if rot:
            c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            q = q @ np.array([[c, s_], [-s_, c]])
        q[:, 0] += x; q[:, 1] += y
        area = 0.5 * np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1])
        if mirror:
            area = -area
        out.append((q, area < 0))           # TrueType: outer contours clockwise -> dark
    return out

def silk_items():
    top, bot = [], []
    top += text_polys("MORSE DYNAMICS", 44.0, 41.0, 1.5, "center")
    top += text_polys("PULSE HAT  v1", 44.0, 37.9, 1.1, "center")
    for n, (x, y) in AD_PINS.items():
        top += text_polys(n, 72.55, y, 0.8, "left")
    top += text_polys("AD8232", 74.0, 18.0, 0.7, "center")
    top += text_polys("A0", 52.7, 5.3, 0.9, "center")
    top += text_polys("3V3", 38.2, 5.3, 0.9, "center")
    top += text_polys("D11", UNO_PINS["D11"][0], 47.4, 0.8, "center", rot=90)
    top += text_polys("D10", UNO_PINS["D10"][0], 47.4, 0.8, "center", rot=90)
    top += text_polys("<- USB", 22.0, 26.67, 1.1, "center", rot=90)
    # bottom: tells you which side the socket goes on (mirrored so it reads from underneath)
    bot += text_polys("SOCKET THIS SIDE", 66.2, 26.67, 1.0, "center", mirror=True, rot=90)
    bot += text_polys("1x6 F 8.5mm", 64.4, 26.67, 0.8, "center", mirror=True, rot=90)
    for n, (x, y) in AD_PINS.items():
        bot += text_polys(n, 72.55, y, 0.8, "right", mirror=True)
    return top, bot

# ---------------- Gerber writer ----------------
def _c(v):
    return int(round(v * 1e6))

class Gerber:
    def __init__(self, func):
        self.lines = ["%FSLAX46Y46*%", "%MOMM*%", f"G04 Morse Dynamics PULSE HAT v1 - {func}*",
                      f"%TF.FileFunction,{func}*%", "%LPD*%"]
        self.apert = {}
    def ap(self, key, spec):
        if key not in self.apert:
            code = 10 + len(self.apert)
            self.apert[key] = code
            self.lines.insert(4, f"%ADD{code}{spec}*%")
        return self.apert[key]
    def flash(self, x, y, key, spec):
        d = self.ap(key, spec)
        self.lines += [f"D{d}*", f"X{_c(x)}Y{_c(y)}D03*"]
    def path(self, pts, w):
        d = self.ap(f"C{w}", f"C,{w:.3f}")
        self.lines.append(f"D{d}*")
        self.lines.append(f"X{_c(pts[0][0])}Y{_c(pts[0][1])}D02*")
        for x, y in pts[1:]:
            self.lines.append(f"X{_c(x)}Y{_c(y)}D01*")
    def region(self, poly, dark=True):
        self.lines.append("%LPD*%" if dark else "%LPC*%")
        self.lines += ["G36*", f"X{_c(poly[0][0])}Y{_c(poly[0][1])}D02*"]
        self.lines += [f"X{_c(x)}Y{_c(y)}D01*" for x, y in poly[1:]]
        if tuple(poly[0]) != tuple(poly[-1]):
            self.lines.append(f"X{_c(poly[0][0])}Y{_c(poly[0][1])}D01*")
        self.lines += ["G37*", "%LPD*%"]
    def save(self, path):
        self.lines.insert(1, "G01*")
        with open(path, "w") as f:
            f.write("\n".join(self.lines + ["M02*"]) + "\n")

def write_all():
    pads = all_pads()
    files = {}
    for layer, ext, func in (("top", "GTL", "Copper,L1,Top"), ("bot", "GBL", "Copper,L2,Bot")):
        g = Gerber(func)
        for p in pads:
            if p["square"]:
                g.flash(p["x"], p["y"], "R", f"R,{PAD_D:.3f}X{PAD_D:.3f}")
            else:
                g.flash(p["x"], p["y"], "C", f"C,{PAD_D:.3f}")
        for net, lyr, pts in ROUTES:
            if lyr == layer:
                g.path(pts, TRACE_W[net])
        files[f"PulseHAT.{ext}"] = g
    for ext, func in (("GTS", "Soldermask,Top"), ("GBS", "Soldermask,Bot")):
        g = Gerber(func)
        for p in pads:
            if p["square"]:
                g.flash(p["x"], p["y"], "R", f"R,{PAD_D + 0.1:.3f}X{PAD_D + 0.1:.3f}")
            else:
                g.flash(p["x"], p["y"], "C", f"C,{PAD_D + 0.1:.3f}")
        files[f"PulseHAT.{ext}"] = g
    top, bot = silk_items()
    for ext, func, items in (("GTO", "Legend,Top", top), ("GBO", "Legend,Bot", bot)):
        g = Gerber(func)
        for q, dark in items:
            if dark:
                g.region(q, True)
        for q, dark in items:
            if not dark:
                g.region(q, False)
        # pin-1 dots next to each header's first pin
        g.path([(27.94 - 1.6, 2.54 - 0.9), (27.94 - 1.6, 2.54 + 0.9)], 0.2) if ext == "GTO" else None
        files[f"PulseHAT.{ext}"] = g
    g = Gerber("Profile,NP")
    g.path(OUTLINE + [OUTLINE[0]], 0.10)
    files["PulseHAT.GKO"] = g
    for name, g in files.items():
        g.save(os.path.join(OUT, name))
    # Excellon drill (plated through holes)
    lines = ["M48", ";Morse Dynamics PULSE HAT v1 - plated holes", "METRIC,TZ", f"T1C{DRILL_D:.3f}", "%", "G90", "G05", "T1"]
    for p in pads:
        lines.append(f"X{p['x']:.3f}Y{p['y']:.3f}")
    lines.append("M30")
    with open(os.path.join(OUT, "PulseHAT.DRL"), "w") as f:
        f.write("\n".join(lines) + "\n")
    zp = "out/PulseHAT_v1_gerbers.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            z.write(os.path.join(OUT, fn), fn)
    return zp

if __name__ == "__main__":
    print(write_all())
    print("AD pins:", {k: tuple(round(v, 3) for v in p) for k, p in AD_PINS.items()})
    print("AD holes:", [tuple(round(v, 3) for v in p) for p in AD_HOLES])
    print("jack nose tip:", AD_JACK)
