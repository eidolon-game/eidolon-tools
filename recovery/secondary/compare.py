from check import sha,decode
from pathlib import Path
import numpy as np,json,os
root=Path(os.environ['LAB'])/'replay'
for k in ['wool','tick']:
    if not Path(k).is_dir():continue
    res={}
    for path in sorted(Path(k+'/export').glob('*.glb')):
        d=path.read_bytes();c=(root/path).read_bytes()
        m,views,ac=decode(d)
        mm,vv,aa=decode(c)
        assert m==mm
        t=m['meshes'][0]['primitives'][0]['attributes']['TANGENT']
        tang=m['accessors'][t]['bufferView']
        assert all(views(i)==vv(i) for i in range(len(m['bufferViews'])) if i!=tang)
        delta=float(np.max(np.abs(ac(t)-aa(t))))
        assert delta<1e-5
        res[path.name]=dict(identical=(d==c),repacked_sha256=sha(c),max_tangent_delta=delta)
    Path(k+'/proof/repack.json').write_text(json.dumps(res,indent=2)+'\n')
    print(res)
