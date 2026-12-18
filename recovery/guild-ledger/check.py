"""Independent binary readback, no Blender dependency. Usage: python3 check.py ."""
import json, hashlib, struct, io, sys
from pathlib import Path
import numpy as np
from PIL import Image
base='SM_Guild_Ledger_S05'
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,label):
    if not ok:raise ValueError(label)
def contents(p):
    data=p.read_bytes()
    magic,version,size,n,tag=struct.unpack_from('<4sIIII',data)
    require((magic,version,size,tag)==(b'glTF',2,len(data),0x4e4f534a),'GLB header')
    j=json.loads(data[20:20+n])
    nbytes,btag=struct.unpack_from('<II',data,n+20)
    raw=data[n+28:]
    require(len(raw)==nbytes and btag==0x004e4942,'binary')
    def chunk(i):
        item=j['bufferViews'][i];offset=item.get('byteOffset',0)
        return raw[offset:offset+item['byteLength']]
    def access(i):
        a=j['accessors'][i]
        width={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        return np.frombuffer(chunk(a['bufferView']),{5126:'<f4',5125:'<u4'}[a['componentType']],a['count']*width,a.get('byteOffset',0)).reshape(-1,width)
    return j,chunk,access
def norm(v):return np.linalg.norm(v,axis=1)
def measure(p):
    j,chunk,access=contents(p)
    require(j['nodes']==[{'name':p.stem,'mesh':0}] and len(j['meshes'])==1,'transform')
    m=j['materials'][0];pbr=m['pbrMetallicRoughness']
    require(len(j['materials'])==1 and len(j['meshes'][0]['primitives'])==1,'material')
    require([pbr['baseColorTexture']['index'],m['normalTexture']['index'],pbr['metallicRoughnessTexture']['index'],m['occlusionTexture']['index']]==[0,1,2,2],'wiring')
    channels={}
    for i,key in enumerate(['BC','N','ORM']):
        b=chunk(j['images'][j['textures'][i]['source']]['bufferView'])
        require(b==(p.parent/('T_S05_'+key+'.png')).read_bytes(),'map mismatch')
        im=Image.open(io.BytesIO(b))
        require(im.size==(2048,2048) and im.mode=='RGB','resolution')
        a=np.asarray(im)
        require((np.std(a,axis=(0,1))>0).all(),'flat channels')
        if key=='N':
            require(np.max(np.abs(np.linalg.norm(a.astype('f')/127.5-1,axis=2)-1))<.015,'bad normal map')
        channels[key]=dict(sha256=sha(b),range=im.getextrema())
    primitive=j['meshes'][0]['primitives'][0]
    pos,n,t,uv=[access(primitive['attributes'][k]).astype(float) for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
    for a in (pos,n,t,uv):require(np.isfinite(a).all(),'nonfinite')
    tri=access(primitive['indices']).reshape(-1,3)
    require(tri.max()<len(pos) and 0<len(tri)<=(2400 if 'LOD1' in p.stem else 16000),'budget')
    pts=pos[tri]
    area=norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))/2
    require(area.min()>1e-12,'triangle')
    require(len(np.unique(np.sort(tri,axis=1),axis=0))==len(tri),'duplicate')
    require(np.max(abs(norm(n)-1))<.001 and np.max(abs(norm(t[:,:3])-1))<.001,'normal/tangent')
    perp=abs(np.einsum('ij,ij->i',n,t[:,:3])).max()
    require(perp<.001 and (abs(t[:,3])==1).all(),'basis')
    require(uv.min()>0 and uv.max()<1,'UV range')
    delta=uv[tri[:,1:]]-uv[tri[:,:1]]
    determinant=np.linalg.det(delta)
    require(min(abs(determinant))>1e-12,'UV area')
    require((np.sign(determinant)[:,None]==t[tri,3]).all(),'handedness')
    xyz=pos[:,[0,2,1]]*[1,-1,1]
    dims=np.ptp(xyz,axis=0)
    require(np.allclose(dims,[.498,.364,.034],atol=.004) and abs(xyz[:,2].min())<1e-7 and np.max(abs(xyz[:,:2]))<.25,'dimensions/pivot')
    return {'sha256':sha(p.read_bytes()),'material_slots':1,'triangles':len(tri),'vertices_split':len(pos),'min_area_m2':area.min(),'min_abs_uv_det':min(abs(determinant)),'uv_bounds':[uv.min(0).tolist(),uv.max(0).tolist()],'max_normal_dot_tangent_abs':perp,'bounds_m':[xyz.min(0).tolist(),xyz.max(0).tolist()],'size_m':dims.tolist(),'textures':channels}
def verify(root):
    stats={k:measure(root/'export'/f'{k}.glb') for k in [base,base+'_LOD1']}
    return stats
if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[-1])),indent=2))
