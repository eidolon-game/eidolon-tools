import os, sys

sys.path.insert(0, os.path.abspath("src"))
from lib import *
from mathutils.bvhtree import BVHTree

D = json.load(open("input/study.json"))
J = {k: V(v) for k, v in D["joints"].items()}


def mix(a, b, t):
    t = max(0, min(1, t))
    t = t * t * (3 - 2 * t)
    return {a: 1 - t, b: t}


def neck(p, i):
    return mix("Chest", "Head", (p[2] - 1.46) / 0.08)


skin = mesh("Kael | volto", *D["head"][:2], "Oliva", D["head"][2], bind=neck)
for v in skin.data.vertices:
    if v.co.z < 1.515:
        u = min(1, (1.515 - v.co.z) / 0.04)
        v.co.x *= 1 - 0.48 * u
        v.co.y *= 1 - 0.35 * u
# Keep the rear scalp beneath the fitted hair shell even when subdivided.
for v in skin.data.vertices:
    x, y, z = v.co
    if z > 1.68 and y > -0.07:
        d = V((x / 0.0815, (y + 0.054) / 0.1115, (z - 1.661) / 0.1135)).length
        if d > 0.968:
            v.co = V((0, -0.054, 1.661)) + (v.co - V((0, -0.054, 1.661))) * (0.968 / d)
sub(skin, 2)
bvh = BVHTree.FromPolygons(
    [v.co for v in skin.data.vertices], [p.vertices[:] for p in skin.data.polygons]
)


def front(x, z):
    q = bvh.ray_cast((x, -0.3, z), (0, 1, 0))[0]
    return q.y if q else -0.14


hairs = [
    mat("Castano " + str(i), c, (0.82, 0.71, 0.77, 0.66, 0.81)[i])
    for i, c in enumerate(
        [(31, 18, 14), (46, 27, 19), (58, 35, 23), (68, 42, 30), (37, 22, 17)]
    )
]


def strands(name, lines, n=4):
    # tapered bundles with independent UVs
    for k, h in enumerate(hairs):
        vv = []
        ff = []
        uv = []
        for ps, r, col in lines:
            if k != col:
                continue
            ps = list(map(V, ps))
            start = len(vv)
            for j, p in enumerate(ps):
                t = j / (len(ps) - 1)
                d = (ps[min(j + 1, len(ps) - 1)] - ps[max(j - 1, 0)]).normalized()
                a = (
                    d.orthogonal().normalized()
                    if not j
                    else (a - d * d.dot(a)).normalized()
                )
                b = d.cross(a)
                for i in range(n):
                    vv.append(
                        p
                        + (a * cos(i * tau / n) + b * sin(i * tau / n))
                        * r
                        * (1 - 0.94 * t**2)
                    )
                    if j:
                        l = start + (j - 1) * n + i
                        m = start + (j - 1) * n + (i + 1) % n
                        ff.append((l, m, m + n, l + n))
                        uv.append(
                            [
                                (i / n, t - 0.1),
                                ((i + 1) / n, t - 0.1),
                                ((i + 1) / n, t),
                                (i / n, t),
                            ]
                        )
        if vv:
            mesh(name, vv, ff, h, uv, True, "Head")


