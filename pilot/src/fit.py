"""Measure nonrigid shoulder travel after GLB import. Blender 4.3."""

from pathlib import Path
import bpy, hashlib, json
import numpy as np
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 24
file = Path("export/Kael.glb").resolve()
bpy.ops.import_scene.gltf(filepath=str(file), bone_heuristic="BLENDER")
rig = next(o for o in sc.objects if o.type == "ARMATURE")
pad = bpy.data.objects["Kael | Spalle"]
for tr in rig.animation_data.nla_tracks:
    tr.mute = True


def vertices(obj):
    co = np.empty(3 * len(obj.data.vertices), dtype="f")
    obj.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(float)


base = vertices(pad)
idx = np.empty(len(pad.data.edges) * 2, dtype="i")
pad.data.edges.foreach_get("vertices", idx)
e = idx.reshape(-1, 2)


def lengths(v):
    return np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)


L = lengths(base)
result = {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "clips": {}}
for action in bpy.data.actions:
    rig.animation_data.action = action
    rows = []
    for f in range(1, int(action.frame_range[1]) + 1):
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        cur = vertices(pad.evaluated_get(deps))
        r = lengths(cur) / L
        row = dict(frame=f, min_edge_ratio=float(min(r)), max_edge_ratio=float(max(r)))
        assert np.isfinite(r).all() and min(r) > 0.01
        for sign, side in [(1, "L"), (-1, "R")]:
            arm = rig.pose.bones["Arm." + side]
            T = np.array(arm.matrix @ arm.bone.matrix_local.inverted())
            rigid = base @ T[:3, :3].T + T[:3, 3]
            d = np.linalg.norm(cur - rigid, axis=1) * 1000
            region = base[:, 0] * sign > 0
            lip = d[region & (base[:, 2] < 1.38)]
            crown = d[region & (base[:, 2] > 1.44)]
            row[side] = dict(
                hem_max_mm=float(max(lip)), crown_avg_mm=float(np.mean(crown))
            )
            assert max(lip) < 0.01
        rows.append(row)
    result["clips"][action.name] = rows
    print(
        action.name,
        "max means",
        *[round(max(v[s]["crown_avg_mm"] for v in rows), 3) for s in ["L", "R"]],
        "edge range",
        min(v["min_edge_ratio"] for v in rows),
        max(v["max_edge_ratio"] for v in rows),
        flush=True,
    )
Path("proof/fit.json").write_text(json.dumps(result, indent=2))
