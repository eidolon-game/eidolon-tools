"""Measure the two small front faces and the adjacent oak in the full-size orbit renders."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def measure(path):
    meta=json.loads((path/'shots.json').read_text())
    output={}
    for light in ('diffuse','raking'):
        for shot in ('detail','orbit'):
            key=light+'-'+shot
            if meta['A'][key]!=meta['B'][key]:
                raise ValueError('camera/light mismatch')
        v=meta['B'][key]
        cam,target=np.array(v['camera']),np.array(v['target'])
        forward=target-cam
        forward/=np.linalg.norm(forward)
        right=np.cross(forward,[0,0,1.])
        right/=np.linalg.norm(right)
        up=np.cross(right,forward)
        a=np.deg2rad(v['angle_deg'])
        rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        axis=np.array([-.64,-.128,0])
        def project(x,y):
            d=axis+rot@(np.array([x,y,1.06])-axis)-cam
            return [576,324]+(1152*v['mm']/36)*np.array([d@right,-d@up])/(d@forward)
        images=[]
        for tag in ('A','B'):
            with Image.open(path/(tag+'-'+key+'.png')) as im:
                if im.size!=(1152,648):
                    raise ValueError('requires full render')
                images.append(np.asarray(im.convert('RGB'))@[.2126,.7152,.0722])
        rows=[]
        for cx,side in [(.319,1),(.531,-1)]:
            def patch(p):
                x,y=np.floor(p).astype(int)
                return [round(float(np.median(im[y-1:y+2,x-1:x+2])),2) for im in images]
            pos=project(cx,-.02215)
            iron=patch(pos)
            wood=patch(project(cx+side*.029,-.027))
            rows.append(dict(x_mm=int(cx*1000),pixel_xy=pos.round(2).tolist(),
                        visible_face_width_px=round(float(np.linalg.norm(project(cx+.011,-.02215)-
                                                                         project(cx-.011,-.02215))),3),
                        same_pixels_A_B=iron,oak_A_B=wood,absolute_difference_B=round(abs(wood[1]-iron[1]),2)))
        output[light]=rows
    return output


if __name__=='__main__':
    print(json.dumps(measure(Path(sys.argv[1])),indent=2,sort_keys=True))