def eyes():
    lines = []
    for s in [-1, 1]:
        # Continuous eye surface with a steeper cornea and hand-fitted tear margin.
        center = V((s * 0.0306, -0.1320, 1.658))
        rows = []
        for j in range(54):
            phi = 0.001 + j * 2.18 / 53
            ring = []
            for i in range(80):
                q = i * tau / 80
                dx = 0.016 * sin(phi) * cos(q)
                dz = 0.01455 * sin(phi) * sin(q)
                bulge = 0.00096 * exp(-((dx / 0.00575) ** 2 + (dz / 0.00575) ** 2))
                ring.append(
                    (
                        center.x + dx,
                        center.y - 0.01465 * cos(phi) - bulge,
                        center.z + dz,
                    )
                )
            rows.append(ring)
        grid(
            "Occhio",
            rows,
            "Cornea",
            cap=False,
            bind="Head",
            rev=True,
            uvfun=lambda i, j: (
                0.5 + (rows[j][i % 80][0] - center.x) / 0.034,
                0.5 + (rows[j][i % 80][2] - center.z - 0.00038) / 0.034,
            ),
        )
        lower = []
        for x in np.linspace(0.021, 0.044, 44):
            xx = s * x
            zs = np.arange(1.651, 1.657, 0.00009)
            z = next(
                (
                    z
                    for z in zs
                    if front(xx, z)
                    > -0.132
                    - 0.01465
                    * sqrt(
                        max(
                            0,
                            1
                            - ((x - 0.0306) / 0.016) ** 2
                            - ((z - 1.658) / 0.01455) ** 2,
                        )
                    )
                ),
                1.656,
            )
            lower.append((xx, front(xx, z - 0.00038) - 0.0001, z - 0.00033))
        tube(
            "Lacrima",
            lower,
            [0.00014 + 0.00019 * sin(pi * i / 43) for i in range(44)],
            mat("Margine umido", (135, 70, 62), 0.135),
            "Head",
            6,
        )
        for i in range(200):
            t = U(0, 1)
            x = 0.01 + 0.044 * t + U(-0.0018, 0.0018)
            z = (
                1.673
                + 0.006 * sin(2.85 * t)
                - 0.003 * t
                + U(-1, 1) * (0.004 - 0.0028 * t)
                + 0.001 * s
            )
            path = []
            for a in range(5):
                q = a / 4
                X = s * (x + q * 0.0055)
                Z = z + 0.003 * q * (1 - 1.6 * t) + 0.001 * sin(pi * q)
                path.append((X, front(X, Z) - 0.00046 - 0.00045 * sin(pi * q), Z))
            lines.append(
                (
                    path,
                    U(0.000135, 0.0003) * (0.57 + 0.43 * sin(t * pi)),
                    C([0, 1, 2, 4]),
                )
            )
        for i in range(86):
            t = U(0, 1)
            x = s * (0.021 + 0.023 * t)
            z = 1.6567 + 0.0044 * sin(pi * t) ** 0.7 + 0.00065 * t
            y = front(x, z + 0.00118) - 0.0005
            lines.append(
                (
                    [
                        (x, y, z + 0.001),
                        (x + s * 0.0006, y - 0.001, z),
                        (x + s * 0.0014, y - U(0.002, 0.0037), z + 0.001),
                    ],
                    0.000121,
                    0,
                )
            )
    strands("Sopracciglia e ciglia", lines, 4)


eyes()


def hair():
    def scalp(a, t, d=0):
        return V(
            (
                (0.078 + d) * sin(a) * sin(t),
                -0.054 - (0.108 + d) * cos(a) * sin(t),
                1.661 + (0.110 + d) * cos(t),
            )
        )

    def limit(a):
        return (
            0.945 + 0.86 * (1 - cos(a)) - 0.12 * sin(2 * a + 0.26) + 0.04 * sin(8 * a)
        )

    rows = [
        [
            scalp(i * tau / 96, limit(i * tau / 96) * (1 - j / 25) + 0.013, 0.0035)
            for i in range(96)
        ]
        for j in range(26)
    ]
    grid("Radici", rows, hairs[0], cap=False, bind="Head")
    lines = []
    variation = random.Random(31009)
    for i in range(515):
        a = U(-pi, pi)
        end = limit(a) + U(0.01, 0.29)
        if abs(a) < 0.89:
            end += (
                -0.024
                + 0.14 * sin(6 * a)
                - 0.115 * cos(3 * a)
                + 0.17 * exp(-(((a + 0.52) / 0.27) ** 2))
            )
        st = U(0.12, 0.76) * end
        drift = U(0.05, 0.4) * (-1 if a < -0.22 else 1)
        puff = U(0.002, 0.015)
        wave = U(0.028, 0.091)
        # Groups of hair leave the temples in opposite sweeps, with different
        # partings, density, curvature, length, and separation on each side.
        side = 1 if a > 0 else -1
        temple = exp(-(((abs(a) - 1.33) / 0.65) ** 4))
        section = variation.random()
        apex = variation.uniform(0.3, 0.72)
        lock = variation.uniform(-0.105, 0.13) + 0.085 * sin(7.0 * a + 1)
        turn = variation.uniform(-0.14, 0.085)
        lift = variation.uniform(0.001, 0.008)
        angle = variation.uniform(-1.6, 1.8)
        wave *= 1.0 - 0.65 * temple
        if section < 0.34:
            end -= 0.26 * temple
            st *= 0.72
        if section > 0.67:
            st = min(st + 0.15 * temple, end - 0.44)
            end += 0.08 * temple
        for k in range(9):
            ja = U(-0.051, 0.051)
            dh = U(-0.002, 0.002)
            f = U(0.8, 1.2)
            e = end + U(-0.08, 0.08)
            stray = variation.uniform(0.001, 0.005) if k == 8 else 0
            path = []
            for j in range(12):
                t = j / 11
                l = st * (1 - t) + e * t
                theta = a + drift * (t - 1) + ja + wave * sin(t * 6) * f
                arch = sin(pi * t)
                theta += temple * (
                    lock * arch
                    + turn * t * t
                    + 0.06 * sin(angle + 7 * t) * arch
                    + 0.7 * ja * t * t
                )
                ridge = temple * (
                    lift * exp(-(((t - apex) / 0.20) ** 2))
                    + stray * arch
                    + 0.0016 * sin(a * 22.0 + 7.0 * t)
                )
                point = scalp(
                    theta,
                    l,
                    0.001
                    + dh
                    + (0.005 + 1.45 * puff * sin(pi * t)) * (0.45 + 0.55 * t)
                    + 0.0015 * sin(9 * t + ja * 22)
                    + ridge
                    - 0.0045 * max(0.0, 1.0 - t * 5.0) ** 2,
                )
                if cos(a) > 0.58:
                    point.z -= 0.005 * t**4
                point.x += side * temple * (0.003 + 0.003 * sin(5 * a) + stray) * t**5
                point.z -= temple * (0.008 + 0.003 * sin(a * 6)) * t**4
                path.append(point)
            lines.append(
                (
                    path,
                    U(0.00059, 0.00114) if k < 2 else U(0.000087, 0.000305),
                    C([0, 1, 1, 2, 3, 4]),
                )
            )
    # swept crown
    for i in range(290):
        a = U(-1.3, 1.5)
        l = U(-0.35, 0.35)
        lines.append(
            (
                [
                    scalp(a, l + 0.88 * t, 0.003 + 0.014 * sin(pi * t))
                    for t in np.linspace(0, 1, 12)
                ],
                U(0.00026, 0.00082),
                C([1, 4, 0, 2]),
            )
        )
    # Thin escape hairs on the contour, rooted under the locks.
    for i in range(185):
        s = variation.choice([-1, 1])
        a = s * variation.uniform(0.77, 2.13)
        st = variation.uniform(0.46, 1.22)
        end = st + variation.uniform(0.36, 1.0)
        sweep = variation.uniform(-0.14, 0.31) * s
        bow = variation.uniform(0.006, 0.019)
        tilt = variation.uniform(-0.06, 0.08)
        path = []
        for j in range(12):
            t = j / 11
            angle = a + sweep * t + tilt * sin(6 * t)
            q = scalp(
                angle, st + (end - st) * t, 0.003 + bow * sin(2.84 * t) + 0.012 * t
            )
            q.z -= 0.007 * t * t
            path.append(q)
        lines.append(
            (path, variation.uniform(0.000063, 0.00016), variation.choice([0, 2, 3, 4]))
        )
    strands("Ciocche", lines)


