"""Measure the shipped triangle soups. Millimetres in the closed door's frame."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import ConvexHull
import slice_gate as r7
from strap_gate import survey,verify_iron
import threshold_assets as gl
from threshold_assets import check
from rivet_model import LEAF


def scan(path,pin=None):
    doc,blobs=gl.read(path,pin)
    raw=path.read_bytes()
    data=raw[28+int.from_bytes(raw[12:16],'little'):]
    report=r7.inspect(doc,data,[1.275409,.11435,2.220674],512)
    check(report['tangent']==3 and report['images']==9 and report['findings']==['UV_SPREAD'],'R7')
    acc,v,t=gl.iron(doc,blobs)
    report.update(sha256=sha256(raw).hexdigest(),bytes=len(raw),
                  vertices=sum(doc['accessors'][p['attributes']['POSITION']]['count']
                               for p in doc['meshes'][0]['primitives']))
    keep=[b for i,b in enumerate(blobs) if i not in {a['bufferView'] for a in acc}]
    info={k:doc[k] for k in ('scenes','nodes','meshes','materials','textures','images','samplers')}
    return report,v[t].astype(float),keep,info


def cross(u,v):
    return u[0]*v[1]-u[1]*v[0]


def clip(points,triangle):
    # Intersect the convex seat boundary with each supporting triangle.
    # This avoids inferring contact from the centre alone.
    for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
        if len(points)<3:
            return []
        keep=[]
        for p,q in zip(points,np.roll(points,-1,axis=0)):
            u,v=cross(b-a,p-a),cross(b-a,q-a)
            if u>=0:
                keep.append(p)
            if (u>=0)!=(v>=0):
                keep.append(p+(q-p)*u/(u-v))
        points=np.array(keep)
    return points


def area(p):
    return abs(sum(cross(a,b) for a,b in zip(p,np.roll(p,-1,axis=0))))/2


def measurements(base,plate):
    # Each support face has an affine depth function. The extrema occur at
    # vertices of the clipped polygon, including the plate's internal diagonal.
    points=base[:,[0,2]]
    rim=points[ConvexHull(points).vertices]
    covered=0.
    separation=[]
    check(np.ptp(base[:,1])<.0002,'flat seat')
    for face in plate:
        xz=face[:,[0,2]]
        foot=clip(rim,xz)
        if len(foot)<3 or area(foot)<1.e-9:
            continue
        abc=np.linalg.solve(np.c_[xz,np.ones(3)],face[:,1])
        separation.extend(np.c_[foot,np.ones(len(foot))]@abc-base[0,1])
        covered+=area(foot)
    check(covered>0 and covered<=area(rim)+1.e-6,'plate intersection')
    return dict(outside_mm2=round(float(max(0,area(rim)-covered)),6),
                rim_vertices=len(rim),base_mm2=round(float(area(rim)),4),
                gap_min_mm=round(float(min(separation)),6),gap_max_mm=round(float(max(separation)),6))


def closed(tris):
    # Count directed edges after exact position welding. UV seams have no
    # mechanical significance. A closed sphere-like shell has Euler number 2.
    pts,j=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    t=j.reshape(-1,3)
    edges=np.column_stack([t.ravel(),np.roll(t,-1,axis=1).ravel()])
    undirected,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    check(np.all(count==2) and len(pts)-len(undirected)+len(t)==2 and
          len(np.unique(edges,axis=0))==len(edges),'open shell')
    return pts


def inspect(soup,level):
    x=1000*(soup[:,:,[0,2,1]]*[1,-1,1]+gl.AXIS)
    mask=np.zeros(len(x),dtype=bool)
    stats=[]
    heads=[]
    for z,indices in zip([400,1900],survey(soup)):
        plate=x[indices]
        normals=np.cross(plate[:,1]-plate[:,0],plate[:,2]-plate[:,0])
        support=plate[normals[:,1]<-3000]
        check(len(support)==2,'support planes')
        for cx in [-520,-335,-150,35,220]:
            pick=np.all((abs(x[:,:,0]-cx)<8)&(abs(x[:,:,2]-z)<8)&(x[:,:,1]<-96.),axis=1)
            check(int(pick.sum())==[28,240,48][level],'head isolation')
            pts=closed(x[pick])
            base=pts[abs(pts[:,1]-pts[:,1].max())<.35]
            s=measurements(base,support)
            s.update(x_mm=cx,z_mm=z)
            if level:
                check(s['outside_mm2']<1.e-5,'overhang')
                check(-.35<s['gap_min_mm']<=s['gap_max_mm']<-.003,'seat')
                check(s['rim_vertices']==[0,20,8][level],'outline')
                check(np.linalg.norm(base[:,[0,2]].mean(0)-[cx,z])<.01,'centre')
            mask|=pick
            stats.append(s)
            heads.append(pts)
    verify_iron(np.split(soup,[3,6,8],axis=2))
    return soup[~mask],stats,heads


def projection(pts,origin,target,lens):
    vec=target-origin
    vec/=np.linalg.norm(vec)
    right=np.cross(vec,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,vec)
    rel=pts-origin
    depth=rel@vec
    check((depth>0).all(),'behind camera')
    return rel@np.array([right,up]).T/depth[:,None]*(1920*lens/36)


def hull_distance(p,q):
    # Directed distance between filled convex hulls in pixels.
    hull=ConvexHull(q)
    outside=(p@hull.equations[:,:2].T+hull.equations[:,2]>0).any(1)
    if not outside.any():
        return 0.
    a=q[hull.vertices]
    step=np.roll(a,-1,axis=0)-a
    vec=p[outside,None]-a[None]
    t=np.clip((vec*step).sum(2)/(step*step).sum(1),0,1)
    return float(np.linalg.norm(vec-t[:,:,None]*step,axis=2).min(1).max())


def projected(hi,lo):
    values={}
    for mm in [125,200,300,400,500,700,1000,1500,2000]:
        worst=0.
        for yaw in np.deg2rad([-60,-30,0,30,60]):
            for h,l in zip(hi,lo):
                target=(h.min(0)+h.max(0))/2
                eye=target+mm*np.array([np.sin(yaw),-np.cos(yaw),0])
                a,b=(projection(v,eye,target,18) for v in (h,l))
                worst=max(worst,hull_distance(a,b),hull_distance(b,a))
        values[str(mm)]=round(worst,4)
    check(max(v for k,v in values.items() if int(k)>=700)<2,'distant switch')
    return values


def audit(root,close,light):
    folders=[root/'input',close,light]
    result={}
    outlines=[]
    for level,(tag,folder) in enumerate(zip('ABC',folders)):
        data,v,channels,info=scan(folder/'models'/gl.FILES['Leaf'],None if level else LEAF)
        other,seats,heads=inspect(v,level)
        if level==0:
            previous=other,channels,info
            check(all(s['gap_min_mm']>0 for s in seats) and
                  sum(s['outside_mm2']>0 for s in seats)==2,'R21 source')
        else:
            check(np.array_equal(other,previous[0]),'other iron')
            check(channels==previous[1] and info==previous[2],'material or other geometry')
            for f in (folders[0]/'textures').iterdir():
                check(f.read_bytes()==(folder/'textures'/f.name).read_bytes(),'external map')
        data.update(seats=seats,other_iron=len(other))
        result[tag]=data
        outlines.append(heads)
    result['switch_px_1080p_90deg']=projected(*outlines[1:])
    result['unreal']='NOT_RUN'
    return result


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
