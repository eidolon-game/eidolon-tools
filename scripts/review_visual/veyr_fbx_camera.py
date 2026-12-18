"""Rephotograph the actual FBX meshes with external PBR maps. See R10 checks."""
import math
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from veyr_fbx import check,NAMES,AXIS,pin
root,dst=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(root/'proof'))
import threshold_blender as camera
check(not dst.exists() and root not in dst.parents and
      not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in dst.parents),'new external output required')
for name in NAMES:
    pin(root/'input',name)
dst.mkdir(parents=True)
camera.opt=SimpleNamespace(out=dst,quick=False)


def pbr(material,folder):
    # Rewire all maps by slot, as required in the engine. No material inferred from a fallback.
    material.use_nodes=True
    nodes=material.node_tree.nodes
    link=material.node_tree.links.new
    nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial')
    bs=nodes.new('ShaderNodeBsdfPrincipled')
    link(bs.outputs[0],out.inputs[0])
    def texture(suffix):
        name=material.name.split('.')[0][2:]
        path=folder/'textures'/('T_'+name+'_'+suffix+'.jpg')
        check(path.read_bytes()==(root/'input'/'textures'/path.name).read_bytes(),'texture')
        node=nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(path),check_existing=False)
        node.image.colorspace_settings.name='sRGB' if suffix=='BC' else 'Non-Color'
        return node.outputs[0]
    link(texture('BC'),bs.inputs['Base Color'])
    normal=nodes.new('ShaderNodeNormalMap')
    link(texture('N'),normal.inputs['Color'])
    link(normal.outputs[0],bs.inputs['Normal'])
    sep=nodes.new('ShaderNodeSeparateColor')
    link(texture('ORM'),sep.inputs[0])
    link(sep.outputs[1],bs.inputs['Roughness'])
    link(sep.outputs[2],bs.inputs['Metallic'])


for tag,folder,suffix in [('A',root/'input','.fbx'),('B',root/'candidate','.fbx'),('control',root/'input','.glb')]:
    scene=camera.reset()
    scene.cycles.samples=32
    for name in NAMES:
        path=folder/'models'/(name+suffix)
        if suffix=='.fbx':
            bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
        else:
            bpy.ops.import_scene.gltf(filepath=str(path))
        mesh=bpy.data.objects[name]
        for m in mesh.data.materials:
            pbr(m,folder)
    for o in scene.objects:
        o.hide_render=o.name.startswith('UCX_')
    mesh.location=AXIS
    mesh.rotation_mode='XYZ'
    mesh.rotation_euler.z=math.radians(-38)
    camera.light((-1.4,-1.7,2.85),(1,.74,.46),170,1.2,(-.64,-.1,1.6))
    camera.light((1.5,-1.2,2.25),(.48,.65,1),110,1.8,(0,0,1.45))
    camera.light((.2,1.9,1.6),(1,.55,.3),105,1.2,(-.6,0,1.4))
    camera.light((-.30,-.64,1.94),(1,.91,.74),3,.25,(-.64,-.1,1.90))
    camera.photo(scene,tag,(-.484,-.407,2.012),(-.634,-.135,1.91),65)
