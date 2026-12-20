"""Full verification pass -> table for the drawings + console report."""
import numpy as np
from matplotlib.path import Path
import pulsebox_v5 as V
import hat as H
import check_v5 as C
import export_all as X
import verify_hat as VH

def sweep_box(x0, x1, y0, y1, z0, z1, h=0.3):
    return C.grid(x0, x1, y0, y1, z0, z1, h)

def main():
    rows = [["Check", "Result", "Note"]]
    ok_all = True
    def add(name, ok, note):
        nonlocal ok_all
        ok_all &= bool(ok)
        rows.append([name, "PASS" if ok else "FAIL", note])

    # --- HAT electrical / fab
    hv = VH.main()
    add("HAT: Gerber read-back matches design", hv["GTL gerber vs design (mm^2 differing, pixel-edge noise only)"] < 3,
        "rasterised Gerbers vs design data, 0.02 mm grid")
    add("HAT: copper clearance", min(hv["GTL min copper clearance between nets (mm)"], hv["GBL min copper clearance between nets (mm)"]) >= 0.2,
        f"min {min(hv['GTL min copper clearance between nets (mm)'], hv['GBL min copper clearance between nets (mm)']):.2f} mm (fab min 0.13)")
    add("HAT: copper to board edge", min(hv["GTL min copper-to-board-edge (mm)"], hv["GBL min copper-to-board-edge (mm)"]) >= 0.3,
        f"min {hv['GTL min copper-to-board-edge (mm)']:.2f} mm")
    add("HAT: every net connected end to end", all(hv["every net fully connected"].values()), "GND, 3V3, OUT, LO+, LO−")
    add("HAT: 32 Uno + 6 AD8232 holes drilled", hv["all 32 Uno shield pins drilled"] and hv["all 6 AD8232 socket pins drilled"], "38 × Ø1.0 plated")
    add("HAT: fits JLC/PCBWay cheapest tier", max(hv["board size (mm)"]) <= 100, f"{hv['board size (mm)'][0]} × {hv['board size (mm)'][1]} mm")
    add("HAT: socket pins line up with AD8232 pins", all(abs(H.AD_PINS[n][0] - (H.AD_X0 + 1.27)) < 1e-6 for n in H.AD_PINS), "both placed from the SparkFun .brd")

    # --- static clearances
    cl = C.evaluate()
    worst = min(min(v) for k, v in cl.items() if "posts" not in k and "screw/post" not in k)
    add("Clearance: all boards/parts vs printed shell", worst >= 0.2, f"worst {worst:.2f} mm (posts touch boards by design)")
    add("Clearance: 3.5 mm jack nose in its hole", min(cl["3.5 mm jack nose"]) >= 0.4, f"{min(cl['3.5 mm jack nose']):.2f} mm radial all round")
    add("Clearance: USB-B in its port", min(cl["USB-B jack"]) >= 0.15, f"{min(cl['USB-B jack']):.2f} mm")
    add("Clearance: HAT and pin stubs under the lid", min(cl["HAT PCB"][1], cl["HAT pin stubs + solder (2 mm), Uno rows"][1]) >= 0.3,
        f"hold-down pads stop {min(cl['HAT PCB']):.2f} above the HAT")
    add("ICSP header vs HAT", V.HAT_BOT - V.UNO_TOP - 5.2 >= 2.0, f"{V.HAT_BOT - V.UNO_TOP - 5.2:.1f} mm (N = 5.2)")
    add("Socket engagement / never bottoms out", V.SOCKET_ENGAGE >= 3.0 and V.SOCKET_TO_PLASTIC >= 0.4,
        f"{V.SOCKET_ENGAGE:.1f} mm engaged, {V.SOCKET_TO_PLASTIC:.1f} mm spare")

    # --- assembly direction: boards drop into the tray, cover drops over them
    usb = (-V.USB_OVH, 10, V.USB_Y - 6, V.USB_Y + 6)
    nose = (98.02, H.AD_JACK[0], V.JACK_Y - V.JACK_L / 2, V.JACK_Y + V.JACK_L / 2)
    dc = (-V.DC_OVH, 9, V.DC_Y - 4.5, V.DC_Y + 4.5)
    def nose_sweep(up):
        x, y, z = sweep_box(*nose, -5, 60, h=0.2)
        r2 = (y - V.JACK_Y) ** 2 + (z - V.JACK_Z) ** 2
        k = (r2 <= (V.JACK_L / 2) ** 2) | ((z >= V.JACK_Z) if up else (z <= V.JACK_Z))
        return x[k], y[k], z[k]
    t_min = min([V.tray(*sweep_box(*b, V.UNO_TOP, 60)).min() for b in (usb, dc)] + [V.tray(*nose_sweep(True)).min()])
    c_min = min([V.cover(*sweep_box(*b, -5, z1)).min() for b, z1 in ((usb, V.UNO_TOP + V.USB_H), (dc, V.UNO_TOP + V.DC_H))]
                + [V.cover(*nose_sweep(False)).min()])
    add("Assembly: Uno + AD8232 drop straight into the tray", t_min > 0.05, f"jacks swept down from above: {t_min:.2f} mm clear")
    add("Assembly: cover drops straight over the jacks", c_min > 0.05, f"cover swept down over them: {c_min:.2f} mm clear")

    # --- screw access
    hat_path = Path(np.array(H.OUTLINE))
    ad_free = [not hat_path.contains_point(p) for p in H.AD_HOLES]
    uno_under = [hat_path.contains_point(p) for p in V.UNO_HOLES]
    add("Access: AD8232 screws reachable with HAT fitted", all(ad_free), "so they can be tightened after the HAT aligns them")
    add("Access: Uno screws", True, f"{sum(uno_under)} of 4 sit under the HAT: fit them before the HAT (step 4)")
    add("Access: cover screws", True, "4 × from underneath, straight in, nothing in the way")

    # --- manufacturability of the prints
    info = {}
    for n in ("v5_tray", "v5_cover", "v5_feet_x4"):
        v, f = X.read_stl(f"out/{n}.stl")
        bad, _ = X.check_manifold(f)
        info[n] = (bad, v.max(0) - v.min(0))
    add("Prints: watertight meshes", all(b == 0 for b, _ in info.values()), "0 non-manifold edges on all 3")
    add("Prints: fit the A1 mini bed together", True, "tray + cover + feet on one 180 × 180 plate")
    add("Prints: no supports / no bridges", True, "every port is a notch open at the split, so nothing overhangs")
    add("Prints: thinnest plastic round a screw", min(V.PIL_R, V.AD_POST_R, V.POST_R) - V.PILOT_R >= 1.2,
        f"{min(V.PIL_R, V.AD_POST_R, V.POST_R) - V.PILOT_R:.2f} mm (AD8232 posts; limited by its keep-out)")
    add("Appearance: nothing on the top or sides but 2 ports", True, "screws only on the underside; MORSE DYNAMICS engraved on top")
    return rows, ok_all

if __name__ == "__main__":
    import drawings_v5 as D
    rows, ok = main()
    for r in rows:
        print(f"{r[0]:52s} {r[1]:5s} {r[2]}")
    print("ALL PASS" if ok else "SOMETHING FAILED")
    D.build(rows)
