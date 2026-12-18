"""Generate original PBR maps. All sizes for the counter are in metres."""

import numpy as np, json
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter
from PIL import Image, ImageDraw
from pathlib import Path

rng = np.random.default_rng(413)
P = Path("maps")
P.mkdir(exist_ok=True)


def grid(w, h=None):
    global x, y, H, W
    W, H = w, h or w
    y, x = np.mgrid[:H, :W].astype("f")
    x = (x + 0.5) / W
    y = 1 - (y + 0.5) / H


def noise(n, m=None):
    a = rng.standard_normal((m or n, n), dtype="f")
    return map_coordinates(a, [y * a.shape[0], x * n], mode="grid-wrap", order=3)


def fine():
    return rng.standard_normal(x.shape, dtype="f")


def color(base, t):
    return np.array(base, dtype="f")[None, None, :] + t[:, :, None]


def save(name, c, r, h, m=0):
    dy, dx = np.gradient(h)
    normal = np.stack([-dx, dy, np.ones_like(dx)], 2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    for suffix, d in [
        ("BC", c),
        ("ORM", np.stack([np.ones_like(x), x * 0 + r, x * 0 + m], 2) * 255),
        ("N", 127.5 + 127.5 * normal),
    ]:
        Image.fromarray(np.clip(d + 0.5, 0, 255).astype("uint8")).save(
            P / f"{name}_{suffix}.png", compress_level=2
        )


def skin():
    grid(2048)
    d = json.load(open("input/study.json"))
    xyz = np.zeros((H, W, 3), "f")
    for key in ("head", "l", "r"):
        pts, fs, uv = d[key]
        pts = np.array(pts) * 1000
        for f, u in zip(fs, uv):
            q = np.array(u) * [W, -H] + [-0.5, H - 0.5]
            for i in range(1, len(f) - 1):
                a, b, c = q[[0, i, i + 1]]
                ab = b - a
                ac = c - a
                det = ab[0] * ac[1] - ac[0] * ab[1]
                if abs(det) < 0.00001:
                    continue
                u0, v0 = np.floor(np.min([a, b, c], 0)).astype(int)
                u1, v1 = np.ceil(np.max([a, b, c], 0)).astype(int)
                j, k = np.mgrid[v0 : v1 + 1, u0 : u1 + 1]
                xx = k - a[0]
                yy = j - a[1]
                s = (xx * ac[1] - yy * ac[0]) / det
                t = (yy * ab[0] - xx * ab[1]) / det
                inside = (s >= 0) & (t >= 0) & (s + t <= 1)
                s = s[inside, None]
                t = t[inside, None]
                xyz[j[inside], k[inside]] = (
                    pts[f[0]] * (1 - s - t) + pts[f[i]] * s + pts[f[i + 1]] * t
                )
    idx = distance_transform_edt(
        xyz[:, :, 2] == 0, return_distances=False, return_indices=True
    )
    X, Y, Z = xyz[tuple(idx)].transpose(2, 0, 1)
    a = abs(X)

    def g(u, v, s, t):
        return np.exp(-(((a - u) / s) ** 2) - ((Z - v) / t) ** 2) * (Y < -90)

    def blend(b, t):
        w = np.clip(t, 0, 1)[:, :, None]
        c[:] = c * (1 - w) + w * np.array(b)

    f = noise(300)
    p = fine()
    c = color([191, 138, 108], 4 * noise(53) + 2 * f + 3 * p)
    c[:, :, 0] += noise(109) * 4
    blend([165, 112, 92], 0.42 * g(28, 1580, 44, 32))
    blend(
        [205, 106, 88],
        0.53 * g(46, 1632, 23, 17)
        + 0.52 * g(0, 1619, 17, 13)
        + 0.6 * (a > 70) * (a < 94) * (Z > 1580) * (Z < 1670),
    )
    blend([104, 57, 51], 0.52 * g(32, 1658, 21, 13) + 0.27 * g(32, 1648, 14, 9))
    blend([126, 60, 55], 0.65 * g(31, 1658, 16, 6))
    blend([56, 29, 25], 0.85 * g(9, 1613, 4, 2.4))
    blend([102, 60, 40], 0.55 * g(32, 1675 + 4 * np.sin((a - 18) / 13), 21, 5))
    lip = np.exp(-((a / 24) ** 4) - ((Z - 1588) / np.maximum(2, 9 - a * 0.2)) ** 4) * (
        Y < -141
    )
    blend([165, 77, 69], lip * 0.89)
    blend([89, 42, 37], 0.62 * g(0, 1587, 24, 1.7))
    blend(
        [109, 66, 50],
        0.5
        * np.clip((f - 1.6) * 2, 0, 1)
        * (g(36, 1634, 34, 11) + g(12, 1630, 15, 12)),
    )
    blend([105, 69, 55], 0.67 * g(48, 1611, 1.2, 1.3) * (X > 0))
    # Rosacea, fine follicles, nasolabial and orbital folds on the original UVs.
    chin = g(14, 1576, 38, 23) + 0.6 * g(11, 1599, 20, 7)
    blend(
        [96, 86, 71], (0.085 + 0.32 * np.clip(1.7 * p - 2.1, 0, 1)) * chin * (1 - lip)
    )
    blend([125, 68, 56], 0.2 * g(22 + 0.54 * (1607 - Z), 1604, 2.4, 11))
    blend([115, 54, 49], 0.24 * g(31, 1648 + 0.017 * (a - 31) ** 2, 14, 1.65))
    blend([91, 38, 34], 0.38 * g(32, 1665 - 0.033 * (a - 32) ** 2, 12, 1))
    blend([92, 53, 43], 0.16 * g(0, 1576, 16, 2.6))
    c += ((f * 1.55 + 1.4 * p) * (1.1 - 0.6 * lip))[:, :, None]
    save(
        "Oliva",
        c,
        0.51 + 0.029 * p + 0.027 * f - 0.16 * lip - 0.1 * g(0, 1633, 13, 31),
        p * 0.101 + 0.091 * f + 0.04 * noise(690),
    )


def wood(top=False):
    grid(3072, 1024) if top else grid(1536, 1024)
    X = (x - 0.5) * 2.4
    Y = (y - 0.5) * 0.8
    row = np.floor(y * 4)
    n = noise(5, 16)
    w = noise(22, 95)
    bend = Y + 0.006 * n + 0.0018 * w
    if top:
        bend += 0.124 * row
    knot = x * 0
    for i in range(13):
        dx = X - rng.uniform(-1.25, 1.25)
        dy = Y - rng.uniform(-0.4, 0.4)
        d = (dx / 0.13) ** 2 + (dy / 0.042) ** 2
        bend += 0.065 * dy / (d + 0.07)
        knot += np.exp(-d * 16)
    phase = bend * 744 + 1.6 * np.sin(bend * 93) + 0.45 * noise(46, 120)
    ring = np.sin(phase) + 0.35 * np.cos(phase * 2)
    fiber = noise(80, 670)
    f = fine()
    cuts = Image.new("L", (W, H))
    dr = ImageDraw.Draw(cuts)
    for i in range(1600):
        a, b = rng.uniform(0, W), rng.uniform(0, H)
        dr.line(
            (a, b, a + rng.uniform(-55, 55), b + rng.normal(0, 6)),
            fill=int(rng.uniform(20, 230)),
            width=1,
        )
    cut = np.array(cuts) / 255.0
    use = x * 0
    if top:
        for a, b, dx, dy in [
            (-0.59, -0.34, 0.14, 0.12),
            (0.025, -0.35, 0.17, 0.13),
            (0.44, -0.384, 0.11, 0.08),
            (-0.32, -0.02, 0.37, 0.22),
        ]:
            use += np.exp(-(((X - a) / dx) ** 2) - ((Y - b) / dy) ** 2)
        use = np.clip(
            (use + 0.36 * np.exp(-(((Y + 0.4) / 0.018) ** 2)))
            * (1 + 0.1 * w + 0.07 * fiber),
            0,
            1,
        )
        print("contact", float(use.max()))
    value = 8 * n + 6 * ring + 8 * fiber + 5 * w + 4 * f - 48 * knot + 24 * cut
    c = color([111, 65, 35], value) + use[:, :, None] * [52, 48, 33]
    r = 0.535 - 0.285 * use + 0.03 * f + 0.03 * w
    save(
        "Piano" if top else "Rovere",
        c,
        r,
        (0.12 * ring + 0.15 * fiber + 0.055 * f - 0.6 * cut) * (1 - 0.5 * use),
    )


def page():
    grid(1024, 768)
    im = Image.new("L", (W, H))
    draw = ImageDraw.Draw(im)
    for j in range(2):
        for i in range(19):
            v = 96 + 31 * i
            a = 50 + j * 509
            draw.line((a, v + 9, a + 407, v + 9), fill=49, width=1)
            if (j == 1 and i > 11) or rng.random() < 0.12:
                continue
            for b, l in [
                (a, 35),
                (a + 65, rng.integers(108, 210)),
                (a + 319, rng.integers(35, 81)),
            ]:
                for k in range(0, l, 5):
                    z = b + k
                    draw.line(
                        (
                            z,
                            v,
                            z + 4,
                            v - rng.integers(4, 17),
                            z + 2,
                            v + rng.integers(0, 3),
                            z + 7,
                            v - 4,
                        ),
                        fill=int(rng.integers(90, 240)),
                        width=2,
                    )
        for t in (a - 6, a + 50, a + 307, a + 409):
            draw.line((t, 55, t, 698), fill=87, width=2)
        draw.line((a - 6, 64, a + 409, 64), fill=155, width=4)
    ink = np.array(im, dtype="f") / 255
    save(
        "Registro",
        color([215, 188, 144], noise(12) * 8 + fine() * 5 - ink * 145),
        0.75 - ink * 0.12,
        fine() * 0.07 - ink * 0.1,
    )


def other():
    for name, base, r, m in [
        ("Lino", [195, 169, 129], 0.78, 0),
        ("Panno", [55, 58, 60], 0.84, 0),
        ("Cuoio", [102, 52, 30], 0.53, 0),
        ("Calcare", [131, 130, 120], 0.75, 0),
        ("Ottone", [180, 122, 53], 0.38, 1),
        ("Ferro", [80, 82, 80], 0.49, 1),
        ("Bandiera", [29, 69, 79], 0.76, 0),
    ]:
        grid(1024 if name in ("Calcare", "Cuoio") else 512)
        a = noise(6)
        b = noise(22)
        c = noise(97)
        d = fine()
        v = 7 * a + 4 * b + 4 * c + 4 * d
        h = 0.12 * c + 0.07 * d
        if name in ("Panno", "Lino", "Bandiera"):
            u = x * 2 * np.pi * 87 + 0.35 * b
            w = y * 2 * np.pi * 87 + 0.27 * noise(24)
            weave = np.cos(2 * u) + np.cos(2 * w) + 1.2 * np.sin(u) * np.sin(w)
            v += 9 * weave + 4 * noise(205, 7)
            h += 0.24 * weave
        if name == "Cuoio":
            crack = np.exp(-np.abs(noise(121) + 0.35 * c) * 6)
            v += -13 * crack + 3 * noise(8, 195)
            h += -0.22 * crack + 0.08 * d
        if name == "Calcare":
            holes = np.maximum(0, noise(182) + 0.5 * b - 1.3)
            v += -30 * holes + 6 * noise(5, 58) + 4 * noise(184)
            h += -0.85 * holes + 0.25 * c + 0.87 * b + 0.1 * d
        col = color(base, v)
        if m:
            oxide = np.clip((a + b * 0.6 + c * 0.36 - 1.05) * 1.5, 0, 1)
            m = 1 - 0.91 * oxide
            col = col * (1 - oxide[:, :, None]) + oxide[:, :, None] * (
                [43, 90, 78] if name == "Ottone" else [94, 56, 35]
            )
            r = r + 0.22 * oxide
        save(name, col, r + 0.042 * c + 0.04 * b + 0.02 * d, h, m)


def eyes():
    # Project in millimetres onto a curved corneal surface. No baked specular highlight.
    grid(1024)
    u, v = (x - 0.5) * 34, (y - 0.5) * 34
    theta = np.arctan2(v, u)
    r = np.hypot(u, v)

    def mask(t):
        return np.clip(0.5 + t, 0, 1)

    vein = noise(64)
    sclera = color(
        [163, 149, 140],
        5 * noise(13) + 2 * vein + 4 * fine() - 4 * np.maximum(r - 7, 0),
    )
    sclera[:, :, 0] += np.maximum(r - 6, 0) * 2
    sclera[:, :, 1:] -= np.clip((-1.5 - vein) * 12, 0, 16)[:, :, None]
    pigment = 0
    for i in [31, 58, 98, 133, 172, 221, 314]:
        pigment += np.sin(
            i * theta + 0.2 * i + 1.6 * np.sin((i + 2) * theta + 0.9 * r) + 0.49 * r
        )
    iris = color([75, 96, 93], 7.2 * pigment + 7 * noise(114) + 6 * noise(17))

    def ink(target, rgb, weight):
        w = np.clip(weight, 0, 1)[:, :, None]
        target[:] = target * (1 - w) + np.asarray(rgb) * w

    ink(iris, [125, 97, 57], 0.57 * mask((3.78 + 0.22 * pigment - r) * 3))
    ink(iris, [35, 42, 37], 0.93 * mask((r + 0.045 * pigment - 5.31) * 2.1))
    ink(iris, [10, 7, 5], mask((2.96 - r) * 8))
    ink(sclera, iris, mask((6.01 - r) * 2.4))
    save("Cornea", sclera, 0.105 + 0.055 * mask(r - 6), noise(68) * 0.003)


if __name__ == "__main__":
    skin()
    wood(True)
    wood()
    other()
    page()
    eyes()
