"""Test placement of the R12 prop beside the respawn. Analysis only, cm in Game's frame."""
import importlib.util
import json
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np

args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
sys.path.insert(0,str(root/'proof'))
import threshold_blender as b
from threshold_assets import check
game=root/'input/game'


def pin(relative,digest):
    path=game/relative
    check(sha256(path.read_bytes()).hexdigest()==digest,'source changed '+relative)
    return path


mode=pin('Source/Eidolon/EidolonAbyssFloorGameMode.cpp',
         'bb13b973eb811817c5f704b4a9a374269c6b9c6f3da559c77e6e99316363ce6e').read_text()
character=pin('Source/Eidolon/EidolonCharacter.cpp',
              'eaefe6d34e1bd7f8d42e5e33bca43dfa7e2808a2ecf20deaa4f834c979dead06').read_text()
check('InitCapsuleSize(42.f, 96.f)' in character and 'Checkpoint->GetActorLocation() + FVector(0, 0, 110)' in mode
      and 'Player->TeleportTo(Respawn, Checkpoint->GetActorRotation())' in mode,'respawn')
script=pin('scripts/create_first_descent_floor.py','eb06999a06fca3533fc5b9437bede71285545d05263b39cb651e1a1d7fb2c2c4')
pin('Content/Eidolon/Data/Dungeons/abyss_001_authored.json','6ed1c19422a6e31b783b2e80725a310bb3737a2a77f71430ed56d671c4fd5eaf')
spec=importlib.util.spec_from_file_location('offline_floor',script)
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
markers={}
walls={}
floors={}
class Stop(Exception):
    pass


def spawn(kind,label,center):
    if kind=='light':
        raise Stop
    markers[label]=np.array(center,dtype=float)


def box(label,p,size,movable=False):
    bounds=np.array(p)+np.array([[-.5],[.5]])*np.array(size)
    if label.startswith('wall_'):
        walls[label]=bounds[:,:2]
    if label.startswith('floor_'):
        floors[label]=bounds


g.create_graybox=lambda *_:(None,None,spawn,box)
try:
    g.build_map(SimpleNamespace(TargetPoint='target',PlayerStart='start',PointLight='light'),*g.read_layout())
except Stop:
    pass
point=markers['checkpoint_abyss_001']
check(tuple(point)==(500,500,0),'checkpoint')
spawn_center=point+[0,0,110]
offset=np.array([-20.,135.,0.])
anchor=point+offset
bpy.ops.wm.read_factory_settings(use_empty=True)
stem=Path(b.FILES['Coals']).stem
bpy.ops.import_scene.fbx(filepath=str(root/'import/models'/(stem+'.fbx')),use_image_search=False)
visual=bpy.data.objects[stem]
ucx=bpy.data.objects['UCX_'+stem+'_00']
def vertices(ob):
    return np.array([ob.matrix_world@v.co for v in ob.data.vertices])*100
h=vertices(ucx)
# Witness at Z=100 lies in the straight part of the spawning capsule.
# Test all outward planes in the imported convex body, not its bounding box.
witness=np.array([0,0,100])
planes=[]
for p in ucx.data.polygons:
    tri=h[list(p.vertices)]
    normal=np.cross(tri[1]-tri[0],tri[2]-tri[0])
    normal/=np.linalg.norm(normal)
    check(((h-tri[0])@normal).max()<.001,'not convex')
    planes.append(float((tri[0]-witness)@normal))
check(min(planes)>0 and abs(witness[2]-110)<=96-42,'no common interior point')
# Every orientation around Z is bounded by the maximum radius of all vertices.
radius=max(np.linalg.norm(vertices(o)[:,:2],axis=1).max() for o in (visual,ucx))
def dist_to_box(p,bounds):
    lo,hi=bounds
    return np.linalg.norm(np.maximum(0,np.maximum(lo-p,p-hi)))
wall_margin=min(dist_to_box(anchor[:2],v) for v in walls.values())-radius
# Entire band traverses contiguous 200 cm cells in row 02. Use rectangle
# distances (as in R9), including every intermediate point between the ends.
lo=np.array([markers['abyss_001_player_start'][0],point[1]-20])
hi=np.array([markers['abyss_001_crawler_01'][0],point[1]+20])
lane_margin=dist_to_box(anchor[:2],(lo,hi))-radius-42
wall_lane=min(np.linalg.norm(np.maximum(0,np.maximum(a-hi,lo-z))) for a,z in walls.values())-42
spawn_margin=np.linalg.norm(offset[:2])-radius-42
for i in range(8):
    check(np.allclose(floors[f'floor_{i:02d}_02'],[(200*i,400,-18),(200*i+200,600,0)]),'floor gap')
for j in (2,3):
    check(np.allclose(floors[f'floor_02_{j:02d}'],[(400,200*j,-18),(600,200*j+200,0)]),'support')
check(radius<42 and wall_margin>60 and spawn_margin>50 and min(lane_margin,wall_lane)>25,'review placement')
print('PLACE '+json.dumps(dict(marker=point.tolist(),respawn=spawn_center.tolist(),candidate=anchor.tolist(),
    witness=(point+witness).tolist(),witness_inside_mm=round(min(planes)*10,3),
    radius_cm=round(float(radius),4),spawn_gap_cm=round(float(spawn_margin),4),
    wall_gap_cm=round(float(wall_margin),4),center_lane=[lo.tolist(),hi.tolist()],
    lane_gap_cm=round(float(lane_margin),4),lane_wall_gap_cm=round(float(wall_lane),4),
    unreal='NOT_RUN'),sort_keys=True))
if len(args)==2:
    dst=Path(args[1]).resolve()
    check(not dst.exists() and root not in dst.parents and
          not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in dst.parents),'new external output')
    dst.mkdir(parents=True)
    b.opt=SimpleNamespace(out=dst,quick=False)
    s=b.reset()
    ob=b.load(root/'candidate'/b.FILES['Coals'])
    b.room(game)
    b.light((-1.6,1.4,2.4),(.42,.60,1),58,1.6,(0,0,.62))
    b.light((1.1,-.53,1.94),(.58,.68,.94),21,.78,(0,0,.7))
    glow=b.light((0,0,1.26),(1,.247,.052),43,.19)
    glow.name='R12_bounce'
    s.cycles.samples=24
    s.render.resolution_percentage=75
    for tag,move in [('center',np.zeros(3)),('side',offset/100)]:
        ob.location=move
        glow.location=move+[0,0,1.26]
        b.photo(s,tag,(-3.12,-.15,1.58),(0,.7,.9),32)
    s.render.filepath='//staging.png'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(dst/'R12-placement.blend'),compress=True,copy=True)
