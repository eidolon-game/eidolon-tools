import numpy as np
def project(P,eye,target,lens):
    def unit(v):return v/np.linalg.norm(v)
    n=unit(np.subtract(target,eye))
    r=unit(np.cross(n,[0,0,1]))
    u=np.cross(r,n)
    q=P-eye
    return (q@np.array([r,-u]).T)/(q@n)[:,None]*1920*lens/36+[960,540]
