"""Original jointed ossuary tick. Solve 8 two-link chains in world space with fixed stance targets."""
import numpy as np,sys,json
from pathlib import Path
from scipy.spatial.transform import Rotation
from scipy.integrate import cumulative_trapezoid
from scipy.spatial import ConvexHull
from math import pi,cos,sin
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import Geometry
def unit(x):return x/np.linalg.norm(x)
def R(axis,x):return Rotation.from_rotvec(np.array(axis)*x).as_matrix()
def Z(x):return R([0,0,1],x)
def sm(t):
    x=np.clip(t,0.,1.)
    return x*x*(3-2*x)
dt=1/240
time=np.arange(0,16+dt/2,dt)
def rate(t):return sm((t-2.0)/1.4)*sm((13.4-t)/1.6)
def heading(t):return 1.34*sm((t-7.9)/4.3)
vel=.238*rate(time)
route=cumulative_trapezoid(np.stack((vel*np.sin(heading(time)),-vel*np.cos(heading(time)),vel*0),axis=1),dx=dt,axis=0,initial=0)
def path(t):return route[int(round(max(t,0)/dt))]
period=.75
def basis(d,yy):
    x=unit(d);z=unit(np.cross(x,yy))
    return np.column_stack((x,np.cross(z,x),z))
legs=[(s,i) for s in (-1,1) for i in range(4)]
names=['Root','Shield','Head','FangL','FangR']
parents=[-1,0,1,2,2]
for s,i in legs:
    stem=('L' if s<0 else 'R')+str(i+1)
    names.extend(stem+'_'+a for a in ('Coxa','Shin','Hook'))
    parents.extend([1,len(parents),len(parents)+1])
def pose(t):
    yaw=heading(t);root=path(t);turn=Z(yaw)
    ph=2*pi*(t-2)/period
    sway=rate(t)*sin(ph+.2)
    bob=.0028*sin(t*4.8)+rate(t)*(.0048*cos(2*ph)-.007)
    centre=root+turn@[.008*sway,.012*sin(t*1.8)*.16,.232+bob]
    torso=turn@R([0,1,0],.035*sway)@R([1,0,0],.027*sin(ph*2)*rate(t)+.014*sin(t*3))
    neck=centre+torso@[0,-.17,.003]
    head=torso@Z(.049*sin(t*2.7))@R([1,0,0],.039*sin(t*3.4))
    joints=[(root,turn),(centre,torso),(neck,head)]
    for s in (-1,1):joints.append((neck+head@[.057*s,-.104,-.022],head@Z(s*(.055*sin(4*t)+.028*sin(8*t)))))
    contacts=[];knees=[];heights=[]
    for s,i in legs:
        p=(t-2)/period+(i+(s>0))%2*.5
        a=p%1
        start=t-a*period
        k=sm(a/.37)
        before=start-.315*period;after=start+.685*period
        heel=np.array([s*[.341,.378,.374,.337][i],[-.335,-.116,.104,.321][i],.066])
        def plant(tp):return path(tp)+Z(heading(tp))@heel
        foot=(1-k)*plant(before)+k*plant(after)
        lift=.053*(sin(pi*min(a/.37,1))**2)*rate(start+.18*period)
        foot[2]+=lift
        ankle=Z((1-k)*heading(before)+k*heading(after))
        toe=foot+ankle@np.array([.012*s,-.057,-.066])
        heights.append(lift)
        if lift<1e-8:contacts.append(toe[:2])
        hip=centre+torso@[s*[.114,.159,.171,.128][i],[-.145,-.045,.060,.155][i],[-.019,-.026,-.028,-.02][i]]
        d=foot-hip;ln=np.linalg.norm(d);dx=unit(d)
        aim=turn@np.array([s*.78,[-.54,-.22,.17,.57][i],1.3])
        out=unit(aim-dx*(aim@dx))
        upper,lower=.202,.222
        bend=(upper**2-lower**2+ln*ln)/(2*ln)
        assert abs(bend)<upper,(t,i,ln)
        knee=hip+dx*bend+out*np.sqrt(upper**2-bend**2)
        tangent=unit(np.cross(dx,out))
        joints.extend([(hip,basis(knee-hip,tangent)),(knee,basis(foot-knee,tangent)),(foot,ankle)])
        knees.append(np.degrees(np.arccos(np.clip((upper**2+lower**2-ln**2)/(2*upper*lower),-1,1))))
    h=ConvexHull(contacts)
    support=-max(h.equations[:,:2]@centre[:2]+h.equations[:,2])
    return joints,np.array(knees),heights,support
