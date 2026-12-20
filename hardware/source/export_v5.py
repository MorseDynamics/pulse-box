import sys, time, numpy as np
import export_all as X
import pulsebox_v5 as V
from enclosure import extrude, U, SQ2

def foot_pad(x, y, z, r=6.4, h=3.0, ch=0.8):
    rr = np.sqrt(x**2 + y**2)
    d = extrude(rr - r, z, 0, h)
    return np.maximum(d, (rr - r + (z - h) + ch) / SQ2)

def pads4(x, y, z, pitch=9.0):
    return U(*[foot_pad(x - sx * pitch, y - sy * pitch, z) for sx in (-1, 1) for sy in (-1, 1)])

JOBS = {
    "v5_tray":  (V.tray, (V.X_L, V.Y_B, 0.0), (V.X_R, V.Y_T, V.SPLIT + V.LIP_H), 0.2),
    "v5_cover": (V.cover_print, (V.X_L, V.Y_B, 0.0), (V.X_R, V.Y_T, V.TOP - V.SPLIT), 0.2),
    "v5_feet_x4": (pads4, (-16, -16, 0), (16, 16, 3.0), 0.15),
}
if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        f, lo, hi, h = JOBS[name]
        t = time.time()
        v, fc, vol = X.mesh_sdf(f, lo, hi, h)
        v[:, 2] -= v[:, 2].min()
        bad, ne = X.check_manifold(fc)
        X.write_stl(f"out/{name}.stl", v, fc, name)
        print(f"{name}: {len(fc)} tris, non-manifold {bad}/{ne}, vol {vol/1000:.1f} cm3, bbox {np.round(v.max(0)-v.min(0),2)}, {time.time()-t:.0f}s", flush=True)
