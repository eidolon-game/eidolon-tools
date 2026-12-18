"""Re-import and photograph R10 in Blender 4.3.2. Only explicit lab lights, no UE simulation."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from threshold_assets import AXIS, FILES, PINS, check, read


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.world=bpy.data.worlds.new('ambient')
    s.world.color=(.019,.024,.038)
    s.render.fps=60
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=6 if opt.quick else 64
    s.cycles.seed=711
    s.cycles.use_adaptive_sampling=False
    s.cycles.max_bounces=5
    s.cycles.use_denoising=False
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=0
    return s


def load(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    o=bpy.context.object
    check(o.type=='MESH' and o.data.uv_layers.active is not None, 'mesh')
    return o


def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def light(pos,rgb,power,diameter,target=None):
    bpy.ops.object.light_add(type='AREA' if target else 'POINT',location=pos)
    obj=bpy.context.object
    obj.data.energy=power
    obj.data.color=rgb
    if target:
        obj.data.size=diameter
        aim(obj,target)
    else:
        obj.data.shadow_soft_size=diameter/2
    return obj


def photo(s,key,pos,target,lens):
    if s.camera is None:
        bpy.ops.object.camera_add()
        s.camera=bpy.context.object
    c=s.camera
    c.data.sensor_fit,c.data.sensor_width,c.data.lens,c.data.clip_start='HORIZONTAL',36,lens,.015
    c.location=pos
    aim(c,target)
    s.render.resolution_x,s.render.resolution_y=(480,320) if opt.quick else (1080,720)
    s.render.filepath=str(opt.out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(s.render.filepath,check_existing=False)
    v=np.empty(len(im.pixels),dtype=np.float32)
    im.pixels.foreach_get(v)
    y=v.reshape(-1,4)[:,:3] @ [.2126,.7152,.0722]
    bpy.data.images.remove(im)
    return dict(p05_p50_p95=np.percentile(y,[5,50,95]).round(6).tolist(),white=int((y>.98).sum()))


def tree(o,m):
    return BVHTree.FromPolygons([m @ v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons],all_triangles=True)


def hinge(folder,label):
    s=reset()
    fixed,leaf=(load(folder/FILES[k]) for k in ('Frame','Leaf'))
    origins=[tuple(o.location) for o in (fixed,leaf)]
    check(not any(any(p) for p in origins),'moved origin')
    leaf.location=AXIS
    leaf.rotation_mode='XYZ'
    result={}
    if not opt.quick:
        shell=tree(fixed,Matrix.Identity(4))
        values=[]
        for i in range(181):
            m=Matrix.Translation(AXIS) @ Matrix.Rotation(math.radians(-i/2),4,'Z')
            pairs=shell.overlap(tree(leaf,m))
            wood=sum(fixed.material_slots[fixed.data.polygons[j].material_index].name.startswith('M_Oak') for j,k in pairs)
            values.append([i/2,len(pairs),wood])
        test=shell.overlap(tree(leaf,Matrix.Translation(AXIS) @ Matrix.Rotation(math.radians(5),4,'Z')))
        check(test and ((label=='A' and min(row[2] for row in values)>0) or
                        (label!='A' and max(row[1] for row in values)==0)), 'sweep regression')
        result.update(sweep_deg_pairs_wood=values,reverse_5deg_pairs=len(test),
                      triangles=[len(o.data.polygons) for o in (fixed,leaf)])
    light((-1.4,-1.7,2.85),(1,.74,.46),170,1.2,(-.64,-.1,1.6))
    light((1.5,-1.2,2.25),(.48,.65,1),110,1.8,(0,0,1.45))
    light((.2,1.9,1.6),(1,.55,.3),105,1.2,(-.6,0,1.4))
    light((-.30,-.64,1.94),(1,.91,.74),3,.25,(-.64,-.1,1.90))
    leaf.rotation_euler.z=math.radians(-38)
    result['hinge']=photo(s,label+'-hinge',(-.484,-.407,2.012),(-.634,-.135,1.91),65)
    if not opt.quick:
        result['door']=photo(s,label+'-door',(1.4,-4.95,1.66),(0,-.26,1.31),32)
    return result


def animate():
    s=reset()
    load(opt.candidate/'Veyr_open_review.glb')
    leaf=bpy.data.objects['Veyr_leaf']
    fixed=next(o for o in s.objects if o.type=='MESH' and o!=leaf)
    shell=tree(fixed,Matrix.Identity(4))
    errors=[]
    for i in range(145):
        s.frame_set(i)
        x=i/144
        angle=-math.pi/2*x**3*(10+x*(6*x-15))
        ref=Matrix.Translation(AXIS) @ Matrix.Rotation(angle,4,'Z')
        errors.append(float(np.max(abs(np.array(leaf.matrix_world)-np.array(ref)))))
        check(np.allclose(fixed.matrix_world,Matrix.Identity(4),atol=1e-6),'fixed part moved')
        check(not shell.overlap(tree(leaf,leaf.matrix_world)),'animated intersection')
    check(max(errors)<1e-5,'clip timing or pivot '+str(max(errors)))
    return dict(samples=len(errors),max_matrix_error=max(errors),triangle_pairs=0)


def room(game):
    script=game/'scripts/create_first_descent_floor.py'
    check(sha256(script.read_bytes()).hexdigest()=='eb06999a06fca3533fc5b9437bede71285545d05263b39cb651e1a1d7fb2c2c4','generator')
    spec=importlib.util.spec_from_file_location('floor',script)
    g=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    check(sha256(g.LAYOUT_PATH.read_bytes()).hexdigest()=='6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf','layout')
    level,cells,_=g.read_layout()
    x,y=g.center(level['checkpoint'],level['cell_cm'])
    check((x,y)==(500,500),'checkpoint')
    # Neutral limestone reference, world-space noise in metres, identical for both exposures.
    m=bpy.data.materials.new('lab_stone')
    m.use_nodes=True
    nodes,links=m.node_tree.nodes,m.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.79
    coord=nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def noise(scale):
        node=nodes.new('ShaderNodeTexNoise')
        node.inputs['Scale'].default_value=scale
        node.inputs['Detail'].default_value=6
        node.inputs['Roughness'].default_value=.68
        links.new(coord,node.inputs['Vector'])
        return node.outputs[0]
    ramp=nodes.new('ShaderNodeValToRGB')
    for el,pos,col in zip(ramp.color_ramp.elements,(.32,.68),((.038,.029,.024,1),(.26,.235,.21,1))):
        el.position,el.color=pos,col
    links.new(noise(3.2),ramp.inputs[0])
    links.new(ramp.outputs[0],bs.inputs['Base Color'])
    prev=None
    for scale,dist in [(19,.014),(195,.0015)]:
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=dist
        links.new(noise(scale),bump.inputs['Height'])
        if prev is not None:
            links.new(prev,bump.inputs['Normal'])
        prev=bump.outputs[0]
    links.new(prev,bs.inputs['Normal'])
    def place(label,center,size):
        bpy.ops.mesh.primitive_cube_add(size=1,location=((center[0]-x)/100,(center[1]-y)/100,center[2]/100))
        o=bpy.context.object
        o.name=label
        o.dimensions=[v/100 for v in size]
        o.data.materials.append(m)
    g.build_shell(level,cells,place)


def brazier():
    s=reset()
    if not opt.quick: s.cycles.samples=112
    load(opt.source/FILES['Coals'])
    room(opt.source/'game')
    light((-1.6,1.4,2.4),(.42,.60,1),58,1.6,(0,0,.62))
    light((1.1,-.53,1.94),(.58,.68,.94),21,.78,(0,0,.7))
    result={}
    for label in ('A','B'):
        if label=='B':
            light((0,0,1.26),(1,.247,.052),43,.19).name='R10_ember_bounce'
        result[label]=photo(s,label+'-brazier',(-2.28,.63,1.51),(0,0,.57),40)
        if label=='B' and not opt.quick:
            s.render.filepath='//brazier.png'
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(opt.out/'Checkpoint_light.blend'),compress=True,copy=True)
        if not opt.quick:
            result[label+'-detail']=photo(s,label+'-coals',(-.91,.37,1.59),(0,0,.943),50)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('source','candidate','out'):
        cli.add_argument(arg,type=lambda p:Path(p).resolve())
    cli.add_argument('--detail',type=lambda x:Path(x).resolve())
    cli.add_argument('--quick',action='store_true')
    opt=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    check(not opt.out.exists() and not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in opt.out.parents)
          and not any(p in opt.out.parents for p in [opt.source,opt.candidate]),'new external output required')
    for k,name in FILES.items():
        read(opt.source/name,PINS[k])
    opt.out.mkdir(parents=True)
    results=dict(blender=bpy.app.version_string,unreal='NOT_RUN')
    for label,folder in [('A',opt.source),('B',opt.candidate)]:
        results[label]=hinge(folder,label)
    if opt.detail:
        results['C']=hinge(opt.detail,'C')
    results['coals']=brazier()
    results['clip']=animate()
    (opt.out/'comparison.json').write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
    print(results['clip'])
