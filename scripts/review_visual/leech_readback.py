"""Reimport A and B in separate clean scenes. Read evaluated positions on every keyed sample."""
from pathlib import Path
import sys
import json
import numpy as np
from itertools import combinations
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_rig import (load,check,arr,rotate,sha256,CLIP,PIN,FPS,TIMES)
from leech_camera import SHOTS,FLOOR


def xyz(ob):
    v=np.empty((len(ob.data.vertices),3),dtype='f')
    ob.data.vertices.foreach_get('co',v.ravel())
    m=np.asarray(ob.matrix_world)
    return v@m[:3,:3].T+m[:3,3]


def bounds(values):
    return np.round([values.min(0),values.max(0)],7).tolist()


def fresh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=FPS
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
    return s


def authored(pair):
    doc=pair[0]
    [clip]=doc['animations']
    [skin]=doc['skins']
    inv=arr(pair,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
    indices=skin['joints']
    children={}
    pos=[]
    for j,k in enumerate(indices):
        node=doc['nodes'][k]
        pos.append(node['translation'])
        children.update({kid:j for kid in node.get('children',[])})
    rest=np.repeat(np.eye(4)[None,:,:],len(indices),axis=0)
    rest[:,:3,3]=pos
    spins={}
    for channel in clip['channels']:
        sampler=clip['samplers'][channel['sampler']]
        check(np.array_equal(arr(pair,sampler['input']).ravel(),TIMES),'frame times')
        spins[channel['target']['node']]=arr(pair,sampler['output']).astype(float)
    for f in range(len(TIMES)):
        world=rest.copy()
        for j,k in enumerate(indices):
            if k in spins:
                world[j,:3,:3]=rotate(spins[k][f])
            if k in children:
                world[j]=world[children[k]]@world[j]
        yield (world@inv)[:,:3,:]


def game_coverage(v):
    eye,target,lens=SHOTS['game']
    ahead=Vector(target)-Vector(eye)
    basis=np.asarray(ahead.to_track_quat('-Z','Y').to_matrix())
    cam=(v-eye)@basis
    check((cam[:,2]<0).all(),'near plane')
    xy=cam[:,:2]*(lens/36)/(-cam[:,2:])*[1,16/9]+.5
    return np.min([xy,1-xy],axis=(0,1))


def extract(pair):
    prims=pair[0]['meshes'][0]['primitives']
    data={name:np.vstack([arr(pair,p['attributes'][name]) for p in prims])
          for name in ['POSITION','JOINTS_0','WEIGHTS_0']}
    part={}
    faces={}
    alltris=[]
    start=0
    for p in prims:
        tri=arr(pair,p['indices']).reshape(-1,3).astype('i')+start
        alltris.append(tri)
        prev=0
        for record in p['extras']['source_parts']:
            k=record['name']
            index=start+record['first']
            part[k]=slice(index,index+record['count'])
            faces[k]=tri[prev:prev+record['triangles']]
            prev+=record['triangles']
        start+=len(arr(pair,p['attributes']['POSITION']))
    return part,faces,np.vstack(alltris),data


def radial_groups(vertices,faces):
    groups=[[k for k in faces if k.startswith('Upper hook') and 'hinge' not in k and k.endswith(str(i))]
            for i in [1,2,3]]
    groups.append(['Central rigid filament','Filament point','Filament vulnerability band'])
    for keys in groups:
        fs=np.vstack([faces[k] for k in keys])
        ix,tri=np.unique(fs.ravel(),return_inverse=True)
        yield BVHTree.FromPolygons(vertices[ix].tolist(),tri.reshape(-1,3).tolist(),all_triangles=True)


def audit(src,dst):
    pair=load(dst)
    check(sha256(src.read_bytes()).hexdigest()==PIN,'source')
    part,faces,tri,data=extract(pair)
    old=fresh(src)
    originals={o.name:xyz(o) for o in old.objects if o.type=='MESH'}
    check(set(originals)==set(part),'part names')
    orig=np.vstack(list(originals.values()))
    box=np.array([o.matrix_world@Vector(v) for o in old.objects for v in o.bound_box])
    scene=fresh(dst)
    [mesh]=[o for o in scene.objects if o.type=='MESH' and o.name=='MortarLeech']
    [rig]=[o for o in scene.objects if o.type=='ARMATURE']
    check(len(rig.data.bones)==12 and rig.animation_data.action.name.startswith(CLIP),'rig and active clip')
    check(len(mesh.modifiers)==1 and mesh.modifiers[0].object==rig,'skin binding')
    check(len(mesh.data.polygons)==122180 and len(mesh.data.materials)==6,'topology and material slots')
    check(np.array_equal(np.array([tuple(f.vertices) for f in mesh.data.polygons]),tri),'face indices')
    check(len(mesh.data.vertices)==len(data['POSITION']),'vertex order')
    anchors=np.concatenate([np.arange(s.start,s.stop) for k,s in part.items()
                            if k.startswith(('Ground','Mineral','Adhesion'))])
    nodules=[s for k,s in part.items() if k.startswith('Adhesion')]
    soft=part['Anchored soft column']
    tip=part['Filament point']
    indices,weights=data['JOINTS_0'],data['WEIGHTS_0']
    rest=np.c_[data['POSITION'],np.ones(len(indices))]
    influence=[]
    for j in range(len(rig.data.bones)):
        ids,slots=np.where((indices==j)&(weights>0))
        influence.append((ids,weights[ids,slots,None],rest[ids]))
    # All axial and circumferential edges in the most heavily deformed mesh.
    st=faces['Anchored soft column']
    e=np.vstack((st[:,[0,1]],st[:,[1,2]],st[:,[2,0]]))
    e=np.unique(np.sort(e,axis=1),axis=0)
    def length(x):
        return np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1)
    def area(x):
        return np.cross(x[st[:,1]]-x[st[:,0]],x[st[:,2]]-x[st[:,0]])
    records=[]
    b0=[]
    b1=[]
    centre=[]
    skin_max=0.
    edge_min,edge_max=1.,1.
    for i,transforms in enumerate(authored(pair)):
        scene.frame_set(i)
        ob=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        v=xyz(ob)
        expected=np.zeros_like(v)
        for M,(ids,w,base) in zip(transforms,influence):
            expected[ids]+=(base@M.T)*w
        residual=np.linalg.norm(v-expected[:,[0,2,1]]*[1,-1,1],axis=1)
        check(np.isfinite(v).all() and residual.max()<5e-6,'pose comparison')
        skin_max=max(skin_max,float(residual.max()))
        if i==0:
            rest_v=v.copy()
            old_error=max(np.linalg.norm(v[s]-originals[k],axis=1).max() for k,s in part.items())
            check(old_error<5e-6,'original vertices')
            l0=length(v)
            a0=area(v)
            check(l0.min()>1e-8,'zero edge')
            starttip=v[tip].mean(0)
            h0=v[part['Raised annular mantle']].mean(0)
        stretch=length(v)/l0
        edge_min=min(edge_min,float(stretch.min()))
        edge_max=max(edge_max,float(stretch.max()))
        drift=np.linalg.norm(v[anchors]-rest_v[anchors],axis=1)
        check(drift.max()<1e-6 and np.max(np.abs([v[s,2].min()-FLOOR for s in nodules]))<1e-6,'drifting base')
        head_motion=v[part['Raised annular mantle']].mean(0)-h0
        tip_motion=v[tip].mean(0)-starttip
        overlap=[len(a.overlap(b)) for a,b in combinations(radial_groups(v,faces),2)]
        if i:
            # Consecutive-frame normal reversal flags a possible inversion.
            normals=area(v)
            reversal=int(np.sum((normals*previous).sum(1)<=0))
            previous=normals
        else:
            previous=a0
            reversal=0
        visibility=game_coverage(v)
        centre.append(v[tip].mean(0))
        b0.append(v.min(0))
        b1.append(v.max(0))
        records.append(dict(frame=i,anchor_max_mm=round(float(drift.max()*1000),6),
            mantle_delta_mm=np.round(1000*head_motion,3).tolist(),tip_delta_mm=np.round(1000*tip_motion,3).tolist(),
            tip_distance_mm=round(float(np.linalg.norm(tip_motion)*1000),3),
            moving_hook_and_filament_pairs=sum(overlap),reversed_triangles=reversal,
            soft_edge_min_max=np.round([stretch.min(),stretch.max()],5).tolist(),
            soft_edge_p99_delta=round(float(np.percentile(abs(stretch-1),99)),5),
            game_frame_margin_xy=np.round(visibility,5).tolist()))
    speeds=np.linalg.norm(np.diff(centre,axis=0),axis=1)*FPS
    loop=float(np.linalg.norm(v-rest_v,axis=1).max())
    check(loop<1e-6,'loop closure')
    summary=dict(blender=bpy.app.version_string,unreal='NOT_RUN',clip=CLIP,
        scene_fps=FPS,samples=len(records),vertices=len(v),triangles=len(tri),
        bones=len(rig.data.bones),material_slots=len(mesh.data.materials),
        bounds_source_vertex_m=bounds(orig),bounds_source_box_m=bounds(box),
        source_max_mm=round(float(old_error)*1000,7),
        bounds_sweep_m=np.round([np.min(b0,axis=0),np.max(b1,axis=0)],6).tolist(),
        anchor_vertices=len(anchors),plane_z_m=FLOOR,loop_max_mm=round(loop*1000,7),
        skin_max_mm=round(skin_max*1000,7),anchor_max_mm=max(v['anchor_max_mm'] for v in records),
        soft_edges=len(e),soft_edge_ratio=np.round([edge_min,edge_max],6).tolist(),
        soft_p99_delta_max=max(v['soft_edge_p99_delta'] for v in records),
        hook_filament_intersections=sum(v['moving_hook_and_filament_pairs'] for v in records),
        possible_normal_flips=sum(v['reversed_triangles'] for v in records),
        tip_travel_from_rest_mm=max(v['tip_distance_mm'] for v in records),
        tip_peak_speed_m_s=round(float(speeds.max()),4),
        min_frame_margin_xy=np.min([v['game_frame_margin_xy'] for v in records],axis=0).tolist(),
        sha256=sha256(dst.read_bytes()).hexdigest())
    return dict(summary=summary,frames=records)


if __name__=='__main__':
    a,b,p=(Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:])
    check(not p.exists() and not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in p.parents),'fresh file')
    report=audit(a,b)
    print(json.dumps(report['summary'],indent=2,sort_keys=True,allow_nan=False))
    with p.open('x') as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write('\n')
