"""Reopen the packed master. Check projection, obstacles, floor and garment contacts."""

from pathlib import Path
import bpy, math, json, os
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BVH
from bpy_extras.object_utils import world_to_camera_view

D = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(
    filepath=str(
        D
        / "scene"
        / ("Fit.blend" if os.getenv("FIT03") == "1" else "Gilda_Guild15.blend")
    ),
    load_ui=False,
)
s = bpy.context.scene
assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (0, 359, 24, 1)
(rig,) = [o for o in s.objects if o.type == "ARMATURE"]
cam = s.camera
assert len(rig.data.bones) == 17
assert abs(cam.data.angle_x - math.pi / 2) < 1e-5
clips = {
    a.name: list(map(int, a.frame_range))
    for a in bpy.data.actions
    if a.name.endswith("_Kael")
}
assert clips == {
    k + "_Kael": v
    for k, v in dict(
        Idle=[1, 73],
        Walk=[1, 25],
        Guild15=[0, 360],
        Start=[0, 24],
        Stride=[0, 30],
        TurnLeft90=[0, 90],
        Approach=[0, 75],
        Brake=[0, 45],
    ).items()
}
assert rig.animation_data.action.name == "Guild15_Kael"
assert all(tr.mute for tr in rig.animation_data.nla_tracks)
imgs = [im for im in bpy.data.images if im.source == "FILE"]
assert len(imgs) == 63
for im in imgs:
    assert (
        im.packed_file and min(im.size) > 0 and im.filepath.startswith("//../../maps/")
    )
    assert im.colorspace_settings.name == ("sRGB" if "_BC" in im.name else "Non-Color")
    assert Path(bpy.path.abspath(im.filepath)).is_file()
hero = {
    o.name.split(" | ")[-1]: o
    for o in s.objects
    if o.type == "MESH" and o.find_armature() == rig
}
assert len(hero) == 17
assert abs(s.objects["Banco | Piano"].matrix_world.translation.y - 1.33) < 1e-5
static = [
    o
    for o in s.objects
    if o.type == "MESH" and not o.find_armature() and o.name != "Icosphere"
]
assert len(static) == 32
points = []
faces = []
floor = []
for o in static:
    a = len(points)
    points.extend([o.matrix_world @ x.co for x in o.data.vertices])
    for f in o.data.polygons:
        idx = tuple(i + a for i in f.vertices)
        (faces if max(points[i].z for i in idx) > 0.001 else floor).append(idx)
obstacles = BVH.FromPolygons(points, faces, all_triangles=True)
ground = BVH.FromPolygons(points, floor, all_triangles=True)


def subset(o, mask):
    ar = np.array([list(p.vertices) for p in o.data.polygons])
    idx, tri = np.unique(ar[mask[ar].all(axis=1)], return_inverse=True)
    return o, idx, tri.reshape((-1, 3)).tolist()


def vertices(o):
    co = np.empty((len(o.data.vertices), 3), dtype="f")
    o.data.vertices.foreach_get("co", co.ravel())
    return co


def group(name, fn):
    o = hero[name]
    return subset(o, fn(*vertices(o).T))


def make(parts):
    v = []
    tr = []
    for o, idx, tri in parts:
        tr.extend((np.array(tri) + len(v)).tolist())
        v.extend(cache[o][idx].tolist())
    return BVH.FromPolygons(v, tr, all_triangles=True)


