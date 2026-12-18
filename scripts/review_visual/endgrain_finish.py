"""Recompute the R18 leaf iron TBN using Blender MikkTSpace, then prepare the static FBX."""
import argparse
from pathlib import Path
import shutil
import sys
import json
from types import SimpleNamespace
from unittest.mock import patch
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from veyr_fbx import geometry, load_fbx, compare, fbx_header, NAMES, check, sweep
from latch_build import CLIP, digest, fresh


def imports(root):
    sys.path.append(str(root/'offline'))
    import threshold_assets as gl
    import threshold_blender as lab
    lab.opt=SimpleNamespace(quick=True)
    return gl,lab


def tangent_data(path,gl,lab):
    d,c=gl.read(path)
    lab.reset()
    ob=lab.load(path)
    m=ob.data
    m.calc_tangents()
    state={}
    iron=None
    for p in d['meshes'][0]['primitives']:
        material=d['materials'][p['material']]['name']
        def stream(key,dim,dtype='<f4'):
            a=d['accessors'][p['indices'] if key=='indices' else p['attributes'][key]]
            return np.frombuffer(c[a['bufferView']],dtype=dtype).reshape(-1,dim)
        idx=stream('indices',3,'<u2').ravel()
        loops=[i for f in m.polygons if m.materials[f.material_index].name==material for i in f.loop_indices]
        xyz=np.array([m.vertices[m.loops[i].vertex_index].co[:] for i in loops])
        uv=np.array([m.uv_layers.active.data[i].uv[:] for i in loops])
        check(np.max(abs(xyz-stream('POSITION',3)[idx][:,[0,2,1]]*[1,-1,1]))<1e-6,'face correspondence')
        check(np.max(abs(uv-stream('TEXCOORD_0',2)[idx]*[1,-1]-[0,1]))<2e-6,'UV correspondence')
        stored=stream('TANGENT',4)[idx]
        computed=np.array([[*m.loops[i].tangent[:],m.loops[i].bitangent_sign] for i in loops])
        computed=(computed[:,[0,2,1,3]]*[1,1,-1,1]).astype('<f4')
        check(np.all(np.abs(computed[:,3])==1),'bad Mikk basis')
        def metrics(a,b):
            delta=np.linalg.norm(a[:,:3]-b[:,:3],axis=1)
            return dict(corners=len(a),sign_mismatch=int((a[:,3]!=b[:,3]).sum()),
                        max_tangent_error=round(float(delta.max()),8),
                        tangent_error_above_001=int((delta>.001).sum()))
        state[material]=metrics(computed,stored)
        if material=='M_IronForged':
            iron=computed
            check(len(idx)==3512*3,'iron order')
            state['iron_R18_only']=metrics(iron[-3576:],stored[-3576:])
    return state,iron


def reframe(source,target,gl,lab):
    state,iron=tangent_data(source,gl,lab)
    check(state['iron_R18_only']['sign_mismatch']==3576,'expected the original R18 sign error')
    d,c=gl.read(source)
    acc,verts,tri=gl.iron(d,c)
    # A formerly shared corner can require different Mikk frames. Split attributes only.
    v=verts[tri.ravel()].copy()
    v[:,8:]=iron
    rows,idx=np.unique(v,axis=0,return_inverse=True)
    check(len(rows)<65536,'U16')
    for a,col in zip(acc,[*np.split(rows,[3,6,8],axis=1),idx.ravel().astype('<u2')]):
        a['count']=len(col)
        if 'min' in a:
            a.update(min=col.min(0).tolist(),max=col.max(0).tolist())
        c[a['bufferView']]=col.tobytes()
    gl.write(target,d,c)


def export_leaf(out,boxes):
    """Same FBX options as R11. Explicitly support the new rectangular PNG maps."""
    from io_scene_fbx import export_fbx_bin
    name=NAMES[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/'models'/(name+'.glb')))
    obj=bpy.context.object
    for im in bpy.data.images:
        if not im.name.startswith('T_'):
            continue
        new=im.name.startswith('T_VeyrOakBar_')
        path=out/'textures'/(im.name+('.png' if new else '.jpg'))
        check(path.is_file(),'missing map '+im.name)
        im.filepath_raw=str(path)
        if im.packed_file:
            im.unpack(method='REMOVE')
        im.filepath=str(path)
        im.reload()
        check(tuple(im.size)==((1024,512) if new else (512,512)),'texture size')
    for i,(lo,hi) in enumerate(boxes):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)*.5)
        cube=bpy.context.object
        cube.name=f'UCX_{name}_{i:02d}'
        cube.data.name=cube.name
        cube.data.uv_layers.remove(cube.data.uv_layers.active)
        cube.dimensions=hi-lo
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=obj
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


