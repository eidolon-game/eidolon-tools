"""Append a root-motion take to Kael R02 without transcoding any source data."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as RR
from math import cos, sin, pi, tau, sqrt, degrees
import struct, hashlib, json, sys

D = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) if len(sys.argv) > 1 else D.parent / "export/Kael.glb"
original = src.read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
assert (
    sha(original) == "0e4b21da427bc4f4137c58048199395abbfe6886e5ba7f7bec4befee2c72730f"
)


def parse(data):
    l = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20 : 20 + l]), data[28 + l :]


g, binary = parse(original)
V = np.array
I = np.eye(3)
X = lambda a: RR.from_rotvec([a, 0, 0]).as_matrix()
Y = lambda a: RR.from_rotvec([0, a, 0]).as_matrix()
Z = lambda a: RR.from_rotvec([0, 0, a]).as_matrix()
B = X(pi / 2)
rest = {}
G = {}
parent = {}
node = {}


def scan(i, par, r, p):
    n = g["nodes"][i]
    name = n["name"]
    node[name] = i
    parent[name] = par
    rest[name] = p + r @ V(n.get("translation", [0.0, 0.0, 0.0]))
    G[name] = r @ RR.from_quat(n.get("rotation", [0, 0, 0, 1])).as_matrix()
    for j in n.get("children", []):
        scan(j, name, G[name], rest[name])


scan(g["skins"][0]["joints"][0], None, B, np.zeros(3))
assert len(node) == 17 and set(node.values()) == set(g["skins"][0]["joints"])


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2 * t)


def axisrot(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    v = np.cross(a, b)
    K = V([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return I + K + K @ K / (1.0 + a @ b)


# Local travel is -Y, then +X. The room places the actor at +90 degrees.
R = 1.1
straight = 1.22
total = 5.40


def route(d):
    t = min(pi / 2, max(0.0, (d - straight) / R))
    return V(
        [
            R * (1 - cos(t)) + max(0, d - straight - R * pi / 2),
            -min(d, straight) - R * sin(t),
            0.0,
        ]
    ), t


start = 57
duration = 15
N = 16
ds = total / (N - 1)


def footstep(n, s):
    p, a = route(ds * min(N - 1, max(0, n)))
    return p + Z(a) @ V([s * 0.098, 0, 0.085]), a


def take(f):
    u0 = (f - start) / duration
    u = min(float(N), max(0.0, u0))
    k = min(N - 1, int(u))
    t = u - k
    side = (-1) ** k
    d = ds * (
        0.5 * t * t
        if k == 0
        else (N - 1 - 0.5 * (1.0 - t) ** 2 if k == N - 1 else u - 0.5)
    )
    center, ang = route(d)
    travel = Z(ang)
    run = smooth((u0 + 0.42) / 1.20) * (1 - smooth((u0 - N + 0.82) / 1.35))
    phase = pi * u
    feet = []
    planted = []
    pose = {}
    for s in (1, -1):
        m = k + 1 if s == side else k
        aft, aa = footstep(m - 2, s)
        fore, ab = footstep(m, s)
        v = min(1.0, max(0.0, (t - 0.078) / 0.852)) if s == side else 1.0
        w = smooth(v)
        swing = sin(pi * v) ** 2
        pt = aft * (1 - w) + fore * w
        # The outside leg cuts inside the arc if it swings along the chord.
        # Restore part of the lateral arc while the foot is clear of the ground.
        side_clearance = 0.012 + (
            0.049 * (1 - cos((ab - aa) / 2)) / (1 - cos(ds / R)) if s < 0 else 0
        )
        pt += travel @ V(
            [
                s * side_clearance * swing,
                0,
                0.077 * sin(pi * v) ** 1.5 * (0.76 if k in [0, N - 1] else 1),
            ]
        )
        pitch = 0.218 * sin(tau * v) * swing
        feet.append((pt, Z(aa * (1 - w) + ab * w) @ X(pitch)))
        planted.append(v <= 0 or v >= 1)
    # Ease the start and stop to load the stance leg before lifting the other.
    sway = -0.044 * sin(phase) * run
    sway -= 0.025 * smooth((u0 + 0.57) / 0.50) * (1 - smooth(u0 / 0.62))
    sway += 0.025 * smooth((u0 - N + 0.62) / 0.62) * (1 - smooth((u0 - N) / 0.53))
    breath = sin(tau * f / 84)
    pose["Root"] = travel
    pelvis = travel @ Z(-0.046 * run * cos(phase)) @ Y(-0.016 * run * sin(phase))
    pose["Pelvis"] = pelvis
    h = (0.918 + 0.001 * breath) * (1 - run) + (0.894 + 0.019 * sin(phase) ** 2) * run
    shift = travel @ V([sway, 0.0, 0.0])
    # Legs solve against stationary world contacts. Constrain the height for both limbs.
    for j, s in enumerate((1, -1)):
        rel = pelvis @ V([s * 0.098, 0, 0])
        delta = feet[j][0] - center - shift - rel
        limit = delta[2] + sqrt(0.8330**2 - delta[0] ** 2 - delta[1] ** 2)
        h = min(h, limit) - max(0.0, 0.008 - abs(h - limit)) ** 2 / 0.032
    pelvispos = center + shift + V([0, 0, h])
    # The eyes and shoulders anticipate the bend.
    lead = route(d + 0.42)[1] - ang
    turn = sin(2 * ang)
    pose["Spine"] = (
        travel
        @ Z(0.039 * run * cos(phase) + 0.12 * lead + 0.009 * breath)
        @ X(0.035 * run + 0.009 * breath)
        @ Y(-0.017 * run * sin(phase) - turn * 0.025)
    )
    pose["Chest"] = (
        travel
        @ Z(0.076 * run * cos(phase) + 0.25 * lead + 0.015 * breath)
        @ Y(0.019 * run * sin(phase) - turn * 0.029)
        @ X(0.026 * run + 0.012 * breath)
    )
    pose["Head"] = (
        travel
        @ Z(
            0.58 * lead
            + 0.018 * sin(phase) * run
            + 0.052 * sin(tau * f / 106) * (1 - run)
        )
        @ X(
            -0.015
            + 0.013 * breath
            + 0.012 * run * cos(2 * phase)
            + 0.07 * smooth((f - 298) / 32)
        )
    )
    for j, (s, suf) in enumerate([(1, ".L"), (-1, ".R")]):
        a = "Arm" + suf
        fa = "Forearm" + suf
        pose[a] = (
            pose["Chest"]
            @ X(-0.018 - 0.246 * s * run * cos(phase) + 0.015 * breath)
            @ Y((0.121 - 0.016 * run) * s)
        )
        pose[fa] = pose[a] @ X(
            -0.124 - 0.055 * run * s * cos(phase + 0.3) + 0.014 * breath
        )
        pose["Hand" + suf] = (
            pose[fa] @ Z(0.12 * s) @ X(0.031 * run * s * sin(phase + 0.2))
        )
        th = "Thigh" + suf
        sn = "Shin" + suf
        ft = "Foot" + suf
        hip = pelvispos + pelvis @ (rest[th] - rest["Pelvis"])
        an, footrot = feet[j]
        d1 = rest[sn] - rest[th]
        d2 = rest[ft] - rest[sn]
        v = an - hip
        l = np.linalg.norm(v)
        v = v / l
        pole = travel @ V([s * 0.058, -1, 0])
        pole -= v * (pole @ v)
        pole /= np.linalg.norm(pole)
        q = (d1 @ d1 - d2 @ d2 + l * l) / (2 * l)
        assert q * q < d1 @ d1, (f, j, q)
        knee = hip + v * q + pole * sqrt(d1 @ d1 - q * q)
        pose[th] = travel @ axisrot(d1, travel.T @ (knee - hip))
        pose[sn] = travel @ axisrot(d2, travel.T @ (an - knee))
        pose[ft] = footrot
    return (
        center,
        ang,
        pelvispos,
        pose,
        dict(
            frame=f,
            stance=planted,
            ankles=[pt.tolist() for pt, _ in feet],
            pelvis=pelvispos.tolist(),
            root=center.tolist(),
            turn_deg=degrees(ang),
            travel_m=d,
        ),
    )


samples = [take(i / 2) for i in range(721)]
(D / "proof/targets.json").write_text(
    json.dumps([p[-1] for p in samples], separators=(",", ":"))
)
data = bytearray(binary)


def store(a, kind):
    a = np.asarray(a, dtype="<f4")
    view = len(g["bufferViews"])
    g["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes))
    data.extend(a.tobytes())
    ac = dict(bufferView=view, componentType=5126, count=len(a), type=kind)
    if kind == "SCALAR":
        ac.update(min=[float(a.min())], max=[float(a.max())])
    g["accessors"].append(ac)
    return len(g["accessors"]) - 1


def clip(name, first, last):
    times = np.arange((last - first) * 2 + 1) / 48
    source = samples[2 * first : 2 * last + 1]
    anchor, init = source[0][:2]
    inv = Z(-init)
    t = store(times, "SCALAR")
    sam = []
    channels = []

    def add(n, path, values):
        v = np.asarray(values)
        if path == "rotation":
            v = RR.from_matrix(v).as_quat()
            for i in range(1, len(v)):
                if v[i - 1] @ v[i] < 0:
                    v[i] *= -1
        ac = store(v, "VEC4" if path == "rotation" else "VEC3")
        channels.append(dict(sampler=len(sam), target=dict(node=node[n], path=path)))
        sam.append(dict(input=t, output=ac, interpolation="LINEAR"))

    add("Root", "translation", [B.T @ inv @ (p - anchor) for p, _, _, _, _ in source])
    add(
        "Pelvis",
        "translation",
        [B.T @ r["Root"].T @ (pel - p) for p, _, pel, r, _ in source],
    )
    for n in node:
        par = parent[n]
        add(
            n,
            "rotation",
            [
                (G[par].T @ r[par].T if par else B.T @ inv) @ r[n] @ G[n]
                for _, _, _, r, _ in source
            ],
        )
    g["animations"].append(dict(name=name, samplers=sam, channels=channels))
    return dict(
        name=name,
        start=first / 24,
        end=last / 24,
        root_xyz_blender_m=(inv @ (source[-1][0] - anchor)).tolist(),
        yaw_deg=degrees(source[-1][1] - init),
    )


clips = [
    clip(*v)
    for v in [
        ("Guild15", 0, 360),
        ("Start", 48, 72),
        ("Stride", 72, 102),
        ("TurnLeft90", 102, 192),
        ("Approach", 192, 267),
        ("Brake", 267, 312),
    ]
]
g["buffers"][0]["byteLength"] = len(data)
j = json.dumps(g, separators=(",", ":")).encode()
j += b" " * (-len(j) % 4)
out = (
    struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data))
    + struct.pack("<I4s", len(j), b"JSON")
    + j
    + struct.pack("<I4s", len(data), b"BIN\0")
    + data
)
tar = D / "export/Kael_Guild15.glb"
tar.write_bytes(out)
new, chunk = parse(tar.read_bytes())
old, _ = parse(original)
for key in old:
    if key == "buffers":
        continue
    if key in ["animations", "accessors", "bufferViews"]:
        assert new[key][: len(old[key])] == old[key]
    else:
        assert new[key] == old[key]
assert chunk[: len(binary)] == binary
report = dict(
    source=sha(original),
    export=sha(out),
    binary_r02=sha(binary),
    unchanged_bytes=len(binary),
    unchanged_skin=g["skins"][0]["joints"],
    joint_names=list(node),
    original_clips=["Idle", "Walk"],
    new_clips=clips,
)
(D / "proof/identity.json").write_text(json.dumps(report, indent=2))
print(report["export"], len(out), clips)
