from lib import *

gold = mat("Bronzo lucidato", (202, 151, 82), 0.32, 0.93)
dark = mat("Ebano", (45, 27, 19), 0.54)
ink = mat("Inchiostro", (22, 32, 31), 0.21, 0.19)
wax = mat("Ceralacca", (131, 26, 17), 0.47)
paper = mat("Taglio carta", (176, 140, 96), 0.78)
cream = mat("Cera", (213, 176, 115), 0.48)


def emblem(x, y, z, r, m="Ottone"):
    # Motif of a civic shield and open register. No narrative inscription.
    def line(points, w, d):
        tube(
            "Egida",
            [(x + u * r, y - d * r, z + v * r) for u, v in points],
            r * w,
            m,
            n=9,
        )

    for s in (-1, 1):
        line(
            [(0, 1), (0.85 * s, 0.69), (0.78 * s, -0.22), (0.54 * s, -0.62), (0, -1)],
            0.067,
            0,
        )
        line(
            [(0, 0.19), (0.5 * s, 0.42), (0.46 * s, -0.12), (0.04 * s, -0.4)],
            0.044,
            0.035,
        )
        line([(0, 0.37), (0.45 * s, 0.61)], 0.034, 0.04)
        oval(
            "Perno",
            (x + 0.8 * s * r, y - 0.035 * r, z + 0.6 * r),
            (0.067 * r,) * 3,
            gold,
            n=12,
            k=6,
        )
    line([(0, 0.53), (0, -0.62)], 0.052, 0.06)


def column(x, y, z, r, h, m):
    loft(
        "Tornitura",
        [
            (z + h * a, x, y, r * b, r * b)
            for a, b in [
                (0, 1),
                (0.06, 1),
                (0.11, 0.76),
                (0.16, 0.76),
                (0.24, 0.43),
                (0.36, 0.31),
                (0.78, 0.28),
                (0.84, 0.59),
                (0.92, 0.42),
                (0.95, 0.94),
                (1, 0.94),
            ]
        ],
        m,
        n=28,
    )


def candle(x, y, z, h, holder=True):
    if holder:
        column(x, y, z, 0.082, 0.198, "Ottone")
        z += 0.198
    loft(
        "Candela",
        [
            (z + a * h, x, y, r, r)
            for a, r in [(0, 0.032), (0.92, 0.033), (1, 0.031), (0.96, 0.018)]
        ],
        cream,
        n=24,
    )
    for i in range(7):
        a = U(0, tau)
        b = U(0.3, 0.94)
        tube(
            "Colata",
            [
                (x + 0.031 * cos(a), y + 0.031 * sin(a), z + h * t)
                for t in (b, (1 + b) * 0.5, 0.97)
            ],
            [0.005, 0.003, 0.006],
            cream,
        )
    tube("Stoppino", [(x, y, z + h * 0.97), (x + 0.003, y, z + h + 0.016)], 0.002, dark)
    loft(
        "Fiamma",
        [
            (z + h + a, x + dx, y, r, r)
            for a, dx, r in [
                (0.008, 0, 0.005),
                (0.024, 0.002, 0.013),
                (0.039, 0.004, 0.009),
                (0.072, 0.011, 0.0007),
            ]
        ],
        mat("Fiamma", (255, 148, 52), 0.4, 0, 9),
        n=14,
    )


def finish(name):
    bpy.context.view_layer.update()
    mats = list(bpy.data.materials)
    for m in mats:
        obs = [o for o in S.objects if o.type == "MESH" and o.data.materials[0] == m]
        if obs:
            join(obs, name + " | " + m.name)
    bake(name)
