"""Pack the actual triangle mesh after computing per-corner MikkTSpace in Blender.
Scene axes in m, Z up. Skin keys and binds are already in glTF Y-up space.
"""
import bpy,bmesh,numpy as np,sys,json,struct
from pathlib import Path
src=Path(sys.argv[-1])
a=np.load(src)
label=str(a['label'])
out=Path(label.split('_')[0]=='SM' and 'wool' or 'tick')/'export'
bpy.ops.wm.read_factory_settings(use_empty=True)
m=bpy.data.meshes.new(label)
m.from_pydata(a['pos'].tolist(),[],a['tri'].tolist())
uv=m.uv_layers.new()
uv.data.foreach_set("uv",a['uv'].astype('f').ravel())
bm=bmesh.new();bm.from_mesh(m)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
for e in bm.edges:
    assert e.is_manifold,(e.index,label)
    e.smooth=e.calc_face_angle()<1.25
for f in bm.faces:f.smooth=True
bm.to_mesh(m);bm.free();m.update()
assert not m.validate() and len(m.vertices)==len(a['pos'])
assert max((v.co[i]-p[i])**2 for v,p in zip(m.vertices,a['pos']) for i in range(3))<1e-12
m.calc_tangents()
buf=bytearray()
views=[];acc=[]
def insert(data):
    buf.extend(b'\0'*(-len(buf)%4))
    views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(data)))
    buf.extend(data)
    return len(views)-1
def channel(xs,kind,dtype='<f4'):
    x=np.array(xs,dtype=dtype)
    field=dict(bufferView=insert(x.tobytes()),componentType={'<f4':5126,'<u4':5125,'<u2':5123}[dtype],count=len(x),type=kind)
    if kind in ('VEC3','SCALAR'):
        field.update(min=x.reshape(len(x),-1).min(axis=0).tolist(),max=x.reshape(len(x),-1).max(axis=0).tolist())
    acc.append(field)
    return len(acc)-1
unique={};indices=[]
for loop in m.loops:
    i=loop.vertex_index
    p=m.vertices[i].co;n=loop.normal;t=loop.tangent
    u,v=m.uv_layers.active.data[loop.index].uv
    key=(p.x,p.z,-p.y,n.x,n.z,-n.y,t.x,t.z,-t.y,-loop.bitangent_sign,u,1-v,i)
    indices.append(unique.setdefault(key,len(unique)))
verts=np.array(list(unique))
attrs={k:channel(verts[:,p:q],ty) for k,p,q,ty in [('POSITION',0,3,'VEC3'),('NORMAL',3,6,'VEC3'),('TANGENT',6,10,'VEC4'),('TEXCOORD_0',10,12,'VEC2')]}
primitive=dict(attributes=attrs,indices=channel(indices,'SCALAR','<u4'),material=0)
imgs=[dict(name='T_S06_'+k,mimeType='image/png',bufferView=insert((out/f'T_S06_{k}.png').read_bytes())) for k in ('BC','N','ORM')]
mat=dict(name='M_'+out.parent.name+'_S06',pbrMetallicRoughness=dict(baseColorTexture={'index':0},metallicRoughnessTexture={'index':2}),normalTexture={'index':1},occlusionTexture={'index':2})
nodes=[dict(mesh=0,name=label)]
meta=dict(asset=dict(version='2.0',generator='EIDOLON S06'),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=[dict(name=label,primitives=[primitive])],bufferViews=views,accessors=acc,images=imgs,textures=[dict(source=i) for i in range(3)],materials=[mat])
if 'bind' in a:
    ids=verts[:,12].astype(int)
    attrs['JOINTS_0']=channel(a['bone'][ids],'VEC4','<u2')
    attrs['WEIGHTS_0']=channel(a['weight'][ids],'VEC4')
    nodes[0]['skin']=0
    meta['scenes'][0]['nodes'].append(1)
    meta['skins']=[dict(name='TickRig',inverseBindMatrices=channel(a['bind'],'MAT4'),skeleton=1,joints=list(range(1,1+len(a['parents']))))]
    ani=dict(name='S06_Approach_15s',channels=[],samplers=[])
    time=channel(np.arange(len(a['rot']))/24,'SCALAR')
    for j,(par,name) in enumerate(zip(a['parents'],a['names'])):
        if par>=0:nodes[par+1].setdefault('children',[]).append(j+1)
        nodes.append(dict(name=str(name),translation=a['tra'][0,j].tolist(),rotation=a['rot'][0,j].tolist()))
        for key,vals,ty in [('translation',a['tra'][:,j],'VEC3'),('rotation',a['rot'][:,j],'VEC4')]:
            if np.ptp(vals,axis=0).max()<1e-8:continue
            ani['channels'].append(dict(sampler=len(ani['samplers']),target=dict(node=j+1,path=key)))
            ani['samplers'].append(dict(input=time,output=channel(vals,ty),interpolation='LINEAR'))
    meta['animations']=[ani]
meta['buffers']=[dict(byteLength=len(buf))]
js=json.dumps(meta,separators=(',',':')).encode()
js+=b' '*(-len(js)%4)
buf.extend(b'\0'*(-len(buf)%4))
(out/(label+'.glb')).write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf)
print('Export',label,len(indices)//3,len(verts),len(buf))
