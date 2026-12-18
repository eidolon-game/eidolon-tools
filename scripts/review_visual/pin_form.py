"""Re-seat just the four GLB pins of R16 in Blender. No production imports."""
from hashlib import sha256
from pathlib import Path
import struct
import json
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

PIN = "6461adbfba7ff7e7dc2e9df49ee177fffa7a44acaf02d7eca6a13972cbad89e7"
TARGET = (5, 6, 12, 13)



def check(ok, why):
    if not ok:
        raise ValueError(why)


def seat(wood, sign, side):
    # Keep the mean elevation and 15 cm nominal pair spacing along the diagonal.
    z = 3.83 - .060*sign*side
    def front(x, h):
        p = wood.ray_cast((x, -.55, h), (0, 1, 0), 1.)[0]
        return p.y if p is not None else np.nan
    x = sign*np.arange(3750, 4601)/1000
    hit = np.flatnonzero([np.isfinite(front(t, z)) for t in x])
    check(len(hit) > 160 and np.all(np.diff(hit) == 1), "missing brace")
    x = (x[hit[0]]+x[hit[-1]])*.5
    # Independent survey of the front face. Fit one rigid cap to the local slope.
    sample = [(u*.004, v*.004) for u in range(-13, 14) for v in range(-13, 14)
              if u*u+v*v <= 13*13]
    xz = np.array(sample)
    y = np.array([front(x+u, z+v) for u, v in sample])
    check(np.isfinite(y).all(), "unsupported head")
    slope = np.linalg.lstsq(xz, y-y.mean(), rcond=None)[0]
    slope *= min(1., .28/max(1e-8, np.linalg.norm(slope)))
    delta = y-xz@slope
    return np.array([x, delta.min(), z]), slope, float(np.ptp(delta))


