import os, sys

sys.path.insert(0, os.path.abspath("src"))
from common import *

mortar = mat("Giunto di malta", (63, 61, 55), 0.91)
tile = mat("Ardesia", (70, 75, 73), 0.58)
glow = mat("Alabastro", (200, 223, 236), 0.34, 0, 2.1)
amber = mat("Ocra", (233, 169, 88), 0.48, 0, 1.3)
# local 8 m shell. Two masonry runs meet end to end at y=3.50
box("Sottofondo", (0, 0, -0.116), (8, 8, 0.118), mortar, 0)
for i in range(13):
    a = -4
    for j in range(12):
        if a > 3.98:
            break
        b = min(4, a + U(0.77, 1.28))
        if b > 3.7:
            b = 4
        box(
            "Lastra",
            ((a + b) / 2, -4 + 8 / 13 * (i + 0.5), -0.031),
            ((b - a) - 0.007, 8 / 13 - 0.007, 0.062),
            "Calcare",
            0.008,
            scale=U(0.56, 0.93),
        )
        a = b


# Framed stone windows, cut voussoirs
def wall(a, b, z0, z1, side=False):
    n = round((z1 - z0) / 0.34)
    dz = (z1 - z0) / n

    def span(x, w, z, h, d, y, matl, bv):
        box(
            "Concio",
            (-y if side == 2 else y, x, z) if side else (x, y, z),
            (d, w, h) if side else (w, d, h),
            matl,
            bv,
            scale=U(0.58, 0.92),
        )

    span(
        (a + b) / 2,
        b - a,
        (z0 + z1) / 2,
        z1 - z0,
        0.435,
        -3.775 if side else 3.775,
        mortar,
        0,
    )
    for i in range(n):
        l = a
        while l < b - 0.01:
            r = min(b, l + U(0.45, 0.87))
            if b - r < 0.29:
                r = b
            span(
                (r + l) / 2,
                r - l - 0.012,
                z0 + (i + 0.5) * dz,
                dz - 0.011,
                0.46,
                U(-3.752, -3.731) if side else U(3.731, 3.752),
                "Calcare",
                U(0.009, 0.021),
            )
            l = r


wall(-4, 3.5, 0, 5.1, True)
wall(-4, 3.5, 0, 5.1, 2)
box("Soffitto", (0, 0, 4.87), (7.02, 7.02, 0.16), "Rovere", 0.01, 0)
for i in [-2, -1, 0, 1, 2]:
    box("Corrente", (0, i * 1.64, 4.68), (7.02, 0.135, 0.18), "Rovere", 0.012, 0)
wall(-4, 4, 0, 1.7)
for a, b in [(-4, -2.36), (-1.28, 1.28), (2.36, 4)]:
    wall(a, b, 1.7, 4.42)