hair()
thread = mat("Filo di lino", (184, 144, 90), 0.72)
edge = mat("Costa tinta", (55, 29, 18), 0.61)
boot = mat("Guardolo", (43, 31, 25), 0.68)
trim = mat("Pelle ingrassata", (68, 34, 19), 0.41)


def stitch(ps, bind, r=0.0012, skip=2):
    for i in range(0, len(ps) - 1, skip):
        tube("Punto sella", [ps[i], ps[i + 1]], r, thread, bind, 5)


def body(p, i):
    z = p[2]
    return (
        mix("Pelvis", "Spine", (z - 1.01) / 0.16)
        if z < 1.17
        else mix("Spine", "Chest", (z - 1.17) / 0.17)
    )


def shirt(a, z):
    return (
        0.0038 * sin(15 * a + 4 * z)
        + 0.0023 * cos(32 * a - 12 * z)
        + 0.0017 * cos(9 * a + z * 48)
    )


def leather(a, z):
    return 0.0016 * cos(10 * a + 9 * z) + 0.0012 * sin(16 * a + 13 * z)


def vest(n, ls, m, wr=None, bind=body):
    return sub(
        loft(n, [(z, 0, y, w, d) for z, w, d, y in ls], m, bind, 72, wr, (2.3, 1.5))
    )


vest(
    "Camicia",
    [
        (0.892, 0.194, 0.155, 0.012),
        (0.903, 0.195, 0.155, 0.011),
        (0.926, 0.188, 0.15, 0.006),
        (0.953, 0.165, 0.13, 0),
    ],
    "Lino",
    shirt,
)
vest(
    "Farsetto",
    [
        (0.93, 0.19, 0.15, 0.008),
        (0.939, 0.19, 0.15, 0.008),
        (0.982, 0.175, 0.139, 0.005),
        (1.068, 0.161, 0.127, 0),
        (1.11, 0.156, 0.121, 0),
        (1.179, 0.166, 0.126, -0.002),
        (1.275, 0.194, 0.143, -0.007),
        (1.34, 0.211, 0.148, -0.011),
        (1.409, 0.212, 0.133, -0.011),
        (1.435, 0.189, 0.122, -0.012),
        (1.469, 0.125, 0.11, -0.016),
        (1.486, 0.091, 0.092, -0.023),
        (1.49, 0.082, 0.086, -0.023),
    ],
    "Cuoio",
    leather,
)
inner = vest(
    "Collo di lino",
    [
        (1.47, 0.098, 0.091, -0.025),
        (1.48, 0.104, 0.099, -0.026),
        (1.493, 0.092, 0.093, -0.025),
        (1.51, 0.087, 0.09, -0.028),
        (1.529, 0.089, 0.092, -0.027),
        (1.534, 0.081, 0.088, -0.028),
    ],
    "Lino",
    shirt,
)


