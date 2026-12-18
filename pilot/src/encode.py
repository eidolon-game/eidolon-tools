"""Write the short proof from all frames of the 24 fps scene, at real playback speed."""

from pathlib import Path
import subprocess, os, json, tempfile

P = Path.cwd()
frames = Path(os.environ.get("FRAMES", P / "frames"))
with tempfile.TemporaryDirectory(dir=frames) as d:
    for k, i in enumerate(range(1, 97)):
        image = (frames / f"Kael_{i:04d}.png").resolve(strict=True)
        (Path(d) / f"{k:04d}.png").symlink_to(image)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "24",
            "-i",
            d + "/%04d.png",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-an",
            "proof/Kael.mp4",
        ],
        check=True,
    )
p = subprocess.check_output(
    [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v",
        "-show_entries",
        "stream=codec_name,width,height,avg_frame_rate,duration,nb_frames",
        "-of",
        "json",
        "proof/Kael.mp4",
    ]
)
stream = json.loads(p)["streams"][0]
assert int(stream["nb_frames"]) == 96 and float(stream["duration"]) == 4
subprocess.run(
    ["ffmpeg", "-v", "error", "-xerror", "-i", "proof/Kael.mp4", "-f", "null", "-"],
    check=True,
)
Path("proof/film.json").write_bytes(p)
