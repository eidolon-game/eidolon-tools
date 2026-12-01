"""Build the original quarry kit and stage its GLBs on the floor-21 dimensions."""

import argparse
from hashlib import sha256
import json
from math import cos, pi, sin, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "scripts/creatures"))
from make_mine_borer import closed_form, material
from refine_catacomb_armor import bounds, check_tangent_channels, import_glb, mesh_object, render, reset, statistics
from refine_riftroot_tangle import pbr

BORER = TOOLS / "previews/lost-mines/mine-borer/MineBorer.glb"
ASSETS = ("QuarryCutWall", "QuarryTimberSet", "QuarryRailSection")
DEFAULT_LAYOUT = TOOLS.parent / "eidolon-game/Content/Eidolon/Data/Dungeons/abyss_021_authored.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def layered_block(name, y0, y1, z0, z1, rock, edge, seed):
    """Model a quarry bed with irregular shelves and recessed tool marks."""
    columns, rows = 39, 10
    count = columns * rows
    verts, faces, uv = [], [], []
    depth = .23 + .13 * sin(seed * 2.0)
    for back in (False, True):
        for row in range(rows):
            v = row / (rows - 1)
            for column in range(columns):
                u = column / (columns - 1)
                y = y0 + (y1 - y0) * u
                y += (.017 * sin(v * 7 + seed + u * 7) + .033 * sin(v * 2 + seed)) * sin(pi * v) * sin(pi * u)
                z = z0 + (z1 - z0) * v
                z += (.049 * sin(y * 3 + seed) + .015 * sin(y * 18 + seed + v)) * sin(pi * u)
                z = min(z, 4.70)
                grain = noise.noise(Vector((seed, y * 12.4, z * 20.0)))
                beds = sin(z * 45 + 1.43 * noise.noise(Vector((seed, y * 2.6, z * 6.6))))
                chisels = max(0.0, cos(y * 41.0 + .8 * sin(z * 8 + seed))) ** 6
                chip = max(0.0, noise.noise(Vector((seed * 2, y * 45, z * 40))) - .25)
                x = (.94 if back else max(.025, depth + .11 * grain + .048 * beds
                                          + .034 * chisels + .085 * chip - .094 * sin(v * pi)))
                verts.append((x, y, z))
                uv.append(((y - y0) * .67, (z - z0) * .89 + (seed % 3) / 3))
    per_face = (columns - 1) * (rows - 1)
    for sheet in (0, 1):
        for row in range(rows - 1):
            for column in range(columns - 1):
                point = row * columns + column + sheet * count
                face = (point, point + 1, point + 1 + columns, point + columns)
                faces.append(tuple(reversed(face)) if sheet == 0 else face)
    perimeter = (list(range(columns)) + [row * columns + columns - 1 for row in range(1, rows)]
                 + list(range(count - 2, count - columns - 1, -1))
                 + [row * columns for row in range(rows - 2, 0, -1)])
    for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
        faces.append((a, b, b + count, a + count))
    obj = mesh_object(name, verts, faces, uv, rock)
    obj.data.materials.append(edge)
    uvlayer = obj.data.uv_layers.active
    for face in obj.data.polygons:
        face.use_smooth = face.index < per_face
        if face.index >= per_face * 2:
            face.material_index = 1
            fraction = (face.index - per_face * 2) / len(perimeter)
            for i, loop in enumerate(face.loop_indices):
                uvlayer.data[loop].uv = (fraction + (i in (1, 2)) / len(perimeter), float(i >= 2))
    return obj


