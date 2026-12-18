"""Actual evaluated positions in the GLB reimport. A skinned tip is measured, not its control target."""
from pathlib import Path
import bpy,sys,numpy as np,json
from mathutils.bvhtree import BVHTree as BVH
work=Path(sys.argv[-1])
def positions(ob):
    m=ob.data
    xyz=np.empty(3*len(m.vertices),dtype='f')
    m.vertices.foreach_get('co',xyz)
    M=np.array(ob.matrix_world)
    return xyz.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def begin(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    s.frame_set(0)
    return s,[o for o in s.objects if o.type=='MESH' and o.name!='Icosphere']
s,obs=begin(work/'input/OssuaryTick.glb')
xyz=np.vstack([positions(o) for o in obs])
A=dict(meshes=len(obs),triangles=sum(len(o.data.polygons) for o in obs),actions=len(bpy.data.actions),bounds_m=np.ptp(xyz,axis=0).tolist(),z_min=float(xyz[:,2].min()))
Path('tick/proof/A.json').write_text(json.dumps(A,indent=2)+'\n')
for suffix in ['_LOD1','']:
    s,(skin,)=begin(Path('tick/export/SK_OssuaryTick_S06'+suffix+'.glb'))
    arm=next(o for o in s.objects if o.type=='ARMATURE')
    assert len(arm.pose.bones)==29 and bpy.data.actions[0].frame_range[:]==(0,360)
    groups=[c+str(i+1) for c in ('L','R') for i in range(4)]
    vnames=[skin.vertex_groups[max(p.groups,key=lambda x:x.weight).group].name for p in skin.data.vertices]
    coords=positions(skin)
    tips=[];sets=[]
    for group in groups:
        sub=[i for i,name in enumerate(vnames) if name==group+'_Hook' and coords[i,2]<.0001]
        assert sub
        tips.append(sub)
        idx=np.array([i for i,name in enumerate(vnames) if name.startswith(group)])
        sets.append(idx)
    tri=np.array([p.vertices[:] for p in skin.data.polygons])
    tris=[]
    for idx in sets:
        remap=np.full(len(vnames),-1)
        remap[idx]=np.arange(len(idx))
        t=remap[tri];tris.append(t[np.all(t>=0,axis=1)].tolist())
    crossings=[];q=[];toe=[];boxes=[];floor=[];snapshot=[]
    sample=np.arange(0,721)*.5
    for f in sample:
        s.frame_set(int(f),subframe=float(f-int(f)))
        deps=bpy.context.evaluated_depsgraph_get()
        a=arm.evaluated_get(deps)
        x=positions(skin.evaluated_get(deps))
        assert np.isfinite(x).all()
        toe.append([x[tip].mean(axis=0) for tip in tips])
        floor.append(x[:,2].min())
        names=['Root','Shield','Head']+[group+'_'+j for group in groups for j in ('Coxa','Shin','Hook')]
        q.append([(a.matrix_world@a.pose.bones[name].head)[:] for name in names])
        axis=(a.matrix_world@a.pose.bones['Root'].matrix).to_3x3()
        # The imported root bone's local orientation may differ from authored axes.
        if f==0:first=np.array(axis)
        local=(x-np.array(q[-1][0]))@np.array(axis)@first.T
        boxes.append([local.min(0),local.max(0)])
        if f%6==0:
            b=[BVH.FromPolygons(x[idx].tolist(),t,all_triangles=True) for idx,t in zip(sets,tris)]
            for i,bv in enumerate(b):
                for j in range(i+1,len(b)):
                    pairs=bv.overlap(b[j])
                    if pairs:crossings.append([f,i,j,len(pairs)])
        if f in [0,56,110,216,269,346,360]:
            snapshot.append(x.astype('f'))
    np.savez(work/('read'+suffix+'.npz'),q=q,tip=toe,floor=floor,box=boxes,cross=crossings,snap=snapshot,tri=tri)
    print(suffix,'inter-leg intersections',len(crossings),crossings[:3],flush=True)
