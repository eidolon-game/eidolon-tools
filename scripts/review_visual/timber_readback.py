"""Blender 4.3.2 reimport, independent frame comparison, and fixed camera pair."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils import Vector

VIEWS = {"joint": ((3.07, -2.83, 3.04), (4.11, 0, 3.93), 45),
         "beam": ((.88, -1.35, 4.15), (.41, -.18, 4.38), 45),
         "post": ((5.29, -1.48, 1.53), (4.69, -.08, 1.47), 52)}
LIGHTS = [((2, -2, 6), (3, 0, 3), 610, 3., (1., .86, .68)),
          ((6, 1.55, 4.2), (4.7, 0, 3), 440, 2., (.6, .77, 1.)),
          ((6.3, -1.6, 2.45), (4.7, 0, 1.4), 170, 2.2, (.91, .88, .82)),
          ((-3.1, -1, 4.8), (.2, 0, 4), 340, 1.4, (.85, .92, 1.))]


def check(value, msg):
    if not value:
        raise ValueError(msg)


def original(path):
    raw = path.read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])

    def attr(i, count, dtype="<f4"):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        check(not a.get("byteOffset") and not v.get("byteStride"), "channel layout")
        return np.frombuffer(raw, dtype, a["count"]*count,
                             28+n+v.get("byteOffset", 0)).reshape(-1, count)
    out = {}
    for mesh in doc["meshes"]:
        p, = mesh["primitives"]
        if p["material"] != 0:
            continue
        idx = attr(p["indices"], 1, "<u2").ravel()
        pnt, uv, tan, norm = [attr(p["attributes"][k], c)[idx] for k, c in
                              [("POSITION", 3), ("TEXCOORD_0", 2), ("TANGENT", 4), ("NORMAL", 3)]]
        def to_world(a):
            return a[:, [0, 2, 1]]*[1, -1, 1]
        out[mesh["name"]] = (to_world(pnt), uv, to_world(tan), tan[:, 3], to_world(norm))
    return out


def read(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(path)), "import")
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    check(len(scene.objects) == 15, "object count")
    result, basis = {}, {}
    for name, (positions, uvs, tangent, w, normals) in original(path).items():
        obj = scene.objects[name]
        tex = [n for n in obj.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']
        check(len(tex) == 3 and all(n.extension == "REPEAT" for n in tex), "wrap")
        mesh = obj.data
        mesh.calc_tangents(uvmap=mesh.uv_layers.active.name)
        layer = mesh.uv_layers.active
        # The pinned Blender importer retains this triangle order. Reject reordering.
        xyz = np.array([obj.matrix_world @ mesh.vertices[l.vertex_index].co for l in mesh.loops])
        uv = np.array([layer.data[l.index].uv for l in mesh.loops])
        uv[:, 1] = 1 - uv[:, 1]
        check(np.allclose(xyz, positions, rtol=0, atol=1e-6) and
              np.allclose(uv, uvs, rtol=0, atol=1e-6), "corner order " + name)
        t = np.array([l.tangent[:] for l in mesh.loops])
        b = np.array([l.bitangent[:] for l in mesh.loops])
        signs = np.array([l.bitangent_sign for l in mesh.loops])
        errors = [np.linalg.norm(t-tangent, axis=1),
                  np.linalg.norm(b-np.cross(normals, tangent)*w[:, None], axis=1)]
        check(np.all(w == signs) and np.isfinite(t).all() and np.isfinite(b).all(), "frame signs")
        angles = np.rad2deg(2*np.arcsin(np.clip(errors[0]*.5, 0, 1)))
        result[name] = dict(max_tangent_deg=float(angles.max()), over_5deg=int((angles > 5).sum()),
                            p95_tangent_deg=float(np.percentile(angles, 95)), corners=len(t), sign_mismatch=int((signs != w).sum()),
                            max_T=float(errors[0].max()), max_B=float(errors[1].max()))
        basis[name] = np.hstack([t, b, signs[:, None]])
    return scene, result, basis


def shoot(scene, out, label, quick):
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.055, .068, .09)
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.seed = 'CPU', 151
    scene.cycles.samples = 4 if quick else 64
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.sample_clamp_indirect = 2.5
    scene.render.resolution_percentage = 50 if quick else 100
    scene.render.resolution_x, scene.render.resolution_y = 960, 600
    scene.view_settings.view_transform, scene.view_settings.exposure = 'AgX', 0
    for pos, look, watts, size, tint in LIGHTS:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size, lamp.data.color = watts, size, tint
        lamp.rotation_euler = (Vector(look)-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    for key, (pos, look, lens) in VIEWS.items():
        bpy.ops.object.camera_add(location=pos)
        camera = scene.camera = bpy.context.object
        camera.data.lens, camera.data.sensor_width = lens, 36
        camera.rotation_euler = (Vector(look)-camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(out/f"{label}-{key}.png")
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    a, b, out = [Path(s).resolve() for s in args[:3]]
    check(not out.exists() and not any((d/".git/HEAD").exists() or (d/".git").is_file()
                                       for d in out.parents), "choose a new external output")
    out.mkdir(parents=True)
    result = dict(views=VIEWS, lights=LIGHTS, blender=bpy.app.version_string)
    for label, path in zip("AB", [a, b]):
        scene, row, basis = read(path)
        result[label] = dict(sha256=sha256(path.read_bytes()).hexdigest(), frames=row)
        print(label, row, flush=True)
        if label == "A":
            ref = basis
        else:
            result["max_basis_component_change"] = max(float(np.max(abs(basis[n]-ref[n]))) for n in ref)
            check(result["max_basis_component_change"] < 2e-6, "tangent basis changed")
            print("basis delta", result["max_basis_component_change"], flush=True)
        if "--measure" not in args:
            shoot(scene, out, label, "--quick" in args)
    (out/"readback.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
