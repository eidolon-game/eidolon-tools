"""Render only from a new Blender import. Same lens, exposure and lighting across A/B."""
import sys
import argparse
import json
from hashlib import sha256
from pathlib import Path
from math import cos,pi
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_rig import check,PIN,CLIP

SHOTS={'game':((1.57,-2.52,1.56),(0,-.055,1.18),18),
       'crown':((1.41,-2.30,2.52),(0,-.22,1.85),35)}
LIGHTS=[
    ('Soft key',(-1.25,-2.3,3.8),(1,.91,.81),2.6,(295,22)),
    ('Grazing',(-2.01,.26,2.37),(1,.64,.40),.7,(0,260)),
    ('Return',(1.13,-1.62,2.65),(.64,.79,1),2.4,(72,95)),
    ('Rim',(1.32,1.71,2.95),(.58,.8,1),1.2,(172,197))]
FLOOR=.001
CONTACT=(0,0,1.42)


def aim(o,point):
    o.rotation_euler=(Vector(point)-o.location).to_track_quat('-Z','Y').to_euler()


def setup(source,width,samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=24
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=samples
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.cycles.max_bounces=1
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=1
    s.cycles.seed=2701
    s.cycles.use_animated_seed=False
    s.cycles.sample_clamp_indirect=2
    s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG'
    s.render.resolution_percentage=100
    s.render.resolution_x,s.render.resolution_y=width,width*9//16
    s.render.threads_mode='FIXED'
    s.render.threads=2
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=0
    s.world=bpy.data.worlds.new('Studio sky')
    s.world.use_nodes=True
    nt=s.world.node_tree
    sky=nt.nodes.get('Background')
    path=nt.nodes.new("ShaderNodeLightPath")
    blend=nt.nodes.new("ShaderNodeMixRGB")
    blend.inputs[1].default_value=(.145,.182,.205,1)
    blend.inputs[2].default_value=(.036,.047,.058,1)
    nt.links.new(path.outputs['Is Camera Ray'],blend.inputs[0])
    nt.links.new(blend.outputs[0],sky.inputs[0])
    bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=False)
    if sha256(source.read_bytes()).hexdigest()!=PIN:
        check(len(bpy.data.actions)==1 and bpy.data.actions[0].name.startswith(CLIP),'reimported motion')
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,FLOOR))
    plane=bpy.context.object
    plane.name='Test surface'
    m=bpy.data.materials.new('Matte slate | proof only')
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.073,.081,.090,1)
    bs.inputs['Roughness'].default_value=.82
    bs.inputs['Emission Color'].default_value=(.027,.036,.045,1)
    bs.inputs['Emission Strength'].default_value=1
    plane.data.materials.append(m)
    lamps=[]
    for name,pos,rgb,size,power in LIGHTS:
        bpy.ops.object.light_add(type='AREA',location=pos)
        l=bpy.context.object
        l.name=name
        l.data.color=rgb
        l.data.size=size
        l.data.shape='DISK'
        aim(l,CONTACT)
        lamps.append((l,power))
    bpy.ops.object.camera_add()
    s.camera=c=bpy.context.object
    c.data.sensor_fit='HORIZONTAL'
    c.data.sensor_width=36
    c.data.clip_start=.02
    return s,c,lamps


def blend(frame):
    if frame<30 or frame>=136:
        return 0.
    if frame<61:
        return .5-.5*cos(pi*(frame-30)/31)
    if frame<=103:
        return 1.
    return .5+.5*cos(pi*(frame-103)/33)


def main(source,out,mode,width,samples,first,last):
    check(not out.exists() and not any((p/'.git/HEAD').exists() or (p/'.git').is_file() for p in out.parents),'fresh directory')
    out.mkdir(parents=True)
    s,c,lights=setup(source,width,samples)
    def photo(shot,i,b,label):
        s.frame_set(i)
        for light,(w0,w1) in lights:
            light.data.energy=w0+(w1-w0)*b
        loc,target,mm=SHOTS[shot]
        c.location=loc
        c.data.lens=mm
        aim(c,target)
        s.render.filepath=str(out/(label+'.png'))
        bpy.ops.render.render(write_still=True)
    if mode=='movie':
        for frame in range(first,last+1):
            photo('game',frame,blend(frame),'%03d'%frame)
    else:
        for shot in SHOTS:
            for light,b in [('soft',0.),('raking',1.)]:
                photo(shot,65,b,shot+'-'+light)
    (out/'setup.json').write_text(json.dumps(dict(sha256=sha256(source.read_bytes()).hexdigest(),
        blender=bpy.app.version_string,unreal='NOT_RUN',lights=LIGHTS,target=CONTACT,shots=SHOTS,plane_z_m=FLOOR,
        blend=[blend(i) for i in range(first,last+1)] if mode=='movie' else None,
        first=first if mode=='movie' else 65,last=last if mode=='movie' else 65,
        width=width,samples=samples),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=lambda x:Path(x).resolve())
    cli.add_argument('out',type=lambda x:Path(x).resolve())
    cli.add_argument('--mode',choices=['movie','stills'],default='movie')
    cli.add_argument('--width',type=int,default=704)
    cli.add_argument('--samples',type=int,default=22)
    cli.add_argument('--first',type=int,default=0)
    cli.add_argument('--last',type=int,default=143)
    main(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
