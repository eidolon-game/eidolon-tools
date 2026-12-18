"""Decode the delivery in order and compare RGB frames to the Cycles input, without editing."""

import json, sys, subprocess, hashlib
import numpy as np
from pathlib import Path
from PIL import Image

D = Path(__file__).resolve().parents[1]
P = D / "proof"
complete = "--all" in sys.argv
proof = json.loads((P / "film.json").read_text())
refsha = {l[66:]: l[:64] for l in (P / "frames.sha256").read_text().splitlines()}
assert len(refsha) == 360
file = P / "Kael_Guild15.mp4"
assert hashlib.sha256(file.read_bytes()).hexdigest() == proof["sha256"]
cmd = [
    "ffmpeg",
    "-hide_banner",
    "-v",
    "error",
    "-xerror",
    "-i",
    str(file),
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-",
]
errors = []
size = 768 * 432 * 3
with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
    for frame in range(360):
        buf = proc.stdout.read(size)
        assert len(buf) == size
        p = (D / "frames" if complete else P) / f"f{frame:04d}.png"
        if not complete and not p.is_file():
            continue
        assert hashlib.sha256(p.read_bytes()).hexdigest() == refsha[p.name]
        orig = np.array(Image.open(p), dtype=np.int16)
        decoded = np.frombuffer(buf, np.uint8).reshape(orig.shape)
        delta = np.abs(decoded - orig)
        errors.append((frame, float(np.mean(delta))))
    assert not proc.stdout.read(1) and proc.wait() == 0
assert len(errors) == (360 if complete else 8)
report = dict(
    compared=len(errors),
    sha256=proof["sha256"],
    mean_abs_rgb_8bit=float(np.mean([e[1] for e in errors])),
    worst_mae_frame=max(errors, key=lambda e: e[1]),
)
print(report)
assert report["worst_mae_frame"][1] < 6
if complete:
    (P / "decode.json").write_text(json.dumps(report, indent=2))
