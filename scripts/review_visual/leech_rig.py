"""Private R27. Skin the project's static MortarLeech and author an anchored 6 s study.
glTF right-handed axes throughout this module, +Y up, +Z towards the approach.
Pure NumPy, no downloads, no creature generator invoked.
"""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import struct
import json
import sys
import math
import numpy as np

PIN='796479daf1aa1851e56342843f786e3694f48df3945066c6a07068d003382880'
SOURCE='MortarLeech.glb'
OUTPUT='MortarLeech_R27.glb'
CLIP='A_MortarLeech_AnchoredStudy'
FPS=24
DURATION=6
TIMES=np.arange(DURATION*FPS+1,dtype='<f4')/FPS
TYPES={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}


def check(condition,label):
    if not condition:
        raise ValueError(label)


def load(path,pin=None):
    raw=Path(path).read_bytes()
    check(pin is None or sha256(raw).hexdigest()==pin,'source hash')
    magic,rev,length,n,k=struct.unpack_from('<4sIII4s',raw)
    check((magic,rev,length,k)==(b'glTF',2,len(raw),b'JSON'),'GLB2 header')
    doc=json.loads(raw[20:20+n])
    size,tag=struct.unpack_from('<I4s',raw,20+n)
    check(tag==b'BIN\0' and size+n+28==length,'BIN chunk')
    return doc,raw[n+28:]


def blob(pair,index):
    doc,data=pair
    view=doc['bufferViews'][index]
    check(not view.get('byteStride') and view['buffer']==0,'packed view')
    start=view.get('byteOffset',0)
    return data[start:start+view['byteLength']]


def arr(pair,index):
    a=pair[0]['accessors'][index]
    return np.frombuffer(blob(pair,a['bufferView']),dtype=TYPES[a['componentType']],
                         offset=a.get('byteOffset',0),count=a['count']*WIDTH[a['type']]).reshape(a['count'],-1)


def rotate(q):
    x,y,z,w=q/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])


def pieces(pair):
    doc,_=pair
    check(len(doc['nodes'])==60 and 'skins' not in doc and 'animations' not in doc,'static 60')
    for node in doc['nodes']:
        check(not set(node).intersection(('scale','matrix','children')),'rigid local transform')
        [p]=doc['meshes'][node['mesh']]['primitives']
        basis=rotate(np.asarray(node.get('rotation',[0,0,0,1]),dtype=float))
        attrs={k:arr(pair,j).copy() for k,j in p['attributes'].items()}
        attrs['POSITION'][:]=attrs['POSITION']@basis.T+node.get('translation',[0,0,0])
        for k in ('NORMAL','TANGENT'):
            attrs[k][:,:3]=attrs[k][:,:3]@basis.T
        yield node['name'],p['material'],attrs,arr(pair,p['indices']).ravel()


# Anchor and distributed joints through the curved centre of the soft column.
SPINE=[(0,0,0),(-.019,.31,-.025),(-.023,.515,-.047),(.003,.712,-.069),
       (.052,.918,-.062),(.092,1.121,-.023),(.091,1.33,.019),(.035,1.513,.054)]
NECK=len(SPINE)-1


def skeleton(pair):
    labels=['Root']+['Spine_%02d'%i for i in range(1,NECK)]+['Mantle']
    joints=list(SPINE)
    parents=list(range(-1,NECK))
    positions={n['name']:n['translation'] for n in pair[0]['nodes'] if 'translation' in n}
    for i in (1,2,3):
        labels.append('Hook_%02d'%i)
        joints.append(positions['Upper hook hinge '+str(i)])
        parents.append(NECK)
    labels.append('Filament')
    joints.append(positions['Filament socket'])
    parents.append(NECK)
    return labels,np.asarray(joints,float),parents


def skin(name,position):
    n=len(position)
    ji=np.zeros((n,4),dtype='<u2')
    wt=np.zeros((n,4),dtype='<f4')
    wt[:,0]=1
    if name.startswith(('Ground','Mineral','Adhesion')):
        return ji,wt
    if name.startswith(('Anchored','Tension')):
        # Overlapping linear bone bases. A finite anchored zone avoids a moving skirt.
        y=position[:,1]
        centers=np.array([.207,.414,.6135,.815,1.02,1.2255,1.4215,1.602])
        lo=(np.searchsorted(centers,y)-1).clip(0,NECK-1)
        v=((y-centers[lo])/(centers[lo+1]-centers[lo])).clip(0,1)
        ji[:,0],ji[:,1]=lo,lo+1
        wt[:,0],wt[:,1]=1-v,v
    elif name.startswith('Upper hook') and 'hinge' not in name:
        ji[:,0]=NECK+int(name[-1])
    elif name in ['Central rigid filament','Filament point','Filament vulnerability band']:
        ji[:,0]=NECK+4
    else:
        check(name.startswith(('Collar','Raised','Filament socket','Upper hook hinge','Feeding collar')),'attachment '+name)
        ji[:,0]=NECK
    ji[wt==0]=0
    return ji,wt


