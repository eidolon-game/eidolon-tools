"""Cross-check the R3 staging hypothesis against the actual re-imported Veyr door."""
import itertools
from pathlib import Path
import math
import sys
import json
from hashlib import sha256
import runpy

import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0,str(Path(__file__).parent))
from threshold_blender import tree,load,check,AXIS,FILES

src,assets,proof=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
def verified(path,digest):
    check(sha256(path.read_bytes()).hexdigest()==digest,'input drift: '+path.name)
    return path

fit=runpy.run_path(str(verified(proof/'veyr_fit.py','05b2aea9722a5a19ca2d1d7d2e22496ecc809b6e833d6bf08885925dd99490c3')))
ref=json.loads(verified(src/'R3.json','821320b173481829643b1b6b2dab9065697c8d52aefb3ce64690fa4ffbb636ba').read_text())
scene=runpy.run_path(str(verified(src/'game/scripts/create_valdris_prologue.py',fit['PINS']['scripts/create_valdris_prologue.py'])))
scene['validate']()
(center,size)=scene['VOLUMES']['house']
anchor=tuple(ref['marker_cm'])
check(anchor==scene['ANCHORS']['veyr_reveal_door'],'marker')
bpy.ops.wm.read_factory_settings(use_empty=True)
frame,leaf=(load(assets/FILES[k]) for k in ('Frame','Leaf'))
frame_tree=tree(frame,Matrix.Identity(4))
angles=list(range(91))
mats=[Matrix.Translation(AXIS) @ Matrix.Rotation(math.radians(-i),4,'Z') for i in angles]
last=tree(leaf,mats[-1])
xy_radius=100*max(v.co.xy.length for v in leaf.data.vertices)
right=100*max(v.co.x for v in frame.data.vertices)
radius,half=42,96
def mark_test(revised):
    # R3 local (depth,lateral,z) maps to Blender (X=lateral,Y=depth,Z=z).
    ox,oy,_=ref['origin_cm']
    if revised: ox-=30
    def world(p):
        return [ox+p[1],oy-p[0],p[2]]
    stop=-195 if revised else -100
    marks=[(stop+x,y) for x,y in itertools.product(range(-10,11),range(-15,16))]
    edge=center[0]+size[0]/2-ox-right
    bound=min(math.dist((y,x),(100*AXIS[0],100*AXIS[1])) for x,y in marks)-xy_radius-radius
    reach=max(math.dist(world((*p,half)),anchor) for p in marks)
    # A horizontal sphere through the centre proves intrusion. A negative result alone
    # cannot prove clearance. The conservative full radial bound covers all swing angles.
    hits=[]
    for i,m in enumerate(mats):
        point=Vector((0,stop/100,half/100))
        _,_,_,dist=tree(leaf,m).find_nearest(point)
        if dist<radius/100:
            hits.append(i)
    shots={}
    for name,(cam,b,lens) in fit['SHOTS'].items():
        lateral=fit['NEW_OFFSETS'][name]
        if revised and name=='H2': lateral=-lateral
        a=(cam[0],lateral,cam[2])
        def local(v):
            return Vector((v[1],v[0],v[2]))/100
        d=local(b)-local(a)
        blocked=[label for label,t in [('frame',frame_tree),('leaf',last)]
                 if t.ray_cast(local(a),d.normalized(),d.length)[0] is not None]
        worst=min(fit['gap'](a,b,m,radius,half) for m in marks)
        shots[name]=dict(camera=world(a),target=world(b),mm=lens,blocked_at_90=blocked,ray_gap_cm=worst)
    return dict(origin=[ox,oy,0],foot=world((stop,0,0)),samples=len(marks),max_reach_cm=reach,
                right_facade_cm=edge,lower_bound_radial_cm=bound,centre_intrusion_samples=hits,shots=shots)

old,new=mark_test(False),mark_test(True)
check(old['centre_intrusion_samples'] and old['right_facade_cm']<0,'missing negative control')
check(new['max_reach_cm']<ref['max_range_cm'] and new['right_facade_cm']>0 and
      new['lower_bound_radial_cm']>0 and not new['centre_intrusion_samples'],'new mark')
check(all(not s['blocked_at_90'] and s['ray_gap_cm']>0 for s in new['shots'].values()),'camera')
print('R10_MARKS '+json.dumps(dict(R3=old,proposed=new,swing_radius_cm=xy_radius,
                                 status='LAB_ONLY',unreal='NOT_RUN'),sort_keys=True))
