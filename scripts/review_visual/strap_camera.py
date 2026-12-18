"""Reimport R19 repair and R21, exterior iron. The grid is a diagnostic shader only."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from strap_uv import CLIP

SHOTS={'detail':([.320,-.237,1.936],[.248,-.096,1.90],44,0),
       'orbit':([-.26,-1.76,1.56],[.05,-.10,1.24],18,49)}
KEYS={'diffuse':([-.18,-1.31,2.38],(1,.944,.84),94,1.4),
      'raking':([1.62,-.35,2.12],(1,.83,.63),138,.46)}


def grid():
    [mat]=[m for m in bpy.data.objects['Veyr_leaf'].data.materials if m.name.startswith('M_IronForged')]
    nt=mat.node_tree
    nt.nodes.clear()
    uv=nt.nodes.new('ShaderNodeTexCoord')
    checker=nt.nodes.new('ShaderNodeTexChecker')
    checker.inputs['Scale'].default_value=70
    checker.inputs['Color1'].default_value=(.82,.64,.31,1)
    checker.inputs['Color2'].default_value=(.012,.03,.044,1)
    em=nt.nodes.new('ShaderNodeEmission')
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(uv.outputs['UV'],checker.inputs['Vector'])
    nt.links.new(checker.outputs['Color'],em.inputs['Color'])
    nt.links.new(em.outputs[0],out.inputs['Surface'])


def run(root,variant,out,quick):
    sys.path.append(str(root/'offline'))
    from latch_build import fresh, digest, check
    import threshold_blender as lab
    check(variant!=out and variant not in out.parents,'isolate renders')
    fresh(root,out)
    lab.opt=SimpleNamespace(quick=quick)
    stats={}
    for tag,folder in [('A',root/'input'),('B',variant)]:
        path=folder/'models'/'Veyr_open_review.glb'
        check(tag!='A' or digest(path)==CLIP,'R19 repair only')
        stats[tag]={'sha256':digest(path)}
        for light in ['diffuse','raking','grid']:
            s=lab.reset()
            lab.load(path)
            s.world.color=(.29,.34,.40)
            s.cycles.samples=4 if quick else 64
            s.cycles.seed=2104
            s.render.resolution_x,s.render.resolution_y=(480,270) if quick else (1152,648)
            recipe=KEYS.get(light,KEYS['diffuse'])
            lab.light(*recipe,target=(.248,-.096,1.90))
            lab.light((-1.15,-1.35,1.28),(.70,.81,1),51,1.25,(.16,-.096,1.68))
            if light=='grid':
                grid()
            bpy.ops.object.camera_add()
            s.camera=c=bpy.context.object
            c.data.sensor_fit,c.data.sensor_width,c.data.clip_start='HORIZONTAL',36,.015
            for shot,(pos,target,lens,frame) in SHOTS.items():
                if light=='grid' and shot!='detail':
                    continue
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
