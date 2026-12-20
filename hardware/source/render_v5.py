import sys, time
import numpy as np
from PIL import Image
import render as R
import pulsebox_v5 as V
import hat as H
from enclosure import box, cyl

R.GROUND_Z = -3.02
SHELL = (0.17, 0.18, 0.20)          # matte black/charcoal PLA preview
SHELL2 = (0.21, 0.22, 0.24)
HAT_C = (0.06, 0.30, 0.18)
GOLD = (0.85, 0.68, 0.30)

def O(f, c, lo, hi, spec=0.25):
    return R.Obj(f, c, lo, hi, spec)

def B(x0, x1, y0, y1, z0, z1, c, r=0.0, spec=0.25, dz=0.0):
    return O(lambda x, y, z: box(x, y, z - dz, x0, x1, y0, y1, z0, z1, r=r), c, (x0, y0, z0 + dz), (x1, y1, z1 + dz), spec)

def tray_obj(cut=None):
    f = V.tray if cut is None else (lambda x, y, z: np.maximum(V.tray(x, y, z), cut - y))
    return O(f, SHELL, (V.X_L, V.Y_B if cut is None else cut, 0), (V.X_R, V.Y_T, V.SPLIT + 2))

def cover_obj(dz=0.0, cut=None):
    g = (lambda x, y, z: V.cover(x, y, z - dz))
    f = g if cut is None else (lambda x, y, z: np.maximum(g(x, y, z), cut - y))
    return O(f, SHELL2, (V.X_L, V.Y_B if cut is None else cut, V.SPLIT - 2 + dz), (V.X_R, V.Y_T, V.TOP + dz))

def feet():
    return [O((lambda fx, fy: (lambda x, y, z: np.maximum(np.sqrt((x - fx) ** 2 + (y - fy) ** 2) - 6.4, np.abs(z + 1.5) - 1.5)))(fx, fy),
              (0.08, 0.08, 0.09), (fx - 7, fy - 7, -3), (fx + 7, fy + 7, 0), 0.05) for fx, fy in V.FOOT_SPOTS]

