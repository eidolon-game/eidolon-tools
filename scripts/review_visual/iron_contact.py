"""Independent, off-grid radial survey on the reimport. Blender 4.3.2."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def tree(o):
    p, ids = np.unique(np.array([o.matrix_world @ v.co for v in o.data.vertices]),
                       axis=0, return_inverse=True)
    t = ids.ravel()[np.array([f.vertices[:] for f in o.data.polygons])]
    b = BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True)
    hits = [(i, j) for i, j in b.overlap(b) if i < j and not (set(t[i]) & set(t[j]))]
    if hits:
        raise ValueError(f"{o.name} non-adjacent intersection")
    return b


def tangent_check(doc, payload, obj):
    mesh, = [m for m in doc["meshes"] if m["name"] == obj.name]
    p, = mesh["primitives"]

    def get(idx, dim, dtype="<f4"):
        acc = doc["accessors"][idx]
        v = doc["bufferViews"][acc["bufferView"]]
        return np.frombuffer(payload, dtype, acc["count"]*dim, v["byteOffset"]).reshape(-1, dim)
    idx = get(p["indices"], 1, "<u2").ravel()
    pos = get(p["attributes"]["POSITION"], 3)[idx][:, [0, 2, 1]]*[1, -1, 1]
    ref = get(p["attributes"]["TANGENT"], 4)[idx]
    geom = obj.data
    geom.calc_tangents(uvmap=geom.uv_layers.active.name)
    pts = np.array([geom.vertices[l.vertex_index].co[:] for l in geom.loops])
    if not np.allclose(pts, pos, atol=1e-6, rtol=0):
        raise ValueError("unexpected import order")
    t = np.array([l.tangent[:] for l in geom.loops])
    w = np.array([l.bitangent_sign for l in geom.loops])
    error = np.linalg.norm(t-ref[:, [0, 2, 1]]*[1, -1, 1], axis=1)
    return dict(corners=len(t), sign_errors=int(np.sum(w != ref[:, 3])),
                max_angle_deg=float(np.rad2deg(2*np.arcsin(np.clip(error.max()*.5, 0, 1)))))


def run(file, fitted):
    raw = file.read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(file)):
        raise ValueError("import")
    bpy.context.view_layer.update()
    result = {}
    objects = bpy.context.scene.objects
    for o in objects:
        if not o.name.startswith("Wrapped iron collar"):
            continue
        band = tree(o)
        sign, h = o.name.split()[-2:]
        z = float(h)
        wood = tree(objects["Standing hewn post "+sign])
        center = np.array([int(sign)*(4.72-.16*(z-.018)/4.452), .069*(z-.018)/4.452, z])
        visible, gap = [], []
        for dz in np.linspace(-.056, .056, 9):
            c = center + [0, 0, dz]
            # Deliberately offset 0.38 degrees from the radial samples used for fitting.
            for angle in np.deg2rad(np.arange(360)+.38):
                v = np.array([np.cos(angle), np.sin(angle), 0])
                outer = .7-band.ray_cast(c+.7*v, -v, .65)[3]
                pole = .7-wood.ray_cast(c+.7*v, -v, .65)[3]
                visible.append(outer-pole)
                if fitted:
                    inner = band.ray_cast(c, v, .65)[3]
                    if inner >= outer:
                        raise ValueError("ring section")
                    gap.append(inner-pole)
        row = dict(samples=len(visible), wood_above_iron=int(np.sum(np.array(visible) <= 0)),
                   projection_min_med_max_mm=(1000*np.percentile(visible, [0, 50, 100])).tolist(),
                   inner_minus_post_min_med_max_mm=(1000*np.percentile(gap, [0, 50, 100])).tolist()
                   if gap else None, nonadjacent_intersections=0,
                   frame=tangent_check(doc, raw[28+n:], o))
        result[o.name] = row
        if fitted and (min(visible) <= 0 or max(gap) >= 0 or row["frame"]["sign_errors"]):
            raise ValueError(o.name + " failed")
    if len(result) != 6:
        raise ValueError("count")
    return dict(sha256=sha256(raw).hexdigest(), bands=result)


if __name__ == "__main__":
    a, b = [Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:]]
    print("READBACK", json.dumps({"A": run(a, False), "B": run(b, True)}, sort_keys=True))
