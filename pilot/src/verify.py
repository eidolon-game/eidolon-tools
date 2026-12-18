"""Offline gate for the delivered files, with no writes to the project trees."""

from pathlib import Path
import hashlib, json
from PIL import Image

P = Path("proof")
load = lambda name: json.loads((P / name).read_text())
geo = load("geometry.json")
assert set(geo) == {"Kael", "Banco", "Gilda"}
for n, g in geo.items():
    assert (
        hashlib.sha256(Path("export", n + ".glb").read_bytes()).hexdigest()
        == g["sha256"]
    )
    assert g["sha256"] in (P / "independent/CAMPIONARIO.md").read_text()
    for row in g["primitives"]:
        assert all(
            row[k] == 0
            for k in ("collapsed", "flat_uv", "bad_normals", "bad_tangents", "opposed")
        ), row
    issues = load(n + "-khronos.json")["issues"]
    assert issues["numErrors"] == issues["numWarnings"] == 0
    assert sum(1 for r in g["primitives"] if r["tex"]) * 3 == len(g["images"])
    for m, channel in load("materials.json")[n].items():
        assert max(channel[k]["max_delta"] for k in ["BC", "ORM", "N"]) == 0
print("PASS GLB, SHA, geometry, material channels, Khronos")
tests = load("test.json")
for clip, n in [("Idle", 73), ("Walk", 25)]:
    rec = tests["clips"][clip]
    assert (
        len(rec["samples"]) == n
        and max(rec["contact_drift_m"]) < 0.001
        and rec["max_pose_closure"] < 1e-4
    )
assert tests["joints"] == 17
assert not any(
    "CROSS" in line
    for line in (P / "independent/contacts_final.log").read_text().splitlines()
)
clearance = load("clearance.json")
assert all(
    clearance[k]["conservative_min_m"] > 0
    for k in ["Ingresso prova", "Lato prova 1", "Lato prova -1", "Retro prova"]
)
assert geo["Kael"]["sha256"] in (P / "independent/contacts_final.log").read_text()
portable = load("portable.json")
assert len(portable) == 5
for name in portable:
    assert (Path("scene") / (name + ".blend")).is_file()
assert portable["Prova"]["images"] == 63
probes = portable["Prova"]["floor_probes"]
assert len(probes) == 46 and all(v["hit"] and abs(v["z"]) <= 0.008 for v in probes)
motion = load("motion.json")
assert len(motion) == 96 and max(x["hand_pant_hits"] for x in motion) == 0
assert max(abs(x["lowest_mm"]) for x in motion) < 1
for col in range(3):
    p = [r["ankle_R"][col] for r in motion[:25]]
    assert max(p) - min(p) < 0.001
print("PASS reimport, cycles, contacts, floor, film scene")
for v in ["Gioco", "Volto", "Abito", "Gilda", "Arredo", "Banco"]:
    for l in ["Diffusa", "Radente"]:
        a, b = [P / f"{v}-{l}-{s}.png" for s in "AB"]
        assert a.read_bytes() != b.read_bytes()
        for f in [a, b]:
            with Image.open(f) as im:
                assert im.size == (896, 560)
                im.verify()
assert (P / "Confronti.html").read_text().count("data:image/png;base64,") == 33
camera = load("fit_views.json")
for frame in (1, 7, 13):
    for sign in (-1, 1):
        lower, upper = camera[f"{frame}-{sign}"]
        assert min(lower) > 0.025 and max(upper) < 0.975
    with Image.open(P / f"Passo-{frame:02d}.png") as im:
        assert im.size == (848, 408)
        im.verify()
assert (P / "Kael.mp4").is_file() and load("film.json")["streams"][0][
    "nb_frames"
] == "96"
for view in ["Volto", "Gioco", "Abito"]:
    for light in ["Radente", "Diffusa"]:
        f = view + "-" + light + "-B.png"
        assert (P / f).read_bytes() != (P / "r1" / f).read_bytes()
        with Image.open(P / "r1" / f) as im:
            assert im.size == (896, 560)
            im.verify()
fit = load("fit.json")
assert fit["sha256"] == geo["Kael"]["sha256"]
assert geo["Kael"]["sha256"] in (P / "independent/pincheck.log").read_text()
assert len(fit["clips"]["Walk_Kael"]) == 25 and len(fit["clips"]["Idle_Kael"]) == 73
for clip, rows in fit["clips"].items():
    for side in ["L", "R"]:
        assert max(p[side]["hem_max_mm"] for p in rows) < 0.01
        if clip == "Walk_Kael":
            assert max(p[side]["crown_avg_mm"] for p in rows) > 1
assert load("film.json")["streams"][0]["avg_frame_rate"] == "24/1"
print("PASS 12 baseline and 6 revision pairs, fitted leather and 4 s clip")
