"""Rephotograph the reimported A, close B and lighter C under the original R21 setup."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from strap_camera import SHOTS,KEYS
from rivet_model import CLIP


def run(root,close,light,out,quick):
    sys.path.append(str(root/'offline'))
    from latch_build import fresh,digest,check
    import threshold_blender as lab
    check(all(f not in out.parents for f in (close,light)),'isolate renders')
    fresh(root,out)
    lab.opt=SimpleNamespace(quick=quick)
    stats={}
    for tag,folder in [('A',root/'input'),('B',close),('C',light)]:
        path=folder/'models'/'Veyr_open_review.glb'
        check(tag!='A' or digest(path)==CLIP,'R21 only')
        stats[tag]={'sha256':digest(path)}
        for key,recipe in KEYS.items():
            s=lab.reset()
            lab.load(path)
            s.world.color=(.29,.34,.40)
            s.cycles.samples=6 if quick else 64
            s.cycles.seed=2104
            s.render.resolution_x,s.render.resolution_y=(480,270) if quick else (1152,648)
            lab.light(*recipe,target=(.248,-.096,1.90))
            lab.light((-1.15,-1.35,1.28),(.70,.81,1),51,1.25,(.16,-.096,1.68))
            bpy.ops.object.camera_add()
            s.camera=c=bpy.context.object
            c.data.sensor_fit,c.data.sensor_width,c.data.clip_start='HORIZONTAL',36,.015
            for shot,(pos,target,lens,frame) in SHOTS.items():
                s.frame_set(frame)
                c.location=pos
                c.data.lens=lens
                lab.aim(c,target)
                label=key+'-'+shot
                s.render.filepath=str(out/(tag+'-'+label+'.png'))
                bpy.ops.render.render(write_still=True)
                stats[tag][label]=dict(frame=frame,angle_deg=float(np.rad2deg(bpy.data.objects['Veyr_leaf'].matrix_world.to_euler().z)),
                    camera=pos,target=target,mm=lens,light=recipe)
    (out/'shots.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ['root','close','light','out']:
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    run(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
