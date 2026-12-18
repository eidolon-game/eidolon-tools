"""Measure the exposed red filament band in two independent approach views via real rays."""
import sys
import json
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_rig import load,check
from leech_readback import extract,xyz,fresh
from leech_camera import SHOTS

BAND='Filament vulnerability band'


def measure(view,positions,full,isolated,band_tri,start,stop):
    eye,target,lens=view
    eye=Vector(eye)
    x,y,z=(Vector(c) for c in (Vector(target)-eye).to_track_quat('-Z','Y').to_matrix().transposed())
    # Column vectors of camera transform.
    rel=positions[np.unique(band_tri)]-eye
    depth=-rel@z
    scale=1920*lens/36
    check((depth>0).all(),'behind eye')
    u=960+scale*(rel@x)/depth
    v=540+scale*(rel@y)/depth
    x0=max(int(np.floor(u.min())),0)
    y0=max(int(np.floor(v.min())),0)
    x1=min(int(np.ceil(u.max())),1920)
    y1=min(int(np.ceil(v.max())),1080)
    total=0
    count=0
    for j in range(y0,y1):
        row=-z+y*((j+.5-540)/scale)
        for i in range(x0,x1):
            ray=row+x*((i+.5-960)/scale)
            if isolated.ray_cast(eye,ray)[2] is None:
                continue
            total+=1
            hit=full.ray_cast(eye,ray)[2]
            count+=int(hit is not None and start<=hit<stop)
    check(total>0,'band out of frame')
    return dict(pixels=count,isolated=total,fraction=round(count/total,5))


def audit(path):
    part,faces,tri,data=extract(load(path))
    scene=fresh(path)
    body=bpy.data.objects['MortarLeech']
    rows={}
    band_tri=faces[BAND]
    ids=np.where((tri[:,0]>=part[BAND].start)&(tri[:,0]<part[BAND].stop))[0]
    start,stop=int(ids.min()),int(ids.max()+1)
    check(np.array_equal(tri[start:stop],band_tri),'band index')
    vid,ix=np.unique(band_tri.ravel(),return_inverse=True)
    views=dict(game=SHOTS['game'],other=((-1.57,-2.52,1.56),SHOTS['game'][1],18),
               control=((0,-2.97,1.56),SHOTS['game'][1],18))
    for f in range(145):
        scene.frame_set(f)
        v=xyz(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        total=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
        band=BVHTree.FromPolygons(v[vid].tolist(),ix.reshape(-1,3).tolist(),all_triangles=True)
        rows[f]={label:measure(view,v,total,band,band_tri,start,stop) for label,view in views.items()}
    check(rows[0]==rows[144],'closure')
    return dict(views=views,band=BAND,resolution=[1920,1080],frames=rows)


if __name__=='__main__':
    src,out=(Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:])
    check(not out.exists() and not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in out.parents),'fresh file')
    with out.open('x') as stream:
        json.dump(audit(src),stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write('\n')
