"""Run from pilot/ with blender -b -P src/reimport.py -- [test|compare|film]."""

import sys, os, json, math
from pathlib import Path

sys.path.insert(0, os.path.abspath("src"))
from view import *
import numpy as np
from math import pi, sin, cos

B = P / "proof"
mode = sys.argv[-1]


def read(path):
    s = bpy.context.scene
    old = set(s.objects)
    bpy.ops.import_scene.gltf(
        filepath=str(P / path), bone_heuristic="BLENDER", import_pack_images=True
    )
    return [o for o in s.objects if o not in old and o.name != "Icosphere"]


def place(obs, xyz, yaw=0):
    for o in obs:
        if not o.parent:
            o.rotation_mode = "XYZ"
            o.rotation_euler.z += yaw
            o.location += V(xyz)


def points(o, dep):
    obj = o.evaluated_get(dep)
    v = obj.data.vertices
    p = np.empty(3 * len(v), "f")
    v.foreach_get("co", p)
    return p.reshape(-1, 3) @ np.array(obj.matrix_world.to_3x3()).T + np.array(
        obj.matrix_world.translation
    )


def bounds(obs):
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    p = np.vstack([points(o, dep) for o in obs if o.type == "MESH"])
    return [p.min(0).tolist(), p.max(0).tolist(), np.ptp(p, axis=0).tolist()]


def test(s, parts, rig, acts):
    b = {k: bounds(v) for k, v in parts.items()}
    print("BOUNDS", b, flush=True)
    assert (
        1.77 < b["Kael"][2][2] < 1.82
        and abs(b["Banco"][2][0] - 2.41) < 0.012
        and abs(b["Gilda"][2][0] - 8) < 0.03
    )
    rep = dict(
        bounds_m=b, blender=bpy.app.version_string, joints=len(rig.data.bones), clips={}
    )
    assert len(rig.data.bones) == 17
    assert all(o.find_armature() == rig for o in parts["Kael"] if o.type == "MESH")
    for im in bpy.data.images:
        if im.source == "FILE" and im.name != "Render Result":
            assert im.size[0] > 0 and im.packed_file, im.name
    for o in parts["Kael"]:
        if o.type == "MESH":
            print(
                "M", o.name, o.data.materials[0].name, len(o.data.vertices), flush=True
            )
    sole = next(
        o
        for o in parts["Kael"]
        if o.type == "MESH" and o.data.materials[0].name.startswith("Guardolo")
    )
    face = next(
        o
        for o in parts["Kael"]
        if o.type == "MESH" and o.data.materials[0].name.startswith("Oliva")
    )
    for name, n in [("Idle", 72), ("Walk", 24)]:
        action = acts[name]
        assert int(round(action.frame_range[1] - action.frame_range[0])) == n
        rig.animation_data.action = action
        measurements = []
        heads = []
        X = []
        bones = []
        for i in range(n + 1):
            s.frame_set(i + 1)
            dep = bpy.context.evaluated_depsgraph_get()
            p = points(sole, dep)
            a = points(face, dep)
            if not i:
                ids = [
                    np.where((p[:, 0] * sign > 0) & (p[:, 2] < 0.002))[0]
                    for sign in [1, -1]
                ]
                headid = np.argmax(a[:, 2])
            assert all(len(j) > 12 for j in ids)
            heads.append(a[headid])
            X.append([p[g].mean(0) for g in ids])
            bones.append([np.array(b.matrix) for b in rig.pose.bones])
            measurements.append(
                dict(
                    frame=i + 1,
                    L=X[-1][0].tolist(),
                    R=X[-1][1].tolist(),
                    lowest_z=float(p[:, 2].min()),
                )
            )
        X = np.array(X)
        zmin = min(v["lowest_z"] for v in measurements)
        loop = np.max(np.abs(np.array(bones[0]) - bones[-1]))
        drift = []
        for j in [0, 1]:
            frames = (
                np.arange(j * 12, j * 12 + 13) if name == "Walk" else np.arange(n + 1)
            )
            pp = X[frames, j].copy()
            if name == "Walk":
                pp[:, 1] -= frames * 0.872 / 24
            drift.append(float(np.linalg.norm(pp - pp[0], axis=1).max()))
        rec = dict(
            contact_drift_m=drift,
            min_z_m=zmin,
            head_range_m=np.ptp(heads, 0).tolist(),
            max_pose_closure=float(loop),
            sole_excursion_m=np.ptp(X, 0).tolist(),
        )
        print("POSE", name, rec, flush=True)
        rep["clips"][name] = dict(**rec, samples=measurements)
        assert loop < 0.0002 and max(drift) < 0.01 and zmin > -0.001
        assert max(np.ptp(heads, 0)) > 0.002
        if name == "Walk":
            assert min(np.ptp(X, 0)[:, 2]) > 0.06
    rep["loaded_materials"] = [m.name for m in bpy.data.materials if m.users]
    (B / "test.json").write_text(json.dumps(rep, indent=2))
    rig.animation_data.action = acts["Idle"]
    s.frame_set(1)


