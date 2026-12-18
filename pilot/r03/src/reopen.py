"""Read-only roundtrip smoke test after extracting a private copy."""

from pathlib import Path
import bpy, hashlib, json
from mathutils import Vector

D = Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


t = json.loads((D / "proof/targets.json").read_text())
for path, key in [("Gilda_Guild15.blend", "scene"), ("Fit.blend", "scene_fit")]:
    p = D / "scene" / path
    expected = json.loads((D / "proof" / (key + ".json")).read_text())
    bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False)
    s = bpy.context.scene
    images = [i for i in bpy.data.images if i.source == "FILE"]
    assert len(images) == expected["images"] == 63
    for i in images:
        assert i.filepath.startswith("//../../maps/")
        assert (
            i.packed_file
            and min(i.size) > 0
            and Path(bpy.path.abspath(i.filepath)).is_file()
        )
        assert i.colorspace_settings.name == (
            "sRGB" if "_BC" in i.name else "Non-Color"
        )
    (r,) = [o for o in s.objects if o.type == "ARMATURE"]
    assert len(r.data.bones) == 17 and r.animation_data.action.name == "Guild15_Kael"
    assert all(tr.mute for tr in r.animation_data.nla_tracks)
    assert (
        len([o for o in s.objects if o.type == "MESH" and o.find_armature() == r]) == 17
    )
    assert (s.frame_start, s.frame_end, s.render.fps) == (0, 359, 24)
    assert {
        a.name: list(a.frame_range)
        for a in bpy.data.actions
        if a.name.endswith("_Kael")
    } == expected["clips"]
    assert {a.name: a.frame for a in s.timeline_markers} == expected["markers"]
    for f in [0, 48, 57, 79, 115, 138, 168, 188, 235, 282, 291, 297, 312, 359, 360]:
        s.frame_set(f)
        for j, k in enumerate(["Foot.L", "Foot.R"]):
            assert (
                r.pose.bones[k].head - Vector(t[2 * f]["ankles"][j])
            ).length < 0.00001
        origin = r.matrix_world @ Vector(t[2 * f]["root"])
        assert (
            s.camera.location - origin - Vector((0.45, -3.50, 1.56))
        ).length < 0.00001
    print("PASS", path, sha(p), len(images), "packed images", flush=True)