def loop(z, w, d, y, r, m, b=body):
    tube(
        "Orlo",
        [(w * sin(a), y - d * cos(a), z) for a in np.linspace(0, tau, 95)],
        r,
        m,
        b,
    )


def selvage(garment, z, radius, material):
    surface = BVHTree.FromPolygons(
        [v.co for v in garment.data.vertices],
        [p.vertices[:] for p in garment.data.polygons],
    )
    points = []
    for a in np.linspace(0, tau, 148):
        p, n, _, _ = surface.ray_cast(V((0, -0.025, z)), V((sin(a), -cos(a), 0)))
        assert p is not None
        points.append(p + n * 0.00048)
    tube("Profilo", points, radius, material, body)


selvage(inner, 1.523, 0.00165, thread)
# Bias-cut wool collar, turned edges
outer = vest(
    "Gorgiera",
    [
        (1.445, 0.121, 0.113, -0.025),
        (1.451, 0.131, 0.118, -0.025),
        (1.47, 0.122, 0.114, -0.024),
        (1.48, 0.107, 0.107, -0.025),
        (1.49, 0.117, 0.11, -0.023),
        (1.509, 0.099, 0.098, -0.022),
    ],
    "Panno",
    lambda a, z: 0.004 * sin(7 * a + 4 * z) + 0.003 * cos(a * 3 + 80 * z),
)
for z in [1.459, 1.49]:
    selvage(outer, z, 0.0026, edge)
loop(0.94, 0.19, 0.15, 0.008, 0.004, edge)
for z, w, d, y in [
    (1.018, 0.179, 0.14, 0),
    (1.085, 0.168, 0.132, 0),
    (0.953, 0.186, 0.148, 0.008),
]:
    stitch(
        [
            ((w + 0.001) * sin(a), y - (d + 0.001) * cos(a), z)
            for a in np.linspace(0, tau, 131)
        ],
        "Pelvis",
    )
vest(
    "Cintura",
    [
        (1.01, 0.178, 0.14, 0),
        (1.016, 0.181, 0.142, 0),
        (1.077, 0.17, 0.134, 0),
        (1.09, 0.166, 0.13, 0),
    ],
    trim,
    None,
    "Pelvis",
)
for z, w, d in [(1.018, 0.18, 0.142), (1.081, 0.169, 0.133)]:
    loop(z, w, d, 0, 0.002, edge, "Pelvis")
for s in [-1, 1]:
    box(
        "Fibbia",
        (s * 0.048, -0.148, 1.05),
        (0.009, 0.015, 0.076),
        "Ottone",
        0.003,
        bind="Pelvis",
    )
    box(
        "Fibbia",
        (0, -0.148, 1.05 + 0.034 * s),
        (0.099, 0.015, 0.009),
        "Ottone",
        0.003,
        bind="Pelvis",
    )
box("Ardiglione", (0.017, -0.158, 1.05), (0.074, 0.006, 0.007), "Ottone", bind="Pelvis")
for i in range(4):
    a = 0.46 + i * 0.18
    oval(
        "Foro",
        (0.18 * sin(a), -0.14 * cos(a), 1.05),
        (0.004, 0.004, 0.004),
        edge,
        "Pelvis",
        12,
        6,
    )
# Front and back seam profiles
zp = [1.084, 1.122, 1.18, 1.275, 1.34, 1.41, 1.435, 1.473]
fp = [-0.129, -0.124, -0.128, -0.15, -0.158, -0.145, -0.136, -0.126]


def panel(x, z, back=False):
    w = np.interp(z, zp, [0.162, 0.159, 0.17, 0.193, 0.21, 0.205, 0.186, 0.123])
    y = np.interp(z, zp, [0, 0, -0.002, -0.007, -0.011, -0.011, -0.013, -0.016])
    r = y - np.interp(z, zp, fp)
    return y + (1 if back else -1) * (r * sqrt(max(0.001, 1 - (x / w) ** 2)) + 0.002)


for back in (False, True):
    for s in (-1, 1):
        for a in [0.09, 0.018] if not back else [0.09]:
            path = [
                (s * a * (1 + 0.2 * sin((z - 1.2) * 9)), z)
                for z in np.linspace(1.09, 1.445, 59)
            ]
            tube(
                "Guardia",
                [(x, panel(x, z, back), z) for x, z in path],
                0.005,
                edge,
                body,
            )
            stitch(
                [
                    (
                        x + 0.006 * s,
                        panel(x + 0.006 * s, z, back) + (0.002 if back else -0.002),
                        z,
                    )
                    for x, z in path
                ],
                body,
                0.001,
            )
