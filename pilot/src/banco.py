import os, sys

sys.path.insert(0, os.path.abspath("src"))
from common import *

# Oak carcass, three recessed fields and stopped mouldings
for z, w, d, h in [
    (0.042, 2.34, 0.742, 0.084),
    (0.109, 2.31, 0.72, 0.052),
    (0.146, 2.28, 0.717, 0.024),
    (0.864, 2.28, 0.72, 0.075),
    (0.922, 2.34, 0.74, 0.048),
    (0.956, 2.36, 0.77, 0.024),
]:
    box("Traverse", (0, 0, z), (w, d, h), "Rovere", 0.008, 0)
box("Cassa", (0, 0, 0.494), (2.238, 0.652, 0.71), "Rovere", 0.006)
for s in [-1, 1]:
    for j in [-1, 1]:
        x = s * 1.104
        y = j * 0.317
        box("Piede", (x, y, 0.496), (0.114, 0.112, 0.985), "Rovere", 0.008)
        box("Scarpa", (x, y, 0.061), (0.13, 0.135, 0.122), "Ferro", 0.006)
        box("Staffa", (x, j * 0.375, 0.507), (0.068, 0.012, 0.839), "Ferro", 0.004)
        for z in [0.18, 0.29, 0.68, 0.84]:
            oval("Chiodo", (x, j * 0.381, z), (0.011, 0.005, 0.011), gold, n=14, k=7)
    for y in [-0.185, 0, 0.185]:
        box("Fianco", (1.124 * s, y, 0.492), (0.038, 0.177, 0.674), "Rovere", 0.005, 2)
    for x in [-0.359, 0.359]:
        box(
            "Montante", (x, 0.342 * s, 0.496), (0.087, 0.055, 0.698), "Rovere", 0.007, 2
        )
    for x in [-0.714, 0, 0.714]:
        for i in range(4):
            box(
                "Doghe",
                (x + (i - 1.5) * 0.16, s * 0.326, 0.492),
                (0.159, 0.033, 0.676),
                "Rovere",
                0.005,
                2,
                scale=0.85,
            )
        for a in [-1, 1]:
            for w, d, y in [(0.038, 0.028, 0.35), (0.012, 0.012, 0.362)]:
                shift = 0.0 if w > 0.02 else -0.027
                box(
                    "Modanatura",
                    (x + (0.292 + shift) * a, y * s, 0.492),
                    (w, d, 0.654 + shift * 2),
                    "Rovere",
                    0.005,
                    2,
                )
                box(
                    "Modanatura",
                    (x, y * s, 0.492 + (0.307 + shift) * a),
                    (0.549 + shift * 2, d, w),
                    "Rovere",
                    0.005,
                    0,
                )
        for a in (-1, 1):
            box(
                "Intarsio",
                (x + a * 0.245, s * 0.345, 0.492),
                (0.004, 0.005, 0.515),
                "Ottone",
                0.0006,
            )
            box(
                "Intarsio",
                (x, s * 0.345, 0.492 + a * 0.258),
                (0.494, 0.005, 0.004),
                "Ottone",
                0.0006,
            )
        if x:
            for j in range(4):
                a = j * pi / 2
                box(
                    "Losanga",
                    (
                        x + 0.092 * cos(a + pi / 4),
                        s * 0.348,
                        0.492 + 0.092 * sin(a + pi / 4),
                    ),
                    (0.018, 0.014, 0.184),
                    "Rovere",
                    0.003,
                    2,
                    rot(-pi / 4 - a, "Y"),
                )
            oval("Bottone", (x, s * 0.35, 0.49), (0.026, 0.012, 0.026), "Ottone")
for j in range(4):
    box(
        "Piano " + str(j),
        (0, -0.3 + 0.2 * j, 1.008),
        (2.4, 0.198, 0.084),
        "Piano",
        0.006,
        0,
    )
for x in [-1.135, 1.135]:
    for y in [-0.357, 0.357]:
        box("Angolare", (x, y, 1.05), (0.14, 0.096, 0.008), "Ottone", 0.002)
        box(
            "Angolare",
            (x, 0.402 * (1 if y > 0 else -1), 1.01),
            (0.14, 0.008, 0.087),
            "Ottone",
            0.002,
        )
        for i in [-1, 1]:
            oval(
                "Chiodo",
                (x + i * 0.047, y, 1.055),
                (0.006, 0.006, 0.003),
                gold,
                n=12,
                k=6,
            )
