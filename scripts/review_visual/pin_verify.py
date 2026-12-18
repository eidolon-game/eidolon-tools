"""Preservation, R7 and projected convex envelope checks. No camera rendering here."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from iron_verify import shell
from timber_uv import array, diagnostics, views, require

SOURCE = "6461adbfba7ff7e7dc2e9df49ee177fffa7a44acaf02d7eca6a13972cbad89e7"
TARGET = (5, 6, 12, 13)


def read(raw):
    doc, data = views(raw)
    report = diagnostics(doc, data)
    excluded, pins, shapes = set(), {}, {}
    for idx in TARGET:
        m = doc["meshes"][idx]
        name = m["name"]
        p, = m["primitives"]
        require(name.startswith("Upset brace pin") and p["material"] == 1, "wrong target")
        tri = array(doc, data, p["indices"], "indices").reshape(-1, 3)
        xyz = array(doc, data, p["attributes"]["POSITION"], "POSITION").astype(float)
        row = pins[name] = shell(xyz, tri)
        require(row["euler"] == 2 and row["volume_m3"] > 0, "shell")
        shapes[name] = xyz[:, [0, 2, 1]]*[1, -1, 1]
        for k in [p["indices"], *p["attributes"].values()]:
            a = doc["accessors"][k]
            excluded.add(a["bufferView"])
            if k == p["attributes"]["POSITION"]:
                require(np.allclose(a["min"], xyz.min(0), atol=1e-6, rtol=0)
                        and np.allclose(a["max"], xyz.max(0), atol=1e-6, rtol=0), "extent")
            for key in ("min", "max", "count"):
                a.pop(key, None)
    # Compare remaining payloads and metadata modulo repacking offsets.
    doc["buffers"][0].pop("byteLength")
    for idx, view in enumerate(doc["bufferViews"]):
        start, length = view.pop("byteOffset"), view.pop("byteLength")
        require(start % 4 == 0 and start+length <= len(data), "alignment")
        if idx not in excluded:
            view["hash"] = sha256(data[start:start+length]).hexdigest()
    return dict(sha256=sha256(raw).hexdigest(), gate=report["all_materials"], pins=pins), doc, shapes


def hull(points):
    def chain(raw):
        result = []
        for p in raw:
            while len(result) > 1:
                a, b = result[-2:]
                if (b[0]-a[0])*(p[1]-a[1]) > (b[1]-a[1])*(p[0]-a[0]):
                    break
                result.pop()
            result.append(p)
        return result[:-1]
    pts = sorted(set(map(tuple, points)))
    poly = np.array(chain(pts)+chain(pts[::-1]))
    require(len(poly) >= 3, "degenerate hull")
    return poly


def separation(source, dest):
    # For a convex polygon the maximum distance to a convex set is attained at a vertex.
    edge = np.roll(dest, -1, 0)-dest
    delta = source[:, None, :]-dest
    outside = np.any(edge[:, 0]*delta[:, :, 1] < edge[:, 1]*delta[:, :, 0], axis=1)
    t = np.clip((delta*edge).sum(2)/(edge*edge).sum(1), 0, 1)
    dist = np.linalg.norm(delta-t[:, :, None]*edge, axis=2).min(1)
    return float(np.where(outside, dist, 0).max())


def project(xyz, position, aim, lens):
    v = xyz-np.asarray(position)
    forward = np.asarray(aim)-position
    forward = forward/np.linalg.norm(forward)
    right = np.cross(forward, [0, 0, 1])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    require(min(v@forward) > 0, "camera")
    return (v@np.stack([right, up], axis=1))/(v@forward)[:, None]*(1920*lens/36)


def projected(hi, lo, cam):
    results = {}
    for name in hi:
        direction = np.subtract(cam[1], cam[0])
        if all(np.max((shape[name]-cam[0])@direction) <= 0 for shape in (hi, lo)):
            continue
        a, b = [hull(project(x[name], *cam)) for x in (hi, lo)]
        if np.any(a.max(0) < [-960, -540]) or np.any(a.min(0) > [960, 540]):
            continue
        results[name] = dict(projected_extent_px=np.ptp(a, axis=0).tolist(),
                             envelope_delta_px=max(separation(a, b), separation(b, a)))
    require(results, "empty shot")
    return results


def compare(src, high, low, cameras):
    require(sha256(src).hexdigest() == SOURCE, "R16 pin")
    a, b, c = [read(raw) for raw in (src, high, low)]
    require(a[1] == b[1] == c[1], "unrelated payload changed")
    require(a[0]["gate"]["stretched"] == 474, "source UV")
    for variant, count in [(b, 336), (c, 168)]:
        row = variant[0]
        require(row["gate"]["status"] == "PASS" and
                row["gate"]["size_cm"] == a[0]["gate"]["size_cm"] and
                all(x["triangles"] == count for x in row["pins"].values()), "candidate")
    results = {k: projected(b[2], c[2], v) for k, v in cameras["views"].items()}
    require(len(results["orbit"]) == 4 and
            max(t["envelope_delta_px"] for t in results["orbit"].values()) < 2, "orbit LOD")
    return dict(A=a[0], B=b[0], distance=c[0], projections_1920x1080=results)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).read_bytes() for s in sys.argv[1:4]),
                             json.loads(Path(sys.argv[4]).read_text())), indent=2))
