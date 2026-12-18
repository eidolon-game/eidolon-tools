"""Read-only fit study. Check shot proposals against the pinned Game source in cm."""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import re
import runpy

PINS = {
    "scripts/create_valdris_prologue.py": "bd6682cfb6b1a96359b6e9ea34b91ec2ad95b15089d2087d4ebbb5d1cdf311f2",
    "Source/Eidolon/EidolonCharacter.cpp": "eaefe6d34e1bd7f8d42e5e33bca43dfa7e2808a2ecf20deaa4f834c979dead06",
    "Source/Eidolon/World/EidolonValdrisPrologueGameMode.cpp": "0f395087d3c83c921af4e9eb45d40c8330c16ec2919ce62a4ef757161de348c0",
    "Source/Eidolon/Quest/EidolonFirstDescentInteraction.cpp": "8eca1c6edd20839d27ad87a94a1f66f029064a6e1cda222cb99c3cdf4ac0fea9",
}
# Audit 87af608 section 5. H3 and H4 deliberately frame the actor.
SHOTS = {
    "H1": ((-370, 70, 153), (15, 0, 123), 35),
    "H2": ((-244, -82, 88), (15, 0, 78), 50),
    "H5": ((-212, 35, 142), (135, -30, 139), 50),
}
NEW_OFFSETS = {"H1": 265, "H2": -180, "H5": 125}
HALF_WIDTH, HEIGHT, JAMB = 60, 220, 30  # proposed clear opening and remaining masonry


def point(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def gap(a, b, pawn, radius, half):
    """Minimum signed distance of finite camera-target segment to a vertical capsule."""
    low, high = radius, 2 * half - radius
    # Closest projected XY approach plus closest point to each cap, clamped to segment.
    def t_near(p):
        v = [y - x for x, y in zip(a, b)]
        return max(0, min(1, sum((x - y) * d for x, y, d in zip(p, a, v)) /
                          sum(d*d for d in v[:len(p)])))

    def separation(t):
        ray = point(a, b, t)
        return math.dist(ray, (*pawn, min(high, max(low, ray[2])))) - radius

    return min(separation(t_near(p)) for p in (pawn, (*pawn, low), (*pawn, high)))


def study(game, revised):
    for name, expected in PINS.items():
        if sha256((game / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"source drift, review required: {name}")
    scene = runpy.run_path(str(game / "scripts/create_valdris_prologue.py"))
    scene["validate"]()
    cpp = game / "Source/Eidolon"
    character = (cpp / "EidolonCharacter.cpp").read_text()
    radius, half = map(float, re.search(r"InitCapsuleSize\((\d+)\.f, (\d+)\.f\)", character).groups())
    mode = (cpp / "World/EidolonValdrisPrologueGameMode.cpp").read_text()
    reach = float(re.search(r"double InteractionRange = ([\d.]+)", mode)[1])
    marker = scene["ANCHORS"]["veyr_reveal_door"]
    (x, y, _), (w, d, _) = scene["VOLUMES"]["house"]
    facade, edge = y + d/2, x + w/2
    # Baseline is the original proposed frame at the anchor. Revised frame sits on the facade.
    origin = (edge - HALF_WIDTH - JAMB, facade) if revised else marker[:2]

    def world(p):
        return (origin[0] + p[1], origin[1] - p[0], p[2])

    stop = -100 if revised else -85
    marks = [(stop + dx, dy) for dx, dy in itertools.product(range(-10, 11), range(-15, 16))]
    required = max(math.dist(world((*p, half)), marker) for p in marks)
    side = min(edge - origin[0], origin[0] - (x - w/2)) - HALF_WIDTH
    solid_gap = min(world((*p, half))[1] - radius - facade for p in marks)
    opening_gap = min(HALF_WIDTH - abs(p[1]) - radius for p in marks)
    checks = dict(on_facade=origin[1] == facade, jamb=side >= JAMB, approach=solid_gap > 0,
                  capsule=opening_gap > 0, range=required <= reach)
    shots = {}
    for key, (camera, target, lens) in SHOTS.items():
        a = (camera[0], NEW_OFFSETS[key], camera[2]) if revised else camera
        through = point(a, target, -a[0] / (target[0] - a[0]))
        clearance = min(gap(a, target, p, radius, half) for p in marks)
        checks[key] = clearance > 0 and abs(through[1]) < HALF_WIDTH and 0 < through[2] < HEIGHT
        shots[key] = dict(camera_cm=world(a), target_cm=world(target), lens_mm=lens,
                          central_ray_margin_cm=round(gap(a, target, (stop, 0), radius, half), 2),
                          worst_ray_margin_cm=round(clearance, 2), aperture_yz_cm=through[1:])
    return dict(origin_cm=(*origin, 0), marker_cm=marker, offset_from_wall_cm=origin[1]-facade,
                jamb_remaining_cm=side, mark_cm=world((stop, 0, 0)), worst_range_cm=round(required, 2),
                max_range_cm=reach, solid_margin_cm=solid_gap, lateral_margin_cm=opening_gap,
                samples=len(marks), shots=shots, checks=checks, passed=all(checks.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("--original", action="store_true", help="test the 87af608 shot hypothesis")
    args = parser.parse_args()
    result = study(args.game, not args.original)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
