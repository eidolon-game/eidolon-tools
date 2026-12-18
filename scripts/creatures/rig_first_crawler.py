"""Blender 4.3.2. Create a non-destructive, planted attack take for the tutorial."""
from hashlib import sha256
import json
from math import radians
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector, Quaternion
sys.path.insert(0, str(Path(__file__).resolve().parent))
from refine_catacomb_armor import import_glb, reset

MASTER = Path(__file__).resolve().parents[2]/"previews/art-fidelity/crawler/CatacombCrawler.glb"
SCALE = .34
HIT = 34
LAST = 109


def joint(name):
    words = name.split()
    if name.startswith(("Mandible", "Lower tooth")):
        return "jaw_"+words[2]
    if name.startswith(("Skull", "Eye", "Cranial", "Upper tooth", "Cleaved cranial",
                        "Exposed throat", "Lower throat")):
        return "head"
    if words[0] in ("Humerus","Ulna","Ankle","Claw"):
        group = {"Humerus":"upper","Ulna":"shin","Ankle":"foot","Claw":"foot"}[words[0]]
        return "_".join((group, *words[1:3]))
    if name.startswith("Overlapping knee"):
        return "shin_"+"_".join(words[3:5])
    if name.startswith("Joint fibre"):
        return "shin_"+"_".join(words[2:4])
    return "root"


def create():
    reset()
    parts = import_glb(MASTER)
    low = min((p.matrix_world @ v.co).z for p in parts.values() for v in p.data.vertices)
    def local(xyz):
        return (Vector(xyz)-Vector((0,0,low)))*SCALE

    bpy.ops.object.select_all(action="DESELECT")
    for name,obj in parts.items():
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        transform = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world.identity()
        for v in obj.data.vertices:
            v.co = local(transform @ v.co)
        obj.vertex_groups.new(name=joint(name)).add(list(range(len(obj.data.vertices))),1.0,"REPLACE")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts["Thorax"]
    bpy.ops.object.join()
    skin = bpy.context.object
    skin.name = "Crawler"
    skin.data.name = "Crawler"
    bpy.ops.object.select_all(action="DESELECT")
    arm = bpy.data.armatures.new("CrawlerRig")
    rig = bpy.data.objects.new("CrawlerRig",arm)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name,a,b,parent):
        item = arm.edit_bones.new(name)
        item.head, item.tail = local(a),local(b)
        if parent:
            item.parent = arm.edit_bones[parent]

    bone("root",(0,0,low),(0,.2,low),None)
    bone("head",(0,-.57,.95),(0,-1.22,1.04),"root")
    for s in (-1,1):
        bone(f"jaw_{s}",(s*.26,-1.06,.87),(s*.45,-1.48,.62),"head")
        for i in range(3):
            tag = f"{s}_{i}"
            y = -.58 + i*.71
            knee = (s*(1.-i*.08), y+.30, 1.37-.13*i)
            ankle = (s*(1.34-i*.13), y-.32+i*.12,.11)
            bone("upper_"+tag, (s*.36,y,1.13), knee, "root")
            bone("shin_"+tag, knee, ankle, "upper_"+tag)
            bone("foot_"+tag, ankle, (ankle[0],ankle[1]-.24,.025), "shin_"+tag)
    bpy.ops.object.mode_set(mode="OBJECT")
    assert {g.name for g in skin.vertex_groups} == {b.name for b in arm.bones}
    skin.parent = rig
    skin.modifiers.new("Skin","ARMATURE").object = rig
    scene = bpy.context.scene
    scene.render.fps = 60
    scene.frame_start,scene.frame_end = 1,LAST
    # Absolute bone-space rotations around the head base and both jaw hinges.
    # Shoulder and foot chains stay planted throughout the stationary wind-up.
    for frame,pitch,spread in [(1,0,0),(11,-4,7),(24,-21,27),(29,-21,30),
                               (HIT,8,-4),(37,8,-4),(49,-4,6),(70,0,0),(LAST,0,0)]:
        for name,axis,degrees in (("head",(1,0,0),pitch),("jaw_1",(0,0,1),spread),("jaw_-1",(0,0,1),-spread)):
            pose = rig.pose.bones[name]
            local_axis = pose.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
            pose.rotation_mode = "QUATERNION"
            pose.rotation_quaternion = Quaternion(local_axis,radians(degrees))
            pose.keyframe_insert(data_path="rotation_quaternion",frame=frame)
    rig.animation_data.action.name = "CrawlerStrike"
    scene.frame_set(1)
    skin.select_set(True)
    return rig


