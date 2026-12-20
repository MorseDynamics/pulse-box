"""Independent read-back of the Gerbers + design-rule / connectivity checks + preview renders."""
import re, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import hat as H

RES = 0.02                     # mm per pixel
X0, Y0, X1, Y1 = 17.0, -2.0, 77.0, 55.5
W, Hh = int((X1 - X0) / RES), int((Y1 - Y0) / RES)

def px(x, y):
    return ((x - X0) / RES, (Y1 - y) / RES)

def parse_gerber(path):
    """Minimal RS-274X interpreter for what hat.py writes: C/R apertures, D01/D02/D03, G36/G37 regions, LPD/LPC."""
    img = Image.new("L", (W, Hh), 0)
    d = ImageDraw.Draw(img)
    txt = open(path).read()
    fs = re.search(r"%FSLAX(\d)(\d)Y\d\d\*%", txt)
    div = 10 ** int(fs.group(2))
    aps = {}
    for code, kind, a, b in re.findall(r"%ADD(\d+)([CR]),([\d.]+)(?:X([\d.]+))?\*%", txt):
        aps[int(code)] = (kind, float(a), float(b) if b else None)
    cur, pos, dark, region, poly = None, (0, 0), 255, False, []
    for blk in re.findall(r"%[^%]*%|[^%*\n]+\*", txt):
        blk = blk.strip()
        if blk == "%LPD*%": dark = 255; continue
        if blk == "%LPC*%": dark = 0; continue
        if blk.startswith("%"): continue
        if blk == "G36*": region, poly = True, []; continue
        if blk == "G37*":
            if len(poly) > 2: d.polygon([px(*p) for p in poly], fill=dark)
            region = False; continue
        m = re.match(r"^D(\d+)\*$", blk)
        if m and int(m.group(1)) >= 10: cur = int(m.group(1)); continue
        m = re.match(r"^X(-?\d+)Y(-?\d+)D0([123])\*$", blk)
        if not m: continue
        x, y, op = int(m.group(1)) / div, int(m.group(2)) / div, int(m.group(3))
        if region:
            if op == 2: poly = [(x, y)]
            else: poly.append((x, y))
            pos = (x, y); continue
        kind, a, b = aps.get(cur, ("C", 0.1, None))
        if op == 3:
            cx, cy = px(x, y)
            if kind == "C":
                r = a / 2 / RES; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dark)
            else:
                hx, hy = a / 2 / RES, b / 2 / RES; d.rectangle([cx - hx, cy - hy, cx + hx, cy + hy], fill=dark)
        elif op == 1:
            w = a / RES
            d.line([px(*pos), px(x, y)], fill=dark, width=max(1, int(round(w))))
            for q in (pos, (x, y)):
                cx, cy = px(*q); r = w / 2; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dark)
        pos = (x, y)
    return np.array(img) > 127

def parse_drill(path):
    return [tuple(map(float, m)) for m in re.findall(r"^X([\d.]+)Y([\d.]+)$", open(path).read(), re.M)]

def board_mask():
    img = Image.new("L", (W, Hh), 0)
    ImageDraw.Draw(img).polygon([px(*p) for p in H.OUTLINE], fill=255)
    return np.array(img) > 127

def net_model(layer):
    """Copper per net, drawn straight from the design data (not from the Gerber)."""
    nets = {}
    def get(n):
        if n not in nets: nets[n] = ImageDraw.Draw(Image.new("L", (W, Hh), 0))
        return nets[n]
    for p in H.all_pads():
        dr = get(p["net"]); cx, cy = px(p["x"], p["y"]); r = H.PAD_D / 2 / RES
        (dr.rectangle if p["square"] else dr.ellipse)([cx - r, cy - r, cx + r, cy + r], fill=255)
    for net, lyr, pts in H.ROUTES:
        if lyr != layer: continue
        dr = get(net); w = H.TRACE_W[net] / RES
        for a, b in zip(pts, pts[1:]):
            dr.line([px(*a), px(*b)], fill=255, width=int(round(w)))
            for q in (a, b):
                cx, cy = px(*q); dr.ellipse([cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2], fill=255)
    return {n: np.array(dr._image) > 127 for n, dr in nets.items()}

