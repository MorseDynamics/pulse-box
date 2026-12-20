import sys, time
import numpy as np
from skimage.measure import marching_cubes
import enclosure as E

def mesh_sdf(f, lo, hi, h):
    lo = np.array(lo, dtype=np.float64) - 2 * h
    hi = np.array(hi, dtype=np.float64) + 2 * h
    n = np.ceil((hi - lo) / h).astype(int) + 1
    xs = (lo[0] + np.arange(n[0]) * h).astype(np.float32)
    ys = (lo[1] + np.arange(n[1]) * h).astype(np.float32)
    zs = (lo[2] + np.arange(n[2]) * h).astype(np.float32)
    vol = np.empty((n[0], n[1], n[2]), dtype=np.float32)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    for k, zk in enumerate(zs):                      # slab-by-slab keeps memory small
        vol[:, :, k] = f(X, Y, np.full_like(X, zk))
    verts, faces, _, _ = marching_cubes(vol, level=0.0, spacing=(h, h, h))
    verts = (verts + lo).astype(np.float32)
    # weld coincident vertices and drop the zero-area slivers marching cubes leaves behind
    uv, inv = np.unique(verts, axis=0, return_inverse=True)
    faces = inv.reshape(-1)[faces]
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    verts, faces = uv, faces[keep]
    # orient outward: signed volume must be positive
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    vol_signed = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0
    if vol_signed < 0:
        faces = faces[:, ::-1]
        vol_signed = -vol_signed
    return verts.astype(np.float32), faces.astype(np.int64), vol_signed

def check_manifold(faces):
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e.sort(axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return int((counts != 2).sum()), len(counts)

def write_stl(path, verts, faces, name):
    tri = verts[faces]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = (nrm / np.where(ln == 0, 1, ln)).astype(np.float32)
    rec = np.zeros(len(faces), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, tri
    with open(path, "wb") as fh:
        fh.write(name.encode()[:80].ljust(80, b"\0"))
        fh.write(np.uint32(len(faces)).tobytes())
        fh.write(rec.tobytes())

OX, OY, TOP, WT = E.OX, E.OY, E.TOP, E.WALL_TOP
JOBS = {
    "pod_base":     (E.base,      (-OX/2, -OY/2, 0.0), (OX/2, OY/2, WT)),
    "pod_lid":      (E.lid_print, (-OX/2, -OY/2, 0.0), (OX/2, OY/2, E.LID_T + 3.0)),
    "pod_feet_x4":  (E.feet_x4,   (-22.0, -22.0, 0.0), (22.0, 22.0, E.FOOT_H)),
}

if __name__ == "__main__":
    h = float(sys.argv[1]) if len(sys.argv) > 1 else 0.3
    only = sys.argv[2:] or list(JOBS)
    print(E.summary())
    for name in only:
        f, lo, hi = JOBS[name]
        hh = min(h, 0.2) if name == "pod_feet_x4" else h
        t = time.time()
        v, fc, vol = mesh_sdf(f, lo, hi, hh)
        bad, ne = check_manifold(fc)
        path = f"out/{name}.stl"
        write_stl(path, v, fc, name)
        mn, mx = v.min(0), v.max(0)
        print(f"{name}: {len(fc)} tris, non-manifold edges {bad}/{ne}, volume {vol/1000:.1f} cm3, "
              f"bbox {np.round(mx-mn,2)}, {time.time()-t:.1f}s")

# ---------------- 3MF (one Bambu-ready plate: base + lid + cleats) ----------------
import zipfile, io

def _mesh_xml(verts, faces):
    vs = "\n".join(f'<vertex x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/>' for a, b, c in verts.tolist())
    ts = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces.tolist())
    return f"<mesh><vertices>\n{vs}\n</vertices><triangles>\n{ts}\n</triangles></mesh>"

def write_3mf(path, parts):
    """parts: list of (name, verts, faces, (tx, ty)) -- verts already resting on z=0."""
    objs, items = [], []
    for i, (name, v, f, (tx, ty)) in enumerate(parts, start=1):
        objs.append(f'<object id="{i}" type="model" name="{name}">{_mesh_xml(v, f)}</object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}</resources><build>{"".join(items)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)

def read_stl(path):
    raw = np.fromfile(path, dtype=np.uint8)
    n = int(np.frombuffer(raw[80:84].tobytes(), "<u4")[0])
    rec = np.frombuffer(raw[84:84 + 50 * n].tobytes(), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    tri = rec["v"].reshape(-1, 3)
    uv, inv = np.unique(tri, axis=0, return_inverse=True)
    return uv, inv.reshape(-1, 3)

def build_plate():
    parts = []
    layout = {"pod_base": (74, 124), "pod_lid": (74, 50), "pod_feet_x4": (155, 88)}
    for name, (tx, ty) in layout.items():
        v, f = read_stl(f"out/{name}.stl")
        v = v - np.array([(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].min()])
        parts.append((name, v, f, (tx, ty)))
    write_3mf("out/pod_print_plate_A1mini.3mf", parts)
