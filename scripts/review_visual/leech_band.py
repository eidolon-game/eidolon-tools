"""Private R28. One local rotation track on the approved-for-study R27 derivative."""
from pathlib import Path
import math
import sys
import numpy as np
from leech_rig import load,check,arr,save

R27='a2224d2a236a670d53dd4da72f54414396353c42f35289f3f46d8feb4c0ae149'
ANGLE=37.

def weight(f):
    def ramp(x):
        t=max(0.,min(x,1.))
        return t*t*t*(10-15*t+6*t*t)
    return ramp((f-43)/17)*ramp((88-f)/18)

def track(doc):
    clip,=doc['animations']
    c,=[c for c in clip['channels'] if doc['nodes'][c['target']['node']]['name']=='Hook_03']
    check(c['target']['path']=='rotation','hook axis')
    index=clip['samplers'][c['sampler']]['output']
    a=doc['accessors'][index]
    check((a['type'],a['componentType'],a['count'])==('VEC4',5126,145),'quats')
    return index,doc['bufferViews'][a['bufferView']]['byteOffset']+a.get('byteOffset',0)

def change(pair,degrees=ANGLE,axis="X"):
    d,b=pair
    k,start=track(d)
    q=arr(pair,k).astype(float)
    out=bytearray(b)
    for i,(x,y,z,w) in enumerate(q):
        if not weight(i):
            continue
        a=math.radians(weight(i)*degrees)*.5
        s,c=math.sin(a),math.cos(a)
        # Postmultiply by local X. Z is kept solely for the rejected control.
        check(axis in ("X","Z"),"rotation axis")
        p=np.array([x*c+w*s,y*c+z*s,z*c-y*s,w*c-x*s] if axis=="X"
                   else [x*c+y*s,y*c-x*s,z*c+w*s,w*c-z*s])
        out[start+16*i:start+16*(i+1)]=(p/np.linalg.norm(p)).astype('<f4').tobytes()
    return d,out

def generate(src,dest,control=False):
    check(not dest.exists() and not any((p/'.git/HEAD').exists() or (p/'.git').is_file() for p in dest.parents),'new file outside checkout')
    pair=load(src,R27)
    return save(dest,*(change(pair,-13.,"Z") if control else change(pair)))

if __name__=='__main__':
    check(len(sys.argv)==3 or sys.argv[3:]==['--control'],'input output [--control]')
    print(generate(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),len(sys.argv)==4))
