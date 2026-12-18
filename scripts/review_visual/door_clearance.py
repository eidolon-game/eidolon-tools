"""R9: exact offline straight sweeps on two distinct, pinned First Descent references."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

import numpy as np

sys.dont_write_bytecode = True
import slice_gate as r7
from slice_gate import require, pinned

GATE = 'fec96b1524f02e154be0623c6321ed82c9448a3c05042d224758a15abe974052'
GEN = 'eb06999a06fca3533fc5b9437bede71285545d05263b39cb651e1a1d7fb2c2c4'
CHAR = 'eaefe6d34e1bd7f8d42e5e33bca43dfa7e2808a2ecf20deaa4f834c979dead06'
LEVEL = '6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf'
SPEC = '42f8373072a8412fcf0784186368f2cd1502b0384ef3a5dafdb80b1066d60784'
STUDY = '8842a793f80d1ebb55a9bf2ba22e49d42abb81e4d41fdbb8289d35b76b5686a2'
EPS = .001  # centimetres, numerical tolerance only


def same(a, b, why):
    require(np.shape(a) == np.shape(b) and np.allclose(a, b, atol=EPS, rtol=0), why)


def box(center, size):
    return np.array(center) + np.array([[-.5], [.5]]) * size


def sweep(parts, path, lateral, capsule):
    """Exact distance of swept capsule axis (a rectangle) to each axis-aligned solid."""
    radius, half = capsule
    require(0 < radius <= half and path[0] < path[1], 'invalid sweep')
    low = np.array([lateral, path[0], radius])
    high = np.array([lateral, path[1], 2*half-radius])
    d = {}
    for name, (lo, hi) in parts.items():
        gap = np.maximum(0, np.maximum(lo-high, low-hi))
        d[name] = float(np.linalg.norm(gap)-radius)
    hit = min(d, key=d.get)
    state = 'intersect' if d[hit] < -EPS else 'touch' if d[hit] <= EPS else 'clear'
    return dict(state=state, nearest=hit, axis_gap_minus_radius_cm=round(d[hit], 4))


def check(floors, seam_axis, parts, path, capsule, width, height, leaf=None):
    # Coordinates = lateral, forward, up relative to the centre of the threshold at the feet.
    radius, half = capsule
    a, b = floors
    same([a[1, seam_axis], b[0, seam_axis]], [0, 0], 'floor seam')
    for floor in floors:
        same(floor[1]-floor[0], [200, 200, 18], 'floor scale')
        same(floor[:, 2], [-18, 0], 'floor support')
    other = 1-seam_axis
    same(a[:, other], b[:, other], 'staggered floor')
    same([parts['left'][1, 0], parts['right'][0, 0]], [-width/2, width/2], 'jambs')
    same([parts[x][0, 2] for x in ('left', 'right', 'header')], [0, 0, height], 'sill/header')
    for name in ('left', 'right', 'header'):
        same(parts[name][:, 1], [-12.5, 12.5], 'frame depth')
    require(parts['header'][0, 0] <= -width/2+EPS and parts['header'][1, 0] >= width/2-EPS,
            'header coverage')
    margin = width/2-radius
    require(margin > 1 and height > 2*half, 'centred passage obstructed')
    offsets = sorted({0, -25, 25, *(s*(margin+i) for s in (-1, 1) for i in (-1, 0, 1))})
    results = {}
    for y in offsets:
        require(a[0, 0]-EPS <= y <= b[1, 0]+EPS and a[0, 1]-EPS <= path[0] < path[1] <= b[1, 1]+EPS,
                'unsupported foot path')
        sample = sweep(parts, path, y, capsule)
        want = 'clear' if abs(y) < margin else 'touch' if abs(y) == margin else 'intersect'
        require(sample['state'] == want, 'unexpected '+str(y)+' cm sweep')
        results[f'{y:g}'] = sample
    result = dict(floors_cm=np.round(floors, 4).tolist(), clear_opening_cm=[width, height],
                  jamb_clearance_cm=margin, overhead_cm=height-2*half, path_cm=path,
                  frame_cm={k: np.round(parts[k], 4).tolist() for k in ('left','right','header')},
                  open_by_offset_cm=results)
    if leaf is not None:
        same(leaf, [[-width/2, -12.5, 0], [width/2, 12.5, height]], 'gate coverage')
        closed = sweep({'leaf':leaf}, path, 0, capsule)
        require(closed['state'] == 'intersect', 'closed gate bypass')
        start = float(leaf[0, 1]-radius)
        for dx, state in ((-1, 'clear'), (0, 'touch'), (1, 'intersect')):
            sample = sweep({'leaf':leaf}, (path[0], start+dx), 0, capsule)
            require(sample['state'] == state, 'closed gate contact')
        result['closed_centre_first_contact_cm'] = start
    return result


def campaign(game):
    raw = pinned(game/'Source/Eidolon/EidolonCharacter.cpp', CHAR)
    [(r, h)] = re.findall(rb'InitCapsuleSize\((\d+)\.f, (\d+)\.f\)', raw)
    capsule = int(r), int(h)
    script = game/'scripts/create_first_descent_floor.py'
    pinned(script, GEN)
    spec = importlib.util.spec_from_file_location('floor_source', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pinned(module.LAYOUT_PATH, LEVEL)
    layout, cells, gate = module.read_layout()
    require(gate == (10, 2), 'unexpected gate')
    boxes, moving = {}, []

    class StopAtMarkers(Exception):
        pass

    def stop(*args):
        raise StopAtMarkers

    def collect(label, position, dimensions, movable=False):
        require(label not in boxes, 'duplicate label')
        # Game X is travel and Y is lateral. Cube origin is at its centre.
        boxes[label] = box(position, dimensions)[:, [1, 0, 2]] - [500, 2000, 0]
        if movable:
            moving.append(label)

    # Only evaluate the generator's dimension calls. No Unreal module, actors, assets or map.
    module.create_graybox = lambda *args: (None, None, stop, collect)
    try:
        module.build_map(SimpleNamespace(TargetPoint=None), layout, cells, gate)
    except StopAtMarkers:
        pass
    require(moving == ['abyss_001_combat_gate'], 'gate identity')
    floors = [boxes['floor_09_02'], boxes['floor_10_02']]
    static = dict(left=boxes['gate_jamb_-1'], right=boxes['gate_jamb_1'], header=boxes['gate_header'])
    # Include side walls and ceilings for the short crossing, without treating the floor as an obstacle.
    static.update({k:v for k, v in boxes.items() if k.startswith(('wall_', 'ceiling_'))})
    result = check(floors, 1, static, [-100,100], capsule, 150, 240, boxes[moving[0]])
    return capsule, result


def bounds(doc, data, names=None):
    """Use only referenced corners after node transforms. Convert Y-up metres to Z-up cm."""
    found = {}
    for name, p, transform in r7.instances(doc):
        if names is not None and name not in names:
            continue
        require(name not in found, 'duplicate part')
        xyz = r7.array(doc, data, p['attributes']['POSITION'], 'POSITION').astype(float)
        idx = r7.array(doc, data, p['indices'], 'indices').reshape(-1)
        q = xyz[idx] @ transform[:3,:3].T + transform[:3,3]
        q = q[:, [0,2,1]] * [100,-100,100]
        corners = np.array([q.min(0), q.max(0)])
        require(len(idx) == 36 and np.all(np.min(abs(q-corners[:,None,:]), axis=0) < EPS), 'non-box')
        found[name] = corners
    if names is not None:
        require(set(found) == names, 'missing placed part')
    return found


def study(cloud, inputs, capsule):
    api, _ = r7.tools(cloud)
    kit, root = inputs/'kit', inputs/'study'
    catalog = json.loads(pinned(kit/'manifest.json', r7.KIT))
    spec = json.loads(pinned(root/'kit-manifest.json', SPEC))
    plan = json.loads(pinned(root/'assembly-studies.json', STUDY))
    generated = json.loads(pinned(root/'assembly-manifest.json', plan['source_manifest_sha256']))
    record = next(x for x in generated['assemblies'] if x['id'] == 'env_study_abyss_trial')
    require(record['floor_id'] == 'abyss_001' and record['placements'][:len(plan['shell'])] == plan['shell'],
            'study position mismatch')
    raw = pinned(root/'abyss_trial.glb', record['sha256']['abyss_trial.glb'])
    slots = [(4,'floor_stone',1), (8,'floor_stone',1), (20,'door_frame',3)]
    names = {f'{k}_{i}_{j}' for i,k,n in slots for j in range(n)}
    placed = bounds(*api.decode_glb(raw), names)
    modules, projected = {}, {}
    for i, k, n in slots:
        instance = plan['shell'][i]
        asset = 'env_asset_'+k
        require(instance['asset_id'] == asset and instance['yaw_deg'] == 0, 'unexpected placement')
        item = next(a for a in catalog['assets'] if a['id'] == asset)
        info = next(a for a in spec['assets'] if a['id'] == asset)
        require(info['pivot'] == 'bottom_center', 'pivot contract')
        same(np.array(item['size_m'])*100, info['size_cm'], 'units')
        if k not in modules:
            modules[k] = []
            for field in ('glb','collision_glb'):
                filename = item[field]
                doc, data = api.decode_glb(pinned(kit/filename, item['sha256'][filename]))
                if field == 'collision_glb':
                    r7.inspect(doc, data, item['size_m'], 128, item['collision_boxes'], collision=k)
                modules[k].append(bounds(doc, data))
        visual, proxy = modules[k]
        for j in range(n):
            name = f'{k}_{i}_{j}'
            actual = placed[name]
            same(visual[f'{k}_{j}'] + instance['position_cm'], actual, 'visual pivot')
            projected[name] = proxy[f'UCX_{k}_{j:02}'] + instance['position_cm']
            same(projected[name], actual, 'placed proxy')
    # This cutaway ends 15 cm outside the threshold. Start 1 cm inside its existing floor.
    floors = [projected[f'floor_stone_{i}_0'] + [0,385,0] for i in (4,8)]
    parts = {key:projected[f'door_frame_20_{j}'] + [0,385,0] for j,key in enumerate(('left','right','header'))}
    result = check(floors, 0, parts, [-14,85], capsule, 120, 220)
    result['max_proxy_vs_placed_cm'] = float(max(np.max(abs(placed[k]-v)) for k,v in projected.items()))
    return result


def audit(game, cloud, inputs):
    pinned(Path(r7.__file__), GATE)
    capsule, a = campaign(game)
    b = study(cloud, inputs, capsule)
    return dict(unreal='NOT_RUN', navmesh='NOT_RUN', saved_map='NOT_INSPECTED',
                capsule_radius_halfheight_cm=capsule, generated_boxes=a, separate_cutaway_contact_only=b)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('game','cloud','inputs'):
        cli.add_argument(arg, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True, allow_nan=False))
