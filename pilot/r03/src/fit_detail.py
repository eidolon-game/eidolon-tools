"""Optional R03 close-up fit. Only positions and tangent frames of the trouser hem change."""

from pathlib import Path
import numpy as np
import struct, hashlib, json

D = Path(__file__).resolve().parents[1]
src = D / "export/Kael_Guild15.glb"
original = src.read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(original) == json.loads((D / "proof/identity.json").read_text())["export"]
buf = bytearray(original)
n = struct.unpack_from("<I", buf, 12)[0]
g = json.loads(buf[20 : 20 + n])
node = next(no for no in g["nodes"] if no["name"] == "Kael | Panno")
pr = g["meshes"][node["mesh"]]["primitives"][0]
intervals = []


def view(attr):
    a = g["accessors"][pr["attributes"][attr]]
    v = g["bufferViews"][a["bufferView"]]
    assert a["componentType"] == 5126 and "byteStride" not in v
    dim = {"VEC3": 3, "VEC4": 4}[a["type"]]
    start = 28 + n + v.get("byteOffset", 0) + a.get("byteOffset", 0)
    intervals.append((start, start + a["count"] * dim * 4))
    return np.frombuffer(
        buf, dtype="<f4", count=a["count"] * dim, offset=start
    ).reshape(-1, dim)


pos = view("POSITION")
nor = view("NORMAL")
tan = view("TANGENT")
base = pos.astype(float)


# Vertical is glTF Y. Tuck both legs, with smooth transitions above and below the rim.
def warp(p):
    x, h, z = p.T

    def smooth(q):
        q = q.clip(0, 1)
        return q * q * (3 - 2 * q)

    w = smooth((h - 0.309) / 0.052) * smooth((0.426 - h) / 0.041)
    return np.array(
        [x - (x - np.sign(x) * 0.098) * 0.164 * w, h, z - (z - 0.004) * 0.164 * w]
    ).T


p = warp(base)
delta = np.linalg.norm(p - base, axis=1)
changed = delta > 1e-10
assert np.max(delta) < 0.016 and changed.sum() > 0
pos[changed] = p[changed]
eps = 1e-6
J = np.stack(
    [(warp(base + e * eps) - warp(base - e * eps)) / (2 * eps) for e in np.eye(3)],
    axis=2,
)[changed]


def normalize(x):
    return x / np.linalg.norm(x, axis=1)[:, None]


nor[changed] = normalize(np.einsum("nji,nj->ni", np.linalg.inv(J), nor[changed]))
ta = np.einsum("nij,nj->ni", J, tan[changed, :3])
ta -= nor[changed] * (nor[changed] * ta).sum(axis=1)[:, None]
tan[changed, :3] = normalize(ta)
a = g["accessors"][pr["attributes"]["POSITION"]]
assert np.array_equal(a["min"], pos.min(0)) and np.array_equal(a["max"], pos.max(0))
assert np.max(np.abs(np.sum(nor[changed] * tan[changed, :3], axis=1))) < 1e-5
last = 0
for start, end in sorted(intervals):
    assert last <= start and buf[last:start] == original[last:start]
    last = end
assert buf[last:] == original[last:]
dst = D / "export/Kael_Guild15_Fit.glb"
dst.write_bytes(buf)
result = dict(
    source=sha(original),
    export=sha(buf),
    allowed_byte_ranges=intervals,
    changed_vertices=int(changed.sum()),
    rest_height_range_m=[float(base[changed, 1].min()), float(base[changed, 1].max())],
    max_mm=float(delta.max() * 1000),
)
(D / "proof/detail.json").write_text(json.dumps(result, indent=2))
print(result, flush=True)
