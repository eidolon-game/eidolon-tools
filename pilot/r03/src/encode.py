"""Encode exactly once at 24 fps. Check timing, frame count and end-to-end decoding."""

from pathlib import Path
import json, sys, hashlib, subprocess
from fractions import Fraction
from PIL import Image

D = Path(__file__).resolve().parents[1]
proof = D / "proof"
folder = D / "frames"
movie = proof / "Kael_Guild15.mp4"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


check = "--check" in sys.argv
if not check:
    paths = [folder / f"f{f:04d}.png" for f in range(360)]
    for p in paths:
        with Image.open(p) as im:
            assert im.mode == "RGB" and im.size == (768, 432)
            im.verify()
    (proof / "frames.sha256").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in paths)
    )
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-framerate",
            "24",
            "-start_number",
            "0",
            "-i",
            str(folder / "f%04d.png"),
            "-frames:v",
            "360",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "15",
            "-g",
            "24",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(movie),
        ],
        check=True,
    )
    for frame in [0, 64, 96, 138, 168, 235, 291, 336]:
        (proof / paths[frame].name).write_bytes(paths[frame].read_bytes())
meta = json.loads(
    subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_entries",
            "stream=codec_name,width,height,avg_frame_rate,pix_fmt,duration,nb_read_frames:frame=best_effort_timestamp_time",
            "-of",
            "json",
            str(movie),
        ]
    )
)
(s,) = meta["streams"]
assert s["codec_name"] == "h264" and s["pix_fmt"] == "yuv420p"
assert (s["width"], s["height"]) == (768, 432)
assert Fraction(s["avg_frame_rate"]) == 24 and int(s["nb_read_frames"]) == 360
assert float(s["duration"]) == 15 and len(meta["frames"]) == 360
assert (
    max(
        abs(float(a["best_effort_timestamp_time"]) - i / 24)
        for i, a in enumerate(meta["frames"])
    )
    < 0.000001
)
subprocess.run(
    ["ffmpeg", "-v", "error", "-xerror", "-i", str(movie), "-f", "null", "-"],
    check=True,
)
report = {
    "stream": s,
    "sha256": sha(movie),
    "scene": sha(D / "scene/Gilda_Guild15.blend"),
    "export": sha(D / "export/Kael_Guild15.glb"),
    "timestamps": 360,
    "camera_cut_count": 0,
}
print(report)
if check:
    assert report == json.loads((proof / "film.json").read_text())
else:
    (proof / "film.json").write_text(json.dumps(report, indent=2))
