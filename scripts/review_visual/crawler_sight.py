"""R4. Run with Blender on an external R1 GLB. Measure static recovery poses, never edit Game."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

PINS = {
    "scripts/create_first_descent_floor.py": "eb06999a06fca3533fc5b9437bede71285545d05263b39cb651e1a1d7fb2c2c4",
    "Content/Eidolon/Data/Dungeons/abyss_001_authored.json":
        "6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf",
    "Source/Eidolon/EidolonCharacter.cpp": "eaefe6d34e1bd7f8d42e5e33bca43dfa7e2808a2ecf20deaa4f834c979dead06",
}
R1 = "677f7967fb815fdc9b70968380e167d124900d8b6985b0104f4028c8e21f208e"
THROAT = "Exposed throat"
# Separate endpoint studies, NOT a curve to interpolate during the attack.
RECOVERY = {140: (46, -40), 220: (23, 0), 240: (23, 0), 260: (23, 0)}
REFERENCE = {(260, 0): (820, 1, 1), (140, 0): (1419, 1, 1),
             (260, -60): (843, 843, 843), (140, -60): (1484, 1484, 1484),
             (260, -100): (882, 882, 882), (140, -100): (1795, 1795, 1795),
             (260, 100): (894, 825, 0), (140, 100): (1824, 1824, 1824)}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def conv(x, y, z):
    return Vector((y / 100, x / 100, z / 100))


def pivot(p, degrees):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(degrees), 4, 'Z') @ Matrix.Translation(-p)


def geometry(objects):
    points, polygons, exposed, target = [], [], [], []
    for obj in objects:
        start = len(points)
        points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        for poly in obj.data.polygons:
            face = tuple(start + i for i in poly.vertices)
            polygons.append(face)
            flag = obj.data.materials[poly.material_index].name == THROAT
            exposed.append(flag)
            if flag:
                target.extend(points[i] for i in face)
    return BVHTree.FromPolygons(points, polygons), exposed, target


def component(mask):
    """Largest 4-connected visible island in pixels, so scattered specks cannot pass."""
    remaining, largest = set(mask), 0
    while remaining:
        pending, count = [remaining.pop()], 0
        while pending:
            x, y = pending.pop()
            count += 1
            for adjacent in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if adjacent in remaining:
                    remaining.remove(adjacent)
                    pending.append(adjacent)
        largest = max(largest, count)
    return largest


def measure(creature, actor, architecture, camera):
    tree, flags, target = creature
    # A positive depth for every target vertex makes its projected bounds conservative.
    rel = [v-camera for v in target]
    check(rel and min(p.y for p in rel) > 0, "target behind camera")
    xs, ys = zip(*[(480+480*p.x/p.y, 270-480*p.z/p.y) for p in rel])
    alone, pair, full = 0, 0, set()
    for y in range(max(0, math.floor(min(ys))), min(540, math.ceil(max(ys)))):
        for x in range(max(0, math.floor(min(xs))), min(960, math.ceil(max(xs)))):
            ray = Vector(((x+.5-480)/480, 1, (270-y-.5)/480))
            _, _, i, dist = tree.ray_cast(camera, ray)
            if i is None or not flags[i]:
                continue
            alone += 1
            hit = actor.ray_cast(camera, ray)[3]
            if hit is not None and hit <= dist:
                continue
            pair += 1
            hit = architecture.ray_cast(camera, ray)[3]
            if hit is None or hit > dist:
                full.add((x, y))
    return dict(alone=alone, with_body=pair, full=len(full), largest=component(full),
                ratio=round(len(full)/max(1, alone), 5))


def margin(tree, start, end, radius):
    # Sample the axis at <=1 cm. A half-step covers the gap between samples.
    length = (end-start).length * 100
    steps = max(1, math.ceil(length))
    nearest = min(tree.find_nearest(start.lerp(end, i/steps))[3] for i in range(steps+1))
    return round(nearest * 100 - radius - length/(2*steps), 3)


def mesh_pairs(moving, fixed):
    others = [(obj.name, geometry([obj])[0]) for obj in fixed]
    hits = set()
    for obj in moving:
        tree = geometry([obj])[0]
        for name, other in others:
            if tree.overlap(other):
                hits.add((obj.name, name))
    return hits


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    return mat


def setup(game, model):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(game / "scripts"))
    import create_first_descent_floor as floor
    layout, cells, gate = floor.read_layout()
    x, y = floor.center(layout["encounter"], layout["cell_cm"])
    check((x, y) == (1500, 500), "encounter drift")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(model))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    check(len(meshes) == 141 and all(o.parent is None for o in meshes), "unexpected hierarchy")
    for obj in meshes:
        obj.location += conv(x, y, -1)
    wall = material("Neutral test surface", (.18, .18, .18))
    boxes = []

    def box(name, location, size):
        bpy.ops.mesh.primitive_cube_add(size=1, location=conv(*location))
        obj = bpy.context.object
        obj.name = name
        obj.scale = conv(*size)
        obj.data.materials.append(wall)
        boxes.append(obj)
        return obj

    floor.build_shell(layout, cells, box)
    _, gy = floor.center(gate, layout["cell_cm"])
    box("closed gate", (gate[0]*200, gy, 150), (floor.WALL_THICKNESS, 200, 300))
    pawn = box("PrototypeBody", (1240, 500, 96), (65, 65, 160))
    pawn.data.materials[0] = material("Player proxy", (.055, .075, .10))
    boxes.pop()
    bpy.context.view_layer.update()
    # Exclude the walkable floor from obstacle checks. Ground contacts checked separately.
    solid = [o for o in boxes if not o.name.startswith("floor_")]
    return scene, meshes, pawn, geometry(boxes)[0], geometry(solid)[0], conv(x, y, 0)


def setup_render(scene):
    # Diagnostic neutral light with a warm cross-light on the recovery pose. Identical for A/B.
    for pos, watts, rgb in [((1220, 635, 250), 490, (1, .88, .74)),
                            ((1620, 340, 240), 365, (.68, .82, 1))]:
        bpy.ops.object.light_add(type="AREA", location=conv(*pos))
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.color, lamp.data.size = watts, rgb, 1.8
        lamp.rotation_euler = (conv(1450, 500, 85)-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.lens, camera.data.sensor_width = 18, 36
    camera.rotation_euler = (math.pi/2, 0, 0)
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 32, False
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0


def near_pose(center, leg, distal):
    # Left front limb at rest, from make_catacomb_crawler.py:110-118. Z includes -1 cm.
    shoulder = center + Vector((-.36, -.58, 1.12))
    knee = center + Vector((-1, -.28, 1.36))
    ankle = center + Vector((-1.34, -.90, .10))
    swing, pitch = -4, -9
    upper = (pivot(shoulder, swing) @ Matrix.Translation(shoulder)
             @ Matrix.Rotation(math.radians(pitch), 4, 'Y') @ Matrix.Translation(-shoulder))
    # Solve the lower segment on a sphere about the knee, keeping the foot flat.
    rotated = Matrix.Rotation(math.radians(RECOVERY[140][1] + swing), 4, 'Z')
    moved_knee = upper @ knee
    segment = rotated.to_3x3() @ (ankle-knee)
    height = ankle.z - moved_knee.z
    radius = math.sqrt(segment.length_squared - height*height)
    v = segment.xy.normalized() * radius
    moved_ankle = moved_knee + Vector((v.x, v.y, height))
    align = segment.rotation_difference(moved_ankle-moved_knee).to_matrix().to_4x4()
    lower = Matrix.Translation(moved_knee) @ align @ rotated @ Matrix.Translation(-knee)
    foot = Matrix.Translation(moved_ankle) @ rotated @ Matrix.Translation(-ankle)
    check((lower @ knee - moved_knee).length < .0001 and (lower @ ankle - moved_ankle).length < .0001,
          "open joint")
    transforms = {o: upper for o in leg}
    for obj in distal:
        transforms[obj] = lower if obj.name.startswith("Ulna ") else foot
    return transforms


def run(game, model, folder, render):
    for path, digest in PINS.items():
        check(sha256((game/path).read_bytes()).hexdigest() == digest, f"Game drift: {path}")
    check(sha256(model.read_bytes()).hexdigest() == R1, "R1 GLB required, no R2 substitution")
    check(not folder.exists() and game not in folder.parents and model.parent not in folder.parents
          and not any((p/".git").is_file() or (p/".git/HEAD").is_file() for p in folder.parents),
          "choose a fresh directory outside Git and the inputs")
    scene, meshes, pawn, shell, obstacles, center = setup(game, model)
    rest = {o: o.matrix_world.copy() for o in meshes}
    distal = [o for o in meshes if o.name.startswith(("Ulna -1 0", "Ankle -1 0", "Claw -1 0 "))]
    leg = [o for o in meshes if o in distal or o.name.startswith(
        ("Humerus -1 0", "Joint fibre -1 0 ", "Overlapping knee lamella -1 0"))]
    fixed = [o for o in meshes if o not in leg]
    check(len(leg) == 11, "unexpected front leg")
    near = near_pose(center, leg, distal)
    feet = [o for o in meshes if o.name.startswith("Ankle ")]
    check(len(distal) == 5 and len(feet) == 6, "anatomy changed")
    # Original joint from make_catacomb_crawler.py. GLB was lowered by 1 cm for foot contact.
    elbow = center + Vector((-1, -.28, 1.36))
    jaws = [o for o in meshes if o.name.startswith(("Mandible", "Lower tooth"))]
    check(len(jaws) == 12, "unexpected jaw count")
    skull_side = [o for o in meshes if o not in jaws]
    jaw_contacts = mesh_pairs(jaws, skull_side)
    for obj in jaws:
        side = -1 if "-1" in obj.name else 1
        near[obj] = pivot(center + Vector((side * .26, -1.06, .86)), 8 * side)
    original_contacts = mesh_pairs(leg, fixed)
    inner = [o for o in leg if o not in distal]
    old_joint = mesh_pairs(distal, inner)
    endpoints = {}
    results = []
    folder.mkdir(parents=True)
    if render:
        setup_render(scene)
    cases = [(r, d, mode) for r in RECOVERY for d in (-10, -5, 0, 5, 10)
             for mode in ("baseline", "recovery")]
    cases += [(r, d, "baseline") for r, d in REFERENCE if d != 0]
    cases += [(140, d, "rejected") for d in (-10, 0, 10)]
    cases += [(140, d, "drift") for d in range(-10, 11)]
    cases += [(140, 10, "closed")]
    for r, d, mode in cases:
        x = 1500 - math.sqrt(r*r-d*d)
        lock = math.degrees(math.asin(d/r)) if mode == "recovery" else 0.
        yaw, joint = RECOVERY[r] if mode != "baseline" else (0, 0)
        if mode == "rejected":
            yaw, joint = 45, -35
        turn = pivot(center, yaw + lock)
        for o in meshes:
            transform = rest[o]
            if mode == "rejected" and o in distal:
                transform = pivot(elbow, joint) @ transform
            elif r == 140 and ((mode in ("drift", "recovery") and o in near)
                               or (mode == "closed" and o in leg)):
                transform = near[o] @ transform
            o.matrix_world = turn @ transform if mode != "baseline" else transform
        pawn.location = conv(x, 500+d, 96)
        camera = conv(x-350, 545+d, 156)
        bpy.context.view_layer.update()
        if d == 0 and mode == "recovery" and r in (140, 260):
            endpoints[str(r)] = {}
            for obj in meshes:
                delta = Matrix.Translation(-center) @ obj.matrix_world @ rest[obj].inverted() @ Matrix.Translation(center)
                check(abs(delta.to_3x3().determinant()-1) < 1e-5, "non-rigid pose")
                endpoints[str(r)][obj.name] = [list(row) for row in delta]
            if joint:
                changed = mesh_pairs(leg, fixed) - original_contacts
                internal = mesh_pairs(distal, inner) - old_joint
                check(not (changed or internal), "new limb/body intersections")
                check(not mesh_pairs(jaws, skull_side) - jaw_contacts, "new jaw/body intersections")
        check(all(abs(min((o.matrix_world @ v.co).z for v in o.data.vertices)) < .001 for o in feet),
              "ankle contact lost")
        creature = geometry(meshes)
        actor = geometry([pawn])[0]
        data = measure(creature, actor, shell, camera)
        data.update(r_cm=r, lateral_cm=d, mode=mode, lock_deg=round(lock, 5), turn_deg=yaw, elbow_deg=joint,
                    proxy_hits=len(creature[0].overlap(actor)), wall_hits=len(creature[0].overlap(obstacles)),
                    capsule_bound_cm=margin(creature[0], conv(x, 500+d, 42), conv(x, 500+d, 150), 42),
                    camera_bound_cm=margin(obstacles, pawn.location, camera, 12))
        data["jaw_deg_per_side"] = 8 if mode in ("drift", "recovery") and r == 140 else 0
        if mode == "baseline" and (r, d) in REFERENCE:
            check((data["alone"], data["with_body"], data["full"]) == REFERENCE[r, d],
                  f"reference drift: {data}")
        if mode in ("recovery", "drift"):
            check(data["full"] >= 500 and data["ratio"] >= .40 and data["largest"] >= 150,
                  f"insufficient visible area: {data}")
            check(not data["proxy_hits"] and not data["wall_hits"] and data["capsule_bound_cm"] >= 3
                  and data["camera_bound_cm"] > 0, f"clearance failure: {data}")
        if mode == "rejected" and d == -10:
            check(data["proxy_hits"] > 0, "expected knee contact absent")
        if mode == "closed":
            check(data["ratio"] < .40, "closed-jaw control changed")
        results.append(data)
        if render and d == 0 and r in (260, 140) and mode in ("baseline", "recovery"):
            scene.camera.location = camera
            scene.render.filepath = str(folder / f"{r}-{mode}.png")
            bpy.ops.render.render(write_still=True)
    (folder / "pose-deltas.json").write_text(json.dumps(endpoints, indent=2) + "\n")
    report = dict(blender=bpy.app.version_string, glb=R1, game_inputs=PINS, cases=results)
    (folder / "sight.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS: reference, recovery, drift and negative controls.", len(results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    run(args.game.resolve(), args.model.resolve(), args.output.resolve(), args.render)
