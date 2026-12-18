"""Private R19. Derive a continuous oak field for the six surfaces of the R18 bar."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates
sys.path.append(str(Path(__file__).parent))
from threshold_assets import AXIS, FILES, check, islands, read, write, preview

PINS={'Frame':'8cea2ee3bebd4c6e71a81c6284d69355174d9691d09e3c3f798c05a635d09902',
      'Leaf':'480c854b3d8e2fbd1e3df12748b5148e149cc0dc3be83df10b00e01a53728785',
      'Clip':'c7682f544d48ca32688dc7dcb700a474ce55958498ee7fd28586eaafc4bb3a6f'}
CLIP='Veyr_open_review.glb'
LABEL='M_VeyrOakBar'
SIZE=np.array([1024,512])
SCALE=3.
# Axis number, sign, centre in texels. The projection axes match the original tangent directions.
LAYOUT=[(1,1,459,67),(1,-1,459,198),(2,1,459,323),(2,-1,459,442),
        (0,-1,965,67),(0,1,965,198)]


def partition(d,c):
    x,n,u,t=[np.frombuffer(c[i],'<f4').copy().reshape(-1,j) for i,j in enumerate([3,3,2,4])]
    tri=np.frombuffer(c[4],'<u2').copy().reshape(-1,3)
    p=1000*(x[:,[0,2,1]]*[1,-1,1]+AXIS-[.43,-.042,1.06])
    [faces,ids],=[(f,k) for f,k in islands(x,tri) if
                   np.allclose([p[k].min(0),p[k].max(0)],[[-150,-15,-17.5],[150,15,17.5]],atol=.0003)]
    sel=np.zeros(len(tri),bool)
    sel[faces]=1
    check((len(ids),len(faces))==(96,108),'unexpected bar')
    return (x,n,u,t),tri,sel,ids,p


def charts(p,tri):
    """Project the existing six bevel charts. Keep all original corners, triangles and seams."""
    a,b,c=p[tri].transpose((1,0,2))
    n=np.cross(b-a,c-a)
    dominant=np.argmax(abs(n),axis=1)
    uv=np.full((len(p),2),np.nan)
    for axis,sign,u,v in LAYOUT:
        subset=(dominant==axis)&(n[:,axis]*sign>0)
        ids=np.unique(tri[subset])
        check(subset.sum()==18 and len(ids)==16 and np.isnan(uv[ids]).all(),'shared chart')
        q=p[ids][:,[[1,2],[0,2],[0,1]][axis]]*[1,-1]
        uv[ids]=([u,v]+q*SCALE)/SIZE
    check(np.isfinite(uv).all() and uv.min()>0 and uv.max()<1,'atlas range')
    return uv.astype('<f4')


def raster(p,tri,uv):
    """Pixel-centre barycentric sampling on the actual bevels, including narrow corners."""
    width,height=SIZE
    points=np.zeros((height,width,3))
    mask=np.zeros((height,width),bool)
    for ids in tri:
        a,b,c=uv[ids]*SIZE-.5
        lo=np.ceil(np.minimum(np.minimum(a,b),c)).astype(int)
        hi=np.floor(np.maximum(np.maximum(a,b),c)).astype(int)
        y,x=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
        k=(np.stack([x,y],axis=-1)-a)@np.linalg.inv(np.array([b-a,c-a]))
        inside=(k.min(-1)>=-1e-8)&(k.sum(-1)<=1+1e-8)
        x,y=x[inside],y[inside]
        points[y,x]=p[ids[0]]+k[inside]@(p[ids[1:]]-p[ids[0]])
        mask[y,x]=True
    nearest=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    return points[mask],mask,tuple(nearest)


def oak(p):
    """Physical axes in millimetres. Tree centre and longitudinal disturbance are shared across seams."""
    x,y,z=p.T
    rng=np.random.default_rng(190418)
    def noise(u,v,w):
        data=rng.standard_normal((67,39,41),dtype=np.float32)
        return map_coordinates(data,[u,v,w],order=1,mode='grid-wrap').astype(float)*1.78
    def saturate(v):
        return np.clip(v,0,1)
    def smooth(a,b,v):
        t=saturate((v-a)/(b-a))
        return t*t*(3-2*t)
    def gauss(v):
        return np.exp(-v*v)
    # A slow crook in the cut and two small disturbances in the fibres.
    q=x+.7*np.sin(z*.26+y*.09)
    y0=y+32+1.35*np.sin(q*.016)+.004*q+.18*np.sin(.07*x+.17*z)
    z0=z+22+.90*np.cos(.022*q)-.006*q+.15*np.sin(.085*q-.11*y)
    z0+=2.6*gauss((x+44)/16)*gauss((z-7)/7)+1.4*gauss((x-76)/24)*gauss((z+14)/6)
    y0+=2.2*gauss((x+40)/21)*gauss((y-10)/10)
    r=np.hypot(y0,z0)
    angle=np.arctan2(z0,y0)
    r+=.34*np.sin(6.7*angle+r*.41)+.078*noise(x/17,y0/3,z0/3)
    phase=r/2.63+.28*np.sin(.65*r)+.5*np.sin(.19*r)
    ring=phase-np.floor(phase)
    early=gauss((ring-.22)/.126)
    line=gauss((ring-.115)/.062)
    medulla=gauss((np.sin(angle*64+.58*np.sin(r*.58)))/.23)
    fine=noise(x/7,y0/.32,z0/.32)
    pores=saturate((noise(x/14,y0/.41,z0/.38)-.30)*.95)*early
    vessels=saturate((fine-.87)*.87)
    fleck=noise(x/3.3,y0/.64,z0/.68)
    strand=noise(x/24,y0/1.53,z0/1.6)
    patch=noise(x/43,y/17,z/16)
    dust=noise(x/.42,y/.45,z/.39)
    # Darkened contact on the wood next to both forged saddles.
    edge=np.maximum(abs(y)-11.5,abs(z)-14)
    rounded=smooth(.3,3.55,edge)
    worn=(1-rounded)*.58+smooth(148,150,abs(x))*.30
    grip=gauss((x+4)/64)*smooth(2,14,y)
    contact=np.minimum(abs(x+111),abs(x-101))
    stain=gauss((contact-9)/8)*(1+.18*strand)*smooth(-11,6,y+abs(z)*.42)
    end=smooth(148.2,149.98,abs(x))
    crosscut=np.sin((z+y*.29+np.sin(.7*y)*.14)*7.9)*end
    split=gauss((z+4.4+.22*y+.24*np.sin(y*.5+x*.4))/.29)*smooth(125,149,x+1.8*fleck)
    split*=smooth(-6,13,y)
    intensity=(.060*patch+.049*strand+.025*fleck+.036*fine+.019*dust+.051*medulla
               -.105*early-.068*line-.255*pores-.079*vessels+.072*worn
               -.142*stain-.115*end+.016*crosscut-.36*split+.039*grip)
    color=np.array([162,126,91])[None,:]*(1+intensity[:,None])
    color+=np.array([-2,2,6])[None,:]*(1+.73*patch+.32*fleck)[:,None]
    rough=np.clip(.68+.045*strand+.026*dust+.14*pores-.11*worn-.129*grip+.079*stain+.063*end,.37,.94)
    ao=np.clip(1-.12*pores-.18*split-.13*stain-.035*vessels,.53,1)
    height=(.026*strand+.011*fleck+.011*fine+.006*dust-.038*early-.105*pores
            -.065*vessels+.015*medulla-.157*split+.008*crosscut)*(1-.32*grip)
    return color,np.stack([ao,rough,0*ao],axis=-1)*255,height


def bake(coords,mask,nearest):
    bc,orm,h=oak(coords)
    def pad(values):
        layer=np.zeros((*mask.shape,*values.shape[1:]),dtype=values.dtype)
        layer[mask]=values
        return layer[nearest]
    # OpenGL +Y is the opposite of the image row direction. Scale from mm/texel.
    dy,dx=np.gradient(pad(h)*SCALE)
    normal=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    raw={}
    for role,values in [('N',127.5*(1+normal[mask])),('ORM',orm),('BC',bc)]:
        stream=BytesIO()
        Image.fromarray(pad(np.rint(values).clip(0,255).astype('uint8'))).save(stream,format='PNG',compress_level=6)
        raw[role]=stream.getvalue()
    return raw


def revise(src,dst):
    d,c=read(src,PINS['Leaf'])
    streams,idx,sel,ids,world=partition(d,c)
    table=np.full(len(world),-1)
    table[ids]=np.arange(len(ids))
    tri=table[idx[sel]]
    local=world[ids]
    uv=charts(local,tri)
    parts=bake(*raster(local,tri,uv))
    prim=d['meshes'][0]['primitives'][0]
    extra=deepcopy(prim)
    extra['material']=len(d['materials'])
    d['meshes'][0]['primitives'].append(extra)
    def column(a,v):
        a['count']=len(v)
        if 'min' in a:
            a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        c[a['bufferView']]=v.tobytes()
    # Pure positive axis scaling/translation of each original chart keeps the original TBN.
    other,remap=np.unique(idx[~sel].ravel(),return_inverse=True)
    for k,j in enumerate(['POSITION','NORMAL','TEXCOORD_0','TANGENT','indices']):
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
            extra['attributes'][j]=len(d['accessors'])
            column(base,streams[k][other])
            column(nxt,uv if k==2 else streams[k][ids])
        d['accessors'].append(nxt)
    material=deepcopy(d['materials'][0])
    material['name']=LABEL
    m=len(d['textures'])
    for item in (material,material['pbrMetallicRoughness']):
        for key,obj in item.items():
            if key.endswith('Texture'):
                obj['index']+=m
    d['materials'].append(material)
    for role,payload in parts.items():
        d['textures'].append(dict(sampler=0,source=len(d['images'])))
        d['images'].append(dict(bufferView=len(c),mimeType='image/png',name='T_VeyrOakBar_'+role))
        d['bufferViews'].append(dict(buffer=0,byteOffset=0,byteLength=len(payload)))
        c.append(payload)
    write(dst,d,c)
    return parts


def main(root,out):
    check(not out.exists() and root not in out.parents and
          not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external output')
    source=root/'input'/'models'
    for k,f in [('Frame',FILES['Frame']),('Leaf',FILES['Leaf']),('Clip',CLIP)]:
        read(source/f,PINS[k])
    models=out/'models'
    models.mkdir(parents=True)
    frame=FILES['Frame']
    shutil.copyfile(source/frame,models/frame)
    maps=revise(source/FILES['Leaf'],models/FILES['Leaf'])
    preview(models)
    (out/'textures').mkdir()
    for role,data in maps.items():
        (out/'textures'/('T_VeyrOakBar_'+role+'.png')).write_bytes(data)
    print(json.dumps({f.name:sha256(f.read_bytes()).hexdigest() for f in sorted(out.glob('*/*'))},sort_keys=True,indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','out'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    main(**vars(cli.parse_args()))
