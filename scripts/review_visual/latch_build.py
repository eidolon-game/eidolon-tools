"""R18. Seat the isolated inner bar on the R10 leaf and add two retaining bands."""
from pathlib import Path
from hashlib import sha256
import shutil
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))
from veyr_fbx import NAMES, PINS, AXIS, check, load_fbx, export

FBX=['0949d892b727b53b0bf5621d40548c84a8cdd40672cb22694eed47d165929ffe',
     '7ef03618a09a85bb19c549fbf1b44ca9514c172cd5389a0dbe4073ded503bd96']
CLIP='Veyr_open_review.glb'
STATIONS=(319,531)


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def inputs(root):
    scripts=root/'offline'
    check(digest(scripts/'threshold_assets.py')=='7f5fe8fe59fbc2492fcc6ab7f8ce0842001a0ba993c3e748e1b440388e8356b7','R10 helper')
    sys.path.append(str(scripts))
    import threshold_assets as gl
    src=root/'input'/'models'
    check(digest(src/CLIP)=='d7858b4c2d51e5f2f68a5989fa7a619df02cd972d25026e97a0c42bcd809470e','clip')
    for i,name in enumerate(NAMES):
        check(digest(src/(name+'.fbx'))==FBX[i],'FBX input')
        d,c=gl.read(src/(name+'.glb'),PINS[i][1])
        for im in d['images']:
            check((src.parent/'textures'/(im['name']+'.jpg')).read_bytes()==c[im['bufferView']],'texture drift')
    return gl


def brackets(gl):
    """Sweep a chamfered section around the oak. Construction in millimetres."""
    rows=[]
    def face(p,q,r,uv):
        xyz=np.array([p,q,r],float)
        normal=gl.unit(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))
        tex=np.array(uv)/204+offset
        t,b=np.linalg.solve(tex[1:]-tex[0],xyz[1:]-xyz[0])
        t=gl.unit(t)
        sign=np.sign(np.cross(normal,t)@b)
        def native(a):
            return a[0],a[2],-a[1]
        for v,(u,w) in zip(xyz,tex):
            rows.append([*native(v*.001-AXIS),*native(normal),u,w,*native(t),sign])
    def strip(first,last,d0,d1,uu):
        for i in range(len(first)):
            j=(i+1)%len(first)
            a,b,c,d=first[i],first[j],last[j],last[i]
            u,v=uu[i:i+2]
            face(a,b,c,[(u,d0),(v,d0),(v,d1)])
            face(a,c,d,[(u,d0),(v,d1),(u,d1)])
    def cap(points,uv,reverse):
        order=list(range(len(points)))
        if reverse:
            order.reverse()
        for i in range(1,len(order)-1):
            ids=[order[0],order[i],order[i+1]]
            face(*points[ids],uv[ids])
    for cx in STATIONS:
        offset=np.array([.59,.07] if cx==319 else [.21,.18])
        # Flat rear lands slightly keyed into the uneven board. Half-thickness 2.5.
        half=[(-54.5,-59,0,9),(-54.5,-55,0,12),(-54.5,-26,0,12),
              (-53.9,-23.7,30,12),(-52.15,-21.95,60,12),(-49.85,-21.35,90,12),
              (-29.65,-21.35,90,12),(-27.15,-20.68,60,12),(-25.32,-18.85,30,12),
              (-24.65,-16.35,0,12)]
        last=None
        travel=0
        for y,z,a,w in half+[(y,-z,-a,w) for y,z,a,w in half[::-1]]:
            ang=np.deg2rad(a)
            xy=np.array([(-w,-1.5),(-w+1,-2.5),(w-1,-2.5),(w,-1.5),
                         (w,1.5),(w-1,2.5),(-w+1,2.5),(-w,1.5)])
            ring=np.array([[cx+u,y+v*np.cos(ang),1060+z-v*np.sin(ang)] for u,v in xy])
            if last is None:
                cap(ring,xy,True)
            else:
                end=travel+np.linalg.norm(ring.mean(0)-last.mean(0))
                strip(last,ring,travel,end,[0,1.4,23.4,24.8,27.8,29.2,51.2,52.6,55.6])
                travel=end
            last=ring
        cap(last,xy,False)
        # Through the flange into wood, low peened heads on the room side.
        angle=np.arange(12)*np.pi/6
        for z in [1018,1102]:
            offset=offset+[.094,.201]
            climb=0
            last=None
            for y,r in [(-63,3.2),(-52.2,3.2),(-51.8,6),(-50.5,6),(-49,4.7),(-48.4,2.7)]:
                xy=np.column_stack([r*np.cos(angle),r*np.sin(angle)])
                ring=np.array([[cx+u,y,z-v] for u,v in xy])
                if last is None:
                    cap(ring,xy,True)
                else:
                    end=climb+np.hypot(y-y0,r-r0)
                    strip(last,ring,climb,end,np.linspace(0,30,13))
                    climb=end
                last,y0,r0=ring,y,r
            cap(last,xy,False)
    return np.array(rows,dtype='<f4')


def revise(gl,source,target):
    d,chunks=gl.read(source,PINS[1][1])
    [wood]=[p for p in d['meshes'][0]['primitives'] if d['materials'][p['material']]['name']=='M_OakWorn']
    pos=d['accessors'][wood['attributes']['POSITION']]
    v=np.frombuffer(chunks[pos['bufferView']],dtype='<f4').copy().reshape(-1,3)
    tri=np.frombuffer(chunks[d['accessors'][wood['indices']]['bufferView']],dtype='<u2').reshape(-1,3)
    x=v[:,[0,2,1]]*[1,-1,1]+AXIS
    [ids]=[k for f,k in gl.islands(x,tri) if len(f)==108 and
           np.allclose([x[k].min(0),x[k].max(0)],[[.28,-.03,1.0425],[.58,0,1.0775]],atol=1e-6)]
    v[ids,2]+=.027
    chunks[pos['bufferView']]=v.tobytes()
    pos.update(min=v.min(0).tolist(),max=v.max(0).tolist())
    acc,verts,tri=gl.iron(d,chunks)
    new=brackets(gl)
    unique,idx=np.unique(new,axis=0,return_inverse=True)
    rows=np.vstack([verts,unique])
    check(len(rows)<65536,'index overflow')
    indices=np.concatenate([tri.ravel(),len(verts)+idx.ravel()]).astype('<u2')
    for a,col in zip(acc,[*np.split(rows,[3,6,8],axis=1),indices],strict=True):
        a['count']=len(col)
        if 'min' in a:
            a.update(min=col.min(0).tolist(),max=col.max(0).tolist())
        chunks[a['bufferView']]=col.tobytes()
    gl.write(target,d,chunks)


def fresh(root,out):
    check(not out.exists() and root not in out.parents and
          not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'new external output required')
    out.mkdir(parents=True)


def build(root,out):
    gl=inputs(root)
    src=root/'input'/'models'
    _,boxes=load_fbx(src/(NAMES[1]+'.fbx'))
    fresh(root,out)
    models=out/'models'
    models.mkdir()
    shutil.copytree(src.parent/'textures',out/'textures')
    for suffix in ('.glb','.fbx'):
        shutil.copyfile(src/(NAMES[0]+suffix),models/(NAMES[0]+suffix))
    leaf=NAMES[1]+'.glb'
    revise(gl,src/leaf,models/leaf)
    gl.preview(models)
    export(out,out,NAMES[1],boxes)
    print('R18',digest(models/leaf),digest(models/CLIP))


if __name__=='__main__':
    build(*(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]))
