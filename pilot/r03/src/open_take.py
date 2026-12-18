from pathlib import Path
import bpy, json
from mathutils import Vector as V


D = Path(__file__).resolve().parents[1]


def read(path):
    s = bpy.context.scene
    old = set(s.objects)
    bpy.ops.import_scene.gltf(
        filepath=str(path), bone_heuristic="BLENDER", import_pack_images=True
    )
    return [o for o in s.objects if o not in old and o.name != "Icosphere"]


def take(fit=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 24
    s.unit_settings.system = "METRIC"
    hero = read(D / "export" / ("Kael_Guild15_Fit.glb" if fit else "Kael_Guild15.glb"))
    rig = next(o for o in hero if o.type == "ARMATURE")
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True
    acts = {a.name.split("_")[0]: a for a in bpy.data.actions}
    print("CLIPS", [(a.name, list(a.frame_range)) for a in acts.values()], flush=True)
    assert len(acts) == 8
    rig.animation_data.action = acts["Guild15"]
    for act in acts.values():
        act.use_fake_user = True
    s.frame_start = 0
    s.frame_end = 359
    s.frame_set(0)
    return s, rig, acts, hero


if __name__ == "__main__":
    s, rig, acts, hero = take()
    t = json.loads((D / "proof/targets.json").read_text())
    for f in [1, 49, 59, 61, 73, 80, 113, 144, 177, 200, 291, 299, 360]:
        s.frame_set(f)
        pose = rig.pose.bones
        print(
            f,
            "Foot L",
            list(pose["Foot.L"].head),
            "err mm",
            1000 * (pose["Foot.L"].head - V(t[2 * f]["ankles"][0])).length,
            "pelvis",
            1000 * (pose["Pelvis"].head - V(t[2 * f]["pelvis"])).length,
        )
