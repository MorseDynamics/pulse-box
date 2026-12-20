"""Tiny numpy sphere-tracer for the enclosure SDFs (shaded, shadowed renders)."""
import numpy as np
import enclosure as E

class Obj:
    def __init__(self, f, color, lo, hi, spec=0.25):
        self.f, self.color = f, np.array(color, dtype=np.float32)
        self.lo = np.array(lo, dtype=np.float32) - 1.0
        self.hi = np.array(hi, dtype=np.float32) + 1.0
        self.spec = spec

    def dist(self, p):
        # cheap AABB distance first; full SDF only where we're close to the box
        q = np.maximum(self.lo - p, p - self.hi)
        bd = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0)
        d = bd.copy()
        m = bd < 1.5
        if m.any():
            pp = p[m]
            d[m] = self.f(pp[:, 0], pp[:, 1], pp[:, 2])
        return d

def scene_dist(objs, p):
    ds = np.stack([o.dist(p) for o in objs], axis=1)
    idx = ds.argmin(axis=1)
    return ds[np.arange(len(p)), idx], idx

def look_at(cam, tgt, W, H, fov):
    cam, tgt = np.array(cam, float), np.array(tgt, float)
    fwd = tgt - cam; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    t = np.tan(np.radians(fov) / 2)
    xs = (np.arange(W) + 0.5) / W * 2 - 1
    ys = 1 - (np.arange(H) + 0.5) / H * 2
    X, Y = np.meshgrid(xs * t * W / H, ys * t)
    dirs = fwd[None, None] + X[..., None] * right + Y[..., None] * up
    dirs /= np.linalg.norm(dirs, axis=2, keepdims=True)
    return cam, dirs.reshape(-1, 3).astype(np.float32)

def render(objs, cam, tgt, W=1200, H=850, fov=30, light=(-0.22, -0.38, 0.92), ground=True,
           bg=(1.0, 1.0, 1.0), max_steps=220, far=900.0):
    objs = list(objs)
    if ground:
        gz = GROUND_Z
        objs.append(Obj(lambda x, y, z: z - gz, (1.28, 1.28, 1.27), (-2000, -2000, gz - 1), (2000, 2000, gz), spec=0.0))
    ro, rd = look_at(cam, tgt, W, H, fov)
    N = rd.shape[0]
    t = np.zeros(N, np.float32)
    hit = np.full(N, -1, np.int32)
    alive = np.arange(N)
    for _ in range(max_steps):
        if alive.size == 0:
            break
        p = ro[None] + rd[alive] * t[alive, None]
        d, idx = scene_dist(objs, p)
        done = d < 0.02
        hit[alive[done]] = idx[done]
        t[alive] += np.maximum(d, 0.01) * 0.9
        keep = (~done) & (t[alive] < far)
        alive = alive[keep]
    img = np.tile(np.array(bg, np.float32), (N, 1))
    hm = np.where(hit >= 0)[0]
    if hm.size:
        p = ro[None] + rd[hm].astype(np.float64) * t[hm, None].astype(np.float64)
        e = 0.06
        k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], np.float32)
        n = sum(k[i][None] * scene_dist(objs, p + k[i][None] * e)[0][:, None] for i in range(4))
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        L = np.array(light, np.float32); L /= np.linalg.norm(L)
        # soft shadow
        sh = np.ones(len(hm), np.float32)
        ts = np.full(len(hm), 0.3, np.float32)
        po = p + n * 0.05
        act = np.arange(len(hm))
        for _ in range(150):
            if act.size == 0:
                break
            q = po[act] + L[None] * ts[act, None]
            d, _ = scene_dist(objs, q)
            sh[act] = np.minimum(sh[act], np.clip(10.0 * d / ts[act], 0, 1))
            ts[act] += np.clip(d, 0.08, 6.0)
            keep = (d > 0.002) & (ts[act] < 250)
            sh[act[d <= 0.002]] = 0
            act = act[keep]
        # ambient occlusion (5 taps)
        ao = np.ones(len(hm), np.float32)
        for i in range(1, 6):
            hstep = 0.6 * i
            d, _ = scene_dist(objs, p + n * hstep)
            ao -= (hstep - d) / (2.0 ** i) * 0.35
        ao = np.clip(ao, 0.35, 1.0)
        col = np.stack([objs[j].color for j in hit[hm]])
        spec = np.array([objs[j].spec for j in hit[hm]], np.float32)
        diff = np.clip((n * L).sum(1), 0, 1)
        fill = np.clip((n * np.array([0.5, 0.7, 0.2])).sum(1), 0, 1) * 0.18
        hv = L[None] - rd[hm]; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        sp = np.clip((n * hv).sum(1), 0, 1) ** 40 * spec
        shs = 0.55 + 0.45 * sh
        lit = (0.36 * ao + 0.60 * diff * shs + fill)[:, None] * col + (sp * sh)[:, None]
        img[hm] = np.clip(lit, 0, 1)
    return (img.reshape(H, W, 3) * 255).astype(np.uint8)

