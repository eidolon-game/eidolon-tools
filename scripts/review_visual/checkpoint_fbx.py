"""Re-use R11's readback checks. Preserve the existing single triangulated UCX."""
from pathlib import Path
import sys
import json
from hashlib import sha256
from unittest.mock import patch
import bpy
import numpy as np

args=sys.argv[sys.argv.index('--')+1:]
root,dst=[Path(s).resolve() for s in args[:2]]
verify=args[2:]==['--verify']
sys.path.insert(0,str(root/'proof'))
from veyr_fbx import geometry,compare,check,fbx_header
from threshold_assets import read,FILES,PINS

name=Path(FILES['Coals']).stem
hull='UCX_'+name+'_00'
original=root/'input/models'/(name+'.fbx')
check(sha256(original.read_bytes()).hexdigest()=='e3638caa29ae0c7a81fae80a9f1a1ea28a896c2ca2cacd2af0da6a1d9b5395ee','FBX drift')
glb=root/'candidate'/(name+'.glb')
target=dst/'models'/original.name
check(verify or (not dst.exists() and root not in dst.parents and
      not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in dst.parents)),'external output')
if not verify:
    target.parent.mkdir(parents=True)
    (dst/'textures').mkdir()
d,raw=read(glb)
a,old=read(root/'input'/glb.name,PINS['Coals'])
for im in d['images']:
    k=im['name']+'.jpg'
    data=raw[im['bufferView']]
    check((root/'input/textures'/k).read_bytes()==old[im['bufferView']],'reference '+k)
    check(data==((root/'candidate/textures'/k).read_bytes() if k.startswith('T_Coals') else old[im['bufferView']]),'texture '+k)
    path=dst/'textures'/k
    if not verify:
        path.write_bytes(data)
    check(path.read_bytes()==data,'texture drift '+k)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
    check(set(bpy.context.scene.objects.keys())=={name,hull},'contract')
    o=bpy.data.objects[hull]
    check(len(o.data.vertices)==34 and len(o.data.polygons)==64,'UCX')
    return np.array([o.matrix_world@v.co for v in o.data.vertices]),[tuple(p.vertices) for p in o.data.polygons]


xyz,polys=load(original)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
obj=bpy.context.object
ref=geometry(obj)
if not verify:
    for im in bpy.data.images:
        if im.name.startswith('T_'):
            p=str(dst/'textures'/(im.name+'.jpg'))
            im.filepath_raw=p
            if im.packed_file:
                im.unpack(method='REMOVE')
            im.filepath=p
            im.reload()
            check(im.size[0]==512,'image')
    mesh=bpy.data.meshes.new(hull)
    mesh.from_pydata(xyz.tolist(),[],polys)
    mesh.update()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(hull,mesh))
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
new,faces=load(target)
check(b'/workspace/' not in target.read_bytes() and str(dst).encode() not in target.read_bytes(),'absolute link')
check(faces==polys and np.allclose(xyz,new,atol=1e-6,rtol=0),'changed convex hull')
check(fbx_header(target)==fbx_header(original),'unit or axis')
report=compare(ref,bpy.data.objects[name])
required={'T_'+k+'_'+ch+'.jpg' for k in ('IronForged','Coals') for ch in ('BC','N')}
images={Path(bpy.path.abspath(i.filepath)).resolve() for i in bpy.data.images if i.name.startswith('T_')}
check(all(p.parent==dst/'textures' and p.exists() for p in images) and
      required<={p.name for p in images},'FBX links')
report.update(ucx_max_error_m=float(abs(xyz-new).max()),ucx_vertices=len(new),ucx_faces=len(faces),
              links=sorted(p.name for p in images),unreal='NOT_RUN')
print('EXPORT '+json.dumps(report,sort_keys=True))