def geometry(center, slope, relief, ordinal, segments):
    theta = np.arange(segments)*2*np.pi/segments
    # Rounded square, small asymmetries retained around the chamfer.
    cs = np.stack([np.cos(theta), np.sin(theta)], axis=1)
    cs /= (np.sum(cs**4, axis=1)**.25)[:, None]
    angle = [.12, -.18, -.07, .16][ordinal]
    cs = cs @ np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
    cs *= (1+.025*np.sin(3*theta+ordinal)+.012*np.cos(7*theta+ordinal))[:, None]
    profile = [(.027, relief+.022), (.029, .012), (.035, .006),
               (.039, .001), (.040, -.009), (.038, -.015), (.034, -.018)]
    rings = []
    for r, depth in profile:
        xz = r*cs
        y = depth+xz@slope + .0007*np.sin(theta*4+ordinal)
        rings.append(center+np.stack([xz[:, 0], y, xz[:, 1]], axis=1))
    rings = np.array(rings)
    verts = rings.reshape(-1, 3).tolist()
    count = len(profile)
    u = np.linalg.norm(np.roll(rings, -1, 1)-rings, axis=2).mean(0)
    v = np.linalg.norm(np.diff(rings, axis=0), axis=2).mean(1)
    phase = [.08, .27, .49, .66][ordinal]
    u, v = np.r_[0., u.cumsum()]+phase, np.r_[0., v.cumsum()]+phase
    faces, uvs = [], []
    for i in range(count-1):
        for j in range(segments):
            quad = [(i, j), (i, j+1), (i+1, j+1), (i+1, j)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                faces.append(tuple(quad[t][0]*segments+quad[t][1] % segments for t in tri))
                uvs.extend((u[quad[t][1]], v[quad[t][0]]) for t in tri)
    for i, d in ((0, profile[0][1]), (count-1, -.019)):
        mid = len(verts)
        verts.append((center+[0, d, 0]).tolist())
        for j in range(segments):
            a, b = i*segments+j, i*segments+(j+1) % segments
            f = (mid, b, a) if not i else (mid, a, b)
            faces.append(f)
            uvs.extend((phase+.10+verts[k][0]-center[0], phase+.18+verts[k][2]-center[2]) for k in f)
    mesh = bpy.data.meshes.new("Pin trial")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    check(not mesh.validate(verbose=True), "mesh")
    for f in mesh.polygons:
        f.use_smooth = f.index < 2*(count-1)*segments
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    mesh.update()
    mesh.calc_tangents(uvmap="UVMap")
    records, idx = {}, []
    for loop in mesh.loops:
        x, y, z = mesh.vertices[loop.vertex_index].co
        a, b, c = loop.normal
        i, j, k = loop.tangent
        s, t = uvs[loop.index]
        record = (x, z, -y, a, c, -b, s, 1-t, i, k, -j, loop.bitangent_sign)
        idx.append(records.setdefault(record, len(records)))
    bpy.data.meshes.remove(mesh)
    values = np.asarray(list(records), dtype="<f4")
    return dict(POSITION=values[:, :3], NORMAL=values[:, 3:6], TEXCOORD_0=values[:, 6:8],
                TANGENT=values[:, 8:], indices=np.asarray(idx, dtype="<u2"))


def fit(source, segments=24):
    check(segments in (12, 24), "unsupported profile")
    raw = source.read_bytes()
    check(sha256(raw).hexdigest() == PIN, "requires R16")
    n = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20:20+n])
    old = raw[28+n:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(source)), "GLB")
    bpy.context.view_layer.update()
    payloads, notes = {}, {}
    for ordinal, index in enumerate(TARGET):
        m = d["meshes"][index]
        prefix, s, t = m["name"].rsplit(" ", 2)
        check(prefix == "Upset brace pin", "scope")
        o = bpy.data.objects["Diagonal shoulder brace "+s]
        wood = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                    [f.vertices[:] for f in o.data.polygons], all_triangles=True)
        center, slope, relief = seat(wood, int(s), int(t))
        notes[m["name"]] = dict(origin_blender_m=center.tolist(), slope=slope.tolist(),
                                relief_m=relief)
        data = geometry(center, slope, relief, ordinal, segments)
        p, = m["primitives"]
        for key, i in dict(indices=p["indices"], **p["attributes"]).items():
            acc = d["accessors"][i]
            check(acc["componentType"] == (5123 if key == "indices" else 5126), "component")
            values = data[key]
            acc["count"] = len(values)
            if key == "POSITION":
                acc.update(min=values.min(0).tolist(), max=values.max(0).tolist())
            payloads[acc["bufferView"]] = values.tobytes()
    buf = bytearray()
    for i, view in enumerate(d["bufferViews"]):
        start = view["byteOffset"]
        arr = payloads.get(i, old[start:start+view["byteLength"]])
        buf.extend(bytes(-len(buf) % 4))
        view.update(byteLength=len(arr), byteOffset=len(buf))
        buf.extend(arr)
    d["buffers"][0]["byteLength"] = len(buf)
    buf.extend(bytes(-len(buf) % 4))
    header = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()
    header += b" "*(-len(header) % 4)
    packed = (struct.pack("<4sIII4s", b"glTF", 2, 28+len(buf)+len(header), len(header), b"JSON")
              + header + struct.pack("<I4s", len(buf), b"BIN\0")+buf)
    return packed, notes


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    src, out = [Path(p).resolve() for p in args[:2]]
    check(args[2:] in ([], ["--distance"]), "arguments")
    check(not out.exists() and not any((d/".git/HEAD").exists() or (d/".git").is_file()
                                       for d in out.parents), "choose a new external output")
    low = "--distance" in args
    glb, meta = fit(src, 12 if low else 24)
    out.mkdir(parents=True)
    (out/("QuarryTimberSet-R17-distance.glb" if low else "QuarryTimberSet-R17.glb")).write_bytes(glb)
    (out/"placement.json").write_text(json.dumps(meta, indent=2)+"\n")
    print("Candidate", sha256(glb).hexdigest())
