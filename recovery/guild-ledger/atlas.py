"""Original surface synthesis. No image, font, scan or game data is read."""
import math
from pathlib import Path
from random import Random
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as blur
from scipy.spatial import cKDTree
dst=Path('export')
dst.mkdir(exist_ok=True)
rng=np.random.default_rng(1505)
R=Random(7615)
S=2048
maps={k:np.zeros((S,S,3),np.uint8) for k in ['BC','N','ORM']}

def noise(s,t=None):
    return np.array(Image.fromarray(rng.normal(size=(max(2,H//(t or s)),max(2,W//s))).astype('f')).resize((W,H),Image.Resampling.BICUBIC))
def grid(w,h):
    global W,H,x,y
    W,H=w,h
    y,x=np.indices((h,w),dtype='f')
def paint(i,j,color,bump,rough,metal=0,ao=1):
    v,u=np.gradient(bump)
    norm=np.dstack([-u,v,np.ones_like(v)])
    norm/=np.linalg.norm(norm,axis=2,keepdims=True)
    for k,data in [('BC',color),('N',(norm+1)*127.5),('ORM',np.stack(np.broadcast_arrays(ao,rough,metal),-1)*255)]:
        maps[k][j:j+H,i:i+W]=np.clip(data,0,255).astype('uint8')
def inkwork(side):
    # A ledger grid, nonlinguistic quill marks, tallies and hand-ruled ornament.
    masks=[Image.new('L',(W,H),0) for _ in range(3)]
    ink,red,gold=[ImageDraw.Draw(a) for a in masks]
    def line(d,pts,w=2,val=210): d.line(pts,int(val),w,joint='curve')
    def pen(d,x,y,length,scale=1):
        stop=x+length
        while x<stop-12:
            a=R.randint(7,17)*scale
            b=R.randint(7,18)*scale
            if R.random()<.22:b*=1.7
            z=y+R.randint(-3,3)
            w=R.randint(2,4);tone=R.randint(170,255)
            line(d,[(x,z-3),(x+a*.6,z-b*.78),(x+a*.8,z-b)],1,tone)
            line(d,[(x+a*.8,z-b),(x+a*.45,z-2),(x+a*.62,z),(x+a,z-3)],w,tone)
            if R.random()<.31:
                line(d,[(x+a*.45,z-2),(x+a*.12,z+7),(x-a*.5,z+9),(x-a*.1,z+6),(x+a,z-3)],1,tone)
            elif R.random()<.22:
                line(d,[(x+a*.3,z-b-3),(x+a*1.3,z-b-7)],2,tone)
            if R.random()<.26:
                # Hook of the quill and a hairline return.
                line(d,[(x+a,z-3),(x+a*.3,z-b*.65),(x-.23*a,z-b*.47),(x,z),(x+a*1.33,z-4)],2,tone)
            if R.random()<.16:
                line(d,[(x+a*.62,z),(x+a*.51,z-14),(x+a*1.1,z-23),(x+a*1.21,z-16),(x+a*.54,z-8)],1,tone)
            x+=a
            if R.random()<.18:x+=R.uniform(7,18)
    for j in (0,6,15):
        red.rounded_rectangle((76+j,94+j,943-j,1330-j),radius=12,outline=[170,220,110][(0,6,15).index(j)],width=2 if j else 4)
    for a in (101,920):
        for b in (118,1307):
            for rad,d in [(26,red),(18,gold),(11,ink)]:
                line(d,[(a-rad,b),(a,b+rad),(a+rad,b),(a,b-rad),(a-rad,b)],4)
    for i in range(2):
        for a in range(128,894,17):
            b=(132,1290)[i]
            line(gold,[(a,b),(a+8,b+6),(a+17,b),(a+8,b-6),(a,b)],2)
    for a in (120,206,210,580,728,735,900):
        line(red,[(a,240),(a+R.uniform(-2,2),1268)],2,159)
    for b in range(248,1273,51):
        line(ink,[(118,b),(558,b+R.uniform(-2,2)),(902,b+R.uniform(-2,2))],1,128)
    for a in (122,590,746):
        pen(red,a+10,226,120 if a>500 else 210,1.5)
    for a in (308,716):
        line(red,[(a-164,179),(a+139,179)],3)
        for k in (-1,1):
            line(gold,[(a-143,179),(a-112,179+k*8),(a+99,179+k*8),(a+121,179)],2)
    for rad,d in [(31,red),(22,ink),(17,gold),(9,red)]:
        pts=[(512+math.cos(i*math.pi/8)*rad,179+math.sin(i*math.pi/8)*rad) for i in range(17)]
        line(d,pts,4)
    for i in range(20 if not side else 12):
        b=283+i*51
        for j in range(1+i%4):line(red,[(174-j*11,b-18),(167-j*11,b)],3,R.randint(135,245))
        pen(ink,225,b,R.uniform(135,316))
        if R.random()<.83:pen(ink,596,b,R.uniform(38,117))
        if R.random()<.4:pen(red,750,b,R.uniform(61,125))
        else:
            for a in range(776,776+R.randint(1,5)*15,15):line(ink,[(a,b),(a+8,b-18)],3)
            if i%5==1:line(ink,[(753,b-2),(836,b-16)],2)
        if i in (3,11) and not side:line(red,[(218,b+4),(527,b-19)],2)
    # capillary bleed, interruptions and small splashes
    for _ in range(6):
        a,b=R.uniform(160,871),R.uniform(250,1110)
        for i in range(14):
            u,v,r=R.gauss(a,13),R.gauss(b,11),R.uniform(.2,2.2)
            ink.ellipse((u-r,v-r,u+r,v+r),R.randint(119,205))
    return [np.array(m,dtype='f')/255 for m in masks]
grid(1024,1440)
for side in range(2):
    ink,red,gold=inkwork(side)
    pulp=noise(1); mottled=noise(24); warp=noise(100); ripple=noise(7)
    edge=np.minimum.reduce([x,y,W-x,H-y])+mottled*3+warp*7
    patina=61*np.exp(-np.maximum(0,edge-22)/43)
    for j in range(125):
        a=R.randrange(W); b=R.randrange(H); r=R.uniform(.8,14)
        lo,hi=max(0,b-35),min(H,b+36)
        rr=np.hypot(x[lo:hi]-a,y[lo:hi]-b)
        patina[lo:hi]+=R.uniform(7,77)*np.exp(-(rr/r)**2)
    tide=np.sqrt(((x-(181 if side else 836))*.79)**2+(y-1047)**2)+mottled*3+ripple*1.2+warp*9
    patina+=11*(tide<141)+20*np.exp(-((tide-142)/4)**2)
    grain=6*mottled+6*warp+4*ripple+6*pulp+2*noise(2,15)
    tone=np.array([222,201,159])+(grain-patina)[:,:,None]*[.72,1,1.05]
    pressed=0
    for f,col in [(ink,[44,28,21]),(red,[128,38,17]),(gold,[183,121,44])]:
        a=np.clip((.69*blur(f,.42)+.46*blur(f,1.65))*(1+pulp*.085+ripple*.07),0,1)
        a=np.clip(a*1.23,0,1)
        tone=tone*(1-a[:,:,None])+a[:,:,None]*col
        pressed+=a
    fiber=.055*pulp+.085*noise(2,8)+.018*noise(9,1)
    paint(side*1024,0,tone,fiber+.38*ripple+.72*mottled+warp*3-.10*pressed,.73+.04*ripple-.14*pressed,.48*gold,1-.10*pressed)
grid(2048,224)
h=noise(1,1)
thick=noise(360,2)+.32*noise(43,1)
line=np.sin(y*1.2+noise(210,33))*.3+thick
paint(0,1440,[183,149,101]+(h*7+line*29+noise(22)*7)[:,:,None],.32*line+.06*h,.73+.07*h,0,.87+.075*line)
grid(2048,256)
# Crackle of compressed leather, rubbed high points, nicks, edge stitching.
d=cKDTree(rng.random((11900,2))*[W,H]).query(np.dstack([x,y]),k=2)[0]
grain=np.exp(-((d[:,:,1]-d[:,:,0])/1.35)**2)+noise(1)*.23
grain=blur(grain,.45)
n=noise(11);p=noise(47);r=noise(2)
stitch=(np.exp(-((y-38)/3)**2)+np.exp(-((y-218)/3)**2))*(np.cos(x*.30)<.58)
wear=np.clip(n*.14+p*.21+.1*r+np.exp(-((y-128)/92)**4)*.22,0,1)
base=[68,27,17]+(n*5+p*6-12*grain+r*5)[:,:,None]+wear[:,:,None]*[87,65,41]+stitch[:,:,None]*[110,94,67]
paint(0,1664,base,-.42*grain+.22*r+.38*n+.7*stitch,.58-.26*wear+r*.05,0,.95-.088*grain)
grid(1024,128)
thread=np.cos(x*2.47)*np.cos(y*1.24)+.36*noise(8,1)
gold=np.maximum(np.exp(-((y-20)/3)**2),np.exp(-((y-108)/3)**2))+(np.abs(np.abs(y-64)-20*np.abs(np.sin(x*.047)))<1.8)
paint(0,1920,[119,14,21]+(thread*11+noise(14)*8+noise(1)*6)[:,:,None]+gold[:,:,None]*[95,128,45],.165*thread+.1*gold,.56+thread*.06,.31*gold)
br=noise(2);oxide=np.clip(noise(14)*.35+noise(4)*.1+br*.2,0,1)
paint(1024,1920,[196,132,59]+(7*br+noise(1)*8)[:,:,None]-oxide[:,:,None]*[130,68,17],.13*br-.32*oxide,.34+.45*oxide,.98-.46*oxide)
for k,m in maps.items():
    Image.fromarray(m).save(dst/f'T_S05_{k}.png')
