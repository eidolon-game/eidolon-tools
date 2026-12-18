import os,bpy,json,numpy as np,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(os.environ['P'])
path=P/'export/Kael_Guild15.glb'
sha=hashlib.sha256(path.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.fps=24
bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER',import_pack_images=True)
rig=next(o for o in S.objects if o.type=='ARMATURE')
for tr in rig.animation_data.nla_tracks:tr.mute=True
acts={a.name.split('_')[0]:a for a in bpy.data.actions}
meshes=[o for o in S.objects if o.type=='MESH' and o.find_armature()==rig]
print('ACTS',[(k,a.frame_range[:]) for k,a in acts.items()],'BONES',len(rig.data.bones),'MESH',len(meshes),flush=True)
objs={o.name.split(' | ')[-1]:o for o in meshes}
def coords(o):
 out=np.empty((len(o.data.vertices),3),dtype='f')
 o.data.vertices.foreach_get('co',out.ravel())
 return out
def triangles(o):
 out=np.empty((len(o.data.polygons),3),dtype=np.int32)
 o.data.loops.foreach_get('vertex_index',out.ravel());return out
# Build submeshes in rest-space so the tests follow body parts even while turning.
def region(key,criterion):
 o=objs[key];p=coords(o)
 f=triangles(o);f=f[criterion(*p[f].mean(axis=1).T)]
 ids,fr=np.unique(f.ravel(),return_inverse=True)
 topo=fr.reshape(-1,3).tolist()
 print('REGION',key,len(ids),len(topo),flush=True)
 def evaluated(dg):
  xyz=coords(o.evaluated_get(dg))[ids]
  return BVHTree.FromPolygons(xyz.tolist(),topo,all_triangles=True)
 return evaluated
hands=region('Oliva',lambda x,y,z:z<.87)
trousers=region('Panno',lambda x,y,z:(z>.36)&(z<1.1))
below=region('Cuoio',lambda x,y,z:(z>.82)&(z<1.09)&(abs(x)<.212))
sole=objs['Guardolo'];p=coords(sole)
ids=[np.where((p[:,0]*s>0)&(p[:,2]<.0001))[0] for s in (1,-1)]
print('SOLE SIZE',list(map(len,ids)),flush=True)
assert all(len(a)>20 for a in ids)
rig.animation_data.action=acts['Guild15']
raw=[];steps=[];mat=[];issues=[];hs=[];ts=[];roots=[]
for f in range(361):
 S.frame_set(f)
 dg=bpy.context.evaluated_depsgraph_get()
 pp=coords(sole.evaluated_get(dg))
 steps.append([pp[a] for a in ids])
 b=rig.pose.bones['Root']
 roots.append(np.array(b.head[:]))
 raw.append(np.array([np.array(bone.matrix) for bone in rig.pose.bones]))
 inv=b.matrix.inverted()
 mat.append(np.array([np.array(inv@bone.matrix) for bone in rig.pose.bones]))
 h=hands(dg);th=len(h.overlap(trousers(dg)));ch=len(h.overlap(below(dg)))
 if th+ch:issues.append((f,th,ch))
 if f%60==0:print('STATUS',f,len(issues),flush=True)
steps=np.array(steps);roots=np.array(roots)
np.save('steps',steps);np.save('roots',roots)
out={'sha256':sha,'contacts':[],'issues':issues,'root_length':float(np.linalg.norm(np.diff(roots,axis=0),axis=1).sum()),'min_z':float(steps[:,:,:,2].min()),'clip_error':{}}
for j in range(2):
 planted=np.max(abs(steps[:,j,:,2]),axis=1)<.0001
 bounds=np.where(np.diff(np.r_[False,planted,False].astype(int)))[0].reshape(-1,2)
 for a,b in bounds:
  maxshift=np.max(np.linalg.norm(steps[a:b,j]-steps[a,j],axis=2))
  out['contacts'].append(['LR'[j],int(a),int(b-1),float(maxshift)])
print('CONTACTS',out,flush=True)
# Match the four new slices to the full take in the moving reference frame.
idxroot=rig.pose.bones.find('Root')
anchor=raw[48][idxroot]; prev=None; joins={}; absolute={}
for key,first,last in [('Start',48,72),('Stride',72,102),('TurnLeft90',102,192),('Approach',192,267),('Brake',267,312)]:
 rig.animation_data.action=acts[key]
 err=[]; maxabs=0
 for f in range(last-first+1):
  S.frame_set(f);b=rig.pose.bones['Root'];inv=b.matrix.inverted()
  a=np.array([np.array(inv@bone.matrix) for bone in rig.pose.bones])
  obj=np.array([np.array(bone.matrix) for bone in rig.pose.bones])
  if f==0:align=anchor@np.linalg.inv(obj[idxroot])
  pose=align@obj
  if f==0 and prev is not None:joins[key]=float(np.max(np.linalg.norm(pose[:,:3,3]-prev[:,:3,3],axis=1)))
  maxabs=max(maxabs,float(np.max(abs(pose-raw[first+f]))))
  err.append(float(np.max(abs(a-mat[first+f]))))
 prev=pose;anchor=pose[idxroot];absolute[key]=maxabs
 out['clip_error'][key]=max(err)
 print('CLIP_ERROR',key,max(err),flush=True)
out.update(join_max_distance_m=joins,aligned_pose_max=absolute)
print('joins',joins,'aligned_pose',absolute,flush=True)
hero=objs
names=['Guardolo','Cuoio','Costa tinta','Ottone','Pelle ingrassata','Panno']
group=[[],[]]
for j,s in enumerate([1,-1]):
 for name in names:
  o=hero[name];p=coords(o)
  f=triangles(o);m=p[f].mean(axis=1);f=f[(m[:,0]*s>0)&(m[:,2]<.55)]
  if not len(f): continue
  idx,fr=np.unique(f.ravel(),return_inverse=True)
  group[j].append((name,idx,fr.reshape(-1,3)))
def leg(j,cache):
 points=[];tri=[];materials=[]
 n=0
 for name,ids,t in group[j]:
  pp=cache[name][ids]
  points.append(pp);tri.append(t+n);materials+=[name]*len(t)
  n+=len(pp)
 return BVHTree.FromPolygons(np.concatenate(points).tolist(),np.concatenate(tri).tolist(),all_triangles=True),materials

rig.animation_data.action=acts['Guild15']
pairs=[]
for f in range(102,192):
 S.frame_set(f,subframe=.5)
 dg=bpy.context.evaluated_depsgraph_get()
 cache={n:coords(hero[n].evaluated_get(dg)) for n in names}
 a,ma=leg(0,cache);b,mb=leg(1,cache)
 overlap=a.overlap(b)
 if overlap:pairs.append([f+.5,len(overlap),sorted(set(ma[i]+' x '+mb[k] for i,k in overlap))])
out['leg_halves']=pairs
print('LEG_HALVES',pairs,flush=True)
Path('contacts.json').write_text(json.dumps(out,indent=2))
