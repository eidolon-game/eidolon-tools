"""Private R23. Bake one continuous face per board on the R22 light leaf."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
import shutil
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
import threshold_assets as gl
from threshold_assets import check

PIN='89b6f583d01f66f19a6879d004ec5e8f60628ea9e4ace21797aa52a1fe60ed6f'
SIZE=np.array([4096,2048])
LABEL='M_VeyrOakFront'
PREFIX='T_VeyrOakFront_'
SUFFIXES=['N','ORM','BC']
SCALE=np.array([1.80,1.50])  # pixels per millimetre in longitudinal and cross-grain directions


def partition(c):
    streams=[np.frombuffer(c[i],'<f4').copy().reshape(-1,j) for i,j in enumerate([3,3,2,4])]
    tri=np.frombuffer(c[4],'<u2').copy().reshape(-1,3)
    p=1000*(streams[0][:,[0,2,1]]*[1,-1,1]+gl.AXIS)
    parts=[]
    for f,ids in gl.islands(p,tri):
        if np.ptp(p[ids,2])<2200:
            continue
        a,b,d=p[tri[f]].transpose((1,0,2))
        n=np.cross(b-a,d-a)
        select=(np.argmax(abs(n),axis=1)==1)&(n[:,1]<0)
        chosen=np.array(f)[select]
        pts=np.unique(tri[chosen])
        check(len(chosen)==18 and len(pts)==16,'front chart')
        parts.append((p[pts,0].mean(),chosen,pts))
    parts.sort(key=lambda t:t[0])
    check(len(parts)==5,'five front boards')
    selected=np.zeros(len(tri),bool)
    ids=np.concatenate([q[2] for q in parts])
    selected[np.concatenate([q[1] for q in parts])]=True
    check(not len(np.intersect1d(ids,tri[~selected])),'shared vertex')
    return streams,tri,p,parts,selected


def layout(p,parts):
    widths=[int(np.ceil(np.ptp(p[ids,0])*SCALE[1])) for _,_,ids in parts]
    gap=int((SIZE[1]-sum(widths))//10)
    check(gap>=15,'padding')
    v=int((SIZE[1]-sum(widths)-8*gap)//2)
    uv=np.zeros((len(p),2),dtype='<f4')
    regions=[]
    for i,(_,_,ids) in enumerate(parts):
        lo,hi=p[ids,0].min(),p[ids,0].max()
        uv[ids,0]=(.5+(p[ids,2]-1145)*SCALE[0]/SIZE[0])
        uv[ids,1]=(v+(hi-p[ids,0])*SCALE[1])/SIZE[1]
        regions.append((v-gap if i else 0,v+widths[i]+gap if i<4 else int(SIZE[1]),v,lo,hi))
        v+=widths[i]+2*gap
    return uv,regions


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def g(x):
    return np.exp(-x*x)


def field(i,region):
    # Independent deterministic cuts, in physical x,z coordinates. No source pixels.
    start,end,v,lo,hi=region
    x=(hi-(np.arange(start,end,dtype=np.float32)+.5-v)/SCALE[1])[:,None].astype('f')
    z=(1145+(np.arange(SIZE[0],dtype=np.float32)+.5-SIZE[0]/2)/SCALE[0])[None,:].astype('f')
    rng=np.random.default_rng(2317+163*i)
    def noise(u,w,sx,sz):
        lattice=rng.standard_normal((199,163),dtype='f')
        return 1.49*map_coordinates(lattice,np.broadcast_arrays(u/sx,w/sz),order=1,mode='grid-wrap')
    cloud=noise(x,z,42,183)
    mottled=noise(x,z,9,38)
    grit=rng.standard_normal((end-start,int(SIZE[0])),dtype='f')
    # Grain displacement around knots and a wandering saw cut.
    centre=(lo+hi)*.5
    grain=x-centre+4.3*np.sin(.007*z+.012*x+i)+1.08*noise(x,z,19,97)+.16*noise(x,z,3,20)
    depth=[49.,84.,61.,68.,92.][i]+4.5*np.sin(z*.0045+i)+.69*cloud
    knot=0.
    for fraction,level,radius in [
        [( .22,615,8),(.61,1520,13)],[(.65,1284,10)],[(.52,415,12),(.27,1960,6)],
        [(.29,958,8),(.72,1774,10),(.64,1920,4)],[(.75,1689,13),(.44,345,8),(.68,940,7)]][i]:
        a=(x-(lo+fraction*(hi-lo))+.25*mottled)/radius
        b=(z-level)/(1.46*radius)
        k=np.sqrt(a*a+b*b)
        grain+=radius*1.35*a*np.exp(-.32*(a*a+.51*b*b))
        knot+=g(k/.78)*(.76+.17*np.sin(k*17))+g((k-.95)/.12)*.38
    r=np.hypot(grain+[23,-69,55,-25,67][i],depth)
    cathedral=noise(r,z,7.8,280)
    streak=noise(grain,z,5.1,153)
    rate=2.82+.13*i
    phase=r/rate+.45*np.sin(.154*r)+.27*np.cos(.41*r)+.055*noise(grain,z,6,32)
    wave=2*np.pi*phase
    early=np.exp(2.4*(np.cos(wave)-1))
    vessel=noise(grain,z,.85,12)
    pores=np.clip((vessel-.08)*.90,0,1)*(.18+.82*early)
    strands=noise(grain,z,1.65,52)
    ray=noise(grain,z,3.8,1.04)
    flecks=np.clip((ray-1.6)*1.7,0,1)*np.clip(.46*strands+.38,0,1)
    edge=np.minimum(x-lo,hi-x)
    fade=smooth(2,9,edge)
    # Intermittent splits follow the same displaced longitudinal fibres.
    checkline=np.zeros_like(grain)
    for cross in np.linspace(-.46,.46,15):
        offset=cross*(hi-lo)+rng.uniform(-4,4)
        width=rng.uniform(.36,1.08)
        fissure=grain-offset+.27*mottled+.21*np.sin(z*.18+i)
        line=g(fissure/width)
        checkline+=line*smooth(-.21,.85,.66*strands+.54*mottled+.16*grit)
    # Partly worn bevels and split ends, no repeating decals.
    worn=(1-smooth(0,6.6,edge))*(.45+.32*mottled+.16*grit)
    split=np.zeros_like(grain)
    for k in range(7):
        a,b=rng.uniform(-.45,.45)*(hi-lo),rng.uniform(56,265)
        tail=z-35 if k%2 else 2255-z
        crack=grain-a+.16*mottled+.16*np.sin(tail*.39+i)
        split+=g(crack/(.46+.47*smooth(b,0,tail)))*smooth(b,0,tail+6*mottled)
    # Surface history follows the two existing tapered strips and pull ring.
    half=26.-21.85*np.clip((x+613)/917,0,1)
    reach=smooth(-627,-611,x)*smooth(318,302,x)
    iron=0.
    runoff=0.
    for level in (400,1900):
        dz=z-level
        iron+=reach*g((abs(dz)-half)/(6+.85*np.clip(mottled,-2,2)))
        below=-dz-half
        runoff+=reach*smooth(-4,7,below)*g(below/51)*np.clip(.31+.19*strands+.10*mottled,0,1)
    hand=g((x-460)/59)*g((z-1008)/104)
    rub=g((np.hypot(x-460,z-995)-54)/12)*smooth(1060,995,z)
    weather=smooth(290,35,z)*np.clip(.62+.15*cloud+.15*strands,0,1)
    tone=[.97,1.048,.99,.941,1.00][i]
    value=(tone+.082*cathedral+.071*streak+.048*cloud+.041*mottled+.060*strands+.045*vessel+.019*grit
           -.112*early-.26*pores+.17*flecks-.55*knot-.51*split+.16*worn-.44*checkline
           -.13*iron-.24*runoff-.09*hand+.19*rub-.21*weather)
    rgb=np.array([99,80,61],dtype='f')*value[:,:,None]
    rgb+=np.stack([8*runoff-2*weather,2*weather,5*weather-8*runoff],axis=-1)
    rough=np.clip(.725+.036*grit+.035*strands+.029*cloud+.124*pores-.075*worn+.10*checkline
                  -.122*hand-.084*rub+.039*iron+.035*weather,.36,.95)
    ao=np.clip(1-.17*pores-.19*checkline-.11*iron-.28*split-.16*knot,.42,1)
    height=(.070*strands+.052*vessel-.070*early-.205*pores+.018*grit-.27*checkline
            +.022*flecks-.25*knot-.32*split)*(.75+.25*fade)*(1-.37*hand)
    # x decreases down the image. Blender UV uses 1-V from glTF.
    dy,dx=np.gradient(gaussian_filter(height,.45),1/SCALE[1],1/SCALE[0])
    n=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    return [127.5*(1+n),255*np.stack([ao,rough,np.zeros_like(ao)],axis=-1),rgb]


def boundaries(streams,tri,sel,uv):
    # Evaluate the old side material only along shared physical edges.
    # Projection on the new face chart is local to the bevel and its gutter.
    def edges(faces):
        result={}
        for t in faces:
            for a,b in zip(t,np.roll(t,-1)):
                x,y=tuple(streams[0][a]),tuple(streams[0][b])
                result[(x,y) if x<y else (y,x)]=[a,b] if x<y else [b,a]
        return result
    outer=edges(tri[sel])
    sides=edges(tri[~sel])
    shared=sorted(set(outer).intersection(sides))
    check(len(shared)==60,'bevel edge pairing')
    distance=np.full(tuple(SIZE[::-1]),np.inf,dtype='f')
    controls=[]
    for edge in shared:
        a,b=uv[outer[edge]]*SIZE-.5
        lo=np.maximum(0,np.floor(np.minimum(a,b)-11)).astype(int)
        hi=np.minimum(SIZE,np.ceil(np.maximum(a,b)+12)).astype(int)
        y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
        d=b-a
        u=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d),0,1)
        radius=np.hypot(x-a[0]-u*d[0],y-a[1]-u*d[1]).astype('f')
        pick=(radius<10)&(radius<distance[y,x])
        iy,ix=y[pick],x[pick]
        distance[iy,ix]=radius[pick]
        s,t=streams[2][sides[edge]]
        controls.append((iy,ix,s+u[pick,None]*(t-s)))
    return distance,controls


def bridge(surface,source,control):
    distance,indices=control
    # Match the adjoining PBR sample at the boundary. Keep a short transition
    # inside each front, then use the procedural oak alone. Never borrow
    # tangent-space normals from a differently oriented side.
    source=np.asarray(source)
    raw=np.zeros_like(surface)
    for y,x,st in indices:
        coords=(st*source.shape[1::-1]-.5).T[::-1]
        for k in range(3):
            raw[y,x,k]=map_coordinates(source[:,:,k],coords,order=1,mode='grid-wrap')
    y,x=np.where(distance<10)
    factor=smooth(10,1.3,distance[y,x])[:,None]
    surface[y,x]=np.rint(surface[y,x]*(1-factor)+raw[y,x]*factor).astype('u1')


def bake(regions,control,folder,integrate=None):
    layers=np.empty((3,SIZE[1],SIZE[0],3),dtype='u1')
    for i,region in enumerate(regions):
        start,end=region[:2]
        for j,data in enumerate(field(i,region)):
            layers[j,start:end]=np.rint(data).clip(0,255).astype('u1')
    raw={}
    for role,layer in zip(SUFFIXES,layers):
        if role in ('BC','ORM'):
            with Image.open(folder/('T_OakWorn_'+role+'.jpg')) as base:
                bridge(layer,base,control)
        if role=='ORM':
            layer[:,:,2]=0
        if integrate is not None:
            layer=integrate(role,layer)
        stream=BytesIO()
        Image.fromarray(layer).save(stream,format='PNG',compress_level=4)
        raw[role]=stream.getvalue()
    return raw


def revise(root,out,integrate=None):
    src=root/'input'/'models'/gl.FILES['Leaf']
    d,c=gl.read(src,PIN)
    check(not out.exists() and root not in out.parents and not any(
          (p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external output')
    out.mkdir(parents=True)
    shutil.copytree(src.parent.parent/'textures',out/'textures')
    streams,idx,p,parts,sel=partition(c)
    uv,regions=layout(p,parts)
    payloads=bake(regions,boundaries(streams,idx,sel,uv),out/"textures",integrate)
    prim=d['meshes'][0]['primitives'][0]
    extra=deepcopy(prim)
    extra['material']=len(d['materials'])
    d['meshes'][0]['primitives'].append(extra)
    def column(a,v):
        a['count']=len(v)
        if 'min' in a:
            a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        c[a['bufferView']]=v.tobytes()
    ids,tri=np.unique(idx[sel].ravel(),return_inverse=True)
    other,remap=np.unique(idx[~sel].ravel(),return_inverse=True)
    for k,key in enumerate(['POSITION','NORMAL','TEXCOORD_0','TANGENT','indices']):
        base=d['accessors'][k]
        nxt=deepcopy(base)
        nxt['bufferView']=len(c)
        d['bufferViews'].append(deepcopy(d['bufferViews'][k]))
        c.append(b'')
        if k==4:
            extra['indices']=len(d['accessors'])
            column(base,remap.ravel().astype('<u2'))
            column(nxt,tri.ravel().astype('<u2'))
        else:
            extra['attributes'][key]=len(d['accessors'])
            column(base,streams[k][other])
            column(nxt,uv[ids] if k==2 else streams[k][ids])
        d['accessors'].append(nxt)
    material=deepcopy(d['materials'][0])
    material['name']=LABEL
    m=len(d['textures'])
    for item in (material,material['pbrMetallicRoughness']):
        for key,obj in item.items():
            if key.endswith('Texture'):
                obj['index']+=m
    d['materials'].append(material)
    for role,payload in payloads.items():
        d['textures'].append(dict(sampler=0,source=len(d['images'])))
        d['images'].append(dict(bufferView=len(c),mimeType='image/png',name=PREFIX+role))
        d['bufferViews'].append(dict(buffer=0,byteOffset=0,byteLength=len(payload)))
        c.append(payload)
        (out/'textures'/(PREFIX+role+'.png')).write_bytes(payload)
    models=out/'models'
    models.mkdir()
    for ext in ('.glb','.fbx'):
        name=Path(gl.FILES['Frame']).with_suffix(ext)
        shutil.copyfile(src.parent/name,models/name)
    gl.write(models/src.name,d,c)
    gl.preview(models)


if __name__=='__main__':
    revise(*(Path(s).resolve() for s in sys.argv[1:]))
