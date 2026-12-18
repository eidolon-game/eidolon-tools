"""Measure UV repetition at fixed physical points on the actual leaf triangles."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
import slice_gate as r7
import threshold_assets as gl
from threshold_assets import check
from oak_front import PIN,LABEL,PREFIX,SUFFIXES,SIZE


def scan(path,pin=None):
    doc,blobs=gl.read(path,pin)
    raw=path.read_bytes()
    data=raw[28+int.from_bytes(raw[12:16],'little'):]
    prim=doc['meshes'][0]['primitives']
    parts={}
    for p in prim:
        mat=doc['materials'][p['material']]
        ix=r7.array(doc,data,p['indices'],'indices').reshape(-1,3)
        parts[mat['name']]=np.concatenate([r7.array(doc,data,p['attributes'][k],k)[ix].astype(float)
                                              for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT')],axis=2)
    sub=deepcopy(doc)
    if len(prim)==4:
        sub['meshes'][0]['primitives'].pop()
    stats=r7.inspect(sub,data,[1.275409,.11435,2.220674],512)
    check(stats['tangent']==3 and not stats['stretched'] and not stats['flat'],'R7 retained')
    return doc,blobs,parts,stats


def read_maps(d,c,folder,size=SIZE):
    for image in d['images']:
        ext='.png' if image['mimeType']=='image/png' else '.jpg'
        check((folder/'textures'/(image['name']+ext)).read_bytes()==c[image['bufferView']],'external texture')
    mats=d['materials']
    front=mats[-1]
    check(front['name']==LABEL and len(mats)==4,'front material')
    pbr=front['pbrMetallicRoughness']
    slots=(front['normalTexture'],front['occlusionTexture'],pbr['baseColorTexture'])
    check(slots[1]==pbr['metallicRoughnessTexture'],'ORM')
    images={}
    for role,ref in zip(SUFFIXES,slots):
        tex=d['textures'][ref['index']]
        im=d['images'][tex['source']]
        check(im['name']==PREFIX+role and tex['sampler']==0 and ref.get('texCoord',0)==0,'PBR roles')
        with Image.open(BytesIO(c[im['bufferView']])) as img:
            check(img.format=='PNG' and img.size==tuple(size) and img.mode=='RGB','PNG')
            images[role]=np.asarray(img)
    check(not images['ORM'][:,:,2].any(),'metallic oak')
    normal=images['N'].astype('f')/127.5-1
    check((normal[:,:,2]>0).all() and np.abs(np.linalg.norm(normal,axis=2)-1).max()<.008,'normal length')
    return images['BC']


def xyz(stream):
    return stream[:,:,[0,2,1]]*[1,-1,1]+gl.AXIS


def front_mask(stream):
    p=xyz(stream)
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    return (p[:,:,1].max(1)<-.085)&(np.argmax(abs(n),axis=1)==1)&(n[:,1]<0)


def sample(im,uv):
    coords=(uv*im.shape[1::-1]-.5).T[::-1]
    rgb=np.array([map_coordinates(im[:,:,k],coords,order=1,mode='grid-wrap',output=float) for k in range(3)])
    return np.array([.2126,.7152,.0722])@rgb


def region_uv(faces,query):
    # Evaluate UV at the requested XZ via barycentrics on the imported mesh.
    p=xyz(faces)[:,:,[0,2]]
    result=np.full((len(query),2),np.nan)
    rhs=np.c_[query,np.ones(len(query))]
    for tri,uv in zip(p,faces[:,:,6:8]):
        abc=rhs@np.linalg.inv(np.c_[tri,np.ones(3)])
        inside=abc.min(1)>=-1.e-6
        result[inside]=abc[inside]@uv
    check(np.isfinite(result).all(),'off board')
    return result


def repeat(front,im,max_ratio=2):
    e=front[:,1:,:3]-front[:,:1,:3]
    du=(front[:,1:,6:8]-front[:,:1,6:8])*im.shape[1::-1]
    sv=np.linalg.svd(np.linalg.solve(np.linalg.cholesky(e@e.transpose(0,2,1)),du),compute_uv=False)
    check(sv.min()>0 and (sv[:,0]/sv[:,1]).max()<max_ratio,'front distortion')
    bounds=[]
    per=[]
    for lo,hi in zip([-.64,-.356,-.125,.136,.378],[-.356,-.125,.136,.378,.64]):
        x=xyz(front)[:,:,0].mean(1)
        faces=front[(x>lo)&(x<hi)]
        check(len(faces)==18,'five fronts')
        p=xyz(faces)[:,:,0]
        u,v=np.meshgrid(np.linspace(p.min()+.015,p.max()-.015,71),np.linspace(.08,1.19,227))
        xy=np.c_[u.ravel(),v.ravel()]
        uv=region_uv(faces,np.vstack([xy,xy+[0,1]]))
        a,b=np.split(sample(im,uv),2)
        per.append(dict(pairs=len(a),correlation=round(float(np.corrcoef(a,b)[0,1]),5),
                        mae=round(float(abs(a-b).mean()),4)))
        pts=faces[:,:,6:8].reshape(-1,2)*im.shape[1::-1]
        bounds.append((pts.min(0),pts.max(0)))
    gaps=[max(np.maximum(a-d,c-b)) for i,(a,b) in enumerate(bounds) for c,d in bounds[i+1:]]
    return dict(pairs=sum(p['pairs'] for p in per),boards=per,
                mean_correlation=round(float(np.mean([p['correlation'] for p in per])),5),
                max_stretch=round(float((sv[:,0]/sv[:,1]).max()),5),
                min_chart_gap=round(float(min(gaps)),3),
                texels_m_p05_p50_p95=np.percentile(np.sqrt(sv.prod(1)),[5,50,95]).round(3).tolist())


def seams(front,rest,image,original):
    def edges(data):
        result={}
        for tri in data:
            for i,j in [(0,1),(1,2),(2,0)]:
                if tuple(tri[i,:3])>tuple(tri[j,:3]):
                    i,j=j,i
                result[(tuple(tri[i,:3]),tuple(tri[j,:3]))]=tri[[i,j],6:8]
        return result
    a,b=edges(front),edges(rest)
    shared=sorted(set(a).intersection(b))
    check(len(shared)==60,'wood edges')
    def coords(data):
        return np.vstack([np.linspace(*data[e],131)[1:-1] for e in shared])
    diff=abs(sample(image,coords(a))-sample(original,coords(b)))
    return dict(edges=len(shared),samples=len(diff),jump_p50_p95_max=np.percentile(diff,[50,95,100]).round(3).tolist())


def levels(image,side,front,other):
    # Approximate a matched physical footprint (front at ~3.2x the old
    # density). Use a box in encoded RGB for diagnosis, no UE sampler claim.
    levels=[]
    def smaller(m):
        h,w=m.shape[:2]
        return m.reshape(h//2,2,w//2,2,3).mean(axis=(1,3),dtype='f')
    for level in range(6):
        if level:
            image=smaller(image)
        if level>2:
            side=smaller(side)
        s=seams(front,other,image,side)
        s.update(front_level=level,side_level=max(level-2,0))
        levels.append(s)
    return levels


def audit(root,out):
    base=root/'input'
    leaf=gl.FILES['Leaf']
    old,c,a,sa=scan(base/'models'/leaf,PIN)
    new,b,parts,sb=scan(out/'models'/leaf)
    for k in ['nodes','materials','textures','images','samplers']:
        check(old[k]==new[k][:len(old[k])],'original '+k)
    for im in old['images']:
        index=im['bufferView']
        check(c[index]==b[index],'original map')
    image=read_maps(new,b,out)
    with Image.open(base/'textures'/'T_OakWorn_BC.jpg') as im:
        original=np.asarray(im)
    for k in ['M_IronForged','M_Ceramic']:
        check(np.array_equal(a[k],parts[k]),'changed '+k)
    sel=front_mask(a['M_OakWorn'])
    check(sel.sum()==90,'front selection')
    other=a['M_OakWorn'][~sel]
    check(np.array_equal(other,parts['M_OakWorn']),'other oak')
    before=a['M_OakWorn'][sel]
    after=parts[LABEL]
    check(np.array_equal(before[:,:,:6],after[:,:,:6]) and np.array_equal(before[:,:,8:],after[:,:,8:]),'front geometry or frame')
    check(np.all((after[:,:,6:8]>0)&(after[:,:,6:8]<1)),'atlas range')
    uv=after[:,1:,6:8]-after[:,:1,6:8]
    uv[:,:,1]*=-1
    basis=np.linalg.solve(uv,after[:,1:,:3]-after[:,:1,:3])
    signed=(np.cross(after[:,:,3:6],after[:,:,8:11])*basis[:,1:2]).sum(2)*after[:,:,11]
    check((signed>0).all(),'front tangent sign')
    report={}
    for tag,obj,front,pixels,stats in [('A',base,before,original,sa),('B',out,after,image,sb)]:
        path=obj/'models'/leaf
        data=repeat(front,pixels)
        data.update(seams=seams(front,other,pixels,original),sha256=sha256(path.read_bytes()).hexdigest(),
                    bytes=path.stat().st_size,r7_square_primitives=stats)
        report[tag]=data
    check(report['A']['mean_correlation']>.95,'expected metre repeat')
    check(max(abs(q['correlation']) for q in report['B']['boards'])<.30,'1m repeat')
    check(report['B']['min_chart_gap']>=28,'chart gap')
    report['mips']=levels(image,original,after,other)
    check(report['B']['seams']['jump_p50_p95_max'][1]<report['A']['seams']['jump_p50_p95_max'][1],'bevel continuity')
    return report


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