wall(-4, 4, 4.42, 5.1)
for s in [-1, 1]:
    x = 1.82 * s
    box("Vetro", (x, 3.75, 3.06), (1.08, 0.023, 2.72), glow, 0.002)
    box("Davanzale", (x, 3.437, 1.675), (1.58, 0.44, 0.113), "Calcare", 0.025)
    for side in (-1, 1):
        for i in range(6):
            box(
                "Spalla",
                (x + 0.624 * side, 3.467, 1.9 + 0.334 * i),
                (0.213, 0.318, 0.327),
                "Calcare",
                0.012,
            )
        for off in (0.37, 0.47):
            box(
                "Fascia",
                (x + side * off, 3.705, 2.76),
                (0.027, 0.032, 2.1),
                "Ferro",
                0.003,
            )
        box("Ambra", (x + side * 0.421, 3.72, 2.75), (0.092, 0.014, 2.13), amber, 0.002)
    for i in range(13):
        a = i * pi / 13 + 0.004
        b = (i + 1) * pi / 13 - 0.004
        vv = [
            (x + r * cos(t), y, 3.736 + r * sin(t))
            for y in (3.275 if i == 6 else 3.32, 3.777)
            for t, r in [(a, 0.52), (a, 0.75), (b, 0.75), (b, 0.52)]
        ]
        o = mesh(
            "Chiave",
            vv,
            [
                (0, 1, 2, 3),
                (7, 6, 5, 4),
                (0, 4, 5, 1),
                (1, 5, 6, 2),
                (2, 6, 7, 3),
                (3, 7, 4, 0),
            ],
            "Calcare",
            smooth=False,
        )
        bevel(o, 0.009)
        proj(o.data)
    for r in (0.35, 0.45, 0.5):
        tube(
            "Arco",
            [
                (x + r * cos(a), 3.675, 3.73 + r * sin(a))
                for a in np.linspace(0, pi, 29)
            ],
            0.014,
            "Ferro",
        )
    for sign in (-1, 1):
        for i in range(-2, 11):
            t = 1.74 + 0.284 * i
            lo = max(-0.365, (1.74 - t) / 1.44)
            hi = min(0.365, (3.73 - t) / 1.44)
            if hi - lo > 0.001:
                tube(
                    "Piombo",
                    [(x + sign * u, 3.68, t + u * 1.44) for u in (lo, hi)],
                    0.008,
                    "Ferro",
                    n=6,
                )
    for z in [1.73, 2.735, 3.73]:
        box("Traversa", (x, 3.649, z), (1.087, 0.06, 0.053), "Ferro", 0.006)
    for i in range(7):
        a = i * pi / 6
        tube(
            "Raggio",
            [(x + r * cos(a), 3.645, 3.73 + r * sin(a)) for r in [0.033, 0.495]],
            0.009,
            "Ferro",
        )
    # stone pilaster with oak roof beam and decorative step
    for xx in [s * 2.88, s * 1.016]:
        for j in range(10):
            box(
                "Pilastro",
                (xx, 3.32, j * 0.44 + 0.23),
                (0.39, 0.424, 0.432),
                "Calcare",
                0.022,
                scale=0.65,
            )
        for z, w, h in [
            (0.11, 0.64, 0.22),
            (0.264, 0.54, 0.088),
            (0.348, 0.462, 0.072),
            (1.67, 0.43, 0.09),
            (3.72, 0.47, 0.12),
            (4.13, 0.53, 0.129),
            (4.32, 0.68, 0.194),
        ]:
            box("Cornice", (xx, 3.32, z), (w, w, h), "Calcare", 0.014)
        box("Capriata", (xx, 0, 4.602), (0.32, 8, 0.354), "Rovere", 0.017, 1)
        box(
            "Puntone",
            (xx, 2.68, 4.03),
            (0.245, 0.24, 1.42),
            "Rovere",
            0.01,
            2,
            rot(0.72, "X"),
        )
box("Cimasa", (0, 3.27, 4.47), (7.1, 0.291, 0.227), "Rovere", 0.012)
for z, w, h in [(0.12, 0.22, 0.24), (0.271, 0.26, 0.066), (1.54, 0.236, 0.127)]:
    box("Zoccolo", (0, 3.422, z), (7.06, w, h), "Rovere", 0.009, 0)
    if z < 1.5:
        for sign in [-1, 1]:
            box("Zoccolo", (sign * 3.42, -0.364, z), (w, 7.23, h), "Rovere", 0.009, 1)


# banner on a pole, with woven borders, physical folds and a brass applique
def banner(x, y, z, w, h):
    tube("Asta", [(x - w * 0.72, y, z), (x + w * 0.72, y, z)], 0.024, "Ottone", n=14)

    def pos(u, v, d=0):
        return (
            x + w * u,
            y
            - 0.041
            + 0.026 * sin(19 * u + v * 1.4)
            + 0.011 * sin(31 * u - 3 * v)
            - 0.034 * sin(v * pi)
            - d,
            z - h * v - (1 - 2 * abs(u)) * 0.27 * v**5,
        )

    def panel(u0, u1, m, d):
        grid(
            "Drappo",
            [
                [pos(u, v, d) for u in np.linspace(u0, u1, 53)]
                for v in np.linspace(1, 0, 35)
            ],
            m,
            False,
            False,
            rep=((u1 - u0) * 3, 6),
        )

    panel(-0.5, 0.5, "Bandiera", 0)
    for s in (-1, 1):
        for u in [0.408, 0.45]:
            panel(s * u - 0.008, s * u + 0.008, thread, 0.003)
        oval("Pomo", (x + s * w * 0.72, y, z), (0.047, 0.048, 0.048), gold)
    for u in np.linspace(-0.46, 0.46, 7):
        tube(
            "Anello",
            [
                (x + w * u, y + 0.036 * cos(a), z + 0.036 * sin(a))
                for a in np.linspace(0, tau, 22)
            ],
            0.008,
            "Ottone",
        )
    for v in (0.92, 0.94):
        tube(
            "Ricamo",
            [pos(u, v, 0.009) for u in np.linspace(-0.45, 0.45, 50)],
            0.006,
            thread,
        )
    emblem(x, y - 0.125, z - h * 0.53, w * 0.302, gold)


