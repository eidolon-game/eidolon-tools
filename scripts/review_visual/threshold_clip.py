"""Optional fixed-camera turn of the R10 leaf. Render from the animated GLB, no simulated motion."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from threshold_blender import load, light, aim, check

src,dst=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index('--')+1:][:2])
check(not dst.exists() and not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in dst.parents),
      'new external output required')
dst.mkdir(parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=60
s.world=bpy.data.worlds.new('Studio')
s.world.color=(.026,.036,.053)
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=12
s.cycles.seed=711
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=False
s.cycles.max_bounces=3
s.render.resolution_x,s.render.resolution_y=768,576
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
load(src/'Veyr_open_review.glb')
leaf=bpy.data.objects['Veyr_leaf']
bpy.ops.mesh.primitive_plane_add(size=90,location=(0,0,-.0001))
mat=bpy.data.materials.new('Studio floor')
mat.diffuse_color=(.07,.075,.085,1)
mat.roughness=.65
bpy.context.object.data.materials.append(mat)
light((-2.2,-2.5,3.8),(1,.72,.44),310,1.6,(-.5,-.4,1.3))
light((2.3,-1.2,2.1),(.48,.65,1),104,1.9,(0,0,1.3))
light((.5,1.5,1.7),(1,.52,.24),180,1.2,(-.3,-.25,1.4))
bpy.ops.object.camera_add(location=(-2.7,-5.7,1.67))
c=s.camera=bpy.context.object
aim(c,(-.15,-.35,1.32))
c.data.sensor_fit,c.data.sensor_width,c.data.lens='HORIZONTAL',36,41
for i in ([0,24,48] if '--keys' in sys.argv else range(49)):
    s.frame_set(i*3)
    check(np.allclose(leaf.location,[-.640,-.128,0],atol=1e-6),'pivot')
    s.render.filepath=str(dst/f'{i:03}.png')
    bpy.ops.render.render(write_still=True)
