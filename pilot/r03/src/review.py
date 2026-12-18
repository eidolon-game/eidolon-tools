"""Portable player. All motion values come from the reimport or the stated path."""

from pathlib import Path
import base64, json, sys

D = Path(__file__).resolve().parents[1]
P = D / "proof"
samples = json.loads((P / "samples.json").read_text())
targets = json.loads((P / "targets.json").read_text())
rows = []
for s, t in zip(samples[0:720:2], targets[0:720:2], strict=True):
    side = 0 if all(s["stance"]) else 1 if s["stance"][0] else -1
    rows.append(
        [
            *map(int, s["stance"]),
            *[
                round(s[j][k], 3)
                for k in ("floor_mm", "knee_deg", "shoulder_deg")
                for j in ("L", "R")
            ],
            round(t["travel_m"], 4),
            round(t["turn_deg"], 3),
            round(side * s.get("lateral_mm", 0), 3),
            *[round(v, 5) for v in t["root"][:2]],
        ]
    )
assert len(rows) == 360
payload = base64.b64encode((P / "Kael_Guild15.mp4").read_bytes()).decode()
html = (
    (D / "src/review.html")
    .read_text()
    .replace("%%MEDIA%%", payload)
    .replace("%%ROWS%%", json.dumps(rows, separators=(",", ":")))
)
files = {
    name: (P / (name + ".png"))
    for f in [138, 168]
    for name in [
        f"Gambe-{f}",
        f"Gambe-{f}-Fit",
        f"Spalle-{f}",
        f"f{f:04d}",
        f"Gioco-{f}-Fit",
    ]
}
pictures = {
    k: "data:image/png;base64," + base64.b64encode(v.read_bytes()).decode()
    for k, v in files.items()
}
html = html.replace("%%PICTURES%%", json.dumps(pictures))
target = P / "Revisione.html"
if "--check" in sys.argv:
    assert html == target.read_text()
else:
    target.write_text(html)
