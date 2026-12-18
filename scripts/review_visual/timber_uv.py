"""Measure and reparameterise only the long faces of five pinned oak members."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import numpy as np
from slice_gate import array, inspect, instances, maps, pinned, require

ORIGINAL = "b5601651283d81c266b1ea4f31c24283105bc59117c6b7db5c4abd06b8367f77"
DIMS = [9.962966, .63036, 4.690578]
# (stations - 1, U phase, V phase, drift in turns per repeat)
WOOD = {0: (36, .12, .17, .032), 1: (36, .39, .03, -.026),
        7: (36, .64, .48, -.031), 8: (36, .81, .78, .023), 14: (48, .24, .69, .041)}
PERIOD = 1.80


def views(raw):
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", raw)
    require((magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON"), "glb")
    doc = json.loads(raw[20:20+n])
    require(struct.unpack_from("<I4s", raw, 20+n) == (len(raw)-28-n, b"BIN\0"), "binary")
    require(all(s.get(k, 10497) == 10497 for s in doc["samplers"] for k in ("wrapS", "wrapT")),
            "sampler must repeat")
    data = memoryview(raw)[28+n:]
    require(maps(doc, data, {0, 1}, 768) == 6, "maps")
    return doc, data


def geometry(doc, data, i):
    p, = doc["meshes"][i]["primitives"]
    require(p["material"] == 0 and doc["nodes"][i]["mesh"] == i, "oak only")
    xyz, uv = [array(doc, data, p["attributes"][k], k) for k in ("POSITION", "TEXCOORD_0")]
    tri = array(doc, data, p["indices"], "indices").reshape(-1, 3)
    return xyz.astype(float), uv, tri


def lattice(xyz, uv, tri, n):
    scaled = uv.astype(float) * [28, n]
    side = (abs(scaled-np.rint(scaled)).max(1) < 1e-5)[tri].all(1)
    side &= (np.ptp(scaled[tri], axis=1) < 1.001).all(1)
    ids = np.unique(tri[side])
    ij = np.rint(scaled[ids]).astype(int)
    require(side.sum() == n*56 and len(ids) == len(np.unique(ij, axis=0)) == 29*(n+1)
            and ij.min() == 0 and np.all(ij.max(0) == [28, n])
            and not len(np.intersect1d(ids, tri[~side])), "grid or caps")
    grid = np.empty((n+1, 29), dtype=int)
    grid[ij[:, 1], ij[:, 0]] = ids
    require(np.max(abs(xyz[grid[:, 0]]-xyz[grid[:, -1]])) < 1e-6, "open seam")
    return grid, side


def remap(p, u0, v0, drift):
    # A monotone partition over the mean circumference keeps the original UV seam.
    du = np.linalg.norm(np.diff(p, axis=1), axis=2).mean(0)
    # Centreline distance avoids bias from noisy surface relief and duplicate seam vertices.
    dv = np.linalg.norm(np.diff(p[:, :-1].mean(1), axis=0), axis=1)
    require(min(du.min(), dv.min()) > 1e-5 and np.isfinite(du.sum()+dv.sum()), "station length")
    u = np.r_[0., du.cumsum()/du.sum()]
    v = np.r_[0., dv.cumsum()/PERIOD]
    result = np.empty((*p.shape[:2], 2), dtype="<f4")
    result[:, :, 0] = u[None, :] + u0 + drift*v[:, None]
    result[:, :, 1] = v[:, None] + v0
    return result


def jacobian(xyz, uv, tri):
    e = xyz[tri[:, 1:]] - xyz[tri[:, :1]]
    delta = (uv[tri[:, 1:]].astype(float)-uv[tri[:, :1]])*768
    metric = np.linalg.cholesky(e @ e.transpose(0, 2, 1))
    sv = np.linalg.svd(np.linalg.solve(metric, delta), compute_uv=False)
    area = np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1)*.5
    require(np.min(sv) > 1e-7, "singular UV")
    return sv[:, 0]/sv[:, 1], area, np.sign(np.linalg.det(delta))


def stats(ratio, area):
    order = np.argsort(ratio)
    pct = np.interp([.5, .95], np.cumsum(area[order])/area.sum(), ratio[order])
    return dict(triangles=len(area), area_m2=float(area.sum()), weighted_p50_p95=pct.tolist(),
                above_8_m2=float(area[ratio > 8].sum()),
                above_8_pct=float(100*area[ratio > 8].sum()/area.sum()))


def measure(xyz, uv, grid, tri):
    ratio, area, signs = jacobian(xyz, uv, tri)
    row = stats(ratio, area)
    for axis, key in [(1, "circumference"), (0, "length")]:
        density = np.linalg.norm(np.diff(uv[grid].astype(float), axis=axis), axis=2)*768
        density /= np.linalg.norm(np.diff(xyz[grid], axis=axis), axis=2)
        row[key+"_px_m_p05_p50_p95"] = np.percentile(density, [5, 50, 95]).tolist()
    return row, ratio, area, signs


def diagnostics(doc, data):
    bad = {}
    for name, p, mat in instances(doc):
        require(np.allclose(mat, np.eye(4)), "unexpected transformation")
        xyz, n = [array(doc, data, p["attributes"][k], k).astype(float)
                  for k in ("POSITION", "NORMAL")]
        tri = array(doc, data, p["indices"], "indices").reshape(-1, 3)
        e = xyz[tri[:, 1:]] - xyz[tri[:, :1]]
        cross = np.cross(e[:, 0], e[:, 1])
        fail = (n[tri].mean(1)*cross).sum(1) <= 0
        if fail.any():
            bad[name] = dict(triangles=np.flatnonzero(fail).tolist(),
                             area_mm2=float(np.linalg.norm(cross[fail], axis=1).sum()*5e5))
    # Keep the R7 verdict for the full input, including unrelated metal.
    try:
        full = inspect(doc, data, DIMS, 768)
    except ValueError as exc:
        if str(exc) != "normal winding":
            raise
        full = dict(status="BLOCK", reason=str(exc))
    subset = deepcopy(doc)
    subset["scenes"][0]["nodes"] = list(WOOD)
    return dict(all_materials=full, winding=bad, oak_only=inspect(subset, data, DIMS, 768))


def derive(source):
    require(sha256(source).hexdigest() == ORIGINAL, "input drift")
    output = bytearray(source)
    doc, data = views(output)
    report = dict(source=ORIGINAL, rows={}, before=diagnostics(doc, data))
    samples = [[], []]
    mask = np.zeros(len(output), dtype=bool)
    for i, (n, u0, v0, drift) in WOOD.items():
        name = doc["meshes"][i]["name"]
        xyz, uv, tri = geometry(doc, data, i)
        grid, side = lattice(xyz, uv, tri, n)
        a = measure(xyz, uv, grid, tri[side])
        # Only bytes of side UV0 may change. Preserve caps, geometry, material and basis.
        offset = uv.ctypes.data - np.frombuffer(output, dtype=np.uint8).ctypes.data
        mask[offset + grid.ravel()[:, None]*uv.strides[0] + np.arange(8)] = True
        uv[grid] = remap(xyz[grid], u0, v0, drift)
        b = measure(xyz, uv, grid, tri[side])
        require(np.array_equal(a[3], b[3]) and np.allclose(
            uv[grid[:, -1]]-uv[grid[:, 0]], [1, 0], rtol=0, atol=1e-6), "flip or seam")
        require(b[0]["above_8_m2"] < a[0]["above_8_m2"], "stretch reduction")
        report["rows"][name] = dict(A=a[0], B=b[0])
        for rows, sample in zip(samples, (a, b)):
            rows.append(sample[1:3])
    changed = np.frombuffer(source, np.uint8) != np.frombuffer(output, np.uint8)
    require(not changed[~mask].any(), "unexpected bytes")
    report.update(after=diagnostics(doc, data), changed_bytes=int(changed.sum()),
                  allowed_uv_vertices=int(mask.sum()//8), candidate=sha256(output).hexdigest())
    require(report["before"]["winding"] == report["after"]["winding"], "winding drift")
    for label, rows in zip(("A", "B"), samples):
        report[label] = stats(*[np.concatenate(v) for v in zip(*rows)])
    return output, report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("asset", type=Path)
    p.add_argument("new_output", type=Path)
    args = p.parse_args()
    out = args.new_output.resolve()
    require(not out.exists() and not any((d/".git/HEAD").exists() or (d/".git").is_file()
                                        for d in out.parents), "choose a new external output")
    payload, info = derive(pinned(args.asset, ORIGINAL))
    out.mkdir(parents=True)
    (out/"QuarryTimberSet-UV-study.glb").write_bytes(payload)
    (out/"metrics.json").write_text(json.dumps(info, indent=2)+"\n")
    print(json.dumps({k: info[k] for k in ("candidate", "A", "B")}, indent=2))
    print("Study only. Full R7 gate:", info["after"]["all_materials"])
