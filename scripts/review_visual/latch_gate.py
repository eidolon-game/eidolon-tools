"""Static controls for the pinned R10 mechanical leaf and the isolated R18 derivative."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np


def audit(root,out):
    sys.path.append(str(root/'offline'))
    import threshold_assets as gl
    import slice_gate as r7
    check=gl.check
    name=gl.FILES['Leaf']
    src=root/'input'/'models'/name
    dst=out/'models'/name
    old,orig=gl.read(src,'342c166efc94ab3a8dbdc876faa649b3ed525ff13bb3c94fbd2750403d34816c')
    doc,chunks=gl.read(dst)
    def static(path,d,size):
        raw=path.read_bytes()
        data=raw[28+int.from_bytes(raw[12:16],'little'):]
        stats=r7.inspect(d,data,size,512)
        check(stats['tangent']==3 and not stats['flat'] and stats['images']==9,'mapped geometry')
        check(stats['stretched']==8 and stats['stretch_max']==9.539,'new stretch')
        return dict(sha256=sha256(raw).hexdigest(),**stats)
    report={'A':static(src,old,[1.275409,.1365,2.220674]),
            'B':static(dst,doc,[1.275409,.11435,2.220674])}
    for key in ('nodes','scenes','scene','meshes','materials','images','samplers','textures'):
        check(doc[key]==old[key],key+' changed')
    check(len(chunks)==len(orig),'changed buffer count')
    old_acc,a,ia=gl.iron(old,orig)
    new_acc,b,ib=gl.iron(doc,chunks)
    check(np.array_equal(a,b[:len(a)]) and np.array_equal(ia,ib[:len(ia)]),'existing iron')
    # The R10 input has disjoint buffer views. No change except oak positions and appended iron.
    edited={x['bufferView'] for x in new_acc}
    for i,chunk in enumerate(chunks):
        if i not in edited and i!=0:
            check(orig[i]==chunk,'texture or unrelated stream changed')
    wood=[np.frombuffer(raw[0],'<f4').reshape(-1,3) for raw in (orig,chunks)]
    v=wood[0][:,[0,2,1]]*[1,-1,1]+gl.AXIS
    sel=(v[:,1]>-.030001)&(v[:,0]>.27999)&(v[:,0]<.58001)&(abs(v[:,2]-1.06)<.017501)
    check(sel.sum()>0 and np.array_equal(wood[0][~sel],wood[1][~sel])
          and np.allclose((wood[1]-wood[0])[sel],[0,0,.027],atol=1e-7),'oak moved')
    new=ib[len(ia):]
    check(new.min()>=len(a) and len(new)==1192,'new iron count')
    xyz=b[:,:3].astype(float)
    uv=b[:,6:8].astype(float)
    p=xyz[new]
    dp=p[:,1:]-p[:,:1]
    du=uv[new][:,1:]-uv[new][:,:1]
    frame=np.linalg.solve(du,dp)
    normal=b[new,3:6]
    tangent=b[new,8:11]
    bitangent=np.cross(normal,tangent)*b[new,11:]
    check(np.min(np.sum(frame[:,0:1]*tangent,axis=2)/np.linalg.norm(frame[:,0:1],axis=2))>.9999
          and np.min(np.sum(frame[:,1:2]*bitangent,axis=2))>0,'UV basis')
    pieces=[]
    for faces,ids in gl.islands(xyz,new):
        tri=p[faces]
        _,keys=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        triangles=keys.reshape(-1,3)
        edges=np.vstack([triangles[:,[u,(u+1)%3]] for u in range(3)])
        check(len(np.unique(edges,axis=0))==len(edges) and
              np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2),'open band')
        q=tri-tri[0,0]
        volume=np.einsum('ij,ij->',q[:,0],np.cross(q[:,1],q[:,2]))/6
        check(volume>0,'reversed closed part')
        pieces.append(dict(faces=len(faces),volume_cm3=round(float(volume*1e6),4)))
    check(sorted(x['faces'] for x in pieces)==[140]*4+[316]*2,'parts')
    report['new_iron']=pieces
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ['root','out']:
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True,indent=2,allow_nan=False))
