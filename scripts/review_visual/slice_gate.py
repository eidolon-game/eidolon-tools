"""R7. Offline static GLB review for a fixed subset of First Descent, never an Unreal test."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from itertools import product
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
KIT = '2bf84fceb56231084dddde892f594f490351d18376eed5db989a8aedfeaae5d5'
CATALOG = 'b8ad313dcce357c074bcd9cb56354c0a406491a95de886bce88a41b31c78ac8a'
VALDRIS = '3fd8bfe12b8991903d08fb74f6d20de6f39353a216aa6064cb0ddf6f38328e54'
SWORD = 'first-descent/valdris_recruit_sword.glb'
PBR = 'e3a4141d5f70cb70e7b30ffd334486f4f41e289347b12658a4e4a54a9ed3eafa'
REPAIRED = 'ee5d1b699edd70134c4c481fda08fe84af559626ae5f4209d422ba1dc5af0f7d'
MODULES = {
    'refine_catalog_surfaces.py': '0317b3eb389bddf7d97fcbf596053558e14b266a89135da3383783b4d56e517d',
    'surface_tiles.py': 'dd4c4fb90a628721f29e9771424c8f9afb9efb5d171db01a750313696e819d01',
    'check_catalog_surfaces.py': '58325aa6165a3cab65332c61ccf26b9ad90729c50ba291c37b420f7748253a40',
}
NAMES = ('wall_stone', 'floor_stone', 'table_oak', 'chair_oak', 'bed_child', 'storage_crate',
         'toy_wood', 'forge_anvil', 'dorm_bunk', 'catacomb_pier')


def require(test, reason):
    if not test:
        raise ValueError(reason)


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f'input drift: {path.name}')
    return raw


def tools(root):
    require(__debug__, 'run without -O to preserve the catalog assertions')
    scripts = root/'scripts/assets'
    for name, digest in MODULES.items():
        pinned(scripts/name, digest)
    sys.path.insert(0, str(scripts.resolve()))
    import refine_catalog_surfaces as api
    import check_catalog_surfaces as checker
    require(api.PREVIEW_ROOT.resolve() == (root/'previews').resolve(), 'wrong validator checkout')
    return api, checker


def array(doc, binary, index, attr):
    acc = doc['accessors'][index]
    view = doc['bufferViews'][acc['bufferView']]
    n = acc['count']
    kind = acc['componentType']
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[acc['type']]
    require(kind in ((5123, 5125) if attr == 'indices' else (5126,)) and 'sparse' not in acc and
            not acc.get('normalized') and n > 0 and view['buffer'] == 0, 'unsupported accessor')
    require(width == {'indices': 1, 'POSITION': 3, 'NORMAL': 3, 'TANGENT': 4, 'TEXCOORD_0': 2}[attr],
            'wrong component count')
    offset = acc.get('byteOffset', 0)
    base = view.get('byteOffset', 0)
    dtype = np.dtype({5123: '<u2', 5125: '<u4', 5126: '<f4'}[kind])
    size = width*dtype.itemsize
    stride = view.get('byteStride', size)
    require(min(offset, base) >= 0 and stride >= size and offset+(n-1)*stride+size <= view['byteLength']
            and base+view['byteLength'] <= len(binary), 'invalid byte range')
    values = np.ndarray((n, width), dtype, binary, base+offset, (stride, dtype.itemsize))
    require(np.isfinite(values).all(), 'non-finite '+attr)
    return values


def local(node):
    if 'matrix' in node:
        require(not any(k in node for k in ('rotation', 'scale', 'translation')), 'mixed transform')
        return np.asarray(node['matrix'], dtype=float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    require(abs(x*x+y*y+z*z+w*w-1) < .001, 'rotation')
    rot = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                    [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                    [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    matrix = np.eye(4)
    matrix[:3, :3] = rot @ np.diag(node.get('scale', [1]*3))
    matrix[:3, 3] = node.get('translation', [0]*3)
    return matrix


def instances(doc):
    require(not doc.get('skins') and not doc.get('animations'), 'only static models supported')
    stack = [(i, np.eye(4)) for i in doc['scenes'][doc['scene']]['nodes']]
    visited = set()
    while stack:
        i, parent = stack.pop()
        require(i not in visited, 'node used twice')
        visited.add(i)
        node = doc['nodes'][i]
        world = parent @ local(node)
        require(np.isfinite(world).all() and np.linalg.det(world[:3, :3]) > 0 and
                np.allclose(world[3], [0, 0, 0, 1]), 'unsupported transform')
        stack.extend((j, world) for j in node.get('children', []))
        if 'mesh' in node:
            for p in doc['meshes'][node['mesh']]['primitives']:
                yield node['name'], p, world


def maps(doc, data, materials, expected):
    sizes = {}
    for i in materials:
        mat = doc['materials'][i]
        pbr = mat['pbrMetallicRoughness']
        refs = [pbr.get('baseColorTexture'), pbr.get('metallicRoughnessTexture'), mat.get('normalTexture')]
        if not expected:
            require(not any(refs), 'unexpected maps on scalar reference')
            continue
        require(all(refs), 'missing PBR slot')
        sources = []
        for ref in refs:
            require(ref.get('texCoord', 0) == 0 and not ref.get('extensions'), 'unsupported texture UV')
            require(0 <= ref['index'] < len(doc['textures']), 'missing texture')
            j = doc['textures'][ref['index']]['source']
            require(0 <= j < len(doc['images']), 'missing image')
            sources.append(j)
            if j in sizes:
                continue
            image = doc['images'][j]
            require('bufferView' in image and 'uri' not in image, 'embedded maps required')
            v = doc['bufferViews'][image['bufferView']]
            start, size = v.get('byteOffset', 0), v['byteLength']
            require(v['buffer'] == 0 and 0 <= start < start+size <= len(data), 'invalid image range')
            raw = data[start:start+size]
            with Image.open(BytesIO(raw)) as im:
                require(image['mimeType'] == Image.MIME[im.format] and im.size == (expected, expected),
                        'map format or size')
                sizes[j] = im.size
                im.verify()
            with Image.open(BytesIO(raw)) as im:
                im.load()
        require(len(set(sources)) == 3, 'map roles aliased')
    return len(sizes)


def inspect(doc, data, expected, resolution, boxes=None, collision=None, part_bounds=False):
    """Measure world-space extents, face area and metres-to-texels Jacobians on the active scene."""
    parts = list(instances(doc))
    proxy = collision is not None
    count = 0 if proxy else maps(doc, data, {p['material'] for _, p, _ in parts}, resolution)
    if proxy:
        require(not any(doc.get(k) for k in ('images', 'textures', 'materials')), 'collision contains render data')
    points, densities, ratios, flat, corners_all = [], [], [], [], []
    triangles = missing = tangents = 0
    seen = set()
    for name, p, transform in parts:
        require(p.get('mode', 4) == 4 and not p.get('targets'), 'expected static triangles')
        attrs = p['attributes']
        def channel(k):
            return array(doc, data, attrs[k], k)
        xyz = channel('POSITION').astype(float)
        indices = array(doc, data, p['indices'], 'indices').reshape(-1, 3)
        require(indices.max() < len(xyz), 'index range')
        # glTF Y-up to Blender Z-up. Inputs and geometry dimensions are in metres.
        world = xyz @ transform[:3, :3].T + transform[:3, 3]
        world = world[:, [0, 2, 1]]*[1, -1, 1]
        points.append(world)
        bounds = np.array(list(product(*zip(xyz.min(0), xyz.max(0)))))
        corners_all.append((bounds @ transform[:3, :3].T + transform[:3, 3])[:, [0, 2, 1]])
        edges = world[indices[:, 1:]] - world[indices[:, :1]]
        cross = np.cross(edges[:, 0], edges[:, 1])
        area2 = np.linalg.norm(cross, axis=1)
        require(np.min(area2) > 1e-12, 'degenerate geometry')
        triangles += len(indices)
        if proxy:
            require(name.startswith('UCX_'+collision+'_') and name not in seen and
                    'material' not in p and set(attrs) == {'POSITION'}, 'bad proxy identity')
            seen.add(name)
            sides = np.sort(np.vstack([indices[:, [i,(i+1)%3]] for i in range(3)]), axis=1)
            require(np.all(np.unique(sides, axis=0, return_counts=True)[1] == 2), 'open proxy')
            j = int(name.rsplit('_', 1)[1])
            require(name == f'UCX_{collision}_{j:02}' and 0 <= j < len(boxes), 'wrong proxy index')
            center, size = (np.array(boxes[j][key]) for key in ('center_m', 'size_m'))
            corners = (world-center)/(size/2)
            require(len(indices) == 12 and len(np.unique(indices)) == 8 and
                    np.allclose(abs(corners), 1, atol=.0001) and len(np.unique(np.sign(corners), axis=0)) == 8
                    and np.all((np.ptp(corners[indices], axis=1) < .0001).sum(axis=1) == 1)
                    and np.all((cross*(world[indices[:, 0]]-center)).sum(1) > 0), 'collision box mismatch')
            continue
        require(not name.startswith(('UCX_', 'UBX_', 'UCP_', 'USP_')), 'collision in visible scene')
        require('NORMAL' in attrs, 'missing normals')
        normals = channel('NORMAL')
        require(len(normals) == len(xyz) and np.max(abs(np.linalg.norm(normals, axis=1)-1)) < .001,
                'normal length')
        transformed = normals @ np.linalg.inv(transform[:3, :3])
        require(np.all((transformed[indices].mean(1)[:, [0, 2, 1]]*[1,-1,1]*cross).sum(1)>0), 'normal winding')
        if not resolution:
            continue
        if 'TANGENT' not in attrs:
            missing += 1
        else:
            t = channel('TANGENT')
            require(len(t) == len(xyz) and np.all(abs(t[:, 3]) == 1) and
                    np.max(abs(np.linalg.norm(t[:, :3], axis=1)-1)) < .001 and
                    np.max(abs((t[:, :3]*normals).sum(1))) < .001, 'invalid tangent frame')
            tangents += 1
        uv = channel('TEXCOORD_0').astype(float)
        require(len(uv) == len(xyz), 'UV count')
        delta = uv[indices[:, 1:]] - uv[indices[:, :1]]
        good = abs(np.linalg.det(delta)) > 1e-12
        for j in np.where(~good)[0]:
            flat.append([name, p['indices'], int(j), round(float(area2[j])*5e5, 6)])
        if good.any():
            # Triangle basis X = first edge, Y = orthogonal direction in its plane.
            metric = np.linalg.cholesky(edges[good] @ edges[good].transpose(0,2,1))
            sv = np.linalg.svd(np.linalg.solve(metric, delta[good]*resolution), compute_uv=False)
            densities.extend(np.sqrt(sv[:,0]*sv[:,1]))
            ratios.extend(sv[:,0]/sv[:,1])
    if proxy:
        require(len(seen) == len(boxes), 'incomplete proxies')
    vertices = np.concatenate(points)
    dimensions = np.ptp(vertices, axis=0)
    envelope = np.ptp(np.concatenate(corners_all), axis=0)
    if part_bounds:
        require(np.allclose(envelope, expected, atol=.0001, rtol=0), 'declared part bounds')
    elif expected is not None:
        require(np.allclose(dimensions, expected, rtol=0, atol=.0001), 'scale mismatch')
    else:
        require(abs(dimensions[2]-1.022)<.0001, 'sword length')
    if boxes is not None:
        require(np.allclose(vertices.min(0), [-dimensions[0]/2,-dimensions[1]/2,0], atol=.0001), 'pivot')
    reasons = []
    if missing:
        reasons.append('TANGENTS_PENDING')
    if ratios and max(ratios) > 8:
        reasons.append('UV_STRETCH')
    density = np.percentile(densities, [5, 50, 95]) if densities else None
    if density is not None and density[2] > 4*density[0]:
        reasons.append('UV_SPREAD')
    if flat:
        reasons.append('UV_ZERO')
    return dict(envelope_cm=np.round(envelope*100, 4).tolist(), status='BLOCK' if flat else 'REVIEW' if reasons else 'PASS', findings=reasons,
                size_cm=np.round(dimensions*100, 4).tolist(), primitives=len(parts), triangles=triangles,
                images=count, mapped=missing+tangents, tangent=tangents, missing=missing,
                texels_m_p05_p50_p95=np.round(density, 2).tolist() if density is not None else [],
                stretch_max=round(float(max(ratios)), 3) if ratios else None,
                stretched=int(np.sum(np.array(ratios)>8)), flat=flat)


def repair(api, source):
    """Change U only on the eight disjoint blade-cap vertices of the exact review GLB."""
    require(sha256(source).hexdigest() == PBR, 'wrong PBR revision')
    doc, data = api.decode_glb(source)
    prim = doc['meshes'][0]['primitives'][0]
    attrs = prim['attributes']
    pos = api.position_array(doc, data, attrs['POSITION'])
    uv = array(doc, data, attrs['TEXCOORD_0'], 'TEXCOORD_0')
    tri = array(doc, data, prim['indices'], 'indices').reshape(-1, 3)
    bad = abs(np.linalg.det(uv[tri[:, 1:]]-uv[tri[:, :1]])) <= 1e-12
    ids = np.unique(tri[bad])
    require(bad.sum() == 6 and len(ids) == 8 and not np.intersect1d(ids, tri[~bad]).size
            and np.allclose(pos[ids, 1], .105), 'unexpected cap connectivity')
    # V is already -X / blade length + 0.5. Map U along Z instead of the constant Y.
    uv[ids, 0] = .96 + pos[ids, 2]/np.ptp(pos[:, 1])
    return source[:-len(data)]+data


def run(cloud, kit, out, fix=False, existing=None):
    inputs = [cloud, kit, Path(__file__).resolve().parent] + ([existing] if existing else [])
    require(not out.exists() and not any(d in out.parents for d in inputs) and
            not any((d/'.git').is_file() or (d/'.git/HEAD').is_file() for d in out.parents), 'use new external output')
    api, checker = tools(cloud)
    catalog = json.loads(pinned(api.PREVIEW_ROOT/'art-fidelity/manifest.json', CATALOG))
    record = next(m for m in catalog['models'] if m['asset'] == SWORD)
    fine = api.PREVIEW_ROOT/'art-fidelity/valdris'
    ref = next(m for m in json.loads(pinned(fine/'manifest.json', VALDRIS))['assets']
               if m['asset'] == Path(SWORD).name)
    specs = json.loads(pinned(kit/'manifest.json', KIT))
    require((specs['units'], specs['authoring_axes'], specs['glb_axes']) == ('m', 'Z-up', 'Y-up'), 'unit contract')
    out.mkdir(parents=True)
    rows = {}

    def visit(key, path, digest, *args, **kwargs):
        row = rows[key] = dict(file=path.name, expected_sha256=digest, status='BLOCK')
        try:
            raw = path.read_bytes()
            row['sha256'] = sha256(raw).hexdigest()
            require(row['sha256'] == digest, 'SHA mismatch')
            row.update(inspect(*api.decode_glb(raw), *args, **kwargs))
        except (OSError, ValueError, KeyError, IndexError, TypeError, np.linalg.LinAlgError) as e:
            row['error'] = str(e).replace(str(path), path.name)
        return row

    for name in NAMES:
        item = next(a for a in specs['assets'] if a['id'] == 'env_asset_'+name)
        visual, proxy = item['glb'], item['collision_glb']
        require(visual != proxy and (kit/visual).resolve() != (kit/proxy).resolve(), 'shared proxy file')
        visit(name, kit/visual, item['sha256'][visual], item['size_m'], 128, item['collision_boxes'])
        visit(name+'-UCX', kit/proxy, item['sha256'][proxy], item['size_m'], None, item['collision_boxes'], name)
    base = api.PREVIEW_ROOT/SWORD
    scalar = visit('sword-source', base, record['source_sha256'], None, None)
    visit('sword-refined', fine/ref['asset'], ref['sha256'], ref['dimensions_m'], 256, part_bounds=True)
    pbr_root = existing or out/'pbr'
    src = pbr_root/SWORD
    if not existing and scalar['status'] != 'BLOCK':
        api.upgrade(base, src, catalog['resolution'])
    original = visit('sword-pbr', src, PBR, None, 1024)
    if 'flat' in original and scalar['status'] != 'BLOCK':
        checker.inspect_model(record, pbr_root, catalog['resolution'])
        if fix:
            raw = repair(api, src.read_bytes())
            dest = out/'sword-cap-uv.glb'
            dest.write_bytes(raw)
            candidate = visit('sword-cap-uv', dest, REPAIRED, None, 1024)
            if candidate['status'] != 'BLOCK' and original.get('flat'):
                original['replaced_by'] = 'sword-cap-uv'
    active = [r for r in rows.values() if 'replaced_by' not in r]
    status = 'BLOCK' if any(r['status']=='BLOCK' for r in active) else (
             'REVIEW' if any(r['status']=='REVIEW' for r in active) else 'PASS')
    doc = dict(status=status, unreal='NOT_RUN', assets=rows, inputs=dict(kit=KIT, catalog=CATALOG, refined=VALDRIS))
    (out/'gate.json').write_text(json.dumps(doc, indent=2, sort_keys=True)+'\n')
    for name, row in rows.items():
        print(row['status'], name, row.get('error') or ', '.join(row.get('findings', [])))
    print(status, len(rows), 'rows. Offline only. Unreal NOT_RUN')
    return 2 if status == 'BLOCK' else int(status == 'REVIEW')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('cloud', 'kit', 'out'):
        cli.add_argument(key, type=lambda x: Path(x).resolve())
    cli.add_argument('--pbr', dest='existing', type=lambda x: Path(x).resolve(),
                     help='read an existing review folder instead of regenerating just the sword')
    cli.add_argument('--repair', dest='fix', action='store_true', help='emit a separate blade-cap candidate')
    raise SystemExit(run(**vars(cli.parse_args())))
