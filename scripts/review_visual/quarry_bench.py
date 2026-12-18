"""Private, flat-floor GLB placement study. Blender 4.3.2, never writes game data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TILE = 2.60
JOINT = .006
PINS = {
    "QuarryRailSection": "296d948fe5a3d23b3f5aa6bf24331023e6d8decc48bee3b78adbd474688f3129",
    "QuarryTimberSet": "b5601651283d81c266b1ea4f31c24283105bc59117c6b7db5c4abd06b8367f77",
}
VIEWS = {
    "span": ((4.8, -10.0, 3.95), (.5, 1.5, 1.57), 30),
    "splice": ((2.5, -.60, .85), (.725, .57, .025), 39),
    "base": ((5.03, 1.51, .060), (4.72, 2.48, .078), 56),
}
LIGHTS = [
    ((-3, -1.5, 5), (0, 1.6, 0), 1200, 4, (1, .61, .32)),
    ((2, 6, 4), (0, 0, .8), 2100, 3, (.68, .84, 1)),
    ((5.8, .2, 2.4), (3, 1.5, 0), 440, 2, (1, .81, .58)),
]


def require(test, name):
    if not test:
        raise ValueError(name)


def mesh_points(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices], dtype=float)


def bounds(group):
    pts = np.concatenate([mesh_points(o) for o in group])
    return np.array([pts.min(0), pts.max(0)])


def import_group(folder, asset, key, count):
    path = folder / (asset + ".glb")
    require(sha256(path.read_bytes()).hexdigest() == PINS[asset], "SHA-256 " + asset)
    previous = set(bpy.context.scene.objects)
    require("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(path)), asset)
    root = bpy.data.objects.new(key, None)
    group = [o for o in bpy.context.scene.objects if o not in previous]
    require(len(group) == count and all(o.type == "MESH" and not o.parent for o in group), key)
    bpy.context.scene.collection.objects.link(root)
    for o in group:
        o.parent = root
    bpy.context.view_layer.update()
    return root, group


def soles(timber):
    rings = {}
    for o in timber:
        if o.name.startswith("Standing hewn post"):
            p = np.unique(mesh_points(o).round(6), axis=0)
            p = p[p[:, 2].argsort()]
            # 28 perimeter samples plus the cap centre on these pinned meshes.
            require(p[29, 2] - p[28, 2] > .009, "foot profile " + o.name)
            rings[o.name] = [float(p[0, 2]), float(p[28, 2])]
    require(len(rings) == 2, "posts")
    return rings


def surface(group, steel=False):
    vs, tris = [], []
    for o in group:
        if steel and not o.name.startswith("Forged rail"):
            continue
        base = len(vs)
        vs.extend(mesh_points(o).tolist())
        tris.extend(tuple(base + v for v in f.vertices) for f in o.data.polygons)
    require(all(len(t) == 3 for t in tris) and tris, "triangles")
    return BVHTree.FromPolygons(vs, tris, all_triangles=True)


def inspect(groups):
    a, b, t = groups
    limits = list(map(bounds, groups))
    return dict(bounds_m=[v.tolist() for v in limits],
                signed_gap_m=limits[1][0, 1] - limits[0][1, 1],
                rail_pair_triangle_hits=len(surface(a).overlap(surface(b))),
                steel_pair_triangle_hits=len(surface(a, True).overlap(surface(b, True))),
                post_caps_m=soles(t))


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def setup(quick):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.seed = 72
    scene.cycles.use_denoising = False
    scene.cycles.samples = 4 if quick else 96
    scene.cycles.max_bounces = 4
    scene.cycles.sample_clamp_indirect = 2.5
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = (450, 300) if quick else (900, 600)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    scene.world = bpy.data.worlds.new("Neutral")
    scene.world.color = (.09, .11, .16)
    bpy.ops.mesh.primitive_plane_add(size=160)
    floor = bpy.context.object
    floor.name = "Reference Z0"
    mat = bpy.data.materials.new("Ground control")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = .79
    tex = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4
    noise.inputs["Detail"].default_value = 6
    links.new(tex.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for e, value in zip(ramp.color_ramp.elements, (.03, .15)):
        e.color = (value, value * .96, value * .92, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], bs.inputs["Base Color"])
    floor.data.materials.append(mat)
    for pos, look, watts, size, tint in LIGHTS:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size, lamp.data.color = watts, size, tint
        aim(lamp, look)
    for key, (pos, look, lens) in VIEWS.items():
        bpy.ops.object.camera_add(location=pos)
        cam = bpy.context.object
        cam.name = key
        cam.data.lens = lens
        cam.data.sensor_width = 36
        cam.data.clip_start = .005
        aim(cam, look)
    scene.camera = scene.objects["span"]
    return scene


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    src, out = args.input.resolve(), args.out.resolve()
    require(not out.exists() and src not in out.parents and not any(
        (p / ".git/HEAD").is_file() or (p / ".git").is_file() for p in out.parents), "choose a new external output")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roots, groups = zip(import_group(src, "QuarryRailSection", "A", 32),
                        import_group(src, "QuarryRailSection", "B", 32),
                        import_group(src, "QuarryTimberSet", "T", 15))
    local = [bounds(g) for g in groups]
    require(np.allclose(local[0][:, 1], (0, 4)) and
            np.allclose(local[0], local[1]), "origin or size")
    # Keep the rail datum. Sleepers are embedded by design. Recess the complete post rim 1 mm.
    sink = max(v[1] for v in soles(groups[2]).values()) + .001
    pitch = local[0][1, 1] - local[0][0, 1] + JOINT
    report = dict(sources=PINS, local_bounds_m=[v.tolist() for v in local],
                  views=VIEWS, lights=LIGHTS, versions=[bpy.app.version_string],
                  tile_m=TILE, units="metres, Blender Z up, Y track, synthetic level")
    out.mkdir(parents=True)
    scene = setup(args.quick)
    for state, distance, recess in [("A", TILE, 0.), ("B", pitch, sink)]:
        offsets = [(0, -distance, 0), (0, 0, 0), (0, TILE, -recess)]
        for root, offset in zip(roots, offsets):
            root.location = offset
        bpy.context.view_layer.update()
        row = report[state] = dict(offsets_m=offsets, **inspect(groups))
        if state == "A":
            require(row["steel_pair_triangle_hits"] > 0 and
                    min(v[0] for v in row["post_caps_m"].values()) > 0, "controls")
        else:
            require(not row["rail_pair_triangle_hits"] and
                    abs(row["signed_gap_m"] - JOINT) < 1e-6 and
                    max(v[1] for v in row["post_caps_m"].values()) < 0, "fit")
        print(state, row, flush=True)
        if not args.measure:
            for name in VIEWS:
                scene.camera = scene.objects[name]
                scene.render.filepath = str(out / f"{state}-{name}.png")
                bpy.ops.render.render(write_still=True)
    (out / "fit.json").write_text(json.dumps(report, indent=2) + "\n")
    if not args.measure:
        scene.camera = scene.objects["span"]
        scene.render.filepath = "//trial-"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "R14-placement.blend"), compress=True)


if __name__ == "__main__":
    main()
