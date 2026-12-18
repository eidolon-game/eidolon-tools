import bpy
from mathutils import Vector as V
import os
from pathlib import Path

P = Path.cwd()


def stage(cam, aim, lens, lights, exposure=0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 6
    s.cycles.max_bounces = 2
    s.cycles.use_denoising = os.getenv("OIDN") == "1"
    s.cycles.use_adaptive_sampling = False
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.render.threads_mode = "FIXED"
    s.render.threads = 4
    s.cycles.use_light_tree = False
    s.cycles.use_animated_seed = False
    if not s.world:
        s.world = bpy.data.worlds.new("Studio")
    s.world.color = (0.20, 0.22, 0.26)
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = exposure

    def add(name, d, p, t):
        o = bpy.data.objects.new(name, d)
        s.collection.objects.link(o)
        o.location = p
        o.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler()
        return o

    c = bpy.data.cameras.new("Ottica")
    c.lens = lens
    c.clip_start = 0.01
    c.sensor_width = 36
    s.camera = add("Camera", c, cam, aim)
    for j, (pos, power, size, col) in enumerate(lights):
        l = bpy.data.lights.new("Area", "AREA")
        l.shape = "DISK"
        l.energy = power
        l.size = size
        l.color = col
        add("Area", l, pos, aim)
    return s


def render(s, f, w, h, samples):
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = 100
    s.cycles.samples = samples
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.filepath = str(f)
    bpy.ops.render.render(write_still=True)


neutral = [
    ((-1.4, -2.1, 3.3), 150, 1.65, (1, 0.89, 0.76)),
    ((2, -1, 2.1), 78, 1.5, (0.72, 0.84, 1)),
    ((0.9, 1, 2.5), 165, 1.1, (1, 0.77, 0.53)),
]
