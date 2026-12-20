"""Clearance check: sample every component's envelope and evaluate the printed parts' SDFs there.
Positive = clearance (mm) between that component and the plastic.  Negative = collision."""
import numpy as np
import pulsebox_v5 as V
import hat as H

def grid(x0, x1, y0, y1, z0, z1, h=0.25):
    xs, ys, zs = (np.arange(a, b + 1e-6, h) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return X.ravel().astype(np.float32), Y.ravel().astype(np.float32), Z.ravel().astype(np.float32)

def away(pts, centres, r):
    x, y, z = pts
    keep = np.ones_like(x, bool)
    for cx, cy in centres:
        keep &= (x - cx) ** 2 + (y - cy) ** 2 > r * r
    return x[keep], y[keep], z[keep]

def cylinder_pts(cy, cz, r, x0, x1, h=0.2):
    x, y, z = grid(x0, x1, cy - r, cy + r, cz - r, cz + r, h)
    k = (y - cy) ** 2 + (z - cz) ** 2 <= r * r
    return x[k], y[k], z[k]

U_TOP, U_BOT = V.UNO_TOP, V.UNO_BOT
COMPONENTS = {
    "Uno PCB (minus screw/post spots)": away(grid(0, 68.58, 0, 53.34, U_BOT, U_TOP), V.UNO_HOLES, 3.3),
    "Uno underside leads, 2.5 mm (minus posts)": away(grid(0, 68.58, 0, 53.34, U_BOT - 2.5, U_BOT), V.UNO_HOLES, 3.3),
    "Uno top side, everything up to the HAT": grid(0, 68.58, 0, 53.34, U_TOP, V.HAT_BOT),
    "USB-B jack": grid(-V.USB_OVH, 10, V.USB_Y - 6, V.USB_Y + 6, U_TOP, U_TOP + V.USB_H),
    "DC barrel jack": grid(-V.DC_OVH, 9, V.DC_Y - 4.5, V.DC_Y + 4.5, U_TOP, U_TOP + V.DC_H),
    "AD8232 PCB (minus screw/post spots)": away(grid(70.08, 98.02, 8.89, 44.45, V.AD_BOT, V.AD_TOP), H.AD_HOLES, 2.9),
    "AD8232 underside, 1.5 mm (minus posts)": away(grid(70.08, 98.02, 8.89, 44.45, V.AD_BOT - 1.5, V.AD_BOT), H.AD_HOLES, 2.9),
    "AD8232 top side up to the HAT": grid(70.08, 98.02, 8.89, 44.45, V.AD_TOP, V.HAT_BOT),
    "3.5 mm jack nose": cylinder_pts(V.JACK_Y, V.JACK_Z, V.JACK_L / 2, 98.02, H.AD_JACK[0]),
    "HAT PCB": grid(19.0, 76.5, 0, 53.34, V.HAT_BOT, V.HAT_TOP),
    "HAT pin stubs + solder (2 mm), Uno rows": grid(20.0, 67.4, 0.8, 4.3, V.HAT_TOP, V.HAT_TOP + 2.0),
    "HAT pin stubs + solder (2 mm), digital rows": grid(20.0, 67.4, 49.0, 52.6, V.HAT_TOP, V.HAT_TOP + 2.0),
    "HAT pin stubs + solder (2 mm), AD socket": grid(70.0, 72.7, 19.0, 34.3, V.HAT_TOP, V.HAT_TOP + 2.0),
    "screw heads M3 pan (Uno)": sum(([*grid(cx - 2.75, cx + 2.75, max(cy - 2.75, 0), cy + 2.75, U_TOP, U_TOP + 2.4)] for cx, cy in V.UNO_HOLES), []),
}

def evaluate():
    out = {}
    for name, pts in COMPONENTS.items():
        if isinstance(pts, list):          # list of grids concatenated
            xs = np.concatenate(pts[0::3]); ys = np.concatenate(pts[1::3]); zs = np.concatenate(pts[2::3])
        else:
            xs, ys, zs = pts
        dt = V.tray(xs, ys, zs).min()
        dc = V.cover(xs, ys, zs).min()
        out[name] = (round(float(dt), 2), round(float(dc), 2))
    return out

if __name__ == "__main__":
    print(f"{'component':45s} tray  cover   (min clearance, mm)")
    for k, (a, b) in evaluate().items():
        flag = "" if min(a, b) >= 0.2 else "   <-- CHECK"
        print(f"{k:45s} {a:5.2f} {b:5.2f}{flag}")
