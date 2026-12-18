import os,bpy,numpy as np,hashlib
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.fps=24
path=os.environ['P']+'/export/Kael.glb'
print('INPUT',hashlib.sha256(open(path,'rb').read()).hexdigest())
bpy.ops.import_scene.gltf(filepath=path)
rig=next(o for o in S.objects if o.type=='ARMATURE')
for track in rig.animation_data.nla_tracks:track.mute=True
sole=next(o for o in S.objects if 'Guardolo' in o.name)
skin=next(o for o in S.objects if 'Oliva' in o.name)
pant=next(o for o in S.objects if 'Panno' in o.name)
for action in bpy.data.actions:
 rig.animation_data.action=action
 N=int(action.frame_range[1]);walk='Walk' in action.name
 data=[]
 for i in range(N):
  S.frame_set(i+1);dg=bpy.context.evaluated_depsgraph_get()
  sb=BVHTree.FromObject(skin,dg);cross=sb.overlap(BVHTree.FromObject(pant,dg))
  if cross:
   ps=skin.evaluated_get(dg).data
   xyz=np.array([ps.polygons[i].center for i,j in cross])
   if xyz[:,2].min()<1.1:print("CROSS",action.name,i+1,len(cross),xyz.min(0).round(3),xyz.max(0).round(3),flush=True)
  so=sole.evaluated_get(dg)
  pts=np.array([so.matrix_world@v.co for v in so.data.vertices])
  data.append([[pts[s*pts[:,0]>0,2].min(),pts[s*pts[:,0]>0,1].mean()-(.872*i/24 if walk else 0)] for s in [1,-1]])
 d=np.array(data);drift=[float(np.ptp(d[(slice(k*12,k*12+13) if walk else slice(None)),k,1])) for k in (0,1)]
 print('RESULT',action.name,N,drift,d[:,:,0].min(),d[:,:,0].max(),flush=True)
