"""Generate maps directly from fibre and carapace fields. +Y normal, v increases upwards."""
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image
from pathlib import Path
import sys
n=2048
v,u=np.mgrid[0:n,0:n].astype('f')/(n-1)
def noise(a,b=None):
    return map_coordinates(rng.normal(size=(b or a,a)).astype('f'),[v*((b or a)-1),u*(a-1)],order=3)
def band(x,centre,w,blur=.0007):
    return np.clip(.5+(w-abs(x-centre))/blur,0,1)
def mix(a,b,x):
    return np.array(a,dtype='f')*(1-x[...,None])+np.array(b,dtype='f')*x[...,None]
def save(path,c,h,rough,ao):
    dy,dx=np.gradient(h)
    # image rows are flipped on save
    norm=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    for k,data in [('BC',c),('N',127.5+127.5*norm),('ORM',np.stack((ao,rough,np.zeros_like(ao)),axis=-1)*255)]:
        Image.fromarray(np.uint8(np.clip(data[::-1]+.5,0,255))).save(Path(path)/'export'/('T_S06_'+k+'.png'),compress_level=4)
def wool():
    rng2=noise(65); slub=noise(180,700)
    a=noise(15);b=noise(40);c=noise(260)
    fuzz=rng.standard_normal(v.shape,dtype='f')
    uu=u+.0008*noise(13)+.00013*noise(80)
    vv=v+.00055*noise(17)+.00013*noise(75)
    # 2/2 chevron twill and contrasting hand-woven stripes, including selvage
    x=uu*382; y=vv*346
    phase=np.where((x//13)%2,x,-x)
    warp=(np.floor(phase)+np.floor(y))%4<2
    thread=np.where(warp,-np.cos(2*np.pi*x),-np.cos(2*np.pi*y))
    z=np.minimum(uu,1-uu)
    s=np.minimum(vv,1-vv)
    cross=band(z,.078,.031)+band(z,.039,.003)+band(z,.117,.0023)+band(z,.126,.0014)+band(z,.053,.0014)
    gold=band(z,.078,.002)+band(z,.056,.0016)+band(z,.10,.0016)+band(z,.039,.001)+band(z,.018,.0018)+band(z,.114,.001)
    diamond=abs((vv*31)%1-.5)*2+abs(z-.078)/.016
    gold+=band(diamond,1,.086,.055)+(diamond<.18)*.9
    edge=band(s,.032,.008)+band(s,.052,.002)+band(s,.06,.0015)
    gold+=band(s,.032,.002)+band(s,.046,.001)
    cloth=mix([123,47,38],[50,36,33],np.clip(cross+edge,0,1))
    cloth=mix(cloth,[221,163,91],np.clip(gold,0,1)*(.78+.14*warp))
    worn=np.clip((.6*a+.4*b+.16*c+.35*fuzz-.75),0,1)
    cloth=mix(cloth,[182,130,86],worn*.46)
    # A hand-darned spot. Different crossing direction.
    r=((uu-.812)/.024)**2+((vv-.18)/.016)**2
    repair=(r+.16*c<1)
    thread=np.where(repair,np.sin((u+v*.12)*1800),thread)
    cloth=mix(cloth,[116,72,48],repair*.9)
    # blanket stitching near the edges
    stitch=np.clip(band(z,.011,.004)*band((v*112)%1,.5,.122,.06)+band(s,.011,.004)*band((u*143)%1,.5,.133,.05),0,1)
    cloth=mix(cloth,[231,171,98],stitch)
    gain=(1+.061*a+.041*b+.054*rng2+.046*c+.049*slub+.053*fuzz+.155*thread)
    save('wool',cloth*gain[...,None],.38*thread+.45*stitch+.055*fuzz+.086*slub+.18*c+.28*b,.835+.023*thread+.034*c+.028*rng2,.95+.024*thread+.022*rng2-.07*worn)
def tick():
    # 4 strips: dorsal horn, bone, joint cuticle, eye. UV run along the grain.
    q=noise(9,24); a=noise(63,24); b=noise(180,60); c=noise(510,410)
    s=noise(13,17);f=rng.standard_normal(v.shape,dtype='f')
    u2=u+.0018*q+.0006*a
    vein=np.clip(1-abs(noise(48,33)+.09*b)*7,0,1)
    pores=np.clip((c-1.42)*1.24,0,1)
    streak=noise(470,32)
    y=(v*4)%1
    ridge=np.cos(2*np.pi*(y*19+s*.6+a*.16))
    grain=np.cos(2*np.pi*u2*266)
    fleck=np.clip(.7*b+.55*c+q*.5+.5*a-1,0,1)
    worn=np.clip(.35+.4*q+.22*a+.32*b+.24*c,0,1)
    top=mix([62,25,19],[152,76,34],worn)
    top=mix(top,[213,156,76],fleck*.55)
    bone=mix([127,76,43],[232,208,158],np.clip(.6+.25*a+.18*s+.13*b+.1*streak,0,1))
    bone=mix(bone,[76,39,19],np.clip((abs(y-.5)-.327)*5+.18*a+.08*streak,0,1))
    cut=mix([21,14,18],[84,42,26],np.clip(.31+worn*.32+.19*ridge,0,1))
    eye=mix([9,12,16],[123,68,17],np.clip(.25+worn*.42+.13*grain+.3*s,0,1))
    base=np.select([(v<.25)[...,None],(v<.5)[...,None],(v<.75)[...,None]],[top,bone,cut],eye)
    gloss=np.select([v<.25,v<.5,v<.75],[.40,.56,.34],.145).astype('f')
    h=.56*a+.32*b+.118*c+.09*streak+.048*grain-.47*pores-.22*vein+.027*f
    gain=1+.069*streak+.025*grain+.042*c-.26*pores-.19*vein+.039*f
    save('tick',base*gain[...,None],np.where(v>.75,h*.032,h),np.clip(gloss+.062*a+.03*b+.035*c+.078*pores,.102,.88),.974-.18*pores-.095*vein)
for arg in sys.argv[1:]:
    rng=np.random.default_rng(20261218)
    {'wool':wool,'tick':tick}[arg]()
