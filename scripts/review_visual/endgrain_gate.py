"""Offline R7 on retained square-map primitives, plus physical checks on the R19 rectangular atlas."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
sys.path.append(str(Path(__file__).parent))
import slice_gate as r7
from threshold_assets import read, FILES, check


def geometry(path):
    d,c=read(path)
    raw=path.read_bytes()
    data=raw[28+int.from_bytes(raw[12:16],'little'):]
    prim=d['meshes'][0]['primitives']
    parts={}
    for p in prim:
        mat=d['materials'][p['material']]
        ix=r7.array(d,data,p['indices'],'indices').reshape(-1,3)
        parts[mat['name']]=[r7.array(d,data,p['attributes'][k],k)[ix].astype(float)
                            for k in ['POSITION','NORMAL','TEXCOORD_0','TANGENT']]
    sub=deepcopy(d)
    if len(prim)==4:
        sub['meshes'][0]['primitives'].pop()
    stats=r7.inspect(sub,data,[1.275409,.11435,2.220674],512)
    check(stats['tangent']==3 and stats['stretched']==8 and not stats['flat'],'retained R7')
    return d,c,parts,stats


def seams(x,uv,pixels):
    # Compare bilinear encoded base colour on each side of a UV seam at matched 3D points.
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
            take.append(np.stack([np.linspace(*a,19)[1:-1],np.linspace(*b,19)[1:-1]]))
    coords=np.stack(take)*pixels.shape[1::-1]-.5
    y=pixels@[.2126,.7152,.0722]
    values=map_coordinates(y,coords[...,[1,0]].transpose(3,0,1,2),order=1,mode='nearest')
    err=abs(values[:,0]-values[:,1])
    return dict(edges=len(take),samples=err.size,delta_p50_p95_max=np.percentile(err,[50,95,100]).round(3).tolist())


def footprint(x,uv,im):
    e=x[:,1:]-x[:,:1]
    normal=np.cross(e[:,0],e[:,1])
    axis=np.argmax(abs(normal),axis=1)
    extents={}
    charts=[]
    for k in range(3):
        for sign in (-1,1):
            ids=(axis==k)&(normal[:,k]*sign>0)
            pts=uv[ids].reshape(-1,2)*im.shape[1::-1]
            check(ids.sum()==18,'chart membership')
            lo,hi=pts.min(0),pts.max(0)
            extents['XYZ'[k]+str(sign)]=(hi-lo).round(3).tolist()
            charts.append((lo,hi))
    gaps=np.array([max(np.maximum(a-d,c-b)) for i,(a,b) in enumerate(charts) for c,d in charts[i+1:]])
    du=(uv[:,1:]-uv[:,:1])*im.shape[1::-1]
    metric=np.linalg.cholesky(e@e.transpose(0,2,1))
    sv=np.linalg.svd(np.linalg.solve(metric,du),compute_uv=False)
    check(np.min(sv)>0 and (sv[:,0]/sv[:,1]).max()<1.2,'UV singular or stretched')
    return dict(bounds_px=extents,overlapping_chart_boxes=int((gaps<0).sum()),gap_min_px=round(float(gaps.min()),3),
                texels_per_m_p05_p50_p95=np.percentile(np.sqrt(sv.prod(1)),[5,50,95]).round(3).tolist(),
                max_stretch=round(float((sv[:,0]/sv[:,1]).max()),4),seams=seams(x,uv,im))


def verify_iron(stream):
    x,n,u,t=stream
    du=u[:,1:]-u[:,:1]
    du[:,:,1]*=-1  # V in Blender is 1 - glTF V.
    basis=np.linalg.solve(du,x[:,1:]-x[:,:1])
    signed=(np.cross(n,t[:,:,:3])*basis[:,1:2]).sum(2)*t[:,:,3]
    check((signed>0).all(),'iron tangent sign')


def audit(root,repair,model):
    name=FILES['Leaf']
    src=root/'input'/'models'/name
    check(sha256(src.read_bytes()).hexdigest()=='480c854b3d8e2fbd1e3df12748b5148e149cc0dc3be83df10b00e01a53728785','R18 source')
    a,c,old,sa=geometry(src)
    fix,fc,repaired,sf=geometry(repair/'models'/name)
    d,b,parts,sb=geometry(model/'models'/name)
    for doc,blob,streams in [(fix,fc,repaired),(d,b,parts)]:
        check(all(doc[key][:len(a[key])]==a[key] for key in ['nodes','materials','textures','images','samplers']),'changed originals')
        for im in a['images']:
            k=im['bufferView']
            check(c[k]==blob[k],'changed original map')
        verify_iron(streams['M_IronForged'])
    def equal(x,y,count):
        check(all(np.array_equal(q,r) for q,r in zip(x[:count],y[:count])),'corner change')
    for key in old:
        equal(old[key],repaired[key],3 if key=='M_IronForged' else 4)
        if key!='M_OakWorn':
            equal(repaired[key],parts[key],4)
    xyz,n,uv,t=old['M_OakWorn']
    sel=(xyz[:,:,0].min(1)>.919)&(xyz[:,:,1].min(1)>1.042)&(xyz[:,:,1].max(1)<1.078)&(xyz[:,:,2].max(1)<-.0709)
    check(sel.sum()==108,'bar')
    bar=parts['M_VeyrOakBar']
    equal([s[~sel] for s in old['M_OakWorn']],parts['M_OakWorn'],4)
    equal([s[sel] for s in old['M_OakWorn']],bar,2)
    check(np.array_equal(t[sel],bar[3]),'oak basis')
    m=d['materials'][3]
    pbr=m['pbrMetallicRoughness']
    check(m['occlusionTexture']==pbr['metallicRoughnessTexture'],'AO slot')
    newmaps={}
    for role,ref in [('N',m['normalTexture']),('ORM',m['occlusionTexture']),('BC',pbr['baseColorTexture'])]:
        rec=d['images'][d['textures'][ref['index']]['source']]
        check(rec['name']=='T_VeyrOakBar_'+role and rec['mimeType']=='image/png','texture role')
        data=b[rec['bufferView']]
        check(data==(model/'textures'/(rec['name']+'.png')).read_bytes(),'external map')
        im=Image.open(BytesIO(data))
        check(im.size==(1024,512) and im.mode=='RGB','map size')
        newmaps[role]=np.asarray(im)
    check(newmaps['ORM'][:,:,2].max()==0 and newmaps['ORM'][:,:,1].std()>5,'roughness or metal')
    normal=newmaps['N']/127.5-1
    check(np.min(normal[:,:,2])>.8 and abs(np.linalg.norm(normal,axis=2)-1).max()<.008,'normal length')
    original=np.asarray(Image.open(BytesIO(c[a['images'][2]['bufferView']])))
    before=footprint(xyz[sel],uv[sel],original)
    after=footprint(bar[0],bar[2],newmaps['BC'])
    check(before['overlapping_chart_boxes']==15 and after['gap_min_px']>=12,'atlas separation')
    return dict(A=before,B=after,gate_R7_A=sa,gate_R7_repair=sf,gate_R7_B_without_new_bar=sb,
                triangles=sb['triangles']+len(bar[0]),bar_triangles=len(bar[0]),
                bar_roughness_p05_p50_p95=np.percentile(newmaps['ORM'][:,:,1],[5,50,95]).tolist())


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True))