def sample(rig, anchors, offset=0):
    tracks = []
    for frame in range(1,LAST+1):
        bpy.context.scene.frame_set(frame+offset)
        bones = rig.pose.bones
        # glTF stores inverse bind matrices, not Blender bone display lengths.
        tracks.append([rig.matrix_world @ bones[n].matrix @ bones[n].bone.matrix_local.inverted()
                       @ rig.matrix_world.inverted() @ anchors[n] for n in sorted(bones.keys())])
    return tracks


def build(out):
    out.mkdir(exist_ok=False,parents=True)
    file = out/"SK_CrawlerStrike.glb"
    rig = create()
    names = sorted(rig.pose.bones.keys())
    anchors = {b.name: rig.matrix_world @ b.tail_local for b in rig.data.bones}
    original = sample(rig,anchors)
    bpy.context.scene.frame_set(1)
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(file),export_format="GLB",
        export_tangents=True,export_skins=True,export_animations=True,export_frame_range=True,
        export_anim_slide_to_zero=True,export_force_sampling=True,export_animation_mode="ACTIVE_ACTIONS",use_selection=True)
    raw = file.read_bytes()
    doc = json.loads(raw[20:20+struct.unpack_from("<I",raw,12)[0]])
    mesh, = doc["meshes"]
    sk, = doc["skins"]
    clip, = doc["animations"]
    assert len(sk["joints"]) == len(names) == 22
    for sampler in clip["samplers"]:
        times = doc["accessors"][sampler["input"]]
        assert times["min"] == [0] and abs(times["max"][0]-1.8) < 1e-6
    mapped = 0
    for p in mesh["primitives"]:
        assert {"JOINTS_0","WEIGHTS_0"} <= p["attributes"].keys()
        if "normalTexture" in doc["materials"][p["material"]]:
            assert {"TEXCOORD_0","TANGENT"} <= p["attributes"].keys()
            mapped += 1
    assert mapped > 0
    reset()
    bpy.context.scene.render.fps = 60
    body, = [obj for obj in import_glb(file).values() if obj.find_armature()]
    rig, = [o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
    assert sorted(rig.pose.bones.keys()) == names
    replay = sample(rig,anchors,offset=-1)
    drift = max((p-q).length for a,b in zip(original,replay) for p,q in zip(a,b))
    slip = max((a[i]-replay[0][i]).length for a in replay for i,n in enumerate(names) if n.startswith("foot"))
    gape = [round(100*(a[names.index("jaw_-1")]-a[names.index("jaw_1")]).length,3) for a in replay]
    if drift > .0005 or slip > .0001 or gape[28] < gape[0]+5 or gape[HIT-1] >= gape[0]:
        raise ValueError((drift,slip,gape[0],gape[28],gape[HIT-1]))
    if not all(abs(sum(g.weight for g in v.groups)-1)<.0001 for v in body.data.vertices):
        raise ValueError("Bad weights")
    record = dict(master=sha256(MASTER.read_bytes()).hexdigest(),sha256=sha256(raw).hexdigest(),
        rights="EIDOLON original internal master and derivative. All rights reserved.",
        blender=bpy.app.version_string,scale=SCALE,vertices=len(body.data.vertices),joints=names,
        mapped_primitives=mapped,clip=clip["name"],fps=60,first=1,impact=HIT,last=LAST,start_seconds=0,impact_seconds=.55,end_seconds=1.80,
        jaw_span_cm=[gape[i-1] for i in (1,29,HIT,LAST)],
        max_joint_drift_mm=round(1000*drift,6),foot_slide_mm=round(1000*slip,6))
    print(record,flush=True)
    (out/"rig.json").write_text(json.dumps(record,indent=2)+"\n")


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--")+1]).resolve())
