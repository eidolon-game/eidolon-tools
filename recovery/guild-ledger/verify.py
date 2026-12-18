"""Validate a delivered S05 candidate (python3 -B verify.py), including rejection cases."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json,struct,copy,zlib,math
import numpy as np
from PIL import Image
import check
root=Path('.')
def need(c,n):
    if not c:raise ValueError(n)
def reject(name,fn):
    try:fn()
    except ValueError as e:print('REJECT',name,str(e));return
    raise AssertionError('Failure missed: '+name)
def validate_scene(j):
    for lod in (check.base,check.base+'_LOD1'):
        p=j['sites']['seated_'+lod]
        need(p['contact_samples']>0 and abs(p['clearance_cover'])<2e-6,'seat')
        need(not p['raised_crossings'] and p['nearest_raised_vertex_xy_m']>.005,'obstacle')
        need(min(p['front_edge_margin_m'],p['back_edge_margin_m'])>.1,'edge')
        high=j['sites']['union_reference_'+lod]
        nominal=j['sites']['union_nominal_'+lod]
        fixed=j['sites']['union_seated_'+lod]
        need(.245<high['xyz_m'][2]-high['median']<.248 and nominal['raised_crossings']>0,'controls')
        need(abs(fixed['clearance_cover'])<2e-6 and fixed['raised_crossings']==0,'second seat')
        for suffix in ['glb','fbx']:
            filename=lod+'.'+suffix
            m=j['models'][filename]
            need(m['nonmanifold_after_weld']==m['inconsistent_edges']==0,'topology')
            need(m['slots']==1 and m['hulls']==0 and max(map(abs,m['pivot']))<1e-6,'origin')
            need(m['sha256']==check.sha((root/'export'/filename).read_bytes()),'readback hash')
    t=j['proxy']
    need(t['range_m']<2.2 and min(t['anchor_to_desk_m'],t['gap_facade_m'],t['gap_capsule_m'])>0,'access')
def fbx_vectors(path,expected):
    # Blender writes FBX 7400, little endian. Inspect raw exported layers,
    # independently from per-loop tangents recalculated at reimport.
    b=path.read_bytes()
    need(b.startswith(b'Kaydara FBX Binary') and struct.unpack_from('<I',b,23)[0]==7400,'FBX version')
    found={}
    def walk(i,end):
        while i+13<=end:
            stop,count,size,n=struct.unpack_from('<IIIB',b,i)
            if stop==0:break
            need(i+13+n+size<=stop<=end,'FBX bounds')
            key=b[i+13:i+13+n]
            p=i+13+n
            if key in (b'Normals',b'Tangents',b'Binormals',b'NormalsIndex'):
                typ=chr(b[p])
                length,compressed,k=struct.unpack_from('<III',b,p+1)
                data=b[p+13:p+13+k]
                if compressed:data=zlib.decompress(data)
                if key==b'NormalsIndex':
                    idx=np.frombuffer(data,dtype='<i4')
                    need(len(idx)==length==expected*3 and idx.min()>=0 and idx.max()<len(found[b'Normals']),'FBX normal index')
                    found[b'Normals']=found[b'Normals'][idx]
                    i=stop
                    continue
                v=np.frombuffer(data,dtype={'d':'<f8','f':'<f4'}[typ]).reshape((-1,3))
                need(v.size==length and (key==b'Normals' or length==expected*9) and np.isfinite(v).all(),'FBX vector count')
                need(np.max(abs(np.linalg.norm(v,axis=1)-1))<.001,'FBX vector length')
                found[key]=v
            walk(p+size,stop)
            i=stop
    walk(27,len(b))
    need(len(found)==3,'FBX tangent layer')
    n,t,u=[found[key] for key in (b'Normals',b'Tangents',b'Binormals')]
    need(np.max(abs(np.einsum('ij,ij->i',n,t)))<.001,'FBX N dot T')
    print('PASS FBX 7400',path.name,len(n),'corner normals, tangents and binormals')

def main():
    actual=check.verify(root)
    need(json.loads(json.dumps(actual))==json.load(open('proof/binary.json')),'binary report drift')
    j=json.load(open('proof/readback.json'))
    validate_scene(j)
    for lod,stats in actual.items():fbx_vectors(root/"export"/(lod+".fbx"),stats["triangles"])
    print('PASS GLB, FBX readback, maps, UV, contact, controls and proxy')
    for key,wrong in [('contact_samples',0),('raised_crossings',7),('back_edge_margin_m',-.01)]:
        bad=copy.deepcopy(j)
        bad['sites']['seated_'+check.base][key]=wrong
        reject(key,lambda:validate_scene(bad))
    for key,wrong in [('range_m',2.201),('gap_capsule_m',-.01)]:
        bad=copy.deepcopy(j);bad['proxy'][key]=wrong
        reject(key,lambda:validate_scene(bad))
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/(check.base+'.glb')
        original=(root/'export'/path.name).read_bytes()
        for m in (root/'export').glob('*.png'):(Path(tmp)/m.name).symlink_to(m.resolve())
        n=struct.unpack_from('<I',original,12)[0]
        meta=json.loads(original[20:20+n])
        def offset(key):
            i=meta['meshes'][0]['primitives'][0]['attributes'][key]
            return 28+n+meta['bufferViews'][meta['accessors'][i]['bufferView']]['byteOffset']
        for key,values in [('NORMAL',(0,0,0)),('TANGENT',(0,0,0,0)),('TEXCOORD_0',(2,0)),('POSITION',(math.inf,0,0))]:
            data=bytearray(original)
            struct.pack_into('<'+'f'*len(values),data,offset(key),*values)
            path.write_bytes(data)
            reject(key,lambda:check.measure(path))
        data=bytearray(original);data[-10]^=1;path.write_bytes(data)
        reject('embedded map',lambda:check.measure(path))
    print('PASS 10 rejection cases')
    if '--renders' in sys.argv:
        files=[f'{v}-{l}-{k}' for v in ('folio','macro','corner','play') for l in ('day','rake') for k in ('ABL' if v=='play' else 'AB')]
        files+=['support-day-high','support-day-seat','fit-day-safe']
        pix={}
        for name in files:
            im=Image.open('renders/'+name+'.png').convert('RGB')
            need(im.size==((1600,900) if name.startswith('play') else (1080,720)),'resolution')
            pix[name]=np.array(im)
            need(pix[name].std()>10,'contrast')
        need(len({check.sha(a.tobytes()) for a in pix.values()})==21,'copies')
        metrics={}
        for l in ('day','rake'):
            a,b,c=[pix['play-'+l+'-'+key][455:520,653:775].astype(float) for key in 'ABL']
            metrics[l]={'crop_xyxy':[653,455,775,520],'A_B_mean_abs_RGB8':abs(a-b).mean(),'B_LOD1_mean_abs_RGB8':abs(b-c).mean()}
        print('PASS',len(pix),'renders')
        print(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
