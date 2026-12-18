"""Orthographic diagnostic on imported Blender faces. No edits to either source file."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from timber_readback import check


def swatch(color):
    mat = bpy.data.materials.new("stretch")
    mat.use_nodes = True
    tree = mat.node_tree
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.inputs[0].default_value = (*color, 1)
    tree.links.new(emission.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    return mat


def draw(path, dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(path)), "GLB")
    scene = bpy.context.scene
    mats = [swatch(rgb) for rgb in ((.035, .34, .27), (.95, .53, .10), (.93, .085, .042),
                                    (.19, .23, .28))]
    area, count = 0., 0
    for o in scene.objects:
        mesh = o.data
        oak = o.active_material.name == "Water-darkened hewn oak"
        mesh.materials.clear()
        for mat in mats:
            mesh.materials.append(mat)
        if not oak:
            for f in mesh.polygons:
                f.material_index = 3
            continue
        uv = mesh.uv_layers.active
        # Independently solve the inverse mapping dXYZ/dUV from imported corners.
        xyz = np.array([o.matrix_world @ mesh.vertices[l.vertex_index].co
                        for l in mesh.loops]).reshape(-1, 3, 3)
        coords = np.array([v.uv[:] for v in uv.data]).reshape(-1, 3, 2)
        edges = xyz[:, 1:] - xyz[:, :1]
        grad = np.linalg.solve(coords[:, 1:]-coords[:, :1], edges)
        values = np.linalg.eigvalsh(grad @ grad.transpose(0, 2, 1))
        check((values[:, 0] > 0).all(), "singular")
        stretch = np.sqrt(values[:, 1]/values[:, 0])
        size = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1)*.5
        area += float(size[stretch > 8].sum())
        count += int((stretch > 8).sum())
        for f, value in zip(mesh.polygons, stretch):
            f.material_index = 2 if value > 8 else int(value > 4)
    bpy.ops.object.camera_add(location=(0, -16, 2.35))
    cam = scene.camera = bpy.context.object
    cam.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO", 10.55
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 1500, 740
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)
    return dict(above_8_triangles=count, above_8_m2=area)


if __name__ == "__main__":
    a, b, metrics, out = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]]
    check(not out.exists() and not any((d/".git/HEAD").exists() or (d/".git").is_file()
                                       for d in out.parents), "choose a new external output")
    out.mkdir(parents=True)
    ref = json.loads(metrics.read_text())
    rows = {}
    for key, path, state in [("A", a, "before"), ("B", b, "after")]:
        row = rows[key] = draw(path, out/f"{key}-stretch.png")
        check(row["above_8_triangles"] == ref[state]["oak_only"]["stretched"] and
              abs(row["above_8_m2"] - ref[key]["above_8_m2"]) < .00001, "readback")
    (out/"map.json").write_text(json.dumps(rows, indent=2)+"\n")
