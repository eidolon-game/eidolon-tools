"""Conservative pixel masks from evaluated mesh samples at the simulated game viewpoint."""
from pathlib import Path
import numpy as np,sys,json
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt
from check import decode
work=Path(sys.argv[1])
from silhouette_math import project
def compare(asset,rows):
    shots=json.loads(Path(asset+'/renders/shots.json').read_text())
    out=[]
    for f,root,geo in rows:
        polys=[]
        for x,t in geo:
            pts=project(x-root,*shots['views']['play'])
            assert np.all(pts>=0) and np.all(pts<[1920,1080])
            mask=Image.new('1',(1920,1080))
            draw=ImageDraw.Draw(mask)
            for poly in pts[t].reshape(-1,6).tolist():draw.polygon(poly,fill=1)
            polys.append(np.array(mask))
        a,b=polys
        maximum=max(distance_transform_edt(~b)[a].max(),distance_transform_edt(~a)[b].max())
        out.append(dict(frame=f,full_px=int(a.sum()),lod1_px=int(b.sum()),iou=float((a&b).sum()/(a|b).sum()),maximum_gap_px=maximum))
    Path(asset,'proof','lod.json').write_text(json.dumps(out,indent=2)+'\n')
    print(asset,min(x['iou'] for x in out),max(x['maximum_gap_px'] for x in out))
if Path('wool').is_dir():
    geo=[]
    for p in sorted(Path('wool/export').glob('*.glb')):
        m,_,a=decode(p.read_bytes());pr=m['meshes'][0]['primitives'][0]
        x=a(pr['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
        geo.append((x,a(pr['indices']).reshape(-1,3)))
    compare('wool',[(0,np.zeros(3),geo)])
if Path('tick').is_dir():
    z=[np.load(work/('read'+s+'.npz')) for s in ('','_LOD1')]
    compare('tick',[(f,z[0]['q'][2*f,0],[(a['snap'][i],a['tri']) for a in z]) for i,f in enumerate([0,56,110,216,269,346,360])])
