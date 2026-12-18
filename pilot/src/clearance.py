"""Static geometric clearance only. Units in metres. Call via Blender in background."""

import bpy, json, math
from mathutils.bvhtree import BVHTree
from pathlib import Path
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)


def load(name):
    old = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(Path("export", name + ".glb").resolve()))
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o not in old and o.type == "MESH"]


def surface(obs):
    points = []
    faces = []
    for o in obs:
        start = len(points)
        points.extend(o.matrix_world @ v.co for v in o.data.vertices)
        for t in o.data.polygons:
            ids = [start + i for i in t.vertices]
            if max(points[i].z for i in ids) > 0.001:  # exclude floor slabs
                faces.append(ids)
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


guild = surface(load("Gilda"))
desk = surface(load("Banco"))
radius = 0.42
half = 0.96
step = 0.04
report = {}


def sweep(label, desk_y, path):
    # Every point of the path and capsule axis lies at <= step/sqrt(2)
    # of a sample. Subtract that distance for a conservative lower bound.
    gap = 1e9
    count = 0
    for a, b in zip(path, path[1:]):
        n = math.ceil(math.dist(a, b) / step)
        for i in range(n + 1):
            x, y = Vector(a).lerp(Vector(b), i / n)
            for k in range(28):
                z = radius + 0.04 * k
                q = Vector((x, y, z))
                d = min(
                    guild.find_nearest(q)[3],
                    desk.find_nearest(q - Vector((0, desk_y, 0)))[3],
                )
                gap = min(gap, d - radius)
                count += 1
    lower = gap - step / math.sqrt(2)
    report[label] = dict(
        desk_y_m=desk_y,
        path_xy_m=path,
        probe_count=count,
        min_sample_m=gap,
        conservative_min_m=lower,
    )
    print(label, count, round(gap, 4), round(lower, 4), flush=True)
    return lower


assert sweep("Camera", 2, [(-0.56, -3.15), (-0.56, 1.10)]) > 0
for s in [-1, 1]:
    assert sweep("Lato " + str(s), 2, [(0, 0.52), (s * 1.9, 0.52), (s * 1.9, 2.25)]) > 0
sweep("Retro studio", 2, [(1.9, 2.25), (1.9, 2.6), (0, 2.6)])
for s in [-1, 1]:
    assert (
        sweep(
            "Lato prova " + str(s),
            1.33,
            [(-0.56, 0.36), (s * 1.9, 0.36), (s * 1.9, 2.26), (0, 2.26)],
        )
        > 0
    )
assert sweep("Retro prova", 1.33, [(1.9, 0.36), (1.9, 2.26), (0, 2.26)]) > 0
assert sweep("Ingresso prova", 1.33, [(-0.56, -3.15), (-0.56, 0.36)]) > 0
Path("proof/clearance.json").write_text(json.dumps(report, indent=2))