# ---------------- scene pieces ----------------
GROUND_Z = -getattr(E, "FOOT_LIFT", 0.0) - 0.02
OX, OY, WT, TOP = E.OX, E.OY, E.WALL_TOP, E.TOP
GREY = (0.80, 0.81, 0.83)      # print colour preview
LIDC = (0.78, 0.79, 0.81)
PCB_G = (0.05, 0.42, 0.45)     # Uno teal
PCB_R = (0.72, 0.10, 0.10)     # SparkFun red
BLACK = (0.10, 0.10, 0.11)
METAL = (0.72, 0.73, 0.75)
SCREW = (0.30, 0.31, 0.33)

def base_obj():
    return Obj(E.base, GREY, (-OX/2, -OY/2, 0), (OX/2, OY/2, WT))

FOOT_C = (0.20, 0.21, 0.23)
def feet_objs():
    out = []
    for fx, fy in getattr(E, "FEET", []):
        out.append(Obj((lambda fx, fy: (lambda x, y, z: E.foot_installed(x, y, z, fx, fy)))(fx, fy), FOOT_C,
                       (fx - E.FOOT_R, fy - E.FOOT_R, -E.FOOT_LIFT), (fx + E.FOOT_R, fy + E.FOOT_R, E.FOOT_NEST), spec=0.1))
    return out

def lid_obj(dz=0.0):
    return Obj(lambda x, y, z: E.lid(x, y, z - dz), LIDC, (-OX/2, -OY/2, WT - 3 + dz), (OX/2, OY/2, TOP + dz))

def box_obj(x0, x1, y0, y1, z0, z1, color, r=0.0, spec=0.25):
    return Obj(lambda x, y, z: E.box(x, y, z, x0, x1, y0, y1, z0, z1, r=r), color, (x0, y0, z0), (x1, y1, z1), spec)

def uno_objs():
    x0, y0, zt = E.UNO_X0, E.UNO_Y0, E.UNO_TOP
    o = [box_obj(x0, x0 + E.UNO_L, y0, y0 + E.UNO_W, E.UNO_BOT, zt, PCB_G, r=1.0, spec=0.35)]
    o.append(box_obj(x0 - E.UNO_USB_OVERHANG, x0 + 9.8, E.USB_CY - 6, E.USB_CY + 6, zt, zt + E.UNO_USB_H, METAL, spec=0.8))
    o.append(box_obj(x0 - E.UNO_DC_OVERHANG, x0 + 12.5, y0 + E.UNO_DC_Y - 4.5, y0 + E.UNO_DC_Y + 4.5, zt, zt + E.UNO_DC_H, BLACK))
    o.append(box_obj(x0 + 17.0, x0 + 65.5, y0 + 49.5, y0 + 52.1, zt, zt + 8.5, BLACK))   # digital header
    o.append(box_obj(x0 + 26.5, x0 + 64.8, y0 + 1.3, y0 + 3.9, zt, zt + 8.5, BLACK))    # power + analog header
    o.append(box_obj(x0 + 30.0, x0 + 64.0, y0 + 17.0, y0 + 25.0, zt, zt + 3.8, BLACK))  # ATmega
    return o

def uno_screws():
    return [Obj((lambda cx, cy: (lambda x, y, z: E.cyl(x, y, z, cx, cy, 2.75, E.UNO_TOP, E.UNO_TOP + 1.8)))
                (E.UNO_X0 + hx, E.UNO_Y0 + hy), SCREW,
                (E.UNO_X0 + hx - 3, E.UNO_Y0 + hy - 3, E.UNO_TOP), (E.UNO_X0 + hx + 3, E.UNO_Y0 + hy + 3, E.UNO_TOP + 2), spec=0.6)
            for hx, hy in E.UNO_HOLES]

