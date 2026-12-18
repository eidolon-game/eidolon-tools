"""Count visible head pixels by casting centre rays in Blender. No image processing."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from strap_camera import SHOTS


def trace(root,models,out):
    sys.path.append(str(root/'offline'))
    from latch_build import digest,check
    from threshold_assets import AXIS
    from threshold_blender import load
    check(not out.exists() and out.suffix=='.npz','new NPZ required')
    source=models/'models'/'Veyr_open_review.glb'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=60
    load(source)
    parts=[o for o in s.objects if o.type=='MESH']
    check(len(parts)==2,'leaf and frame')
    masks={'source':digest(source)}
    for view,(camera,aim,mm,frame) in SHOTS.items():
        s.frame_set(frame)
        xyz,indices,hit=[],[],set()
        for o in parts:
            local=np.array([v.co[:] for v in o.data.vertices])
            for f in o.data.polygons:
                if o.name=='Veyr_leaf' and o.data.materials[f.material_index].name.startswith('M_IronForged'):
                    points=local[list(f.vertices)]+AXIS
                    if (np.all(abs(points[:,1]+.099)<.003) and
                            any(np.all(abs(points[:,0]-cx)<.008) for cx in np.linspace(-.52,.22,5)) and
                            any(np.all(abs(points[:,2]-z)<.008) for z in (.40,1.90))):
                        hit.add(len(indices))
                indices.append(tuple(i+len(xyz) for i in f.vertices))
            xyz.extend(o.matrix_world@v.co for v in o.data.vertices)
        check(len(hit) in (280,2400,480),'head IDs')
        tree=BVHTree.FromPolygons(xyz,indices,all_triangles=True)
        origin=Vector(camera)
        forward=(Vector(aim)-origin).normalized()
        right=forward.cross(Vector((0,0,1))).normalized()
        up=right.cross(forward)
        columns=[right*((i+.5-576)*36/(1152*mm)) for i in range(1152)]
        rows=[forward+up*((323.5-i)*36/(1152*mm)) for i in range(648)]
        mask=np.asarray([[tree.ray_cast(origin,row+col)[2] in hit for col in columns] for row in rows])
        masks[view]=mask
        print('R22_PIXELS',view,int(mask.sum()))
    np.savez_compressed(out,**masks)


if __name__=='__main__':
    trace(*(Path(a).resolve() for a in sys.argv[sys.argv.index('--')+1:]))
