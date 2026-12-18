"""Reimport R23, export the R11 collision contract and compare per corner."""
from pathlib import Path
import sys
import json
from struct import unpack
from types import SimpleNamespace
from unittest.mock import patch
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from veyr_fbx import geometry,load_fbx,compare,fbx_header,NAMES,check,sweep
from latch_build import digest,CLIP
from rivet_reimport import contact
import endgrain_finish as r19

LEAF='89b6f583d01f66f19a6879d004ec5e8f60628ea9e4ace21797aa52a1fe60ed6f'
FBX='ee9ce3daaacafa5289a95375f237699be41c4c233aa467e807e3a24aa732bba5'
ANIM='50c98d6ebb440daf02dcd88adcdd013235c189d07914a20d8b63545d1d30459c'


def export_leaf(out,boxes,atlas_size=(4096,2048)):
    """Same FBX options as R11. Explicitly support the new rectangular PNG maps."""
    from io_scene_fbx import export_fbx_bin
    name=NAMES[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/'models'/(name+'.glb')))
    obj=bpy.context.object
    for im in bpy.data.images:
        if not im.name.startswith('T_'):
            continue
        new=im.name.startswith('T_VeyrOakFront_')
        path=out/'textures'/(im.name+('.png' if new else '.jpg'))
        check(path.is_file(),'missing map '+im.name)
        im.filepath_raw=str(path)
        if im.packed_file:
            im.unpack(method='REMOVE')
        im.filepath=str(path)
        im.reload()
        check(tuple(im.size)==(atlas_size if new else (512,512)),'texture size')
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


def tangents(d,c,m):
    m.calc_tangents()
    state={}
    for pr in d['meshes'][0]['primitives']:
        label=d['materials'][pr['material']]['name']
        loops=[i for f in m.polygons if m.materials[f.material_index].name==label for i in f.loop_indices]
        def buf(index):
            return c[d['accessors'][index]['bufferView']]
        ix=np.frombuffer(buf(pr['indices']),'<u2')
        def attr(key,width):
            return np.frombuffer(buf(pr['attributes'][key]),'<f4').reshape(-1,width)[ix]
        xyz=np.array([m.vertices[m.loops[i].vertex_index].co[:] for i in loops])
        uv=np.array([m.uv_layers.active.data[i].uv[:] for i in loops])
        check(np.max(abs(xyz-attr('POSITION',3)[:,[0,2,1]]*[1,-1,1]))<1e-6,'face correspondence')
        check(np.max(abs(uv-attr('TEXCOORD_0',2)*[1,-1]-[0,1]))<2e-6,'UV correspondence')
        actual=np.array([[*m.loops[i].tangent[:],m.loops[i].bitangent_sign] for i in loops])
        actual=actual[:,[0,2,1,3]]*[1,1,-1,1]
        stored=attr('TANGENT',4)
        delta=float(np.linalg.norm(stored[:,:3]-actual[:,:3],axis=1).max())
        check(delta<.001 and np.array_equal(stored[:,3],actual[:,3]),'Mikk '+label)
        state[label]=dict(corners=len(ix),max_vector_error=delta,sign_mismatch=0)
    return state


def verify(root,out,create,atlas_size=(4096,2048)):
    gl,lab=r19.imports(root)
    src=root/'input'/'models'
    models=out/'models'
    leaf=gl.FILES['Leaf']
    gl.read(src/leaf,LEAF)
    check(digest(src/CLIP)==ANIM and digest(src/(NAMES[1]+'.fbx'))==FBX,'R22 C')
    _,frame=load_fbx(src/(NAMES[0]+'.fbx'))
    _,boxes=load_fbx(src/(NAMES[1]+'.fbx'))
    if create:
        check(root not in out.parents and not (models/(NAMES[1]+'.fbx')).exists()
              and not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'fresh external FBX')
        export_leaf(out,boxes,atlas_size)
    d,c=gl.read(models/leaf)
    lab.reset()
    obj=lab.load(models/leaf)
    ref=geometry(obj)
    state=tangents(d,c,obj.data)
    mesh,proxy=load_fbx(models/(NAMES[1]+'.fbx'))
    result=compare(ref,mesh)
    seats=contact(ref,2)
    fbx_seats=contact(geometry(mesh),2)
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
    check(f[1][-2-len(c):-2]==c,'clip leaf')
    for im in d['images']:
        tex=out/'textures'/(im['name']+('.png' if im['mimeType']=='image/png' else '.jpg'))
        check(tex.read_bytes()==c[im['bufferView']],'external map')
        if im["name"].startswith("T_VeyrOakFront_"):
            check(unpack(">II",c[im["bufferView"]][16:24])==atlas_size,"unexpected PNG dimensions")
    lab.opt=SimpleNamespace(candidate=models,quick=True)
    clip=lab.animate()
    motion=sweep(frame,proxy[0])
    check(motion['continuous_lower_mm']>0,'overlap')
    return dict(glb_contacts=seats,fbx_contacts=fbx_seats,fbx=result,fbx_units=units,proxy=motion,
                clip=clip,tangents=state,blender=bpy.app.version_string,unreal='NOT_RUN')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    report=verify(Path(args[0]).resolve(),Path(args[1]).resolve(),'--create' in args,(1024,2048) if "--budget" in args else (4096,2048))
    print('R23_CHECK '+json.dumps(report,sort_keys=True,allow_nan=False))
