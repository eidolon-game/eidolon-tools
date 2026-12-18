"""Re-use R7 unmodified, plus signed volume, topology and byte-preservation gates."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from timber_uv import array, diagnostics, views, require, inspect, jacobian

SOURCE = "5a8595544cf7ecb5c1e759c05c6df90c72dc0f4b94756ec1e02f4b7713277481"
COLLARS = (2, 3, 4, 9, 10, 11)


def validate_unchanged(left, right):
    def projection(raw):
        doc, data = views(raw)
        d = deepcopy(doc)
        d["buffers"][0].pop("byteLength")
        changed = set()
        for i in COLLARS:
            mesh = d["meshes"][i]
            p, = mesh["primitives"]
            require(mesh["name"].startswith("Wrapped iron collar") and p["material"] == 1, "wrong target")
            for key in [p["indices"], *p["attributes"].values()]:
                acc = d["accessors"][key]
                for field in ("count", "min", "max"):
                    acc.pop(field, None)
                changed.add(acc["bufferView"])
        for i, v in enumerate(d["bufferViews"]):
            offset = v.pop("byteOffset")
            length = v.pop("byteLength")
            require(offset % 4 == 0 and offset+length <= len(data), "alignment")
            if i not in changed:
                v["digest"] = sha256(data[offset:offset+length]).hexdigest()
        return d
    require(projection(left) == projection(right), "unrelated payload change")


def shell(pts, idx):
    # Reconnect coincident corners split by texture coordinates, but never weld by distance.
    p, unique = np.unique(pts, axis=0, return_inverse=True)
    t = unique.ravel()[idx]
    edges = np.vstack([t[:, [i, (i+1) % 3]] for i in range(3)])
    pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    require(np.all(counts == 2) and len(np.unique(edges, axis=0)) == len(edges), "open or flipped edge")
    # Reject multiple disconnected islands even if Euler characteristics happen to sum correctly.
    adj = [set() for _ in p]
    for i, j in pairs:
        adj[i].add(j)
        adj[j].add(i)
    reached, stack = set(), [0]
    while stack:
        i = stack.pop()
        if i not in reached:
            reached.add(i)
            stack.extend(adj[i]-reached)
    require(len(reached) == len(p), "islands")
    q = p[t]-p.mean(0)
    volume = np.einsum("ij,ij->", q[:, 0], np.cross(q[:, 1], q[:, 2]))/6
    return dict(volume_m3=float(volume), euler=int(len(p)-len(pairs)+len(t)), triangles=len(t))


def analyze(raw, fitted):
    d, b = views(raw)
    summary = diagnostics(d, b)
    require(summary["oak_only"]["status"] == "PASS", "oak regression")
    bands, extents, outside = {}, [], {}
    for i, m in enumerate(d["meshes"]):
        p, = m["primitives"]
        attr = p["attributes"]
        xyz = array(d, b, attr["POSITION"], "POSITION").astype(float)
        tri = array(d, b, p["indices"], "indices").reshape(-1, 3)
        acc = d["accessors"][attr["POSITION"]]
        require(np.allclose(xyz.min(0), acc["min"], atol=1e-6, rtol=0) and
                np.allclose(xyz.max(0), acc["max"], atol=1e-6, rtol=0), "accessor bounds")
        uv = array(d, b, attr["TEXCOORD_0"], "TEXCOORD_0")
        ratio, _, _ = jacobian(xyz, uv, tri)
        bad = int((ratio > 8).sum())
        if i not in COLLARS:
            if bad:
                outside[m["name"]] = bad
            continue
        row = shell(xyz, tri)
        z = float(m["name"].split()[-1])
        require(abs(xyz[:, 1].min()-z+.06) < 1e-6 and abs(xyz[:, 1].max()-z-.06) < 1e-6, "height")
        if fitted:
            require(row["volume_m3"] > 0 and row["euler"] == 0 and not bad, "invalid band")
        else:
            require(row["volume_m3"] < 0 and row["euler"] == 2, "wrong reference")
        row.update(stretch_max=float(ratio.max()), stretched=bad)
        bands[m["name"]] = row
        extents.append(xyz)
    if fitted:
        subset = deepcopy(d)
        subset["scenes"][0]["nodes"] = list(COLLARS)
        summary["bands_only"] = inspect(subset, b, np.ptp(np.concatenate(extents), axis=0)[[0, 2, 1]], 768)
        require(summary["bands_only"]["status"] == "PASS" and
                summary["all_materials"]["status"] == "REVIEW" and not summary["winding"], "R7")
    return dict(sha256=sha256(raw).hexdigest(), gate=summary, bands=bands, other_stretch=outside)


def compare(a, b):
    require(sha256(a).hexdigest() == SOURCE, "R15 pin")
    validate_unchanged(a, b)
    before, after = analyze(a, False), analyze(b, True)
    require(before["other_stretch"] == after["other_stretch"] and
            sum(after["other_stretch"].values()) == 474, "unrelated UV")
    return dict(A=before, B=after)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).read_bytes() for s in sys.argv[1:])), indent=2))
