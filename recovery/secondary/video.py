"""Encode the two camera passes in sync. Single-frame spatial filter only, no interpolation."""
import subprocess,sys
from pathlib import Path
work=Path(sys.argv[1])
preview='preview' in sys.argv
base=['ffmpeg','-nostdin','-v','error','-y','-filter_complex_threads','2']
for name in ['close','game']:
    frames=sorted((work/name).glob('*.png'))
    if preview:base+=['-i',str(frames[0])]
    else:
        assert len(frames)==360
        base+=['-framerate','24','-i',str(work/name/'%04d.png')]
font='/usr/share/fonts/truetype/dejavu/DejaVuSans'
def title(x,y,t,size,color='f5efe5',bold=False,show=None):
    f=font+('-Bold' if bold else '')+'.ttf'
    c=f"drawtext=fontfile={f}:text='{t}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}"
    if show:c+=f":enable='between(n,{show[0]},{show[1]})'"
    return c
gold='efbf7b'
filters=["[0:v]format=yuv444p,median=radius=1:planes=7,bilateral=sigmaS=1.25:sigmaR=.22:planes=7[a]","[1:v]format=yuv444p,median=radius=1:planes=7,bilateral=sigmaS=1.25:sigmaR=.22:planes=7[b]"]
notes=['[a][b]hstack=inputs=2,pad=1280:560:0:102:0x161d21',
       title(24,18,'ZECCA D’OSSARIO    /    S06',23,gold,True),
       title(760,20,'BLENDER     •     GLB REIMPORTATO     /     24 FPS',17,'d2dfdb',True),
       title(24,66,'01    Articolazioni e appoggi',20),
       title(662,66,'02    Camera di gioco simulata   /   90°',20),
       'drawbox=x=639:y=102:w=2:h=360:c=0x161d21:t=fill',
       title(24,514,'Piano a quadri di 25 cm     •     Da luce diffusa a radente     •     Nessun test in Unreal',17,'d2dfdb'),
       title(1090,514,'Prima Discesa',18,gold,True)]
for start,end,name in [(0,48,'Riposo'),(48,82,'Partenza'),(82,190,'Camminata'),(190,295,'Svolta'),(295,322,'Frenata'),(322,360,'Arresto')]:
    x=24+round(1232*start/360);w=round(1232*(end-start)/360)-5
    notes.extend([f'drawbox=x={x}:y=463:w={w}:h=4:c=0x45545a:t=fill',f"drawbox=x={x}:y=463:w={w}:h=4:c=0x{gold}:t=fill:enable='between(n,{start},{end-1})'",title(x,477,name,16,'e0e5df')])
filters.append(','.join(notes)+'[final]')
args=base+['-filter_complex',';'.join(filters),'-map','[final]','-an']
if preview:args+=['-frames:v','1',str(work/'video-preview.png')]
else:args+=['-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','tick/Movimento.mp4']
subprocess.run(args,check=True)
