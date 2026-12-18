from pathlib import Path
from hashlib import sha256
import bpy,sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from threshold_assets import read,write,check,islands
from veyr_fbx import geometry

NAME='SM_Abyss001_CombatGate'
FBX='034c9b0d6950f56615e20f6abe3391aa21749a5bdd8a8626b344bcccb8b6aef6'
GLB='9c5f50f41ef3eb02532c39f54e2c6104cbb3c1763ded51e499930d8f052a2bb7'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source(root):
    folder=root/'input'
    d,c=read(folder/'models'/(NAME+'.glb'),GLB)
    check(digest(folder/'models'/(NAME+'.fbx'))==FBX,'FBX input drift')
    for im in d['images']:
        check((folder/'textures'/(im['name']+'.jpg')).read_bytes()==c[im['bufferView']],'reference map')
    return d,c


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.suffix=='.glb':
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
    return bpy.data.objects[NAME]


def parts(obj):
    x,_,_,names=geometry(obj)
    x*=1000
    tri=np.arange(len(x)).reshape(-1,3)
    boards=[]
    heads=[]
    for faces,k in islands(x.round(3),tri):
        lo,hi=x[k].min(0),x[k].max(0)
        if names[faces[0]]=='M_OakDamp' and lo[2]>285 and hi[2]<1230 and hi[2]>1200:
            boards.append((lo[0],hi[0],faces))
        if names[faces[0]]=='M_IronCorroded' and abs(lo[2]-734)<.01 and abs(hi[2]-766)<.01:
            check(len(faces)==28 and abs(hi[0]-lo[0]-32)<.01,'stud shape')
            heads.append(((lo[0]+hi[0])/2,int(np.sign(lo[1])),min(abs(lo[1]),abs(hi[1])),faces))
    check(len(boards)==6 and len(heads)==10,'gate pieces')
    boards.sort()
    body=[f for _,_,fs in boards for f in fs]
    tree=BVHTree.FromPolygons(x.tolist(),tri[body].tolist(),all_triangles=True)
    return sorted(heads,key=lambda q:(q[1],q[0])),boards,tree,x,tri


def pitch(boards):
    # 16 head radius + 6 bevel + 3 reserve for the hand-hewn edges.
    shifts,pitches=np.mgrid[-60:60.5:.5,190:301:.5]
    positions=shifts[...,None]+pitches[...,None]*np.arange(-2,3)
    margin=np.maximum.reduce([np.minimum(positions-lo,hi-positions) for lo,hi,_ in boards])
    cost=np.sum((positions-247.5*np.arange(-2,3))**2,axis=-1)
    cost[margin.min(-1)<25]=np.inf
    idx=np.unravel_index(cost.argmin(),cost.shape)
    check(np.isfinite(cost[idx]),'no regular pitch')
    return positions[idx],dict(shift_mm=float(shifts[idx]),pitch_mm=float(pitches[idx]),
             min_board_margin_mm=round(float(margin[idx].min()),4),trials=int(cost.size))


def depth(tree,x,side,z):
    hit=tree.ray_cast((float(x),side*135.,float(z)),(0,-side,0),135)[0]
    return np.nan if hit is None else hit.y*side


def revise(root,out):
    d,c=source(root)
    heads,boards,tree,_,_=parts(load(root/'input/models'/(NAME+'.glb')))
    xs,stats=pitch(boards)
    p=next(p for p in d['meshes'][0]['primitives'] if d['materials'][p['material']]['name']=='M_IronCorroded')
    acc=d['accessors'][p['attributes']['POSITION']]
    v=np.frombuffer(c[acc['bufferView']],dtype='<f4').copy().reshape(-1,3)
    idx=np.frombuffer(c[d['accessors'][p['indices']]['bufferView']],dtype='<u2').reshape(-1,3)
    xyz=v[:,[0,2,1]]*[1000,-1000,1000]
    changed=[]
    for fs,k in islands(xyz,idx):
        lo,hi=xyz[k].min(0),xyz[k].max(0)
        if abs(lo[2]-734)>.01 or abs(hi[2]-766)>.01:
            continue
        x=(lo[0]+hi[0])/2
        side=int(np.sign(lo[1]))
        slot=round(x/247.5)+2
        check(len(fs)==28 and 0<=slot<5 and abs((slot-2)*247.5-x)<.01,'source head')
        target=xs[slot]
        sample=[depth(tree,target+16*np.cos(a),side,750+16*np.sin(a)) for a in np.arange(8)*np.pi/4]
        check(np.isfinite(sample).all(),'rim unsupported')
        seat=round(min(sample)-.25,3)
        v[k,0]+=(target-x)*.001
        v[k,2]-=side*(seat-45)*.001
        changed.append([side,slot,round(float(x),3),float(target),float(seat)])
    check(len(changed)==10 and len(set(tuple(r[:2]) for r in changed))==10,'ten heads')
    c[acc['bufferView']]=v.tobytes()
    check(np.allclose(acc['min'],v.min(0)) and np.allclose(acc['max'],v.max(0)),'bounds changed')
    check(not out.exists() and root not in out.parents and not any(
          (p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external path')
    model=out/'models'/(NAME+'.glb')
    model.parent.mkdir(parents=True)
    write(model,d,c)
    print('R20_BUILD '+json.dumps(dict(**stats,heads=sorted(changed),sha256=digest(model)),sort_keys=True))


if __name__=='__main__':
    revise(*(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]))
