"""Read-only delivery check after extraction, run with Blender from the package root."""

from pathlib import Path
import bpy, json
from mathutils import Vector

base = Path.cwd()
report = json.loads((base / "proof/portable.json").read_text())
for name, expected in report.items():
    path = base / "scene" / (name + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    s = bpy.context.scene
    images = [i for i in bpy.data.images if i.source == "FILE"]
    assert s.render.fps == 24
    assert len(images) == expected["images"]
    for i in images:
        assert i.packed_file and min(i.size) > 0 and i.filepath.startswith("//../maps/")
        ref = Path(bpy.path.abspath(i.filepath)).resolve()
        assert ref.parent == base / "maps" and ref.is_file()
        assert i.colorspace_settings.name == (
            "sRGB" if "_BC" in i.name else "Non-Color"
        )
    assert len([o for o in s.objects if o.type == "MESH"]) == expected["meshes"]
    assert {a.name: list(a.frame_range) for a in bpy.data.actions} == expected[
        "actions"
    ]
    if name in ("Prova", "Movimento"):
        rig = next(o for o in s.objects if o.type == "ARMATURE")
        assert len(rig.data.bones) == 17
        assert s.camera and s.frame_start == 1
        assert s.frame_end == (73 if name == "Prova" else 96)
        assert (
            abs(
                bpy.data.objects["Banco | Piano"].matrix_world.translation.y
                - expected["desk_y_m"]
            )
            < 1e-5
        )
        for key, row in expected.items():
            if key.startswith("f") and key[1:].isdigit():
                s.frame_set(int(key[1:]))
                assert (Vector(row["rig_origin"]) - rig.location).length < 1e-5
                q = rig.matrix_world @ rig.pose.bones["Head"].head
                assert (q - Vector(row["head"])).length < 1e-5
        if name == "Prova":
            for clip, span in [("Idle_Kael", 72), ("Walk_Kael", 24)]:
                rig.animation_data.action = bpy.data.actions[clip]
                pt = []
                for frame in [1, 1 + span // 4, 1 + span]:
                    s.frame_set(frame)
                    skin = bpy.data.objects["Kael | Oliva"]
                    mesh = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
                    pt.append(mesh.data.vertices[0].co.copy())
                assert (pt[0] - pt[1]).length > 1e-5 and (pt[0] - pt[2]).length < 1e-5
    print(
        "REOPENED",
        name,
        expected["meshes"],
        "meshes",
        len(images),
        "packed maps",
        flush=True,
    )
