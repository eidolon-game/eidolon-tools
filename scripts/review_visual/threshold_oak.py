"""Optional oak microstructure derived from the verified R10 baseline. No UV remap."""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from threshold_assets import read, write, check, FILES, PINS

N=2048


def structure():
    # Periodic fibres follow U (longitudinal axis selected by the original box projection).
    rng=np.random.default_rng(10873)
    def noise(sy,sx):
        v=gaussian_filter(rng.standard_normal((N,N),dtype=np.float32),(sy,sx),mode='wrap')
        return v/v.std()
    y,x=np.indices((N,N),dtype='f')
    warp=4.5*noise(35,100)+.68*noise(6,23)
    def fibre(width,length):
        return map_coordinates(noise(width,length),[y+warp,x],order=1,mode='grid-wrap')
    lines=fibre(.92,29)
    pores=np.clip(-fibre(.63,5)-1.26,0,2.4)
    wear=np.clip(-lines-1.10,0,2.2)
    variation=fibre(.54,6)
    # Height in millimetres. Differentiate in texel units, with the V sign for OpenGL.
    height=.017*variation+.023*lines-.070*pores-.045*wear
    dx,dy=[(np.roll(height,-1,k)-np.roll(height,1,k))*(N/2000) for k in (1,0)]
    return .040*lines+.034*variation-.138*pores-.072*wear,dx,dy


def finish(d,parts,grain):
    tone,dx,dy=grain
    result={}
    for image in d['images']:
        if not image['name'].startswith('T_OakWorn_'):
            continue
        key=image['name'].split('_')[-1]
        idx=image['bufferView']
        src=Image.open(BytesIO(parts[idx])).convert('RGB')
        check(src.size==(512,512),'unexpected source')
        col=np.asarray(src.resize((N,N),Image.Resampling.BICUBIC),dtype='f')/255
        if key=='N':
            n=col*2-1
            n[:,:,0]-=dx
            n[:,:,1]+=dy
            n/=np.linalg.norm(n,axis=2,keepdims=True)
            out=.5+.5*n
        elif key=='BC':
            out=col*(1+tone[:,:,None])
        else:
            check(key=='ORM','unknown map')
            out=col.copy()
            out[:,:,1]-=.37*tone
            out[:,:,0]+=np.minimum(tone,0)*.22
            check(np.array_equal(out[:,:,2],col[:,:,2]),'metalness changed')
        quant=np.clip(np.rint(out*255),0,255).astype('uint8')
        dest=BytesIO()
        Image.fromarray(quant).save(dest,format='PNG',compress_level=4)
        parts[idx]=dest.getvalue()
        image['mimeType']='image/png'
        result[key]=dict(bytes=len(parts[idx]),sha256=sha256(parts[idx]).hexdigest())
    check(set(result)=={'BC','ORM','N'},'oak maps')
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('base',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    out=args.out.resolve()
    check(not out.exists() and not any(p.resolve() in out.parents for p in (args.source,args.base))
          and not any((p/'.git').is_file() or (p/'.git/HEAD').exists() for p in out.parents),'new external output required')
    grain=structure()
    out.mkdir(parents=True)
    records={}
    for k in ('Frame','Leaf'):
        src,ch=read(args.source/FILES[k],PINS[k])
        d,parts=read(args.base/FILES[k],json.loads((args.base/'assets.json').read_text())[k]['sha256'])
        check([parts[i['bufferView']] for i in d['images']]==[ch[i['bufferView']] for i in src['images']], 'source maps')
        records[k]=finish(d,parts,grain)
        write(out/FILES[k],d,parts)
    check(records['Frame']==records['Leaf'],'mismatched grain')
    (out/'oak.json').write_text(json.dumps(records,indent=2,sort_keys=True)+'\n')
