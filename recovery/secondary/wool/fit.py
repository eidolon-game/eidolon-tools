"""Measure fit against the actual triangulated GLB. A and B tested in isolation."""
import bpy,numpy as np,sys,json
from mathutils.bvhtree import BVHTree as BVH
from pathlib import Path
src=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    old=set(bpy.context.scene.objects);bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
    o=next(o for o in bpy.context.scene.objects if o not in old and o.type=='MESH')
    return [o.matrix_world@v.co for v in o.data.vertices],list(o.data.polygons),o
verts,fs,bed=load(src/'SM_Guild_RecruitBed.glb')
surfaces={}
for i,m in enumerate(bed.data.materials):
    faces=[p.vertices[:] for p in fs if p.material_index==i]
    surfaces[m.name]=BVH.FromPolygons(verts,faces,all_triangles=True)
    if m.name=='M_Wool':A=faces
def stats(v,f,split=False):
    ref=BVH.FromPolygons(v,f,all_triangles=True)
    hits={}
    for name,s in surfaces.items():
        if name=='M_Wool':continue
        pairs=ref.overlap(s)
        coords=np.array([v[i][:] for k,h in pairs for i in f[k]])
        hits[name]=dict(count=len(pairs),bounds=[coords.min(0).tolist(),coords.max(0).tolist()] if len(pairs) else None)
    if v!=verts:
        core=f[:-4048] if split else f
        weld={}; key=[weld.setdefault(tuple(vv),len(weld)) for vv in v]
        shell=BVH.FromPolygons(v,core,all_triangles=True)
        own=shell.overlap(shell)
        hits['shell_crossings']=len([(i,j) for i,j in own if not {key[x] for x in f[i]}&{key[x] for x in f[j]}])/2
    if split:
        reached=set(w//44 for _,w in shell.overlap(BVH.FromPolygons(v,f[-4048:],all_triangles=True)))
        hits['seated_loops']=len(reached)
    gaps=[];contacts=[]
    for x in np.linspace(-.85,.4,126):
        for y in np.linspace(-.31,.31,63):
            p=surfaces['M_StrawTicking'].ray_cast((x,y,.8),(0,0,-1))[0]
            q=ref.ray_cast((x,y,.39),(0,0,1))[0]
            if p is not None and q is not None:
                gaps.append((q.z-p.z)*1000)
                if abs(q.z-p.z)<.003:contacts.append([x,y])
    # Sweep down by bisection only as a measurement. Positive = still above mattress.
    sweep=None
    if not hits['M_StrawTicking']['count']:
        lo=0;hi=.004
        mattress=surfaces['M_StrawTicking']
        for k in range(13):
            mid=(lo+hi)/2
            translated=BVH.FromPolygons([(pt.x,pt.y,pt.z-mid) for pt in v],f,all_triangles=True)
            if translated.overlap(mattress):hi=mid
            else:lo=mid
        sweep=[1000*lo,1000*hi]
    return dict(vertical_contact_bracket_mm=sweep,hits=hits,rays=len(gaps),gap_min_p05_p50_p95_max_mm=np.percentile(gaps,[0,5,50,95,100]).tolist(),within_3mm=len(contacts),contact_span_m=np.ptp(contacts,axis=0).tolist() if contacts else [])
res={'A':stats(verts,A)}
for tag,suffix in [('B',''),('LOD1','_LOD1')]:
    v,p,o=load(Path('wool/export/SM_RecruitWool_S06'+suffix+'.glb'))
    res[tag]=stats(v,[f.vertices[:] for f in p],tag=='B')
Path('wool/proof/fit.json').write_text(json.dumps(res,indent=2)+'\n')
print(res)
