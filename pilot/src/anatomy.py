"""Optional regeneration from a MakeHuman data checkout. Store only visible head, neck and hands."""

from pathlib import Path
import numpy as np, sys, json

D = Path(sys.argv[1]) / "makehuman/data"
p = []
uv = []
fs = []
groups = {}
for l in open(D / "3dobjs/base.obj"):
    a = l.split()
    if not a:
        continue
    if a[0] == "v":
        p.append(list(map(float, a[1:])))
    if a[0] == "vt":
        uv.append(list(map(float, a[1:3])))
    if a[0] == "g":
        g = a[1]
    if a[0] == "f":
        f = [[int(x) - 1 for x in t.split("/")[:2]] for t in a[1:]]
        if g == "body":
            fs.append(f)
        groups.setdefault(g, set()).update(i[0] for i in f)
p = np.array(p)
t = {
    "macrodetails/caucasian-male-young": 0.75,
    "macrodetails/asian-male-young": 0.17,
    "macrodetails/african-male-young": 0.08,
    "macrodetails/universal-male-young-maxmuscle-averageweight": 0.23,
    "head/head-age-decr": 0.22,
    "head/head-fat-decr": 0.14,
    "head/head-rectangular": 0.1,
    "chin/chin-width-incr": 0.095,
    "chin/chin-prominent-incr": 0.14,
    "nose/nose-curve-convex": 0.12,
    "nose/nose-scale-horiz-decr": 0.14,
    "eyebrows/eyebrows-angle-down": 0.16,
    "cheek/r-cheek-bones-incr": 0.22,
    "cheek/l-cheek-bones-incr": 0.24,
}
for name, k in t.items():
    file = D / ("targets/" + name + ".target")
    assert "CC0" in file.read_text()[:1000]
    a = np.loadtxt(file)
    p[a[:, 0].astype(int)] += k * a[:, 1:]
p = p[:, [0, 2, 1]] * [1, -1, 1]
p[:, 2] -= p[list(groups["body"]), 2].min()
p *= 1.77 / p[list(groups["body"]), 2].max()
j = {
    n[6:]: p[list(s)].mean(axis=0) for n, s in groups.items() if n.startswith("joint-")
}
for n, c in j.items():
    if n.startswith("r-") or "toe" in n or "finger" in n:
        continue
    print(n, c.round(4))
for n in ["helper-l-eye", "helper-hair"]:
    a = p[list(groups[n])]
    print(n, a.min(0), a.max(0))
for z in np.arange(1.43, 1.77, 0.01):
    a = p[
        (abs(p[:, 2] - z) < 0.005)
        & (abs(p[:, 0]) < 0.10)
        & np.isin(range(len(p)), list(groups["body"]))
    ]
    if len(a):
        print(round(z, 3), a.min(0).round(3), a.max(0).round(3))


def section(cond):
    ff = [f for f in fs if all(cond(*p[i]) for i, v in f)]
    ids = list(sorted(set(i for f in ff for i, v in f)))
    it = {i: j for j, i in enumerate(ids)}
    return [
        p[ids].round(7).tolist(),
        [[it[i] for i, v in f] for f in ff],
        [[uv[v] for i, v in f] for f in ff],
    ]


out = {
    "joints": {n: c.tolist() for n, c in j.items() if "toe" not in n},
    "head": section(lambda x, y, z: z > 1.405 and abs(x) < 0.135),
}
for s, side in [(1, "l"), (-1, "r")]:
    w = j[side + "-hand"]
    el = j[side + "-elbow"]
    out[side] = section(
        lambda x, y, z: (
            s * x > 0.26 and np.dot(np.array([x, y, z]) - w, w - el) > -0.025
        )
    )
json.dump(out, open("input/study.json", "w"))
