"""
Pulse Box v4.3 -- Morse Dynamics single-channel EMG enclosure
Elegoo Uno R3 + SparkFun AD8232 (SEN-12650), printed on a Bambu A1 mini.

v4 (after the v3 print):
  * Screw holes opened up to 2.9 mm (M3 threads in easily, no nuts) on thicker 6.4 mm posts,
    with a lead-in chamfer.  Same 2.9 mm holes in the lid pillars and the feet.
  * Flush ports: the USB-B jack and the 3.5 mm jack now poke INTO the end walls with snug
    openings (~0.6 mm gap) instead of sitting behind big holes.  The Elegoo's long barrel
    jack gets a hidden pocket on the inside of the wall (no extra opening).
  * 4 screw-on feet (separate parts) lift the box 3 mm off the desk.
  * Lid: "EMG" top-left, a muscle-burst EMG trace, "MORSE DYNAMICS" bottom-right.
    (v4.2: was "EEG" -- a forehead AD8232 measures muscle activity (EMG), not brainwaves.)
    End walls: small "USB" / "SENSOR" labels.

SDF solids -> marching cubes (export_all.py).  Assembled coords: box centred on X/Y,
bottom of the base at z = 0.   -X end: USB      +X end: electrode jack   
"""
import os
import numpy as np

SQ2 = np.float32(np.sqrt(2.0))

# ============================ PARAMETERS (mm) ============================
# --- Elegoo Uno R3.  Board coords: bx from the USB/DC edge, by from the power-header edge.
UNO_L, UNO_W, UNO_PCB = 68.6, 53.34, 1.6
UNO_HOLES = [(13.97, 2.54), (15.24, 50.80), (66.04, 7.62), (66.04, 35.56)]   # confirmed by the fit-check print
UNO_USB_Y, UNO_USB_W, UNO_USB_H, UNO_USB_OVERHANG = 38.0, 12.0, 11.0, 6.2  # reference Uno layout
UNO_DC_Y, UNO_DC_W, UNO_DC_H, UNO_DC_OVERHANG = 7.75, 9.0, 11.0, 5.5        # Elegoo barrel jack (photo)
UNO_STANDOFF = 5.0

# --- SparkFun AD8232.  Board coords: u from the JACK edge (0) to the HEADER edge (27.94),
#     v from the "sparkfun"-logo edge (0) to the RA/LA/RL edge (35.56).
AD_U, AD_V, AD_PCB = 27.94, 35.56, 1.6
AD_HOLES = [(2.54, 2.54), (25.40, 2.54), (2.54, 33.02), (25.40, 33.02)]
AD_JACK_V = 25.7          # jack axis along the jack edge (two photos)
AD_JACK_Z = 2.6           # jack axis height above the PCB top (side photo ~2.5)
AD_JACK_COLLAR = 2.0      # round nose sticks this far past the PCB edge
AD_HDR_U = 26.4
AD_PIN_V = [11.4, 13.9, 16.5, 19.0, 21.5, 24.1]   # SDN, LO+, LO-, OUTPUT, 3.3v, GND
AD_STANDOFF = 4.0

# --- Box ---
WALL, FLOOR, LID_T = 2.4, 2.4, 2.4
CORNER_R = 6.0
USB_SIDE_GAP = 2.0
MID_GAP = 6.0
FACE_RECESS = 0.6         # both jack faces sit 0.6 mm behind the outer wall surface
INNER_H = 34.0
CH_BOT, CH_SEAM, CH_TOP, CH_PORT = 1.0, 0.6, 1.0, 0.5
PILOT_R = 1.45            # 2.9 mm: an M3 screw threads in easily without splitting the post
POST_R = 3.2              # 6.4 mm board posts
M3_CLEAR_R = 1.7
CSK_R = 3.25
USB_PORT_W, USB_PORT_R = 13.2, 0.8            # 12.0 jack + 0.6 each side
USB_PORT_BOT, USB_PORT_TOPGAP = -0.2, 0.5     # relative to the Uno PCB top / jack top
JACK_PORT_R = 3.5                             # 7.0 mm round hole around the jack's nose
JACK_CB_R, JACK_CB_D = 5.25, 1.0              # 10.5 mm bezel counterbore so any plug seats fully
DC_POCKET_SKIN = 0.7                          # plastic left in front of the barrel-jack pocket

