"""Measure the visible bed and disconnected pieces on Blender's reimported mesh."""
import sys
import json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np

root=Path(sys.argv[-1]).resolve()
sys.path.insert(0,str(root/'proof'))
from threshold_assets import FILES,check,islands


def probe(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/folder/FILES['Coals']))
    ob=bpy.context.object
    mesh=ob.data
    xyz=np.array([(ob.matrix_world@v.co)[:] for v in mesh.vertices])
    check(all(len(p.vertices)==3 for p in mesh.polygons),'triangles')
    part=next(i for i,m in enumerate(mesh.materials) if m.name=='M_Coals')
    indices=np.array([p.index for p in mesh.polygons if p.material_index==part])
    tri=np.array([p.vertices[:] for p in mesh.polygons])
    components=list(islands(xyz,tri[indices]))
    # A and B have one connected support surface spanning both sides of the bowl.
    bed=[j for j,(_,ids) in enumerate(components) if np.ptp(xyz[ids,0])>.59]
    check(len(bed)==1,'single bed')
    i=bed[0]
    components[0],components[i]=components[i],components[0]
    vertices=[Vector(p) for p in xyz]
    def tree(ids):
        return BVHTree.FromPolygons(vertices,tri[ids].tolist(),all_triangles=True)
    allmesh=tree(np.arange(len(tri)))
    labels=np.full(len(tri),-1)
    sub=[]
    for i,(polys,_) in enumerate(components):
        idx=indices[polys]
        labels[idx]=i
        sub.append(tree(idx))
    touches=[bool(m.overlap(sub[0])) for m in sub[1:]]
    pairs=sum(bool(m.overlap(n)) for i,m in enumerate(sub[1:]) for n in sub[i+2:])
    # A view-dependent area measurement using first-hit rays. No texture, light
    # or thresholding can alter which component of the original mesh is hit.
    def sample(camera=None,target=None,lens=None):
        counts=[0,0]
        if camera:
            forward=(Vector(target)-Vector(camera)).normalized()
            right=forward.cross(Vector((0,0,1))).normalized()
            up=right.cross(forward)
            origin=Vector(camera)
        for row in range(240):
            for col in range(360):
                x,y=col+.5-180,119.5-row
                if camera:
                    direction=forward*lens+right*(x/10)+up*(y/10)
                else:
                    if x*x+y*y>=120**2:
                        continue
                    origin=Vector((x*.0025,y*.0025,1.3))
                    direction=Vector((0,0,-1))
                hit=allmesh.ray_cast(origin,direction)[2]
                if hit is not None and labels[hit]>=0:
                    counts[int(labels[hit]>0)]+=1
        check(sum(counts)>100,'undersampled')
        return dict(bed=counts[0],fragments=counts[1],bed_pct=round(100*counts[0]/sum(counts),3))
    return dict(pieces=len(touches),cut_by_bed=sum(touches),intersecting_pairs=pairs,
                plan=sample(),detail=sample((-.91,.37,1.59),(0,0,.943),50),
                context=sample((-2.28,.63,1.51),(0,0,.57),40))


a,b=probe('input'),probe('candidate')
print('CONTACT '+json.dumps(dict(A=a,B=b),sort_keys=True))
check(b['cut_by_bed']==b['pieces'] and b['intersecting_pairs']==0,'unsupported or crossed coal')
check(all(b[k]['bed_pct']<a[k]['bed_pct']*.5 for k in ('plan','detail','context')),'still too much bed')
