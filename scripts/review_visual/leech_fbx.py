"""Private R27 FBX transfer. PBR is explicit in the sidecar, independent of FBX links."""
import argparse
import sys
import json
from pathlib import Path
from hashlib import sha256
import bpy
import numpy as np
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_rig import (load,check,blob,TIMES,FPS,CLIP)
from leech_readback import extract,authored,fresh,xyz

FBX='MortarLeech.fbx'


def links(pair):
    doc=pair[0]
    slots={}
    files={}
    for material in doc['materials']:
        p=material['pbrMetallicRoughness']
        src={}
        for suffix,ref in [('N',material['normalTexture']),('BC',p['baseColorTexture']),
                           ('MR',p['metallicRoughnessTexture'])]:
            im=doc['images'][doc['textures'][ref['index']]['source']]
            payload=blob(pair,im['bufferView'])
            name='T_'+im['name'].replace('-0','')+'_'+suffix+('.png' if im['mimeType']=='image/png' else '.jpg')
            check(files.get(name,payload)==payload,'overlapping names')
            files[name]=payload
            src[suffix]=name
        src.update(normal_scale=material['normalTexture'].get('scale',1),
                   base_color_factor=p.get('baseColorFactor',[1]*4),
                   roughness_factor=p.get('roughnessFactor',1),metallic_factor=p.get('metallicFactor',1),
                   double_sided=material.get('doubleSided',False))
        slots[material['name']]=src
    return dict(slots=slots,sha256={k:sha256(v).hexdigest() for k,v in files.items()}),files


def build(path,folder):
    from io_scene_fbx import export_fbx_bin
    check(not folder.exists() and not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in folder.parents),'fresh directory')
    info,files=links(load(path))
    folder.mkdir(parents=True)
    (folder/'textures').mkdir()
    (folder/'PBR.json').write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
    for name,payload in files.items():
        (folder/'textures'/name).write_bytes(payload)
    s=fresh(path)
    s.frame_start,s.frame_end=0,len(TIMES)-1
    s.frame_set(0)
    mesh=bpy.data.objects['MortarLeech']
    [rig]=[o for o in s.objects if o.type=='ARMATURE']
    check(rig.animation_data.action.name.startswith(CLIP),'clip')
    rig.animation_data.action.name=CLIP
    for im in bpy.data.images:
        if not im.packed_file:
            continue
        data=im.packed_file.data
        [name]=[n for n,b in files.items() if b==data]
        p=str(folder/'textures'/name)
        im.filepath_raw=p
        im.unpack(method='REMOVE')
        im.filepath=p
        im.reload()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    mesh.select_set(True)
    rig.select_set(True)
    orig=export_fbx_bin._gen_vid_path
    def relative(img,scene):
        _,ref=orig(img,scene)
        check('textures/' in ref and '..' not in ref,'FBX map')
        return ref,ref
    with patch.object(export_fbx_bin,'_gen_vid_path',relative):
        bpy.ops.export_scene.fbx(filepath=str(folder/FBX),object_types={'ARMATURE','MESH'},use_selection=True,
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',mesh_smooth_type='FACE',
            use_tspace=True,add_leaf_bones=False,use_mesh_modifiers=False,axis_forward='-Z',axis_up='Y',
            bake_anim=True,bake_anim_step=1,bake_anim_simplify_factor=0,bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False,path_mode='RELATIVE',embed_textures=False)


def verify(path,folder):
    check(b'/workspace/' not in (folder/FBX).read_bytes() and
          str(folder).encode() not in (folder/FBX).read_bytes(),'absolute path')
    pair=load(path)
    info,files=links(pair)
    check(json.loads((folder/'PBR.json').read_text())==info,'material factors')
    for name,payload in files.items():
        check((folder/'textures'/name).read_bytes()==payload,'material map')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=FPS
    bpy.ops.import_scene.fbx(filepath=str(folder/FBX),use_image_search=False,anim_offset=0.)
    [mesh]=[o for o in s.objects if o.type=='MESH']
    [rig]=[o for o in s.objects if o.type=='ARMATURE']
    check(rig.animation_data and rig.animation_data.action,'animation')
    check(np.allclose(list(rig.animation_data.action.frame_range),[0,144]),'FBX duration')
    check(len(rig.data.bones)==12,'FBX bones')
    check(set(m.name for m in mesh.data.materials)==set(info['slots']),'FBX material slots')
    part,faces,tri,data=extract(pair)
    check(len(mesh.data.polygons)==len(tri),'FBX triangles')
    ix=np.array([tuple(f.vertices) for f in mesh.data.polygons])
    check(np.array_equal(ix,tri),'FBX triangle order')
    indices=data['JOINTS_0']
    rest=np.c_[data['POSITION'],np.ones(len(indices))]
    weights=data['WEIGHTS_0']
    influence=[]
    for j in range(len(rig.data.bones)):
        ids,slots=np.where((indices==j)&(weights>0))
        influence.append((ids,weights[ids,slots,None],rest[ids]))
    uv=np.vstack([pair_attr(pair,p) for p in pair[0]['meshes'][0]['primitives']])
    uv_ref=(uv[tri.ravel()]*[1,-1]+[0,1])
    uv_fb=np.asarray([k.uv[:] for k in mesh.data.uv_layers.active.data])
    uv_delta=float(abs(uv_fb-uv_ref).max())
    check(uv_delta<1e-5,'FBX UV')
    dev=[]
    for i,transforms in enumerate(authored(pair)):
        s.frame_set(i)
        v=xyz(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        expected=np.zeros_like(v)
        for M,(ids,w,base) in zip(transforms,influence):
            expected[ids]+=(base@M.T)*w
        residual=np.linalg.norm(v-expected[:,[0,2,1]]*[1,-1,1],axis=1)
        dev.append(float(residual.max()*1000))
    check(max(dev)<.03,'FBX vertex displacement')
    return dict(samples=len(dev),max_mm=round(max(dev),6),worst_frame=int(np.argmax(dev)),
                max_uv=round(uv_delta,8),bones=len(rig.data.bones),vertices=len(v),triangles=len(tri),
                material_slots=len(info['slots']),sidecar_images=len(files),fps=FPS,
                blender=bpy.app.version_string,unreal='NOT_RUN')


def pair_attr(pair,p):
    from leech_rig import arr
    return arr(pair,p['attributes']['TEXCOORD_0'])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('source','folder'):
        cli.add_argument(arg,type=lambda x:Path(x).resolve())
    cli.add_argument('--create',action='store_true')
    opt=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    if opt.create:
        build(opt.source,opt.folder)
    print('FBX_R27 '+json.dumps(verify(opt.source,opt.folder),sort_keys=True,allow_nan=False))
