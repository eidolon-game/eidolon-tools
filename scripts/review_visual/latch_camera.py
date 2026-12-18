"""Reimport R10 or R18 animated GLB and photograph from the room side."""
import argparse
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from latch_build import CLIP, fresh, inputs, digest, check

SHOTS={'detail':([-.005,.24,1.161],[.43,-.033,1.056],49,0),
       'orbit':([.38,1.63,1.46],[.07,-.04,1.20],18,49)}
KEYS={'diffuse':([.63,1.24,2.1],(1,.944,.84),86,1.4),
      'raking':([-1.12,.315,1.62],(1,.83,.63),138,.46)}


def run(root,variant,out,quick):
    inputs(root)
    import threshold_blender as lab
    check(variant!=out and variant not in out.parents,'isolate renders')
    fresh(root,out)
    lab.opt=SimpleNamespace(quick=quick)
    stats={}
    for tag,folder in [('A',root/'input'),('B',variant)]:
        path=folder/'models'/CLIP
        stats[tag]={'sha256':digest(path)}
        for light,recipe in KEYS.items():
            s=lab.reset()
            lab.load(path)
            s.world.color=(.29,.34,.40)
            s.cycles.samples=4 if quick else 96
            s.cycles.use_denoising=False
            s.cycles.seed=1804
            s.render.resolution_x,s.render.resolution_y=(480,270) if quick else (1152,648)
            lab.light(*recipe,target=(.43,-.035,1.06))
            lab.light((1.45,.95,1.48),(.70,.81,1),51,1.25,(.35,-.056,1.06))
            bpy.ops.object.camera_add()
            s.camera=c=bpy.context.object
            c.data.sensor_fit,c.data.sensor_width,c.data.clip_start='HORIZONTAL',36,.015
            for shot,(pos,target,lens,frame) in SHOTS.items():
                s.frame_set(frame)
                c.location=pos
                c.data.lens=lens
                lab.aim(c,target)
                key=light+'-'+shot
                s.render.filepath=str(out/(tag+'-'+key+'.png'))
                bpy.ops.render.render(write_still=True)
                stats[tag][key]=dict(frame=frame,angle_deg=float(np.rad2deg(bpy.data.objects['Veyr_leaf'].matrix_world.to_euler().z)),
                    camera=pos,target=target,mm=lens,light=recipe)
    (out/'shots.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ['root','variant','out']:
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    run(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