shoes = [
    [
        group(n, lambda x, y, z: (x * q > 0) & (z < 0.4))
        for n in ("Cuoio", "Guardolo", "Costa tinta", "Ottone", "Pelle ingrassata")
    ]
    for q in (1, -1)
]
hands = group("Oliva", lambda x, y, z: z < 1.12)
cuff = group("Cuoio", lambda x, y, z: (abs(x) > 0.25) & (z > 0.88) & (z < 1.08))
other = group("Cuoio", lambda x, y, z: ~((abs(x) > 0.25) & (z > 0.88) & (z < 1.08)))
skin, idx, tr = hands
leather, jdx, tr2 = cuff
skin_z = vertices(skin)[idx, 2][np.asarray(tr)].mean(axis=1)
cuff_z = vertices(leather)[jdx, 2][np.asarray(tr2)].mean(axis=1)
targets = json.loads((D / "proof/targets.json").read_text())
rows = []
h = []
w = []
ndc = []
n_rays = 0
for f in range(361):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    b = rig.pose.bones
    R = rig.matrix_world
    pos = R @ b["Root"].head
    cp = cam.location
    err = 1000 * (cp - pos - V((0.45, -3.50, 1.56))).length
    assert err < 0.005, (f, err, pos, cp)
    cache = {
        o: vertices(o.evaluated_get(dg))
        for n, o in hero.items()
        if n
        in ["Oliva", "Cuoio", "Guardolo", "Costa tinta", "Ottone", "Pelle ingrassata"]
    }
    # Keep the whole actor in view, including the volume outside bone endpoints.
    for o in hero.values():
        e = o.evaluated_get(dg)
        for corner in e.bound_box:
            p = world_to_camera_view(s, cam, e.matrix_world @ V(corner))
            ndc.append(p[:2])
            assert p.z > 0 and 0.01 < p.x < 0.99 and 0.01 < p.y < 0.99
    for name in ["Head", "Chest", "Pelvis", "Foot.L", "Foot.R"]:
        v = R @ b[name].head - cp
        assert obstacles.ray_cast(cp, v.normalized(), v.length)[0] is None
        n_rays += 1
    margin = (
        min(
            obstacles.find_nearest(pos + V((0, 0, 0.42 + 0.04 * i)))[3]
            for i in range(28)
        )
        - 0.42
    )
    feet = [make(parts) for parts in shoes]
    cross = len(feet[0].overlap(feet[1]))
    a = make([hands])
    misplaced = len(a.overlap(make([other])))
    seam = a.overlap(make([cuff]))
    h.extend(skin_z[i] for i, j in seam)
    w.extend(cuff_z[j] for i, j in seam)
    # Downward floor rays at five points inside each planted sole. A grout line
    # may miss an individual point. Each sole must still have real support.
    support = []
    for j, key in enumerate(["Foot.L", "Foot.R"]):
        if not targets[2 * f]["stance"][j]:
            continue
        bone = b[key]
        M = R @ bone.matrix @ bone.bone.matrix_local.inverted()
        contact = 0
        for x, y in [(0, 0), (0, -0.165), (-0.04, -0.075), (0.04, -0.075), (0, 0.035)]:
            p = M @ V((bone.bone.head_local.x + x, y, 0.05))
            q = ground.ray_cast(p, V((0, 0, -1)), 0.2)[0]
            if q and abs(q.z) < 0.008:
                contact += 1
        support.append(contact)
    half = 0
    if f < 360:
        s.frame_set(f, subframe=0.5)
        cache = {
            o: vertices(o.evaluated_get(dg))
            for n, o in hero.items()
            if n
            in [
                "Oliva",
                "Cuoio",
                "Guardolo",
                "Costa tinta",
                "Ottone",
                "Pelle ingrassata",
            ]
        }
        feet = [make(parts) for parts in shoes]
        half = len(feet[0].overlap(feet[1]))
    row = dict(
        f=f,
        boot_pairs_half=half,
        margin_m=margin,
        offset_error_mm=err,
        boot_pairs=cross,
        cuff_pairs=len(seam),
        outside_cuff=misplaced,
        supported_probes=support,
    )
    rows.append(row)
    if f % 60 == 0:
        print(row, flush=True)
d = dict(
    skin_meshes=len(hero),
    other_meshes=len(static),
    images=len(imgs),
    clips=clips,
    markers={m.name: m.frame for m in s.timeline_markers},
    camera_ray_count=n_rays,
    rect=[np.min(ndc, axis=0).tolist(), np.max(ndc, axis=0).tolist()],
    hand_z_rest_m=[float(min(h)), float(max(h))],
    cuff_z_rest_m=[float(min(w)), float(max(w))],
    max_boot_pairs=max(max(i["boot_pairs"], i["boot_pairs_half"]) for i in rows),
    max_other_leather=max(i["outside_cuff"] for i in rows),
    min_support_out_of_5=min(min(i["supported_probes"]) for i in rows),
    max_cam_error_mm=max(i["offset_error_mm"] for i in rows),
    min_capsule_margin_m=min(i["margin_m"] for i in rows),
)
print(d, flush=True)
if os.getenv("READ_ONLY") != "1":
    (
        D / "proof" / ("scene_fit.json" if os.getenv("FIT03") == "1" else "scene.json")
    ).write_text(json.dumps({**d, "rows": rows}, indent=1))
assert min(h) > 0.89 and max(h) < 0.91 and min(w) > 0.89 and max(w) < 0.91
assert d["max_boot_pairs"] == 0 and d["max_other_leather"] == 0
assert d["min_support_out_of_5"] >= 1 and d["min_capsule_margin_m"] > 0.03
