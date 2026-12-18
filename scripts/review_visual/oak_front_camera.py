"""R23. Repeat the two R22 shots under both R21 lights."""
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
CLIP='50c98d6ebb440daf02dcd88adcdd013235c189d07914a20d8b63545d1d30459c'
SHOTS=dict(SHOTS,ring=([.577,-.538,1.154],[.460,-.099,1.034],50,0))


def run(root,variant,out,quick,only_b,budget=False):
    sys.path.append(str(root/'offline'))
    from latch_build import fresh,digest,check
    import threshold_blender as lab
    check(variant not in out.parents,'isolate renders')
    fresh(root,out)
    lab.opt=SimpleNamespace(quick=quick)
    stats={}
    for tag,folder in [('A',root/'input'),('B',variant)]:
        path=folder/'models'/'Veyr_open_review.glb'
        check(tag!='A' or digest(path)==('7f678d88a42e3cc0d840b8f0a8bccc1d7b8d4f5d6348cd5f174f418295b8a40e' if budget else CLIP),'unexpected reference clip')
        stats[tag]={'sha256':digest(path)}
        if only_b and tag=="A":
            continue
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
    for arg in ['root','variant','out']:
        cli.add_argument(arg,type=lambda s:Path(s).resolve())
    cli.add_argument('--quick',action='store_true')
    cli.add_argument('--budget',action='store_true')
    cli.add_argument("--only-b",action="store_true")
    run(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
