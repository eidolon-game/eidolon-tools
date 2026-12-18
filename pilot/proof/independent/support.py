import os,bpy
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ('Banco','Gilda'):
 bpy.ops.import_scene.gltf(filepath=os.environ['P']+'/export/'+n+'.glb')
S=bpy.context.scene
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def ray(p,v):
 ans=[]
 for o in S.objects:
  if o.type=='MESH':
   hit,q,n,i=o.ray_cast(p,v)
   if hit:ans.append((round((q-v0(p)).length,5),o.name))
 return sorted(ans)[:3]
from mathutils import Vector as v0
for point,vec in [((1.836,2.966,.001),(0,0,1)),((1.257,2.927,.001),(0,0,1)),((0,3.18,2.876),(0,1,0)),((.35,3.18,3),(0,1,0)),((-.33,-.073,1.05),(0,0,1)),((-.459,-.06,1.094),(0,0,-1)),((-.459,-.06,1.08),(0,0,1))]:
 print('RAY',point,vec,ray(point,vec))
for mat in ['Gilda | Taglio carta','Gilda | Rovere','Gilda | Bronzo lucidato','Banco | Cuoio','Banco | Registro','Banco | Taglio carta']:
 o=bpy.data.objects[mat]
 if 'Gilda' in mat:
  ks=[v.co for v in o.data.vertices if (v.co.x<-3.28 and .3<v.co.y<2.10 and 1.04<v.co.z<2.16)]
  if ks:print('PAPERS',mat,min(c.x for c in ks),max(c.x for c in ks))
  ks=[v.co for v in o.data.vertices if 1.2<v.co.x<2.52 and 2.8<v.co.y<3.19 and v.co.z<.4]
  if ks: print('SHELF',mat,min(c.z for c in ks),max(c.z for c in ks))
  ks=[v.co for v in o.data.vertices if abs(v.co.x)<.6 and 2.40<v.co.z<3.5]
  if ks:print('LOGO',mat,min(c.y for c in ks),max(c.y for c in ks))
 else:
  ks=[v.co for v in o.data.vertices if v.co.z>1.049]
  if ks:print('BOOK',mat,min(c.z for c in ks),max(c.z for c in ks))
