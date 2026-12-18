"""Read the pinned abyss_001 graybox generator without spawning actors or loading Unreal."""
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import json
from hashlib import sha256
import sys
import numpy as np


def check(ok,why):
    if not ok:
        raise ValueError(why)


def capture(game):
    path=game/'scripts/create_first_descent_floor.py'
    check(sha256(path.read_bytes()).hexdigest()=='eb06999a06fca3533fc5b9437bede71285545d05263b39cb651e1a1d7fb2c2c4','generator')
    spec=importlib.util.spec_from_file_location('offline_map',path)
    g=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    check(sha256(g.LAYOUT_PATH.read_bytes()).hexdigest()=='6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf','layout')
    lights,markers,solids={},{},{}
    def box(label,center,size,movable=False):
        if not label.startswith(('floor_','ceiling_')):
            solids[label]=np.array(center)+np.array([[-.5],[.5]])*np.array(size)
    def spawn(kind,label,center):
        if kind!='light':
            markers[label]=list(center)
            return
        data=lights[label]=dict(position=list(center))
        return SimpleNamespace(get_component_by_class=lambda cls:SimpleNamespace(
            set_mobility=lambda value:data.update(mobility=value),set_editor_property=data.__setitem__))
    sim=SimpleNamespace(TargetPoint='target',PlayerStart='start',PointLight='light',
            PointLightComponent='component',ComponentMobility=SimpleNamespace(MOVABLE='MOVABLE'),log=lambda *_:None)
    g.create_graybox=lambda *_:(SimpleNamespace(save_map=lambda *_:True),None,spawn,box)
    layout,cells,gate=g.read_layout()
    g.build_map(sim,layout,cells,gate)
    check(len(lights)==6 and all(item['intensity']==1600 and item['attenuation_radius']==700 and
          item['mobility']=='MOVABLE' for item in lights.values()),'generator defaults')
    return lights,markers,solids,sorted(c for c in cells if c[0]<gate[0])


def visible(points,source,solids):
    # Slab intersection on the finite source-receiver segment, including faces.
    d=source-points
    parallel=abs(d)<1e-10
    inv=1/np.where(parallel,1,d)
    live=np.ones(len(points),bool)
    for lo,hi in solids.values():
        u,v=(lo-points)*inv,(hi-points)*inv
        start=np.max(np.where(parallel,-np.inf,np.minimum(u,v)),axis=1)
        end=np.min(np.where(parallel,np.inf,np.maximum(u,v)),axis=1)
        outside=(parallel&((points<lo)|(points>hi))).any(axis=1)
        live&=outside|(start>end)|(end<0)|(start>1)
    return live


def reachable(points,light,solids):
    source=np.array(light['position'])
    in_range=np.linalg.norm(source-points,axis=1)<light['attenuation_radius']
    in_range[in_range]=visible(points[in_range],source,solids)
    return in_range


def envelope(solids):
    """Exact boundary of the union of equal-height wall boxes, without CSG tolerances."""
    from collections import Counter
    boxes=[box for name,box in solids.items() if name.startswith('wall_')]
    check(all(np.array_equal(b[:,2],[0,300]) for b in boxes),'wall height')
    xy=np.concatenate(boxes)
    xs,ys=(np.unique(axis) for axis in xy[:,:2].T)
    counts=np.zeros((len(xs)-1,len(ys)-1),int)
    for (x,y,_),(u,v,_) in boxes:
        i,j=np.searchsorted(xs,[x,u])
        k,l=np.searchsorted(ys,[y,v])
        counts[i:j,k:l]+=1
    vertices={}
    faces=[]
    def index(i,j,z):
        return vertices.setdefault((float(xs[i]),float(ys[j]),300*z),len(vertices))
    def filled(i,j):
        return 0<=i<counts.shape[0] and 0<=j<counts.shape[1] and counts[i,j]>0
    for i,j in zip(*np.where(counts)):
        ring=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        floor,top=([index(a,b,z) for a,b in ring] for z in [0,1])
        faces.extend([floor[::-1],top])
        for k,near in enumerate([(i,j-1),(i+1,j),(i,j+1),(i-1,j)]):
            if not filled(*near):
                l=(k+1)%4
                faces.append([floor[k],floor[l],top[l],top[k]])
    edges=Counter((a,b) for face in faces for a,b in zip(face,face[1:]+face[:1]))
    check(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()),'non-manifold wall')
    v=np.array(list(vertices))
    # Divergence theorem on outward quads, compared to the exact planar partition.
    a,b,c,d=v[np.array(faces)].transpose(1,0,2)
    volume=(np.cross(b-a,c-a)*a).sum()/3
    area=np.outer(np.diff(xs),np.diff(ys))
    check(abs(volume-300*area[counts>0].sum())<1e-5,'volume')
    stats=dict(boxes=len(boxes),overlap_tiles=int((counts>1).sum()),volume_m3=volume/1e6,
               excess_box_volume_m3=300*(area*np.maximum(counts-1,0)).sum()/1e6,
               boundary_quads=len(faces),vertices=len(vertices))
    return v,faces,stats