def wall():
    rock = material("Blue-grey quarry shale", (.168, .169, .153), .69, "ore", 241)
    dark = material("Water and iron stained bedding", (.091, .099, .085), .65, "ore", 267)
    edge = material("Fresh tool-fractured sandstone", (.222, .177, .117), .79, "ore", 281)
    rng = random.Random(558)
    levels = (.008, .35, .61, .96, 1.29, 1.75, 2.07, 2.50, 2.66, 3.09, 3.48, 3.81, 4.18, 4.70)
    for layer, (base, top) in enumerate(zip(levels, levels[1:])):
        splits = (-.004, 1.29 + rng.uniform(-.36, .25), 2.60 + rng.uniform(-.31, .30), 4.002)
        for fragment, (start, end) in enumerate(zip(splits, splits[1:])):
            segment = layer * 3 + fragment
            layered_block(f"Quarry bed {layer + 1:02} fragment {fragment + 1}",
                          start + .0025, end - .0025, base, top - .014,
                          dark if segment % 5 == 0 else rock, edge, 17 + segment * .31)
    # Close the cavity behind the individual faces so bedding gaps reveal a darker bed.
    beam("Dark bedding behind the quarried faces", (.782, 0, 2.32), (.782, 4, 2.32),
         .142, 2.28, dark, 259)


def hewn_member(name, control, surface, seed):
    return closed_form(name, [(*point, w, d) for point, w, d in control],
                       surface, None, seed, flatness=.32, relief=.093, steps=12, sides=28)


def beam(name, start, end, width, depth, surface, seed):
    a, b = Vector(start), Vector(end)
    points = [(a, .91 * width, .93 * depth), (a.lerp(b, .15), width, depth),
              (a.lerp(b, .62), .97 * width, 1.04 * depth), (b, .86 * width, .90 * depth)]
    return hewn_member(name, points, surface, seed)


def timber():
    oak = pbr("Water-darkened hewn oak", (.129, .061, .025), root=True)
    iron = material("Forged support straps", (.088, .064, .046), .63, "ore", 318)
    iron.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .64
    for sign in (-1, 1):
        x = sign * 4.72
        beam(f"Standing hewn post {sign}", (x, 0, .018), (x - sign * .16, .069, 4.47), .24, .21, oak, 71 + sign)
        beam(f"Diagonal shoulder brace {sign}", (x - sign * .12, -.02, 3.24),
             (x - sign * 1.10, .012, 4.34), .133, .118, oak, 82 + sign)
        for z in (.28, 2.78, 4.08):
            beam(f"Wrapped iron collar {sign} {z}", (x - sign * .10 * z / 4, 0, z - .060),
                 (x - sign * .10 * z / 4, 0, z + .060), .247, .230, iron, 53 + z)
        for side in (-1, 1):
            beam(f"Upset brace pin {sign} {side}", (x - sign * .49 + side * .075, -.084, 3.83),
                 (x - sign * .49 + side * .075, -.258, 3.83), .041, .043, iron, 73 + side)
    hewn_member("Cross-canopy beam", (((-4.95, 0, 4.47), .23, .22), ((-2.24, .036, 4.46), .25, .22),
                                   ((.17, .071, 4.39), .23, .24), ((2.76, .040, 4.43), .25, .23),
                                   ((4.92, .025, 4.49), .22, .20)), oak, 91)