for i in range(6):
    z = 1.14 + i * 0.053
    for s in (-1, 1):
        oval(
            "Occhiello",
            (s * 0.022, panel(0.022, z) - 0.005, z),
            (0.006, 0.003, 0.006),
            "Ottone",
            "Chest" if z > 1.24 else "Spine",
            12,
            7,
        )
        if i < 5:
            tube(
                "Laccio",
                [
                    (s * 0.022, panel(0.022, z) - 0.006, z),
                    (0, panel(0, z + 0.024) - 0.012, z + 0.024),
                    (-s * 0.022, panel(0.022, z + 0.053) - 0.006, z + 0.053),
                ],
                0.0026,
                trim,
                body,
            )
# cross-body leather baldric with inset border and saddle stitches
for rev in [False, True]:

    def belt(t, k):
        z = 1.082 + 0.368 * t
        x = -0.116 + 0.233 * t + k * 0.021
        y = panel(x, z, rev) + (1 if rev else -1) * (
            0.004 + 0.024 * sin(pi * t) ** 3 + 0.009 * cos(t * pi * 2) ** 2
        )
        return V((x, y, z))

    rows = [[belt(t, k) for k in np.linspace(-1, 1, 7)] for t in np.linspace(0, 1, 52)]
    o = grid("Tracolla", rows, trim, False, False, body, rev=rev)
    apply(o, "SOLIDIFY", thickness=0.004)
    o.data.uv_layers.remove(o.data.uv_layers.active)
    proj(o.data, 2, axis=2)
    for k in (-1, 1):
        tube("Guardia", [belt(t, k) for t in np.linspace(0, 1, 49)], 0.0021, edge, body)
        stitch(
            [
                belt(t, k * 0.72) + V((0, 0.001 if rev else -0.001, 0))
                for t in np.linspace(0.015, 0.985, 81)
            ],
            body,
            0.00094,
        )
    for t in (0.11, 0.82, 0.9):
        tube(
            "Passante",
            [
                belt(t, -1.12),
                belt(t, 0) + V((0, 0.004 if rev else -0.004, 0)),
                belt(t, 1.12),
            ],
            0.0046,
            "Ottone",
            body,
        )
        oval(
            "Perno",
            belt(t + 0.031, 0),
            (0.0045, 0.004, 0.0045),
            "Ottone",
            body,
            n=14,
            k=7,
        )
