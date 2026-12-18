"""Cross-check the exported bytes, clip ranges and the independent Blender measurements."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from itertools import groupby
import json, struct, hashlib, sys

D = Path(__file__).resolve().parents[1]


def read(n):
    return json.loads((D / "proof" / (n + ".json")).read_text())


def glb(file, sha):
    buf = file.read_bytes()
    assert hashlib.sha256(buf).hexdigest() == sha
    assert struct.unpack_from("<4sII", buf) == (b"glTF", 2, len(buf))
    n = struct.unpack_from("<I", buf, 12)[0]
    return json.loads(buf[20 : 20 + n]), memoryview(buf)[28 + n :]


identity = read("identity")
old, orig = glb(D.parent / "export/Kael.glb", identity["source"])
g, blob = glb(D / "export/Kael_Guild15.glb", identity["export"])
assert blob[: len(orig)] == orig
assert int(identity["unchanged_bytes"]) == len(orig)
for k in old:
    if k == "buffers":
        continue
    if k in ["bufferViews", "accessors", "animations"]:
        assert g[k][: len(old[k])] == old[k]
    else:
        assert g[k] == old[k]
assert len(g["skins"]) == 1 and len(g["skins"][0]["joints"]) == 17
meshnodes = [i for i in g["nodes"] if "mesh" in i]
assert len(meshnodes) == 17 and all(i["skin"] == 0 for i in meshnodes)
assert (
    len(g["images"]) == 21 and len(g["materials"]) == 17 and len(g["animations"]) == 8
)
kg = read("Kael_Guild15-khronos")["issues"]
assert not kg["numErrors"] and not kg["numWarnings"]


def readvec(i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    assert a["componentType"] == 5126 and "byteStride" not in v
    dim = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    return (
        np.frombuffer(blob, "<f4", a["count"] * dim, start)
        .reshape(-1, dim)
        .astype(float)
    )


checks = {}
for clip, info in zip(g["animations"][2:], identity["new_clips"], strict=True):
    name = clip["name"]
    assert name == info["name"]
    start, end = round(info["start"] * 48), round(info["end"] * 48)
    count = end - start + 1
    channels = {}
    metrics = []
    for c in clip["channels"]:
        a = clip["samplers"][c["sampler"]]
        node = c["target"]["node"]
        path = c["target"]["path"]
        assert node in g["skins"][0]["joints"]
        bone = g["nodes"][node]["name"]
        time = readvec(a["input"]).ravel()
        assert a["interpolation"] == "LINEAR" and np.all(np.diff(time) > 0)
        assert np.max(abs(time - np.arange(count) / 48)) < 1e-6
        values = readvec(a["output"])
        assert len(values) == count and np.isfinite(values).all()
        if path == "rotation":
            assert np.max(abs(np.linalg.norm(values, axis=1) - 1)) < 1e-6
            assert np.min(np.sum(values[:-1] * values[1:], axis=1)) > 0
            values = Rotation.from_quat(values).as_matrix()
        channels[bone, path] = values
    assert len(channels) == 19
    if name == "Guild15":
        full = channels
    rev = full["Root", "rotation"][start].T
    for (bone, path), values in channels.items():
        ref = full[bone, path][start : end + 1]
        if bone == "Root":
            ref = rev @ ref if path == "rotation" else (ref - ref[0]) @ rev.T
        metrics.append(float(np.max(abs(ref - values))))
    root = channels["Root", "translation"]
    assert (
        np.max(abs(root[-1][[0, 2, 1]] * [1, -1, 1] - info["root_xyz_blender_m"]))
        < 1e-6
    )
    assert max(metrics) < 1e-6
    checks[name] = dict(
        count=count, max_component_error=max(metrics), duration=(end - start) / 48
    )
samples = read("samples")
targets = read("targets")
assert len(samples) == len(targets) == 721
for n, (s, t) in enumerate(zip(samples, targets)):
    assert (
        n / 2 == t["frame"] == s["f"]
        and s["stance"] == t["stance"]
        and any(s["stance"])
    )
    assert (
        np.max(abs(full["Root", "translation"][n][[0, 2, 1]] * [1, -1, 1] - t["root"]))
        < 1e-6
    )
    if n % 2 == 0:
        assert s["hits_Panno"] == 0
    assert abs(s["z_min_mm"]) < 0.01 and s["pelvis_err_mm"] < 0.01
    for j, key in enumerate("LR"):
        leg = s[key]
        assert (
            leg["ankle_err_mm"] < 0.01
            and 0 < leg["knee_deg"] < 70
            and leg["knee_forward_mm"] > 0
        )
        if s["stance"][j]:
            assert leg["drift_mm"] < 0.01 and abs(leg["floor_mm"]) < 0.01
        else:
            assert leg["drift_mm"] is None and s["lateral_mm"] > 0
ranges = []
for stance, rows in groupby(samples, key=lambda v: tuple(v["stance"])):
    a = list(rows)
    if sum(stance) != 1:
        continue
    side = "LR"[stance.index(True)]
    swing = "LR"[stance.index(False)]
    ranges.append(
        dict(
            support=side,
            from_frame=a[0]["f"],
            to_frame=a[-1]["f"],
            peak_lateral_mm=max(t["lateral_mm"] for t in a),
            swing_clearance_mm=max(t[swing]["floor_mm"] for t in a),
        )
    )
assert "".join(r["support"] for r in ranges) == "RL" * 8
assert all(r["swing_clearance_mm"] > 50 and r["peak_lateral_mm"] > 30 for r in ranges)


def stats(a):
    return [float(np.min(a)), float(np.max(a))]


vals = {}
for key in ["knee_deg", "shoulder_deg", "ankle_err_mm", "knee_forward_mm", "drift_mm"]:
    vals[key] = stats([v[q][key] for v in samples for q in "LR" if v[q][key] != None])
for key in ["knee_deg", "shoulder_deg"]:
    vals["peak_" + key + "_change_per_frame"] = float(
        np.max(
            abs(
                np.diff(
                    np.array([[t[q][key] for q in "LR"] for t in samples[::2]]), axis=0
                )
            )
        )
    )
for key in ["lateral_mm", "z_min_mm", "pelvis_err_mm", "hits_Panno", "hits_Cuoio"]:
    vals[key] = stats([v[key] for v in samples if key in v])
edges = {}
for name in ["Panno", "Lino", "Cuoio", "Spalle"]:
    r = np.array([v[name] for v in samples if name in v])
    assert len(r) == 121 and np.isfinite(r).all()
    edges[name] = [
        float(x) for x in (r[:, 0].min(), r[:, 1].min(), r[:, 2].max(), r[:, 3].max())
    ]
travel = float(
    np.linalg.norm(np.diff(full["Root", "translation"], axis=0), axis=1).sum()
)
assert abs(travel - 5.4) < 0.0001
print(checks, travel, vals, edges)
report = dict(
    source=identity["source"],
    export=identity["export"],
    checks=checks,
    travel_m=travel,
    samples=len(samples),
    ranges=ranges,
    metrics=vals,
    edge_ratios=edges,
)
if "--check" in sys.argv:
    expected = read("summary")
    assert report == expected
else:
    (D / "proof/summary.json").write_text(json.dumps(report, indent=2))

# Compare the two independent exports. No difference outside the three
# accessor arrays of the cloth mesh is permitted in the detail variant.
if "--check" in sys.argv:
    fit = read("detail")
    assert fit["source"] == identity["export"]
    doc, patched = glb(D / "export/Kael_Guild15_Fit.glb", fit["export"])
    assert doc == g
    original = (D / "export/Kael_Guild15.glb").read_bytes()
    variant = (D / "export/Kael_Guild15_Fit.glb").read_bytes()
    header = len(original) - len(blob)
    allowed = []
    cloth = next(n for n in g["nodes"] if n["name"] == "Kael | Panno")
    attributes = g["meshes"][cloth["mesh"]]["primitives"][0]["attributes"]
    for name in ["POSITION", "NORMAL", "TANGENT"]:
        a = g["accessors"][attributes[name]]
        v = g["bufferViews"][a["bufferView"]]
        j = header + v["byteOffset"]
        allowed.append([j, j + v["byteLength"]])
    assert fit["allowed_byte_ranges"] == allowed
    j = 0
    for start, end in allowed:
        assert original[j:start] == variant[j:start]
        j = end
    assert original[j:] == variant[j:]
    assert read("hem")["Fit"]["max_hits"] == [0, 0]
    for name, sha, suffix in [
        ("Kael_Guild15", identity["export"], ""),
        ("Kael_Guild15_Fit", fit["export"], "_fit"),
    ]:
        issues = read(name + "-khronos")["issues"]
        assert issues["numErrors"] == issues["numWarnings"] == 0
        geo = read("geometry")[name]
        assert geo["sha256"] == sha
        assert all(
            not p[k]
            for p in geo["primitives"]
            for k in ["collapsed", "flat_uv", "opposed", "bad_normals", "bad_tangents"]
        )
        sc = read("scene" + suffix)
        assert (
            sc["max_boot_pairs"] == sc["max_other_leather"] == 0
            and sc["images"] == 63
            and sc["min_support_out_of_5"] >= 4
        )
        assert (
            sc["camera_ray_count"] == 1805
            and sc["max_cam_error_mm"] < 0.01
            and sc["min_capsule_margin_m"] > 0.2
        )
        for fabric in read("fabric" + suffix).values():
            assert fabric["max_reversed"] == 0 and fabric["min_area_ratio"] > 0.05
    independent = read("independent/contacts")
    assert independent["sha256"] == identity["export"]
    assert not independent["issues"] and not independent["leg_halves"]
    assert not read("independent/scene")["leg_overlaps"]
    print(
        "PASS geometry, shared skeleton and animation bytes, camera, stance, fabric, both exports"
    )
