"""Private R10 replacements limited to the iron in Tools ca91bf3's two GLBs."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import struct
import numpy as np

PINS = {
 'Frame':'a813fe762ddf983c67fa9a9ace8c95e2f5ae61acf8e2c2bf215a8add87c0e84d',
 'Leaf':'fb8895d50810c556e68d852604139b5f466c7762ebf4add5b4ba682c1a754bb7',
 'Coals':'372059b69f2c516243a5ba00fe9767c3d408346ae792a2150e2eaaa15dd9e0c4'}
FILES = dict(Frame='SM_Veyr_HouseDoor_Frame.glb', Leaf='SM_Veyr_HouseDoor_Leaf.glb',
             Coals='SM_Abyss001_CheckpointBrazier.glb')
AXIS = (-.640, -.128, 0)
LEVELS = (.40,1.90)


def check(test, why):
    if not test:
        raise ValueError(why)


def read(path, pin=None):
    raw = path.read_bytes()
    check(not pin or sha256(raw).hexdigest()==pin, 'input drift '+path.name)
    magic, ver, length, n, typ = struct.unpack_from('<4sIII4s', raw)
    check((magic,ver,length,typ)==(b'glTF',2,len(raw),b'JSON'), 'not GLB2')
    d = json.loads(raw[20:20+n])
    binpart = raw[n+28:]
    check(len(binpart)==d['buffers'][0]['byteLength'], 'buffer')
    chunks = [binpart[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']] for v in d['bufferViews']]
    return d, chunks


def write(path,d,chunks):
    data = bytearray()
    for v, chunk in zip(d['bufferViews'], chunks, strict=True):
        v.update(byteOffset=len(data),byteLength=len(chunk))
        data.extend(chunk)
        data.extend(bytes(-len(data)%4))
    d['buffers'][0]['byteLength']=len(data)
    js=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
    js+=b' '*(-len(js)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+
                     struct.pack('<I4s',len(data),b'BIN\0')+data)


def iron(d,chunks):
    [prim] = [p for p in d['meshes'][0]['primitives'] if d['materials'][p['material']]['name']=='M_IronForged']
    keys = ['POSITION','NORMAL','TEXCOORD_0','TANGENT']
    access = [d['accessors'][i] for i in [*(prim['attributes'][k] for k in keys),prim['indices']]]
    arrays = [np.frombuffer(chunks[a['bufferView']],dtype=t).reshape(a['count'],-1).copy()
              for a,t in zip(access,['<f4']*4+['<u2'])]
    return access, np.hstack(arrays[:-1]), arrays[-1].reshape(-1,3)


def islands(xyz,tri):
    # Connect UV and split-normal duplicates by exact position without welding the asset.
    _, ids = np.unique(xyz,axis=0,return_inverse=True)
    links = {}
    for i, face in enumerate(ids[tri]):
        for key in face:
            links.setdefault(key,[]).append(i)
    used=set()
    for f in range(len(tri)):
        if f in used:
            continue
        found=[]
        stack=[f]
        while stack:
            i=stack.pop()
            if i in used:
                continue
            used.add(i)
            found.append(i)
            for k in ids[tri[i]]:
                stack.extend(links[k])
        yield found, np.unique(tri[found])


def unit(x):
    length=np.linalg.norm(x)
    check(length>1e-12,'degenerate')
    return x/length


def generated(origin, leaf):
    # Work in Blender millimetres. New forged surfaces use a 0.18 m UV repeat.
    rows=[]
    def face(*points, uv=None):
        p=np.array(points,dtype=float)
        t=unit(p[1]-p[0])
        n=unit(np.cross(t,p[2]-p[0]))
        b=np.cross(n,t)
        def gl(v):
            return v[0],v[2],-v[1]
        for j in ([0,1,2] if len(p)==3 else [0,1,2,0,2,3]):
            v=p[j]
            u,w=uv[j] if uv else (.42+(v@t)/235,.60-(v@b)/235)
            rows.append([*gl(origin+v*.001),*gl(n),u,w,*gl(t),1])
    def lathe(profile):
        def point(i,r,h):
            a=i*2*np.pi/32
            return [r*np.cos(a),r*np.sin(a),h]
        travel=0
        for (r,z),(s,h) in zip(profile,profile[1:]):
            end=travel+np.hypot(s-r,h-z)
            for i in range(32):
                q=[point(i,r,z),point(i+1,r,z),point(i+1,s,h),point(i,s,h)]
                if r==0: q.pop(0)
                if s==0: q.pop()
                # Unwrap the turned iron around its axis, without resetting at each facet.
                if r*s:
                    u=.32+i*.009
                    v=.68-travel/180
                    w=.68-end/180
                    face(*q, uv=[(u,v),(u+.009,v),(u+.009,w),(u,w)])
                else:
                    face(*q)
            travel=end
    if leaf:
        # Bored knuckle, rolled lips, a cylindrical bearing around the independent pin.
        lathe([(5.8,-8),(7.7,-8),(8.5,-7.2),(8.5,-4),(8,-3.5),(8,36.5),
               (8.5,37),(8.5,40.5),(7.7,41.3),(5.8,41.3),(5.8,-8)])
        # Bent neck clears the corner of the wooden jamb, then laps onto the strap.
        rings=[]
        for x,y,dx,dy,z0,z1 in [(6.4,1,0,3,-6,38),(11.5,3,-1.7,2.4,-7,36),
                                 (15,8,-2.8,.8,-10,33),(18.5,27,-3,.5,-22,27),
                                 (21.5,31,-1.8,2.6,-25,26),(30,34,0,2.8,-26,26)]:
            rings.append([[x+dx*q,y+dy*q,z] for q,z in [(-1,z0),(1,z0),(1,z1),(-1,z1)]])
        face(*rings[0][::-1])
        face(*rings[-1])
        for a,b in zip(rings,rings[1:]):
            for k in range(4):
                j=(k+1)%4
                # Bend is not planar. Derive a separate basis on each triangle.
                face(a[k],a[j],b[j])
                face(a[k],b[j],b[k])
    else:
        lathe([(0,-17),(4.65,-17),(4.65,-12),(7.5,-12),(8,-11.5),(8,-8.7),(7.4,-8.04),
               (4.65,-8.04),(4.65,42.4),(7.6,42.4),(8.2,43.2),(8.2,46),(7.3,47.5),(4,49),(0,49.5)])
    return np.asarray(rows,dtype='<f4')


def build(source,out,kind):
    d,chunks=read(source,PINS[kind])
    acc,verts,tri=iron(d,chunks)
    leaf=kind=='Leaf'
    base=np.array([0,0,0] if leaf else AXIS)
    xyz=verts[:,[0,2,1]]*[1,-1,1]-base
    keep=np.ones(len(tri),bool)
    changed=[]
    for faces,idx in islands(xyz,tri):
        q=xyz[idx]*1000
        lo,hi=q.min(0),q.max(0)
        if min(abs((lo[2]+hi[2])/2-z*1000) for z in LEVELS)>25:
            continue
        if leaf and lo[0]<0 and hi[0]>900:
            # Shift only the inner bevel of the long strap. Preserve the opposite end and all nails.
            verts[idx[q[:,0]<0],0]+=.030
            changed.append('strap')
        elif lo[0]>-16 and hi[0]<21 and lo[0]<0<hi[0]:
            keep[faces]=False
            changed.append('neck' if hi[1]>20 else 'eye' if leaf else 'pin')
    check(sorted(changed)==sorted((['strap','neck','eye'] if leaf else ['pin'])*2), str(changed))
    used, remap=np.unique(tri[keep].ravel(),return_inverse=True)
    new=np.vstack([generated(base+[0,0,z],leaf) for z in LEVELS])
    unique,idx=np.unique(new,axis=0,return_inverse=True)
    allrows=np.vstack([verts[used],unique])
    check(len(allrows)<65536,'index overflow')
    indices=np.concatenate([remap,len(used)+idx]).astype('<u2')
    for a,v in zip(acc,[*np.split(allrows,[3,6,8],axis=1),indices],strict=True):
        a['count']=len(v)
        if 'min' in a:
            a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        chunks[a['bufferView']]=v.tobytes()
    write(out,d,chunks)
    return dict(sha256=sha256(out.read_bytes()).hexdigest(),reworked=sorted(changed),
                original_iron_faces=len(tri),retained_iron_faces=int(keep.sum()),new_faces=len(new)//3)


def preview(folder):
    """Assemble two independent mesh nodes and a local Y (Blender Z) presentation clip."""
    d,v = read(folder/FILES['Frame'])
    leaf,u = read(folder/FILES['Leaf'])
    check(leaf['samplers']==d['samplers'],'samplers')
    for a in leaf['accessors']:
        a['bufferView']+=len(v)
    for im in leaf['images']:
        im['bufferView']+=len(v)
    for tex in leaf['textures']:
        tex['source']+=len(d['images'])
    for mat in leaf['materials']:
        for block in (mat,mat['pbrMetallicRoughness']):
            for key,ref in block.items():
                if key.endswith('Texture'):
                    ref['index']+=len(d['textures'])
    for p in leaf['meshes'][0]['primitives']:
        p['material']+=len(d['materials'])
        p['indices']+=len(d['accessors'])
        for key in p['attributes']:
            p['attributes'][key]+=len(d['accessors'])
    for key in ('meshes','images','materials','accessors','textures','bufferViews'):
        d[key].extend(leaf[key])
    v.extend(u)
    d['nodes'].append(dict(mesh=1,name='Veyr_leaf',translation=[AXIS[0],0,-AXIS[1]]))
    d['scenes'][0]['nodes'].append(1)
    t=np.linspace(0,2.4,145)
    x=t/2.4
    theta=-np.pi/4*x**3*(10+x*(6*x-15))
    rot=np.column_stack([x*0,np.sin(theta),x*0,np.cos(theta)])
    first=len(d['accessors'])
    for data,kind in ((t,'SCALAR'), (rot,'VEC4')):
        a=dict(componentType=5126,count=len(t),bufferView=len(v),type=kind)
        if kind=='SCALAR':
            a.update(min=[0],max=[float(np.float32(2.4))])
        d['accessors'].append(a)
        d['bufferViews'].append(dict(buffer=0,byteOffset=0,byteLength=data.size*4))
        v.append(data.astype('<f4').tobytes())
    d['animations']=[dict(name='Veyr_open_review',samplers=[dict(input=first,output=first+1,interpolation='LINEAR')],
                          channels=[dict(sampler=0,target=dict(node=1,path='rotation'))])]
    write(folder/'Veyr_open_review.glb',d,v)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    dst=args.out.resolve()
    check(not dst.exists() and args.source.resolve() not in dst.parents and
          not any((p/'.git').is_file() or (p/'.git/HEAD').is_file() for p in dst.parents),'new external output required')
    for k,f in FILES.items():
        read(args.source/f,PINS[k])
    dst.mkdir(parents=True)
    report={k:build(args.source/FILES[k],dst/FILES[k],k) for k in ('Frame','Leaf')}
    preview(dst)
    (dst/'assets.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(report)


if __name__=='__main__':
    main()