# articulated limbs
A = {}
for s, side in [(1, "L"), (-1, "R")]:
    up = "Arm." + side
    lo = "Forearm." + side
    hand = "Hand." + side
    sh = V((s * 0.193, -0.014, 1.411))
    el = V((s * 0.305, 0.002, 1.14))
    w = V((s * 0.365, -0.082, 0.903))
    A[side] = sh, el, w

    def arm(p, i):
        return mix(lo, up, (p[2] - 1.07) / 0.14)

    def armline(z):
        p = (
            el.lerp(sh, (z - el.z) / (sh.z - el.z))
            if z > el.z
            else el.lerp(w, (z - el.z) / (w.z - el.z))
        )
        return p.x, p.y

    def sleeve(zs, m, nm, wr=None):
        return sub(
            loft(
                nm,
                [(z, *armline(z), rx, ry) for z, rx, ry in zs],
                m,
                arm,
                40,
                wr,
                (1.6, 2.4),
            )
        )

    sleeve(
        [
            (0.95, 0.03, 0.03),
            (1.016, 0.043, 0.039),
            (1.052, 0.049, 0.048),
            (1.112, 0.072, 0.077),
            (1.132, 0.065, 0.066),
            (1.148, 0.077, 0.078),
            (1.17, 0.071, 0.071),
            (1.23, 0.079, 0.081),
            (1.318, 0.074, 0.088),
            (1.38, 0.078, 0.099),
            (1.425, 0.079, 0.092),
            (1.45, 0.065, 0.076),
            (1.46, 0.01, 0.01),
        ],
        "Lino",
        "Manica",
        lambda a, z: (
            0.004 * sin(a * 9 + z * 17)
            + 0.003 * cos(a * 7 - z * 23)
            + 0.005 * sin(z * 106 + 2 * cos(a * 3 + z * 12))
        ),
    )
    sleeve(
        [
            (0.897, 0.049, 0.051),
            (0.907, 0.054, 0.055),
            (0.963, 0.057, 0.058),
            (1.046, 0.072, 0.077),
            (1.065, 0.073, 0.078),
        ],
        "Cuoio",
        "Polsino",
    )
    for z, r in [(0.911, 0.054), (1.054, 0.077)]:
        sleeve(
            [
                (z - 0.008, r + 0.003, r + 0.004),
                (z, r + 0.004, r + 0.006),
                (z + 0.008, r + 0.004, r + 0.005),
            ],
            edge,
            "Fascia",
        )
        x, y = armline(z)
        oval(
            "Ribattino",
            (x + s * (r + 0.004), y, z),
            (0.005, 0.007, 0.007),
            "Ottone",
            lo,
        )
    # Flexible upper tabs follow the chest while the lower seam follows the arm.
    from shoulders import creases, edge as cut, pressure

    def pad_weight(p, i):
        st = min(1.0, max(0.0, (p[2] - 1.391) / 0.085))
        upper = st * st * (3.0 - 2.0 * st)
        chest = 0.48 * upper * max(0.18, min(0.86, 0.43 + (0.195 - abs(p[0])) * 4.2))
        return {up: 1.0 - chest, "Chest": chest}

    levels = 76
    around = 128
    land = np.linspace(0, 1, levels + 1)
    theta = np.arange(around) * tau / around
    aa, vv = np.meshgrid(theta, land)
    # Distinct leather panels, relieved at the armhole, wider across the upper arm.
    cx = [
        0,
        0.028,
        0.075,
        0.17,
        0.29,
        0.45,
        0.6,
        0.70,
        0.79,
        0.85,
        0.91,
        0.952,
        0.985,
        1,
    ]
    rx = np.interp(
        vv,
        cx,
        [
            0.085,
            0.09,
            0.092,
            0.091,
            0.092,
            0.095,
            0.095,
            0.089,
            0.08,
            0.07,
            0.057,
            0.044,
            0.024,
            0.009,
        ],
    )
    ry = np.interp(
        vv,
        cx,
        [
            0.106,
            0.108,
            0.113,
            0.112,
            0.114,
            0.117,
            0.116,
            0.111,
            0.099,
            0.085,
            0.070,
            0.05,
            0.024,
            0.009,
        ],
    )
    for profile in (rx, ry):
        for _ in range(6):
            profile[1:-1] = (
                0.25 * profile[:-2] + 0.5 * profile[1:-1] + 0.25 * profile[2:]
            )
    z = 1.34 + 0.141 * vv + cut(aa, s) * (1 - vv**2)
    wrinkle = (
        0.0015 * np.cos(5 * aa + s * 7 * vv)
        + 0.00175 * np.sin(3 * aa + 3.1 * vv)
        + 0.0012 * np.sin(9 * aa + vv * 6.5 + 0.7 * s)
    ) * (1.0 - vv**4)
    wrinkle -= 0.00237 * creases(aa, vv, s) + 0.002 * pressure(aa, vv, s)
    wrinkle -= 0.00135 * np.exp(-(((vv - 0.14) / 0.025) ** 2))
    rows = []
    for j in range(levels + 1):
        row = []
        for i in range(around):
            zz = float(z[j, i])
            x, y = armline(zz)
            a = theta[i]
            drape = wrinkle[j, i]
            row.append(
                (x + (rx[j, i] + drape) * sin(a), y - (ry[j, i] + drape) * cos(a), zz)
            )
        rows.append(row)
    pad = sub(
        grid(
            "Spallina",
            rows,
            "Spalle",
            bind=pad_weight,
            uvfun=lambda i, j: (
                i / around,
                (0.52 if s == 1 else 0.02) + 0.46 * j / levels,
            ),
        )
    )
    for z, r in [(0.927, 0.055), (1.033, 0.071)]:
        xx, yy = armline(z)
        stitch(
            [
                (xx + r * sin(a), yy - (r + 0.003) * cos(a), z)
                for a in np.linspace(0, tau, 65)
            ],
            lo,
            0.00093,
        )
    pad_surface = BVHTree.FromPolygons(
        [v.co for v in pad.data.vertices], [p.vertices[:] for p in pad.data.polygons]
    )

    def pin(a, v, depth):
        # Follow a point on the original cutting pattern. Project back onto
        # the subdivided panel rather than traversing a concave lower edge.
        i = a * around / tau
        j = v * levels

        def at(k):
            return V(rows[k][floor(i) % around]).lerp(
                V(rows[k][(floor(i) + 1) % around]), i - floor(i)
            )

        q = at(floor(j)).lerp(at(floor(j) + 1), j - floor(j))
        p, n, _, _ = pad_surface.find_nearest(q)
        assert p is not None
        return p + n * depth

    tube(
        "Cantonale",
        [pin(a, 0.064, 0.0007) for a in np.linspace(0, tau, 72)],
        0.0032,
        edge,
        up,
    )
    stitch(
        [pin(a, 0.143, 0.0007) for a in np.linspace(0, tau, 113)],
        up,
        0.00112,
    )
    for a in (s * 0.52, s * 1.72, s * 2.7):
        oval(
            "Borchia",
            pin(a, 0.218, 0.0005),
            (0.0065,) * 3,
            "Ottone",
            up,
        )
    orig = side.lower()
    pts, fc, uv = D[orig]
    base = J[orig + "-hand"]
    q = (J[orig + "-finger-3-1"] - base).rotation_difference(V((s * 0.11, -0.22, -1)))
    sub(
        mesh(
            "Mano " + side,
            [w + q @ (V(p) - base) for p in pts],
            fc,
            "Oliva",
            uv,
            True,
            hand,
        )
    )
    thigh = "Thigh." + side
    shin = "Shin." + side
    foot = "Foot." + side

    def leg(p, i):
        z = p[2]
        if z > 0.83:
            return mix(thigh, "Pelvis", (z - 0.83) / 0.14)
        if z > 0.33:
            return mix(shin, thigh, (z - 0.416) / 0.158)
        return mix(foot, shin, (z - 0.095) / 0.084)

    def pant(zs, m, nm, wr=None):
        return sub(
            loft(
                nm,
                [(z, s * 0.098, y, rx, ry) for z, y, rx, ry in zs],
                m,
                leg,
                48,
                wr,
                (1.3, 2),
            )
        )

    pant(
        [
            (0.292, 0, 0.06, 0.053),
            (0.35, -0.005, 0.071, 0.066),
            (0.385, -0.011, 0.089, 0.085),
            (0.41, -0.016, 0.08, 0.08),
            (0.44, -0.018, 0.067, 0.073),
            (0.49, -0.019, 0.08, 0.089),
            (0.55, -0.017, 0.082, 0.084),
            (0.645, -0.009, 0.088, 0.102),
            (0.754, 0, 0.097, 0.118),
            (0.84, 0.006, 0.093, 0.119),
            (0.878, 0.004, 0.092, 0.122),
            (0.912, 0, 0.079, 0.109),
        ],
        "Panno",
        "Brache",
        lambda a, z: (
            0.002 * sin(9 * a + 5 * z)
            + 0.003 * cos(56 * z + cos(3 * a + z * 4) * 3)
            + 0.002 * sin(97 * z - a * 3)
        ),
    )
    pant(
        [
            (0.053, 0, 0.062, 0.079),
            (0.082, 0, 0.07, 0.092),
            (0.125, -0.002, 0.066, 0.079),
            (0.17, 0.002, 0.058, 0.063),
            (0.192, 0.001, 0.074, 0.067),
            (0.21, 0.006, 0.066, 0.062),
            (0.288, 0.005, 0.076, 0.073),
            (0.36, -0.003, 0.083, 0.082),
            (0.383, -0.007, 0.085, 0.084),
        ],
        "Cuoio",
        "Stivale",
        leather,
    )
    for z, r in [(0.169, 0.071), (0.349, 0.087), (0.379, 0.089)]:
        pant(
            [(z - 0.012, 0, r, r), (z, 0, r + 0.004, r + 0.005), (z + 0.012, 0, r, r)],
            trim,
            "Risvolto",
        )
        oval(
            "Fibbia stivale",
            (s * (0.098 + r), 0, z),
            (0.006, 0.019, 0.012),
            "Ottone",
            shin,
        )
    sub(
        loft(
            "Tomaia",
            [
                (z, s * 0.098, y, w0, d)
                for z, y, w0, d in [
                    (0.022, -0.067, 0.068, 0.142),
                    (0.04, -0.067, 0.071, 0.142),
                    (0.076, -0.073, 0.07, 0.138),
                    (0.091, -0.035, 0.069, 0.102),
                    (0.139, 0, 0.063, 0.071),
                    (0.156, 0.003, 0.054, 0.054),
                ]
            ],
            "Cuoio",
            foot,
        )
    )
    for z, m in [(0, boot), (0.027, trim)]:
        loft(
            "Suola",
            [
                (z, s * 0.098, -0.067, 0.072, 0.146),
                (z + 0.007, s * 0.098, -0.067, 0.074, 0.147),
                (z + (0.028 if z == 0 else 0.015), s * 0.098, -0.067, 0.073, 0.146),
            ],
            m,
            foot,
        )
    stitch(
        [
            (s * 0.098 + 0.074 * cos(a), -0.067 + 0.148 * sin(a), 0.032)
            for a in np.linspace(0, tau, 89)
        ],
        foot,
        0.0012,
    )
