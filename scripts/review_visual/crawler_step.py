"""R5. Independent Blender rig study between the two static R4 poses, in metres."""
from pathlib import Path
from hashlib import sha256
import argparse
import csv
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import crawler_sight as r4
from crawler_sight import check, conv, pivot

POSE = "7f97386fbe50b2911481fc70f848e41b490380415b2e135593785dbd215e08a8"
R4_CODE = "bb31d5332f3ec6d7914a2616a5028aa4d90aca86769dc92cfe6092f92ddab6b0"
N = 24
SIDE = (-1, 1)
I = Matrix.Identity(4)
T = Matrix.Translation


def ease(x):
    x = min(1., max(0., x))
    return x*x*x*(10 + x*(-15 + 6*x))


def rotate(a, b, t):
    return a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix().to_4x4()


def map_vector(rotation, origin, tip, new_origin, new_tip):
    actual = rotation.to_3x3() @ (tip - origin)
    adjust = actual.rotation_difference(new_tip - new_origin).to_matrix().to_4x4()
    return T(new_origin) @ adjust @ rotation @ T(-origin)


def solve(a, b, c, start, hint, end):
    # Two rigid links. Pick the point on the elbow circle nearest the reference knee.
    upper, lower = (b-a).length, (c-b).length
    axis = end-start
    dist = axis.length
    check(abs(upper-lower) < dist < upper+lower, f"unreachable leg {dist}")
    axis.normalize()
    proj = (upper**2 - lower**2 + dist**2)/(2*dist)
    pole = hint-start
    pole -= axis*pole.dot(axis)
    check(pole.length > .001, "singular knee")
    return start + axis*proj + pole.normalized()*math.sqrt(upper**2-proj**2)


class Leg:
    def __init__(self, side, index, phase):
        label = f"{side} {index}"
        self.id = label
        self.phase = phase
        # make_catacomb_crawler.py, including the R4 -1 cm ground offset.
        y = -.58 + index*.71
        self.a = Vector((side*.36, y, 1.12))
        self.b = Vector((side*(1-index*.08), y+.30, 1.36-.13*index))
        self.c = Vector((side*(1.34-index*.13), y-.32+index*.12, .10))
        self.upper = ["Humerus "+label, "Overlapping knee lamella "+label]
        self.upper += [f"Joint fibre {label} {k}" for k in range(4)]
        self.lower = ["Ulna "+label]
        self.foot = ["Ankle "+label] + [f"Claw {label} {k}" for k in range(3)]

    def update(self, keys, t, u, height, pose, phase_time):
        a, b, c = self.a, self.b, self.c
        upper, lower, sole = [[k[part[0]] for k in keys] for part in (self.upper, self.lower, self.foot)]
        anchor = pose["Thorax"] @ a
        roll = rotate(*upper, t)
        hint = anchor + roll.to_3x3() @ (b-a)
        if self.id.endswith(" 0"):
            hint += pose["Thorax"].to_3x3() @ Vector((0, -.11 * math.sin(math.pi * phase_time)**2, 0))
        foot = (sole[0]@c).lerp(sole[1]@c, u)
        foot.z += height
        knee = solve(a, b, c, anchor, hint, foot)
        mats = [map_vector(roll, a, b, anchor, knee),
                map_vector(rotate(*lower, t), b, c, knee, foot),
                T(foot) @ rotate(*sole, u) @ T(-c)]
        for names, matrix in zip((self.upper, self.lower, self.foot), mats):
            for name in names:
                pose[name] = matrix
        return max((mats[0] @ b - mats[1] @ b).length, (mats[1] @ c - mats[2] @ c).length)


def swing(frame, phase):
    # Tripods alternate. Lift before moving horizontally and brake before planting.
    p = max(0., min(1., (frame/N)*2-phase))
    return ease((p-.065)/.87), .085 * (4*p*(1-p))**3


def sample(frame, keys, legs, corrected):
    tick = min(frame, 4*N-frame)
    part = int(tick > N)
    local = tick-part*N
    t = ease(local/N)
    start, stop = keys[part:part+2]
    root = rotate(start["Thorax"], stop["Thorax"], t)
    pose = {name: root for name in start}
    if part:
        opening = 8*t + (8*math.sin(math.pi*t)**2 if corrected else 0)
        for name in pose:
            if name.startswith(("Mandible", "Lower tooth")):
                side = -1 if "-1" in name else 1
                pose[name] = root @ pivot(Vector((.26*side, -1.06, .86)), opening*side)
    error = 0.
    for leg in legs:
        u, lift = swing(local, leg.phase) if corrected else (t, 0.)
        error = max(error, leg.update((start, stop), t, u, lift, pose, local/N if corrected else 0.))
    return pose, error, 260 - 120*part*t


