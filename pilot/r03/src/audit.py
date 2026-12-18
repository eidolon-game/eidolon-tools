"""Measure the imported glTF animation, not editing curves in the source scene."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from open_take import D, take
from mathutils import Vector as V
import bpy, json, math, os
import numpy as np
from mathutils.bvhtree import BVHTree

s, rig, acts, hero = take()
targets = json.loads((D / "proof/targets.json").read_text())
items = {o.name.split(" | ")[-1]: o for o in hero if o.type == "MESH"}
print("meshes", list(items))


def xyz(o):
    v = o.data.vertices
    ar = np.empty(len(v) * 3, dtype="f")
    v.foreach_get("co", ar)
    return ar.reshape(-1, 3)


def edges(o):
    a = np.empty(2 * len(o.data.edges), dtype="i")
    o.data.edges.foreach_get("vertices", a)
    return a.reshape(-1, 2)


def lengths(v, e):
    return np.linalg.norm(v[e[:, 1]] - v[e[:, 0]], axis=1)


assert all(o.find_armature() == rig for o in items.values())
assert len(rig.data.bones) == 17
sole = items["Guardolo"]
masks = [xyz(sole)[:, 0] * q > 0 for q in (1, -1)]
base = {}
for n, z0, z1 in [
    ("Spalle", 1.33, 1.52),
    ("Panno", 0.35, 0.67),
    ("Lino", 1.08, 1.42),
    ("Cuoio", 0.95, 1.48),
]:
    o = items[n]
    co = xyz(o)
    e = edges(o)
    e = e[(co[e[:, 0], 2] > z0) & (co[e[:, 0], 2] < z1)]
    l = lengths(co, e)
    base[n] = (e[l > 0.0001], l[l > 0.0001])
samples = []
refs = [None, None]
quick = os.getenv("QUICK") == "1"
for it, r in enumerate(targets):
    if quick and it % 6:
        continue
    fr = it / 2
    s.frame_set(it // 2, subframe=(it % 2) * 0.5)
    dg = bpy.context.evaluated_depsgraph_get()
    bones = rig.pose.bones
    co = xyz(sole.evaluated_get(dg))
    P = bones["Pelvis"].head
    row = dict(
        f=fr,
        stance=r["stance"],
        z_min_mm=float(co[:, 2].min() * 1000),
        pelvis_err_mm=(P - V(r["pelvis"])).length * 1e3,
    )
    for j, k in enumerate(["L", "R"]):
        th = bones["Thigh." + k].head
        kn = bones["Shin." + k].head
        an = bones["Foot." + k].head
        foot = co[masks[j]]
        if not r["stance"][j]:
            refs[j] = None
        if refs[j] is None and r["stance"][j]:
            refs[j] = foot
        row[k] = dict(
            drift_mm=float(np.linalg.norm(foot - refs[j], axis=1).max() * 1000)
            if r["stance"][j]
            else None,
            floor_mm=float(foot[:, 2].min() * 1000),
            ankle_err_mm=(an - V(r["ankles"][j])).length * 1000,
            knee_deg=math.degrees((kn - th).angle(an - kn)),
            knee_forward_mm=(kn - th.lerp(an, 0.5)).dot(
                bones["Root"].matrix.to_3x3() @ V((0, 0, 1))
            )
            * 1000,
            shoulder_deg=math.degrees(
                (bones["Arm." + k].head - bones["Forearm." + k].head).angle(
                    V((0, 0, 1))
                )
            ),
        )
    if r["stance"].count(True) == 1:
        j = r["stance"].index(True)

        delta = P - V(r["root"])
        delta.z = 0
        row["lateral_mm"] = 1000 * (
            bones["Root"].matrix.to_3x3() @ V((1 if j == 0 else -1, 0, 0))
        ).dot(delta)
    if quick or it % 2 == 0:
        skin = items["Oliva"].evaluated_get(dg)
        bv = BVHTree.FromObject(items["Oliva"], dg)
        for key in ["Panno", "Cuoio"]:
            overlaps = bv.overlap(BVHTree.FromObject(items[key], dg))
            row["hits_" + key] = sum(
                skin.data.polygons[i].center.z < 1.10 for i, j in overlaps
            )
    if it % 6 == 0:
        for n, (e, l) in base.items():
            ratio = lengths(xyz(items[n].evaluated_get(dg)), e) / l
            row[n] = [
                float(t)
                for t in (
                    ratio.min(),
                    np.percentile(ratio, 1),
                    np.percentile(ratio, 99),
                    ratio.max(),
                )
            ]
    samples.append(row)
    if it % 120 == 0:
        print(
            "sample",
            it,
            row["L"],
            row.get("hits_Panno"),
            row.get("hits_Cuoio"),
            flush=True,
        )
(D / "proof" / ("preflight.json" if quick else "samples.json")).write_text(
    json.dumps(samples, indent=1)
)
for k in ["pelvis_err_mm", "z_min_mm", "lateral_mm", "hits_Panno", "hits_Cuoio"]:
    a = [(r[k], r["f"]) for r in samples if k in r]
    print(k, min(a), max(a))
for k in ["drift_mm", "knee_deg", "knee_forward_mm", "ankle_err_mm", "shoulder_deg"]:
    a = [(r[j][k], r["f"], j) for r in samples for j in ("L", "R") if r[j][k] != None]
    print(k, min(a), max(a))
for k in base:
    v = np.array([r[k] for r in samples if k in r])
    print(
        k,
        "min, p1, p99, max",
        v[:, 0].min(),
        v[:, 1].min(),
        v[:, 2].max(),
        v[:, 3].max(),
    )
