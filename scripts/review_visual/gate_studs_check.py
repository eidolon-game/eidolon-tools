"""Reimport R20 twice, check actual contacts and keep the original triangulated UCX object."""
from pathlib import Path
import sys
import argparse
from unittest.mock import patch
import json
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from gate_studs import source,load,parts,check,depth,NAME,digest,read
from veyr_fbx import geometry,compare,fbx_header


def hull():
    name='UCX_'+NAME+'_00'
    check(sorted(o.name for o in bpy.context.scene.objects)==[NAME,name],'unexpected actors')
    obj=bpy.data.objects[name]
    xyz=np.array([obj.matrix_world@v.co for v in obj.data.vertices])
    faces=[tuple(f.vertices) for f in obj.data.polygons]
    check(len(xyz)==8 and len(faces)==12 and np.allclose([xyz.min(0),xyz.max(0)],
           [[-.75,-.125,0],[.75,.125,2.4]],atol=1e-6),'UCX bounds')
    return xyz,faces


def export(root,out,source=source):
    d,c=source(root)
    target=out/'models'/(NAME+'.fbx')
    check(not target.exists() and not (out/'textures').exists() and root not in out.parents and not any(
          (p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external FBX path')
    (out/'textures').mkdir()
    for im in d['images']:
        (out/'textures'/(im['name']+'.jpg')).write_bytes(c[im['bufferView']])
    load(root/'input/models'/target.name)
    xyz,faces=hull()
    load(target.with_suffix('.glb'))
    hull_name='UCX_'+NAME+'_00'
    mesh=bpy.data.meshes.new(hull_name)
    mesh.from_pydata(xyz.tolist(),[],faces)
    mesh.update()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(hull_name,mesh))
    for im in bpy.data.images:
        if im.name.startswith('T_'):
            p=str(out/'textures'/(im.name+'.jpg'))
            im.filepath_raw=p
            if im.packed_file:
                im.unpack(method='REMOVE')
            im.filepath=p
            im.reload()
            check(tuple(im.size)==(512,512),'image '+im.name)
    from io_scene_fbx import export_fbx_bin
    orig=export_fbx_bin._gen_vid_path
    def relative(img,scene):
        _,ref=orig(img,scene)
        check(ref.startswith('../textures/'),'relative only')
        return ref,ref
    with patch.object(export_fbx_bin,'_gen_vid_path',relative):
        bpy.ops.export_scene.fbx(filepath=str(target),object_types={'MESH'},apply_unit_scale=True,
                apply_scale_options='FBX_SCALE_NONE',mesh_smooth_type='FACE',use_tspace=True,
                use_mesh_modifiers=True,path_mode='RELATIVE',embed_textures=False,bake_anim=False)


def contacts(obj):
    heads,boards,tree,x,tri=parts(obj)
    grid=[(i,j) for i in range(-14,15) for j in range(-14,15) if i*i+j*j<=196]
    check(len(grid)==613,'sample count')
    report=[]
    for cx,s,seat,faces in heads:
        # The grid is inside the octagon. Check the actual eight edges separately.
        gaps=np.array([seat-depth(tree,cx+i,s,750+j) for i,j in grid])
        base=x[np.unique(tri[faces])]
        rim=np.unique(base[abs(base[:,1]*s-seat)<.002][:,[0,2]].round(3),axis=0)
        check(len(rim)==8,'octagon')
        rim=rim[np.argsort(np.arctan2(rim[:,1]-750,rim[:,0]-cx))]
        edge=[seat-depth(tree,u,s,z) for a,b in zip(rim,np.roll(rim,-1,axis=0))
              for u,z in np.linspace(a,b,13,endpoint=False)]
        stud=BVHTree.FromPolygons(x.tolist(),tri[faces].tolist(),all_triangles=True)
        def interval(g):
            return np.round([np.nanmin(g),np.nanmax(g)],5).tolist()
        report.append(dict(side=s,x_mm=round(float(cx),4),miss=int(np.isnan(gaps).sum()),
            core_mm=interval(gaps),core_air=int(np.sum(gaps>.001)),
            rim_mm=interval(edge),rim_miss=int(np.isnan(edge).sum()),rim_air=int(np.sum(np.array(edge)>.001)),
            intersects=bool(stud.overlap(tree)),centre_mm=round(float(seat-depth(tree,cx,s,750)),5)))
    return dict(heads=report,core_samples=len(heads)*len(grid),rim_samples=104*len(heads),
        missed=sum(v['miss'] for v in report),in_air=sum(v['core_air'] for v in report),
        edge_missed=sum(v['rim_miss'] for v in report),edge_air=sum(v['rim_air'] for v in report),
        unsupported=sum(not v['intersects'] for v in report))


def main(root,out,create,source=source,detached_control=True):
    d,c=source(root)
    if create:
        export(root,out,source)
    summary=dict(blender=bpy.app.version_string,unreal='NOT_RUN')
    for tag,folder in [('A',root/'input'),('B',out)]:
        path=folder/'models'/(NAME+'.glb')
        gl=load(path)
        gl_result=contacts(gl)
        ref=geometry(gl)
        fbx=path.with_suffix('.fbx')
        mesh=load(fbx)
        fb_result=contacts(mesh)
        xyz,faces=hull()
        if tag=='A':
            prior=xyz,faces,fbx_header(fbx)
        check(prior[1]==faces and np.max(abs(xyz-prior[0]))<1e-6 and fbx_header(fbx)==prior[2],'UCX changed')
        report=dict(glb=gl_result,fbx=fb_result,ucx_delta_mm=float(np.max(abs(xyz-prior[0]))*1000),
                    glb_sha256=digest(path))
        if tag=='B':
            report['comparison']=compare(ref,mesh)
            check(b'/workspace/' not in fbx.read_bytes() and str(out).encode() not in fbx.read_bytes(),'absolute link')
            images={Path(bpy.path.abspath(i.filepath)).resolve() for i in bpy.data.images if i.name.startswith('T_')}
            required={im['name']+'.jpg' for im in d['images'] if not im['name'].endswith('_ORM')}
            check(all(p.parent==out/'textures' and p.exists() for p in images) and
                  required<={p.name for p in images},'FBX links')
            report['links']=sorted(p.name for p in images)
            for im in d['images']:
                check((out/'textures'/(im['name']+'.jpg')).read_bytes()==c[im['bufferView']],'map')
        for row in (gl_result,fb_result):
            if tag=="A" and detached_control:
                check(row['missed']==270 and row['unsupported']==3,'negative control')
            else:
                check(not any(row[k] for k in ('missed','in_air','edge_missed','edge_air','unsupported')),'detached head')
                check(all(min(v['core_mm']+v['rim_mm'])>-.8 for v in row['heads']),'buried')
        summary[tag]=report
    print('R20_CHECK '+json.dumps(summary,sort_keys=True,allow_nan=False))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','out'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--create',action='store_true')
    main(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
