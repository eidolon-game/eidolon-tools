"""Measure fixed screen-space samples on the exposed end, grip and wide view."""
from pathlib import Path
import json
from hashlib import sha256
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
sys.path.append(str(Path(__file__).parent))
from threshold_assets import check
from latch_read import measure


def metrics(root,final,photos,control=None):
    info=json.loads((photos/'shots.json').read_text())
    for tag,path in [('A',root/'input'),('B',final)]:
        check(sha256((path/'models'/'Veyr_open_review.glb').read_bytes()).hexdigest()==info[tag]['sha256'],'clip ID')
    stats={'signal':measure(photos)}
    for light in ['diffuse','raking']:
        for view in ['detail','orbit']:
            key=light+'-'+view
            a,b=[np.array(Image.open(photos/(t+'-'+key+'.png')).convert('RGB'),float) for t in 'AB']
            check(a.shape==b.shape==(648,1152,3),'full images required')
            delta=abs(a-b)
            report={'rgb_mae_255':round(float(delta.mean()),6),'pixels_over_8':int((delta.max(-1)>8).sum())}
            if control:
                reference=np.array(Image.open(control/('B-'+key+'.png')).convert('RGB'),float)
                report['max_abs_change_stage_to_B']=int(abs(reference-b).max())
                report['stage_B_changed_pixels']=int((reference!=b).any(-1).sum())
            if view=='detail':
                # Project a physical inset clear of the curved bevel and saddles, in metres.
                params=info['B'][key]
                check(params['frame']==0,'closed')
                cam=np.array(params['camera'])
                fwd=np.array(params['target'])-cam
                fwd/=np.linalg.norm(fwd)
                right=np.cross(fwd,[0,0,1.])
                right/=np.linalg.norm(right)
                up=np.cross(right,fwd)
                y,x=np.mgrid[0:648,0:1152]
                rays=(fwd+((x+.5-576)[:,:,None]*right-(y+.5-324)[:,:,None]*up)*(36/(1152*params['mm'])))
                for name,axis,point,lim in [('end',0,.28,[-.051,-.033]),('grip',1,-.027,[.35,.50])]:
                    pos=cam+rays*((point-cam[axis])/rays[:,:,axis:axis+1])
                    test=(pos[:,:,2]>1.05)&(pos[:,:,2]<1.07)&(pos[:,:,1-axis]>lim[0])&(pos[:,:,1-axis]<lim[1])
                    check(test.sum()>500,'insufficient crop')
                    row=dict(pixels=int(test.sum()))
                    for tag,frame in [('A',a),('B',b)]:
                        luma=frame@[.2126,.7152,.0722]
                        residual=gaussian_filter(luma,1.1)-gaussian_filter(luma,4.2)
                        row[tag]=dict(mean=round(float(luma[test].mean()),3),
                                      std_band=round(float(residual[test].std()),3),
                                      clipped=int(np.sum(luma[test]>=254)))
                    report[name]=row
            stats[key]=report
    return stats


if __name__=='__main__':
    print(json.dumps(metrics(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True))
