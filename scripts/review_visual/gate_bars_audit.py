"""Private R25. Compare paired longitudinal edges on real triangles and reject unrelated edits."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from gate_bars import NAME,source,streams,bars,bilinear,mapdata
from gate_studs_audit import compare_photos
from threshold_assets import read,check
import slice_gate

# Sample on the clear lengths only. Exclude the rail, lintel and both cross flats.
HEIGHTS=np.r_[1340:1570,1631:1850,1911:2111]


def views(doc):
    p=doc['meshes'][0]['primitives'][2]
    return {key:doc['accessors'][i]['bufferView'] for key,i in p['attributes'].items()}


def same_contract(a,u,b,v):
    check(a==b,'metadata drift')
    q=views(a)
    for i,(before,after) in enumerate(zip(u,v,strict=True)):
        if i not in (q['TEXCOORD_0'],q['TANGENT']):
            check(before==after,'immutable stream')
    x,idx,uv,t=streams(a,u)
    _,_,new,frame=streams(b,v)
    check(np.isfinite(new).all() and np.isfinite(frame).all(),'nonfinite')
    allowed=np.zeros(len(x),bool)
    for _,side,k in bars(x,idx):
        allowed[k]=True
        check(not np.isin(idx[np.setdiff1d(np.arange(len(idx)),side)],k).any(),'shared vertex')
        faces=idx[side]
        # Independently solve the local frame with V converted to Blender's convention.
        delta=new[faces[:,1:]].astype(float)-new[faces[:,:1]]
        basis=np.linalg.solve(delta*[1,-1],x[faces[:,1:]]-x[faces[:,:1]])
        norm=np.frombuffer(v[q['NORMAL']],'<f4').reshape(-1,3)[:,[0,2,1]]*[1,-1,1]
        tangent=frame[:,[0,2,1]]*[1,-1,1]
        bitangent=np.cross(norm[faces],tangent[faces])*frame[faces,3,None]
        check(np.all(np.abs(frame[k,3])==1) and np.all((bitangent*basis[:,1:2]).sum(2)>0),
              'handedness')
        # Front central faces were deliberately preserved. Test by position.
        inner=faces[(x[faces,1].max(1)<-10)].ravel()
        check(len(inner)==12 and np.array_equal(new[inner],uv[inner]),'front drift')
    check(np.array_equal(uv[~allowed],new[~allowed]) and np.array_equal(t[~allowed],frame[~allowed]),
          'unrelated vertex')
    check(np.array_equal(t[:,:3],frame[:,:3]),'tangent drift')
    return dict(eligible_vertices=int(allowed.sum()),changed_uv=int((uv!=new).any(1).sum()),
                changed_handedness=int((t[:,3]!=frame[:,3]).sum()))


def probe(x,idx,uv,im):
    stats=[]
    jumps={0:[],.25:[]}
    for centre,side,k in bars(x,idx):
        edges=defaultdict(list)
        panels=defaultdict(set)
        for f in side:
            tri=idx[f]
            xy=x[tri,:2]
            # Each side triangle has one vertical edge on an octagonal ridge.
            unique,counts=np.unique(xy,axis=0,return_counts=True)
            check(len(unique)==2,'panel')
            key=tuple(map(tuple,unique))
            panels[key].update(tri)
            edge=unique[counts==2][0]
            other=unique[counts==1][0]
            line=tri[(xy==edge).all(1)]
            line=line[np.argsort(x[line,2])]
            edges[tuple(edge)].append((line,key,float(np.linalg.norm(edge-other))))
        check(len(edges)==len(panels)==8,'octagon')
        strips=set()
        for ids in panels.values():
            check(len(ids)==4,'quadrilateral')
            strips.add(tuple(sorted(map(tuple,np.round(512*uv[list(ids)].astype(float),3)))))
        broken=0
        for edge,copies in sorted(edges.items()):
            check(len(copies)==2,'edge pairing')
            a,b=(uv[line].astype(float) for line,_,_ in copies)
            broken+=int(abs(a-b).max()*512>.001)
            for inset,values in jumps.items():
                samples=[]
                for line,key,width in copies:
                    # Opposite vertical edge of this quad, ordered bottom to top.
                    off=np.asarray(list(panels[key].difference(line)))
                    off=off[np.argsort(x[off,2])]
                    check(np.allclose(x[off,2],x[line,2]),'axial levels')
                    f=(HEIGHTS-x[line[0],2])/np.ptp(x[line,2])
                    left=uv[line].astype(float)
                    right=uv[off].astype(float)
                    # Only use ruled interpolation when each panel is affine.
                    check(abs(np.diff(left,axis=0)-np.diff(right,axis=0)).max()<1e-6,'warp')
                    ends=(left+(right-left)*inset/width)*512
                    st=ends[0]+f[:,None]*(ends[1]-ends[0])
                    samples.append(bilinear(im,st[:,0],st[:,1]))
                values.append(abs(samples[0]-samples[1]))
        stats.append(dict(x_mm=round(centre,3),broken_edges=broken,distinct_uv_quads=len(strips)))
    result=dict(bars=stats,longitudinal_edges=len(jumps[0]),pairs_per_inset=len(HEIGHTS)*len(jumps[0]),
                broken_edges=sum(item['broken_edges'] for item in stats))
    for inset,samples in jumps.items():
        diff=np.vstack(samples)*255
        row=result['inset_mm_'+str(inset)]={}
        for name,ids in [('BC',slice(0,3)),('ORM',slice(3,6)),('N_encoded',slice(6,9))]:
            data=diff[:,ids].mean(1)
            row[name]=dict(mean=round(float(data.mean()),6),p95=round(float(np.percentile(data,95)),6),
                           peak=round(float(data.max()),6))
    return result


def accept(before,after):
    for row in before['bars']:
        check(row['broken_edges']==2 and row['distinct_uv_quads']==2,'source pattern')
    for row in after['bars']:
        check(row['broken_edges']==0 and row['distinct_uv_quads']==8,'longitudinal seam or repeat')
    for role in ('BC','ORM','N_encoded'):
        check(after['inset_mm_0'][role]['peak']<.001,'edge signal')
        check(after['inset_mm_0.25'][role]['mean']<before['inset_mm_0.25'][role]['mean'],'near-edge signal')


def negative_controls(a,u,b,v,im,baseline):
    q=views(b)
    x,idx,_,_=streams(b,v)
    k=bars(x,idx)[3][2]
    r=int(k[np.argmax(x[k,1])])
    log=[]
    def expect(name,error,call):
        try:
            call()
        except ValueError as exc:
            check(str(exc)==error,'unexpected failure '+str(exc))
            log.append(name)
        else:
            raise ValueError('not rejected '+name)
    def modify(key,i,component,amount):
        out=list(v)
        arr=np.frombuffer(out[q[key]],'<f4').copy().reshape(-1,dict(
            POSITION=3,TEXCOORD_0=2,TANGENT=4)[key])
        arr[i,component]+=amount
        out[q[key]]=arr.tobytes()
        return out
    for name,error,case in [
        ('position','immutable stream',modify('POSITION',r,0,.001)),
        ('sign','handedness',modify('TANGENT',r,3,-2)),
        ('other_uv','unrelated vertex',modify('TEXCOORD_0',0,1,.005)),
        ('nonfinite','nonfinite',modify('TEXCOORD_0',r,1,np.nan))]:
        expect(name,error,lambda:same_contract(a,u,b,case))
    drift=deepcopy(b)
    drift['materials'][2]['normalTexture']['index']+=1
    expect('normal_role','metadata drift',lambda:same_contract(a,u,drift,v))
    altered=list(v)
    i=b['images'][-1]['bufferView']
    altered[i]=altered[i][::-1]
    expect('texture','immutable stream',lambda:same_contract(a,u,b,altered))
    expect('unchanged','longitudinal seam or repeat',lambda:accept(baseline,baseline))
    # Move a single rear panel along U. Each quad stays affine but its boundaries break.
    _,_,uv,_=streams(b,v)
    face=next(tri for tri in idx if r in tri)
    pane=idx[np.isin(idx,face).sum(1)>=2]
    uv[np.unique(pane),0]+=1/512
    case=probe(x,idx,uv,im)
    expect('rear_seam','longitudinal seam or repeat',lambda:accept(baseline,case))
    return log


def audit(root,out,photos):
    a,u=source(root)
    b,v=read(out/'models'/(NAME+'.glb'))
    report=dict(changes=same_contract(a,u,b,v))
    im=mapdata(root/'input')
    for tag,d,c,folder in [('A',a,u,root/'input'),('B',b,v,out)]:
        path=folder/'models'/(NAME+'.glb')
        raw=path.read_bytes()
        binary=raw[28+int.from_bytes(raw[12:16],'little'):]
        stats=slice_gate.inspect(d,binary,[1.50,.25,2.4],512)
        check(stats['status']=='PASS' and stats['triangles']==6600,'R7')
        result=report[tag]=probe(*streams(d,c)[:3],im)
        result.update(sha256=sha256(raw).hexdigest(),gate=stats,bytes=len(raw))
    accept(report['A'],report['B'])
    report['negative_controls_rejected']=negative_controls(a,u,b,v,im,report['A'])
    meta=json.loads((photos/'shots.json').read_text())
    check(all(meta[t]==report[t]['sha256'] for t in 'AB'),'render mismatch')
    check(set(meta['views'])=={'orbit','side','detail','rear'} and meta['flip_lights_y']==['rear'] and
          set(meta['keys'])=={'diffuse','raking'},'photo coverage')
    report['photos']=compare_photos(photos)
    return report


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
