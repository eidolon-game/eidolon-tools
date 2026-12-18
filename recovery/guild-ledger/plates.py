"""Lay out original camera renders, unretouched, as two SVG review plates."""
from pathlib import Path
from html import escape
def begin(height,subtitle):
    global items
    items=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1760" height="%d">'%height,'<rect width="100%" height="100%" fill="#161a1d"/>']
    label(52,58,'E I D O L O N    /    P R I M A   D I S C E S A                              S – 0 5      •      G I L D A',21,'#dfbb78')
    label(52,123,subtitle,48,'#fff5e5','DejaVu Serif')
def label(x,y,txt,size=23,fill='#d9d8d1',font='DejaVu Sans'):
    items.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}">{escape(txt)}</text>')
def panel(x,y,w,h,img):
    assert Path('renders/'+img+'.png').exists()
    items.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="renders/{img}.png"/>')
def save(name):
    Path(name+'.svg').write_text('\n'.join(items+['</svg>'])+'\n')
begin(1990,'Il registro aperto')
label(52,182,'A    /    Lotto 12   ·   1.004 triangoli')
label(892,182,'B    /    Ricostruzione S05   ·   15.680 triangoli',23,'#f2ce8a')
for i,row in enumerate(['folio-day','macro-day','corner-rake']):
    for j,k in enumerate('AB'):panel(52+840*j,204+563*i,816,544,row+'-'+k)
label(52,1945,'GLB riletti in Blender 4.3.2    /    Camera e luce fisse per coppia    /    Ultima fila in luce radente    /    Prova offline',22)
save('Confronto')
begin(1763,'Dove appoggia il registro')
for i,(frame,txt) in enumerate([('support-day-high','01    /    Quota del ramo di unione'),('support-day-seat','02    /    Solo discesa, urto col sigillo'),('fit-day-safe','03    /    Spostamento e appoggio')]):
    label(52+i*560,189,txt,22,'#f2ce8a')
    panel(52+560*i,215,534,356,frame)
label(52,622,'Ipotesi di scala e assi nel banco di prova. Le tre immagini usano la stessa camera, la stessa luce e il modello B.',22)
label(52,724,'Distanza di gioco   /   B e LOD1',40,'#fff5e5','DejaVu Serif')
for i,k in enumerate(['B','L']):
    label(52+840*i,776,['B    /    15.680 triangoli','LOD1    /    1.960 triangoli'][i],23,'#f2ce8a')
    for j,mode in enumerate(['day','rake']):panel(52+840*i,798+477*j,816,459,'play-'+mode+'-'+k)
save('Appoggio')
