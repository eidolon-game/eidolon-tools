"""Contract checks for the R28 kit. Reuse the R27 validator on the original donor."""
from pathlib import Path
import math,sys,json
from copy import deepcopy
import numpy as np
from leech_rig import load,check,arr,sha256,PIN
from leech_tests import gate
from leech_band import track,change,R27,weight,ANGLE

def diffcheck(b,d):
    check(b[0]==d[0],'manifest')
    idx,start=track(d[0])
    stop=start+16*145
    check(b[1][:start]==d[1][:start] and b[1][stop:]==d[1][stop:],'outside')
    prev=arr(b,idx).astype(float)
    nxt=arr(d,idx).astype(float)
    active=np.where(np.any(prev!=nxt,axis=1))[0]
    check(active.tolist()==list(range(44,88)),'frames')
    dot=(prev*nxt).sum(1)/np.linalg.norm(prev,axis=1)/np.linalg.norm(nxt,axis=1)
    delta=2*np.rad2deg(np.arccos(np.clip(dot,-1,1)))
    check(abs(delta-ANGLE*np.array([weight(i)for i in range(145)])).max()<.0001,'angle')
    check(d[1]==change(b)[1],'axis')
    speed=2*np.rad2deg(np.arccos(np.clip((nxt[:-1]*nxt[1:]).sum(1),-1,1)))
    return dict(first=int(min(active)),last=int(max(active)),keys=len(active),
                peak_degrees=float(delta.max()),largest_step_degrees=float(speed.max()))

def signal(a):
    rows=a['rows']
    check(len(rows)==231 and {(r['frame'],r['angle']) for r in rows}=={(f,h) for f in range(60,71) for h in range(-30,31,3)},'arc')
    check(all(100<=r['pixels']<=r['isolated'] and r['fraction']>=.25 for r in rows),'visibility')

def contacts(r):
    check(len(r['frames'])==145,'count')
    check(all(t['shaft_hinge']>0 for t in r['frames']),'hinge')
    check(all(not any(t['distal'].values()) and not t['proximal']['Filament socket'] for t in r['frames']),'distal')

def test(kit):
    def proof(name):return json.loads((kit/'proof'/(name+'.json')).read_text())
    b=load(kit/'inputs/MortarLeech_R27.glb',R27)
    path=kit/'MortarLeech_R28D.glb'
    d=load(path)
    gate(load(kit/'inputs/MortarLeech.glb',PIN),d)
    delta=diffcheck(b,d)
    rb=proof('D-readback')['summary']
    digest=sha256(path.read_bytes()).hexdigest()
    check(rb['sha256']==digest,'report')
    check(rb['samples']==145 and rb['anchor_vertices']==6461 and rb['anchor_max_mm']<.001,'fixed')
    check(rb['skin_max_mm']<.005 and rb['loop_max_mm']<.001,'animation')
    check(rb['hook_filament_intersections']==rb['possible_normal_flips']==0,'intersection')
    vis=proof('D-visibility')['frames']
    check(len(vis)==145 and all(v[k]['pixels']>0 for v in vis.values() for k in ('other','game')),'obliques')
    dc=proof('D-contact')
    contacts(dc)
    arc=proof('D-arc')
    check(arc['sha256']==dc['sha256']==digest,'measured')
    signal(arc)
    negatives=[]
    def reject(k,fn,*args):
        try:fn(*args)
        except ValueError as ex:
            if str(ex)!=k:raise
            negatives.append(k)
        else:raise AssertionError(k)
    edit=bytearray(d[1])
    edit[0]^=1
    reject('outside',diffcheck,b,(d[0],edit))
    reject('frames',diffcheck,b,b)
    reject('angle',diffcheck,b,change(b,5))
    reject('axis',diffcheck,b,change(b,ANGLE,'Z'))
    for mode in ('B','C'):reject('visibility',signal,proof(mode+'-arc'))
    damaged=deepcopy(arc)
    damaged['rows'].pop()
    reject('arc',signal,damaged)
    damaged=deepcopy(dc)
    damaged['frames'][65]['shaft_hinge']=0
    reject('hinge',contacts,damaged)
    damaged=deepcopy(dc)
    damaged['frames'][60]['distal']['collar']=1
    reject('distal',contacts,damaged)
    return dict(delta=delta,rejections=negatives,arc_min=min(r['pixels'] for r in arc['rows']),
           arc_min_fraction=min(r['fraction'] for r in arc['rows']),
           front_zero_full_cycle=sum(r['control']['pixels']==0 for r in vis.values()))
if __name__=='__main__':
    print(json.dumps(test(Path(sys.argv[1])),indent=2,sort_keys=True))