box("Targa", (0, -0.35, 0.49), (0.396, 0.022, 0.43), "Ferro", 0.006)
emblem(0, -0.372, 0.49, 0.161)
for s in (-1, 1):
    for j in [-1, 1]:
        oval(
            "Perno", (s * 0.168, -0.361, 0.49 + j * 0.186), (0.012, 0.006, 0.012), gold
        )


# Bound ledger, lifted pages with unique columns of ink
def book(x, y, z):
    return V((-0.33, -0.073, 1.05)) + rot(0.122) @ V((x, y, z))


for s in [-1, 1]:
    for j in range(7):
        w = 0.248 - j * 0.0014
        pos = book(s * (w + 0.006) / 2, 0, 0.0035 + j * 0.004)
        box(
            "Registro",
            pos,
            (w - 0.006, 0.354 - 0.002 * j, 0.007 if not j else 0.004),
            "Cuoio" if not j else paper,
            0.001,
            0,
            rot(0.122),
        )
    rows = []
    for t in np.linspace(-1, 1, 16):
        rows.append(
            [
                book(
                    s * (0.003 + 0.233 * u),
                    0.167 * t,
                    0.03065 + 0.012 * sin(pi * u**0.56) + 0.00044 * sin(t * 4 + u * 5),
                )
                for u in np.linspace(0, 1, 31)
            ]
        )
    grid(
        "Folio",
        rows,
        "Registro",
        False,
        False,
        uvfun=lambda i, j: (0.5 + s * 0.5 * i / 30, j / 15),
        rev=s < 0,
    )
tube("Dorso", [book(0, a, 0.012) for a in [-0.18, 0.18]], 0.011, "Cuoio", n=20)
tube(
    "Segnalibro",
    [book(0, -0.11, 0.033), book(0.002, -0.176, 0.031), book(-0.004, -0.218, 0.004)],
    0.004,
    wax,
)
# Glass, wax, quill
loft(
    "Calamaio",
    [
        (1.05 + h, 0.28, 0.065, r, r)
        for h, r in [
            (0, 0.037),
            (0.008, 0.045),
            (0.053, 0.046),
            (0.069, 0.025),
            (0.086, 0.024),
            (0.088, 0.032),
            (0.095, 0.032),
            (0.096, 0.018),
            (0.081, 0.018),
        ]
    ],
    ink,
    n=16,
)
for z in [1.06, 1.135]:
    tube(
        "Bordatura",
        [
            (
                0.28 + 0.044 * cos(a) if z < 1.1 else 0.28 + 0.027 * cos(a),
                0.065 + (0.044 if z < 1.1 else 0.027) * sin(a),
                z,
            )
            for a in np.linspace(0, tau, 49)
        ],
        0.003,
        gold,
    )
column(0.492, -0.055, 1.05, 0.031, 0.083, "Ottone")
oval("Manico", (0.492, -0.055, 1.144), (0.022, 0.022, 0.025), "Rovere")
tube("Ceralacca", [(0.267, -0.141, 1.061), (0.394, -0.106, 1.061)], 0.011, wax, n=10)


def feather(t):
    return V((0.28 + 0.126 * t + 0.046 * t * t, 0.065 + 0.058 * t, 1.133 + 0.215 * t))


tube(
    "Penna",
    [feather(t) for t in np.linspace(0, 1, 15)],
    [0.0023 - 0.002 * t for t in np.linspace(0, 1, 15)],
    cream,
)
for s in (-1, 1):
    for t in np.linspace(0.25, 0.95, 68):
        w = U(0.8, 1.05) * 0.029 * sin(pi * (t - 0.242) / 0.724) ** 0.66
        tube(
            "Barba",
            [
                feather(t),
                feather(t + 0.035) + V((w * s, -0.005, -w * s * 0.67)),
                feather(t + 0.066) + V((w * s * 1.13, -0.003, -w * s * 0.75)),
            ],
            [0.0014, 0.00145, 0.0004],
            cream,
            n=4,
        )
candle(0.94, 0.175, 1.05, 0.138)
finish("Banco")
