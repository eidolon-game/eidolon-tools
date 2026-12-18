"""Render only the reimported strike and its ground plane, never the runtime."""
from pathlib import Path
import json
from hashlib import sha256
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refine_catacomb_armor import reset, import_glb

directory, output = [Path(arg).resolve() for arg in sys.argv[sys.argv.index("--")+1:]]
output.mkdir(parents=True,exist_ok=False)
reset()
scene=bpy.context.scene
scene.render.fps=60
path=directory/"SK_CrawlerStrike.glb"
if sha256(path.read_bytes()).hexdigest() != json.loads((directory/"rig.json").read_text())["sha256"]:
    raise ValueError("Unverified GLB")
body, = [m for m in import_glb(path).values() if m.find_armature()]
bpy.ops.mesh.primitive_plane_add(size=100, location=(0,0,-.001))
slate=bpy.data.materials.new("Studio floor")
slate.diffuse_color=(.041,.048,.054,1)
bpy.context.object.data.materials.append(slate)
aim=Vector((0,-.19,.315))
for pos, energy, color, radius in [((-1.7,-.9,1.6),58,(1,.64,.40),1.14),
                                    ((.7,.95,1.3),80,(.46,.70,1),.85),
                                    ((.30,-1.2,.46),14,(1,.85,.71),.6)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    obj=bpy.context.object
    obj.data.energy=energy
    obj.data.color=color
    obj.data.size=radius
    obj.rotation_euler=(aim-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(.63,-1.69,.51))
scene.camera=bpy.context.object
scene.camera.rotation_euler=(aim-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.lens=38
scene.render.engine="CYCLES"
scene.cycles.seed=702
scene.cycles.max_bounces=3
scene.cycles.use_denoising=False
scene.render.resolution_percentage=100
scene.render.use_persistent_data=True
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.resolution_x,scene.render.resolution_y=768,432
scene.cycles.samples=12
for f in range(1,110,2):
    scene.frame_set(f-1)
    scene.render.filepath=str(output/f"review{f//2:03d}.png")
    bpy.ops.render.render(write_still=True)
scene.cycles.samples=36
scene.render.resolution_x,scene.render.resolution_y=1120,630
for f,label in ((1,"rest"),(29,"windup"),(34,"strike")):
    scene.frame_set(f-1)
    scene.render.filepath=str(output/f"{label}.png")
    bpy.ops.render.render(write_still=True)
