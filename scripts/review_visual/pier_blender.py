"""Independent Blender check. Never rely on the importer retaining supplied tangents."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
import numpy as np


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def key(name, point, normal, uv):
    # Pinned meshes use Z-up coordinates with node transforms to glTF Y-up.
    return (name, *(round(x, 5) for x in (*point, *normal, *uv)))


def packed(path):
    """Read frames independently from GLB bytes, without R7 or the R8 producer."""
    raw = path.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+size])

    def read(number, width):
        a = doc['accessors'][number]
        b = doc['bufferViews'][a['bufferView']]
        check('sparse' not in a and a['componentType'] in (5123, 5125, 5126), 'layout')
        fmt = '<'+str(width)+{5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]
        offset = 28+size+b.get('byteOffset', 0)+a.get('byteOffset', 0)
        stride = b.get('byteStride', struct.calcsize(fmt))
        return [struct.unpack_from(fmt, raw, offset+i*stride) for i in range(a['count'])]

    frames = defaultdict(list)
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        for prim in doc['meshes'][node['mesh']]['primitives']:
            attrs = prim['attributes']
            pos, norm, uv, tan = [read(attrs[k], w) for k, w in
                                  [('POSITION',3), ('NORMAL',3), ('TEXCOORD_0',2), ('TANGENT',4)]]
            for i, in read(prim['indices'], 1):
                t = Vector(tan[i][:3])
                n = Vector(norm[i])
                w = tan[i][3]
                check(abs(w) == 1 and abs(t.length-1) < 1e-5 and abs(n.dot(t)) < 1e-5, 'invalid frame')
                frames[key(node['name'], pos[i], norm[i], uv[i])].append((t, n.cross(t)*w, w))
    return frames


def imported(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == 'MESH']
    check(len(meshes) == 3, 'parts')
    points = []
    frames = defaultdict(list)
    for obj in meshes:
        m = obj.data
        check(len(m.polygons) == 12 and all(len(p.vertices) == 3 for p in m.polygons), 'triangles')
        check(len([n for n in obj.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']) == 3, 'maps')
        # Blender calculates tangent space on imported UVs even if supplied tangents are ignored.
        uv_name = m.uv_layers.active.name
        m.calc_tangents(uvmap=uv_name)
        uv = m.uv_layers[uv_name]  # reacquire the layer after Blender allocates tangent data
        r = obj.matrix_world.to_3x3()
        for loop in m.loops:
            pos = obj.matrix_world @ m.vertices[loop.vertex_index].co
            points.append(tuple(pos))
            u, v = uv.data[loop.index].uv
            k = key(obj.name, pos, r @ loop.normal, (u, 1-v))
            frames[k].append((r @ loop.tangent, r @ loop.bitangent, loop.bitangent_sign))
    extents = np.ptp(points, axis=0)
    check(np.allclose(extents, [.8, .8, 3.], atol=1e-5, rtol=0), 'scale')
    return scene, frames, np.round(extents*100, 4).tolist()


def compare(ref, frames):
    check(set(ref) == set(frames), 'position/normal/UV mismatch')
    count, worst = 0, 0.
    for k, group in frames.items():
        check(len(group) == len(ref[k]), 'corner count')
        # Duplicates at the same position and UV must agree within each planar chart.
        for t, b, w in group:
            for ref_t, ref_b, ref_w in ref[k]:
                check(w == ref_w, 'bitangent sign mismatch')
                worst = max(worst, (t-ref_t).length, (b-ref_b).length)
            count += 1
    check(count == 108 and worst < 1e-5, 'inconsistent basis')
    return dict(corners=count, max_vector_error=worst)


def render(scene, folder, label):
    target = Vector((0, 0, 1.5))
    scene.world = bpy.data.worlds.new('studio')
    scene.world.color = (.12, .12, .12)
    for pos, power, size in [((-2.3,-1.1,3.6), 240, 1.2), ((1.6,2.1,2.1), 120, 1.4)]:
        bpy.ops.object.light_add(type='AREA', location=pos)
        light = bpy.context.object
        light.data.energy, light.data.size = power, size
        light.rotation_euler = (target-light.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add()
    c = scene.camera = bpy.context.object
    c.data.sensor_fit, c.data.sensor_width = 'HORIZONTAL', 36
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.seed = 'CPU', 24, 808
    scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling = False, False
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform, scene.view_settings.exposure = 'AgX', 0
    result = {}
    for shot, p, aim, lens, width, height in [
            ('full', (1.78,-2.81,2.32), target, 35, 448, 768),
            ('detail', (.63,-1.22,2.52), (.16,-.27,2.716), 48, 800, 450)]:
        c.location, c.data.lens = p, lens
        c.rotation_euler = (Vector(aim)-c.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.filepath = str(folder/f'{label}-{shot}.png')
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath, check_existing=False)
        rgba = np.empty(width*height*4, dtype=np.float32)
        im.pixels.foreach_get(rgba)
        result[shot] = rgba.reshape(-1,4)[:, :3]
        bpy.data.images.remove(im)
    return result


def main(src, candidate, out):
    check(not out.exists() and not any((p/'.git').is_file() or (p/'.git/HEAD').is_file() for p in out.parents),
          'new external output required')
    frames = packed(candidate)
    scene, before, dim = imported(src)
    report = dict(version=bpy.app.version_string, size_cm=dim, from_original=compare(before, frames))
    out.mkdir(parents=True)
    with TemporaryDirectory(dir=out) as tmp:
        ref = Path(tmp)/'reference.glb'
        bpy.ops.export_scene.gltf(filepath=str(ref), export_format='GLB', export_tangents=True,
                                  export_normals=True, export_yup=True)
        report['export_from_original'] = compare(packed(ref), frames)
    a = render(scene, out, 'A')
    scene, after, _ = imported(candidate)
    report['from_candidate'] = compare(after, frames)
    b = render(scene, out, 'B')
    report['different_rgb_pixels'] = {k: int(np.any(a[k] != b[k], axis=1).sum()) for k in a}
    (out/'check.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    check(not any(report['different_rgb_pixels'].values()), 'render differs, inspect before adoption')
    print('PASS Blender pier', report)


if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]))
