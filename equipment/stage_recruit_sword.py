"""Reproduce the review sword in a new directory with stable rivet topology."""
from pathlib import Path
import json
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"environment"))
import refine_valdris_props as props


def canonical_rivet(piece):
    # The sphere operator may enumerate vertices/faces in different orders.
    # Rebuild in spatial order. Preserve winding, seams, location and materials.
    mesh = piece.data
    verts = sorted(mesh.vertices,key=lambda v:tuple(round(i,7) for i in v.co))
    by_old = {v.index:i for i,v in enumerate(verts)}
    uv = mesh.uv_layers.active
    faces = []
    for face in mesh.polygons:
        loops = [(by_old[mesh.loops[i].vertex_index],tuple(uv.data[i].uv)) for i in face.loop_indices]
        start = min(range(len(loops)),key=lambda i:loops[i][0])
        faces.append(loops[start:]+loops[:start])
    faces.sort()
    clean = bpy.data.meshes.new("Rivet")
    clean.from_pydata([tuple(v.co) for v in verts],[],[[n for n,_ in f] for f in faces])
    mapped = clean.uv_layers.new(name=uv.name)
    for poly,loops in zip(clean.polygons,faces):
        poly.use_smooth = True
        for i,(_,coord) in zip(poly.loop_indices,loops):
            mapped.data[i].uv = coord
    for mat in mesh.materials:
        clean.materials.append(mat)
    clean.update()
    piece.data = clean
    if sorted(tuple(v.co) for v in piece.data.vertices)!=sorted(tuple(v.co) for v in mesh.vertices):
        raise ValueError("Rivet shape changed")


def stage(textures):
    objects = props.build_sword(textures)
    rivets = [p for p in objects if p.name.startswith(("Guard pin","Peened tang"))]
    if len(rivets)!=6:
        raise ValueError("Rivet recipe changed")
    for part in rivets:
        canonical_rivet(part)
    return objects


out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True,exist_ok=False)
path,bounds=props.export_asset(out,"valdris_recruit_sword",stage,False,False)
record=props.reimport(path,bounds,False)
reference=props.TOOLS/"previews/art-fidelity/valdris/manifest.json"
source=json.loads(reference.read_bytes())["assets"][0]
if any(value!=record[k] for k,value in source.items() if k!="sha256"):
    raise ValueError("Review the dimensions, materials and topology")
(out/"stage.json").write_text(json.dumps({"reference":source["sha256"],"derivative":record},indent=2)+"\n")
print(record)

if "--render" in sys.argv:
    scene = bpy.context.scene
    camera = props.studio(scene,(0,0,.4),(.36,-2.7,.68),1.20,(540,740))
    props.render_preview(scene,out/"sword.png")
    camera.location = (.31,-1.58,.37)
    props.aim(camera,(0,0,.21))
    camera.data.ortho_scale = .73
    props.render_preview(scene,out/"pins.png")
