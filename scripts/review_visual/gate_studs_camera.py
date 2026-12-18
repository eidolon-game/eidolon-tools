"""Reimport each gate and photograph it with fixed frontal and grazing lights."""
from pathlib import Path
import sys
import argparse
from types import SimpleNamespace
import bpy
import json
sys.path.insert(0,str(Path(__file__).parent))
import threshold_blender as lab
from gate_studs import source,digest,NAME,check

SHOTS={'detail':([.47,-.397,.825],[.233,-.048,.75],72),
       'orbit':([.23,-2.58,1.56],[0,0,1.2],18)}
KEYS={'diffuse':([-.38,-1.62,2.7],(1,.943,.862),210,1.45),
      'raking':([-1.38,-.31,1.28],(1,.855,.69),153,.39)}


def main(root,variant,out,quick,source=source,shots=SHOTS,keys=KEYS,reverse=()):
    source(root)
    check(not out.exists() and not {root,variant}.intersection(out.parents) and
          not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in out.parents),'fresh path')
    out.mkdir(parents=True)
    stats=dict(views=shots,keys=keys,flip_lights_y=reverse,blender=bpy.app.version_string,unreal='NOT_RUN')
    lab.opt=SimpleNamespace(quick=quick)
    for tag,folder in [('A',root/'input'),('B',variant)]:
        path=folder/'models'/(NAME+'.glb')
        stats[tag]=digest(path)
        for label,recipe in keys.items():
            s=lab.reset()
            s.world.color=(.24,.285,.34)
            s.render.resolution_x,s.render.resolution_y=(480,270) if quick else (960,540)
            s.cycles.seed=2001
            s.cycles.samples=4 if quick else 48
            lab.load(path)
            lab.light(*recipe,target=(.23,-.04,.75))
            lab.light((1.02,-1.05,2),(.72,.86,1),70,1.35,(.2,0,.75))
            bpy.ops.object.camera_add()
            s.camera=c=bpy.context.object
            c.data.sensor_fit,c.data.sensor_width,c.data.clip_start='HORIZONTAL',36,.015
            for shot,(position,aim,mm) in shots.items():
                for obj in s.objects:
                    if obj.type=="LIGHT":
                        obj.location.y=abs(obj.location.y)*(1 if shot in reverse else -1)
                        lab.aim(obj,(.23,.04 if shot in reverse else -.04,.75) if obj.data.energy!=70 else (.2,0,.75))
                c.location=position
                c.data.lens=mm
                lab.aim(c,aim)
                s.render.filepath=str(out/(tag+'-'+label+'-'+shot+'.png'))
                bpy.ops.render.render(write_still=True)
    (out/'shots.json').write_text(json.dumps(stats,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('root','variant','out'):
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    main(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
