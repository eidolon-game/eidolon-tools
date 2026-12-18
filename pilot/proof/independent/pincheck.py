"""Check six rivet/socket distances on every frame of Idle and Walk."""
import bpy,os,hashlib
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.fps=24
path=os.environ["P"]+"/export/Kael.glb"
print("SHA256",hashlib.sha256(open(path,"rb").read()).hexdigest())
bpy.ops.import_scene.gltf(filepath=path)
rig=next(o for o in S.objects if o.type=='ARMATURE')
for tr in rig.animation_data.nla_tracks:tr.mute=True
rig.animation_data.action=next(a for a in bpy.data.actions if "Walk" in a.name)
stud=bpy.data.objects['Kael | Ottone']
pad=bpy.data.objects['Kael | Spalle']
pg={g.index for g in stud.vertex_groups if g.name.startswith('Arm.')}
ids=[v.index for v in stud.data.vertices if any(g.group in pg and g.weight>.99 for g in v.groups)]
print('STUD GROUP',len(ids))
pts=np.array([stud.data.vertices[i].co[:] for i in ids])
groups=[]
while ids:
 q=np.linalg.norm(pts-pts[0],axis=1)<.014
 groups.append(np.array(ids)[q].tolist())
 ids=np.array(ids)[~q].tolist();pts=pts[~q]
print('GROUPS',list(map(len,groups)))
assert len(groups)==6
print('TARGET',pad.name)
for action in bpy.data.actions:
 rig.animation_data.action=action
 print('CLIP',action.name)
 distances=[]
 for f in range(1,int(action.frame_range[1])+1):
  S.frame_set(f)
  dg=bpy.context.evaluated_depsgraph_get()
  bvh=BVHTree.FromObject(pad,dg)
  v=stud.evaluated_get(dg).data.vertices
  cs=[Vector(np.mean([v[i].co[:] for i in inds],axis=0)) for inds in groups]
  ds=[round(bvh.find_nearest(c)[-1]*1000,3) for c in cs]
  print('FRAME',f,'CENTER_TO_LEATHER_MM',ds,flush=True)
  assert max(ds)<6.5
  distances.extend(ds)
 print('SUMMARY',action.name,len(distances)//6,min(distances),max(distances))