def load_inputs(game, model, path):
    for p, expected in [(path, POSE), (model, r4.R1), (Path(r4.__file__), R4_CODE),
                        *((game / name, digest) for name, digest in r4.PINS.items())]:
        check(sha256(p.read_bytes()).hexdigest() == expected, f"input drift: {p.name}")
    scene, meshes, pawn, shell, obstacles, center = r4.setup(game, model)
    frames = json.loads(path.read_text())
    keys = [{o.name: I for o in meshes}] + [{name: Matrix(rows) for name, rows in frames[str(r)].items()}
                                            for r in (260, 140)]
    check(set(keys[0]) == set(keys[1]) == set(keys[2]), "pose names differ")
    rest = {obj.name: T(-center) @ obj.matrix_world for obj in meshes}
    return scene, meshes, pawn, shell, obstacles, center, keys, rest


def limbs():
    return [Leg(side, i, (i+int(side == 1)) % 2) for side in SIDE for i in range(3)]


def apply(meshes, center, rest, pose, pawn, distance):
    for obj in meshes:
        obj.matrix_world = T(center) @ pose[obj.name] @ rest[obj.name]
    pawn.location = conv(1500-distance, 500, 96)
    bpy.context.view_layer.update()
    return conv(1500-distance-350, 545, 156)


def render_views(scene, meshes, pawn, center, keys, rest, folder, corrected=True):
    # Only render distinct poses. The exit retraces the exact benchmark in reverse.
    folder.mkdir()
    r4.setup_render(scene)
    scene.cycles.samples = 10
    camera = scene.camera
    ceiling = [o for o in scene.objects if o.name.startswith("ceiling_")]
    legs = limbs()
    for frame in range(2*N+1):
        pose, _, distance = sample(frame, keys, legs, corrected)
        point = apply(meshes, center, rest, pose, pawn, distance)
        for view in ("camera", "feet"):
            overhead = view == "feet"
            for o in ceiling:
                o.hide_render = overhead
            camera.location = center+Vector((0, 0, 4)) if overhead else point
            camera.rotation_euler = (0, 0, 0) if overhead else (math.pi/2, 0, 0)
            camera.data.type = 'ORTHO' if overhead else 'PERSP'
            camera.data.ortho_scale = 4.04
            scene.render.resolution_x = 360 if overhead else 640
            scene.render.resolution_y = 360
            scene.render.filepath = str(folder / f"{view}-{frame:03d}.png")
            bpy.ops.render.render(write_still=True)


class Intersections:
    """Compare actual triangle contacts across moving groups to static model seams."""
    def __init__(self, meshes, rest, legs, initial):
        self.groups = {name: (i, part) for i, leg in enumerate(legs)
                       for part, names in enumerate((leg.upper, leg.lower, leg.foot)) for name in names}
        self.groups.update({n: ("jaw", "-1" in n) for n in rest if n.startswith(("Mandible", "Lower tooth"))})
        self.geometry = {o.name: ([rest[o.name] @ v.co for v in o.data.vertices],
                                  [tuple(f.vertices) for f in o.data.polygons]) for o in meshes}
        self.seams = self.pairs(initial)

    def pairs(self, pose):
        trees = {n: BVHTree.FromPolygons([pose[n] @ v for v in points], faces)
                 for n, (points, faces) in self.geometry.items()}
        return {(n, k) for n, a in trees.items() for k, b in trees.items()
                if n < k and self.groups.get(n) != self.groups.get(k) and a.overlap(b)}


def support_margin(feet):
    # Signed distance to the nearest supporting line from the projected local root.
    # This is a geometric proxy, not a centre-of-mass simulation.
    points = [ankle.xy for ankle, planted in feet if planted]
    if len(points) < 3:
        return 0.
    hull = [points[i] for i in convex_hull_2d(points)]
    if len(hull) < 3:
        return 0.
    edges = list(zip(hull, hull[1:]+hull[:1]))
    sign = 1 if sum(a.cross(b) for a, b in edges) > 0 else -1
    return round(min(sign*a.cross(b)*100/(a-b).length for a, b in edges), 5)


