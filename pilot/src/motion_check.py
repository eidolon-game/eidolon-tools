"""Measure the 96-frame dolly including the short editorial transition and separate steady walk."""

import bpy, numpy as np, json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

bpy.ops.wm.open_mainfile(
    filepath=str(Path("scene/Movimento.blend").resolve()), load_ui=False
)
s = bpy.context.scene


def obj(key):
    return next(
        o
        for o in s.objects
        if o.type == "MESH"
        and o.data.materials
        and o.data.materials[0].name.startswith(key)
    )


sole, skin, trousers = obj("Guardolo"), obj("Oliva"), obj("Panno")
rig = sole.find_armature()
report = []
for f in range(1, 97):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    shoe = sole.evaluated_get(dg)
    p = np.array([shoe.matrix_world @ v.co for v in shoe.data.vertices])
    arm = rig.matrix_world
    a = BVHTree.FromObject(skin, dg)
    b = BVHTree.FromObject(trousers, dg)
    face = skin.evaluated_get(dg).data.polygons
    hit = sum(face[i].center.z < 1.10 for i, j in a.overlap(b))
    toes = [arm @ rig.pose.bones["Foot." + k].tail for k in ["L", "R"]]
    screen = [
        list(world_to_camera_view(s, s.camera, q))
        for q in toes + [arm @ rig.pose.bones["Head"].tail]
    ]
    report.append(
        dict(
            frame=f,
            lowest_mm=float(p[:, 2].min() * 1000),
            hand_pant_hits=hit,
            ankle_R=list(arm @ rig.pose.bones["Foot.R"].head),
            toes_and_head_ndc=screen,
        )
    )
print(
    "RACCORDO",
    [
        (r["frame"], round(r["lowest_mm"], 2), r["hand_pant_hits"])
        for r in report[11:25]
    ],
)
print(
    "TOTALE",
    sum(r["hand_pant_hits"] for r in report),
    max(abs(r["lowest_mm"]) for r in report[24:]),
)
print(
    "NDC",
    np.min([r["toes_and_head_ndc"] for r in report[24:]], (0, 1)),
    np.max([r["toes_and_head_ndc"] for r in report[24:]], (0, 1)),
)
print("STANCE_R", np.ptp([r["ankle_R"] for r in report[:25]], 0))
Path("proof/motion.json").write_text(json.dumps(report, indent=2))
