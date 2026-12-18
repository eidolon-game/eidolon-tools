"""R6. Veyr surface scale study on department 12's open cutaways. No production exports."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import veyr_fit

R3 = '05b2aea9722a5a19ca2d1d7d2e22496ecc809b6e833d6bf08885925dd99490c3'
MODELS = {'home_before': 'c372ebae8aa27518ef02ca1eb0cc0e2bf75e43ebf6eb68640b818959d9514072',
          'home_present': '6725e3a917b7fd1abacb3087eff8ade4fc60543f1c3f5e98eff3311170396832'}
DOOR = ['door_frame_20_'+str(i) for i in range(3)]
PIVOT = Vector((0, -3.85, 0))
# Area squares, world m, colour in linear RGB. Synthetic review lighting.
LIGHTS = [
    ('sky', (-3.6, -5.2, 4.65), (0, -3.85, 1.35), 820, 3.6, (.94, .94, 1.0)),
    ('hearth', (2.6, -1.8, 1.45), (0, -3.8, 1.4), 290, 1.3, (1., .47, .20)),
    ('bounce', (-1.2, -.4, 3.8), (0, 0, .85), 215, 2.6, (1., .73, .5)),
]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cameras(game):
    check(sha(Path(veyr_fit.__file__)) == R3, 'R3 script drift')
    fit = veyr_fit.study(game, True)
    check(fit['passed'], 'R3 failed')
    x, y, z = fit['origin_cm']

    def local(p):
        return tuple(round(v, 6) for v in (PIVOT+Vector((p[0]-x, y-p[1], p[2]-z))*.01))

    views = {k: (local(s['camera_cm']), local(s['target_cm']), s['lens_mm'])
             for k, s in fit['shots'].items() if k in ('H1', 'H2')}
    # Optical detail and a context view of the source cutaway, both independent of editorial shots.
    views['D'] = ((.16, -4.73, 1.99), (.655, -3.94, 2.14), 50)
    views['W'] = ((2.5, -6.9, 4.65), (-.65, -.7, .85), 26)
    return views


def load(model, state):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(model))
    scene = bpy.context.scene
    names = {o.name for o in scene.objects if o.type == 'MESH'}
    check({n for n in names if n.startswith('door_frame')} == set(DOOR), 'door drift')
    for prefix in ('toy_wood', 'bed_child', 'storage_crate'):
        expected = (state == 'home_before') == (prefix == 'storage_crate')
        check(any(n.startswith(prefix) for n in names) == expected, 'variant drift: '+prefix)
    return scene


def frame_signature(scene):
    result = []
    for name in DOOR:
        o = scene.objects[name]
        points = [o.matrix_world @ v.co for v in o.data.vertices]
        result.append([[round(fun(v[i] for v in points), 5) for i in range(3)] for fun in (min, max)])
    return result


def texels(scene):
    """Measure both principal densities, including shear, in physical scene metres."""
    rows = []
    for name in DOOR:
        obj = scene.objects[name]
        me = obj.data
        tex = [n for n in obj.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']
        check(len(tex) >= 3 and all(list(n.image.size) == [128, 128] and n.extension == 'REPEAT'
                                    for n in tex), 'expected three repeating 128px maps')
        uv = me.uv_layers.active.data
        for face in me.polygons:
            p = [obj.matrix_world @ me.vertices[i].co - PIVOT for i in face.vertices]
            normal = (p[1]-p[0]).cross(p[2]-p[0]).normalized()
            axis = max(range(3), key=lambda a: abs(normal[a]))
            check(len(p) == 3 and abs(normal[axis]) > .99999, 'expected axis-aligned triangles')
            vertical = Vector((0, 1, 0)) if axis == 2 else Vector((0, 0, 1))
            horizontal = vertical.cross(normal).normalized()
            basis = np.array([(v.dot(horizontal), v.dot(vertical)) for v in p])
            mapped = np.array([tuple(uv[i].uv) for i in face.loop_indices])
            deriv = np.linalg.solve(basis[1:]-basis[0], mapped[1:]-mapped[0])*128
            high, low = np.linalg.svd(deriv, compute_uv=False)
            rows.append(dict(mesh=name, triangle=face.index, face='XYZ'[axis]+('+' if normal[axis]>0 else '-'),
                             horizontal=round(float(np.linalg.norm(deriv[0])), 4),
                             vertical=round(float(np.linalg.norm(deriv[1])), 4),
                             ratio=round(float(high/low), 5), positive=bool(np.linalg.det(deriv)>0)))
    return rows


def rig(scene, width, samples):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.seed = 617
    scene.render.resolution_x, scene.render.resolution_y = width, width*9//16
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.world = bpy.data.worlds.new('Review surround')
    scene.world.color = (.086, .098, .12)
    for name, pos, target, watts, size, rgb in LIGHTS:
        bpy.ops.object.light_add(type='AREA', location=pos)
        o = bpy.context.object
        o.name = name
        o.data.shape, o.data.size, o.data.energy, o.data.color = 'SQUARE', size, watts, rgb
        o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.sensor_fit, cam.data.sensor_width, cam.data.dof.use_dof = 'HORIZONTAL', 36, False


def render(scene, view, dest):
    p, target, mm = view
    cam = scene.camera
    cam.location, cam.data.lens = p, mm
    cam.rotation_euler = (Vector(target)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    scene.render.filepath = str(dest)+'.exr'
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath, check_existing=False)
    w, h = image.size
    rgba = np.empty(w*h*4, dtype=np.float32)
    image.pixels.foreach_get(rgba)
    lum = rgba.reshape(h, w, 4)[:, :, :3] @ np.array([.2126, .7152, .0722])
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_depth = '8'
    image.save_render(str(dest)+'.png', scene=scene)
    bpy.data.images.remove(image)
    Path(str(dest)+".exr").unlink()  # temporary linear buffer created under a fresh output directory
    # Same film gate as the render, Y from bottom. Sample first-hit front faces only.
    dg = bpy.context.evaluated_depsgraph_get()
    rot = cam.matrix_world.to_3x3()
    values = {}
    for y in range(3, h-3, 4):
        for x in range(3, w-3, 4):
            ray = rot @ Vector(((x+.5-w/2)*36/w, (y+.5-h/2)*36/w, -mm))
            hit, _, normal, _, obj, _ = scene.ray_cast(dg, cam.location, ray.normalized())
            if hit and obj.name in DOOR and normal.y < -.999:
                values.setdefault(obj.name, []).append(lum[y, x])
    return {n: dict(samples=len(v), p10_p50_p90=np.percentile(v, [10, 50, 90]).round(6).tolist())
            for n, v in values.items()}


def metric_copy(src, dest):
    """Append UV streams only for the lintel and jambs. The input UV accessor is shared by ALL props."""
    raw = src.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+size])
    binary = bytearray(raw[28+size:])
    check(len(binary) == doc['buffers'][0]['byteLength'], 'unsupported container')

    def xyz(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        check(a['componentType'] == 5126 and a['type'] == 'VEC3' and 'byteStride' not in v, 'layout')
        return np.frombuffer(binary, '<f4', 3*a['count'], v['byteOffset']+a.get('byteOffset', 0)).copy().reshape(-1, 3)

    for mesh in doc['meshes']:
        if mesh['name'] not in DOOR:
            continue
        attributes = mesh['primitives'][0]['attributes']
        pos = xyz(attributes['POSITION']) - np.array(PIVOT)
        normal = xyz(attributes['NORMAL'])
        # Z up in the source vertex streams (node applies Y-up conversion). V is flipped in glTF.
        up = np.where(abs(normal[:, 2:]) > .99, [0., 1., 0.], [0., 0., 1.])
        right = np.cross(up, normal)
        uv = np.stack(((right*pos).sum(1), 1-(up*pos).sum(1)), axis=1).astype('<f4')
        attributes['TEXCOORD_0'] = len(doc['accessors'])
        doc['accessors'].append(dict(componentType=5126, type='VEC2', count=len(uv),
                                     bufferView=len(doc['bufferViews']), min=uv.min(0).tolist(), max=uv.max(0).tolist()))
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=uv.nbytes, target=34962))
        binary.extend(uv.tobytes())
    doc['buffers'][0]['byteLength'] = len(binary)
    encoded = json.dumps(doc, separators=(',', ':')).encode()
    encoded += b' '*(-len(encoded) % 4)
    header = struct.pack('<4s3I4s', b'glTF', 2, 28+len(encoded)+len(binary), len(encoded), b'JSON')
    with dest.open('xb') as f:
        f.write(header+encoded+struct.pack('<I4s', len(binary), b'BIN\0')+binary)


def stone_study(scene):
    """Optional C, shader only. 3D world position in metres, independent of low-resolution input maps."""
    mat = bpy.data.materials.new('Veyr | limestone study')
    mat.use_nodes = True
    graph = mat.node_tree
    bsdf = graph.nodes.get('Principled BSDF')

    def node(kind, **settings):
        n = graph.nodes.new('ShaderNode'+kind)
        for key, val in settings.items():
            if isinstance(val, bpy.types.NodeSocket):
                graph.links.new(val, n.inputs[key])
            else:
                n.inputs[key].default_value = val
        return n

    def math_node(kind, a, b):
        n = node('Math')
        n.operation = kind
        for i, x in enumerate((a, b)):
            if isinstance(x, bpy.types.NodeSocket):
                graph.links.new(x, n.inputs[i])
            else:
                n.inputs[i].default_value = x
        return n.outputs[0]

    def noise(p, size, detail, rough):
        return node('TexNoise', Vector=p, Scale=size, Detail=detail, Roughness=rough).outputs['Fac']

    def remap(x, lo, hi, start=0., end=1.):
        return node('MapRange', Value=x, **{'From Min': lo, 'From Max': hi,
                                           'To Min': start, 'To Max': end}).outputs[0]

    def add(x, y):
        return math_node('ADD', x, y)

    def scale(x, y):
        return math_node('MULTIPLY', x, y)

    p = node('NewGeometry').outputs['Position']
    layers = node('VectorMath')
    layers.operation = 'MULTIPLY'
    graph.links.new(p, layers.inputs[0])
    layers.inputs[1].default_value = (1.1, 1., 8.4)
    strata = noise(layers.outputs[0], 3.3, 7., .67)
    lime = noise(p, 17, 7., .72)
    fleck = noise(p, 95, 4., .64)
    pore = remap(noise(p, 197, 2., .6), .626, .744)
    mineral = remap(add(scale(strata, .43), scale(lime, .57)), .325, .665)
    value = add(add(scale(mineral, .62), scale(fleck, .66)), scale(pore, -.29))
    ramp = node('ValToRGB', Fac=value)
    colors = ramp.color_ramp.elements
    colors[0].color, colors[1].color = (.033, .022, .012, 1), (.46, .376, .256, 1)
    colors.new(.39).color = (.095, .067, .041, 1)
    colors.new(.63).color = (.192, .16, .127, 1)
    colors.new(.78).color = (.327, .269, .2, 1)
    graph.links.new(ramp.outputs[0], bsdf.inputs['Base Color'])
    graph.links.new(remap(fleck, .26, .74, .91, .62), bsdf.inputs['Roughness'])
    base = node('Bevel', Radius=.006)
    base.samples = 6
    macro = node('Bump', Height=add(strata, lime), Normal=base.outputs[0], Strength=.74, Distance=.006)
    micro = node('Bump', Height=add(fleck, scale(pore, -.25)), Normal=macro.outputs[0],
                 Strength=.78, Distance=.0014)
    graph.links.new(micro.outputs[0], bsdf.inputs['Normal'])
    for name in DOOR:
        scene.objects[name].data.materials[0] = mat


def review(args):
    views = cameras(args.game)
    for state, digest in MODELS.items():
        check(sha(args.assets/(state+'.glb')) == digest, 'input drift: '+state)
    out = args.out
    check(not out.exists() and not any((d/'.git').is_file() or (d/'.git/HEAD').is_file() for d in out.parents)
          and not any(d in out.parents for d in [args.game, args.assets, Path(__file__).resolve().parent]),
          'use a new external output directory')
    out.mkdir(parents=True)
    report = dict(blender=bpy.app.version_string, inputs=MODELS, game=veyr_fit.PINS, script_r3=R3,
                  camera=views, lights=LIGHTS, width=args.width, samples=args.samples, results={})
    for state in MODELS:
        src = args.assets/(state+'.glb')
        dest = out/(state+'-metric.glb')
        metric_copy(src, dest)
        for tag, path in [('A', src), ('B', dest)]:
            scene = load(path, state)
            bounds = frame_signature(scene)
            check(bounds == [[[-.75,-3.975,0],[-.6,-3.725,2.2]], [[.6,-3.975,0],[.75,-3.725,2.2]],
                             [[-.75,-3.975,2.2],[.75,-3.725,2.4]]], 'opening drift')
            measures = texels(scene)
            check(len(measures) == 36, 'triangle count drift')
            if tag == 'A':
                check(max(r['ratio'] for r in measures) > 11, 'missing negative control')
            else:
                check(all(r['positive'] and r['ratio'] < 1.0001 and
                          max(abs(r[k]-128) for k in ('horizontal','vertical')) < .002
                          for r in measures), 'distortion or mirror')
            record = dict(sha256=sha(path), frame_bounds=bounds, densities=measures, linear_Y={})
            report['results'][state+'-'+tag] = record
            print('CHECK', state, tag, max(r['ratio'] for r in measures), flush=True)
            if args.limestone and tag == 'B':
                rig(scene, args.width, args.samples)
                stone_study(scene)
                report['results'][state+'-C'] = dict(linear_Y={
                    k: render(scene, view, out/f'{state}-C-{k}') for k, view in views.items() if k != 'W'})
            if args.render:
                rig(scene, args.width, args.samples)
                for name, view in views.items():
                    if name == 'W' and tag == 'B':
                        continue
                    light = render(scene, view, out/f'{state}-{tag}-{name}')
                    record['linear_Y'][name] = light
                    check(light, 'no frame pixels')
                    print('RENDER', state, tag, name, light, flush=True)
    (out/'review.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
    print('PASS Veyr scale, Blender only')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('game', 'assets', 'out'):
        parser.add_argument(arg, type=lambda x: Path(x).resolve())
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--render', action='store_true', help='A vs B, original embedded maps')
    modes.add_argument('--limestone', action='store_true', help='C only, optional Cycles shader trial')
    parser.add_argument('--width', type=int, default=960)
    parser.add_argument('--samples', type=int, default=48)
    options = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    check(options.width >= 320 and options.width % 16 == 0 and options.samples > 0, 'invalid render size')
    review(options)
