"""A/B coverage and signal, in encoded RGB. Measure only the five visible fronts and the whole frame."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, gaussian_filter
from threshold_assets import check


def report(root,variant,photos,a,b):
    shots=json.loads((photos/'shots.json').read_text())
    for tag,folder,mask in [('A',root/'input',a),('B',variant,b)]:
        path=folder/'models'/'Veyr_open_review.glb'
        check(str(mask['source'])==shots[tag]['sha256']==sha256(path.read_bytes()).hexdigest(),'clip identity')
    result={}
    for view in ['detail','orbit','ring']:
        mask=a[view]
        check(np.array_equal(mask,b[view]) and mask.shape==(648,1152),'visibility')
        stats=result[view]=dict(pixels=int(mask.sum()),percent=round(float(mask.mean()*100),5))
        core=binary_erosion(mask,iterations=3)
        stats['inside_px']=int(core.sum())
        for light in ['diffuse','raking']:
            key=light+'-'+view
            check(shots['A'][key]==shots['B'][key],'view or key differs')
            frames=[np.asarray(Image.open(photos/(tag+'-'+key+'.png')).convert('RGB'),float) for tag in 'AB']
            check(frames[0].shape==frames[1].shape==(648,1152,3),'full images required')
            delta=abs(frames[0]-frames[1])
            entry=stats[light]=dict(full_rgb_mae=round(float(delta.mean()),5),
                                   front_rgb_mae=round(float(delta[mask].mean()),5))
            for tag,frame in zip('AB',frames):
                luma=frame@[.2126,.7152,.0722]
                band=gaussian_filter(luma,1.1)-gaussian_filter(luma,4.2)
                entry[tag]=dict(median_luma=round(float(np.median(luma[core])),4),
                                detail_contrast=round(float(np.std(band[core])),4))
    return result


if __name__=='__main__':
    root,variant,folder,x,y=(Path(p).resolve() for p in sys.argv[1:])
    with np.load(x) as a,np.load(y) as b:
        print(json.dumps(report(root,variant,folder,a,b),indent=2,sort_keys=True,allow_nan=False))