# ============================ DERIVED ============================
UNO_X0_FROM_XL = FACE_RECESS + UNO_USB_OVERHANG - WALL          # Uno PCB edge, from the inner -X face
AD_EDGE_GAP = AD_JACK_COLLAR - WALL + FACE_RECESS              # AD8232 PCB edge to the inner +X face
IX = UNO_X0_FROM_XL + UNO_L + MID_GAP + AD_U + AD_EDGE_GAP
IY = UNO_W + 2 * USB_SIDE_GAP
OX, OY = IX + 2 * WALL, IY + 2 * WALL
IR = CORNER_R - WALL
WALL_TOP = FLOOR + INNER_H
TOP = WALL_TOP + LID_T
XL, XR = -IX / 2, IX / 2

UNO_X0 = XL + UNO_X0_FROM_XL
UNO_Y0 = -UNO_W / 2
UNO_BOT = FLOOR + UNO_STANDOFF
UNO_TOP = UNO_BOT + UNO_PCB
USB_CY = UNO_Y0 + UNO_USB_Y
USB_CZ = UNO_TOP + UNO_USB_H / 2
DC_CY = UNO_Y0 + UNO_DC_Y

AD_JX = XR - AD_EDGE_GAP        # x of the AD8232's jack edge;   box x = AD_JX - u
AD_Y0 = -19.0                   # y of the AD8232's logo edge;   box y = AD_Y0 + v
AD_BOT = FLOOR + AD_STANDOFF
AD_TOP = AD_BOT + AD_PCB
JACK_CY = AD_Y0 + AD_JACK_V
JACK_CZ = AD_TOP + AD_JACK_Z

def ad_xy(u, v):
    return AD_JX - u, AD_Y0 + v

PIL_IN, PIL_R = 4.0, 4.0
PILLARS = [(XL + PIL_IN, IY / 2 - PIL_IN), (XL + PIL_IN, -IY / 2 + PIL_IN),
           (XR - PIL_IN, IY / 2 - PIL_IN), (XR - PIL_IN, -IY / 2 + PIL_IN)]
HANG_Z = UNO_TOP + max(UNO_DC_H, UNO_USB_H) + 1.0   # -X pillars hang above the Uno's jacks

# feet (separate parts): 3 mm lift, nest 0.6 mm into a recess, one M3x6 each
FOOT_R, FOOT_LIFT, FOOT_NEST = 6.5, 3.0, 0.0     # v4.3: no recess (it had to bridge and tore)
FOOT_H = FOOT_LIFT + FOOT_NEST
FOOT_CB_R, FOOT_WEB = 3.2, 1.2              # head counterbore / plastic under the screw head
FOOT_BOSS_R, FOOT_BOSS_TOP = 3.5, 5.8
FEET = [(sx * (OX / 2 - 8.0), sy * (OY / 2 - 8.0)) for sx in (-1, 1) for sy in (-1, 1)]

# cable clip on the +Y wall, near the jack end
CLIP_X, CLIP_Z, CLIP_LEN, CLIP_OUT = XR - 16.0, 22.0, 12.0, 7.0
CLIP_CH_R, CLIP_SLOT = 2.2, 3.0             # 4.4 mm channel, 3.0 mm snap opening

# ============================ SDF PRIMITIVES ============================
def rrect2d(x, y, hx, hy, r):
    qx = np.abs(x) - hx + r
    qy = np.abs(y) - hy + r
    return (np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
            + np.minimum(np.maximum(qx, qy), 0) - r)

def extrude(d2, t, t0, t1):
    tc, ht = (t0 + t1) / 2, (t1 - t0) / 2
    w = np.abs(t - tc) - ht
    return np.minimum(np.maximum(d2, w), 0) + np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(w, 0) ** 2)

