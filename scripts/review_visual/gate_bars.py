"""Private R25. Unroll the lateral faces of the seven gate bars on the original maps."""
from pathlib import Path
from hashlib import sha256
import sys
import json
import numpy as np
from threshold_assets import read,write,check,islands

NAME='SM_Abyss001_CombatGate'
GLB='6b52991fef78301b0e6abeca652bd20c3a2d27f328fd45a56cd6d0fbebc25631'
FBX='92d9b6201510ba9005f6d989488418bf3f2b9db6a22c36872d28abb7f440bb28'


def source(root):
    folder=root/'input'
    d,c=read(folder/'models'/(NAME+'.glb'),GLB)
    check(sha256((folder/'models'/(NAME+'.fbx')).read_bytes()).hexdigest()==FBX,'FBX input drift')
    for im in d['images']:
        check((folder/'textures'/(im['name']+'.jpg')).read_bytes()==c[im['bufferView']],'reference map')
    return d,c


def streams(d,c):
    p=d['meshes'][0]['primitives'][2]
    check(d['materials'][p['material']]['name']=='M_IronCorroded','iron')
    def arr(key,width,dtype='<f4'):
        a=d['accessors'][p['indices'] if key=='indices' else p['attributes'][key]]
        return np.frombuffer(c[a['bufferView']],dtype).reshape(-1,width)
    x=arr('POSITION',3)[:,[0,2,1]]*[1000,-1000,1000]
    return x,arr('indices',3,'<u2'),arr('TEXCOORD_0',2).copy(),arr('TANGENT',4).copy()


def bars(x,idx):
    result=[]
    for faces,ids in islands(x,idx):
        lo,hi=x[ids].min(0),x[ids].max(0)
        if abs(lo[2]-1330)>.01 or abs(hi[2]-2170)>.01:
            continue
        check(len(faces)==28 and np.allclose((hi-lo)[:2],38,atol=.001),'profile')
        side=np.asarray(faces)[np.ptp(x[idx[faces],2],axis=1)>1]
        k=np.unique(idx[side])
        check(len(k)==32 and len(side)==16,'bar side')
        result.append((float((hi[0]+lo[0])*.5),side,k))
    result.sort(key=lambda t:t[0])
    check(len(result)==7 and np.allclose([t[0] for t in result],np.linspace(-520,520,7),atol=.001),'bars')
    return result


def mapdata(folder):
    from PIL import Image
    result=[]
    for role in ['BC','ORM','N']:
        with Image.open(folder/'textures'/('T_IronCorroded_'+role+'.jpg')) as im:
            check(im.size==(512,512) and im.mode=='RGB','iron image')
            result.append(np.asarray(im,dtype='f')/255)
    return np.dstack(result)


def bilinear(im,u,v):
    # glTF coordinates expressed in texels, origin at the top left.
    x,y=u-.5,v-.5
    i,j=np.floor(x).astype('i'),np.floor(y).astype('i')
    a,b=(x-i)[...,None],(y-j)[...,None]
    def row(j):
        return im[j%512,i%512]*(1-a)+im[j%512,(i+1)%512]*a
    return row(j)*(1-b)+row(j+1)*b


def revise(root,out):
    d,c=source(root)
    x,idx,uv,t=streams(d,c)
    report=[]
    for cx,side,k in bars(x,idx):
        # Front phase 0, right 2, rear 4, left 6. Keep the two front faces.
        phase=np.rint(np.arctan2(x[k,0]-cx,-x[k,1])*4/np.pi).astype(int)%8
        check(set(phase)==set(range(8)),'octagon')
        mid=uv[k[phase==0],1].astype(float)
        front=uv[k[phase==1],1].astype(float)
        check(np.ptp(mid)<1e-6 and np.ptp(front)>.026,'reference chart')
        # Two charts meet on the left and right ridges. Each side facet
        # spans one physical chord. Shift the rear by six texels along U
        # to break exact reflected repeats, sharing the shift over two facets.
        chord=2*.019*np.sin(np.pi/8)
        v=np.array([mid.mean(),front.min(),front.min()-chord,front.min(),
                    mid.mean(),front.max(),front.max()+chord,front.max()])
        shift=np.array([0,0,3,6,6,6,3,0],dtype=float)/512
        uv[k,0]+=shift[phase]
        uv[k,1]=v[phase]
        check(np.allclose(t[k,:3],[0,1,0]),'longitudinal tangent')
        # Increasing Blender V travels left-to-right on both visible halves.
        # The two chart halves have opposite handedness.
        front_ids=set()
        back_ids=set()
        for f in side:
            tri=idx[f]
            front_half=x[tri,1].mean()<0
            (front_ids if front_half else back_ids).update(tri)
            t[tri,3]=-1 if front_half else 1
        check(not front_ids.intersection(back_ids),'frame split')
        report.append(dict(centre_mm=round(cx,3),chord_mm=round(chord*1000,6),
                           rear_shift_texels=6))
    for key,buffer in [('TEXCOORD_0',uv),('TANGENT',t)]:
        acc=d['meshes'][0]['primitives'][2]['attributes'][key]
        c[d['accessors'][acc]['bufferView']]=buffer.astype('<f4').tobytes()
    check(not out.exists() and root not in out.parents and not any(
          (p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external path')
    path=out/'models'/(NAME+'.glb')
    path.parent.mkdir(parents=True)
    write(path,d,c)
    return dict(bars=report,sha256=sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    print(json.dumps(revise(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True))
