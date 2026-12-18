"""Reopen the original and the private R12 insert in the R10 checkpoint set."""
from pathlib import Path
import sys
import json
from hashlib import sha256
from types import SimpleNamespace
import bpy
import numpy as np

args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(arg).resolve() for arg in args[:2]]
sys.path.insert(0,str(root/'proof'))
import threshold_blender as b
b.check(root not in out.parents and not out.exists() and
        not any((d/'.git').is_file() or (d/'.git/HEAD').exists() for d in out.parents),'external output')
out.mkdir(parents=True)
b.opt=SimpleNamespace(out=out,quick=False)
report={'unreal':'NOT_RUN','blender':bpy.app.version_string}
for tag,folder in [('B','candidate'),('A','input')]:
    if tag=='A' and args[2:]==['--candidate-only']:
        continue
    s=b.reset()
    path=root/folder/b.FILES['Coals']
    if tag=='A':
        b.read(path,b.PINS['Coals'])
    obj=b.load(path)
    b.check(np.allclose(obj.matrix_world,np.eye(4),atol=1e-6),'pivot')
    b.check(len(obj.data.materials)==2 and len([im for im in bpy.data.images if im.size[0]==512])==7,'slots')
    size=list(obj.dimensions)
    b.check(np.allclose(size,[.7408587933,.769611001,1.084766507],atol=1e-6),'extent')
    report[tag]=dict(sha256=sha256(path.read_bytes()).hexdigest(),size_m=size,triangles=len(obj.data.polygons))
    b.room(root/'input/game')
    b.light((-1.6,1.4,2.4),(.42,.60,1),58,1.6,(0,0,.62))
    b.light((1.1,-.53,1.94),(.58,.68,.94),21,.78,(0,0,.7))
    b.light((0,0,1.26),(1,.247,.052),43,.19).name='R10_ember_bounce'
    s.cycles.samples=112
    for label,pos,target,lens in [('detail',(-.91,.37,1.59),(0,0,.943),50),
                                  ('context',(-2.28,.63,1.51),(0,0,.57),40)]:
        report[tag][label]=b.photo(s,tag+'-'+label,pos,target,lens)
    if tag=='B':
        s.render.filepath='//checkpoint.png'
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'R12-checkpoint.blend'),compress=True,copy=True)
(out/'readback.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
