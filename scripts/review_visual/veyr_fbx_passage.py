"""Measure the straight passage through the visible pair with the leaf at -90°."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from veyr_fbx import AXIS,NAMES,check,geometry,load_fbx


def clip(triangles,bottom,top):
    # The extrema of a triangle clipped to a horizontal slab occur either at an
    # original vertex or at an edge crossing a clipping plane. Keep triangle ids.
    a=triangles.reshape(-1,3)
    b=np.roll(triangles,-1,axis=1).reshape(-1,3)
    rows=[np.flatnonzero((a[:,2]>=bottom)&(a[:,2]<=top))]
    xyz=[a[rows[0]]]
    for plane in {bottom,top}:
        idx=np.flatnonzero((a[:,2]-plane)*(b[:,2]-plane)<0)
        t=(plane-a[idx,2])/(b[idx,2]-a[idx,2])
        rows.append(idx)
        xyz.append(a[idx]+t[:,None]*(b[idx]-a[idx]))
    return np.concatenate(xyz),np.concatenate(rows)//3


def measure(models):
    result={}
    pair=[]
    for name in NAMES:
        mesh,_=load_fbx(models/(name+'.fbx'))
        xyz,_,_,materials=geometry(mesh)
        if name==NAMES[1]:
            xyz=xyz @ np.array([[0,-1,0],[1,0,0],[0,0,1]])+AXIS
        pair.append((xyz.reshape(-1,3,3),materials))
    for label,lo,hi in [('latch',1.06,1.06),('body_envelope',.04,1.96)]:
        for index,(tri,mats) in enumerate(pair):
            p,ids=clip(tri,lo,hi)
            def witness(sign):
                i=int((p[:,0]*sign).argmax())
                return dict(xyz_cm=(100*p[i]).round(4).tolist(),material=mats[ids[i]],triangle=int(ids[i]))
            if index==0:
                # The threshold and head are outside the slab. Neither side may
                # bridge the corridor, even through a triangle with no inside vertex.
                check((np.min(tri[np.unique(ids),:,0],axis=1)*np.max(tri[np.unique(ids),:,0],axis=1)>0).all(),
                      'triangle crosses the opening')
                p,ids=p[p[:,0]>0],ids[p[:,0]>0]
                right=witness(-1)
            else:
                leaf=witness(1)
        p,ids=clip(pair[0][0],lo,hi)
        xleft=max(p[p[:,0]<0,0])
        check(xleft<leaf['xyz_cm'][0]/100,'left jamb dominates')
        leftx,rightx=leaf['xyz_cm'][0],right['xyz_cm'][0]
        def margin(x):
            return round(min(x-leftx,rightx-x)-42,4)
        result[label]=dict(z_cm=[lo*100,hi*100],leaf=leaf,frame=right,
            width_cm=round(rightx-leftx,4),axis_margin_cm=margin(0),
            at_minus7_cm=margin(-7),at_plus13_cm=margin(13),
            axis4_tolerance8_min_cm=min(margin(-4),margin(12)))
    check(result['latch']['leaf']['material']=='M_OakWorn','latch contact')
    check(result['latch']['at_minus7_cm']<3 and result['body_envelope']['axis4_tolerance8_min_cm']>=5,
          'reconsider lane')
    return result


if __name__=='__main__':
    root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    a,b=[measure(root/key/'models') for key in ('input','candidate')]
    for label in a:
        for edge in ('frame','leaf'):
            check(np.allclose(a[label][edge]['xyz_cm'][0],b[label][edge]['xyz_cm'][0],atol=.001),
                  'visible passage drift')
    print('PROFILE '+json.dumps(dict(A=a,B=b),sort_keys=True,allow_nan=False))
