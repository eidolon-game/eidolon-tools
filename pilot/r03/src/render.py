"""One Cycles render per frame. OIDN enabled only with the supporting Blender binary."""

import bpy, os
from pathlib import Path

D = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(
    filepath=str(
        D
        / "scene"
        / ("Fit.blend" if os.getenv("FIT03") == "1" else "Gilda_Guild15.blend")
    ),
    load_ui=False,
)
s = bpy.context.scene
s.cycles.samples = int(os.getenv("SPP", 2))
s.cycles.use_denoising = os.getenv("OIDN") == "1"
s.render.threads_mode = "FIXED"
s.render.threads = 4
s.render.use_persistent_data = True
s.cycles.max_bounces = 2
folder = Path(
    os.getenv("FRAMES", D / ("fit_frames" if os.getenv("FIT03") == "1" else "frames"))
)
folder.mkdir(exist_ok=True, parents=True)
frames = (
    list(map(int, os.getenv("ONLY", "").split(",")))
    if os.getenv("ONLY")
    else range(360)
)
for f in frames:
    file = folder / f"f{f:04d}.png"
    if file.exists() and os.getenv("CONTINUE") == "1":
        continue
    s.frame_set(f)
    s.render.filepath = str(file)
    bpy.ops.render.render(write_still=True)