def mat(p,A):
    T=np.eye(4);T[:3,:3]=A;T[:3,3]=p
    return T
C=mat([0,0,0],R([1,0,0],-pi/2))
frames=np.arange(361)/24
S=[pose(t) for t in frames]
rest=S[0][0]
def transform(joints):return C@np.array([mat(*j) for j in joints])@C.T
W=np.array([transform(j[0]) for j in S])
local=W.copy()
for j,p in enumerate(parents):
    if p>=0:local[:,j]=np.linalg.inv(W[:,p])@W[:,j]
rot=Rotation.from_matrix(local[:,:,:3,:3].reshape(-1,3,3)).as_quat().reshape(len(frames),-1,4)
for i in range(1,len(frames)):
    rot[i,np.sum(rot[i-1]*rot[i],axis=1)<0]*=-1
extra=dict(bind=np.linalg.inv(W[0]).transpose(0,2,1),parents=parents,names=names,rot=rot,tra=local[:,:,:3,3])
work=Path(sys.argv[1])
np.savez(work/'world.npz',world=W,lift=np.array([s[2] for s in S]),angles=np.array([s[1] for s in S]),margin=[s[3] for s in S])
print('ground clearance targets',min(s[3] for s in S),np.min([s[1] for s in S]),np.max([s[1] for s in S]))
# Each ring belongs to one anatomic segment. All meshes are closed. End caps have separate UVs.
def spindle(j,profile,style,n=16,seed=0,etch=.02,flex=None):
    n=max(6,n//2) if low else n
    rings=[];vlist=[]
    pos,orient=rest[j]
    L=len(profile)
    for k,(o,ex,ey) in enumerate(profile):
        vs=[]
        for i in range(n):
            t=2*pi*i/n
            p=o+(ex*cos(t)+ey*sin(t))*(1+etch*(.51*cos(5*t+seed)+.26*sin(11*t-k*.75+seed)+.28*sin(3*t+k*.96)))
            vs.append(g.add(pos+orient@p,j,*(flex(k) if flex else (0,0))))
        rings.append(vs)
        vlist.append(style*.25+.011+.228*k/(L-1))
    u0=.02+(seed*.153)% .42
    for k,(r1,r2) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            b=(i+1)%n
            g.quad([r1[i],r1[b],r2[b],r2[i]],u0+.54*i/n,vlist[k],u0+.54*(i+1)/n,vlist[k+1])
    for idx in (0,-1):
        ids=rings[idx]
        g.face(ids,[(.5+.09*cos(2*pi*i/n),.125+style*.25+.09*sin(2*pi*i/n)) for i in range(n)])
def bulb(j,centre,radii,style,n=22,m=13,ang=0,seed=0,groove=0):
    # Longitudinal sections with offset crown, tapered flanks and ribbed edges.
    rx,ry,rz=radii; turns=Z(ang);profile=[]
    for z in np.linspace(-1.486,1.486,max(5,m//2) if low else m):
        f=cos(z);d=sin(z)
        o=np.array(centre)+turns@[0,d*ry,groove*(.6*cos(z*7)+.4*sin(z*13))-.12*rz*d*d]
        profile.append((o,turns@[rx*f*(1+.095*d),0,0],np.array([0,0,rz*f])))
    spindle(j,profile,style,n,seed,.036 if style!=3 else .004)
def shaft(j,xr,style,seed,n=14,flex=None):
    spindle(j,[(np.array([x,0,0]),np.array([0,r,0]),np.array([0,0,r*.91])) for x,r in xr],style,n,seed,.043,flex)
def arc(j,pts,style,seed,n=12):
    prof=[]
    for k,(*o,r) in enumerate(pts):
        d=np.subtract(pts[min(k+1,len(pts)-1)][:3],pts[max(k-1,0)][:3])
        A=basis(d,[1,0,0])
        prof.append((np.array(o),A[:,1]*r,A[:,2]*r*.87))
    spindle(j,prof,style,n,seed,.025)
def model():
    bulb(1,[0,.034,-.004],[.204,.288,.137],2,44,26,groove=.004)
    bulb(1,[0,.038,.041],[.217,.294,.142],0,58,34,groove=.005)
    # Dorsal scutes follow the curvature of the main shield.
    for s in (-1,1):
        for i in range(5):
            y=-.131+i*.085
            span=np.sqrt(1-((y-.038)/.294)**2)
            x=.086*span
            z=.041+.129*span
            bulb(1,[s*x,y,z-.012],[.056*span,.069,.023],1,21,13,-s*(.42+.04*i),i*2+s,.002)
            bulb(1,[s*.18*span,y,z-.071],[.039*span,.073,.038],0,19,12,-s*.2,i+i*s)
            if not low:
                for h in range(3):
                    bulb(1,[s*(x+.004+h*.011),y+.008*h,z+.008-.005*h],[.004,.008,.003],0,8,6,0,i)
        bulb(2,[s*.058,-.048,.016],[.071,.102,.069],0,28,15,-s*.1,s)
        bulb(2,[s*.078,-.121,.048],[.035,.035,.031],2,20,12)
        bulb(2,[s*.081,-.132,.053],[.027,.03,.025],3,28,16,seed=4)
        for h in range(2):
            bulb(2,[s*(.107+.009*h),-.102+.024*h,.042],[.011,.012,.012],3,14,9,seed=h)
        f=3+int(s>0)
        arc(f,[(0,0,0,.026),(.008*s,-.033,0,.034),(.016*s,-.065,.003,.026),(.018*s,-.079,.001,.019)],0,s)
        arc(f,[(.018*s,-.072,.002,.019),(.017*s,-.085,-.004,.018),(.008*s,-.103,-.015,.013),(-.009*s,-.123,-.019,.008),(-.029*s,-.132,-.015,.0013)],2,s+1)
        for h in range(6):
            x=s*(.088+h*.004)
            arc(2,[(x,-.12+.008*h,.014,.0016),(x*1.1,-.135+.008*h,-.004,.001),(x*1.14,-.143+.008*h,-.022,.00025)],1,h,5)
    bulb(2,[0,-.066,.008],[.093,.102,.066],0,24,17)
    for i in range(6):
        y=-.139+.074*i
        z=.041+.142*np.sqrt(1-((y-.038)/.294)**2)
        bulb(1,[0,y,z-.001],[.017,.048,.013],0,18,11,seed=i)
    for i,(side,k) in enumerate(legs):
        j=5+3*i
        shaft(j,[(-.018,.021),(.005,.037),(.045,.044),(.082,.039),(.134,.031),(.178,.033),(.2,.019)],0,i,18)
        shaft(j,[(.148,.029),(.165,.033),(.176,.032),(.194,.021)],1,i,14)
        # A soft, ribbed sleeve spans each hinge, with blended weights.
        shaft(j,[(.179,.027),(.19,.035),(.197,.037),(.204,.036),(.213,.032),(.225,.014)],2,i,16,lambda z:(j+1,[0,.12,.32,.49,.59,.65][z]))
        shaft(j+1,[(-.021,.014),(-.013,.028),(.002,.036),(.017,.039),(.056,.035),(.112,.027),(.154,.022),(.174,.019)],1,i,20)
        shaft(j+1,[(.149,.021),(.158,.024),(.167,.024),(.18,.021),(.2,.016),(.222,.015),(.236,.006)],2,i,15)
        for x in [.034,.048,.061,.084]:
            arc(j+1,[(x,0,-.027,.003),(x-.002,0,-.043,.002),(x-.012,0,-.057,.0004)],2,i,6)
        # Distal hook, bottom cap under load. Terminal cap is horizontal.
        arc(j+2,[(0,0,.012,.009),(0,0,0,.015),(.004*side,-.012,-.024,.012),(.011*side,-.034,-.046,.009),(.012*side,-.057,-.06,.004),(.012*side,-.057,-.066,.0018)],2,i)
for low in (False,True):
    g=Geometry();model()
    g.dump(work,'SK_OssuaryTick_S06'+('_LOD1' if low else ''),**extra)
