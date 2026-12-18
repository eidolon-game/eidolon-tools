"""Check rigid shaft seating on its original hinge and contacts outside the joint."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_readback import xyz,extract,fresh
from leech_rig import load,check,sha256

def probe(src):
    part,faces,tri,data=extract(load(src))
    scene=fresh(src)
    body=bpy.data.objects['MortarLeech']
    rows=[]
    def group(keys):
        mesh=np.vstack([faces[k] for k in keys])
        ix,idx=np.unique(mesh.ravel(),return_inverse=True)
        return ix,idx.reshape(-1,3).tolist()
    groups={k:group([k]) for k in ['Upper hook hinge 3','Upper hook shaft 3','Raised annular mantle','Collar base','Filament socket']}
    groups['free']=group(['Upper hook tip 3','Upper hook crook 3'])
    groups['collar']=group([k for k in part if k.startswith('Feeding collar')])
    for f in range(145):
        scene.frame_set(f)
        v=xyz(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        b={k:BVHTree.FromPolygons(v[i].tolist(),t,all_triangles=True) for k,(i,t) in groups.items()}
        shaft=b.pop('Upper hook shaft 3')
        free=b.pop('free')
        hinge=b.pop('Upper hook hinge 3')
        rows.append(dict(frame=f,shaft_hinge=len(shaft.overlap(hinge)),
            proximal={k:len(shaft.overlap(o)) for k,o in b.items()},
            distal={k:len(free.overlap(o)) for k,o in b.items()}))
    return dict(sha256=sha256(src.read_bytes()).hexdigest(),frames=rows,
        hinge_min_pairs=min(r['shaft_hinge'] for r in rows),
        distal_frames=sum(any(r['distal'].values()) for r in rows),
        proximal_frames=sum(any(r['proximal'].values()) for r in rows))
if __name__=='__main__':
    args=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
    for source,dest in zip(args[::2],args[1::2],strict=True):
        report=probe(source)
        print({k:v for k,v in report.items() if k!='frames'})
        with dest.open('x') as out:json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
