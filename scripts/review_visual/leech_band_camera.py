"""Reopen either GLB. Matched optical detail and unchanged R27 frontal control."""
from pathlib import Path
import sys,json
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from leech_camera import SHOTS,LIGHTS,aim,setup,blend
from leech_rig import check,sha256

FRONT=((0,-2.97,1.56),SHOTS['game'][1],18)
CLOSE=(FRONT[0],(0,-.33,1.94),42)
VIEWS=dict(front=FRONT,detail=CLOSE,game=SHOTS['game'],other=((-1.57,-2.52,1.56),SHOTS['game'][1],18))

def render(src,out,mode):
    check(not out.exists() and not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in out.parents),'fresh directory')
    out.mkdir(parents=True)
    width,samples={'movie':(704,10),'stills':(960,26),'quick':(480,4)}[mode]
    sc,cam,lights=setup(src,width,samples)
    rows=[]
    def photo(key,index,light,name):
        sc.frame_set(index)
        for obj,(w0,w1) in lights:obj.data.energy=w0+(w1-w0)*light
        loc,target,mm=VIEWS[key]
        cam.location=loc
        cam.data.lens=mm
        aim(cam,target)
        sc.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        rows.append(dict(view=key,frame=index,lighting=light,file=name+'.png'))
    if mode=='movie':
        for f in range(36,96):
            photo('detail',f,blend(f),'%03d'%f)
    elif mode=='stills':
        for f in [60,65,70]:photo('detail',f,0.,'detail-%03d'%f)
        photo('detail',60,1.,'detail-raking')
        photo('front',60,0.,'front')
        photo('game',68,0.,'game')
        photo('other',70,0.,'other')
    else:
        for f in [60,65,70]:photo('detail',f,0.,'detail-%03d'%f)
    (out/'setup.json').write_text(json.dumps(dict(sha256=sha256(src.read_bytes()).hexdigest(),
        blender=bpy.app.version_string,unreal='NOT_RUN',lights=LIGHTS,views=VIEWS,width=width,
        samples=samples,frames=rows),indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    a,b,c=sys.argv[sys.argv.index('--')+1:]
    render(Path(a).resolve(),Path(b).resolve(),c)
