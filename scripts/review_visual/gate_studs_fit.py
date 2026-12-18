"""Bounds in generator-local cm, checked without assuming Unreal FBX axis settings."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from approach_lights import capture,check
from gate_studs_audit import audit


def fit(root,model):
    _,_,boxes,_=capture(root/'input/game')
    target=boxes['abyss_001_combat_gate']
    dims=np.ptp(target,axis=0)
    centre=target.mean(0)
    pivot=centre.copy()
    pivot[2]=target[0,2]
    stats=audit(root,model)
    xyz=np.array(stats['B']['gate']['size_cm'])
    # Width along Game Y, depth along X and height along Z after asset-axis conversion.
    size=xyz[[1,0,2]]
    placed=pivot+np.array([[-.5,-.5,0],[.5,.5,1]])*size
    check(np.allclose(placed,target,atol=.0001),'closed envelope')
    wrong=placed+centre-pivot
    check(wrong[0,2]-target[0,2]==120,'centre negative control')
    check(not np.allclose(dims,xyz) and not np.allclose(dims,size*dims/100),'orientation and scale negatives')
    left,right=boxes['gate_jamb_-1'][1,1],boxes['gate_jamb_1'][0,1]
    header=boxes['gate_header'][0,2]
    check(left==placed[0,1] and right==placed[1,1] and header==placed[1,2],'frame bounds')
    check(np.array_equal(dims,[25,150,240]),'aperture')
    return dict(generator_box_cm=target.tolist(),generator_centre_cm=centre.tolist(),
                aligned_mesh_base_cm=pivot.tolist(),aligned_bounds_cm=placed.tolist(),
                wrong_base_at_centre_cm=wrong.tolist(),if_depth_width_swapped_cm=xyz.tolist(),
                if_cube_scale_reapplied_in_world_axes_cm=(size*dims/100).tolist(),
                open_box_aperture_cm=[right-left,header],unreal='NOT_RUN')


if __name__=='__main__':
    print(json.dumps(fit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True))
