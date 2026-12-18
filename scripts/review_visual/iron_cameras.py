"""Fixed lab views. No engine capture. One nominal orbit reconstructed from source."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

VIEWS = {
    "detail": ((-3.94, -.98, 3.03), (-4.65, -.02, 2.78), 51),
    # Level arm of 4.20 m, capsule centre at 0.92 m and shoulder offset (0.60, 0.70).
    # Laboratory player stands 2.00 m before the assembly, no lag, pitch or obstacles.
    "orbit": ((.6, -6.20, 1.62), (.6, 0, 1.62), 18),
}
LIGHTS = {
    "diffuse": [((0, -4, 6), (0, 0, 2), 1700, 6, (1, 1, 1)),
                ((-5.8, -2.6, 3.7), (-4.6, 0, 2.78), 280, 3, (1, 1, 1))],
    "raking": [((-7.5, .15, 4), (-4.6, 0, 2.78), 650, 1.25, (1, .77, .52)),
               ((-1.4, -3, 4.1), (-2.5, 0, 2), 1210, 4, (.62, .8, 1)),
               ((4, 2, 4.8), (2, 0, 2.5), 650, 2, (1, .82, .64))],
}


def photograph(path, label, out, quick):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise ValueError("import")
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("Reference")
    s.world.color = (.14, .16, .19)
    s.render.engine = 'CYCLES'
    s.cycles.device, s.cycles.seed = 'CPU', 216
    s.cycles.samples = 4 if quick else 48
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.cycles.sample_clamp_indirect = 2.5
    s.render.resolution_percentage = 40 if quick else 100
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    s.view_settings.view_transform, s.view_settings.exposure = 'AgX', 0
    bpy.ops.object.camera_add()
    cam = s.camera = bpy.context.object
    cam.data.sensor_width = 36
    cam.data.sensor_fit = 'HORIZONTAL'
    for mode, sources in LIGHTS.items():
        for o in s.objects:
            if o.type == "LIGHT":
                o.hide_render = True
        for pos, look, watts, size, tint in sources:
            bpy.ops.object.light_add(type="AREA", location=pos)
            lamp = bpy.context.object
            lamp.data.energy, lamp.data.size, lamp.data.color = watts, size, tint
            lamp.rotation_euler = (Vector(look)-lamp.location).to_track_quat('-Z', 'Y').to_euler()
        for key, (pos, look, lens) in VIEWS.items():
            cam.location, cam.data.lens = pos, lens
            cam.rotation_euler = (Vector(look)-cam.location).to_track_quat('-Z', 'Y').to_euler()
            s.render.filepath = str(out/f"{label}-{mode}-{key}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    a, b, out = [Path(arg).resolve() for arg in args[:3]]
    if out.exists() or any((d/".git/HEAD").exists() or (d/".git").is_file() for d in out.parents):
        raise ValueError("choose a new external output")
    out.mkdir(parents=True)
    for label, src in zip("AB", [a, b]):
        photograph(src, label, out, "--quick" in args)
    (out/"cameras.json").write_text(json.dumps(dict(views=VIEWS, lights=LIGHTS), indent=2)+"\n")
