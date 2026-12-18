"""Offline byte comparison of the independent viewer against its loose media."""

from pathlib import Path
import base64, json, re

P = Path("proof")
html = (P / "Confronti.html").read_text(encoding="utf-8")
images = json.loads(re.search(r",images=(\{[^\n]+\});", html).group(1))
assert len(images) == 33
for key, data in images.items():
    if key.startswith("walk"):
        src = P / f"Passo-{int(key[4:]):02d}.png"
    elif key.endswith("-R"):
        src = P / "r1" / (key[:-1] + "B.png")
    else:
        src = P / (key + ".png")
    assert data.startswith("data:image/png;base64,")
    assert base64.b64decode(data.split(",", 1)[1], validate=True) == src.read_bytes(), (
        src
    )
video = re.search('src="data:video/mp4;base64,([^"]+)"', html).group(1)
assert base64.b64decode(video, validate=True) == (P / "Kael.mp4").read_bytes()
print(
    "PASS gallery media: 33 embedded PNGs and MP4 match standalone files byte for byte"
)
