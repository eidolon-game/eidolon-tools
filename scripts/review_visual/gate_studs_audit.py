"""Private gate audit. R7 and byte comparisons with ten rigid translations allowed."""
from pathlib import Path
import sys
import json
from hashlib import sha256
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent))
from threshold_assets import read,check,islands
import slice_gate

NAME='SM_Abyss001_CombatGate.glb'


def audit(root,folder):
    src=root/'input'/'models'/NAME
    dst=folder/'models'/NAME
    a,u=read(src,'9c5f50f41ef3eb02532c39f54e2c6104cbb3c1763ded51e499930d8f052a2bb7')
    b,v=read(dst)
    check(a==b,'GLB metadata')
    p=a['meshes'][0]['primitives'][2]
    k=a['accessors'][p['attributes']['POSITION']]['bufferView']
    check(all(old==new for i,(old,new) in enumerate(zip(u,v,strict=True)) if i!=k),'changed stream')
    x,y=[np.frombuffer(data[k],dtype='<f4').reshape(-1,3)[:,[0,2,1]]*[1000,-1000,1000] for data in (u,v)]
    tri=np.frombuffer(u[a['accessors'][p['indices']]['bufferView']],dtype='<u2').reshape(-1,3)
    allowed=np.zeros(len(x),bool)
    ordered={-1:[],1:[]}
    for faces,ids in islands(x,tri):
        lo,hi=x[ids].min(0),x[ids].max(0)
        if abs(lo[2]-734)>.01 or abs(hi[2]-766)>.01:
            continue
        allowed[ids]=True
        move=y[ids]-x[ids]
        check(np.max(np.ptp(move,axis=0))<.0001 and abs(move[0,2])<.0001,'nonrigid head')
        side=int(np.sign(lo[1]))
        check(np.all(np.sign(y[ids,1])==side) and abs(move[0,1])<2,'wrong side or depth')
        ordered[side].append((y[ids,0].min()+y[ids,0].max())*.5)
    check(np.array_equal(x[~allowed],y[~allowed]),'outside centre row')
    for s,values in ordered.items():
        check(len(values)==5 and np.allclose(sorted(values),np.arange(-2,3)*254.5-31.5,atol=.0002,rtol=0),'row spacing')
    result={'changed_vertices':int(np.count_nonzero((x!=y).any(1)))}
    for tag,path,doc in [('A',src,a),('B',dst,b)]:
        raw=path.read_bytes()
        binary=raw[28+int.from_bytes(raw[12:16],'little'):]
        stats=slice_gate.inspect(doc,binary,[1.50,.25,2.4],512)
        check(stats['status']=='PASS' and stats['triangles']==6600,'R7')
        result[tag]=dict(sha256=sha256(raw).hexdigest(),gate=stats,bytes=len(raw))
    return result


def compare_photos(folder):
    meta=json.loads((folder/'shots.json').read_text())
    output={}
    for light in meta['keys']:
        for view in meta['views']:
            key=light+'-'+view
            a,b=[np.array(Image.open(folder/(k+'-'+key+'.png')).convert('RGB'),float) for k in 'AB']
            check(a.shape==b.shape==(540,960,3),'full images')
            delta=abs(a-b)
            output[key]=dict(rgb_mae=round(float(delta.mean()),6),
                             pixels_over_8=int((delta.max(-1)>8).sum()))
    return output


if __name__=='__main__':
    root,folder=[Path(s).resolve() for s in sys.argv[1:]]
    report=audit(root,folder)
    if (root/'renders'/'shots.json').exists():
        meta=json.loads((root/'renders'/'shots.json').read_text())
        check(all(meta[k]==report[k]['sha256'] for k in 'AB'),'render mismatch')
        report['photos']=compare_photos(root/'renders')
    print(json.dumps(report,indent=2,sort_keys=True))
