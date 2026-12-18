"""Equal texel counts. Evaluate three footprints in RAM on a common physical grid."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from oak_front_gate import scan,region_uv,xyz
from oak_front import LABEL,PREFIX,SUFFIXES
from oak_budget import integrate,unit
from threshold_assets import FILES,check

R23='6a18ae9c78107f2483d6038d188501923b970c8fc1519ee776d2486b6a93dbec'


def points(front):
    x=xyz(front)[:,:,0].mean(1)
    groups=[]
    for lo,hi in zip([-.64,-.356,-.125,.136,.378],[-.356,-.125,.136,.378,.64]):
        faces=front[(x>lo)&(x<hi)]
        check(len(faces)==18,'fronts')
        p=xyz(faces)[:,:,0]
        u,v=np.meshgrid(np.linspace(p.min()+.008,p.max()-.008,97),np.linspace(.048,2.24,421))
        groups.append(region_uv(faces,np.c_[u.ravel(),v.ravel()]))
    return np.vstack(groups)


def bilinear(layer,uv):
    coords=(uv*layer.shape[1::-1]-.5).T[::-1]
    return np.stack([map_coordinates(layer[:,:,i],coords,order=1,mode='grid-wrap',output=float)
                     for i in range(3)],axis=1)


def metrics(role,a,b):
    if role=='BC':
        return dict(luma=np.abs((a-b)@[.2126,.7152,.0722]))
    if role=='N':
        dots=(unit(a/127.5-1)*unit(b/127.5-1)).sum(axis=1)
        return dict(normal_deg=np.degrees(np.arccos(dots.clip(-1,1))))
    return dict(roughness=np.abs(a[:,1]-b[:,1])/255,ao=np.abs(a[:,0]-b[:,0])/255)


def evaluate(base):
    _,_,parts,_=scan(base/'models'/FILES['Leaf'],R23)
    uv=points(parts[LABEL])
    result={}
    for role in SUFFIXES:
        with Image.open(base/'textures'/(PREFIX+role+'.png')) as im:
            layer=np.asarray(im)
        reference=bilinear(layer,uv)
        for du,dv in [(1,4),(2,2),(4,1)]:
            grid=integrate(role,layer,du,dv)
            stats=result.setdefault('%dx%d'%grid.shape[1::-1],dict(points=len(uv)))
            for key,err in metrics(role,reference,bilinear(grid,uv)).items():
                stats[key]=dict(mae=round(float(err.mean()),6),p95=round(float(np.percentile(err,95)),6))
    return result


if __name__=='__main__':
    print(json.dumps(evaluate(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True,allow_nan=False))
