"""Reopen the saved proposal and check passage independently of the placement algorithm."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np


def verify(ok, msg):
    if not ok:
        raise ValueError(msg)


def points(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices])


def rail_test(o, feet, radius):
    # Centre sweep Y=-4.1..+4.1. All rail points are below the lower sphere centre.
    # Projection on XZ makes the path a single circle. Distance to the projected
    # triangles reduces to their edges since the centre is above all triangles.
    p = points(o)
    verify(np.max(np.abs(p[:, 1])) <= 4.1 and np.max(p[:, 2]) < radius + feet, "sweep")
    q = p[:, [0, 2]] - [0., radius + feet]
    a = q[np.array([f.vertices[:] for f in o.data.polygons])]
    v = np.roll(a, -1, axis=1) - a
    t = np.clip(-(a * v).sum(2) / np.maximum((v * v).sum(2), 1e-25), 0, 1)
    return float(np.linalg.norm(a + v * t[:, :, None], axis=2).min() - radius)


def profile(o, end):
    p = points(o)
    section = p[np.abs(p[:, 1] - end) < .00001]
    verify(len(section) > 0, "missing rail profile")
    # Top two vertices of each steel cross section. Ignore UV and shading splits.
    head = np.unique(section[section[:, 2] > .081][:, [0, 2]], axis=0)
    verify(len(head) == 2, "crown samples")
    return head


def inspect(folder):
    report = json.loads((folder / "fit.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str(folder / "R14-placement.blend"), load_ui=False)
    s = bpy.context.scene
    bpy.context.view_layer.update()
    verify(all(i.packed_file for i in bpy.data.images if i.source == "FILE"), "texture")
    verify(s.camera.name == "span" and s.view_settings.exposure == 0, "camera")
    groups = []
    for key, n, expected in zip(("A", "B", "T"), (32, 32, 15), report["B"]["bounds_m"]):
        root = s.objects[key]
        verify(len(root.children) == n and tuple(root.scale) == (1, 1, 1), key)
        group = sorted(root.children, key=lambda a: a.name)
        xyz = np.concatenate([points(o) for o in group])
        verify(np.allclose([xyz.min(0), xyz.max(0)], expected, atol=1e-6, rtol=0), "placement")
        groups.append(group)
    rails = groups[0] + groups[1]
    result = {}
    for feet in (0, .06):
        data = [(rail_test(o, feet, .38), o.name) for o in rails]
        result[f"path_feet_{feet:.2f}m"] = dict(closest_m=min(data)[0], object=min(data)[1],
            below_zero=[name for d, name in data if d < 0],
            steel_clearance_m=min(d for d, name in data if name.startswith("Forged rail")))
    verify(result["path_feet_0.00m"]["closest_m"] < 0 < result["path_feet_0.06m"]["closest_m"],
           "sleepers")
    verify(result["path_feet_0.00m"]["steel_clearance_m"] > 0, "steel")
    # Conservative box of every low member between y=-4.1..4.1. AABB distance in XZ.
    for height in (1.84, 2.10):
        margins = []
        for o in groups[2]:
            p = points(o)
            lo, hi = p.min(0), p.max(0)
            dx = max(0, lo[0], -hi[0])
            dz = max(0, lo[2] - height + .38, .38 - hi[2])
            margins.append(float(np.hypot(dx, dz) - .38))
        result[f"timber_min_box_margin_height_{height:.2f}m"] = min(margins)
        verify(min(margins) > 0, "timber")
    def pair(group):
        return sorted([o for o in group if o.name.startswith("Forged rail")],
                      key=lambda o: points(o)[:, 0].mean())
    verify(len(pair(groups[0])) == len(pair(groups[1])) == 2, "track count")
    for a, b in zip(pair(groups[0]), pair(groups[1])):
        delta = np.abs(profile(a, -.006) - profile(b, 0)).max(0)
        result[a.name + "_abs_delta_x_z_mm"] = (delta * 1000).tolist()
        verify(np.all(delta < .003), "crown mismatch")
    result["mesh_count"] = sum(len(g) for g in groups)
    result["packed_images"] = sum(1 for i in bpy.data.images if i.packed_file)
    result["proxy_names"] = [o.name for g in groups for o in g
                             if o.name.upper().startswith(("UCX_", "UBX_", "USP_", "UCP_"))]
    print("READBACK", json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    inspect(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
