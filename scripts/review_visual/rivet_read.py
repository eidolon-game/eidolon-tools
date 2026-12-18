"""Count visible head pixels and measure the A/B and B/C differences on aligned frames."""
from pathlib import Path
from hashlib import sha256
import sys
import json
import numpy as np
from PIL import Image
from threshold_assets import check


def report(root,close,light,photos,masks):
    stats={}
    shots=json.loads((photos/'shots.json').read_text())
    for tag,obj,mask in zip('ABC',[root/'input',close,light],masks):
        path=obj/'models'/'Veyr_open_review.glb'
        check(str(mask['source'])==shots[tag]['sha256']==sha256(path.read_bytes()).hexdigest(),'clip identity')
    for view in ['detail','orbit']:
        test=[mask[view] for mask in masks]
        check(all(m.shape==(648,1152) and m.any() for m in test),'screen masks')
        desc=stats[view]=dict(pixels=[int(m.sum()) for m in test],
                              percent=[round(float(m.mean()*100),5) for m in test])
        for lighting in ['diffuse','raking']:
            k=lighting+'-'+view
            check(shots['A'][k]==shots['B'][k]==shots['C'][k],'shot drift')
            frames=[np.asarray(Image.open(photos/(tag+'-'+k+'.png')).convert('RGB'),float) for tag in 'ABC']
            check(all(f.shape==(648,1152,3) for f in frames),'full images required')
            desc[lighting]={}
            for i,j,key in [(0,1,'AB'),(1,2,'BC')]:
                delta=abs(frames[i]-frames[j])
                union=test[i]|test[j]
                desc[lighting][key]=dict(full_rgb_mae=round(float(delta.mean()),6),
                    heads_rgb_mae=round(float(delta[union].mean()),5),
                    union_pixels=int(union.sum()),silhouette_xor=int((test[i]^test[j]).sum()))
    return stats


if __name__=='__main__':
    root,close,light,photos,a,b,c=(Path(p).resolve() for p in sys.argv[1:])
    with np.load(a) as ma,np.load(b) as mb,np.load(c) as mc:
        print(json.dumps(report(root,close,light,photos,[ma,mb,mc]),indent=2,sort_keys=True,allow_nan=False))