thread = mat("Gallone", (202, 158, 87), 0.64)
banner(0, 3.29, 4.17, 1.29, 2.37)
# Archive under the lancets. Mixed book sizes, stamped raised bands and rolls.
for s in [-1, 1]:
    x = s * 1.86
    box("Basamento", (x, 3.096, 0.071), (1.309, 0.507, 0.142), "Rovere", 0.007, 0)
    box("Battuta", (x, 3.096, 0.047), (1.345, 0.531, 0.088), "Rovere", 0.006, 0)
    for z in [0.17, 0.603, 1.04, 1.479]:
        box("Ripiano", (x, 3.098, z), (1.285, 0.49, 0.06), "Rovere", 0.007, 0)
    for a in [-1, 1]:
        box(
            "Libreria",
            (x + a * 0.613, 3.098, 0.829),
            (0.065, 0.484, 1.29),
            "Rovere",
            0.008,
            2,
        )
    for j in range(3):
        z = [0.2, 0.633, 1.07][j]
        l = x - 0.572
        while l < x + 0.45:
            w = U(0.053, 0.108)
            h = U(0.206, 0.347)
            y = U(2.87, 2.941)
            if j == 1 and s == 1 and l > x:
                break
            m = C(["Cuoio", "Bandiera", dark, "Panno"])
            box(
                "Volume",
                (l + w / 2, y + 0.136, z + h / 2),
                (w - 0.004, 0.266, h),
                m,
                0.006,
                2,
            )
            for r in (0.121, 0.759, 0.845):
                box(
                    "Nervo",
                    (l + w / 2, y + 0.002, z + h * r),
                    (w - 0.004, 0.013, 0.009),
                    "Ottone",
                    0.002,
                )
            if rnd.random() > 0.43:
                box(
                    "Etichetta",
                    (l + w / 2, y - 0.002, z + h * 0.54),
                    (w * 0.66, 0.007, 0.055),
                    paper,
                    0.001,
                )
            l += w
for i in range(6):
    x = 2.024 + i % 3 * 0.101
    z = 0.684 + i // 3 * 0.102
    tube("Rotolo", [(x, 2.845, z), (x, 3.208, z)], 0.049, paper, n=19)
    tube("Legaccio", [(x, 2.93, z), (x, 2.952, z)], 0.051, "Cuoio", n=19)
for x in (-2.88, 2.88):
    box("Placca", (x, 3.082, 1.73), (0.197, 0.066, 0.451), "Ferro", 0.01)
    tube(
        "Mensola",
        [(x, 3.08, 1.552), (x, 2.855, 1.552), (x, 2.797, 1.652)],
        0.033,
        "Ferro",
        n=15,
    )
    candle(x, 2.797, 1.65, 0.257)
# side oak noticeboard and lists
box("Bacheca", (-3.41, 1.03, 1.62), (0.117, 2.73, 1.59), "Rovere", 0.019, 1)
for a in (-1, 1):
    box(
        "Cornice",
        (-3.325, 1.03 + 1.32 * a, 1.62),
        (0.084, 0.082, 1.62),
        "Rovere",
        0.009,
        2,
    )
    box(
        "Cornice",
        (-3.325, 1.03, 1.62 + 0.77 * a),
        (0.084, 2.61, 0.086),
        "Rovere",
        0.009,
        1,
    )
for i in range(10):
    y = -0.015 + (i % 5) * 0.51 + U(-0.074, 0.074)
    z = 1.33 + i // 5 * 0.594 + U(-0.062, 0.062)
    a = U(-0.106, 0.106)
    w = U(0.285, 0.415)
    x = -3.3507

    def sheet(u, v):
        return V((x, y, z)) + rot(a, "X") @ V((0, u, v))

    box("Avviso", (x, y, z), (0.0013, w, 0.474), paper, 0, 1, rot(a, "X"))
    # ink on the outward face
    grid(
        "Inchiostro",
        [
            [sheet(u, v) + V((0.0007, 0, 0)) for u in (-w * 0.49, w * 0.49)]
            for v in (-0.232, 0.232)
        ],
        "Registro",
        False,
        False,
        uvfun=lambda k, l: (i % 2 * 0.5 + k * 0.5, l),
    )
    oval("Puntina", sheet(0, 0.204), (0.009, 0.013, 0.013), "Ottone", n=10, k=6)
finish("Gilda")
