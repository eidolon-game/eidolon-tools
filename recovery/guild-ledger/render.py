"""Render REIMPORTED GLBs. A and B differ only in mesh and material."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
source=Path(args[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
    objs=list(set(bpy.data.objects)-before)
    assert len(objs)==1
    return objs[0]
desk=load(source/'SM_Guild_RegistrationDesk.glb')
books={'A':load(source/'SM_Guild_Ledger.glb'),'B':load(Path('export/SM_Guild_Ledger_S05.glb')),'L':load(Path('export/SM_Guild_Ledger_S05_LOD1.glb'))}
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=44 if 'quick' not in args else 5
s.cycles.use_denoising=False
s.view_settings.exposure=-.68
s.cycles.seed=1505
s.cycles.max_bounces=5
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('neutral')
s.world.color=(.19,.203,.22)
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-1.05))
ground=bpy.context.object
mat=bpy.data.materials.new('grey');mat.diffuse_color=(.14,.15,.17,1);ground.data.materials.append(mat)
bpy.ops.object.camera_add()
cam=bpy.context.object
s.camera=cam
cam.data.sensor_width=36
cam.data.sensor_fit='HORIZONTAL'
cam.data.clip_start=.01
def aim(o,p,t):
    o.location=p
    o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
lamps=[]
for _ in range(3):
    bpy.ops.object.light_add(type='AREA')
    lamps.append(bpy.context.object)
# All coordinates are in metres relative to the centre of the writing surface.
lights={'day':[[[-.78,-.74,1.18],39,.85,[1,.91,.79]],[[.61,.24,.82],18,.77,[.73,.86,1]],[[-.6,.84,.45],10,.51,[1,.88,.74]]],
        'rake':[[[.67,-.45,.28],28,.37,[1,.65,.33]],[[-1.19,.5,.69],31,.80,[.6,.82,1]],[[-.46,-.36,.92],9,.73,[1,.92,.82]]]}
pitch=math.radians(19)
forward=Vector((0,math.cos(pitch),-math.sin(pitch)))
up=Vector((0,math.sin(pitch),math.cos(pitch)))
eye=Vector((.12,-.995,-.09))-3.50*forward+.60*up
views={
    'folio':[[-.155,-.591,.543],[-.33,-.087,.018],39],
    'macro':[[-.131,-.399,.119],[-.315,-.199,.016],69],
    'corner':[[.047,-.309,.091],[-.121,-.185,.022],64],
    'play':[list(eye),list(eye+forward),18],
    'fit':[[1.04,-1.55,.42],[.61,.2,.125],55],
    'support':[[1.04,-1.55,.42],[.61,.2,.125],55]}
Path('renders').mkdir(exist_ok=True)
Path('proof').mkdir(exist_ok=True)
Path('proof/cameras.json').write_text(json.dumps(dict(views=views,lights=lights,samples=s.cycles.samples,seed=s.cycles.seed,sensor=36,pitch_degrees=19,reader_m=[-.33,-.995,.96],exposure=s.view_settings.exposure),indent=2)+'\n')
for key,(pos,target,f) in views.items():
    if len(args)>1 and 'all' not in args and key not in args:continue
    aim(cam,pos,target);cam.data.lens=f
    s.render.resolution_x=1600 if key=='play' else 1080
    s.render.resolution_y=900 if key=='play' else 720
    s.render.resolution_percentage=60 if 'quick' in args else 100
    desk.scale=(1,1.1,.85) if key in ('support','fit') else (1,1,1)
    desk.location=(0,0,-1.05*desk.scale.z)
    for mood,settings in lights.items():
        if key in ('support','fit') and mood!='day':continue
        for lamp,(p,w,r,c) in zip(lamps,settings):
            lamp.data.shape='DISK';lamp.data.size=r;lamp.data.energy=w;lamp.data.color=c
            aim(lamp,p,(-.33,-.06,.02) if key not in ('support','fit') else (.61,.20,.12))
        for test in ('AB' if key!='play' else 'ABL') if key not in ('support','fit') else (('safe',) if key=='fit' else ('high','seat')):
            if 'revised' in args and test=='A':continue
            active=test if key not in ('support','fit') else 'B'
            for k,b in books.items():
                b.hide_render=(active!=k)
                b.location=(.61,.20,.2465 if test=='high' else 0) if key in ('support','fit') else (-.33,-.06,.001332 if active!='A' else 0)
                if key=='fit': b.location=(.76,.04,.00146858215)
                b.rotation_euler.z=math.radians(-10 if key in ('support','fit') else 7)
            s.render.filepath=str(Path('renders',f'{key}-{mood}-{test}.png').resolve())
            bpy.ops.render.render(write_still=True)