def rail_steel(name, x, metal, polished):
    profile = ((-.061, -0.004), (.061, -0.004), (.061, .011), (.019, .019), (.013, .047),
               (.046, .054), (.047, .077), (.037, .085), (-.038, .085), (-.047, .077),
               (-.046, .054), (-.013, .047), (-.019, .019), (-.061, .011))
    verts, faces, uv = [], [], []
    rings, spokes = 41, len(profile)
    for step in range(rings):
        y = 4 * step / (rings - 1)
        bow = .009 * sin(.78 * y) + .0016 * sin(y * 14 + x)
        for index, (dx, z) in enumerate(profile):
            verts.append((x + bow + dx, y, z + .0018 * sin(y * 16 + index * 3)))
            uv.append((index / spokes, y / 2.1))
            if step:
                here = step * spokes + index
                following = step * spokes + (index + 1) % spokes
                faces.append((here - spokes, here, following, following - spokes))
    for row in (0, rings - 1):
        end = row * spokes
        pieces = list(range(end, end + spokes))
        if row:
            pieces.reverse()
        faces.append(tuple(pieces))
    obj = mesh_object(name, verts, faces, uv, metal)
    obj.data.materials.append(polished)
    layer = obj.data.uv_layers.active
    for face in obj.data.polygons:
        if face.index < (rings - 1) * spokes:
            if face.index % spokes in (6, 7, 8):
                face.material_index = 1
            if face.index % spokes == spokes - 1:
                for loop in face.loop_indices:
                    if obj.data.loops[loop].vertex_index % spokes == 0:
                        layer.data[loop].uv.x = 1.0
        else:
            for loop in face.loop_indices:
                dx, z = profile[obj.data.loops[loop].vertex_index % spokes]
                layer.data[loop].uv = (.5 + dx * 7, .12 + z * 8)


def rails():
    sleeper = pbr("Worn embedded oak sleepers", (.124, .069, .031), root=True)
    metal = material("Oxidized wrought rail", (.096, .060, .034), .62, "ore", 611)
    polished = material("Wheel-polished rail crown", (.199, .202, .203), .39, "chitin", 612)
    for mat, value in ((metal, .58), (polished, .76)):
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = value
    for rail in (-.73, .73):
        rail_steel(f"Forged rail {rail:+.2f}", rail, metal, polished)
    for index, y in enumerate((.28, .99, 1.71, 2.49, 3.21, 3.82)):
        beam(f"Split oak sleeper {index + 1}", (-1.24, y - .031, -.018),
             (1.25, y + .045 * sin(index + 1), -.018), .115, .063, sleeper, 27 + index)
        for x in (-.81, -.65, .65, .81):
            beam(f"Square rail spike {index + 1} {x}", (x, y + .006, .004),
                 (x + .004, y + .010, .053), .018, .015, metal, 53 + index)


BUILDERS = dict(zip(ASSETS, (wall, timber, rails)))


def author(directory, name):
    reset()
    BUILDERS[name]()
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and any(len(face.vertices) > 4 for face in obj.data.polygons):
            tri = obj.modifiers.new("Triangulate cap UVs", "TRIANGULATE")
            tri.keep_custom_normals = True
    path = directory / f"{name}.glb"
    assert "FINISHED" in bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB",
                                                  export_apply=True, export_tangents=True)
    tangent_count = check_tangent_channels(path)
    reset()
    meshes = list(import_glb(path).values())
    stats = statistics(meshes)
    lo, hi = bounds(meshes)
    assert tangent_count > 0
    if name == "QuarryCutWall":
        assert lo.x >= 0 and hi.x < 1 and 3.98 < hi.y - lo.y < 4.03 and 4.62 < hi.z < 4.74, (lo, hi)
    elif name == "QuarryTimberSet":
        assert 9.70 < hi.x - lo.x < 10.0 and 4.50 < hi.z < 4.73, (lo, hi)
    else:
        assert hi.z < .092 and 3.97 < hi.y - lo.y < 4.03, (lo, hi)
    return {"asset": name, "path": path.name, "sha256": digest(path),
            "bounds_min_m": list(lo), "bounds_max_m": list(hi), "meshes": stats["mesh_objects"],
            "triangles": stats["triangles"], "normal_mapped_primitives": tangent_count}


def meshes_added(path):
    prior = set(bpy.context.scene.objects)
    assert "FINISHED" in bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    return [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj not in prior]


def instances(template, translation, angle=0, y_scale=1, overhead=False, z_scale=1):
    basis = Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((1, y_scale, z_scale, 1))
    if overhead:
        basis = Matrix.Rotation(-pi / 2, 4, "Y") @ basis
    world = Matrix.Translation(Vector(translation)) @ basis
    for ref in template:
        obj = ref.copy()
        obj.data = ref.data
        bpy.context.collection.objects.link(obj)
        obj.matrix_world = world @ ref.matrix_world


