"""Re-parse export bytes independently of Blender. Run from the package root."""
import hashlib,io,struct,json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def sha(x):return hashlib.sha256(x).hexdigest()
def decode(raw):
    f,vers,size,n,kind=struct.unpack_from('<4s4I',raw)
    assert (f,vers,size,kind)==(b'glTF',2,len(raw),0x4e4f534a)
    m=json.loads(raw[20:20+n])
    b,l=struct.unpack_from('<II',raw,n+20)
    assert l==0x004e4942 and n+28+b==size
    binary=raw[28+n:]
    def view(i):
        d=m['bufferViews'][i]
        j=d.get('byteOffset',0)
        return binary[j:j+d['byteLength']]
    def ac(i):
        d=m['accessors'][i]
        x=np.frombuffer(view(d['bufferView']),dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[d['componentType']])
        return x.reshape(d['count'],-1)
    return m,view,ac
def inspect(p):
    data=p.read_bytes()
    m,view,ac=decode(data)
    assert len(m['meshes'])==len(m['materials'])==len(m['meshes'][0]['primitives'])==1
    prim=m['meshes'][0]['primitives'][0]
    a={k:ac(i) for k,i in prim['attributes'].items()}
    assert all(np.isfinite(v).all() for v in a.values())
    P,N,T,U=[a[k].astype(float) for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
    tri=ac(prim['indices']).reshape(-1,3)
    tri3=P[tri];uv3=U[tri]
    normals=np.cross(tri3[:,1]-tri3[:,0],tri3[:,2]-tri3[:,0])
    area=np.linalg.norm(normals,axis=1)*.5
    uva=np.abs(np.linalg.det(uv3[:,1:]-uv3[:,:1])*.5)
    assert area.min()>1e-14 and uva.min()>1e-13 and U.min()>=0 and U.max()<=1
    dot=np.abs(np.sum(N*T[:,:3],axis=1))
    for x in N,T[:,:3]:assert np.max(abs(np.linalg.norm(x,axis=1)-1))<.0002
    assert dot.max()<.0002 and np.all(abs(T[:,3])==1)
    # Geometric closed components after merging exact position duplicates.
    pts,idx=np.unique(P,axis=0,return_inverse=True)
    F=idx.reshape(-1)[tri]
    E=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]])
    _,copies=np.unique(np.sort(E,axis=1),axis=0,return_counts=True)
    assert np.all(copies==2)
    assert set(map(tuple,E))==set(map(tuple,E[:,::-1]))
    count,labels=connected_components(coo_matrix((np.ones(len(E)),E.T),shape=(len(pts),len(pts))),directed=False)
    signed=np.bincount(labels[F[:,0]],weights=np.sum(tri3[:,0]*normals,axis=1)/6)
    assert signed.min()>0
    assert len(m['images'])==len(m['textures'])==3
    r=m['materials'][0];pbr=r['pbrMetallicRoughness']
    assert [pbr['baseColorTexture']['index'],r['normalTexture']['index'],pbr['metallicRoughnessTexture']['index'],r['occlusionTexture']['index']]==[0,1,2,2]
    maps={}
    for i,role in enumerate(['BC','N','ORM']):
        image=m['images'][m['textures'][i]['source']]
        raw=view(image['bufferView']);assert raw==(p.parent/f'T_S06_{role}.png').read_bytes()
        img=Image.open(io.BytesIO(raw));assert img.mode=='RGB' and img.size==(2048,2048)
        x=np.asarray(img)
        if i==1:assert abs(np.linalg.norm(x.astype('f')/127.5-1,axis=2)-1).max()<.008 and x[:,:,2].min()>127
        if i==2:assert x[:,:,2].max()==0 and np.ptp(x[:,:,1])>25
        maps[role]=dict(sha256=sha(raw),min=x.min((0,1)).tolist(),max=x.max((0,1)).tolist())
    out=dict(sha256=sha(data),bytes=len(data),triangles=len(tri),vertices=len(P),closed_shells=count,material_slots=1,
             dimensions_cm=(100*np.ptp(P,axis=0)[[0,2,1]]).tolist(),pivot=[0,0,0],z_min=P[:,1].min(),
             min_area_mm2=area.min()*1e6,min_uv_area=uva.min(),max_abs_n_dot_t=dot.max(),uv_range=[U.min(),U.max()],maps=maps)
    if p.name.startswith('SK_'):
        s,=m['skins'];ani,=m['animations']
        j=a['JOINTS_0'];w=a['WEIGHTS_0']
        assert j.max()<29 and len(s['joints'])==29 and ac(s['inverseBindMatrices']).shape==(29,16)
        assert np.min(w)>=0 and np.max(abs(w.sum(axis=1)-1))<1e-6
        for c in ani['channels']:
            sm=ani['samplers'][c['sampler']]
            assert np.max(abs(ac(sm['input']).ravel()-np.arange(361)/24))<1e-6
            val=ac(sm['output']);assert np.isfinite(val).all() and len(val)==361
            if c['target']['path']=='rotation':assert np.max(abs(np.linalg.norm(val,axis=1)-1))<1e-6
        out.update(joints=len(s['joints']),weighted_elbows=int((w[:,1]>0).sum()),clip=ani['name'],channels=len(ani['channels']))
    else:assert 'skins' not in m and 'animations' not in m
    return out
if __name__=='__main__':
    for a in ('wool','tick'):
        if not Path(a,'export').exists():continue
        report={}
        for p in sorted(Path(a,'export').glob('*.glb')):
            report[p.name]=d=inspect(p)
            print(p,d['triangles'],d['closed_shells'],d['dimensions_cm'],d['min_area_mm2'])
        assert len(report)==2
        Path(a,'proof','binary.json').write_text(json.dumps(report,indent=2)+'\n')
