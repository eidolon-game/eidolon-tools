"""Measure intervening azimuths and identify the first surface on the central ray."""
from pathlib import Path
import math,json,sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_visibility import measure,BAND,SHOTS
from leech_readback import extract,xyz,fresh
from leech_rig import load,check,sha256

def probe(src):
    part,faces,tri,data=extract(load(src))
    scene=fresh(src)
    body=bpy.data.objects['MortarLeech']
    rows=[]
    band_tri=faces[BAND]
    ids=np.where((tri[:,0]>=part[BAND].start)&(tri[:,0]<part[BAND].stop))[0]
    start,stop=int(ids.min()),int(ids.max()+1)
    check(np.array_equal(tri[start:stop],band_tri),'band index')
    vid,ix=np.unique(band_tri.ravel(),return_inverse=True)
    for f in range(60,71):
        scene.frame_set(f)
        v=xyz(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        total=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
        band=BVHTree.FromPolygons(v[vid].tolist(),ix.reshape(-1,3).tolist(),all_triangles=True)
        for degrees in range(-30,31,3):
            a=math.radians(degrees)
            eye=np.array([2.97*math.sin(a),-2.97*math.cos(a),1.56])
            view=(tuple(eye),SHOTS['game'][1],18)
            hit=total.ray_cast(eye,v[vid].mean(0)-eye)[2]
            label=next(k for k,r in part.items() if r.start<=tri[hit][0]<r.stop)
            r=measure(view,v,total,band,band_tri,start,stop)
            rows.append(dict(frame=f,angle=degrees,first=label,**r))
    counts={a:min(r['pixels'] for r in rows if r['angle']==a) for a in range(-30,31,3)}
    visible=[r for r in rows if r['pixels']]
    return dict(sha256=sha256(src.read_bytes()).hexdigest(),resolution=[1920,1080],samples=len(rows),
                zero=len(rows)-len(visible),below100=sum(r['pixels']<100 for r in rows),minimum_by_angle=counts,rows=rows)

if __name__=='__main__':
    args=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
    for source,dest in zip(args[::2],args[1::2],strict=True):
        report=probe(source)
        print(report['minimum_by_angle'],report['zero'],report['below100'])
        with dest.open('x') as out:json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