def main():
    res = {}
    G = {ext: parse_gerber(f"{H.OUT}/PulseHAT.{ext}") for ext in ("GTL", "GBL", "GTS", "GBS", "GTO", "GBO")}
    drills = parse_drill(f"{H.OUT}/PulseHAT.DRL")
    board = board_mask()
    edge_d = ndimage.distance_transform_edt(board) * RES          # distance to board edge, inside
    for layer, ext in (("top", "GTL"), ("bot", "GBL")):
        nets = net_model(layer)
        union = np.zeros_like(board)
        for m in nets.values(): union |= m
        mism = (union ^ G[ext]).sum() * RES * RES
        res[f"{ext} gerber vs design (mm^2 differing, pixel-edge noise only)"] = round(mism, 3)
        # clearance between different nets
        names = list(nets)
        mind = 99.0
        for i, a in enumerate(names):
            others = np.zeros_like(board)
            for b in names[i + 1:]: others |= nets[b]
            if others.any():
                dist = ndimage.distance_transform_edt(~others) * RES
                if nets[a].any(): mind = min(mind, float(dist[nets[a]].min()))
        res[f"{ext} min copper clearance between nets (mm)"] = round(mind, 3)
        res[f"{ext} min copper-to-board-edge (mm)"] = round(float(edge_d[union].min()), 3)
        res[f"{ext} copper outside board"] = int((union & ~board).sum())
    # connectivity: each net joined across both layers through its pads
    top, bot = net_model("top"), net_model("bot")
    ok = {}
    for net in ["GND", "3V3", "OUT", "LO+", "LO-"]:
        lab_t, _ = ndimage.label(top.get(net, np.zeros_like(board)))
        lab_b, _ = ndimage.label(bot.get(net, np.zeros_like(board)))
        # union-find over (layer, label) linked by the plated pads of this net
        parent = {}
        def f(k):
            while parent.setdefault(k, k) != k: k = parent[k]
            return k
        comps = set()
        for p in H.all_pads():
            if p["net"] != net: continue
            i, j = int(round(px(p["x"], p["y"])[1])), int(round(px(p["x"], p["y"])[0]))
            kt, kb = ("t", lab_t[i, j]), ("b", lab_b[i, j])
            parent[f(kt)] = f(kb); comps.add(kt)
        ok[net] = len({f(k) for k in comps}) == 1
    res["every net fully connected"] = ok
    res["drill count / pad count"] = (len(drills), len(H.all_pads()))
    pins = {(round(x, 3), round(y, 3)) for x, y in drills}
    res["all 32 Uno shield pins drilled"] = all((round(x, 3), round(y, 3)) in pins for x, y in H.UNO_PINS.values())
    res["all 6 AD8232 socket pins drilled"] = all((round(x, 3), round(y, 3)) in pins for x, y in H.AD_PINS.values())
    res["silk on exposed pads (px, JLC clips these anyway)"] = (int((G["GTO"] & G["GTS"]).sum()), int((G["GBO"] & G["GBS"]).sum()))
    res["board size (mm)"] = (round(max(p[0] for p in H.OUTLINE) - min(p[0] for p in H.OUTLINE), 2),
                              round(max(p[1] for p in H.OUTLINE) - min(p[1] for p in H.OUTLINE), 2))
    # previews from the read-back Gerbers
    for side, cu, mk, sk, flip in (("top", "GTL", "GTS", "GTO", False), ("bottom", "GBL", "GBS", "GBO", True)):
        rgb = np.zeros((Hh, W, 3), np.uint8); rgb[:] = (245, 245, 245)
        rgb[board] = (22, 70, 40)
        rgb[board & G[cu]] = (60, 125, 75)
        rgb[G[mk] & board] = (205, 170, 90)
        rgb[G[sk] & board & ~G[mk]] = (240, 240, 235)
        for x, y in drills:
            cx, cy = px(x, y); r = 0.5 / RES
            yy, xx = np.ogrid[:Hh, :W]
            rgb[(xx - cx) ** 2 + (yy - cy) ** 2 <= r * r] = (30, 30, 30)
        im = Image.fromarray(rgb)
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = im.resize((W // 2, Hh // 2), Image.LANCZOS)
        im.save(f"out/preview_{side}.png")
    return res

if __name__ == "__main__":
    for k, v in main().items():
        print(f"{k}: {v}")
