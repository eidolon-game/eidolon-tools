"""Private motion check from reimported actions. Scripted dolly has no gameplay dependencies."""

from reimport import *

s, parts, rig, acts = assets(True)
s.render.use_persistent_data = True
s.render.fps = 24
s.cycles.samples = 3
s.frame_end = 96
s.world = bpy.data.worlds.new("Sala")
studio("Insieme", "Sala")
s.cycles.max_bounces = 2
s.cycles.diffuse_bounces = 1
s.render.image_settings.compression = 12
frames = Path(os.environ.get("FRAMES", P / "frames"))
frames.mkdir(exist_ok=True)


def pose(act, fr):
    rig.animation_data.action = acts[act]
    s.frame_set(fr)
    return {
        b.name: (b.location.copy(), b.rotation_quaternion.copy())
        for b in rig.pose.bones
    }


def keypose(f, q):
    for b in rig.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.location, b.rotation_quaternion = q[b.name]
        for prop in ["location", "rotation_quaternion"]:
            b.keyframe_insert(prop, frame=f, group=b.name)


# 24 fps. Twelve frames to enter the gait with a planted right foot.
data = []
for i in range(96):
    if i < 12:
        q = pose("Idle", i + 1)
    elif i < 24:
        a = pose("Idle", i + 1)
        b = pose("Walk", 1)
        u = (i - 12) / 12
        t = u * u * (3 - 2 * u)
        q = {k: (a[k][0].lerp(b[k][0], t), a[k][1].slerp(b[k][1], t)) for k in a}
        # The first stride is authored for the proof scene, never baked into the GLB.
        bones = rig.data.bones
        low = -0.033 * t - 0.011 * sin(pi * u) ** 2
        q["Pelvis"] = (
            bones["Pelvis"].matrix_local.to_3x3().inverted() @ V((0, 0, low)),
            q["Pelvis"][1],
        )
        for side, sign in [("R", -1), ("L", 1)]:
            x = 0.098 * sign
            dy = 0.218 * u**1.8
            hip = V((x, 0, 0.92 + low))
            ank = V(
                (
                    x,
                    dy - (0.436 * t if side == "L" else 0),
                    0.085 + (0.074 * sin(pi * u) ** 2 if side == "L" else 0),
                )
            )
            th = bones["Thigh." + side]
            sn = bones["Shin." + side]
            v = ank - hip
            d = v.length
            v.normalize()
            assert d < th.length + sn.length, (i, d)
            n = V((0, -1, 0))
            pole = (n - v * v.dot(n)).normalized()
            h = (th.length**2 - sn.length**2 + d * d) / (2 * d)
            knee = hip + v * h + pole * math.sqrt(th.length**2 - h * h)
            upper = (
                (th.tail_local - th.head_local)
                .rotation_difference(knee - hip)
                .to_matrix()
            )
            lower = (
                (sn.tail_local - sn.head_local)
                .rotation_difference(ank - knee)
                .to_matrix()
            )
            for bone, R in [
                ("Thigh.", upper),
                ("Shin.", upper.inverted() @ lower),
                ("Foot.", lower.inverted()),
            ]:
                key = bone + side
                basis = bones[key].matrix_local.to_3x3()
                q[key] = (V((0, 0, 0)), (basis.inverted() @ R @ basis).to_quaternion())
    else:
        q = pose("Walk", 1 + (i - 24) % 24)
    data.append(q)
rig.animation_data.action = bpy.data.actions.new("Studio | Idle – Walk")
for i, q in enumerate(data):
    keypose(i + 1, q)
    y = (
        0.95
        - max(0, i - 24) * 0.872 / 24
        + 0.218 * (1 - min(1, max(0, (i - 12) / 12)) ** 1.8)
    )
    rig.location = (-0.58, y, 0)
    rig.keyframe_insert("location", frame=i + 1)
    u = min(i / 24, 1)
    u = u * u * (3 - 2 * u)
    cam = s.camera
    cam.location = (
        0.22 + u * 0.88 + 0.61 * sin(i * pi / 96),
        y - 2.27 - u * 0.83,
        1.58 - 0.36 * u,
    )
    aim = V((-0.54, y - 0.012, 1.41 - 0.49 * u))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 47 - 15 * u
    cam.keyframe_insert("location", frame=i + 1)
    cam.keyframe_insert("rotation_euler", frame=i + 1)
    cam.data.keyframe_insert("lens", frame=i + 1)
s.frame_set(1)
s.render.resolution_percentage = 100
s.render.resolution_x = 704
s.render.resolution_y = 440
s.render.filepath = "//frames/Kael_"
s.cycles.samples = 3
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
if os.getenv("SAVE_FILM") == "1":
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(frames / "Movimento.blend"))
for f in range(1, int(os.getenv("END", 96)) + 1, int(os.getenv("STEP", 1))):
    file = frames / ("Kael_%04d.png" % f)
    if file.exists():
        continue
    s.frame_set(f)
    render(s, file, 704, 440, 3)
