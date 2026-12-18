"""Private R21. Refit the two tapered iron strips on the pinned R19 repair only."""
from pathlib import Path
import sys
import numpy as np

LEAF='145384e6419acd9ef7de0c95f01697093e4a2d5e57a913467da892fd474e4933'
FBX='e9fdf1c1ca29cc7159d434262c63fab14c751fa00cf5fac32b1673fa864b68ed'
CLIP='5e21ca5691a1311b20fe31ae02373f7d7ef98d1ddd5ee8aa0b8aa33cb9284d2c'


def strips(gl,v,t):
    x=v[:,[0,2,1]]*[1,-1,1]+gl.AXIS
    groups=[]
    for faces,vs in gl.islands(x,t):
        if len(faces)!=44 or np.ptp(x[vs,0])<.90:
            continue
        lo,hi=x[vs].min(0),x[vs].max(0)
        if abs((lo[1]+hi[1])/2+.094)<.001:
            groups.append(((lo[2]+hi[2])/2,sorted(faces)))
    groups.sort()
    gl.check(len(groups)==2 and np.allclose([z for z,_ in groups],gl.LEVELS,atol=.0002),'two straps')
    return np.array([faces for _,faces in groups])


def charts(ids):
    # Edges, not just vertices, must match in 3D and UV.
    left=set(range(len(ids)))
    while left:
        stack=[min(left)]
        left.remove(stack[0])
        found=[]
        while stack:
            i=stack.pop()
            found.append(i)
            adj={j for j in left if len(set(ids[i])&set(ids[j]))==2}
            left-=adj
            stack.extend(sorted(adj))
        yield sorted(found)


def conformal(x,u,t):
    # Complex similarity per triangle. Penalize angle error weighted by area.
    # Pin a distant pair to remove translation, rotation and collapse.
    sign=np.sign(np.linalg.det(np.diff(u[t],axis=1)))
    if not np.all(sign==sign[0]) or sign[0]==0:
        raise ValueError('inconsistent UV orientation')
    d=np.linalg.norm(x[:,None]-x,axis=2)
    a,b=np.unravel_index(d.argmax(),d.shape)
    fixed=np.array([a,b])
    free=np.setdiff1d(np.arange(len(x)),fixed)
    e,f=np.moveaxis(x[t[:,1:]]-x[t[:,:1]],1,0)
    h=np.linalg.norm(np.cross(e,f),axis=1)
    z=((e*f).sum(1)+1j*sign*h)/(e*e).sum(1)
    m=np.zeros((len(t),len(x)),dtype=complex)
    m[np.arange(len(t))[:,None],t]=np.column_stack([z-1,-z,np.ones(len(t))])
    m*=np.sqrt((e*e).sum(1)/h)[:,None]
    p=np.zeros(len(x),dtype=complex)
    p[b]=d[a,b]
    p[free],_,rank,_=np.linalg.lstsq(m[:,free],-m@p,rcond=None)
    if rank!=len(free):
        raise ValueError('underconstrained UV')
    # Preserve the original axes and phase as closely as possible in the old
    # repeating map. R10 forged metal uses a 0.18 m repeat.
    old=u[:,0]+1j*u[:,1]
    p-=p.mean()
    rot=np.vdot(p,old-old.mean())
    p=p*(rot/abs(rot))/.18+old.mean()
    # A short oblique drift avoids resampling the identical line of rust every
    # 18 cm. Select the phase by checking both base colour and roughness seams.
    p=(p-.5-.5j)*np.exp(-7j*np.pi/180)+1.25+.75j
    return np.column_stack([p.real,p.imag])


def remap(gl,v,t):
    stream=v[t].copy()
    for faces in strips(gl,v,t):
        rows=stream[faces][:,:,[0,1,2,6,7]]
        points,k=np.unique(rows.reshape(-1,5),axis=0,return_inverse=True)
        ids=k.reshape(-1,3)
        for group in charts(ids):
            p,g=np.unique(ids[group],return_inverse=True)
            data=points[p].astype(float)
            g=g.reshape(-1,3)
            uv=conformal(data[:,:3],data[:,3:],g)
            stream[faces[group],:,6:8]=uv[g]
    return stream


def store(gl,path,d,c,acc,stream):
    rows,idx=np.unique(stream.reshape(-1,12),axis=0,return_inverse=True)
    gl.check(len(rows)<65536,'U16')
    for a,col in zip(acc,[*np.split(rows,[3,6,8],axis=1),idx.ravel().astype('<u2')]):
        a['count']=len(col)
        if 'min' in a:
            a.update(min=col.min(0).tolist(),max=col.max(0).tolist())
        c[a['bufferView']]=col.tobytes()
    gl.write(path,d,c)


def build(root,out):
    import shutil
    import endgrain_finish as r19
    gl,lab=r19.imports(root)
    src=root/'input'/'models'
    name=gl.FILES['Leaf']
    fbx=Path(name).with_suffix('.fbx')
    for file,pin in [(name,LEAF),(fbx,FBX),(r19.CLIP,CLIP)]:
        gl.check(r19.digest(src/file)==pin,'R19 repair only')
    _,boxes=r19.load_fbx(src/fbx)
    r19.fresh(root,out)
    models=out/'models'
    models.mkdir()
    for ext in ('.glb','.fbx'):
        file=r19.NAMES[0]+ext
        shutil.copyfile(src/file,models/file)
    shutil.copytree(src.parent/'textures',out/'textures')
    d,c=gl.read(src/name,LEAF)
    acc,v,t=gl.iron(d,c)
    stream=remap(gl,v,t)
    store(gl,models/name,d,c,acc,stream)
    _,basis=r19.tangent_data(models/name,gl,lab)
    ix=strips(gl,v,t).ravel()
    stream[ix,:,8:]=basis.reshape(-1,3,4)[ix]
    store(gl,models/name,d,c,acc,stream)
    gl.preview(models)
    r19.export_leaf(out,boxes)
    r19.verify(root,out)


if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).parent))
    root,out=(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:])
    sys.path.append(str(root/'offline'))
    build(root,out)
