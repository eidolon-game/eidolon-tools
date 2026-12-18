"""Private Blender 4.3.2 worker for crawler.py."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


def frames(pos, normal, tex, index):
    mesh = bpy.data.meshes.new("Crawler frame audit")
    try:
        mesh.from_pydata(pos.tolist(), [], index.reshape(-1, 3).tolist(), shade_flat=False)
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
        uv = mesh.uv_layers.new(name="UVMap")
        # Match Blender's glTF importer V convention. Verify sign against all existing frames.
        corners = tex[index].copy()
        corners[:, 1] = 1 - corners[:, 1]
        uv.data.foreach_set("uv", corners.ravel())
        mesh.normals_split_custom_set_from_vertices(normal.tolist())
        mesh.update()
        mesh.calc_tangents(uvmap="UVMap")
        loops = np.array([(*v.tangent, v.bitangent_sign) for v in mesh.loops], dtype=np.float32)
        if not np.array_equal(index, [v.vertex_index for v in mesh.loops]):
            raise ValueError("Blender changed index order")
        # Refuse ambiguous seams. Never average opposite signs or weld the source.
        result = np.full((len(pos), 4), np.nan, dtype=np.float32)
        result[index] = loops
        if not np.isfinite(result).all() or not np.array_equal(result[index], loops):
            raise ValueError("unreferenced vertex or corner split required")
        # Blender quantizes custom normals. Reproject onto the exact source normal plane.
        t = result[:, :3]
        t -= normal * (normal * t).sum(axis=1, keepdims=True)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        return result
    finally:
        bpy.data.meshes.remove(mesh)


def build(folder):
    with np.load(folder / "geometry.npz") as arrays:
        result = {}
        for i in range(len(arrays.files) // 4):
            result[str(i)] = frames(arrays[f"{i}_POSITION"], arrays[f"{i}_NORMAL"],
                                    arrays[f"{i}_TEXCOORD_0"], arrays[f"{i}_indices"].ravel())
    np.savez(folder / "frames.npz", **result)


def render(scene, folder, label):
    def aim(obj, target):
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.mesh.primitive_plane_add(size=40)
    mat = bpy.data.materials.new("gray18")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.18, .18, .18, 1)
    bpy.context.object.data.materials.append(mat)
    scene.world = bpy.data.worlds.new("neutral")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.2, .2, .2, 1)
    bg.inputs[1].default_value = .5
    for pos, power in [((-3, -3, 4), 620), ((2, 2, 3), 400)]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.data.energy = power
        light.data.size = 2
        aim(light, (0, 0, 1))
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.sensor_width = 36
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0
    for view, pos, target, lens in [
        ("whole", (.45, -6.5, 1.56), (0, 0, 1), 35),
        ("close", (1.48, -2.8, 1.95), (.18, -.70, 1.18), 52),
    ]:
        camera.location = pos
        camera.data.lens = lens
        aim(camera, target)
        scene.render.filepath = str(folder / f"{label}-{view}.png")
        bpy.ops.render.render(write_still=True)


def reimport(source, folder, mode):
    report = dict(blender=bpy.app.version_string)
    for label, path in [("before", source), ("after", folder / "CatacombCrawler.glb")]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
        scene = bpy.context.scene
        meshes = [o for o in scene.objects if o.type == "MESH"]
        points = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
        bounds = [[round(fn(p[i] for p in points), 5) for i in range(3)] for fn in (min, max)]
        triangles = sum(len(o.data.polygons) for o in meshes)
        materials = {m.name for o in meshes for m in o.data.materials}
        if (len(meshes), triangles, len(materials)) != (141, 30032, 12):
            raise ValueError("geometry/material count drift")
        if not np.allclose(bounds, [[-1.457, -1.7326, .01], [1.457, 1.72, 2.0018]], atol=.0001):
            raise ValueError("world-space scale drift")
        report[label] = dict(meshes=len(meshes), triangles=triangles, bounds_m=bounds,
                             materials=sorted(materials))
        if mode == "render":
            render(scene, folder, label)
    if report["before"] != report["after"]:
        raise ValueError("reimport mismatch")
    (folder / "reimport.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    command, *args = sys.argv[sys.argv.index("--") + 1:]
    if command == "tangents":
        build(Path(args[0]))
    elif command == "reimport":
        reimport(Path(args[0]), Path(args[1]), args[2])
    else:
        raise ValueError(command)