def quarry_floor(surface):
    verts, faces, uv = [], [], []
    nx, ny = 101, 171
    for row in range(ny):
        y = 20 * row / (ny - 1)
        for column in range(nx):
            x = -7 + 14 * column / (nx - 1)
            field = noise.noise(Vector((x * 2.9, y * 2.2, .71)))
            chips = noise.noise(Vector((x * 61, y * 67, 5.07)))
            rut = max(0, 1 - 8 * min(abs(x - .66), abs(x + .66)))
            z = .041 * field + .021 * chips - .029 * rut - .015
            verts.append((x, y, z))
            uv.append((.49 * x, .51 * y))
            if row and column:
                n = row * nx + column
                faces.append((n - nx - 1, n - nx, n, n - 1))
    obj = mesh_object("Uneven gallery tread", verts, faces, uv, surface)
    for face in obj.data.polygons:
        face.use_smooth = True


def loose_shale(surface):
    rng = random.Random(1594)
    verts, faces, uv = [], [], []
    sites = [(rng.choice((-1, 1)) * rng.uniform(.87, 1.48), rng.uniform(0, 20)) for _ in range(500)]
    sites.extend((rng.uniform(-4.83, 4.83), rng.uniform(0, 20)) for _ in range(140))
    for x, y in sites:
        radius = rng.uniform(.027, .093)
        width = rng.uniform(.49, .85)
        points = rng.randrange(5, 8)
        seam = rng.uniform(0, tau)
        profile = [(seam + tau * (k + rng.uniform(-.22, .22)) / points, radius * rng.uniform(.64, 1.1))
                   for k in range(points)]
        base = len(verts)
        for top in (0, 1):
            for angle, extent in profile:
                z = rng.uniform(.008, .041) if top else -.028
                verts.append((x + cos(angle) * extent * (.79 if top else 1), y + sin(angle) * extent * width, z))
                uv.append((x * .71 + cos(angle) * extent, y * .72 + sin(angle) * extent + top * .041))
        for k in range(points):
            following = (k + 1) % points
            faces.append((base + k, base + following, base + points + following, base + points + k))
        faces.append(tuple(base + points + k for k in range(points)))
    mesh_object("Angular shale chips along old tracks", verts, faces, uv, surface)


def light(name, location, watt, color, size=None, target=None):
    data = bpy.data.lights.new(name, "AREA" if size else "POINT")
    data.energy, data.color = watt, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    if size:
        data.size = size
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    else:
        data.shadow_soft_size = .19


def lantern(name, centre, metal, flame):
    x, y, z = centre
    beam(f"{name} iron base", (x, y, z - .148), (x, y, z - .112), .098, .087, metal, 20)
    beam(f"{name} iron crown", (x, y, z + .099), (x, y, z + .142), .090, .082, metal, 24)
    for dx in (-.072, .072):
        for dy in (-.063, .063):
            beam(f"{name} narrow cage bar {dx} {dy}", (x + dx, y + dy, z - .120),
                 (x + dx, y + dy, z + .108), .012, .012, metal, 33)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(x, y, z - .020))
    bulb = bpy.context.object
    bulb.name = f"{name} wick"
    bulb.scale = (.034, .032, .077)
    bulb.data.materials.append(flame)