def verify(root,out):
    gl,lab=imports(root)
    src=root/'input'/'models'
    models=out/'models'
    leaf=gl.FILES['Leaf']
    _,frame=load_fbx(src/(NAMES[0]+'.fbx'))
    _,boxes=load_fbx(src/(NAMES[1]+'.fbx'))
    old,_=tangent_data(src/leaf,gl,lab)
    new,_=tangent_data(models/leaf,gl,lab)
    for k,data in new.items():
        check(data['sign_mismatch']==0 and data['max_tangent_error']<.001,'TBN '+k)
    lab.reset()
    ref=geometry(lab.load(models/leaf))
    mesh,proxy=load_fbx(models/(NAMES[1]+'.fbx'))
    result=compare(ref,mesh)
    check(np.max(abs(boxes-proxy))<1e-6,'proxy drift')
    units=fbx_header(models/(NAMES[1]+'.fbx'))
    for ext in ('.glb','.fbx'):
        name=NAMES[0]+ext
        check(digest(src/name)==digest(models/name),'frame changed')
    f=gl.read(models/CLIP)
    a=gl.read(src/CLIP)
    for doc,blob in (a,f):
        [sampler]=doc['animations'][0]['samplers']
        for field,index in [('input',-2),('output',-1)]:
            check(sampler[field]==len(doc['accessors'])+index and
                  doc['accessors'][sampler[field]]['bufferView']==len(blob)+index,'clip source')
            sampler[field]=index
    check(f[0]['nodes']==a[0]['nodes'] and f[0]['animations']==a[0]['animations']
          and f[1][-2:]==a[1][-2:],'clip keys')
    d,c=gl.read(models/leaf)
    check(f[1][-2-len(c):-2]==c,'clip leaf')
    for im in d['images']:
        tex=out/'textures'/(im['name']+('.png' if im['mimeType']=='image/png' else '.jpg'))
        check(tex.read_bytes()==c[im['bufferView']],'external map')
    lab.opt=SimpleNamespace(candidate=models,quick=True)
    clip=lab.animate()
    motion=sweep(frame,proxy[0])
    check(motion['continuous_lower_mm']>0,'overlap')
    print('R19_CHECK '+json.dumps(dict(A=old,B=new,fbx=result,fbx_units=units,proxy=motion,
          clip=clip,blender=bpy.app.version_string,unreal='NOT_RUN'),sort_keys=True,allow_nan=False))


def main(root,stage,out):
    gl,lab=imports(root)
    src=root/'input'/'models'
    check(digest(src/(NAMES[1]+'.fbx'))=='b815d602860119071c0a5c1655d05e05c40e93d4982f4789af3537d88934d5ea','R18 UCX')
    check(digest(src/(NAMES[0]+'.fbx'))=='0949d892b727b53b0bf5621d40548c84a8cdd40672cb22694eed47d165929ffe','R11 frame')
    _,boxes=load_fbx(src/(NAMES[1]+'.fbx'))
    check(stage not in out.parents,'isolate final')
    fresh(root,out)
    models=out/'models'
    models.mkdir()
    for ext in ('.fbx','.glb'):
        name=NAMES[0]+ext
        shutil.copyfile(src/name,models/name)
    shutil.copytree(src.parent/'textures',out/'textures')
    for f in (stage/'textures').glob('T_VeyrOakBar_*.png'):
        shutil.copyfile(f,out/'textures'/f.name)
    leaf=gl.FILES['Leaf']
    reframe(stage/'models'/leaf,models/leaf,gl,lab)
    gl.preview(models)
    export_leaf(out,boxes)
    verify(root,out)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','out'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--stage',type=lambda s:Path(s).resolve())
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.stage:
        main(**vars(args))
    else:
        verify(args.root,args.out)
