"""Reopen the delivered lighting scenes and independently ray-test their triangle meshes."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from approach_lights import capture,check,coverage,samples,candidate

args=sys.argv[sys.argv.index('--')+1:]
root,photos=[Path(p).resolve() for p in args[:2]]
a,m,w,c=capture(root/'input/game')
pts=samples(c,w,10,5)


def verify(tag,expected):
    bpy.ops.wm.open_mainfile(filepath=str(photos/(tag+'-lighting.blend')),load_ui=False)
    s=bpy.context.scene
    check(s.camera.data.lens==19 and s.cycles.samples==40 and
          s.cycles.seed==711 and s.view_settings.exposure==0,'photographic setup')
    check(len([im for im in bpy.data.images if im.packed_file and im.name.startswith('T_')])==7,'packed')
    check(all(s.objects[name].hide_render for name in w if name.startswith('wall_')),'raw geometry')
    vertices,faces=[],[]
    for name in ['R13_wall_boundary',*[k for k in w if not k.startswith('wall_')]]:
        ob=s.objects[name]
        check(not ob.hide_render,'missing solid')
        offset=len(vertices)
        vertices.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        faces.extend([offset+i for i in p.vertices] for p in ob.data.polygons)
    bvh=BVHTree.FromPolygons(vertices,faces)
    check(sum(o.type=='LIGHT' and not o.hide_render for o in s.objects)==7,'six anchors + R12 embers')
    lanes=np.zeros((len(pts),len(expected)),bool)
    for k,(name,config) in enumerate(expected.items()):
        ob=s.objects[name]
        radius=ob.data.node_tree.nodes['Distance_m'].outputs[0].default_value
        check(radius==7 and ob.data.energy==260 and not ob.hide_render and
           np.allclose(np.array(ob.location)*100+[500,500,0],config['position'],atol=1e-4),'source')
        for i,p in enumerate(pts):
            v=Vector((p-[500,500,0])*.01)
            ray=ob.location-v
            if ray.length<radius:
                lanes[i,k]=bvh.ray_cast(v,ray,ray.length)[2] is None
    analytical=coverage(pts,expected,w)
    report=dict(untouched=int((~lanes.any(axis=1)).sum()),source_disagreements=int((lanes!=analytical).sum()),
                union_disagreements=int((lanes.any(axis=1)!=analytical.any(axis=1)).sum()))
    report['individual_differences']=[dict(xyz_cm=pts[i].tolist(),source=list(expected)[j],
        triangle_visible=bool(lanes[i,j])) for i,j in zip(*np.where(lanes!=analytical))]
    print('READBACK',tag,json.dumps(report,sort_keys=True),flush=True)
    check(report['union_disagreements']==0,'coverage mismatch')


verify('A',a)
if '--a' not in args:
    verify('B',candidate(a))