def pose(index,pivots,t):
    """Rotation-vector curves in degrees. Delayed whip and recoil toward the sensory crown."""
    def peak(center,width):
        x=min(1.,abs(t-center)/width)
        return (.5+.5*math.cos(math.pi*x))**1.25
    def cycle(delay):
        return math.sin(math.tau*(t-delay)/3.)-math.sin(-math.tau*delay/3.)
    approach=peak(1.0,.95)
    draw=peak(2.02,.76)
    hit=peak(2.675,.505)
    rebound=peak(3.43,.68)
    listen=peak(4.64,1.12)
    if 1<=index<=NECK:
        level=index/NECK
        lag=.22*level
        wave=peak(2.56+lag,.495)-.58*peak(1.88+lag,.76)-.27*peak(3.18+lag,.63)
        dx=(1.15+.45*level)*cycle(.31*level)+2.2*approach+wave*(4.2+1.9*level)+2.1*listen
        dy=.8*cycle(.22*level)+1.85*approach-2.2*draw+1.5*hit-2.8*listen
        dz=1.1*cycle(.45-.15*level)-2.15*approach+1.65*draw-1.6*hit+1.15*rebound+2.55*listen
        vector=np.array([dx,dy,dz])
    elif index<=NECK+3:
        radial=pivots[index]-[-.014,1.817,.046]
        axis=np.cross([0,1,0],radial)
        axis/=np.linalg.norm(axis)
        k=index-NECK
        open_angle=(5*cycle(.14*k)+10*approach+14*draw-13*peak(2.69+.043*k,.34)
                    +5*rebound+(8+k)*listen)
        vector=axis*open_angle
    else:
        vector=np.array([-2*cycle(.2)-4*approach+4*hit,0,1.5*cycle(.7)+4*listen])
    norm=np.linalg.norm(vector)
    if norm<1e-10:
        return [0,0,0,1]
    h=norm*math.pi/360
    return [*(vector/norm*math.sin(h)),math.cos(h)]


def asset(pair):
    src=pair[0]
    doc={k:deepcopy(src[k]) for k in ('materials','textures','samplers','images')}
    doc.update(asset={'version':'2.0','generator':'Eidolon / R27 private anchored study'},
               scene=0,scenes=[{'nodes':[0,1]}],bufferViews=[],accessors=[])
    data=bytearray()
    def view(payload,target=None):
        info=dict(buffer=0,byteOffset=len(data),byteLength=len(payload))
        if target:
            info['target']=target
        doc['bufferViews'].append(info)
        data.extend(payload)
        data.extend(bytes(-len(data)%4))
        return len(doc['bufferViews'])-1
    def acc(values,kind,component=5126,target=None,bounds=False):
        a=np.asarray(values,dtype=TYPES[component]).reshape(-1,WIDTH[kind])
        info=dict(bufferView=view(a.tobytes(),target),componentType=component,count=len(a),type=kind)
        if bounds:
            info.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        doc['accessors'].append(info)
        return len(doc['accessors'])-1
    for im in doc['images']:
        im['bufferView']=view(blob(pair,im['bufferView']))
    labels,pivots,parents=skeleton(pair)
    nodes=[dict(name='MortarLeech',mesh=0,skin=0)]
    for i,(label,p) in enumerate(zip(labels,parents)):
        bone=dict(name=label,translation=(pivots[i]-(pivots[p] if p>=0 else 0)).tolist())
        children=[j+1 for j,v in enumerate(parents) if v==i]
        if children:
            bone['children']=children
        nodes.append(bone)
    doc['nodes']=nodes
    inv=np.tile(np.eye(4),(len(pivots),1,1))
    inv[:,3,:3]=-pivots
    doc['skins']=[dict(name='MortarLeech_Rig',skeleton=1,joints=list(range(1,len(nodes))),
                       inverseBindMatrices=acc(inv,'MAT4'))]
    bins=[[] for _ in doc['materials']]
    for name,m,attrs,idx in pieces(pair):
        attrs['JOINTS_0'],attrs['WEIGHTS_0']=skin(name,attrs['POSITION'])
        bins[m].append((name,attrs,idx))
    primitives=[]
    for mat,group in enumerate(bins):
        records=[]
        ix=[]
        count=0
        for name,attrs,indices in group:
            number=len(attrs['POSITION'])
            records.append(dict(name=name,first=count,count=number,triangles=len(indices)//3))
            ix.append(indices.astype('i')+count)
            count+=number
        check(count<65535,'16-bit primitive')
        attr={}
        for semantic in group[0][1]:
            a=np.vstack([q[1][semantic] for q in group])
            attr[semantic]=acc(a,'VEC'+str(a.shape[1]),5123 if semantic=='JOINTS_0' else 5126,
                               34962,semantic=='POSITION')
        primitives.append(dict(material=mat,attributes=attr,indices=acc(np.concatenate(ix),'SCALAR',5123,34963),
                               extras={'source_parts':records}))
    doc['meshes']=[dict(name='MortarLeech_Skinned',primitives=primitives)]
    tac=acc(TIMES,'SCALAR',bounds=True)
    clip=dict(name=CLIP,channels=[],samplers=[])
    for j in range(1,len(pivots)):
        q=[pose(j,pivots,float(t)) for t in TIMES]
        clip['channels'].append(dict(sampler=j-1,target=dict(node=j+1,path='rotation')))
        clip['samplers'].append(dict(input=tac,output=acc(q,'VEC4'),interpolation='LINEAR'))
    doc['animations']=[clip]
    doc['buffers']=[dict(byteLength=len(data))]
    return doc,data


def save(path,doc,data):
    enc=json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    enc+=b' '*(-len(enc)%4)
    raw=struct.pack('<4sIII4s',b'glTF',2,28+len(enc)+len(data),len(enc),b'JSON')+enc
    raw+=struct.pack('<I4s',len(data),b'BIN\0')+data
    with path.open('xb') as f:
        f.write(raw)
    return sha256(raw).hexdigest()


def generate(src,out):
    check(not out.exists() and not any((p/'.git/HEAD').exists() or (p/'.git').is_file() for p in out.parents),'fresh file outside checkout')
    return save(out,*asset(load(src,PIN)))


if __name__=='__main__':
    source,dst=(Path(x).resolve() for x in sys.argv[1:])
    print(generate(source,dst))
