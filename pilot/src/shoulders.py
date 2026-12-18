"""Cut pattern in metres shared between Blender and the pigment generator."""

import numpy as np
from math import pi


def creases(a, v, side):
    # Three tapered radiating furrows at the point where the arm bends the leather.
    f = side * np.sin(a)
    outward = np.exp(-(((f - 0.52) / 0.51) ** 2))
    shift = 0.018 * side * np.cos(a * 4.0 + 0.3) + 0.014 * np.cos(a * 8.0)
    amp = v * 0
    for i, (origin, spread) in enumerate(((0.30, 0.025), (0.43, 0.020), (0.54, 0.014))):
        k = (
            origin
            + shift
            + (0.11 + i * 0.068) * f
            + 0.026 * side * np.cos(a * 3 + 2 * i)
        )
        t = (v - k) / (spread * (0.94 + 0.23 * np.cos(a * 5 + i)))
        amp = amp + (0.88 - 0.14 * i) * outward * (
            np.exp(-t * t) - 0.53 * np.exp(-(((t + 1.6) / 1.31) ** 2))
        )
    return amp


def edge(a, side):
    return (
        0.008 * np.cos(2 * a)
        - 0.010 * side * np.sin(a)
        + 0.0027 * np.sin(a * 3 + 0.4 * side)
    )


def pressure(a, v, side):
    d = 0
    for b in [0.52, 1.72, 2.7]:
        d = d + np.exp(
            -((2 * np.sin((a - side * b) * 0.5) / 0.106) ** 2)
            - ((v - 0.218) / 0.074) ** 2
        )
    return d


def maps():
    from PIL import Image, ImageDraw
    import surfaces as m

    m.rng = np.random.default_rng(907)
    m.grid(2048, 1024)
    a = m.x * 2 * pi
    side = np.where(m.y > 0.5, 1.0, -1.0).astype("f")
    v = np.clip(((m.y % 0.5) - 0.02) / 0.46, 0.0, 1.0)
    crease = creases(a, v, side)
    press = pressure(a, v, side)
    rough = m.noise(10, 9)
    dye = m.noise(45, 28)
    grain = m.noise(280, 95)
    fibers = m.fine()
    pores = np.maximum(grain + 0.7 * fibers - 0.94, 0)
    # Patches of worn finish on rolled edges and on the point of the shoulder.
    rolled = np.exp(-(((v - 0.063) / 0.028) ** 2))
    chafe = np.exp(-(((v - 0.145) / 0.031) ** 2))
    outer = np.clip(np.sin(a) * side, 0, 1) ** 4
    wear = (
        0.54 * rolled
        + 0.19 * chafe
        + 0.44 * outer * np.exp(-(((v - 0.75) / 0.22) ** 2))
    ) * (1 + 0.35 * rough + 0.32 * dye + 0.23 * grain)
    # Scratches occur in groups and wander independently on each hide.
    scuffs = Image.new("L", (2048, 1024))
    draw = ImageDraw.Draw(scuffs)
    for i in range(67):
        u = m.rng.uniform(40, 2008)
        row = m.rng.uniform(58, 482) + 512 * (i % 2)
        dx = m.rng.uniform(4, 47)
        dy = m.rng.uniform(-21, 21)
        for j in range(m.rng.integers(1, 6)):
            x = u + m.rng.uniform(-7, 7)
            y = row + m.rng.uniform(-9, 9)
            f = m.rng.uniform(0.25, 1.1)
            draw.line(
                (
                    x,
                    y,
                    x + 0.35 * dx * f,
                    y + 0.35 * dy * f + m.rng.uniform(-2, 2),
                    x + dx * f,
                    y + dy * f,
                ),
                fill=int(m.rng.integers(30, 182)),
                width=1,
            )
    cuts = np.array(scuffs, "f") / 255
    v0 = 5.2 * rough + 5.6 * dye + 6.7 * grain + 4.6 * fibers - 6.2 * pores
    crack = np.exp(-np.abs(m.noise(152, 72) + 0.49 * grain) * 6)
    c = m.color(
        [97, 51, 30], v0 - 9 * crack - 16 * crease - 25 * press + 37 * wear + 58 * cuts
    )
    r = (
        0.608
        + 0.05 * grain
        + 0.025 * fibers
        + 0.04 * dye
        + 0.135 * crease
        + 0.12 * press
        - 0.145 * wear
        + 0.17 * cuts
    )
    h = (
        0.09 * fibers
        + 0.16 * grain
        - 0.14 * pores
        - 0.34 * crack
        - 0.43 * cuts
        - 0.72 * crease
    )
    m.save("Spalle", c, r, h)


if __name__ == "__main__":
    maps()
