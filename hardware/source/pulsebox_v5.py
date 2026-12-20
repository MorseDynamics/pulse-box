"""
Pulse Box v5 -- Morse Dynamics.  Uno R3 + PULSE HAT + SparkFun AD8232, 3D-printed two-part shell.

Frame (mm): X from the Uno's USB/DC edge, Y from the Uno's power-header edge, Z up from the bottom
of the box.  Same frame as hat/hat.py.

Construction
  * TRAY  (prints floor-down): floor, low walls up to the split line, board posts.
  * COVER (prints top-down):   top + walls down to the split line, 4 corner pillars, 3 HAT hold-down pads.
  * Split line = the 3.5 mm jack's axis, so every port is a notch that is OPEN at the split:
    the boards drop straight in and the cover drops straight on -- nothing has to be tilted past a wall.
  * 4 x M3x16 from underneath clamp cover to tray (heads on the underside, the feet lift them off the desk).  No screws on the top or the sides.
  * Uno: 4 x M3x6 into printed posts.  AD8232: 4 x M3x6 into printed posts.
  * HAT plugs onto the Uno headers and its 1x6 female socket drops onto the AD8232's header pins.
"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enclosure as E
import hat as H
from enclosure import rrect2d, extrude, box, cyl, U, sub, SQ2

# ---------------- measured / datasheet inputs ----------------
UNO_L, UNO_W, PCB = 68.58, 53.34, 1.6
UNO_HOLES = E.UNO_HOLES                               # confirmed by the v4 fit print
USB_Y, USB_W, USB_H, USB_OVH = 38.0, 12.0, 11.0, 6.2  # confirmed by the v4 print
DC_Y, DC_W, DC_H, DC_OVH = 7.75, 9.0, 11.0, 5.5       # confirmed by the v4 print
UNO_SOCKET_H = 8.6        # M  (measured)
MALE_PLASTIC = 2.5        # standard 2.54 mm male header insulator
FEMALE_H = 8.5            # standard 2.54 mm female header insulator (the HAT's 1x6 socket)
AD_HDR_PLASTIC = 3.9      # I  (measured) AD8232 top -> top of its header plastic
AD_PIN_TIP = 8.9          # J  (measured)
JACK_K, JACK_L = 5.0, 4.8 # K, L (measured): nose top height, nose diameter
JACK_PROTRUDE = 2.25      # SparkFun .brd

# ---------------- box ----------------
WALL, FLOOR, TOPT = 2.2, 2.0, 2.0
FACE_RECESS = 0.6         # USB face and jack nose sit 0.6 mm behind the outer surface
SIDE_GAP = 1.5
UNO_STANDOFF = 6.0
HAT_TOP_CLEAR = 3.0       # HAT top -> ceiling (pin stubs + solder are ~2 mm)
AD_GAP = 13.0             # HAT bottom -> AD8232 top  (socket clears the header plastic by 0.6)

UNO_BOT = FLOOR + UNO_STANDOFF
UNO_TOP = UNO_BOT + PCB
HAT_BOT = UNO_TOP + UNO_SOCKET_H + MALE_PLASTIC
HAT_TOP = HAT_BOT + PCB
CEIL = HAT_TOP + HAT_TOP_CLEAR
TOP = CEIL + TOPT
AD_TOP = HAT_BOT - AD_GAP
AD_BOT = AD_TOP - PCB
JACK_Y = H.AD_JACK[1]
JACK_Z = AD_TOP + JACK_K - JACK_L / 2
SPLIT = JACK_Z
SOCKET_ENGAGE = AD_TOP + AD_PIN_TIP - (HAT_BOT - FEMALE_H)
SOCKET_TO_PLASTIC = (HAT_BOT - FEMALE_H) - (AD_TOP + AD_HDR_PLASTIC)

X_L = -USB_OVH - FACE_RECESS
X_R = H.AD_JACK[0] + FACE_RECESS
XI_L, XI_R = X_L + WALL, X_R - WALL
YI_B, YI_T = -SIDE_GAP, UNO_W + SIDE_GAP
Y_B, Y_T = YI_B - WALL, YI_T + WALL
CX, CY = (X_L + X_R) / 2, (Y_B + Y_T) / 2
OX, OY = X_R - X_L, Y_T - Y_B
R_OUT = 4.0
R_IN = R_OUT - WALL

PILOT_R, CLEAR_R, HEAD_CB_R = 1.45, 1.7, 3.1
POST_R, AD_POST_R = 3.2, 2.75          # AD8232 keep-out around its holes is r = 2.79
PIL_R = 2.8
PILLARS = [(XI_L + 1.0, YI_B + 1.4), (XI_L + 1.0, YI_T - 1.4), (XI_R - 1.27, YI_B + 1.4), (XI_R - 1.27, YI_T - 1.4)]
LIP_T, LIP_H, LIP_GAP, LIP_X0, LIP_X1 = 1.0, 1.5, 0.2, 4.0, 92.0   # tongue on the tray, rebate in the cover
PILOT_DEPTH = 9.0
BUMPERS = [(28.0, 26.0), (62.0, 14.0), (62.0, 40.0)]
FOOT_SPOTS = [(X_L + 12, Y_B + 11), (X_L + 12, Y_T - 11), (X_R - 12, Y_B + 11), (X_R - 12, Y_T - 11)]
FOOT_RECESS_R, FOOT_RECESS_D = 6.7, 0.4

USB_PORT_W, USB_PORT_R = 13.2, 0.5
USB_Z0, USB_Z1 = UNO_TOP - 0.2, UNO_TOP + USB_H + 0.5
DC_POCKET = (X_L + 0.7, XI_L + 1.0, DC_Y - 5.0, DC_Y + 5.0, UNO_TOP - 0.3, UNO_TOP + DC_H + 0.6)
JACK_HOLE_R, JACK_CB_R, JACK_CB_D = 3.0, 5.25, 1.0
CH_OUT, CH_SEAM, CH_PORT = 1.0, 0.4, 0.5

# ---------------- helpers ----------------
def outer_d2(x, y):
    return rrect2d(x - CX, y - CY, OX / 2, OY / 2, R_OUT)

def inner_d2(x, y, s=0.0):
    return rrect2d(x - CX, y - CY, OX / 2 - WALL - s, OY / 2 - WALL - s, max(R_IN - s, 0.3))

def pilot_down(x, y, z, cx, cy, top, depth):
    return E.pilot(x, y, z, cx, cy, top, depth)

def pilot_up(x, y, z, cx, cy, bottom, depth):
    return E.pilot(x, y, -z, cx, cy, -bottom, depth)

_ART = {}
def top_art():
    if "t" not in _ART:
        from PIL import Image, ImageDraw
        ppm = 24.0
        s0, t1 = X_L, Y_T
        Wp, Hp = int(OX * ppm), int(OY * ppm)
        im = Image.new("L", (Wp, Hp), 0); d = ImageDraw.Draw(im)
        P = lambda s, t: ((s - s0) * ppm, (t1 - t) * ppm)
        xs = np.linspace(-34, 34, 600)
        ys = E.brainwave(xs * 42 / 34) * 0.62
        pts = [P(CX - 8 + xv, CY + 4 + yv) for xv, yv in zip(xs, ys)]
        d.line(pts, fill=255, width=int(round(0.7 * ppm)), joint="curve")
        for e in (pts[0], pts[-1]):
            r = 0.35 * ppm; d.ellipse([e[0] - r, e[1] - r, e[0] + r, e[1] + r], fill=255)
        E._draw_text(d, "MORSE DYNAMICS", P(X_R - 9, 0)[0], P(0, Y_B + 7.5)[1], 2.6, ppm, tracking=0.28, align="right")
        _ART["t"] = E.Art2D(E._sdf_from_mask(np.array(im) > 127, ppm), ppm, s0, t1)
    return _ART["t"]

def ports(x, y, z):
    s_l = x - X_L
    zc, hz = (USB_Z0 + USB_Z1) / 2, (USB_Z1 - USB_Z0) / 2
    d_usb = rrect2d(y - USB_Y, z - zc, USB_PORT_W / 2, hz, USB_PORT_R)
    usb = U(extrude(d_usb, x, X_L - 2, XI_L + 1.0), np.maximum((d_usb + s_l - CH_PORT) / SQ2, s_l - CH_PORT - 0.01))
    s_r = X_R - x
    rj = np.sqrt((y - JACK_Y) ** 2 + (z - JACK_Z) ** 2)
    jack = U(extrude(rj - JACK_HOLE_R, x, XI_R - 1.0, X_R + 2),
             extrude(rj - JACK_CB_R, x, X_R - JACK_CB_D, X_R + 2),
             np.maximum((rj - JACK_CB_R + s_r - CH_PORT) / SQ2, s_r - CH_PORT - 0.01))
    x0, x1, y0, y1, z0, z1 = DC_POCKET
    dc = box(x, y, z, x0, x1, y0, y1, z0, z1, r=0.6)
    return U(usb, jack, dc)

def shell(x, y, z):
    od = outer_d2(x, y)
    d = extrude(od, z, 0.0, TOP)
    d = np.maximum(d, (od - z + CH_OUT) / SQ2)
    d = np.maximum(d, (od + (z - TOP) + CH_OUT) / SQ2)
    return d

# ---------------- parts ----------------
def tray(x, y, z):
    od = outer_d2(x, y)
    d = np.maximum(shell(x, y, z), z - SPLIT)
    d = np.maximum(d, (od + (z - SPLIT) + CH_SEAM) / SQ2)                # seam reveal
    d = sub(d, extrude(inner_d2(x, y), z, FLOOR, SPLIT + 5))
    adds = []
    for cx, cy in UNO_HOLES:
        adds.append(cyl(x, y, z, cx, cy, POST_R, 0.5, UNO_BOT))
    for cx, cy in H.AD_HOLES:
        adds.append(cyl(x, y, z, cx, cy, AD_POST_R, 0.5, AD_BOT))
    for cx, cy in PILLARS:
        adds.append(cyl(x, y, z, cx, cy, PIL_R, 0.5, SPLIT))
    solid = extrude(inner_d2(x, y, -1.0), z, 0, SPLIT)
    d = U(d, np.maximum(U(*adds), solid))
    # locating lip on the long sides (the cover walls slide over it)
    lip = sub(extrude(inner_d2(x, y, -LIP_T), z, SPLIT - 1.0, SPLIT + LIP_H), extrude(inner_d2(x, y), z, SPLIT - 2, SPLIT + 3))
    lip = np.maximum(lip, np.maximum(LIP_X0 - x, x - LIP_X1))
    d = U(d, lip)
    holes = [ports(x, y, z)]
    for cx, cy in UNO_HOLES:
        holes.append(pilot_down(x, y, z, cx, cy, UNO_BOT, 6.0))
    for cx, cy in H.AD_HOLES:
        holes.append(pilot_down(x, y, z, cx, cy, AD_BOT, 4.6))
    for cx, cy in PILLARS:
        holes.append(cyl(x, y, z, cx, cy, CLEAR_R, -1, SPLIT + 1))
    for fx, fy in FOOT_SPOTS:
        holes.append(cyl(x, y, z, fx, fy, FOOT_RECESS_R, -1, FOOT_RECESS_D))
    return sub(d, U(*holes))

def cover(x, y, z):
    od = outer_d2(x, y)
    d = np.maximum(shell(x, y, z), SPLIT - z)
    d = np.maximum(d, (od - (z - SPLIT) + CH_SEAM) / SQ2)
    d = sub(d, extrude(inner_d2(x, y), z, SPLIT - 5, CEIL))
    adds = [cyl(x, y, z, cx, cy, PIL_R, SPLIT, CEIL + 0.5) for cx, cy in PILLARS]
    adds += [cyl(x, y, z, bx, by, 2.5, HAT_TOP + 0.3, CEIL + 0.5) for bx, by in BUMPERS]
    solid = extrude(inner_d2(x, y, -1.0), z, SPLIT, TOP)
    d = U(d, np.maximum(U(*adds), solid))
    holes = [ports(x, y, z)]
    rebate = sub(extrude(inner_d2(x, y, -(LIP_T + LIP_GAP)), z, SPLIT - 1, SPLIT + LIP_H + 0.3), extrude(inner_d2(x, y, 0.5), z, SPLIT - 2, SPLIT + 4))
    holes.append(np.maximum(rebate, np.maximum(LIP_X0 - 0.5 - x, x - LIP_X1 - 0.5)))
    for cx, cy in PILLARS:
        holes.append(pilot_up(x, y, z, cx, cy, SPLIT, PILOT_DEPTH))
    holes.append(extrude(top_art()(x, y), z, TOP - 0.5, TOP + 1))
    return sub(d, U(*holes))

def cover_print(x, y, z):
    """Cover upside down (top face on the bed), rotated 180 deg about X."""
    return cover(x, 2 * CY - y, TOP - z)

def summary():
    return dict(outer=(round(OX, 2), round(OY, 2), round(TOP, 2)), split=round(SPLIT, 2),
                uno_top=UNO_TOP, hat_bot=round(HAT_BOT, 2), hat_top=round(HAT_TOP, 2), ceil=round(CEIL, 2),
                ad_top=round(AD_TOP, 2), ad_bot=round(AD_BOT, 2), jack=(round(JACK_Y, 3), round(JACK_Z, 2)),
                socket_engagement=round(SOCKET_ENGAGE, 2), socket_to_plastic=round(SOCKET_TO_PLASTIC, 2),
                x=(round(X_L, 2), round(X_R, 2)), y=(Y_B, Y_T))

if __name__ == "__main__":
    print(summary())
