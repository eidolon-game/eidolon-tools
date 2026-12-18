"""Conservative fit test for this one group, local grid only, in metres."""
import argparse
from hashlib import sha256
import json
import sys
from math import floor, hypot, isfinite
from pathlib import Path

SOURCE = {"GolaGameMode.cpp":{"ranges":[[70,70],[122,122],[328,333],[343,343],[557,557],[572,572],[830,832],[851,851],[1046,1055],[1102,1105],[2611,2611]],"sha256":"9bb73708463e823a2dfca411c6ca2b8daa6e0d9fd7036f9b09f460a90703dc2d"},
          "GolaCharacter.cpp":{"ranges":[[52,52],[1234,1235]],"sha256":"a40561e6ba22f9b023079ed32f22dc3ba4e4a68c8e6a13b94003019d5f6f8818"},
          "GolaGameMode.h":{"ranges":[[155,155],[350,352]],"sha256":"419cdd69b4ac6515ea76d9f206f42c66470a494921220876f173c4dd47a54cab"}}
TILE = 2.6
RADIUS = .38
PAD = .05


def check(ok, label):
    if not ok:
        raise ValueError(label)


def verify_source(folder):
    for name, pin in SOURCE.items():
        lines = (folder / name).read_text(encoding="utf-8-sig").splitlines()
        data = "\n".join("\n".join(lines[i-1:j]) for i, j in pin["ranges"])
        check(sha256(data.encode()).hexdigest() == pin["sha256"], "changed source " + name)


def footprint(boxes):
    cells = set()
    for lo, hi in boxes:
        for i in range(floor((lo[0]-PAD)/TILE+.5), floor((hi[0]+PAD)/TILE+.5)+1):
            for j in range(floor((lo[1]-PAD)/TILE+.5), floor((hi[1]+PAD)/TILE+.5)+1):
                cells.add((i, j))
    return cells


def evaluate(boxes, site):
    # Origin at B. A flat survey in the local orientation, already corrected for import.
    check(site["basis"] == "local-track+Y-Zup-m" and site["flat_z0"] is True, "basis or datum")
    height = site["clear_above_m"]
    check(isfinite(height) and height > 0, "missing measured headroom")
    free = {tuple(c) for c in site["free_cells"]}
    blocked = {tuple(c) for c in site["reserved_cells"]}
    check(all(len(c) == 2 and all(type(i) is int for i in c) for c in free | blocked), "grid")
    need = footprint(boxes)
    missing = sorted(need - (free - blocked))
    # Axis-aligned exit leaf, facing +Y. 260 x 18 x 320 cm. Offset 130 - 30 cm.
    # Check only these proxy volumes. Reserve entire cells of doors and approach too.
    leaf_hits = []
    for i, j in site["exit_cells_plus_y"]:
        check(type(i) is int and type(j) is int, "exit location")
        x, y = i*TILE, j*TILE + TILE*.5 - .30
        if any(lo[0] <= x+1.30 and hi[0] >= x-1.30 and lo[1] <= y+.09 and
               hi[1] >= y-.09 and lo[2] <= 3.20 and hi[2] >= 0 for lo, hi in boxes):
            leaf_hits.append([i, j])
        if (i, j) in need and (i, j) not in missing:
            missing.append((i, j))
    room = height - max(hi[2] for lo, hi in boxes)
    return dict(eligible_for_visual_review=not (missing or leaf_hits) and room >= PAD,
                insufficient_cells=missing, exit_aabb_hits=leaf_hits, margin_z_m=room)


def regression(report):
    a, b = report["A"], report["B"]
    boxes = b["bounds_m"]
    check(len(boxes) == len(report["local_bounds_m"]) == len(b["offsets_m"]) == 3,
          "three modules")
    for box in boxes + report["local_bounds_m"]:
        check(len(box) == 2 and all(len(pt) == 3 for pt in box)
              and all(isfinite(l) and isfinite(h) and l < h for l, h in zip(*box)), "bounds")
    check(all(len(t) == 3 for t in b["offsets_m"]), "translations")
    check(set(a["post_caps_m"]) == set(b["post_caps_m"]) ==
          {"Standing hewn post 1", "Standing hewn post -1"}, "post count")
    check(abs(a["signed_gap_m"]+1.4) < 1e-5 and
          abs(b["signed_gap_m"]-.006) < 1e-5 and a["steel_pair_triangle_hits"] > 0 and
          b["rail_pair_triangle_hits"] == 0, "joint")
    for local, world, offset in zip(report["local_bounds_m"], boxes, b["offsets_m"]):
        check(all(abs(l+o-w) < 1e-6 for ll, ww in zip(local, world)
                  for l, w, o in zip(ll, ww, offset)), "scale or pivot")
    # No silent rotation or relocation of the template used by the site filter.
    offsets = [(0., -4.006, 0.), (0., 0., 0.), (0., 2.6, -.027336)]
    check(all(abs(x-y) < 1e-6 for v, w in zip(b["offsets_m"], offsets)
              for x, y in zip(v, w)), "offset drift")
    check(abs(boxes[0][0][1]+4.006) < 1e-5 and abs(boxes[1][0][1]) < 1e-5 and
          abs(boxes[2][1][2]-4.67317152) < 1e-5, "anchor drift")
    check(all(0 < lo < hi for lo, hi in a["post_caps_m"].values()) and
          all(-.018 < lo < hi < 0 for lo, hi in b["post_caps_m"].values()), "support")
    # Distance between any two tile centres cannot be 4 m. Beyond +-2 cells
    # along either axis, the distance is already >= 7.8 m.
    closest = min((abs(TILE*hypot(i, j)-4), i, j) for i in range(3) for j in range(3))
    free = [(i, j) for i in range(-2, 3) for j in range(-2, 3)]
    baseline = dict(basis="local-track+Y-Zup-m", flat_z0=True, free_cells=free,
                    reserved_cells=[], clear_above_m=5., exit_cells_plus_y=[])
    trials = {
        "sufficient": {}, "single_tile": dict(free_cells=[(0, 0)]),
        "closed_cube": dict(clear_above_m=3.7), "reserved": dict(reserved_cells=[(0, 0)]),
        "post_wall": dict(reserved_cells=[(-2, 1)]),
        "exit": dict(exit_cells_plus_y=[(0, 1)]),
        "offset_exit": dict(exit_cells_plus_y=[(3, 0)]),
    }
    results = {k: evaluate(boxes, {**baseline, **v}) for k, v in trials.items()}
    for k, row in results.items():
        check(row["eligible_for_visual_review"] == (k in {"sufficient", "offset_exit"}), k)
    check(results["exit"]["exit_aabb_hits"] == [[0, 1]], "door")
    return dict(grid_nearest_error_m_ij=closest, one_step_gap_m=TILE-4,
                two_step_gap_m=2*TILE-4, exit_nominal_half_width_minus_radius_m=1.3-RADIUS,
                footprint=sorted(footprint(boxes)), trials=results, example=baseline)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("fit", type=Path)
    p.add_argument("--gola-source", type=Path)
    p.add_argument("--site", type=Path)
    args = p.parse_args()
    data = json.loads(args.fit.read_text())
    output = regression(data)
    if args.gola_source:
        verify_source(args.gola_source)
        output["checked_source_excerpts"] = sorted(SOURCE)
    if args.site:
        output = evaluate(data["B"]["bounds_m"], json.loads(args.site.read_text()))
    print(json.dumps(output, indent=2))
    if args.site and not output["eligible_for_visual_review"]:
        sys.exit(2)
