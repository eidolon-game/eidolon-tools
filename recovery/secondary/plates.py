"""Lay out unaltered side-by-side export renders as an SVG comparison plate."""
from pathlib import Path
import subprocess
for a,title,caption,cmp in [('wool','Coperta delle reclute','Lana, orlo cucito e risvolto · 92 punti in sede','Stesso letto, cambia soltanto la coperta'),('tick','Zecca d’ossario','Otto arti e 29 ossa · 132 appoggi misurati','A è statica. B è al primo fotogramma della clip')]:
    if not Path(a,'renders').exists():continue
    parts=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2020" height="2094"><rect width="100%" height="100%" fill="#161d21"/>']
    def text(x,y,st,size,fill='#f9f4e9',bold=False):
        parts.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="DejaVu Sans" font-size="{size}" font-weight="{700 if bold else 400}">{st}</text>')
    accent='#e7b974'
    text(40,56,'EIDOLON    /    PRIMA DISCESA       +       S06     •     REVISIONE PRIVATA',24,accent,True)
    text(40,135,title,66,bold=True);text(1020,98,caption,32)
    text(1020,142,cmp,26,'#b3c2c4')
    for x,label in [(40,'A    /    CONTROLLO EIDOLON'),(1020,'B    /    NUOVO GLB REIMPORTATO')]:
        text(x,211,label,23,accent,True)
    for i,(tag,label) in enumerate([('whole-day','01   /   Insieme    ·    luce diffusa'),('detail-rake','02   /   Dettaglio    ·    luce radente'),('play-day','03   /   Camera di gioco simulata    ·    luce diffusa    ·    90° orizzontali')]):
        y=234+i*601
        for j,k in enumerate(['A','B']):
            path=f'renders/{tag}-{k}.png';assert (Path(a)/path).is_file()
            parts.append(f'<image x="{40+j*980}" y="{y}" width="960" height="540" xlink:href="{path}"/>')
        text(40,y+578,label,24,'#cbd7d6')
    text(40,2070,'Blender 4.3.2   /   Cycles CPU   /   20 campioni   /   camera, esposizione e luci identiche per coppia',23)
    text(1590,2070,'Unreal 5.6 non eseguito',24,accent,True)
    path=Path(a,'Confronto.svg');path.write_text(''.join(parts+['</svg>'])+'\n')
    subprocess.run(['inkscape','Confronto.svg','--export-filename=Confronto.png'],cwd=a,check=True)
