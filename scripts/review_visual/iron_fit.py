"""Private R16. Replace six inverted disks in the R15 derivative. Blender 4.3.2."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

PIN = "5a8595544cf7ecb5c1e759c05c6df90c72dc0f4b94756ec1e02f4b7713277481"
COLS = 72
COLLARS = (2, 3, 4, 9, 10, 11)


def check(test, why):
    if not test:
        raise ValueError(why)


def polar(sign, z, samples):
    t = (z-.018)/4.452
    center = np.array([sign*(4.72-.16*t), .069*t, z])
    theta = np.arange(samples)*2*np.pi/samples
    return center, np.stack([np.cos(theta), np.sin(theta), np.zeros(samples)], axis=1)


def measure(wood, sign, z):
    # Fit the outermost wood surface. Sample more densely than the final bands.
    tree = BVHTree.FromPolygons([wood.matrix_world @ v.co for v in wood.data.vertices],
                                [p.vertices[:] for p in wood.data.polygons], all_triangles=True)
    c, rays = polar(sign, z, COLS*5)
    heights = np.linspace(-.060, .060, 25)
    samples = np.zeros((len(heights), len(rays)))
    for i, h in enumerate(heights):
        for j, d in enumerate(rays):
            dist = tree.ray_cast(c + [0, 0, h] + .6*d, -d, .55)[3]
            check(dist is not None, "missing post")
            samples[i, j] = .6 - dist
    check(samples.min() > .14 and samples.max() < .33, "unexpected profile")
    return samples


def shape(samples, sign, z):
    c, rays = polar(sign, z, COLS)
    levels = np.linspace(-.057, .057, 5)
    # Cover each knot at both ends of a span. Limit sharp ridges in the forged metal.
    heights = np.linspace(-.060, .060, 25)
    r = np.stack([samples[abs(heights-h) < .024].max(0) for h in levels])
    def smooth(a):
        return sum(w*np.roll(a, i, 1) for i, w in enumerate((1, 2, 3, 2, 1), -2))/9
    base = smooth(smooth(r))[:, ::5]
    r = base + .010
    # Resolve protruding wood against linearly interpolated neighbouring angles.
    interp = np.stack([(1-t)*r+t*np.roll(r, -1, 1) for t in np.arange(5)/5], 2)
    err = (np.stack([samples[abs(heights-h) < .024].max(0) for h in levels])
           + .006 - interp.reshape(len(levels), -1)).reshape(len(levels), COLS, 5)
    push = np.maximum(0, err.max(2))
    r += np.maximum(push, np.roll(push, 1, 1))
    # Preserve the measured world-space width of the reference wooden posts.
    for j, dx in enumerate(rays[:, 0]):
        if abs(dx) > 1e-5:
            stop = 4.9855 if dx > 0 else -4.9772
            r[:, j] = np.minimum(r[:, j], (stop-c[0])/dx)
    # The inner wall seats just inside irregular grain. Retain the hollow centre.
    low = np.stack([samples[abs(heights-h) < .024].min(0) for h in levels])
    inset = np.minimum(r-.016, np.min([np.roll(low, j, 1)[:, ::5] for j in range(-3, 4)], axis=0)-.003)
    # Closed, hollow section. The 3 mm edge break catches grazing light.
    profile = list(zip(levels, r))
    profile += [(.060, r[-1]-.003), (.060, inset[-1]+.003)]
    profile += list(zip(levels[::-1], inset[::-1]))
    profile += [(-.060, inset[0]+.003), (-.060, r[0]-.003)]
    return np.array([c+[0, 0, h]+rays*radius[:, None] for h, radius in profile])


def build(p):
    rows, cols, _ = p.shape
    # Mean edge distances, periodic around the shaft. Separate UV seam on bottom edge.
    u = np.linalg.norm(np.roll(p, -1, 1)-p, axis=2).mean(0)
    v = np.linalg.norm(np.roll(p, -1, 0)-p, axis=2).mean(1)
    U, V = np.r_[0., u.cumsum()]/u.sum(), np.r_[0., v.cumsum()]/u.sum()
    faces, uvs = [], []
    for i in range(rows):
        for j in range(cols):
            quad = [(i, j), (i, j+1), (i+1, j+1), (i+1, j)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                faces.append(tuple((quad[t][0] % rows)*cols+quad[t][1] % cols for t in tri))
                uvs.extend((U[quad[t][1]], V[quad[t][0]]) for t in tri)
    mesh = bpy.data.meshes.new("Trial iron")
    mesh.from_pydata(p.reshape(-1, 3).tolist(), [], faces)
    mesh.update()
    check(not mesh.validate(verbose=True), "invalid surface")
    mesh.polygons.foreach_set("use_smooth", [True]*len(faces))
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    mesh.update()
    mesh.calc_tangents(uvmap="UVMap")
    # Read the actual corner basis, including handedness, before serialising to glTF.
    result, indices, seen = [], [], {}
    for loop in mesh.loops:
        x, y, z = mesh.vertices[loop.vertex_index].co
        a, b, c = loop.normal
        i, j, k = loop.tangent
        u, v = uvs[loop.index]
        record = (x, z, -y, a, c, -b, u, 1-v, i, k, -j, loop.bitangent_sign)
        if record not in seen:
            seen[record] = len(result)
            result.append(record)
        indices.append(seen[record])
    bpy.data.meshes.remove(mesh)
    check(len(result) < 65535, "index width")
    values = np.array(result, dtype="<f4")
    return dict(POSITION=values[:, :3], NORMAL=values[:, 3:6], TEXCOORD_0=values[:, 6:8],
                TANGENT=values[:, 8:], indices=np.asarray(indices, dtype="<u2"))


def pack(raw, changes):
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    old = raw[28+n:]
    buffers = doc["bufferViews"]
    payloads = [old[v["byteOffset"]:v["byteOffset"]+v["byteLength"]] for v in buffers]
    check(set(changes) == set(COLLARS), "scope")
    for idx, attrs in changes.items():
        mesh = doc["meshes"][idx]
        prim, = mesh["primitives"]
        check(mesh["name"].startswith("Wrapped iron collar") and prim["material"] == 1, "wrong target")
        ids = dict(indices=prim["indices"], **prim["attributes"])
        for name, array in attrs.items():
            acc = doc["accessors"][ids[name]]
            key = acc["bufferView"]
            check(not acc.get("byteOffset") and not buffers[key].get("byteStride")
                  and acc["componentType"] == (5123 if name == "indices" else 5126), "layout")
            acc["count"] = len(array)
            if name == "POSITION":
                acc["min"], acc["max"] = array.min(0).tolist(), array.max(0).tolist()
            payloads[key] = array.tobytes()
    binary = bytearray()
    for view, payload in zip(buffers, payloads):
        binary.extend(bytes(-len(binary) % 4))
        view.update(byteOffset=len(binary), byteLength=len(payload))
        binary.extend(payload)
    doc["buffers"][0]["byteLength"] = len(binary)
    binary.extend(bytes(-len(binary) % 4))
    header = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    header += b" "*(-len(header) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(header)+len(binary), len(header), b"JSON")
            + header + struct.pack("<I4s", len(binary), b"BIN\0")+binary)


def main(src, out):
    raw = src.read_bytes()
    check(sha256(raw).hexdigest() == PIN, "requires R15 input")
    check(not out.exists() and not any((d/".git/HEAD").exists() or (d/".git").is_file()
                                       for d in out.parents), "choose a new external output")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(src)), "source import")
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    changes = {}
    for sign, start in ((-1, 2), (1, 9)):
        pole = objects["Standing hewn post "+str(sign)]
        for idx, z in enumerate((.28, 2.78, 4.08), start):
            p = shape(measure(pole, sign, z), sign, z)
            changes[idx] = build(p)
    result = pack(raw, changes)
    out.mkdir(parents=True)
    (out/"QuarryTimberSet-iron-study.glb").write_bytes(result)
    print("Candidate", sha256(result).hexdigest())


if __name__ == "__main__":
    main(*(Path(v).resolve() for v in sys.argv[sys.argv.index("--")+1:]))
