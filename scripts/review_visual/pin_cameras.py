"""Re-use R16 image settings and orbit. Only the detail camera follows the pin pair."""
from pathlib import Path
import json
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import iron_cameras as lab

args = sys.argv[sys.argv.index("--")+1:]
a, b, out = [Path(s).resolve() for s in args[:3]]
if out.exists() or any((d/".git/HEAD").exists() or (d/".git").is_file() for d in out.parents):
    raise ValueError("choose a new external output")
lab.VIEWS["detail"] = ((3.62, -.88, 3.80), (4.165, -.155, 3.83), 47)
# The detail is on the opposite post from R16. Mirror both rigs for both versions.
for mode, lamps in lab.LIGHTS.items():
    lab.LIGHTS[mode] = [((-p[0], *p[1:]), (-aim[0], *aim[1:]), power, size, tint)
                        for p, aim, power, size, tint in lamps]
out.mkdir(parents=True)
shots = [("D", b)] if "--distance" in args else [("A", a), ("B", b)]
for label, src in shots:
    lab.photograph(src, label, out, "--quick" in args)
(out/"cameras.json").write_text(json.dumps(dict(views=lab.VIEWS, lights=lab.LIGHTS), indent=2)+"\n")