def boards(dz_hat=0.0, dz_ad=0.0, dz_uno=0.0):
    zt, zb = V.UNO_TOP, V.UNO_BOT
    o = [B(0, 68.58, 0, 53.34, zb, zt, R.PCB_G, r=1.0, spec=0.35, dz=dz_uno),
         B(-V.USB_OVH, 10, V.USB_Y - 6, V.USB_Y + 6, zt, zt + V.USB_H, R.METAL, spec=0.8, dz=dz_uno),
         B(-V.DC_OVH, 9, V.DC_Y - 4.5, V.DC_Y + 4.5, zt, zt + V.DC_H, R.BLACK, dz=dz_uno),
         B(20.1, 67.3, 49.5, 52.1, zt, zt + V.UNO_SOCKET_H, R.BLACK, dz=dz_uno),
         B(26.6, 64.8, 1.3, 3.8, zt, zt + V.UNO_SOCKET_H, R.BLACK, dz=dz_uno),
         B(30.0, 64.0, 17.0, 25.0, zt, zt + 3.8, R.BLACK, dz=dz_uno)]
    ab, at = V.AD_BOT, V.AD_TOP
    o += [B(70.08, 98.02, 8.89, 44.45, ab, at, R.PCB_R, r=0.8, spec=0.35, dz=dz_ad),
          B(84.5, 98.02, V.JACK_Y - 3, V.JACK_Y + 3, at, at + V.JACK_K, R.BLACK, dz=dz_ad),
          O((lambda d: lambda x, y, z: np.maximum(np.sqrt((y - V.JACK_Y) ** 2 + (z - d - V.JACK_Z) ** 2) - V.JACK_L / 2,
                                                  np.abs(x - 99.1) - 1.15))(dz_ad), R.BLACK,
            (97.9, V.JACK_Y - 3, V.JACK_Z - 3 + dz_ad), (100.3, V.JACK_Y + 3, V.JACK_Z + 3 + dz_ad)),
          B(70.08, 72.62, 19.05, 34.29, at, at + V.AD_HDR_PLASTIC, R.BLACK, dz=dz_ad)]
    for hx, hy in H.AD_HOLES:
        o.append(O((lambda cx, cy: lambda x, y, z: cyl(x, y, z - dz_ad, cx, cy, 2.7, at, at + 1.8))(hx, hy), R.SCREW,
                   (hx - 3, hy - 3, at + dz_ad), (hx + 3, hy + 3, at + 2 + dz_ad), 0.6))
    for hx, hy in V.UNO_HOLES:
        o.append(O((lambda cx, cy: lambda x, y, z: cyl(x, y, z - dz_uno, cx, cy, 2.7, zt, zt + 1.8))(hx, hy), R.SCREW,
                   (hx - 3, hy - 3, zt + dz_uno), (hx + 3, hy + 3, zt + 2 + dz_uno), 0.6))
    hb, ht = V.HAT_BOT, V.HAT_TOP
    pts = H.OUTLINE
    def hat_f(x, y, z):
        d = box(x, y, z - dz_hat, 19.0, 68.58, 0, 53.34, hb, ht, r=1.5)
        tab = box(x, y, z - dz_hat, 60, H.TX1, H.TY0, H.TY1, hb, ht, r=1.5)
        return np.minimum(d, tab)
    o.append(O(hat_f, HAT_C, (19, 0, hb + dz_hat), (H.TX1, 53.34, ht + dz_hat), 0.4))
    o += [B(20.1, 67.3, 49.5, 52.1, ht - 1.6 - 2.5, ht - 1.6, R.BLACK, dz=dz_hat),
          B(26.6, 64.8, 1.3, 3.8, ht - 1.6 - 2.5, ht - 1.6, R.BLACK, dz=dz_hat),
          B(70.08, 72.62, 19.05, 34.29, hb - V.FEMALE_H, hb, R.BLACK, dz=dz_hat)]
    PX = np.array([[p["x"], p["y"]] for p in H.all_pads()], np.float32)
    def pads_f(x, y, z):
        d2 = np.full(x.shape, 1e9, np.float32)
        for px_, py_ in PX:
            d2 = np.minimum(d2, (x - px_) ** 2 + (y - py_) ** 2)
        return np.maximum(np.sqrt(d2) - 0.85, np.abs(z - dz_hat - ht - 0.5) - 0.5)
    o.append(O(pads_f, GOLD, (19, 0, ht + dz_hat), (H.TX1, 53.34, ht + 1 + dz_hat), 0.7))
    return o

def light(o):
    o.color = np.array((0.74, 0.75, 0.77), np.float32); return o

def section(objs, ycut):
    out = []
    for o in objs:
        if o.hi[1] <= ycut: continue
        o.f = (lambda f: (lambda x, y, z: np.maximum(f(x, y, z), ycut - y)))(o.f)
        o.lo[1] = max(o.lo[1], ycut - 1); out.append(o)
    return out

C0 = ((V.X_L + V.X_R) / 2, (V.Y_B + V.Y_T) / 2)
JOBS = {
    "v5_hero": lambda: R.render([tray_obj(), cover_obj()] + feet(), cam=(-150, -205, 150), tgt=(C0[0], C0[1], 9), W=1400, H=900, fov=27),
    "v5_jack": lambda: R.render([tray_obj(), cover_obj()] + feet(), cam=(260, 170, 110), tgt=(C0[0] + 5, C0[1], 8), W=1400, H=900, fov=27),
    "v5_exploded": lambda: R.render([tray_obj(), cover_obj(58.0)] + feet() + boards(dz_hat=30.0, dz_ad=0, dz_uno=0),
                                    cam=(-170, -250, 230), tgt=(C0[0], C0[1], 24), W=1400, H=1000, fov=31),
    "v5_inside": lambda: R.render([tray_obj()] + feet() + boards(), cam=(-120, -190, 240), tgt=(C0[0], C0[1], 8), W=1400, H=950, fov=28),
    "v5_section": lambda: R.render(section([light(tray_obj()), light(cover_obj())] + feet() + boards(), V.JACK_Y), cam=(C0[0], -600, 12), tgt=(C0[0], 30, 12),
                                   W=1600, H=520, fov=4.3, ground=False, light=(-0.35, -0.8, 0.55)),
}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        t = time.time()
        img = JOBS[name]()
        Image.fromarray(img).save(f"out/{name}.png")
        print(name, f"{time.time() - t:.0f}s", flush=True)
