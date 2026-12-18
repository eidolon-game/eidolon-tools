"""Compare rebuild against original delivery. No tolerance on positions or indices."""
from pathlib import Path
from check import contents,base,verify,require
import numpy as np,sys
a,b=Path('.'),Path(sys.argv[1])
meta,redo=verify(a),verify(b)
for lod in (base,base+'_LOD1'):
    f,g=[r/'export'/(lod+'.glb') for r in [a,b]]
    l,_,x=contents(f)
    m,_,y=contents(g)
    require(l==m and meta[lod]['textures']==redo[lod]['textures'],'structure or textures')
    print(lod,'original',meta[lod]['sha256'],'rebuild',redo[lod]['sha256'])
    for i,key in enumerate(('position','normal','tangent','uv','indices')):
        u,w=x(i),y(i)
        diff=abs(u.astype(float)-w.astype(float))
        allow=1e-6 if key=='tangent' else 0
        require(diff.max()<=allow,key)
        print(key,'max abs delta',diff.max(),'components changed',np.count_nonzero(diff))