def assets(after):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 24
    s.unit_settings.system = "METRIC"
    if after:
        parts = {k: read("export/" + k + ".glb") for k in ("Kael", "Banco", "Gilda")}
        rig = next(o for o in parts["Kael"] if o.type == "ARMATURE")
        acts = {a.name.split("_")[0]: a for a in bpy.data.actions}
        for tr in rig.animation_data.nla_tracks:
            tr.mute = True
        rig.animation_data.action = acts["Idle"]
        s.frame_set(1)
        if mode == "test":
            test(s, parts, rig, acts)
    else:
        with bpy.data.libraries.load(str(P / "before" / "Kael.blend")) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            s.collection.objects.link(o)
        parts = {
            "Kael": dst.objects,
            "Gilda": read("before/Gilda.glb"),
            "Banco": read("before/RegistrationDesk.glb"),
        }
        for o in parts["Gilda"]:
            if "table_oak" in o.name:
                o.hide_render = True
        book = read("before/Ledger.glb")
        place(book, (-0.33, -0.06, 1.05), 7 * pi / 180)
        parts["Banco"] += book
        rig = acts = None
    place(parts["Banco"], (0, 2, 0))
    return s, parts, rig, acts


def composition(parts, rot=pi, pos=(-0.56, 0.36, 0)):
    # Pull desk away from the shelves in the walkable test setup.
    # Static close-ups and dolly use a separate mark with extra space in front.
    place(parts["Banco"], (0, -0.67, 0))
    place(parts["Kael"], pos, rot)


def studio(view, style):
    c, t, l = {
        "Volto": ((0.227, -0.87, 1.663), (0, -0.078, 1.637), 71),
        "Abito": ((0.42, -0.997, 1.34), (0, -0.069, 1.31), 56),
        "Banco": ((0.1, 0.69, 1.899), (-0.143, 1.927, 1.047), 40),
        "Gilda": ((-1.43, 0.198, 2.104), (0.68, 3.38, 1.993), 30),
        "Gioco": ((-0.11, -3.14, 1.56), (-0.11, 0.36, 1.19), 18),
        "Insieme": ((2.29, -3.59, 1.93), (-0.28, 1.73, 1.52), 28),
        "Arredo": ((1.85, -1.7, 2.02), (0, 2, 0.77), 49),
    }[view]
    lights = [
        ((-2.35, -1, 4.27), 341, 3.3, (1, 0.97, 0.94)),
        ((2.68, 0.7, 2.86), 155, 2.5, (0.94, 0.97, 1)),
        ((-0.55, 2.74, 4.12), 210, 2, (1, 0.96, 0.93)),
    ]
    if style == "Radente":
        lights = [
            ((-3.05, t[1] - 0.08, t[2] + 0.83), 304, 0.82, (1, 0.89, 0.76)),
            ((1.07, -2.14, 3.87), 100, 2.8, (0.78, 0.86, 1)),
            ((1.75, 2.98, 3.47), 216, 1.3, (0.92, 0.93, 1)),
        ]
    if style == "Sala":
        lights = [
            ((-2.67, 0.31, 4.6), 319, 2.73, (1, 0.79, 0.6)),
            ((2.48, -1.97, 3.31), 148, 3.28, (0.7, 0.79, 1)),
            ((1.78, 3.04, 3.41), 271, 1.53, (0.65, 0.83, 1)),
            ((-1.79, 3.05, 3.36), 230, 1.67, (0.66, 0.86, 1)),
        ]
    if view in ["Volto", "Abito"] and style == "Diffusa":
        lights = neutral
    if view == "Volto":
        # Small reflector shared by both portraits, including the proxy.
        lights = lights + [((-0.31, -1.62, 1.99), 8, 0.26, (1, 0.99, 0.97))]
    s = stage(c, t, l, lights)
    if style == "Sala":
        s.world.color = (0.085, 0.102, 0.136)
        for loc, watts in [
            ((0.94, 2.175, 1.42), 9),
            ((-2.88, 2.78, 2.14), 20),
            ((2.88, 2.78, 2.14), 20),
        ]:
            d = bpy.data.lights.new("Candela", "POINT")
            d.energy = watts
            d.color = (1, 0.38, 0.085)
            d.shadow_soft_size = 0.084
            o = bpy.data.objects.new("Candela", d)
            s.collection.objects.link(o)
            o.location = loc
    return s


def clear():
    for o in list(bpy.context.scene.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o, do_unlink=True)


if mode == "test":
    s, parts, rig, acts = assets(True)
    composition(parts)
    studio("Gioco", "Sala")
    s.frame_start = 1
    s.frame_end = 73
    s.frame_set(1)
    s.render.resolution_x = 1280
    s.render.resolution_y = 720
    s.render.resolution_percentage = 100
    s.cycles.samples = 24
    s.render.filepath = "//prova.png"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(P / "scene/Prova.blend"))
    render(s, B / "Camera.png", 1024, 576, 6)
    clear()
    place(parts["Kael"], (0, 0, 0), -pi + 0.37)
    render(studio("Insieme", "Sala"), B / "Insieme.png", 1280, 800, 10)
if mode == "compare":
    for after in [True, False]:
        s, parts, rig, acts = assets(after)
        for shot in ["Volto", "Abito", "Banco", "Arredo", "Gilda", "Gioco"]:
            if shot == "Gioco":
                composition(parts, pi if after else 0)
            if shot in ("Banco", "Arredo", "Gilda"):
                for o in parts["Kael"]:
                    o.hide_render = True
            else:
                for o in parts["Kael"]:
                    o.hide_render = False
            if shot == "Volto" and not after:
                place(parts["Kael"], (0, 0, 0), pi)
            if shot == "Gioco" and not after:
                place(parts["Kael"], (0, 0, 0), -pi)
            for style in ["Diffusa", "Radente"]:
                f = B / (shot + "-" + style + ("-B" if after else "-A") + ".png")
                clear()
                studio(shot, style)
                if os.getenv("CACHE_PROOFS") != "1" or not f.exists():
                    render(s, f, 896, 560, 5 if shot not in ("Volto", "Abito") else 9)
