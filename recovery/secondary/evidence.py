"""Private reference checks and negative cases. No dependency on a donor build."""
import json,struct,sys,tempfile
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation
from check import sha,decode,inspect
work=Path(sys.argv[1])
def ref(path):
    raw=path.read_bytes()
    m,view,ac=decode(raw)
    xyz=[]
    for node in m['nodes']:
        assert 'children' not in node and 'matrix' not in node
        for p in m['meshes'][node['mesh']]['primitives']:
            a=m['accessors'][p['attributes']['POSITION']]
            data=view(a['bufferView']);assert 'byteStride' not in m['bufferViews'][a['bufferView']]
            x=np.frombuffer(data,dtype='<f4',count=3*a['count'],offset=a.get('byteOffset',0)).reshape(-1,3)
            rot=Rotation.from_quat(node.get('rotation',[0,0,0,1]))
            xyz.extend(rot.apply(x*node.get('scale',1))+node.get('translation',0))
    return dict(sha256=sha(raw),z_min=float(np.min(xyz,axis=0)[1]),dimensions_cm=(100*np.ptp(xyz,axis=0)[[0,2,1]]).tolist(),animations=len(m.get('animations',[])),skins=len(m.get('skins',[])))
def seated(fit):
    for k in ['B','LOD1']:
        d=fit[k];h=d['hits']
        assert all(h[m]['count']==0 for m in ['M_OakWorn','M_Linen','M_StrawTicking'])
        assert not h['shell_crossings'] and d['vertical_contact_bracket_mm'][1]<.01 and d['within_3mm']>=100
    assert fit['B']['hits']['seated_loops']==92
tests=[]
def reject(f,name):
    try:f()
    except AssertionError:tests.append(name)
    else:raise ValueError(name)
if Path('wool').is_dir():
    assert sha((work/'input/SM_Guild_RecruitBed.glb').read_bytes())=='c92e0cd8f56f6e9a38337ddb5d0df664d1eabe9ceab7a5bfa0a530b2dc953fd4'
    fit=json.loads(Path('wool/proof/fit.json').read_text())
    seated(fit)
    for name,key,value in [('loop','seated_loops',91),('self','shell_crossings',1),('wood','M_OakWorn',{'count':1})]:
        x=json.loads(json.dumps(fit));x['B']['hits'][key]=value
        reject(lambda:seated(x),name)
    x=json.loads(json.dumps(fit));x['B']['vertical_contact_bracket_mm']=[5.,6.]
    reject(lambda:seated(x),'floating')
    Path('wool/proof/negative.json').write_text(json.dumps(dict(rejected=tests),indent=2)+'\n')
    print('wool',len(tests),'negative tests passed')
    tests=[]
if Path('tick').is_dir():
    base=ref(work/'input/OssuaryTick.glb')
    assert base['sha256']=='e8deb802bebcf924335231f8c27f78f864c766d4d6450777e398789eab3d3055'
    assert abs(base['z_min']-json.loads(Path('tick/proof/A.json').read_text())['z_min'])<1e-6
    Path('tick/proof/A-raw.json').write_text(json.dumps(base,indent=2)+'\n')
    p=Path('tick/export/SK_OssuaryTick_S06_LOD1.glb')
    raw=p.read_bytes()
    m,_,_=decode(raw)
    with tempfile.TemporaryDirectory(dir=work) as d:
        dest=Path(d)/p.name
        for f in p.parent.glob('*.png'):(Path(d)/f.name).write_bytes(f.read_bytes())
        for key,k,b in [('NORMAL',0,7.),('TANGENT',3,0.),('POSITION',0,float('nan')),('TEXCOORD_0',0,1.1),('WEIGHTS_0',0,2.),('JOINTS_0',0,100)]:
            a=m['accessors'][m['meshes'][0]['primitives'][0]['attributes'][key]]
            offset=m['bufferViews'][a['bufferView']]['byteOffset']+28+struct.unpack_from('<I',raw,12)[0]
            temp=bytearray(raw)
            struct.pack_into('<H' if key=='JOINTS_0' else '<f',temp,offset+k*4,b)
            dest.write_bytes(temp)
            reject(lambda:inspect(dest),key)
        dest.write_bytes(raw)
        (Path(d)/'T_S06_N.png').write_bytes(b'wrong')
        reject(lambda:inspect(dest),'map')
    Path('tick/proof/negative.json').write_text(json.dumps(dict(rejected=tests),indent=2)+'\n')
    print('tick',len(tests),'negative tests passed')
    tests=[]
