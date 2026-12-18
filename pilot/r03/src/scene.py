"""One continuous game-distance master. Sources are glTF imports in an empty scene."""

from pathlib import Path
import bpy, sys, bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from open_take import D, take, read
import os, json
from math import pi
from mathutils import Vector as V

sys.path.insert(1, str(D.parent / "src"))
from view import stage

fit = os.getenv("FIT03") == "1"
s, rig, acts, hero = take(fit)
guild = read(D.parent / "export/Gilda.glb")
desk = read(D.parent / "export/Banco.glb")
for o in desk:
    if o.parent == None:
        o.location.y += 1.33
rig.rotation_mode = "XYZ"
rig.rotation_euler.z = pi / 2
rig.location = (-2.66, -3.25, 0)
# The actor never leaves R02. Only the camera looks through the open cut edge.
# Reuse the R02 ashlar and floor for a short offstage return behind the actor.
cal = next(o for o in guild if o.name == "Gilda | Calcare")
for name, dy, retain in [
    ("Pavimento", -8.0, lambda x, y, z: z <= 0.00001),
    ("Pareti", -7.5, lambda x, y, z: abs(x) > 3.46 and y < 3.51 and z >= -0.00001),
]:
    o = cal.copy()
    o.data = cal.data.copy()
    s.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    # Discard feet of rear pillars at z=0. They are coplanar with the floor.
    if name == "Pavimento":
        wrong = [
            f
            for f in bm.faces
            if f.normal.z < -0.5 and min(v.co.z for v in f.verts) > -0.0001
        ]
        bmesh.ops.delete(bm, geom=wrong, context="FACES")
    dead = [p for p in bm.verts if not retain(*p.co)]
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    assert len(bm.faces) > 200
    bm.to_mesh(o.data)
    bm.free()
    o.name = "R03 | Estensione camera | " + name
    o.location.y += dy
# Keep the game controller looking towards the desk while the avatar turns.
lights = [
    ((-2.67, 0.31, 4.6), 319, 2.73, (1, 0.79, 0.60)),
    ((2.48, -1.97, 3.31), 148, 3.28, (0.7, 0.79, 1)),
    ((1.78, 3.04, 3.41), 271, 1.53, (0.65, 0.83, 1)),
    ((-1.79, 3.05, 3.36), 230, 1.67, (0.66, 0.86, 1)),
    ((-1.6, -4.64, 3.12), 187, 3.14, (1, 0.87, 0.71)),
]
stage((0.11, -3.14, 1.56), (0.11, 0.36, 1.19), 18, lights)
s.world.color = (0.085, 0.102, 0.136)
for pos, energy in [
    ((0.94, 1.505, 1.42), 9),
    ((-2.88, 2.78, 2.14), 20),
    ((2.88, 2.78, 2.14), 20),
]:
    data = bpy.data.lights.new("Candela", "POINT")
    data.energy = energy
    data.color = (1, 0.38, 0.085)
    data.shadow_soft_size = 0.084
    lamp = bpy.data.objects.new("Candela", data)
    s.collection.objects.link(lamp)
    lamp.location = pos
s.render.resolution_x = 768
s.render.resolution_y = 432
s.render.resolution_percentage = 100
s.camera.name = "Camera | 350 + 45 + 60 cm"
targets = json.loads((D / "proof/targets.json").read_text())
s.frame_set(0)
for k in range(361):
    p = rig.matrix_world @ V(targets[2 * k]["root"])
    s.camera.location = p + V((0.45, -3.50, 1.56))
    s.camera.keyframe_insert("location", frame=k)
for c in s.camera.animation_data.action.fcurves:
    for pt in c.keyframe_points:
        pt.interpolation = "LINEAR"
for label, frame in [
    ("Riposo", 0),
    ("Trasferimento", 48),
    ("Partenza", 57),
    ("Passo", 72),
    ("Svolta a sinistra", 115),
    ("Verso il banco", 188),
    ("Frenata", 282),
    ("Arresto", 297),
    ("Assestamento", 308),
]:
    s.timeline_markers.new(label, frame=frame)
s.frame_set(0)
s.cycles.samples = 6
s.cycles.use_denoising = False
s.render.use_persistent_data = True
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 15
s.render.filepath = "//../frames/f"
rig.hide_render = True
bpy.ops.file.pack_all()
imgs = [im for im in bpy.data.images if im.source == "FILE"]
assert len(imgs) == 63
for im in imgs:
    assert im.packed_file
    im.filepath_raw = "//../../maps/" + im.name.split(".")[0] + ".png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.region_3d.view_perspective = "CAMERA"
            v.region_3d.view_camera_zoom = 4
            v.overlay.show_overlays = False
            v.shading.color_type = "TEXTURE"
            v.shading.light = "STUDIO"
            v.shading.show_cavity = True
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and "_BC" in node.image.name:
            mat.node_tree.nodes.active = node
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(D / "scene" / ("Fit.blend" if fit else "Gilda_Guild15.blend")),
    compress=True,
)