def read_gallery(path):
    source = json.loads(path.read_text(encoding="utf-8"))
    if source["id"] != "abyss_021":
        raise ValueError("The quarry study uses the authored layout of Abyss floor 21.")
    size = source["cell_cm"] / 100
    gallery = source["gallery"]
    x0, x1 = gallery["minimum"][0] * size, (gallery["maximum"][0] + 1) * size
    centre = source["anchors_cm"]["borer_spawn"][1] / 100
    sides = (gallery["minimum"][1] * size - centre, (gallery["maximum"][1] + 1) * size - centre)
    recesses = {}
    for box in source["recesses"]:
        start = box["minimum"][0] * size - x0
        end = (box["maximum"][0] + 1) * size - x0
        left = box["minimum"][1] < gallery["minimum"][1]
        edge = (box["minimum"][1] if left else box["maximum"][1] + 1) * size - centre
        recesses[-1 if left else 1] = (start, end, edge)
    if x1 - x0 != 20 or sides != (-5, 5) or source["height_cm"] != 470:
        raise ValueError("The camera study is laid out for the current 20 × 10 × 4.70 m gallery.")
    if set(recesses) != {-1, 1} or any(start % 4 or end - start != 4 for start, end, _ in recesses.values()):
        raise ValueError("The gallery study uses one four-meter recess on each wall.")
    return recesses, source["anchors_cm"]["borer_spawn"][0] / 100 - x0


