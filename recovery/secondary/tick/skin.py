"""Measure blend deformation directly from exported positions, weights and local keys."""
import numpy as np,sys,json
from scipy.spatial.transform import Rotation
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from check import decode
def measure(p):
    m,_,a=decode(p.read_bytes())
    pm=m['meshes'][0]['primitives'][0];attr=pm['attributes']
    P=a(attr['POSITION']).astype(float)
    J=a(attr['JOINTS_0']);W=a(attr['WEIGHTS_0']).astype(float)
    F=a(pm['indices']).reshape(-1,3)
    marked=np.any(W[F,1]>0,axis=1)
    f=F[marked];v,ix=np.unique(f,return_inverse=True)
    t=ix.reshape(f.shape)
    skin=m['skins'][0];n=len(skin['joints']);inv=a(skin['inverseBindMatrices']).reshape(n,4,4).transpose(0,2,1)
    local=np.tile(np.eye(4),(361,n,1,1))
    parents={}
    for i,k in enumerate(skin['joints']):
        node=m['nodes'][k];local[:,i,:3,3]=node['translation']
        local[:,i,:3,:3]=Rotation.from_quat(node['rotation']).as_matrix()
        for child in node.get('children',[]):parents[child-1]=i
    anim=m['animations'][0]
    for ch in anim['channels']:
        samp=anim['samplers'][ch['sampler']]
        val=a(samp['output']);i=ch['target']['node']-1
        if ch['target']['path']=='rotation':local[:,i,:3,:3]=Rotation.from_quat(val).as_matrix()
        else:local[:,i,:3,3]=val
    for i in range(1,n):local[:,i]=local[:,parents[i]]@local[:,i]
    transform=local@inv
    assert np.abs(transform[0]-np.eye(4)).max()<1e-5
    def normal(x):
        return np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]])
    N=normal(P[v]);A=np.linalg.norm(N,axis=1);N/=A[:,None]
    rest=np.c_[P[v],np.ones(len(v))]
    ratios=[];dots=[]
    for T in transform:
        blend=(T[J[v,:2]]*W[v,:2,None,None]).sum(axis=1)
        x=np.einsum('ijk,ik->ij',blend[:,:3],rest)
        norm=normal(x)
        area=np.linalg.norm(norm,axis=1);norm/=area[:,None]
        ratios.append(area/A)
        pred=np.einsum('ijk,ik->ij',blend[t,:3,:3].mean(axis=1),N)
        dots.append(np.sum(norm*pred,axis=1)/np.linalg.norm(pred,axis=1))
    return dict(frames=361,blend_faces=len(t),min_area_ratio=float(np.min(ratios)),max_area_ratio=float(np.max(ratios)),p01_p50_p99=np.percentile(ratios,[1,50,99]).tolist(),collapsed=int(np.sum(np.array(ratios)<.01)),opposed_to_avg_blend_normal=int(np.sum(np.array(dots)<0)),min_normal_dot=float(np.min(dots)))
out={p.name:measure(p) for p in sorted(Path('tick/export').glob('*.glb'))}
Path('tick/proof/skin.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
