"""Private R24. Integrate procedural R23 output over an elongated texel footprint."""
from pathlib import Path
import sys
import numpy as np
from oak_front import revise
from threshold_assets import check


def unit(a):
    length=np.linalg.norm(a,axis=-1,keepdims=True)
    check(np.all(length>1e-6),'zero normal')
    return a/length


def integrate(role,samples,du=4,dv=1):
    """Average radiance, unit normals or microfacet alpha. Input order V,U,channel."""
    h,w,c=samples.shape
    check(c==3 and w%du==h%dv==0 and du*dv==4,'footprint')
    target=np.empty((h//dv,w//du,3),dtype='u1')
    for start in range(0,h,128):
        p=samples[start:start+128].astype('f')/255.
        if role=='BC':
            p=np.where(p<=.04045,p/12.92,((p+.055)/1.055)**2.4)
        elif role=='N':
            p=unit(2*p-1)
        elif role=='ORM':
            p[:,:,1]**=2
        else:
            raise ValueError(role)
        q=p.reshape(-1,dv,w//du,du,3).mean(axis=(1,3))
        if role=='BC':
            q=np.where(q<=.0031308,12.92*q,1.055*q**(1/2.4)-.055)
        elif role=='N':
            q=.5*(1+unit(q))
        elif role=='ORM':
            q[:,:,1]=np.sqrt(q[:,:,1])
        target[start//dv:(start+128)//dv]=np.rint(q*255).clip(0,255).astype('u1')
    return target


if __name__=='__main__':
    revise(*(Path(s).resolve() for s in sys.argv[1:]),integrate=integrate)
