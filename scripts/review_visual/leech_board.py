"""Rebuild the comparison SVG using the four source and four candidate Cycles frames."""
from pathlib import Path
import json
import sys
from leech_rig import check


def board(root):
    data=json.loads((root/'proof/visibility.json').read_text())['frames']
    report=json.loads((root/'proof/readback.json').read_text())['summary']
    lines=['''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1760" height="2736" viewBox="0 0 1760 2736">
<rect width="1760" height="2736" fill="#141d21"/>
<style>
text{font-family:"DejaVu Sans",sans-serif;font-size:23px;fill:#d7e1df}
.title{font-size:52px;font-weight:bold;fill:#faf5eb}
.eyebrow{font-size:19px;font-weight:bold;letter-spacing:4px;fill:#d6ae77}
.section{font-size:30px;font-weight:bold;fill:#fbf4e7}
.green{fill:#8cddc3}
.dim{fill:#b8cacf;font-size:22px}
.a{fill:#9eead2}
.b{fill:#e2af6c}
.c{fill:#ef8c94}
</style>
<text x="54" y="55" class="eyebrow">EIDOLON    /    R27      •      CRIPTE     /     STUDIO DI MOVIMENTO</text>
<text x="50" y="122" class="title">MortarLeech    ·    La base resta ferma, la colonna si flette</text>
<text x="54" y="168">GLB reimportati in Blender 4.3.2   •   Stessa camera e stessa esposizione per ciascuna coppia   •   Fotogramma 65</text>
<path d="M54 199 H1706" stroke="#516069" stroke-width="2"/>
<text x="54" y="252" class="section">A    /    Modello statico del progetto</text>
<text x="892" y="252" class="section green">B    /    Posa della clip con 12 ossa</text>''']
    captions=[('game-soft','01   /   Camera simulata a 90°   •   Luce diffusa. Seguire la base, le cinque coste e la fascia rossa del filamento.'),
              ('game-raking','02   /   Stessa vista in radente   •   L’ombra segue la flessione. Le appendici di appoggio restano in sede.'),
              ('crown-soft','03   /   Dettaglio a 35 mm   •   Tessuto del collare, uncini e filamento nella posa di massima esposizione dalla camera.'),
              ('crown-raking','04   /   Dettaglio in radente   •   Le superfici conservano le nove immagini e i sei materiali del riferimento.')]
    for j,(key,label) in enumerate(captions):
        y=321+528*j
        lines.append(f'<text x="54" y="{y-17}">{label}</text>')
        for k,x in zip('AB',[54,892]):
            path=f'stills/{k}/{key}.png'
            check((root/path).is_file(),'source PNG')
            lines.append(f'<image x="{x}" y="{y}" width="814" height="457.875" xlink:href="{path}"/>')
    lines.append('''<path d="M54 2395 H1706" stroke="#516069" stroke-width="2"/>
<text x="54" y="2440" class="section">Fascia del filamento   ·   quota visibile rispetto alla fascia isolata, da 0 a 6 s</text>
<rect x="142" y="2466" width="1560" height="128" fill="#0c1419"/>
<text x="54" y="2483" class="dim">100%</text>
<text x="83" y="2593" class="dim">0%</text>
<path d="M142 2530 H1702" stroke="#456067" stroke-dasharray="4 6"/>
<rect x="792" y="2466" width="108.33" height="128" fill="#bcccdc" fill-opacity="0.13"/>''')
    for key,col in [('game','#9eead2'),('other','#e2af6c'),('control','#ef8c94')]:
        pts=' '.join('%.2f,%.2f'%(142+1560*i/144,2594-128*data[str(i)][key]['fraction']) for i in range(145))
        lines.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="3.2"/>')
    zero=sum(q['control']['pixels']==0 for q in data.values())
    lines.extend(['<text class="a" x="143" y="2634">Camera simulata</text>',
                  '<text class="b" x="407" y="2634">Obliqua opposta</text>',
                  f'<text class="c" x="666" y="2634">Frontale   •   Occlusione totale in {zero} pose su 145</text>',
                  '<text x="1400" y="2634" class="dim">Finestra 60–70</text>',
                  f'<text x="54" y="2699" class="dim">Raggi a 1.920 × 1.080   •   {report["anchor_vertices"]:,} vertici fissi   •   La visibilità geometrica richiede conferma artistica. Unreal e prestazioni da provare.</text>'.replace(',','.'),
                  '</svg>'])
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    root,path=(Path(p).resolve() for p in sys.argv[1:])
    check(not path.exists() and not any((d/'.git/HEAD').exists() or (d/'.git').is_file() for d in path.parents),'fresh file')
    with path.open('x') as out:
        out.write(board(root))