def trace(corrected, meshes, pawn, shell, obstacles, center, keys, rest, legs, contacts):
    rows, previous, transforms = [], None, {}
    slip = [0.] * len(legs)
    label = "step" if corrected else "direct"
    for i in range(8*N+1):
        frame = i/2
        pose, error, r = sample(frame, keys, legs, corrected)
        camera = apply(meshes, center, rest, pose, pawn, r)
        creature = r4.geometry(meshes)
        actor = r4.geometry([pawn])[0]
        visibility = r4.measure(creature, actor, shell, camera)
        new = sorted(contacts.pairs(pose) - contacts.seams)
        axis = 1500-r
        row = dict(clip=label, frame=frame, range_cm=round(r, 4), **visibility,
                   player_hits=len(creature[0].overlap(actor)), room_hits=len(creature[0].overlap(obstacles)),
                   capsule_cm=r4.margin(creature[0], conv(axis, 500, 42), conv(axis, 500, 150), 42),
                   boom_cm=r4.margin(obstacles, pawn.location, camera, 12),
                   joint_error_cm=round(error*100, 6), new_pairs=" | ".join(f"{n} / {k}" for n, k in new))
        # The stance point is the ankle's projection. Ground height includes all claw vertices.
        feet = []
        for j, leg in enumerate(legs):
            ankle = pose[leg.foot[0]] @ leg.c
            z = 100*min((pose[n] @ v).z for n in leg.foot for v in contacts.geometry[n][0])
            planted = abs(z) <= .1
            if previous and previous[j][1] and planted:
                slip[j] += 100*(previous[j][0]-ankle).xy.length
            feet.append((ankle, planted))
            row[f"z{j}_cm"] = round(z, 6)
            row[f"slip{j}_cm"] = round(slip[j], 6)
        row["hull_cm"] = support_margin(feet)
        previous = feet
        row["support"] = sum(p for _, p in feet)
        row["floor_cm"] = round(min(100*(pose[n] @ v).z for n, (pts, _) in contacts.geometry.items()
                                    for v in pts), 6)
        if frame % N == 0:
            key = keys[int(min(frame, 4*N-frame)/N)]
            drift = max(((pose[n] @ v)-(key[n] @ v)).length*100
                        for n, (pts, _) in contacts.geometry.items() for v in pts)
            row["r4_max_vertex_error_cm"] = round(drift, 6)
        else:
            row["r4_max_vertex_error_cm"] = None
        rows.append(row)
        if corrected and i % 2 == 0 and frame <= 2*N:
            transforms[int(frame)] = {n: [list(vec) for vec in m] for n, m in pose.items()}
        if i % 48 == 0:
            print(label, frame, row["support"], row["full"], flush=True)
    return rows, transforms


def summarize(rows):
    window = [r for r in rows if N <= r["frame"] <= 3*N]
    bad = [r["frame"] for r in window if r["full"] < 500 or r["ratio"] < .4 or r["largest"] < 150]
    slips = [rows[-1][f"slip{j}_cm"] for j in range(6)]
    collisions = {r["frame"]: r["new_pairs"] for r in rows if r["new_pairs"]}
    summary = dict(samples=len(rows), window_samples=len(window), failed_visibility=bad,
                   min_window={k: min(r[k] for r in window) for k in ["full", "ratio", "largest"]},
                   min_clip={k: min(r[k] for r in rows) for k in ["support", "hull_cm", "capsule_cm", "boom_cm", "floor_cm"]},
                   max_clip={k: max(r[k] for r in rows if r[k] is not None)
                             for k in ["joint_error_cm", "r4_max_vertex_error_cm", "player_hits", "room_hits"]},
                   cumulative_slip_cm=slips, new_contacts=collisions)
    low, high = summary["min_clip"], summary["max_clip"]
    summary["pass"] = (not bad and not collisions and max(slips) <= .1 and low["support"] >= 3 and low["hull_cm"] > 0
                       and low["floor_cm"] >= -.1 and low["capsule_cm"] >= 3 and low["boom_cm"] > 0
                       and max(high["player_hits"], high["room_hits"]) == 0
                       and max(high["joint_error_cm"], high["r4_max_vertex_error_cm"]) <= .01)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("game", "model", "poses", "out"):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    parser.add_argument("--render", choices=["direct", "step"])
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    out = args.out
    check(not out.exists() and not any((p/".git").is_file() or (p/".git/HEAD").is_file()
                                       for p in out.parents), "use new non-Git output")
    check(args.game not in out.parents and Path(__file__).resolve().parent not in out.parents,
          "keep outputs outside inputs")
    scene, meshes, pawn, shell, obstacles, center, keys, rest = load_inputs(args.game, args.model, args.poses)
    out.mkdir(parents=True)
    legs = limbs()
    contacts = Intersections(meshes, rest, legs, keys[0])
    report = dict(blender=bpy.app.version_string, game=r4.PINS, glb=r4.R1, poses=POSE, r4=R4_CODE,
                  fps=30, sampling_hz=60, window=[N, 3*N], legs=[leg.id for leg in legs],
                  excluded_rest_pairs=sorted(contacts.seams))
    with (out/"timeline.csv").open("w", newline="") as fp:
        for corrected in (False, True):
            rows, transforms = trace(corrected, meshes, pawn, shell, obstacles, center, keys, rest, legs, contacts)
            if not corrected:
                writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
                writer.writeheader()
            writer.writerows(rows)
            report[rows[0]["clip"]] = summarize(rows)
    for name, data in [("step", report), ("step-deltas", transforms)]:
        (out/(name+".json")).write_text(json.dumps(data, sort_keys=True)+"\n")
    for i, expected in zip(range(0, 8*N+1, 2*N), [(820, 1), (745, 602), (1461, 792), (745, 602), (820, 1)]):
        check((rows[i]["alone"], rows[i]["full"]) == expected, "R4 camera reference drift")
    base = report["direct"]
    check(base["failed_visibility"] and base["new_contacts"] and min(base["cumulative_slip_cm"]) > 1,
          "negative control no longer reproduces all three defects")
    check(report["step"]["pass"], "candidate failed, inspect step.json and timeline.csv")
    if args.render:
        render_views(scene, meshes, pawn, center, keys, rest, out/"frames", args.render == "step")
    print("PASS R5 / Blender only")


if __name__ == "__main__":
    main()
