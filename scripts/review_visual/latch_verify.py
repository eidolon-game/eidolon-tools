"""Measure actual plank contact, proxy clearance and rigid motion in Blender."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from types import SimpleNamespace
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from latch_build import CLIP, STATIONS, inputs, digest
from veyr_fbx import geometry, load_fbx, check, NAMES, AXIS, compare, fbx_header, sweep, walk


def contacts(gl,obj,after):
    v,_,_,names=geometry(obj)
    x=v+AXIS
    tri=np.arange(len(v)).reshape(-1,3)
    groups={'plank':[],'bar':[],'band':[],'head':[]}
    for faces,ids in gl.islands(x.round(6),tri):
        a,b=x[ids].min(0),x[ids].max(0)
        if b[2]<.99 or a[2]>1.13:
            continue
        if names[faces[0]]=='M_OakWorn':
            if a[2]<.04 and b[2]>2.25:
                groups['plank'].extend(faces)
            elif abs(a[0]-.28)<1e-5 and abs(b[0]-.58)<1e-5:
                groups['bar'].extend(faces)
        elif names[faces[0]]=='M_IronForged' and a[1]>-.065:
            groups['band' if b[2]-a[2]>.1 else 'head'].extend(faces)
    check(len(groups['plank'])==540 and len(groups['bar'])==108,'source parts')
    check((len(groups['band']),len(groups['head']))==((632,560) if after else (0,0)),'bands or nails')
    trees={k:BVHTree.FromPolygons(x.tolist(),tri[ids].tolist(),all_triangles=True) for k,ids in groups.items() if ids}
    def ray(k,u,z=1060,rear=False):
        hit=trees[k].ray_cast((u*.001,-.15 if rear else .05,z*.001),(0,1 if rear else -1,0),.24)[0]
        return None if hit is None else hit.y*1000
    line={i:ray('plank',i) for i in range(290,571)}
    gaps=[ray('bar',i,rear=True)-p for i,p in line.items() if p is not None]
    check(len(gaps)==277,'plank seam')
    def limits(v):
        return np.round([min(v),max(v)],5).tolist()
    report={'plank_hits':len(gaps),'seam_misses':len(line)-len(gaps),'bar_to_wood_mm':limits(gaps),
            'visible_upstand_over_UCX_mm':round(1000*float(x[:,1].max()+.03),4)}
    if not after:
        check(26<min(gaps)<26.1 and max(gaps)>31,'negative control')
        return report
    check(min(gaps)>-1 and max(gaps)<5,'seat depth or gap')
    # Signed gap, negative for intentional small hidden seat overlap.
    for cx in STATIONS:
        samples=range(cx-10,cx+11)
        plank=[ray('bar',u,z,True)-ray('plank',u,z) for u in samples for z in range(1048,1073,2)]
        seat=[ray('band',u,z,True)-ray('bar',u,z) for u in samples for z in range(1048,1073,2)]
        tabs=[ray('band',u,z,True)-ray('plank',u,z) for u in samples for z in (1014,1022,1098,1106)]
        nails=[ray('head',cx,z,True)-ray('plank',cx,z) for z in (1018,1102)]
        check(-1.1<min(plank+tabs+seat) and max(plank+tabs+seat)<0,'unsupported or buried')
        check(-8<min(nails) and max(nails)<-5,'missing nail')
        report[str(cx)]=dict(bar_plank_mm=limits(plank),band_bar_mm=limits(seat),
                             flange_plank_mm=limits(tabs),nail_plank_mm=limits(nails),
                             per_interface_counts=[len(plank),len(seat),len(tabs),len(nails)])
    return report


def verify(root,out):
    gl=inputs(root)
    import threshold_blender as lab
    lab.opt=SimpleNamespace(quick=True)
    src=root/'input'
    info=dict(blender=bpy.app.version_string,unreal='NOT_RUN')
    check(all((src/'textures'/p.name).read_bytes()==p.read_bytes() for p in (out/'textures').glob('*.jpg'))
          and len(list((out/'textures').glob('*.jpg')))==15,'textures')
    for ext in ['.glb','.fbx']:
        name=NAMES[0]+ext
        check(digest(src/'models'/name)==digest(out/'models'/name),'changed frame')
    _,frame=load_fbx(src/'models'/(NAMES[0]+'.fbx'))
    boxes=[]
    for tag,folder in [('A',src),('B',out)]:
        models=folder/'models'
        path=models/(NAMES[1]+'.glb')
        lab.reset()
        obj=lab.load(path)
        ref=geometry(obj)
        stats=dict(glb=contacts(gl,obj,tag=='B'),sha256=digest(path))
        fbx=path.with_suffix('.fbx')
        mesh,proxy=load_fbx(fbx)
        check(proxy.shape==(1,2,3),'UCX count')
        boxes.append(proxy[0])
        stats.update(fbx=contacts(gl,mesh,tag=='B'),fbx_glb=compare(ref,mesh),units=fbx_header(fbx))
        check(stats['glb']['plank_hits']==stats['fbx']['plank_hits'],'contact mismatch')
        doc,chunks=gl.read(models/CLIP)
        leaf,leafdata=gl.read(path)
        check(chunks[-2-len(leafdata):-2]==leafdata,'clip payload')
        if tag=='A':
            keys=(doc['animations'],doc['nodes'],chunks[-2:])
        check((doc['animations'],doc['nodes'],chunks[-2:])==keys,'animation changed')
        lab.opt=SimpleNamespace(candidate=models,quick=True)
        stats['opening']=lab.animate()
        info[tag]=stats
    check(np.max(abs(boxes[0]-boxes[1]))<1e-6,'proxy drift')
    info['proxy']=sweep(frame,boxes[1])
    check(info['proxy']['continuous_lower_mm']>0,'proxy collision')
    info['walk']=walk(frame,boxes[1])
    print('R18_CHECK '+json.dumps(info,sort_keys=True,allow_nan=False))


if __name__=='__main__':
    verify(*(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]))
