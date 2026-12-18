"""Reimport the exact game bundle for Cycles review and clearance tests."""
import json
from math import pi
from hashlib import sha256
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/creatures"))
from refine_catacomb_armor import import_glb, reset, statistics

bundle, output = (Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:sys.argv.index("--")+3])
output.mkdir(exist_ok=True, parents=True)
manifest = json.loads((bundle/"manifest.json").read_bytes())


def load(name):
    entry = manifest["meshes"][name]
    path = bundle/entry["file"]
    if sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f"{name} checksum")
    before = set(bpy.context.scene.objects)
    import_glb(path)
    obj, = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    if statistics([obj])["triangles"] != entry["triangles"]:
        raise ValueError(name)
    return obj


def light(position, color, watts, size, target):
    bpy.ops.object.light_add(type="AREA", location=position)
    lamp = bpy.context.object
    lamp.data.energy = watts
    lamp.data.color = color
    lamp.data.shape = 'DISK'
    lamp.data.size = size
    lamp.rotation_euler = (Vector(target)-lamp.location).to_track_quat("-Z","Y").to_euler()


def shot(name, origin, aim, lens, samples=48):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=origin)
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = (Vector(aim)-scene.camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera.data.lens = lens
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.seed = 702
    scene.render.resolution_x = 1120
    scene.render.resolution_y = 630
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(output / f"{name}.png")
    scene.view_settings.look = 'AgX - Medium High Contrast'
    bpy.ops.render.render(write_still=True)


if "--court" in sys.argv:
    reset()
    court = load("Court")
    hall = load("Hall")
    hall.rotation_mode = "XYZ"
    hall.rotation_euler.z = pi/2
    hall.location = (-4.75,-1.05,0)
    arch = load("Descent")
    arch.rotation_mode = "XYZ"
    arch.rotation_euler.z = pi
    arch.location = (6.2,-14.5,0)
    bpy.context.view_layer.update()
    for obj, expected in ((hall, (1,0,0)), (arch, (0,1,0))):
        if (obj.matrix_world.to_3x3() @ Vector((0,-1,0)) - Vector(expected)).length > .001:
            raise ValueError("Incorrect approach orientation")
    # Local Blender coordinates for the two facades. Camera towards UE +Y and +X.
    light((3,4,10),(1,.78,.52),4600,7,(-4,-1,2.5))
    light((-1,-8,8),(.56,.73,1),3000,9,(-4,-1,2.5))
    light((-3,1.52,2.86),(1,.53,.24),140,1.35,(-4.6,1.5,1.65))
    light((-3,-4.5,2.43),(1,.42,.21),135,1.4,(-4.6,-4.5,1.5))
    light((6,-11,4.1),(.44,.69,1),680,2,(6,-14.5,1.2))
    shot("square",(5.9,2.0,1.72),(-4.72,-.62,2.26),26,24)
    shot("guild",(-1.14,2.32,1.71),(-4.71,1.54,2),27,24)
    shot("passage",(4.8,-8.36,1.69),(6.2,-14.5,2.1),26,24)
    raise SystemExit(0)

reset()
front = load("Veyr")
toy = load("Toy")
toy.location = (-1.84, -.32, .522)
bpy.ops.mesh.primitive_plane_add(size=30)
ground = bpy.context.object
ground.data.materials.append(next(m for m in front.data.materials if "shale" in m.name))
light((3,-3,5),(1,.64,.34),750,2,(0,0,1.3))
light((-4,-3,3),(.57,.74,1),290,4,(-1,0,1.6))
light((-2.5,-1.2,1.85),(1,.49,.18),50,.45,(-1.9,-.35,.55))
for state in ("before","after"):
    toy.hide_render = state == "before"
    shot(state,(-1.26,-6.22,1.64),(0,-.17,1.77),28)
shot("doorstep",(-1.09,-1.62,1.03),(-1.845,-.31,.815),38)
reset()
shell = load("Catacombs")
# 149 cm by 239 cm, 5 cm sample pitch across the face of the gate.
rays = 0
for i in range(-15,16):
    for j in range(49):
        if shell.ray_cast((i*.0496,-.7,.015+j*.0494),(0,1,0),distance=1.4)[0]:
            raise ValueError(f"Gate obstruction at {i}, {j}")
        rays += 1
print("Gate sample rays",rays,flush=True)
crawler = load("Crawler")
crawler.location = (0,-5,.005)
light((1.7,-6.2,2.77),(1,.56,.27),155,1.6,(0,-5,.68))
light((-1.4,-3.6,2.35),(.34,.58,1),130,1,(0,-5,.5))
light((0,2.34,2.38),(.26,.64,1),245,1.3,(0,-.7,.5))
light((-.83,-1.77,2.57),(1,.47,.16),145,.79,(0,0,1.43))
door = load("Grate")
shot("encounter",(-.81,-7.95,1.02),(.18,-4.58,.84),27,56)
door.hide_render = True
crawler.hide_render = True
shot("unlocked",(-.81,-7.95,1.02),(.18,-4.58,.84),27,56)
crawler.hide_render = False
shot("mandibles",(.61,-6.02,.37),(.01,-5.24,.32),43,56)
