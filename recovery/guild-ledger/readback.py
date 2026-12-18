"""Blender reimport of actual exports. All coordinates in metres, local +Y away from reader."""
import bpy,bmesh,math,json,hashlib,sys
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
src=Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
def inspect(path,ours=False):
    before=set(bpy.data.objects)
    if path.suffix=='.glb':bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    else:bpy.ops.import_scene.fbx(filepath=str(path.resolve()),use_image_search=False)
    allobj=[o for o in set(bpy.data.objects)-before if o.type=='MESH']
    coll=[o for o in allobj if o.name.startswith('UCX_')]
    objs=[o for o in allobj if o not in coll]
    assert len(objs)==1, [o.name for o in allobj]
    ob=objs[0]
    bpy.context.view_layer.update()
    mesh=ob.data
    mesh.calc_loop_triangles()
    xyz=[ob.matrix_world@v.co for v in mesh.vertices]
    faces=[list(t.vertices) for t in mesh.loop_triangles]
    bb=[list(map(fn,zip(*xyz))) for fn in (min,max)]
    dim=[b-a for a,b in zip(*bb)]
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    bad=sum(not e.is_manifold for e in bm.edges)
    winding=sum(not e.is_contiguous for e in bm.edges)
    bm.free()
    assert mesh.uv_layers and all(math.isfinite(c) for t in mesh.uv_layers[0].data for c in t.uv)
    mesh.calc_tangents()
    assert all(.999<l.normal.length<1.001 and .999<l.tangent.length<1.001 for l in mesh.loops)
    mesh.free_tangents()
    png=[n.image.name for m in mesh.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    stats=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),triangles=len(faces),bounds=bb,size=dim,pivot=list(ob.matrix_world.translation),slots=len(mesh.materials),textures=png,hulls=len(coll),nonmanifold_after_weld=bad,inconsistent_edges=winding)
    if ours:
        assert not bad and not winding and not coll and abs(bb[0][2])<1e-6 and ob.matrix_world.translation.length<1e-6
        assert len(mesh.materials)==1 and (path.suffix=='.fbx' or len(png)>=3)
    return stats,xyz,faces
def aligned(points,yaw,x,y,z):
    rot=Matrix.Rotation(math.radians(yaw),3,'Z')
    return [rot@p+Vector((x,y,z)) for p in points]
def surface(points,faces,pose):
    # Intersect desk triangles with a conservative rectangular cover footprint.
    # Clip to four vertical planes in the rotated frame (Sutherland-Hodgman).
    yaw,x,y,z=pose
    inv=Matrix.Rotation(-math.radians(yaw),3,'Z')
    local=[inv@(p-Vector((x,y,0))) for p in points]
    best=-1
    for f in faces:
        poly=[local[i] for i in f]
        if max(p.z for p in poly)<best:continue
        for axis,sign,bound in [(0,1,.249),(0,-1,.249),(1,1,.173),(1,-1,.173)]:
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                fa=a[axis]*sign-bound
                fb=b[axis]*sign-bound
                if fa<=0:out.append(a)
                if (fa<=0)!=(fb<=0):out.append(a+(b-a)*(fa/(fa-fb)))
            poly=out
            if not poly:break
        if poly:best=max(best,max(p.z for p in poly))
    return best

def profile(book,desk,pose,scale):
    pts,faces=desk
    dxyz=[Vector((p.x,p.y*scale[0],p.z*scale[1])) for p in pts]
    ground=BVHTree.FromPolygons(dxyz,faces,all_triangles=True)
    peak=surface(dxyz,faces,pose)
    if pose[-1]==0:pose=(*pose[:-1],peak)
    top=[]
    for j in range(-6,7):
        for i in range(-9,10):
            p=aligned([Vector((i*.026,j*.025,0))],*pose)[0]
            q,_,_,_=ground.ray_cast((p.x,p.y,2),(0,0,-1),2)
            assert q is not None
            top.append(q.z)
    # Conservative AABB test against all raised writing implements and corner hardware.
    footprint=aligned(book[0],*pose)
    lo=Vector(list(map(min,zip(*footprint))))
    hi=Vector(list(map(max,zip(*footprint))))
    raised=[p for p in dxyz if p.z>1.05*scale[1]+.003]
    clear=min(math.hypot(max(lo.x-p.x,p.x-hi.x,0),max(lo.y-p.y,p.y-hi.y,0)) for p in raised)
    extra=BVHTree.FromPolygons(dxyz,[f for f in faces if any(dxyz[i].z>1.05*scale[1]+.003 for i in f)],all_triangles=True)
    mesh=BVHTree.FromPolygons(footprint,book[1],all_triangles=True)
    return dict(cover_top_obstacle=peak,clearance_cover=lo.z-peak,median=sorted(top)[123],central_90=sorted(top)[12::222],xyz_m=list(pose[1:]),yaw_deg=pose[0],rays=len(top),table_min=min(top),table_max=max(top),gap_above_highest=lo.z-max(top),contact_samples=sum(abs(lo.z-v)<.0001 for v in top),nearest_raised_vertex_xy_m=clear,raised_crossings=len(extra.overlap(mesh)),front_edge_margin_m=lo.y+.4*scale[0],back_edge_margin_m=.4*scale[0]-hi.y)
