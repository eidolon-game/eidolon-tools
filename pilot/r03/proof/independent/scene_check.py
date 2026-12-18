import os,bpy,json,numpy as np,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(os.environ['P'])
path=P/'scene/Gilda_Guild15.blend'
sha=hashlib.sha256(path.read_bytes()).hexdigest()
S=bpy.context.scene
rig=next(o for o in S.objects if o.type=='ARMATURE')
hero={o.name.split(' | ')[-1]:o for o in S.objects if o.type=='MESH' and o.find_armature()==rig}
desk=[o for o in S.objects if o.type=='MESH' and o.name.startswith('Banco | ')]
images=[im for im in bpy.data.images if im.source=='FILE']
print(sha,len(hero),len(desk),[(x.name,x.mute) for x in rig.animation_data.nla_tracks],S.frame_start,S.frame_end,S.render.fps,S.render.resolution_x,S.render.resolution_y,S.camera.name,rig.animation_data.action.name,len(images),sum(bool(i.packed_file) for i in images))
def coords(o):
 out=np.empty((len(o.data.vertices),3),dtype='f')
 o.data.vertices.foreach_get('co',out.ravel())
 return out
def triangles(o):
 out=np.empty((len(o.data.polygons),3),dtype=np.int32)
 o.data.loops.foreach_get('vertex_index',out.ravel());return out
cal=S.objects['Gilda | Calcare']
dg=bpy.context.evaluated_depsgraph_get()
ground=BVHTree.FromObject(cal,dg)
assert np.allclose(np.array(cal.matrix_world),np.eye(4))
dy=min((x.matrix_world@Vector(p)).y for x in desk for p in x.bound_box)
sole=hero['Guardolo'];p=coords(sole)
ids=[np.where((p[:,0]*s>0)&(p[:,2]<.0001))[0] for s in (1,-1)]
steps=np.load('steps.npy');roots=np.load('roots.npy')
errors=[];coverage=[];clearance=[];maxlag=[];pairs=[]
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
R=np.array(rig.matrix_world);c=np.array([.45,-3.50,1.56]);bad=[]
for f in range(361):
 S.frame_set(f)
 dg=bpy.context.evaluated_depsgraph_get()
 cache={n:coords(hero[n].evaluated_get(dg)) for n in names}
 local=np.array([cache['Guardolo'][a] for a in ids])
 errors.append(float(np.max(abs(local-steps[f]))))
 world=local@R[:3,:3].T+R[:3,3]
 maxlag.append(float(np.linalg.norm(np.array(S.camera.location)-c-R[:3,:3]@roots[f]-R[:3,3])))
 valid=np.max(abs(world[:,:,2]),axis=1)<.0001
 g=[]
 for j in np.nonzero(valid)[0]:
  support=0
  for x,y,z in world[j]:
   hit=ground.ray_cast(Vector((x,y,.02)),Vector((0,0,-1)),.03)[0]
   if hit is not None and abs(hit.z)<.001: support+=1
  g.append(support)
 if not g or min(g)==0: bad.append((f,g))
 coverage+=g
 yy=max((o.matrix_world@Vector(b)).y for o in [ob.evaluated_get(dg) for ob in hero.values()] for b in o.bound_box)
 clearance.append(float(dy-yy))
 a,ma=leg(0,cache);b,mb=leg(1,cache)
 overlap=a.overlap(b)
 if overlap:pairs.append([f,len(overlap),sorted(set(ma[i]+' x '+mb[k] for i,k in overlap))])
 if f%45==0:print(f,'support',g,'pairs',pairs[-1:] or None,'clearance',clearance[-1],flush=True)
d=dict(sha=sha,compared_frames=len(errors),reimport_sole_delta_max_m=max(errors),camera_lag_max_m=max(maxlag),desk_clearance_min_m=min(clearance),min_support=min(coverage),nsole_rays=len(coverage)*len(ids[0]),unsupported=bad,leg_overlaps=pairs)
print(d,flush=True)
Path('scene.json').write_text(json.dumps(d,indent=2))
