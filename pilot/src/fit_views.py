"""View the same two shoulders throughout the first half-cycle on the reimported mesh."""

from reimport import *
from bpy_extras.object_utils import world_to_camera_view

s, parts, rig, acts = assets(True)
rig.animation_data.action = acts["Walk"]
stage((0.245, -1.54, 1.345), (0, -0.075, 1.298), 55, neutral)
s.render.resolution_x = 848
s.render.resolution_y = 408
s.render.resolution_percentage = 100
s.render.use_persistent_data = True
observed = {}
pads = bpy.data.objects["Kael | Spalle"]
for f in (1, 7, 13):
    s.frame_set(f)
    dep = bpy.context.evaluated_depsgraph_get()
    # Surround each arm separately to avoid fitting an unnecessarily large aggregate box.
    coords = points(pads, dep)
    for sign in (-1, 1):
        sel = coords[coords[:, 0] * sign > 0]
        n = [
            world_to_camera_view(s, s.camera, V((x, y, z)))
            for x in [sel[:, 0].min(), sel[:, 0].max()]
            for y in [sel[:, 1].min(), sel[:, 1].max()]
            for z in [sel[:, 2].min(), sel[:, 2].max()]
        ]
        a = np.array([v[:2] for v in n])
        assert a.min() > 0.025 and a.max() < 0.975, (f, sign, a)
        observed[f"{f}-{sign}"] = [a.min(0).tolist(), a.max(0).tolist()]
    render(s, B / f"Passo-{f:02d}.png", 848, 408, 6)
(B / "fit_views.json").write_text(json.dumps(observed, indent=2))
