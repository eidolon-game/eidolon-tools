"""One continuous wool shell. The upper fold turns back over the cloth.
Units m. Bed frame origin. No imported mesh or external texture.
"""
import numpy as np,sys
from pathlib import Path
from math import sin,cos,pi,exp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import Geometry
def smooth(t):
    x=min(1,max(0,t))
    return x*x*(3-2*x)
def shape(x,r):
    # draped width as arc-length with gravity folds around the rail
    a=abs(r);b=1 if r>=0 else -1
    top=.50025-.022*(x/.92)**4+.011*smooth((abs(x)-.69)/.16)*smooth((a-.26)/.08)-.015*min(1,(a/.395)**4)
    d=max(0,a-.343)
    phi=min(pi/2,d/.143)
    hang=max(0,d-.143*pi/2)
    y=min(a,.343)+.143*sin(phi)
    z=top-.138*(1-cos(phi))-hang
    fr=smooth((a-.34)/.235)
    fan=(x+.17)*25+(r*.6)+2.5*sin(6.7*x-.66*r)
    # tension valley at foot and diagonals at the turn
    wrinkles=.004*(1+sin(x*15+r*3))+.0045*(.55+.45*cos(x*17+r*21))
    wrinkles+=.032*exp(-((x+.48+.12*sin(5*r))/.072)**2)*(.73+.22*sin(10*r))
    wrinkles+=.025*exp(-((x-.19+.18*r+.03*cos(7*r))/.060)**2)*(.61+.38*cos(6*r))
    wrinkles+=.013*exp(-((x+.76-.23*r)/.045)**2)*smooth((r+.32)/.42)
    wrinkles+=.003*sin(r*41+x*13)*exp(-((x-.37)/.18)**2)
    normal=wrinkles+fr*(.006+.012*sin(fan)+.0045*cos(62*x+2*r))
    y+=(normal+.007)*sin(phi)
    z+=(normal+.007)*cos(phi)+fr*.011*cos(fan)+fr*.017*sin(x*9+r*.4)
    return np.array([x,b*y,z]),np.array([0,b*sin(phi),cos(phi)])
def fold(r):return .416+.015*sin(5*r+.3)-.012*r+.007*sin(17*r)
def point(t,r,h):
    end=fold(r)
    if t<1: # foot to turnover
        x=-.901+(end+.901)*t+.012*sin(9*r+.4)*(1-t)
        p,n=shape(x,r)
        return p+n*h
    if t<=2:
        ang=pi*(t-1)
        p,n=shape(end,r)
        return p+(.013-(.013-h)*cos(ang))*n+np.array([(.013-h)*sin(ang),0,0])
    x=end-(t-2)*(.207+.016*cos(8*r)+.021*sin(4*r))
    p,n=shape(x,r)
    extra=.026-.014*smooth((t-2)/.8)+.008*sin((t-2)*pi)*(.58+.42*cos(21*r))
    return p+(extra-h)*n
def mesh(low):
    g=Geometry()
    # Parametric length follows warp. Slight gathers at the selvage.
    n,m,k,h=(40,36,5,8) if low else (88,76,10,16)
    ts=list(np.linspace(0,1,n+1))+list(np.linspace(1,2,k+1)[1:])+list(np.linspace(2,3,h+1)[1:])
    rs=np.linspace(-.645,.645,m+1)
    U=np.interp(ts,[0,1,2,3],[.006,.831,.857,.994])
    V=np.linspace(.006,.994,m+1)
    sides=[]
    for side in (-1,1):
        ids=np.empty((len(ts),m+1),dtype=int)
        for i,t in enumerate(ts):
            for j,r in enumerate(rs):
                rr=r+.0025*sin(32*t+r*3)*(r/.645)**6
                edge=min(U[i],1-U[i],V[j],1-V[j])
                thickness=.0046+.0018*exp(-((edge-.012)/.009)**2)
                ids[i,j]=g.add(point(t,rr,side*thickness))
        sides.append(ids)
        for i in range(len(ts)-1):
            for j in range(m):g.quad([ids[i,j],ids[i+1,j],ids[i+1,j+1],ids[i,j+1]],U[i],V[j],U[i+1],V[j+1])
    a,b=sides
    for i in (0,-1):
        for j in range(m):g.quad([a[i,j],b[i,j],b[i,j+1],a[i,j+1]],.006,V[j],.013,V[j+1])
    for j in (0,-1):
        for i in range(len(ts)-1):g.quad([a[i,j],a[i+1,j],b[i+1,j],b[i,j]],U[i],.006,U[i+1],.013)
    # Looped edge thread protrudes along the short hem above the return.
    if not low:
        for r in np.linspace(-.636,.636,92):
            section=np.searchsorted(rs,r)-1
            q=(r-rs[section])/(rs[section+1]-rs[section])
            def hem(ids):
                return g.pos[ids[-1,section]]*(1-q)+g.pos[ids[-1,section+1]]*q
            p=.5*(hem(a)+hem(b));N=hem(a)-hem(b);N/=np.linalg.norm(N)
            loops=[]
            for theta in np.linspace(-pi/2,pi/2,6):
                u=np.array([-1.,0,0])
                axis=cos(theta)*u+sin(theta)*N
                t=np.cross(u,N)
                loops.append([g.add(p-.003*u+(.0033+.009*cos(theta))*axis+.00105*(axis*cos(i*pi/2)+t*sin(i*pi/2))) for i in range(4)])
            for j,(A,B) in enumerate(zip(loops,loops[1:])):
                for i in range(4):
                    l=(i+1)%4;g.quad([A[i],A[l],B[l],B[i]],.038+i*.00042,.33+j*.002,.038+(i+1)*.00042,.33+(j+1)*.002)
            for loop in [loops[0],loops[-1]]:g.quad(loop,.038,.33,.039,.331)
    for v in g.pos:v[2]-=.000142 if low else .000210
    g.dump(Path(sys.argv[1]),'SM_RecruitWool_S06'+('_LOD1' if low else ''))
for low in (False,True):mesh(low)
