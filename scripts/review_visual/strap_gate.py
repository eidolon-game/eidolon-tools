"""Inspect exported R21 independently of the UV solver on the pinned R19 repair."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
import threshold_assets as gl
import slice_gate as r7
from endgrain_gate import verify_iron
from strap_uv import LEAF
from threshold_assets import check


def scan(path,pin=None):
    doc,blobs=gl.read(path,pin)
    raw=path.read_bytes()
    data=raw[28+int.from_bytes(raw[12:16],'little'):]
    report=r7.inspect(doc,data,[1.275409,.11435,2.220674],512)
    check(report['triangles']==4496 and report['tangent']==3 and report['images']==9,'asset')
    acc,v,t=gl.iron(doc,blobs)
    report.update(sha256=sha256(raw).hexdigest(),bytes=len(raw),
                  vertices=sum(doc['accessors'][p['attributes']['POSITION']]['count']
                               for p in doc['meshes'][0]['primitives']))
    keep=[b for i,b in enumerate(blobs) if i not in {a['bufferView'] for a in acc}]
    info={k:doc[k] for k in ('scenes','nodes','meshes','materials','textures','images','samplers')}
    return report,v[t].astype(float),keep,info


def survey(a):
    # Independent spatial selection. Exclude the hinge barrel, neck and nails.
    x=a[:,:,[0,2,1]]*[1,-1,1]+gl.AXIS
    centre=x.mean(1)
    zone=(x[:,:,0].min(1)>-.616)&(x[:,:,0].max(1)<.306)&(x[:,:,1].min(1)>-.0971)&(x[:,:,1].max(1)<-.0906)
    zone&=np.all((abs(x[:,:,0]+.614)<.0012)|(abs(x[:,:,0]-.304)<.0012),axis=1)
    return [np.flatnonzero(zone&(abs(centre[:,2]-z)<.028)) for z in gl.LEVELS]


def seams(x,uv,pix):
    # Adapt R19 seam sampling to the existing repeating JPEGs. Use all 97
    # interior samples on each split edge, excluding triple-junction endpoints.
    edges={}
    for p,q in zip(x,uv):
        for i,j in [(0,1),(1,2),(2,0)]:
            if tuple(p[i])>tuple(p[j]):
                i,j=j,i
            edges.setdefault((tuple(p[i]),tuple(p[j])),[]).append(q[[i,j]])
    take=[]
    for pair in edges.values():
        a,b=pair
        if not np.allclose(a,b,atol=1e-7):
            take.append(np.stack([np.linspace(*a,99)[1:-1],np.linspace(*b,99)[1:-1]]))
    coords=np.stack(take)*512-.5
    def jumps(field):
        values=map_coordinates(field,coords[...,[1,0]].transpose(3,0,1,2),order=1,mode='grid-wrap')
        return np.percentile(abs(values[:,0]-values[:,1]),[50,95,100]).round(3).tolist()
    return dict(edges=len(take),samples=len(take)*97,base_luma=jumps(pix[0]@[.2126,.7152,.0722]),
                roughness=jumps(pix[1][:,:,1].astype(float)))


def measurement(a,ids,pix):
    x=a[ids,:,:3]
    u=a[ids,:,6:8]
    dx=x[:,1:]-x[:,:1]
    du=u[:,1:]-u[:,:1]
    sv=np.linalg.svd(np.linalg.solve(np.linalg.cholesky(dx@dx.transpose(0,2,1)),du*512),compute_uv=False)
    ratio=sv[:,0]/sv[:,1]
    normal=np.cross(dx[:,0],dx[:,1])
    area=np.linalg.norm(normal,axis=1)
    big=area>.005
    check(big.sum()==8,'front and rear faces')
    return dict(over_8=ids[ratio>8].tolist(),over_2=int((ratio>2).sum()),
                max_stretch=round(float(ratio.max()),5),
                large_faces_max=round(float(ratio[big].max()),5),
                area_percent_over_2=round(float(100*area[ratio>2].sum()/area.sum()),4),
                texels_m_p05_p50_p95=np.percentile(np.sqrt(sv.prod(1)),[5,50,95]).round(2).tolist(),
                seams=seams(x,u,pix))


def audit(root,out):
    base=root/'input'
    leaf=gl.FILES['Leaf']
    old,a,keep,info=scan(base/'models'/leaf,LEAF)
    new,b,after,meta=scan(out/'models'/leaf)
    check(info==meta and keep==after,'other channels or materials')
    check(np.array_equal(a[:,:,:6],b[:,:,:6]),'iron geometry')
    sides=survey(a)
    check([len(v) for v in sides]==[44,44],'straps')
    ix=np.concatenate(sides)
    mask=np.ones(len(a),dtype=bool)
    mask[ix]=False
    check(np.array_equal(a[mask],b[mask]),'unrelated iron')
    def orientation(p):
        return np.sign(np.linalg.det(np.diff(p[:,:,6:8],axis=1)))
    check(not new['flat'] and np.array_equal(orientation(a),orientation(b)),'UV winding')
    verify_iron(np.split(b,[3,6,8],axis=2))
    for f in (base/'textures').iterdir():
        check(f.read_bytes()==(out/'textures'/f.name).read_bytes(),'external map')
    pix=[np.asarray(Image.open(base/'textures'/('T_IronForged_'+name+'.jpg'))) for name in ('BC','ORM')]
    old['straps']=measurement(a,ix,pix)
    s=new['straps']=measurement(b,ix,pix)
    check(sorted(old['straps']['over_8'])==[14,17,90,93,418,421,526,529],'source defects')
    check(new['stretched']==0 and s['max_stretch']<2.2 and s['large_faces_max']<1.01,'stretch')
    check(s['seams']['edges']==old['straps']['seams']['edges'],'seam count')
    check(abs(s['texels_m_p05_p50_p95'][1]*.18/512-1)<.02,'R10 repeat')
    for ch in ['base_luma','roughness']:
        check(s['seams'][ch][1]<=old['straps']['seams'][ch][1],'seam p95')
    return dict(A=old,B=new,affected_faces=int(np.any(a[:,:,6:8]!=b[:,:,6:8],axis=(1,2)).sum()),
                control_faces=len(a)-len(ix),unreal='NOT_RUN')


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