def candidate(a):
    original=a['light_secret']
    check(original['position']==[1300,1300,260],'unexpected baseline light')
    return dict(a,light_secret=dict(original,position=[1460,1120,260]))


def samples(cells,solids,step,offset):
    check(200%step==0 and 0<offset<step,'grid')
    pts=np.array([(200*i+x,200*j+y,0.) for i,j in cells
                  for x in range(offset,200,step) for y in range(offset,200,step)])
    keep=np.ones(len(pts),bool)
    for lo,hi in solids.values():
        keep&=np.linalg.norm(np.maximum(0,np.maximum(lo-pts,pts-hi)),axis=1)>=42
    return pts[keep]


def coverage(points,lights,solids):
    return np.column_stack([reachable(points,v,solids) for v in lights.values()])


def compare(points,a,b,w):
    old,new=(coverage(points,lights,w) for lights in (a,b))
    before=~old.any(axis=1)
    after=~new.any(axis=1)
    picked=list(a).index('light_secret')
    reach=np.linalg.norm(points[before]-b['light_secret']['position'],axis=1)
    return dict(n=len(points),miss_A=int(before.sum()),miss_B=int(after.sum()),
        newly_missed=int((after&~before).sum()),
        secret_A=int(old[:,picked].sum()),secret_B=int(new[:,picked].sum()),
        previous_secret_lost=int((old[:,picked]&~new[:,picked]).sum()),
        worst_new_distance_cm=round(float(reach.max()),3) if len(reach) else None)


def measure(root):
    a,m,w,c=capture(root/'input/game')
    b=candidate(a)
    check(m['secret_alcove']==[1300,1300,0] and len(c)==40,'markers')
    check(sha256((root/'input/game/Source/Eidolon/EidolonCharacter.cpp').read_bytes()).hexdigest()==
        'eaefe6d34e1bd7f8d42e5e33bca43dfa7e2808a2ecf20deaa4f834c979dead06','capsule')
    v,f,stats=envelope(w)
    samples10=samples(c,w,10,5)
    results={}
    for height in (0,42,90,150):
        pts=samples10.copy()
        pts[:,2]=height
        results[str(height)]=compare(pts,a,b,w)
    alt=compare(samples(c,w,10,2),a,b,w)
    open_gate=compare(samples10,a,b,{name:value for name,value in w.items() if name!='abyss_001_combat_gate'})
    corridor=samples10[(samples10[:,0]>=600)&(samples10[:,0]<1000)]
    corridor_results=compare(corridor,a,b,w)
    centers=np.array([[1100,1100,0],[1900,1100,0]],float)
    rays={}
    for key,source in (('encounter',a['light_encounter']),('original',a['light_secret']),('new',b['light_secret'])):
        xyz=np.array(source['position'])
        rays[key]=[dict(distance_cm=round(float(np.linalg.norm(p-xyz)),3),
                   blockers=[name for name,box in w.items() if not visible(p[None,:],xyz,{name:box})[0]])
                   for p in centers]
    for row in [*results.values(),alt,open_gate]:
        check(row['miss_A']>0 and row['miss_B']==0 and row['newly_missed']==0,'coverage regression')
    check(results['0']['miss_A']==289 and results['0']['n']==12505,'reference')
    check(corridor_results['miss_A']==0,'approach coverage')
    check(not coverage(centers,a,w).any() and coverage(centers,b,w).any(1).all(),'witnesses')
    return dict(source=a,proposed=b,markers=m,box_union=stats,grid_cm=10,offset_cm=5,
                grid_by_height_cm=results,offset2_floor=alt,open_gate_same_points=open_gate,
                approach_floor=corridor_results,centers_cm=centers.tolist(),rays=rays,unreal='NOT_RUN')


if __name__=='__main__':
    print(json.dumps(measure(Path(sys.argv[1]).resolve()),indent=2,allow_nan=False))
