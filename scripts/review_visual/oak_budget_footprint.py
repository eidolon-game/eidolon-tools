"""Estimate local texel footprints on visible faces. No simulated engine sampling."""
from pathlib import Path
import sys
import json
from hashlib import sha256
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from oak_front_camera import SHOTS
from threshold_assets import check
from threshold_blender import load


def describe(sizes):
    major,minor=sizes.T
    check((minor>0).all(),'collapsed footprint')
    def stats(x):
        return np.percentile(x,[5,50,95]).round(4).tolist()
    report=dict(rays=len(minor),major_texels=stats(major),minor_texels=stats(minor),
                aspect=stats(major/minor))
    for cap in (1,4,8):
        scale=np.maximum(1,np.maximum(major/cap,minor))
        report['lod_proxy_'+str(cap)]=stats(np.log2(scale))
    return report


def trace(folder):
    source=folder/'models'/'Veyr_open_review.glb'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=60
    load(source)
    parts=[o for o in s.objects if o.type=='MESH']
    check(len(parts)==2,'leaf and frame')
    report=dict(sha256=sha256(source.read_bytes()).hexdigest())
    for view,(camera,aim,mm,frame) in SHOTS.items():
        s.frame_set(frame)
        xyz,indices,charts=[],[],{}
        for o in parts:
            m=o.data
            for f in m.polygons:
                if o.name=='Veyr_leaf' and m.materials[f.material_index].name=='M_VeyrOakFront':
                    charts[len(indices)]=[m.uv_layers.active.data[i].uv[:] for i in f.loop_indices]
                indices.append(tuple(i+len(xyz) for i in f.vertices))
            xyz.extend(o.matrix_world@v.co for v in m.vertices)
        check(len(charts)==90,'fronts')
        tree=BVHTree.FromPolygons(xyz,indices,all_triangles=True)
        origin=Vector(camera)
        forward=(Vector(aim)-origin).normalized()
        right=forward.cross(Vector((0,0,1))).normalized()
        up=right.cross(forward)
        step=np.asarray([right,-up])*36/(1152*mm)
        yy,xx=np.mgrid[4:648:8,4:1152:8]
        rays=forward[:]+(xx.ravel()[:,None]-575.5)*step[0]+(yy.ravel()[:,None]-323.5)*step[1]
        hits=[tree.ray_cast(origin,Vector(v))[2] for v in rays]
        rows=[i for i,f in enumerate(hits) if f in charts]
        check(len(rows)>4000,'too few samples')
        v=rays[rows]
        tri=np.array(xyz)[[indices[hits[i]] for i in rows]]
        uv=np.array([charts[hits[i]] for i in rows])
        p=tri[:,1:]-tri[:,:1]
        n=np.cross(p[:,0],p[:,1])
        dot=(n*v).sum(axis=1)
        t=(n*(tri[:,0]-camera)).sum(axis=1)/dot
        # Derivative of the ray-plane intersection with respect to screen pixels.
        dw=t[:,None,None]*(step[None,:,:]-((n@step.T)/dot[:,None])[:,:,None]*v[:,None,:])
        jac=dw@np.linalg.pinv(p)@(uv[:,1:]-uv[:,:1])
        check((t>0).all() and np.isfinite(jac).all(),'ray derivative')
        # Numerical independent cross-check using +/- 1/100 pixel on the same plane.
        for axis in (0,1):
            def hit(sgn):
                d=v+sgn*.01*step[axis]
                return d*((n*(tri[:,0]-camera)).sum(axis=1)/(n*d).sum(axis=1))[:,None]
            check(abs((hit(1)-hit(-1))/.02-dw[:,axis]).max()<1.e-7,'dP')
        dims=[im.size[:] for im in bpy.data.images if im.name.startswith('T_VeyrOakFront_')]
        check(len(dims)==3 and len(set(tuple(d) for d in dims))==1,'texture sizes')
        report['size_wh']=dims[0]
        report[view]=describe(np.linalg.svd(jac*dims[0],compute_uv=False))
    return report


if __name__=='__main__':
    a,b=(trace(Path(s).resolve()) for s in sys.argv[sys.argv.index('--')+1:])
    check(tuple(a['size_wh'])==(4096,2048) and tuple(b['size_wh'])==(1024,2048),'A/B')
    check(all(a[name]['rays']==b[name]['rays'] for name in SHOTS),'coverage')
    print('R24_FOOTPRINT '+json.dumps(dict(A=a,B=b),sort_keys=True,allow_nan=False))
