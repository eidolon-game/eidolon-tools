"""R8. Tangent-only candidate for the pinned department 12 catacomb pier."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
import slice_gate as r7
from slice_gate import require, array

GATE = 'fec96b1524f02e154be0623c6321ed82c9448a3c05042d224758a15abe974052'
NAME = 'catacomb_pier_tangent.glb'


def unit(value, label):
    size = np.linalg.norm(value)
    require(np.isfinite(size) and size > 1e-10, 'degenerate '+label)
    return value/size


def frame(pos, normals, tex, triangles):
    """Only for flat, rectangular charts. Do not approximate smoothing across shared indices."""
    require(len(pos) == len(tex) == len(normals) and np.isfinite(tex).all(), 'attribute layout')
    require(np.array_equal(np.sort(triangles.ravel()), np.arange(len(pos))), 'split corners required')
    result = np.zeros((len(pos), 4), dtype='<f4')
    for ids in triangles:
        edges = pos[ids[1:]].astype(float) - pos[ids[0]]
        plane = unit(np.cross(*edges), 'face')
        # Blender's V = 1 - glTF V. Work in the chart used by Blender for the normal map.
        delta = (tex[ids[1:]].astype(float) - tex[ids[0]]) * [1., -1.]
        require(abs(np.linalg.det(delta)) > 1e-10 and np.linalg.cond(delta) < 1e6, 'degenerate UV')
        du, dv = np.linalg.solve(delta, edges)
        for j in ids:
            n = unit(normals[j].astype(float), 'normal')
            require(n @ plane > .99999, 'flat shading required')
            t = unit(du - n*(n @ du), 'tangent')
            orientation = np.cross(n, t) @ unit(dv, 'bitangent')
            require(abs(orientation) > .99999, 'non-rectangular chart')
            result[j] = (*t, np.sign(orientation))
    # Remove roundoff near zero so identical cap and shaft frames share a single stream.
    result[abs(result) < 1e-12] = 0
    return result


def expected(doc, binary, p):
    attrs = p['attributes']
    require(doc['materials'][p['material']]['normalTexture'].get('texCoord', 0) == 0, 'unexpected UV set')
    pos, normals, uv = (array(doc, binary, attrs[k], k) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0'))
    indices = array(doc, binary, p['indices'], 'indices').reshape(-1, 3)
    return frame(pos, normals, uv, indices)


def build(api, src):
    doc, binary = api.decode_glb(src)
    cache = {}
    for _, p, _ in r7.instances(doc):
        attrs = p['attributes']
        require('TANGENT' not in attrs, 'never replace existing frames')
        values = expected(doc, binary, p)
        payload = values.tobytes()
        if payload not in cache:
            view = api.append_view(doc, binary, payload, 34962)
            cache[payload] = len(doc['accessors'])
            doc['accessors'].append(dict(bufferView=view, componentType=5126, type='VEC4', count=len(values)))
        attrs['TANGENT'] = cache[payload]
    return api.encode_glb(doc, binary)


def verify(api, src, output, item):
    base, old = api.decode_glb(src)
    doc, data = api.decode_glb(output)
    require(data.startswith(old), 'original binary changed')
    restored = deepcopy(doc)
    i, j = len(base['accessors']), len(base['bufferViews'])
    require(len(doc['accessors']) == i+1 and len(doc['bufferViews']) == j+1, 'unexpected layout')
    require(restored['accessors'].pop() == dict(bufferView=j, componentType=5126, type='VEC4', count=36),
            'tangent accessor')
    require(restored['bufferViews'].pop() == dict(buffer=0, byteOffset=len(old), byteLength=576, target=34962)
            and len(data) == len(old)+576 == doc['buffers'][0]['byteLength'], 'tangent buffer')
    restored['buffers'][0]['byteLength'] = len(old)
    stats = {}
    for name, p, _ in r7.instances(restored):
        require(p['attributes'].pop('TANGENT', None) == i, 'unmapped tangent')
        t = array(doc, data, i, 'TANGENT')
        ref = expected(base, old, p)
        require(np.array_equal(t[:, 3], ref[:, 3]), 'orientation mismatch')
        require(np.allclose(t[:, :3], ref[:, :3], atol=1e-6, rtol=0), 'direction mismatch')
        stats[name] = dict(positive=int(sum(t[:, 3] > 0)), negative=int(sum(t[:, 3] < 0)))
    require(restored == base, 'original JSON changed')
    def check(d, b):
        return r7.inspect(d, b, item['size_m'], 128, item['collision_boxes'])
    a, b = check(base, old), check(doc, data)
    require(a['findings'] == ['TANGENTS_PENDING'] and a['missing'] == 3, 'negative control')
    require(b['status'] == 'PASS' and b['tangent'] == 3 and b['missing'] == 0, 'gate regression')
    return dict(source=sha256(src).hexdigest(), candidate=sha256(output).hexdigest(), sign=stats,
                before=a, after=b, preserved_binary_bytes=len(old), added_binary_bytes=len(data)-len(old),
                extra_file_bytes=len(output)-len(src), unreal='NOT_RUN')


def inputs(cloud, root):
    r7.pinned(Path(r7.__file__), GATE)
    api, _ = r7.tools(cloud)
    kit = json.loads(r7.pinned(root/'manifest.json', r7.KIT))
    item = next(a for a in kit['assets'] if a['id'] == 'env_asset_catacomb_pier')
    name = item['glb']
    return api, item, r7.pinned(root/name, item['sha256'][name])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('cloud', 'input', 'out'):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument('--blender', action='store_true')
    args = cli.parse_args()
    out = args.out
    require(not out.exists() and not any((p/'.git/HEAD').is_file() or (p/'.git').is_file() for p in out.parents)
            and not any(p in out.parents for p in [args.cloud, args.input, Path(__file__).resolve().parent]),
            'new external output required')
    api, item, source = inputs(args.cloud, args.input)
    model = build(api, source)
    report = verify(api, source, model, item)
    out.mkdir(parents=True)
    (out/NAME).write_bytes(model)
    if args.blender:
        subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-t', '4',
                        '-P', str(Path(__file__).with_name('pier_blender.py').resolve()), '--',
                        str(args.input/item['glb']), str(out/NAME), str(out/'blender')], check=True)
    report['blender'] = 'see blender/check.json' if args.blender else 'NOT_RUN'
    (out/'gate.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print('R7 inspect on catacomb_pier only: REVIEW -> PASS. Unreal NOT_RUN.', report['candidate'])


if __name__ == '__main__':
    main()
