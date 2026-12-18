"""R11. Private FBX candidates from R10 mechanical GLBs and department 12 UCX references."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import math
from unittest.mock import patch
import sys
import bpy
import numpy as np
from mathutils import Matrix

NAMES=['SM_Veyr_HouseDoor_'+s for s in ('Frame','Leaf')]
AXIS=np.array([-.64,-.128,0.])
PINS=[
 ('92b28420d0bcfa9c74dd4ea4df43e11f232ee0e6dd0d4fdfd9305abd1b76c275',
  '8cea2ee3bebd4c6e71a81c6284d69355174d9691d09e3c3f798c05a635d09902'),
 ('1b915f43c2222eeca1f6fb492c198eb61266a65256aa3860229cea2ee60a9112',
  '342c166efc94ab3a8dbdc876faa649b3ed525ff13bb3c94fbd2750403d34816c')]


def check(value,why):
    if not value:
        raise ValueError(why)


def pin(inputs,name):
    fbx,glb=[inputs/'models'/(name+'.'+s) for s in ('fbx','glb')]
    for path,expected in zip([fbx,glb],PINS[NAMES.index(name)]):
        check(sha256(path.read_bytes()).hexdigest()==expected,'source drift '+path.name)
    raw=glb.read_bytes()
    n=int.from_bytes(raw[12:16],'little')
    doc=json.loads(raw[20:20+n])
    images=[]
    for im in doc['images']:
        v=doc['bufferViews'][im['bufferView']]
        k=n+28+v['byteOffset']
        src=inputs/'textures'/(im['name']+'.jpg')
        check(src.read_bytes()==raw[k:k+v['byteLength']],'texture drift '+im['name'])
        images.append(src)
    return images


def load_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
    obs={o.name:o for o in bpy.context.scene.objects}
    mesh=obs.pop(path.stem)
    boxes=[]
    for i,k in enumerate(sorted(obs)):
        o=obs[k]
        check(k==f'UCX_{path.stem}_{i:02d}', 'UCX name')
        xyz=np.array([o.matrix_world @ v.co for v in o.data.vertices])
        lo,hi=xyz.min(0),xyz.max(0)
        check(len(xyz)==8 and (hi>lo).all() and len(np.unique(np.sign(xyz-(lo+hi)/2),axis=0))==8
              and np.max(np.minimum(abs(xyz-lo),abs(xyz-hi)))<1e-6,'UCX corners')
        faces=set()
        for p in o.data.polygons:
            points=xyz[list(p.vertices)]
            [axis]=np.where(np.ptp(points,axis=0)<1e-6)[0]
            faces.add((int(axis),bool(points[0,axis]>(lo[axis]+hi[axis])/2)))
            check((np.array(p.normal) @ (points.mean(0)-(lo+hi)/2))>0,'winding')
        check(len(faces)==6,'box faces')
        boxes.append([lo,hi])
    return mesh,np.array(boxes).round(7)


def stepped(frame):
    # Split each existing side at the rear stop. Preserve 120 cm between the stops.
    check(frame.shape==(3,2,3),'frame hulls')
    out=[]
    for j in (0,1):
        a,b=frame[j].copy(),frame[j].copy()
        a[1-j,0]=(-1 if j==0 else 1)*.635
        a[1,1]=-.021
        b[0,1]=-.020
        a[1,2]=b[1,2]=frame[2,0,2]-.001
        out.extend((a,b))
    return np.array([*out,frame[2]])


def geometry(obj):
    m=obj.data
    check(np.allclose(obj.matrix_world,np.eye(4),atol=1e-6),'pivot/scale')
    check(all(len(p.vertices)==3 for p in m.polygons),'triangulation')
    check(m.uv_layers.active is not None,'UV0')
    xyz=np.array([obj.matrix_world @ m.vertices[loop.vertex_index].co for loop in m.loops])
    uv=np.array([x.uv[:] for x in m.uv_layers.active.data])
    normals=np.array([n.vector[:] for n in m.corner_normals])
    mats=[x.name for x in m.materials]
    per_face=[mats[p.material_index] for p in m.polygons]
    check(np.isfinite(uv).all() and np.isfinite(normals).all(),'channels')
    return xyz,uv,normals,per_face


def export(origin,out,name,boxes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(origin/'models'/(name+'.glb')))
    obj=bpy.context.object
    ref=geometry(obj)
    for im in bpy.data.images:
        if not im.name.startswith('T_'):
            continue
        path=out/'textures'/(im.name+'.jpg')
        check(path.is_file(),'missing '+im.name)
        im.filepath_raw=str(path)
        if im.packed_file:
            im.unpack(method='REMOVE')
        im.filepath=str(path)
        im.reload()
        check(im.size[0]==512, 'texture '+str(path))
    for j,(lo,hi) in enumerate(boxes):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)/2)
        cube=bpy.context.object
        cube.name=f'UCX_{name}_{j:02d}'
        cube.data.name=cube.name
        cube.data.uv_layers.remove(cube.data.uv_layers.active)
        cube.dimensions=hi-lo
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=obj
    # In this isolated process Blender 4.3.2 otherwise writes an absolute workstation
    # path alongside the relative one. Restore the exporter on scope exit.
    from io_scene_fbx import export_fbx_bin
    original=export_fbx_bin._gen_vid_path
    def references(img,scene):
        _,ref=original(img,scene)
        check(ref.startswith('../textures/'),'relative FBX path')
        return ref,ref
    with patch.object(export_fbx_bin,'_gen_vid_path',references):
        bpy.ops.export_scene.fbx(filepath=str(out/'models'/(name+'.fbx')),use_selection=True,
            object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',
            mesh_smooth_type='FACE',use_tspace=True,use_mesh_modifiers=True,
            add_leaf_bones=False,path_mode='RELATIVE',embed_textures=False,bake_anim=False)
    return ref


def compare(ref,mesh):
    xyz,uv,n,materials=geometry(mesh)
    check(materials==ref[3] and xyz.shape==ref[0].shape,'face/material change')
    dx=float(np.max(abs(xyz-ref[0])))
    du=float(np.max(abs(uv-ref[1])))
    dn=float(np.linalg.norm(n-ref[2],axis=1).max())
    check(dx<1e-5 and du<1e-5 and dn<.002, f'geometry drift {dx} {du} {dn}')
    return dict(triangles=len(materials),max_position_m=dx,max_uv=du,max_normal=dn,
                materials=sorted(set(materials)),bounds_cm=(100*np.array([xyz.min(0),xyz.max(0)])).round(5).tolist())


def sat(fixed,moving,theta):
    # Signed separating gap on unit axes. Negative means overlap. Units metres.
    x,y=math.cos(theta),math.sin(theta)
    rot=np.array([[x,-y],[y,x]])
    axis=np.vstack([np.eye(2),rot.T])
    c=moving.mean(0)
    h=np.ptp(moving,axis=0)/2
    d=fixed.mean(0)-AXIS
    f=np.ptp(fixed,axis=0)/2
    gaps=abs(axis @ (d[:2]-rot @ c[:2]))-abs(axis) @ f[:2]-abs(axis @ rot) @ h[:2]
    return max(float(max(gaps)),float(abs(d[2]-c[2])-h[2]-f[2]))


def sweep(frame,moving):
    # Sample each 0.1 degree. A positive residual after the angular motion bound
    # proves a fixed separating plane persists to the nearest sample.
    theta=np.radians(np.arange(901)*-.1)
    gaps=np.array([[sat(f,moving,t) for f in frame] for t in theta])
    radius=np.linalg.norm(abs(moving[:,:2]).max(0),axis=0)
    drift=radius*np.radians(.05)
    return dict(samples=len(theta),overlaps=int((gaps.min(1)<-1e-6).sum()),
            nearest_gap_mm=float(gaps.min()*1000),continuous_lower_mm=float(1000*(gaps.min()-drift)),
            worst_degrees=float(np.argmin(gaps.min(1))*.1),
            open_gap_mm=float(gaps[-1].min()*1000),closed_gap_mm=float(gaps[0].min()*1000))


def fbx_header(path):
    from io_scene_fbx import parse_fbx
    root,version=parse_fbx.parse(str(path))
    glob=next(q for q in root.elems if q.id==b'GlobalSettings')
    units={p.props[0].decode():p.props[-1] for v in glob.elems if v.id==b'Properties70' for p in v.elems
           if p.props[0] in (b'UnitScaleFactor',b'UpAxis',b'FrontAxis',b'CoordAxis',b'UpAxisSign',b'FrontAxisSign',b'CoordAxisSign')}
    objects=next(q for q in root.elems if q.id==b'Objects')
    visual=next(o for o in objects.elems if o.id==b'Geometry' and o.props[1].startswith(path.stem.encode()))
    for model in (o for o in objects.elems if o.id==b'Model'):
        kv={p.props[0]:p.props[-3:] for section in model.elems if section.id==b'Properties70' for p in section.elems}
        check(np.allclose(kv[b'Lcl Scaling'],[100]*3) and np.allclose(kv[b'Lcl Rotation'],[-90,0,0],atol=2e-5),'FBX conversion')
    for elem in (b'Tangents',b'Binormals'):
        [array]=[np.array(e.props[0]).reshape(-1,3) for group in visual.elems for e in group.elems if e.id==elem]
        check(np.isfinite(array).all() and len(array)>0,'FBX '+str(elem))
    check(version==7400 and units['UnitScaleFactor']==1,'units')
    return units


def mesh_check(fixed,moving):
    # Independent triangulated UCX check against the SAT result at 1 degree intervals.
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from itertools import product
    triangles=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),
               (2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
    def tree(bounds,matrix):
        corners=[matrix@Vector(co) for co in product(*zip(*bounds))]
        return BVHTree.FromPolygons(corners,triangles,all_triangles=True)
    f=[tree(b,Matrix.Identity(4)) for b in fixed]
    hits=0
    for degree in range(91):
        m=Matrix.Translation(AXIS)@Matrix.Rotation(math.radians(-degree),4,'Z')
        mobile=tree(moving,m)
        hits+=int(any(b.overlap(mobile) for b in f))
    return hits


def walk(fixed,moving):
    # At -90 degrees the rotating box is axis-aligned. Consider the complete
    # straight crossing at floor level, irrespective of how a pawn is driven.
    left=max(AXIS[0]+moving[1,1],fixed[1,1,0])
    right=fixed[3,0,0]
    def margin(x):
        return round(float(min(x-left,right-x)-.42)*100,4)
    check(margin(-.15)<0 and margin(.15)>0,'expected asymmetry')
    sites=np.linspace(-.07,.13,21)
    least=min(margin(x) for x in sites)
    check(least>=4.99,'reduced corridor')
    return dict(open_sides_cm=[round(float(left*100),4),round(float(right*100),4)],
                width_cm=round(float((right-left)*100),4),axis_margin_cm=margin(0),
                at_minus15_cm=margin(-.15),at_plus15_cm=margin(.15),
                proposed_axis_cm=3,proposed_tolerance_cm=10,min_margin_cm=least)


def main(origin,out,verify):
    check(not out.exists() or verify,'existing output')
    if not verify:
        check(not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents)
              and origin not in out.parents,'external output required')
    textures={p for name in NAMES for p in pin(origin,name)}
    frame,leaf=[load_fbx(origin/'models'/(name+'.fbx'))[1] for name in NAMES]
    new=stepped(frame)
    if not verify:
        (out/'models').mkdir(parents=True)
        (out/'textures').mkdir()
        for p in sorted(textures):
            (out/'textures'/p.name).write_bytes(p.read_bytes())
    for p in textures:
        check((out/'textures'/p.name).read_bytes()==p.read_bytes(),'missing or changed texture')
    report=dict(blender=bpy.app.version_string,unreal='NOT_RUN')
    loaded=[]
    for name,boxes in zip(NAMES,(new,leaf)):
        if not verify:
            ref=export(origin,out,name,boxes)
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(origin/'models'/(name+'.glb')))
            ref=geometry(bpy.context.object)
        target=out/'models'/(name+'.fbx')
        raw=target.read_bytes()
        check(str(out).encode() not in raw and b'/workspace/' not in raw,'absolute FBX link')
        mesh,actual=load_fbx(target)
        check(actual.shape==boxes.shape and np.allclose(actual,boxes,atol=1e-6,rtol=0),'hull placement')
        report[name]=compare(ref,mesh)
        units=fbx_header(target)
        check(units==fbx_header(origin/'models'/target.name),'axis drift')
        report[name]['coordinates']=units
        report[name]['boxes_m']=actual.tolist()
        loaded.append(actual)
        expected={f'T_{m[2:]}_{channel}.jpg' for m in report[name]['materials'] for channel in ('BC','N')}
        found={Path(bpy.path.abspath(i.filepath)).name for i in bpy.data.images if i.size[0]==512}
        check(expected<=found,f'missing links {expected-found}')
        for im in bpy.data.images:
            if im.name.startswith('T_'):
                p=Path(bpy.path.abspath(im.filepath)).resolve()
                check(p.parent==out/'textures' and p.is_file(),'non-portable reference '+str(p))
    [moving]=loaded[1]
    report['A']=sweep(frame,moving)
    report['B']=sweep(loaded[0],moving)
    for key,hulls in [('A',frame),('B',loaded[0])]:
        report[key]['tri_mesh_hits_of_91']=mesh_check(hulls,moving)
    check(report['A']['tri_mesh_hits_of_91']==91 and report['B']['tri_mesh_hits_of_91']==0,'mesh proof')
    report['passage']=walk(loaded[0],moving)
    check(report['A']['overlaps']>0 and report['B']['continuous_lower_mm']>0,'swing clearance')
    check(sat(loaded[0][3],moving,math.radians(5))<0,'reverse stop')
    text=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if verify:
        check(text==(out/'report.json').read_text(),'report drift')
    else:
        (out/'report.json').write_text(text)
    print('FBX lab',report['A'],report['B'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('origin','out'):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    cli.add_argument('--verify',action='store_true')
    main(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
