"""Measure nondegeneracy and orientation of the flexing knee and shoulder panels."""

from pathlib import Path
import os, sys, bpy, json, numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from open_take import D, take

fit = os.getenv("FIT03") == "1"
s, rig, acts, hero = take(fit)


def points(o):
    a = np.empty((len(o.data.vertices), 3), dtype="f")
    o.data.vertices.foreach_get("co", a.ravel())
    return a.astype(float)


def normals(p, idx):
    a, b, c = np.moveaxis(p[idx], 1, 0)
    return np.cross(b - a, c - a)


report = {}
for m, low, high, stride in [("Panno", 0.35, 0.67, 1), ("Spalle", 1.33, 1.52, 3)]:
    o = bpy.data.objects["Kael | " + m]
    co = points(o)
    tri = np.empty((len(o.data.polygons), 3), dtype="i")
    o.data.loops.foreach_get("vertex_index", tri.ravel())
    z = co[tri, 2].mean(axis=1)
    tri = tri[(z >= low) & (z <= high)]
    rest = normals(co, tri)
    areas = np.linalg.norm(rest, axis=1)
    assert np.min(areas) > 0
    rest = rest / areas[:, None]
    refs = {}
    for g in o.vertex_groups:
        b = rig.pose.bones[g.name]
        weights = np.zeros(len(co))
        for v in o.data.vertices:
            for a in v.groups:
                if a.group == g.index:
                    weights[v.index] = a.weight
        w = weights[tri].mean(axis=1)
        if w.max() > 0:
            refs[g.name] = (w, b.bone.matrix_local.inverted())
    assert np.max(abs(sum(w for w, _ in refs.values()) - 1)) < 0.00001
    rows = []
    for f in range(0, 361, stride):
        s.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        q = points(o.evaluated_get(deps))
        n = normals(q, tri)
        ar = np.linalg.norm(n, axis=1)
        # Compare with rest normals rotated by the weighted skin transforms.
        ref = sum(
            (rest @ np.array((rig.pose.bones[k].matrix @ inv).to_3x3()).T) * w[:, None]
            for k, (w, inv) in refs.items()
        )
        dot = np.einsum("ij,ij->i", n, ref) / (np.linalg.norm(ref, axis=1) * ar)
        assert np.isfinite(dot).all()
        ratio = ar / areas
        rows.append(
            dict(
                f=f,
                area_min=float(ratio.min()),
                area_max=float(ratio.max()),
                dot_min=float(dot.min()),
                reversed=int((dot <= 0).sum()),
            )
        )
    d = dict(
        triangles=len(tri),
        frames=len(rows),
        min_area_ratio=min(v["area_min"] for v in rows),
        max_area_ratio=max(v["area_max"] for v in rows),
        min_dot=min(v["dot_min"] for v in rows),
        max_reversed=max(v["reversed"] for v in rows),
    )
    print(m, d, flush=True)
    report[m] = dict(**d, rows=rows)
(D / "proof" / ("fabric_fit.json" if fit else "fabric.json")).write_text(
    json.dumps(report, indent=1)
)
assert all(
    d["max_reversed"] == 0 and d["min_area_ratio"] > 0.05 for d in report.values()
)