# close the trouser fork
oval("Bacino", (0, 0.012, 0.897), (0.179, 0.126, 0.118), "Panno", "Pelvis", 36, 20)
# Join by material, preserving weights. The high frequency details stay editable as mesh islands.
bpy.context.view_layer.update()
for m in list(bpy.data.materials):
    obs = [o for o in S.objects if o.type == "MESH" and o.data.materials[0] == m]
    if obs:
        join(obs, "Kael | " + m.name)
data = bpy.data.armatures.new("Kael")
rig = bpy.data.objects.new("Kael", data)
S.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, parent, h, t):
    b = data.edit_bones.new(name)
    b.head = h
    b.tail = t
    if parent:
        b.parent = data.edit_bones[parent]


bone("Root", None, (0, 0, 0), (0, 0, 0.1))
bone("Pelvis", "Root", (0, 0, 0.92), (0, 0, 1.079))
bone("Spine", "Pelvis", (0, 0, 1.079), (0, 0, 1.247))
bone("Chest", "Spine", (0, 0, 1.247), (0, -0.018, 1.493))
bone("Head", "Chest", (0, -0.018, 1.493), (0, -0.055, 1.74))
for side, (sh, el, w) in A.items():
    s = 1 if side == "L" else -1
    bone("Arm." + side, "Chest", sh, el)
    bone("Forearm." + side, "Arm." + side, el, w)
    bone("Hand." + side, "Forearm." + side, w, w + V((s * 0.02, -0.04, -0.16)))
    x = s * 0.098
    bone("Thigh." + side, "Pelvis", (x, 0, 0.92), (x, -0.021, 0.504))
    bone("Shin." + side, "Thigh." + side, (x, -0.021, 0.504), (x, 0, 0.085))
    bone("Foot." + side, "Shin." + side, (x, 0, 0.085), (x, -0.171, 0.04))