def ad_objs():
    zb, zt = E.AD_BOT, E.AD_TOP
    x0, x1 = E.AD_JX - E.AD_U, E.AD_JX
    y0, y1 = E.AD_Y0, E.AD_Y0 + E.AD_V
    o = [box_obj(x0, x1, y0, y1, zb, zt, PCB_R, r=0.8, spec=0.35)]
    jy, jz = E.JACK_CY, E.JACK_CZ
    # 3.5 mm jack: body from the collar (past the edge) 13 mm inward
    o.append(box_obj(x1 - 13.0, x1 + E.AD_JACK_COLLAR, jy - 3.0, jy + 3.0, zt, jz + 2.6, BLACK))
    hx = E.AD_JX - E.AD_HDR_U
    o.append(box_obj(hx - 1.27, hx + 1.27, y0 + E.AD_PIN_V[0] - 1.27, y0 + E.AD_PIN_V[-1] + 1.27, zt, zt + 2.5, BLACK))
    return o

def ad_screws():
    out = []
    for u, v in E.AD_HOLES:
        cx, cy = E.ad_xy(u, v)
        out.append(Obj((lambda cx, cy: (lambda x, y, z: E.cyl(x, y, z, cx, cy, 2.75, E.AD_TOP, E.AD_TOP + 1.8)))(cx, cy),
                       SCREW, (cx - 3, cy - 3, E.AD_TOP), (cx + 3, cy + 3, E.AD_TOP + 2), spec=0.6))
    return out

WIRE_COLS = [(0.12, 0.12, 0.12), (0.85, 0.15, 0.12), (0.95, 0.75, 0.10), (0.15, 0.55, 0.85), (0.20, 0.65, 0.30)]
# AD pin index (into AD_PIN_V: SDN, LO+, LO-, OUTPUT, 3.3v, GND) -> Uno pin (board coords)
WIRING = [(5, (40.64, 2.54)),    # GND    -> GND
          (4, (35.56, 2.54)),    # 3.3v   -> 3.3V
          (3, (50.80, 2.54)),    # OUTPUT -> A0
          (2, (34.29, 50.80)),   # LO-    -> D11
          (1, (36.83, 50.80))]   # LO+    -> D10

def wire_objs():
    out = []
    zt_ad = E.AD_TOP + 2.5 + 14.0
    zt_uno = E.UNO_TOP + 8.5 + 14.0
    ax_ = E.AD_JX - E.AD_HDR_U
    for i, (pin, (bx, by)) in enumerate(WIRING):
        ay_ = E.AD_Y0 + E.AD_PIN_V[pin]
        ux, uy = E.UNO_X0 + bx, E.UNO_Y0 + by
        out.append(box_obj(ax_ - 1.25, ax_ + 1.25, ay_ - 1.25, ay_ + 1.25, E.AD_TOP + 2.5, zt_ad, BLACK))
        out.append(box_obj(ux - 1.25, ux + 1.25, uy - 1.25, uy + 1.25, E.UNO_TOP + 8.5, zt_uno, BLACK))
        hz = 34.0 - i * 0.4
        pts = [(ax_, ay_, zt_ad), (ax_, ay_, hz - 3), (ax_ - 5, ay_ + (uy - ay_) * 0.2, hz),
               (ux + 6, uy - (uy - ay_) * 0.15, hz), (ux, uy, hz - 1.5), (ux, uy, zt_uno)]
        segs = list(zip(pts[:-1], pts[1:]))
        def f(x, y, z, segs=segs):
            d = None
            for a, b in segs:
                a = np.array(a, np.float32); b = np.array(b, np.float32)
                pa = np.stack([x - a[0], y - a[1], z - a[2]], 1); ba = b - a
                h = np.clip((pa @ ba) / max(float(ba @ ba), 1e-6), 0, 1)
                s = np.linalg.norm(pa - h[:, None] * ba[None], axis=1)
                d = s if d is None else np.minimum(d, s)
            return d - 0.75
        P = np.array(pts)
        out.append(Obj(f, WIRE_COLS[i], P.min(0) - 1, P.max(0) + 1, spec=0.5))
    return out

def lid_screws(dz=0.0):
    out = []
    for cx, cy in E.PILLARS:
        def f(x, y, z, cx=cx, cy=cy):
            r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            cone = np.maximum((r - E.CSK_R + (E.TOP + dz - z)) / E.SQ2, z - (E.TOP + dz - 0.05))
            return cone
        out.append(Obj(f, SCREW, (cx - 3.5, cy - 3.5, E.TOP + dz - 2), (cx + 3.5, cy + 3.5, E.TOP + dz), spec=0.7))
    return out

