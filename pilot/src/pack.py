"""Portable viewport and second open. Run with native Blender after the renders."""

import bpy, sys, json
from mathutils import Vector
from pathlib import Path

P = Path.cwd()
report = (
    json.loads((P / "proof/portable.json").read_text())
    if "film_only" in sys.argv
    else {}
)
for name in ["Banco", "Gilda", "Kael", "Prova", "Movimento"]:
    if "film_only" in sys.argv and name != "Movimento":
        continue
    path = P / "scene" / (name + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True)
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    s.frame_set(1)
    for o in s.objects:
        if o.type == "ARMATURE":
            o.hide_render = True
            o.show_in_front = False
    if s.camera:
        s.cycles.use_denoising = False
        s.cycles.samples = 32 if name == "Prova" else 8
        s.render.use_persistent_data = False
        s.render.filepath = "//prova.png" if name == "Prova" else "//frames/Kael_"
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGB"
        s.render.resolution_percentage = 100
        for x in list(s.timeline_markers):
            s.timeline_markers.remove(x)
        for label, f in (
            [("Idle", 1), ("Chiusura", 73)]
            if name == "Prova"
            else [
                ("Idle", 1),
                ("Raccordo", 13),
                ("Walk 1", 25),
                ("Walk 2", 49),
                ("Walk 3", 73),
            ]
        ):
            s.timeline_markers.new(label, frame=f)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type != "VIEW_3D":
                continue
            v = a.spaces.active
            v.overlay.show_overlays = False
            v.shading.type = "SOLID"
            v.shading.color_type = "TEXTURE"
            v.shading.light = "STUDIO"
            v.shading.show_cavity = True
            v.shading.cavity_type = "WORLD"
            v.shading.show_specular_highlight = True
            r = v.region_3d
            if s.camera:
                r.view_perspective = "CAMERA"
                r.view_camera_zoom = 5
            else:
                r.view_location = (
                    0,
                    0,
                    {"Gilda": 1.71, "Kael": 0.89, "Banco": 0.69}[name],
                )
                r.view_distance = {"Gilda": 9, "Kael": 3.44, "Banco": 3.99}[name]
                r.view_rotation = Vector((-0.38, 1, -0.28)).to_track_quat("-Z", "Y")
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        pp = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not pp:
            continue
        bc = pp.inputs["Base Color"]
        if not bc.links:
            m.diffuse_color = bc.default_value
        else:
            n = bc.links[0].from_node
            if n.type == "TEX_IMAGE":
                m.node_tree.nodes.active = n
    for img in bpy.data.images:
        if img.packed_file and img.source == "FILE":
            fname = img.name.split(".")[0] + ".png"
            assert (P / "maps" / fname).exists()
            img.filepath_raw = "//../maps/" + fname
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    s = bpy.context.scene
    imgs = [im for im in bpy.data.images if im.source == "FILE"]
    for i in imgs:
        assert (
            i.packed_file
            and i.size[0] > 0
            and Path(bpy.path.abspath(i.filepath)).is_file()
        ), (name, i.name)
        assert i.colorspace_settings.name == (
            "sRGB" if "_BC" in i.name else "Non-Color"
        ), (name, i.name)
    ob = [o for o in s.objects if o.type == "MESH"]
    report[name] = dict(
        meshes=len(ob),
        images=len(imgs),
        fps=s.render.fps,
        actions={a.name: list(a.frame_range) for a in bpy.data.actions},
    )
    if name in ["Prova", "Movimento"]:
        assert s.camera is not None
        components = {}
        for k in ("Kael", "Gilda", "Banco"):
            with (P / "export" / (k + ".glb")).open("rb") as file:
                file.seek(12)
                length = int.from_bytes(file.read(4), "little")
                file.seek(20)
                nodes = json.loads(file.read(length))["nodes"]
            required = {v["name"] for v in nodes if "mesh" in v}
            assert required <= {o.name for o in ob}, required - {o.name for o in ob}
            components[k] = len(required)
            assert components[k] == report[k]["meshes"]
        top = next(o for o in ob if o.name.startswith("Banco | Piano"))
        report[name]["desk_y_m"] = top.matrix_world.translation.y
        assert (
            abs(top.matrix_world.translation.y - (1.33 if name == "Prova" else 2.0))
            < 1e-5
        )
        report[name]["components"] = components
        rig = next(o for o in s.objects if o.type == "ARMATURE")
        assert len(rig.data.bones) == 17
        dep = bpy.context.evaluated_depsgraph_get()
        for f in [1, 19, 25, 37, 48, 72, 96] if name == "Movimento" else [1, 37, 73]:
            s.frame_set(f)
            report[name]["f" + str(f)] = {
                "rig_origin": list(rig.location),
                "head": list(rig.matrix_world @ rig.pose.bones["Head"].head),
            }
        if name == "Movimento":
            assert abs(rig.location.y - (0.95 - 71 * 0.872 / 24)) < 1e-4
        else:
            assert any("Walk" in a.name for a in bpy.data.actions)
            tests = []
            for ix in [-1.77, 1.77, 2.52, -2.52, 0]:
                for iy in range(10):
                    x, y = ix, -2.79 + 0.41 * iy
                    if ix == 0 and -0.42 < y < 0.95:
                        continue
                    hit, q, n, i, o, T = s.ray_cast(
                        dep, (x, y, 1.95), (0, 0, -1), distance=2.3
                    )
                    tests.append(
                        dict(
                            x=x, y=y, hit=o.name if o else None, z=q.z if hit else None
                        )
                    )
            report[name]["floor_probes"] = tests
            print(
                "PAVIMENTO",
                len(tests),
                [i for i in tests if i["z"] == None or abs(i["z"]) > 0.008],
                flush=True,
            )
(P / "proof/portable.json").write_text(json.dumps(report, indent=2))