bpy.ops.object.mode_set(mode="OBJECT")
for o in list(S.objects):
    if o.type != "MESH":
        continue
    assert all(v.groups for v in o.data.vertices), o.name
    o.parent = rig
    o.modifiers.new("Skin", "ARMATURE").object = rig
rig.animation_data_create()


def animate(name, n, walk):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    B = rig.pose.bones

    def pose(bname, R):
        b = B[bname]
        r = b.bone.matrix_local.to_3x3()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (r.inverted() @ R @ r).to_quaternion()
        b.keyframe_insert("rotation_quaternion", frame=frame, group=bname)

    for frame in range(1, n + 2):
        t = (frame - 1) / n
        a = t * tau
        height = (-0.033 + 0.029 * sin(a) ** 2) if walk else -0.001 + 0.001 * cos(a)
        lat = 0.018 * sin(a) if walk else 0
        b = B["Pelvis"]
        b.location = (lat, height, 0)
        b.keyframe_insert("location", frame=frame, group="Pelvis")
        pose(
            "Spine",
            rot(0.034 if walk else 0.008 * sin(a), "X")
            @ rot(-0.067 * cos(a) if walk else 0.014 * sin(a), "Z"),
        )
        pose(
            "Chest",
            rot(0.014 * sin(2 * a) if walk else 0.016 * sin(a - 0.6), "X")
            @ rot(-0.028 * sin(a), "Y"),
        )
        pose(
            "Head",
            rot(-0.03 + 0.035 * cos(a) if walk else 0.026 * sin(a + 0.7), "X")
            @ rot(0.05 * cos(a) if walk else 0.091 * sin(a + 0.3), "Z"),
        )
        for side, s in [("L", 1), ("R", -1)]:
            pose(
                "Arm." + side,
                rot((0.285 * s * cos(a) if walk else -0.028 + 0.016 * sin(a)), "X")
                @ rot(0.124 * s, "Y"),
            )
            pose(
                "Forearm." + side,
                rot(-0.085 + (0.078 * s * cos(a) if walk else 0.036 * cos(a)), "X"),
            )
            pose("Hand." + side, rot(0.12 * s, "Z") @ rot(0.045 * sin(a) * s, "X"))
            phase = (t + (0 if s == 1 else 0.5)) % 1
            swing = max(0, (phase - 0.5) * 2)
            dy = dz = tilt = 0
            if walk:
                dy = (
                    -0.218 + 0.872 * phase
                    if phase <= 0.5
                    else 0.218 * (1 - 2 * swing) + 0.084 * sin(tau * swing)
                )
                dz = 0.108 * sin(pi * swing) ** 1.5
                tilt = 0.22 * sin(pi * swing) ** 2 * (1 - swing)
            hip = V((lat + s * 0.098, 0, 0.92 + height))
            ank = V((s * 0.098, dy, 0.085 + dz))
            vec = ank - hip
            d = vec.length
            v = vec.normalized()
            back = V((0, -1, 0))
            pole = (back - v * v.dot(back)).normalized()
            th = data.bones["Thigh." + side]
            sn = data.bones["Shin." + side]
            u = (th.length**2 - sn.length**2 + d * d) / (2 * d)
            assert d < th.length + sn.length + 0.0001, d
            knee = hip + v * u + pole * sqrt(max(0, th.length**2 - u * u))
            q1 = (
                (th.tail_local - th.head_local)
                .rotation_difference(knee - hip)
                .to_matrix()
            )
            q2 = (
                (sn.tail_local - sn.head_local)
                .rotation_difference(ank - knee)
                .to_matrix()
            )
            pose("Thigh." + side, q1)
            pose("Shin." + side, q1.inverted() @ q2)
            pose("Foot." + side, q2.inverted() @ rot(tilt, "X"))
    for fc in act.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    return act


idle = animate("Idle", 72, False)
walk = animate("Walk", 24, True)
rig.animation_data.action = idle
S.frame_start = 1
S.frame_end = 73
S.frame_set(1)
bake("Kael", True)
