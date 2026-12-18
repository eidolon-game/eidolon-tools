"""Private R24. Three PNGs may change, all other GLB data must match pinned R23."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
from oak_budget import integrate
from oak_budget_probe import R23
from oak_front import LABEL,PREFIX,SUFFIXES
from oak_front_gate import scan,read_maps,repeat,seams
from threshold_assets import FILES,check

TARGET=(1024,2048)


def compare_streams(a,x,b,y):
    # gl.write packs consecutive views. Offsets and byte counts can vary with PNG size.
    mutable={i['bufferView'] for i in a['images'] if i['name'] in [PREFIX+s for s in SUFFIXES]}
    check(len(mutable)==3,'target views')
    def schema(doc,chunks):
        raw=deepcopy(doc)
        off=0
        for i,(view,data) in enumerate(zip(raw['bufferViews'],chunks,strict=True)):
            check(view.pop('byteOffset',0)==off and view.pop('byteLength')==len(data),'view range')
            off+=(len(data)+3)//4*4
        check(raw['buffers'][0].pop('byteLength')==off,'total')
        return raw
    check(schema(a,x)==schema(b,y),'GLB contract')
    for i,(left,right) in enumerate(zip(x,y,strict=True)):
        check((left!=right)==(i in mutable),'non-target or missing change')
    return sorted(mutable)


def mip_bytes(width,height):
    # Three independent block-compressed textures at 16 bytes per 4x4 block.
    total=0
    while True:
        total+=3*16*((width+3)//4)*((height+3)//4)
        if max(width,height)==1:
            return total
        width,height=max(1,width//2),max(1,height//2)


def audit(base,out):
    old=base/'models'/FILES['Leaf']
    new=out/'models'/FILES['Leaf']
    a,x,parts,sa=scan(old,R23)
    b,y,other,sb=scan(new)
    changed=compare_streams(a,x,b,y)
    check(sa==sb and all(np.array_equal(v,other[k]) for k,v in parts.items()),'triangle drift')
    images=read_maps(a,x,base),read_maps(b,y,out,TARGET)
    for role in SUFFIXES:
        f=Path('textures')/(PREFIX+role+'.png')
        with Image.open(base/f) as hi,Image.open(out/f) as lo:
            check(np.array_equal(integrate(role,np.asarray(hi)),np.asarray(lo)),'integral '+role)
    with Image.open(base/'textures'/'T_OakWorn_BC.jpg') as im:
        side=np.asarray(im)
    report=dict(changed_views=changed,retained_r7=sa)
    front=parts[LABEL]
    for tag,image,path,ratio in zip('AB',images,[old,new],[2,4]):
        sample=repeat(front,image,max_ratio=ratio)
        sample.update(seams=seams(front,parts['M_OakWorn'],image,side),bytes=path.stat().st_size,
                      sha256=sha256(path.read_bytes()).hexdigest(),size_wh=image.shape[1::-1],
                      assumed_block_bytes_all_mips=mip_bytes(*image.shape[1::-1]))
        check(max(abs(v['correlation']) for v in sample['boards'])<.30,'metre repeat')
        check(sample['min_chart_gap']>=28,'cross-board padding')
        report[tag]=sample
    check(report['B']['bytes']<report['A']['bytes']*.30,'file budget')
    return report


if __name__=='__main__':
    print(json.dumps(audit(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
