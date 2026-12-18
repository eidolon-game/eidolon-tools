"""Reimport close-up variant. Leave horizontal boot openings out of wall contact counts."""

from pathlib import Path
import sys, bpy, json, numpy as np
from mathutils.bvhtree import BVHTree as BVH

sys.path.insert(0, str(Path(__file__).resolve().parent))
from open_take import D, take, V


def coords(o):
    a = np.empty((len(o.data.vertices), 3), dtype="f")
    o.data.vertices.foreach_get("co", a.ravel())
    return a


def part(key, wall):
    o = bpy.data.objects["Kael | " + key]
    triangles = np.empty((len(o.data.polygons), 3), dtype="i")
    o.data.loops.foreach_get("vertex_index", triangles.ravel())
    pts = coords(o)[triangles]
    mid = pts.mean(axis=1)
    n = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
    mask = (mid[:, 2] > 0.27) & (mid[:, 2] < 0.45)
    if wall:
        mask &= abs(n[:, 2]) < 0.7 * np.linalg.norm(n, axis=1)
    idx, faces = np.unique(triangles[mask], return_inverse=True)
    faces = faces.reshape(-1, 3).tolist()
    assert len(faces) > 100

    def tree(dg):
        return BVH.FromPolygons(
            coords(o.evaluated_get(dg))[idx].tolist(), faces, all_triangles=True
        )

    return tree, len(faces)


report = {}
targets = json.loads((D / "proof/targets.json").read_text())
for fit in [False, True]:
    s, rig, acts, hero = take(fit)
    assert (
        len(rig.data.bones) == 17
        and len([m for m in hero if m.type == "MESH" and m.find_armature() == rig])
        == 17
    )
    cloth, c = part("Panno", False)
    leather, l = part("Cuoio", True)
    rim, r = part("Pelle ingrassata", True)
    rows = []
    for f in range(361):
        s.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        h = cloth(deps)
        b = rig.pose.bones
        err = max(
            (b["Foot." + key].head - V(targets[2 * f]["ankles"][j])).length * 1000
            for j, key in enumerate("LR")
        )
        rows.append((len(h.overlap(leather(deps))), len(h.overlap(rim(deps))), err))
    data = dict(
        triangles=[c, l, r],
        frames=len(rows),
        min_hits=np.min(rows, axis=0)[:2].astype(int).tolist(),
        max_hits=np.max(rows, axis=0)[:2].astype(int).tolist(),
        max_ankle_error_mm=max(a[2] for a in rows),
    )
    print("HEM", fit, data, flush=True)
    report["Fit" if fit else "Guild15"] = data
(D / "proof/hem.json").write_text(json.dumps(report, indent=2))
assert (
    max(report["Fit"]["max_hits"]) == 0 and report["Fit"]["max_ankle_error_mm"] < 0.01
)