def box(x, y, z, x0, x1, y0, y1, z0, z1, r=0.0):
    return extrude(rrect2d(x - (x0 + x1) / 2, y - (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, r), z, z0, z1)

def cyl(x, y, z, cx, cy, r, z0, z1):
    return extrude(np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - r, z, z0, z1)

def U(*ds):
    out = ds[0]
    for d in ds[1:]:
        out = np.minimum(out, d)
    return out

def sub(a, b):
    return np.maximum(a, -b)

def outer_d2(x, y, grow=0.0):
    return rrect2d(x, y, OX / 2 + grow, OY / 2 + grow, CORNER_R + grow)

def inner_d2(x, y, shrink=0.0):
    return rrect2d(x, y, IX / 2 - shrink, IY / 2 - shrink, max(IR - shrink, 0.3))

def pilot(x, y, z, cx, cy, top, depth, r=PILOT_R, lead=0.45):
    """Blind screw hole down from `top`, with a 45 deg lead-in chamfer."""
    rr = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    cone = np.maximum((rr - (r + lead) + (top - z)) / SQ2, z - (top + 0.3))   # capped just above the post top
    return U(cyl(x, y, z, cx, cy, r, top - depth, top + 1), cone)

# ============================ ENGRAVED ART (rasterised font -> signed distance) ============================
def _font_path():
    import matplotlib
    return os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf/DejaVuSans-Bold.ttf")

def _sdf_from_mask(m, ppm):
    from scipy.ndimage import distance_transform_edt
    return ((distance_transform_edt(~m) - distance_transform_edt(m)) / ppm).astype(np.float32)

def _draw_text(draw, text, x_px, base_px, cap_mm, ppm, tracking=0.18, align="left"):
    """Draw text with extra letter spacing; x_px is the left/right/centre edge, base_px the baseline."""
    from PIL import ImageFont
    em = cap_mm / 0.729                                   # DejaVu Sans Bold cap-height = 0.729 em
    font = ImageFont.truetype(_font_path(), int(round(em * ppm)))
    adv = [font.getlength(c) + (tracking * em * ppm if i < len(text) - 1 else 0) for i, c in enumerate(text)]
    width = sum(adv)
    x = {"left": x_px, "right": x_px - width, "center": x_px - width / 2}[align]
    for c, a in zip(text, adv):
        draw.text((x, base_px), c, font=font, fill=255, anchor="ls")
        x += a

def brainwave(xs):
    """Stylised surface-EMG trace: quiet baseline, then a burst of muscle activity (what a
    forehead AD8232 actually picks up when you tense), then quiet again."""
    env = np.exp(-((xs - 2.0) / 15.0) ** 4)                       # flat-topped burst
    burst = (0.60 * np.sin(2 * np.pi * xs / 4.6 + 0.3) + 0.30 * np.sin(2 * np.pi * xs / 6.1 + 1.9)
             + 0.22 * np.sin(2 * np.pi * xs / 9.7 + 4.0))
    rest = 0.30 * np.sin(2 * np.pi * xs / 5.5 + 0.8) + 0.20 * np.sin(2 * np.pi * xs / 8.3 + 2.2)
    taper = np.clip((42.0 - np.abs(xs)) / 4.0, 0, 1)
    return (7.0 * env * burst + 0.8 * (1 - env) * rest) * taper

class Art2D:
    """A 2D signed-distance raster in mm, sampled bilinearly.  (s, t) = (right, up)."""
    def __init__(self, sd, ppm, s0, t1):
        self.sd, self.ppm, self.s0, self.t1 = sd, ppm, s0, t1
    def __call__(self, s, t):
        from scipy.ndimage import map_coordinates
        col = (s - self.s0) * self.ppm
        row = (self.t1 - t) * self.ppm
        inside = (col >= 0) & (col <= self.sd.shape[1] - 1) & (row >= 0) & (row <= self.sd.shape[0] - 1)
        out = np.full(np.shape(s), 5.0, np.float32)
        if np.any(inside):
            out[inside] = map_coordinates(self.sd, [row[inside], col[inside]], order=1)
        return out

_ART = {}
def lid_art():
    if "lid" not in _ART:
        from PIL import Image, ImageDraw
        ppm = 24.0
        s0, s1, t0, t1 = -OX / 2, OX / 2, -OY / 2, OY / 2
        W, H = int((s1 - s0) * ppm), int((t1 - t0) * ppm)
        im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
        P = lambda s, t: ((s - s0) * ppm, (t1 - t) * ppm)
        _draw_text(d, "EMG", P(-42, 0)[0], P(0, 14.2)[1], 7.2, ppm, tracking=0.16, align="left")
        xs = np.linspace(-42, 42, 700)
        pts = [P(xv, 0.5 + yv) for xv, yv in zip(xs, brainwave(xs))]
        d.line(pts, fill=255, width=int(round(0.85 * ppm)), joint="curve")
        for e in (pts[0], pts[-1]):
            r = 0.425 * ppm
            d.ellipse([e[0] - r, e[1] - r, e[0] + r, e[1] + r], fill=255)
        _draw_text(d, "MORSE DYNAMICS", P(42, 0)[0], P(0, -21.0)[1], 4.0, ppm, tracking=0.20, align="right")
        m = np.array(im) > 127
        _ART["lid"] = Art2D(_sdf_from_mask(m, ppm), ppm, s0, t1)
    return _ART["lid"]

def label_art(key, text, cap=3.2):
    if key not in _ART:
        from PIL import Image, ImageDraw
        ppm = 30.0
        wmm, hmm = len(text) * cap * 1.3 + 6, cap * 3
        im = Image.new("L", (int(wmm * ppm), int(hmm * ppm)), 0); d = ImageDraw.Draw(im)
        _draw_text(d, text, wmm * ppm / 2, hmm * ppm / 2 + cap * ppm / 2, cap, ppm, tracking=0.22, align="center")
        m = np.array(im) > 127
        # local coords: s = 0 at the text centre, t = 0 at the middle of the capitals
        _ART[key] = Art2D(_sdf_from_mask(m, ppm), ppm, -wmm / 2, hmm / 2)
    return _ART[key]

# ============================ FEATURES ============================
def pillar(x, y, z, cx, cy, z0, z1):
    sx = -1 if cx < 0 else 1
    sy = -1 if cy < 0 else 1
    fill = box(x, y, z, min(cx, cx + sx * 6), max(cx, cx + sx * 6), min(cy, cy + sy * 6), max(cy, cy + sy * 6), z0, z1)
    return U(cyl(x, y, z, cx, cy, PIL_R, z0, z1), fill)

def board_posts():
    return [(UNO_X0 + hx, UNO_Y0 + hy, UNO_BOT) for hx, hy in UNO_HOLES] + \
           [(*ad_xy(u, v), AD_BOT) for u, v in AD_HOLES]

def ports(x, y, z):
    s_usb = x + OX / 2                                    # depth into the -X wall from its outer face
    zc_usb = UNO_TOP + (USB_PORT_BOT + UNO_USB_H + USB_PORT_TOPGAP) / 2
    hz_usb = (UNO_USB_H + USB_PORT_TOPGAP - USB_PORT_BOT) / 2
    d_usb = rrect2d(y - USB_CY, z - zc_usb, USB_PORT_W / 2, hz_usb, USB_PORT_R)
    usb = U(extrude(d_usb, x, -OX / 2 - 2, XL + 1.0),
            np.maximum((d_usb + s_usb - CH_PORT) / SQ2, s_usb - CH_PORT - 0.01))
    s_jk = OX / 2 - x
    rj = np.sqrt((y - JACK_CY) ** 2 + (z - JACK_CZ) ** 2)
    jack = U(extrude(rj - JACK_PORT_R, x, XR - 1.0, OX / 2 + 2),
             extrude(rj - JACK_CB_R, x, OX / 2 - JACK_CB_D, OX / 2 + 2),
             np.maximum((rj - JACK_CB_R + s_jk - CH_PORT) / SQ2, s_jk - CH_PORT - 0.01))
    # hidden pocket for the Elegoo's long barrel jack (inside face of the -X wall only)
    dc = box(x, y, z, -OX / 2 + DC_POCKET_SKIN, XL + 1.0, DC_CY - 5.2, DC_CY + 5.2,
             UNO_TOP - 0.3, UNO_TOP + UNO_DC_H + 0.6, r=0.6)
    return U(usb, jack, dc)

def end_labels(x, y, z):
    usb_top = UNO_TOP + UNO_USB_H + USB_PORT_TOPGAP
    a = label_art("usb", "USB")(-(y - USB_CY), z - (usb_top + 4.2))           # read from outside the -X end
    b = label_art("sensor", "SENSOR")(y - JACK_CY, z - (JACK_CZ + JACK_CB_R + 4.2))
    return U(extrude(a, x, -OX / 2 - 1, -OX / 2 + 0.5), extrude(b, x, OX / 2 - 0.5, OX / 2 + 1))

def clip(x, y, z):
    """Snap-in cable clip: 4.4 mm channel along X, opening upward, 45 deg gusset underneath."""
    y_face = OY / 2
    y1 = y_face + CLIP_OUT
    zb, zt = CLIP_Z - 4.0, CLIP_Z + 4.6
    blk = box(x, y, z, CLIP_X - CLIP_LEN / 2, CLIP_X + CLIP_LEN / 2, y_face - 1.5, y1, zb - CLIP_OUT - 1, zt, r=2.0)
    blk = np.maximum(blk, ((zb - z) + (y - y1)) / SQ2)                 # 45 deg underside, prints unsupported
    blk = np.maximum(blk, ((z - zt) + (y - y1) + 1.2) / SQ2)           # chamfer on the top outer edge
    yc, zc = y_face + 3.6, CLIP_Z
    ch = extrude(np.sqrt((y - yc) ** 2 + (z - zc) ** 2) - CLIP_CH_R, x, CLIP_X - CLIP_LEN, CLIP_X + CLIP_LEN)
    slot = box(x, y, z, CLIP_X - CLIP_LEN, CLIP_X + CLIP_LEN, yc - CLIP_SLOT / 2, yc + CLIP_SLOT / 2, zc, zt + 2)
    flare = np.maximum(np.abs(y - yc) - CLIP_SLOT / 2 - (z - (zt - 1.0)), zt - 1.0 - z)   # lead-in V at the mouth
    flare = np.maximum(flare, np.abs(x - CLIP_X) - CLIP_LEN)
    return sub(blk, U(ch, slot, flare))

# ============================ PARTS ============================
def base(x, y, z):
    od = outer_d2(x, y)
    d = extrude(od, z, 0.0, WALL_TOP)
    d = np.maximum(d, (od - z + CH_BOT) / SQ2)
    d = np.maximum(d, (od + (z - WALL_TOP) + CH_SEAM) / SQ2)
    solid = d
    d = sub(d, extrude(inner_d2(x, y), z, FLOOR, WALL_TOP + 5))

    adds = []
    for (cx, cy) in PILLARS:
        p = pillar(x, y, z, cx, cy, 0.5, WALL_TOP)
        if cx < 0:
            d_in = np.minimum(x - XL, IY / 2 - np.abs(y))
            p = np.maximum(p, (HANG_Z + d_in - z) / SQ2)
        adds.append(p)
    for cx, cy, top in board_posts():
        adds.append(cyl(x, y, z, cx, cy, POST_R, 0.5, top))
    for fx, fy in FEET:
        adds.append(cyl(x, y, z, fx, fy, FOOT_BOSS_R, 0.5, FOOT_BOSS_TOP))
    d = U(d, np.maximum(U(*adds), solid))

    holes = [ports(x, y, z), end_labels(x, y, z)]
    for (cx, cy) in PILLARS:
        holes.append(pilot(x, y, z, cx, cy, WALL_TOP, 9.0))
    for cx, cy, top in board_posts():
        holes.append(pilot(x, y, z, cx, cy, top, 6.0))
    for fx, fy in FEET:
        holes.append(cyl(x, y, z, fx, fy, PILOT_R, -1.0, FOOT_BOSS_TOP - 0.4))        # pilot, open underneath
    return sub(d, U(*holes))

def lid(x, y, z):
    od = outer_d2(x, y)
    d = extrude(od, z, WALL_TOP, TOP)
    d = np.maximum(d, (od - (z - WALL_TOP) + CH_SEAM) / SQ2)
    d = np.maximum(d, (od + (z - TOP) + CH_TOP) / SQ2)
    lip = sub(extrude(inner_d2(x, y, 0.25), z, WALL_TOP - 3.0, WALL_TOP + 0.5),
              extrude(inner_d2(x, y, 1.85), z, WALL_TOP - 4.0, WALL_TOP + 1.0))
    keep_out = U(*[cyl(x, y, z, cx, cy, 8.5, WALL_TOP - 5, WALL_TOP + 1) for (cx, cy) in PILLARS])
    d = U(d, sub(lip, keep_out))
    holes = []
    for (cx, cy) in PILLARS:
        r_xy = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        holes.append(cyl(x, y, z, cx, cy, M3_CLEAR_R, WALL_TOP - 5, TOP + 1))
        holes.append((r_xy - CSK_R + (TOP - z)) / SQ2)
    holes.append(extrude(lid_art()(x, y), z, TOP - 0.6, TOP + 1))
    return sub(d, U(*holes))

def lid_print(x, y, z):
    return lid(x, -y, TOP - z)

def foot(x, y, z):
    """One foot in PRINT orientation: flat mating face on the bed (z = 0), rounded tread on top."""
    r = np.sqrt(x ** 2 + y ** 2)
    d = extrude(r - FOOT_R, z, 0.0, FOOT_H)
    rr = 1.4
    tor = np.sqrt(np.maximum(r - (FOOT_R - rr), 0) ** 2 + np.maximum(z - (FOOT_H - rr), 0) ** 2) - rr
    d = np.where((r > FOOT_R - rr) & (z > FOOT_H - rr), np.maximum(d, tor), d)
    holes = U(cyl(x, y, z, 0, 0, M3_CLEAR_R, -1, FOOT_H + 1),
              cyl(x, y, z, 0, 0, FOOT_CB_R, FOOT_WEB, FOOT_H + 1))
    return sub(d, holes)

def foot_installed(x, y, z, fx, fy):
    return foot(x - fx, y - fy, FOOT_NEST - z)

FEET_PITCH, BRIM_W, BRIM_T = 9.5, 5.5, 0.4
def feet_x4(x, y, z):
    """4 feet on one thin brim sheet (peel off after printing) -- small round parts on their
    own tend to pop off the bed and get dragged into a blob."""
    cs = [(sx * FEET_PITCH, sy * FEET_PITCH) for sx in (-1, 1) for sy in (-1, 1)]
    feet = U(*[foot(x - cx, y - cy, z) for cx, cy in cs])
    sheet = extrude(U(*[np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - (FOOT_R + BRIM_W) for cx, cy in cs]), z, 0.0, BRIM_T)
    sheet = sub(sheet, U(*[cyl(x, y, z, cx, cy, M3_CLEAR_R, -1, 1) for cx, cy in cs]))   # keep the screw holes open
    return U(feet, sheet)

def summary():
    return {
        "outer (mm)": (round(OX, 1), round(OY, 1), round(TOP, 1)),
        "USB jack face below outer wall": round(UNO_X0 - UNO_USB_OVERHANG + OX / 2, 2),
        "DC jack front from outer wall": round(UNO_X0 - UNO_DC_OVERHANG + OX / 2, 2),
        "3.5mm nose below outer wall": round(OX / 2 - (AD_JX + AD_JACK_COLLAR), 2),
        "USB centre y": round(USB_CY, 2), "jack centre (y,z)": (round(JACK_CY, 2), round(JACK_CZ, 2)),
    }

if __name__ == "__main__":
    print(summary())

def feet_spread(x, y, z, pitch=15.0, brim_w=4.0, brim_t=0.4):
    """4 feet spaced apart on the plate, each on its OWN small brim (nothing joins them)."""
    cs = [(sx * pitch, sy * pitch) for sx in (-1, 1) for sy in (-1, 1)]
    out = []
    for cx, cy in cs:
        rr = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        brim = sub(extrude(rr - (FOOT_R + brim_w), z, 0.0, brim_t), cyl(x, y, z, cx, cy, M3_CLEAR_R, -1, 1))
        out.append(U(foot(x - cx, y - cy, z), brim))
    return U(*out)
