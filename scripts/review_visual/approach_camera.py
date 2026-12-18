"""Reopen the private R12 staging file. Controlled look development only."""
from pathlib import Path
from hashlib import sha256
import sys
import json
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).parent))
from approach_lights import capture,check,envelope,candidate
args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(x).resolve() for x in args[:2]]
quick='--quick' in args
check(not out.exists() and root not in out.parents and not any(
     (p/'.git/HEAD').exists() or (p/'.git').is_file() for p in out.parents),'new external output')
lab=root/'input/R12-placement.blend'
check(sha256(lab.read_bytes()).hexdigest()=='545fac10e84b9fb29c3e90c015f9303f5824fbfb6ad2a79ff41083974062a519','R12 change')
lights,markers,solids,cells=capture(root/'input/game')
out.mkdir(parents=True)
bpy.ops.wm.open_mainfile(filepath=str(lab),load_ui=False)
s=bpy.context.scene
check(len(s.objects)==161 and s.view_settings.exposure==0 and s.camera.data.sensor_width==36,'scene')
s.cycles.samples=6 if quick else 40
s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=(480,320) if quick else (900,600)
s.cycles.seed=711
s.cycles.sample_clamp_indirect=2.5
for light in ('Area','Area.001'):
    s.objects[light].hide_render=True
    s.objects[light].hide_viewport=True


def local(p):
    return (np.array(p)-[500,500,0])*.01


# The R12 laboratory used build_shell only. Restore the occluders from build_map.
for name,bounds in solids.items():
    center=local(bounds.mean(0))
    size=np.ptp(bounds,axis=0)*.01
    if name.startswith('wall_'):
        ob=s.objects[name]
        check(np.allclose(ob.location,center,atol=1e-5) and
              np.allclose(ob.dimensions,size,atol=1e-5),'shell drift '+name)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1,location=center)
        ob=bpy.context.object
        ob.name=name
        ob.dimensions=size
        ob.data.materials.append(bpy.data.materials['lab_stone'])


def point(name,source):
    data=bpy.data.lights.new(name,'POINT')
    data.energy=260
    data.shadow_soft_size=.035
    data.color=(.78,.86,1)
    data.use_nodes=True
    tree=data.node_tree
    def op(kind,a,b):
        n=tree.nodes.new('ShaderNodeMath')
        n.operation=kind
        for i,v in enumerate([a,b]):
            if isinstance(v,(float,int)):
                n.inputs[i].default_value=v
            else:
                tree.links.new(v,n.inputs[i])
        return n.outputs[0]
    distance=tree.nodes.new('ShaderNodeLightPath').outputs['Ray Length']
    radius=tree.nodes.new('ShaderNodeValue')
    radius.name='Distance_m'
    radius.outputs[0].default_value=source['attenuation_radius']*.01
    frac=op('DIVIDE',distance,radius.outputs[0])
    shape=op('MAXIMUM',0,op('SUBTRACT',1,op('POWER',frac,4)))
    tree.links.new(op('MULTIPLY',shape,shape),tree.nodes.get('Emission').inputs['Strength'])
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    obj.location=local(source['position'])
    return obj


actors={name:point(name,x) for name,x in lights.items()}
test=actors['light_secret']
power=test.data.node_tree.nodes['Distance_m'].outputs[0]
camera=s.camera
views={'court':((1500,410,154),(1500,1100,100),19),
       'east':((1500,655,153),(1895,1100,74),39),
       'approach':((188,485,158),(500,570,90),32)}
def shoot(tag,key):
    pos,target,focal=views[key]
    camera.location=local(pos)
    camera.rotation_euler=(Vector(local(target))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=focal
    s.render.filepath=str(out/(tag+'-'+key+'.png'))
    bpy.ops.render.render(write_still=True)


# First isolate the geometry control with identical lighting and no new actor.
if '--seam' in args:
    shoot('raw','court')
verts,faces,stats=envelope(solids)
for name in solids:
    if name.startswith('wall_'):
        s.objects[name].hide_render=True
        s.objects[name].hide_viewport=True
mesh=bpy.data.meshes.new('R13_wall_boundary')
mesh.from_pydata(local(verts).tolist(),[],faces)
mesh.materials.append(bpy.data.materials['lab_stone'])
mesh.update()
s.collection.objects.link(bpy.data.objects.new(mesh.name,mesh))
bpy.context.view_layer.update()
for tag,sources in [('A',lights),('B',candidate(lights))]:
    position=sources['light_secret']['position']
    test.location=local(position)
    check(power.default_value==7, "unexpected radius")
    for key in views:
        shoot(tag,key)
    if not quick:
        s.render.filepath='//view.png'
        camera.location=local(views['court'][0])
        camera.rotation_euler=(Vector(local(views['court'][1]))-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=views['court'][2]
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(tag+'-lighting.blend')),compress=True,copy=True)
(out/'cameras.json').write_text(json.dumps(views,indent=2)+'\n')
