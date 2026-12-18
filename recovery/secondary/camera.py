"""Reopen GLBs into a fresh scene for each batch. No edited source object enters the B pass."""
import bpy,sys,math,json,bmesh
from mathutils import Vector
from pathlib import Path
src,asset,v,kind,dest=sys.argv[sys.argv.index('--')+1:][:5]
dst=Path(dest).resolve();dst.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=24
tick=asset=='tick'
def load(p):
    old=set(s.objects)
    bpy.ops.import_scene.gltf(filepath=str(p.resolve()))
    return [ob for ob in s.objects if ob not in old and ob.type=='MESH' and ob.name!='Icosphere']
def support(source):
    m=load(Path(source)/'SM_Guild_RecruitBed.glb')[0].data
    ix=next(i for i,mat in enumerate(m.materials) if mat.name=='M_Wool')
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==ix],context='FACES')
    bm.to_mesh(m);bm.free();m.update()
    return m
name='SK_OssuaryTick_S06' if tick else 'SM_RecruitWool_S06'
if v=='A':load(Path(src)/('OssuaryTick.glb' if tick else 'SM_Guild_RecruitBed.glb'))
else:
    if not tick:support(src)
    obs=load(Path(asset)/'export'/(name+('_LOD1' if v=='L' else '')+'.glb'))
    assert len(obs)==1
for ob in s.objects:
    if ob.name=='Icosphere':ob.hide_render=True
s.render.engine='CYCLES'
s.cycles.samples=20
s.cycles.use_denoising=False
s.view_settings.exposure=-.52
s.cycles.seed=1806
s.cycles.max_bounces=4
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('neutral');s.world.color=(.24,.27,.32)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00015))
ground=bpy.context.object
mat=bpy.data.materials.new('floor');mat.diffuse_color=(.118,.128,.145,1);ground.data.materials.append(mat)
def track(o,p,t):
    o.location=p
    o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object;s.camera=cam
cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.01
lamps=[]
for _ in range(3):
    bpy.ops.object.light_add(type='AREA')
    lamps.append(bpy.context.object)
def lighting(w,c):
    for ob,a,b in zip(lamps,day,rake):
        p,e,d,h=a
        ob.data.energy=e*(1-w)+b[1]*w
        ob.data.size=d*(1-w)+b[2]*w
        ob.data.color=Vector(h).lerp(Vector(b[3]),w)
        track(ob,Vector(c)+Vector(p).lerp(Vector(b[0]),w),c)
day=[((-.72,-1.13,1.71),121,1.63,(1,.91,.80)),((1.45,-.54,.92),47,1.5,(.63,.8,1)),((.51,1.19,1.06),92,1.10,(1,.87,.68))]
rake=[((1.21,.39,.45),72,.42,(1,.61,.32)),((-1.15,-.52,1.04),85,1.07,(.61,.80,1)),((.02,-1.16,.65),21,.95,(1,.86,.75))]
# Relative to the point 1.65 m ahead of the proxy capsule, not a measured scene.
pitch=math.radians(26)
forward=Vector((0,math.cos(pitch),-math.sin(pitch)))
up=Vector((0,math.sin(pitch),math.cos(pitch)))
eye=Vector((.45,-1.65,.96))-3.5*forward+.60*up
views={'play':(eye,eye+forward,18)}
if tick:views.update(whole=((.86,-1.37,.78),(0,-.005,.168),36),detail=((.313,-.673,.389),(.05,-.228,.241),59))
else:views.update(whole=((1.56,-2.62,2.1),(0,0,.358),39),detail=((.581,-.884,.756),(.252,-.357,.519),67))
s.render.resolution_percentage=100
s.render.resolution_x=960;s.render.resolution_y=540
def render(file):
    s.render.filepath=str(dst/(file+'.png'))
    bpy.ops.render.render(write_still=True)
motion=kind in ['game','close']
if motion:
    # Shallow alternate floor stripes at 25 cm intervals give fixed slip reference.
    mat.use_nodes=True;nt=mat.node_tree
    loc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(loc.outputs['Object'],sep.inputs[0])
    def mathnode(op,u,b):
        node=nt.nodes.new('ShaderNodeMath');node.operation=op
        nt.links.new(u,node.inputs[0])
        if isinstance(b,float):node.inputs[1].default_value=b
        else:nt.links.new(b,node.inputs[1])
        return node.outputs[0]
    def lines(axis):return mathnode('LESS_THAN',mathnode('FRACT',mathnode('MULTIPLY',sep.outputs[axis],4.),0.),.017)
    grid=mathnode('MAXIMUM',lines(0),lines(1))
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.105,.121,.137,1);mix.inputs[2].default_value=(.22,.23,.24,1)
    nt.links.new(grid,mix.inputs[0]);nt.links.new(mix.outputs[0],nt.nodes.get('Principled BSDF').inputs['Base Color'])
    s.cycles.samples=3 if kind=='close' else 2;s.cycles.max_bounces=2
    s.render.resolution_x=640;s.render.resolution_y=360
    s.render.use_persistent_data=True
    arm=next(ob for ob in s.objects if ob.type=='ARMATURE')
    for f in range(*map(int,sys.argv[-3:])):
        s.frame_set(f)
        root=arm.matrix_world@arm.pose.bones['Root'].head
        w=.5-.5*math.cos(math.pi*max(0,min(1,(f-138)/120)))
        lighting(w,root+Vector((0,0,.18)))
        p,t,l=views['play' if kind=='game' else 'whole']
        if kind=='close':p=(1.34,-1.04,.654);t=(0,0,.145);l=38
        track(cam,Vector(p)+root,Vector(t)+root);cam.data.lens=l
        render('%04d'%f)
else:
    s.frame_set(0)
    if kind=='preview':s.cycles.samples=5;s.render.resolution_x=640;s.render.resolution_y=360
    for view,(p,t,l) in views.items():
        if kind=='whole' and view!='whole':continue
        if v=='L' and view=='detail':continue
        if kind=='preview' and view=='play':continue
        for w,light in enumerate(['day','rake']):
            lighting(w,(0,0,.18 if tick else .46))
            track(cam,p,t);cam.data.lens=l
            render(f'{view}-{light}-{v}')
            if kind=='preview':break
    (dst/'shots.json').write_text(json.dumps(dict(views={k:[list(p),list(t),l] for k,(p,t,l) in views.items()},day=day,rake=rake,exposure=s.view_settings.exposure,samples=s.cycles.samples,seed=s.cycles.seed),indent=2)+'\n')
