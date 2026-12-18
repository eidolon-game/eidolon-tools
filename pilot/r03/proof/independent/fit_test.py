import os,bpy,json,numpy as np,hashlib
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(os.environ['P'])
def coords(o):
 out=np.empty((len(o.data.vertices),3),dtype='f')
 o.data.vertices.foreach_get('co',out.ravel())
 return out
def triangles(o):
 out=np.empty((len(o.data.polygons),3),dtype=np.int32)
 o.data.loops.foreach_get('vertex_index',out.ravel());return out
def group(o,start,stop,vertical):
 p=coords(o)
 f=triangles(o);v=p[f];z=v[:,:,2].mean(axis=1)
 mask=(z>=start)&(z<=stop)
 if vertical:
  n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
  mask &= abs(n[:,2]) < .75*np.linalg.norm(n,axis=1)
 idx,t=np.unique(f[mask].ravel(),return_inverse=True)
 topo=t.reshape(-1,3).tolist()
 print(o.name,len(topo),flush=True)
 def evaluated(dg):return BVHTree.FromPolygons(coords(o.evaluated_get(dg))[idx].tolist(),topo,all_triangles=True)
 return evaluated
frames=sorted(set(list(range(0,361,12))+list(range(134,143))+list(range(164,173))))
report={};saved={};mats={}
for variant in ['Guild15','Fit','Scene']:
 if variant=='Scene':
  path=P/'scene/Fit.blend'
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 else:
  path=P/'export'/('Kael_Guild15'+('_Fit' if variant=='Fit' else '')+'.glb')
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.context.scene.render.fps=24
  bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER',import_pack_images=True)
 s=bpy.context.scene
 rig=next(o for o in s.objects if o.type=='ARMATURE')
 if variant!='Scene':
  for tr in rig.animation_data.nla_tracks:tr.mute=True
  rig.animation_data.action=next(a for a in bpy.data.actions if a.name.startswith('Guild15'))
 print(variant,rig.animation_data.action.name,s.render.fps,len(rig.data.bones),flush=True)
 objs={o.name.split(' | ')[-1]:o for o in s.objects if o.type=='MESH' and o.find_armature()==rig}
 assert len(objs)==17 and len(rig.data.bones)==17
 assert len([a for a in bpy.data.actions if a.name.endswith('_Kael')])==8
 cloth=group(objs['Panno'],.28,.45,False)
 boot=group(objs['Cuoio'],.28,.45,True)
 rim=group(objs['Pelle ingrassata'],.28,.45,True)
 pairs=[];drift=[];mesherr=[]
 for f in (frames if variant!='Scene' else [138,168]):
  s.frame_set(f)
  dg=bpy.context.evaluated_depsgraph_get();b=rig.pose.bones
  h=cloth(dg);pairs.append([f,len(h.overlap(boot(dg))),len(h.overlap(rim(dg)))])
  a=np.array([np.array(bone.matrix) for bone in b])
  if variant=='Guild15':mats[f]=a
  else:drift.append(float(np.max(abs(a-mats[f]))))
  if f in [138,168]:
   xyz=coords(objs['Panno'].evaluated_get(dg))
   if variant=='Fit':saved[f]=xyz
   elif variant=='Scene':mesherr.append(float(np.max(abs(xyz-saved[f]))))
 summary=dict(sha=hashlib.sha256(path.read_bytes()).hexdigest(),frames=len(pairs),pairs_min=np.min(pairs,axis=0)[1:].tolist(),pairs_max=np.max(pairs,axis=0)[1:].tolist(),poses=[r for r in pairs if r[0] in [138,168]],pose_error=max(drift or [0]),mesh_error=max(mesherr or [0]))
 print('RESULT',variant,summary,flush=True)
 report[variant]=dict(summary,pairs=pairs)
Path('fit_test.json').write_text(json.dumps(report,indent=2))