def preview_scene(directory, samples, layout):
    recesses, borer_y = read_gallery(layout)
    reset()
    templates = {name: meshes_added(directory / f"{name}.glb") for name in ASSETS}
    for i in range(5):
        y = i * 4
        right = recesses[1][2] if y == recesses[1][0] else 5
        left = recesses[-1][2] if y == recesses[-1][0] else -5
        instances(templates["QuarryCutWall"], (right, y, 0))
        instances(templates["QuarryCutWall"], (left, y + 4, 0), pi)
        for x in (-2.35, 2.50, 7.35):
            instances(templates["QuarryCutWall"], (x, y, 4.48), overhead=True, z_scale=1.04)
        instances(templates["QuarryRailSection"], (0, y, 0))
    left_start, left_end, left_edge = recesses[-1]
    right_start, right_end, right_edge = recesses[1]
    for x, y, direction, length in ((left_edge, left_start, -pi / 2, -5 - left_edge),
                                   (-5, left_end, pi / 2, -5 - left_edge),
                                   (5, right_start, -pi / 2, right_edge - 5),
                                   (right_edge, right_end, pi / 2, right_edge - 5)):
        instances(templates["QuarryCutWall"], (x, y, 0), direction, length / 4)
    for x in (-1, 5):
        instances(templates["QuarryCutWall"], (x, 20, 0), pi / 2)
    instances(templates["QuarryCutWall"], (1, 20, 2.69), pi / 2, .5, z_scale=.43)
    instances(templates["QuarryCutWall"], (1.3, 21.72, 0), pi / 2, .65)
    for y in (.63, 8.81, 16.77, 19.48):
        instances(templates["QuarryTimberSet"], (0, y, 0))
    for meshes in templates.values():
        for ref in meshes:
            bpy.data.objects.remove(ref, do_unlink=True)
    bed = material("Saturated quarry shale and compacted grit", (.095, .086, .057), .68, "ore", 775)
    quarry_floor(bed)
    gate_iron = material("Black iron of the inner gate", (.055, .049, .039), .59, "ore", 491)
    dark = material("Dark unlit bed beyond the cut", (.029, .028, .023), .77, "ore", 691)
    for side in (-1, 1):
        beam(f"Continuous stone behind the wall seams {side}", (side * 7.79, 0, 2.45),
             (side * 7.79, 22.30, 2.45), .27, 2.78, dark, 168 + side)
    for x in (-2.9, 2.9):
        beam(f"Dark continuation beyond the gate {x}", (x - 3.1, 23.00, 2.48),
             (x + 3.1, 23.00, 2.48), .27, 2.70, dark, 180 + x)
    for index in range(7):
        x = -.90 + .30 * index
        beam(f"Closed gate upright {index + 1}", (x, 19.97, .04), (x, 19.97, 2.69), .034, .035,
             gate_iron, 113 + index)
    for height in (.43, 1.90, 2.61):
        beam(f"Closed gate strap {height}", (-1.0, 19.91, height), (1.0, 19.91, height), .035, .056,
             gate_iron, 97 + height)
    stone = material("Tumbled shale", (.135, .126, .103), .71, "ore", 241)
    loose_shale(stone)
    rng = random.Random(5521)
    for index in range(34):
        x = rng.choice((-1, 1)) * rng.uniform(3.75, 4.85)
        y = rng.uniform(1.2, 19.7)
        size = rng.uniform(.055, .23)
        beam(f"Loose spoil near wall {index + 1}", (x - size, y, .02), (x + size, y + .04, .021),
             .64 * size, .48 * size, stone, 47 + index)
    prior = set(bpy.context.scene.objects)
    meshes_added(BORER)
    for obj in bpy.context.scene.objects:
        if obj not in prior and obj.parent is None:
            obj.location.y += borer_y
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    world = bpy.data.worlds.new("Quarry air")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.13, .20, .22, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .21
    scene.world = world
    flame = material("Warm lantern wick", (.4, .14, .021), .42)
    shader = flame.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, .32, .073, 1)
    shader.inputs["Emission Strength"].default_value = 10
    lantern("West quarry lantern", (-4.12, 8.33, 2.63), gate_iron, flame)
    lantern("Recess lantern", (4.38, 16.50, 2.60), gate_iron, flame)
    light("Raking entry light", (-1.3, 2.30, 3.65), 1120, (.66, .79, 1.0), 4.0, (0, 13, 1.7))
    light("Amber lantern on left brace", (-4.1, 8.34, 2.59), 510, (1, .56, .26))
    light("Warm light on exposed cut", (4.31, 11.46, 3.31), 820, (1, .70, .42), 2.2, (-2.8, 14, 1.4))
    light("Cold light beyond charge", (1.1, 18.80, 3.42), 860, (.40, .72, 1), 3.25, (0, 11.7, 2.05))
    light("Practical lamp by the second recess", (4.34, 16.49, 2.62), 415, (1, .56, .28))
    light("Soft roof bounce", (2.7, 12.50, 4.2), 390, (.74, .84, 1), 2.3, (0, 12.7, 1.4))
    camera = bpy.data.objects.new("Gallery camera", bpy.data.cameras.new("Gallery camera"))
    bpy.context.collection.objects.link(camera)
    camera.location = (-2.18, 6.10, 1.81)
    camera.rotation_euler = (Vector((.33, 13.4, 1.67)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 28
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 1210, 704
    scene.render.resolution_percentage = 100
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = str(directory / "quarry_threshold.png")
    bpy.ops.render.render(write_still=True)


def preview_details(directory, samples):
    views = {
        "QuarryCutWall": ((.16, 1.8, 2.10), (-1.6, -1.25, .6)),
        "QuarryTimberSet": ((3.91, -.08, 3.58), (1.21, -1.87, .62)),
        "QuarryRailSection": ((.15, 1.55, .013), (1.3, -1.33, .77)),
    }
    for name, (focus, direction) in views.items():
        reset()
        meshes = list(import_glb(directory / f"{name}.glb").values())
        render(directory / f"{name}_detail.png", meshes, bounds(meshes), True, samples,
               detail_focus=focus, camera_direction=direction)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--layout", type=Path, default=DEFAULT_LAYOUT)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    directory = args.output.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    models = [author(directory, name) for name in ASSETS]
    manifest = {"authored_with": bpy.app.version_string, "source": "Original EIDOLON geometry and materials.",
                "artwork_context": "Art study using the 20 m gallery and two recesses of Abyss floor 21.",
                "borer_glb_sha256": digest(BORER), "models": models}
    if args.samples:
        preview_scene(directory, args.samples, args.layout.resolve())
        preview_details(directory, max(14, min(30, args.samples // 2)))
        manifest["authored_floor_sha256"] = digest(args.layout)
    (directory / "verification.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("VERIFIED", manifest, flush=True)


if __name__ == "__main__":
    main()
