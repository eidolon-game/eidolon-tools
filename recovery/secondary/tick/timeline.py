"""Generate a contact sheet from measurements made on the actual reimport."""
from pathlib import Path
import numpy as np,sys,json,subprocess
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from silhouette_math import project
work=Path(sys.argv[1])
x=np.load(work/'read.npz');p=x['tip']-x['q'][:,0:1]
views={'game':json.loads(Path('tick/renders/shots.json').read_text())['views']['play'],'close':[[1.34,-1.04,.654],[0,0,.145],38]}
clearance={}
for k,v in views.items():
    xy=project(p.reshape(-1,3),*v)/3
    d=np.minimum(xy,[640,360]-xy)
    assert d.min()>10
    clearance[k]=dict(edge_min_px=d.min(),tip_min_xy=xy.min(axis=0).tolist(),tip_max_xy=xy.max(axis=0).tolist())
Path('tick/proof/frame.json').write_text(json.dumps(clearance,indent=2)+'\n')
print(clearance)
s=np.genfromtxt('tick/proof/samples.csv',delimiter=',',names=True)
tip=x['tip'][:,:,:]
title='#1e2b30';paper='#f7f4ed';accent='#ab4a2d';teal='#1e6c6b';sub='#415b63'
art=['<svg xmlns="http://www.w3.org/2000/svg" width="1720" height="1110">']
def rect(x,y,w,h,fill):art.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')
def text(x,y,st,size,fill=title,bold=False):art.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="DejaVu Sans" font-size="{size}" font-weight="{700 if bold else 400}">{st}</text>')
def line(x,y,end,color,w):
    art.append(f'<polyline points="{" ".join("%.1f,%.1f"%(x+dx,y+dy) for dx,dy in end)}" fill="none" stroke="{color}" stroke-width="{w}"/>')
rect(0,0,1720,1110,paper);rect(0,0,1720,167,title)
text(48,51,'PRIMA DISCESA     /     S06     •     PROVA DI LOCOMOZIONE',21,'#efbf7b',True)
text(45,128,'Zecca d’ossario',54,paper,True)
text(815,76,'15 s     /     721 pose     /     48 campioni al secondo',27,paper,True)
text(815,124,'GLB reimportato in Blender 4.3.2   ·   piano orizzontale',24,paper)
text(48,221,'Contatto degli uncini',29,title,True)
text(696,221,'Suolo entro 0,5 mm',22,teal,True);rect(659,202,25,20,teal)
rect(1004,202,25,20,'#dcdedb');text(1040,221,'Arto sollevato',22,sub)
for j in range(8):
    y=257+j*32+(12 if j>3 else 0)
    text(55,y+20,('S' if j<4 else 'D')+str(1+j%4),22)
    rect(132,y,1536,23,'#dcdedb')
    stance=tip[:-1,j,2]*1e3<=.5
    for l,r in np.where(np.diff(np.r_[False,stance,False].astype(int)))[0].reshape(-1,2):
        rect(132+l*1536/720,y,(r-l)*1536/720,23,teal)
for i in range(16):
    x0=132+1536*i/15
    rect(x0,248,1,282,'#9bafa9')
    text(x0-8,561,str(i),19)
text(54,561,'s',19,sub)
for t,label in [(0,'Riposo'),(2,'Partenza'),(3.4,'Cammino'),(7.9,'Svolta'),(12.3,'Frenata'),(13.45,'Arresto')]:
    text(132+t*1536/15,605,label,20,accent,True)
text(48,678,'Spostamento laterale dello scudo',27,title,True)
text(896,678,'Escursione rispetto alla radice, in millimetri',22,sub)
for q in [-8,0,8]:
    text(48,768-7*q,str(q),19);rect(132,762-7*q,1536,1,'#b3c0be')
line(132,762,zip(s['seconds']*1536/15,-s['sway_mm']*7),accent,3)
rect(0,865,1720,245,title)
for i,(label,metric) in enumerate([('Deriva massima','0,30 mm'),('Appoggi simultanei','4 – 8'),('Angolo della zampa','61,8 – 121,0°'),('Margine dello scudo','125 mm')]):
    x0=48+i*420;text(x0,920,label,21,'#efbf7b',True);text(x0,975,metric,42,paper,True)
text(48,1036,'Il margine misura la distanza della proiezione dello scudo dal bordo del poligono di appoggio.',21,paper)
text(48,1073,'Le 132 fasi di posa previste guidano il calcolo della deriva. La dinamica del peso e il contatto in Unreal restano da verificare.',20,paper)
Path('tick/Appoggi.svg').write_text(''.join(art+['</svg>'])+'\n')
subprocess.run(['inkscape','Appoggi.svg','--export-filename=Appoggi.png'],cwd='tick',check=True)
