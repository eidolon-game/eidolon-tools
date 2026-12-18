"""Diagnostic cameras in memory only. Do not edit the continuous shot or its lights."""

from pathlib import Path
import bpy, os
from mathutils import Vector as V

D = Path(__file__).resolve().parents[1]
fit = os.getenv("FIT03") == "1"
bpy.ops.wm.open_mainfile(
    filepath=str(D / "scene" / ("Fit.blend" if fit else "Gilda_Guild15.blend")),
    load_ui=False,
)
s = bpy.context.scene
rig = next(o for o in s.objects if o.type == "ARMATURE")
camera = s.camera.copy()
camera.data = camera.data.copy()
camera.animation_data_clear()
s.collection.objects.link(camera)
s.camera = camera
camera.data.lens = 53
s.render.resolution_x = 720
s.render.resolution_y = 480
s.render.threads = 2
s.cycles.samples = 6
s.cycles.use_denoising = os.getenv("OIDN") == "1"
s.render.use_persistent_data = True
for f in [138, 168]:
    s.frame_set(f)
    base = rig.matrix_world @ rig.pose.bones["Root"].head
    for part, offset, z in [
        ("Gambe", (0.20, -1.82, 0.37), 0.368),
        ("Spalle", (-0.48, -1.61, 1.495), 1.266),
    ]:
        if fit and part != "Gambe":
            continue
        # Keep a complementary frontal view of the legs clear of the counter.
        if part == "Gambe":
            offset = (1.61, 0.62, 0.365)
            if f == 168:
                offset = (1.225, 1.22, 0.39)
        camera.location = base + V(offset)
        camera.rotation_euler = (
            (base + V((0, 0, z)) - camera.location).to_track_quat("-Z", "Y").to_euler()
        )
        s.render.filepath = str(D / "proof" / f"{part}-{f}{'-Fit' if fit else ''}.png")
        bpy.ops.render.render(write_still=True)
