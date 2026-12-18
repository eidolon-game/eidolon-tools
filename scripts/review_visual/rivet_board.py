"""Generate a relative SVG board with unexaggerated sections from the actual GLBs."""
from pathlib import Path
import sys
import numpy as np
from strap_gate import survey
from rivet_gate import scan
import threshold_assets as gl


def cut(tris):
    # Avoid an exact cut through the pole of a triangle fan.
    plane=219.99
    links={}
    for face in tris:
        pts=[]
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if (a[0]<plane)!=(b[0]<plane):
                p=a+(plane-a[0])/(b[0]-a[0])*(b-a)
                pts.append(tuple(np.round([p[2]-1900,p[1]+101.5],7)))
        if pts:
            a,b=pts
            links.setdefault(a,[]).append(b)
            links.setdefault(b,[]).append(a)
    gl.check(all(len(v)==2 for v in links.values()),'section connectivity')
    result=[min(links)]
    while len(result)<len(links):
        prev=result[-2] if len(result)>1 else None
        result.append(next(x for x in links[result[-1]] if x!=prev))
    gl.check(len(set(result))==len(links) and result[0] in links[result[-1]],'single section')
    return np.array(result)


def sections(folder):
    _,v,_,_=scan(folder/'models'/gl.FILES['Leaf'])
    pts=1000*(v[:,:,[0,2,1]]*[1,-1,1]+gl.AXIS)
    head=np.all((abs(pts[:,:,0]-220)<8)&(abs(pts[:,:,2]-1900)<8)&(pts[:,:,1]<-96.),axis=1)
    return cut(pts[survey(v)[1]]),cut(pts[head])


def board(root,out):
    lines=['''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2070" height="2540" viewBox="0 0 2070 2540">
<style>
text{font-family:"DejaVu Sans",sans-serif; fill:#f9f4ed}
.k{font-size:21px;fill:#d7b783;letter-spacing:3px;font-weight:bold}
.head{font-size:50px;letter-spacing:-1px;font-weight:bold}
.note{font-size:26px;fill:#c4cbd0}
.sub{font-size:24px;fill:#d3d9dc}
.label{font-size:30px;font-weight:bold}
.green{fill:#8fd9bf}
</style>
<rect width="2070" height="2540" fill="#141c21"/>
<text x="54" y="52" class="k">EIDOLON   /   R22     •     PRIMA DISCESA     /     CASA VEYR</text>
<text x="52" y="123" class="head">Il chiodo sulla punta della bandella</text>
<text x="54" y="175" class="note">Blender 4.3.2   •   GLB reimportati   •   Stesse mappe PBR, luci e camere   •   Dieci teste per anta</text>
<path d="M54 209 H2016" stroke="#516068" stroke-width="2"/>
<text x="54" y="267" class="label">A    /    R21 originale</text>
<text x="716" y="267" class="label green">B    /    R22 ravvicinato</text>
<text x="1378" y="267" class="label">C    /    R22 leggero</text>''']
    for j,(mode,caption) in enumerate([
        ('diffuse-detail','01   /   Luce diffusa     •     Ultima testa della bandella superiore a 44 mm, anta chiusa.'),
        ('raking-detail','02   /   Luce radente     •     Riflesso sulla calotta e raccordo con il ferro sottostante.'),
        ('section','03   /   Sezione dal GLB a X = 219,99 mm     •     Assi alla stessa scala. In oro la testa, in azzurro la bandella.'),
        ('diffuse-orbit','04   /   Luce diffusa     •     Vista simulata a 90°, anta aperta di 19,82°.'),
        ('raking-orbit','05   /   Luce radente     •     Le dieci teste coprono insieme circa lo 0,03% del fotogramma.')]):
        y=333+j*427
        lines.append(f'<text x="54" y="{y-18}" class="sub">{caption}</text>')
        for i,x in enumerate([54,716,1378]):
            if mode!='section':
                lines.append(f'<image x="{x}" y="{y}" width="638" height="358.875" xlink:href="renders/{"ABC"[i]}-{mode}.png"/>')
                continue
            lines.append(f'<rect x="{x}" y="{y}" width="638" height="359" fill="#0b1014"/>')
            for pts,color in zip(sections(root/["input","close","light"][i]),["#80b1c8","#dbb483"]):
                coords=' '.join(f'{x+319+26*a:.4f},{y+9+26*b:.4f}' for a,b in pts)
                lines.append(f'<polygon points="{coords}" fill="{color}"/>')
            label='10 appoggi su 10' if i else '0 appoggi su 10'
            lines.append(f'<text x="{x+32}" y="{y+327}" class="sub">{label}</text><path d="M{x+441} {y+322}h130" stroke="#fefefe" stroke-width="4"/><text x="{x+475}" y="{y+304}" class="sub">5 mm</text>')
    lines.append('''<path d="M54 2426 H2016" stroke="#516068" stroke-width="2"/>
<text class="note" x="54" y="2469">A   4.496 triangoli    •    B   6.616 triangoli    •    C   4.696 triangoli    •    Tre materiali per anta</text>
<text class="sub" x="54" y="2513">Derivati privati. Verifiche in Unreal, cambio di LOD, prestazioni e impiego nella scena effettiva ancora da eseguire.</text></svg>''')
    gl.check(not out.exists(),'use a new SVG')
    out.write_text('\n'.join(lines))


if __name__=='__main__':
    board(*(Path(p).resolve() for p in sys.argv[1:]))