data={};geos={}
for tag in ('SM_Guild_Ledger','SM_Guild_RegistrationDesk','SM_Guild_RecruitBed','SM_Guild_Ledger_S05','SM_Guild_Ledger_S05_LOD1'):
    ours='_S05' in tag
    for suffix in ('.glb','.fbx'):
        path=(Path('export') if ours else src)/(tag+suffix)
        info,vertices,facets=inspect(path,ours)
        data[path.name]=info
        print(path.name,info['triangles'],info['size'],info['nonmanifold_after_weld'])
        if suffix=='.glb':geos[tag]=(vertices,facets)
        if ours and suffix=='.fbx':
            xyz,fs=geos[tag]
            assert len(fs)==len(facets)
            from mathutils.kdtree import KDTree
            def delta(a,b):
                kd=KDTree(len(b))
                for i,p in enumerate(b):kd.insert(p,i)
                kd.balance()
                return max(kd.find(p)[2] for p in a)
            err=max(delta(xyz,vertices),delta(vertices,xyz))
            assert err<.000001
            info['max_position_delta_m']=err
desk=geos['SM_Guild_RegistrationDesk']
sites={}
for tag,pose,scale in [('union_reference',(-10,.61,.2,1.34*.85),(1.1,.85)),('union_nominal',(-10,.61,.2,1.05*.85),(1.1,.85)),('union_seated',(-10,.76,.04,0),(1.1,.85)),('seated',(7,-.33,-.06,0),(1,1)),('tools',(7,-.33,-.06,1.05),(1,1))]:
    for k in ('SM_Guild_Ledger','SM_Guild_Ledger_S05','SM_Guild_Ledger_S05_LOD1'):
        p=profile(geos[k],desk,pose,scale)
        sites[tag+'_'+k]=p
        print(tag,k,p)
        assert min(p['front_edge_margin_m'],p['back_edge_margin_m'])>0
        if tag=='union_reference':
            assert abs(p['xyz_m'][2]-p['median']-.2465)<.00015
            assert p['clearance_cover']>.14 and p['contact_samples']==0
        elif tag=='union_nominal':
            assert p['raised_crossings']>0 and p['clearance_cover']<-.09
        elif tag in ('seated','union_seated'):
            assert p['contact_samples']>0 and abs(p['clearance_cover'])<.000002
            assert p['raised_crossings']==0 and p['nearest_raised_vertex_xy_m']>.005
        else:
            assert -.002<p['clearance_cover']<0
# Proposed *bench* at the front of the Valdris volume. No map edits.
d=data['SM_Guild_RegistrationDesk.glb']['bounds']
player=Vector((-1.83,4.325-.995,.96));anchor=Vector((-1.50,3.90,1.10))
proxy=dict(origin_m=[-1.50,4.325,0],player=list(player),anchor=list(anchor),gap_capsule_m=4.325+d[0][1]-player.y-.42,gap_facade_m=4.75-(4.325+d[1][1]),anchor_to_desk_m=4.325+d[0][1]-anchor.y,range_m=(anchor-player).length)
assert min(proxy[k] for k in ('gap_capsule_m','gap_facade_m','anchor_to_desk_m'))>0 and proxy['range_m']<2.2
Path('proof/readback.json').write_text(json.dumps(dict(blender=bpy.app.version_string,models=data,sites=sites,proxy=proxy),indent=2,sort_keys=True)+'\n')
