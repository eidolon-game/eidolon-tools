"""Private R12 charcoal insert. Rebuild the coals and correct 102 collapsed or stretched iron triangles."""
from pathlib import Path
import io
import sys
from hashlib import sha256
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

NAME='SM_Abyss001_CheckpointBrazier.glb'
PIN='372059b69f2c516243a5ba00fe9767c3d408346ae792a2150e2eaaa15dd9e0c4'


def check(ok,why):
    if not ok:
        raise ValueError(why)


def surfaces():
    # A single trim sheet. Charred grain on top, a hot gradient on cut sides,
    # then the incandescent bed. Leave a guard band along each boundary.
    n=1024
    rng=np.random.default_rng(12001)
    y,x=(np.indices((n,n))+.5)/n
    def noise(s,ratio=1):
        a=gaussian_filter(rng.normal(size=x.shape),(s,s*ratio),mode='wrap')
        return a/a.std()
    def ramp(a,b,t):
        u=np.clip((t-a)/(b-a),0,1)
        return u*u*(3-2*u)
    a=noise(19)+.55*noise(6)+.25*noise(2)
    b=noise(29)+.4*noise(5)+.25*noise(1)
    fine=noise(.55)
    u=x+.006*a+.0011*fine
    v=y+.006*b+.0012*fine
    coords=np.array([v*n,u*n])
    def warp(mat):
        return map_coordinates(mat,coords,order=1,mode='wrap')
    grain=warp(noise(.9,10)+.55*noise(2,18)+.2*noise(.5,3))
    def fracture(count,squash):
        p=rng.random((count,2))*[1,squash]
        d=cKDTree(p,boxsize=[1,squash]).query(np.stack((u,v*squash),axis=-1),k=2)[0]
        return (d[:,:,1]-d[:,:,0])*n/squash
    f=fracture(400,1.8)
    g=fracture(2150,3.8)
    crack=np.exp(-f/2.5)+.48*np.exp(-g/.95)
    split=np.exp(-f/6)
    ash=ramp(.45,1.7,.76*a+.44*grain+.52*fine+.42*noise(3))*(1-np.clip(crack,0,1))
    pores=ramp(1.05,2.1,noise(1)+.26*fine)
    # Wood carbonises unevenly. Keep the exposed surface dry and dark.
    value=np.clip(.082+.023*b+.018*grain+.017*fine-.038*pores-.046*crack+.29*ash,.017,.61)
    h=.43*grain+.23*fine+.25*a-1.6*crack-.62*pores+.38*ash
    dy,dx=np.gradient(h)
    normal=np.stack([-.78*dx,.78*dy,np.ones_like(h)],axis=-1)
    normal=normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    mask=ramp(-.32,1.1,-.38*a+.52*b+.28*noise(7))
    hot=np.clip((crack**1.3+.10*split)*mask,0,1)
    sides=ramp(.651,.787,v+.012*a)
    under=ramp(.835,.864,y)
    heat=np.clip(.01+.86*hot+sides*(.52+.18*b-.1*grain+.14*crack)+
                 under*(.18+.08*noise(9)),0,1)*(1-.67*ash)*(1-.35*pores)
    emit=np.stack([ramp(.01,.65,heat),.72*heat**1.64,.24*heat**3.8],axis=-1)
    orm=np.stack([np.clip(.95-.23*pores-.20*crack,.30,1),
                  np.clip(.87+.048*a+.08*ash-.042*grain,.5,.98),np.zeros_like(x)],axis=-1)
    for name,pixels in [('E',emit),('N',.5+.5*normal),('ORM',orm),('BC',value[...,None]*[1.04,1.,.94])]:
        # Store at the producer's 512 px budget. Downsample colour in linear
        # light and renormalise tangent normals before encoding.
        colour=name in ('E','BC')
        pixels=np.clip(pixels,0,1)
        if colour:
            pixels=np.where(pixels<=.04045,pixels/12.92,((pixels+.055)/1.055)**2.4)
        pixels=pixels.reshape(512,2,512,2,3).mean(axis=(1,3))
        if colour:
            pixels=np.where(pixels<=.0031308,pixels*12.92,1.055*pixels**(1/2.4)-.055)
        if name=='N':
            vec=pixels-.5
            pixels=.5+.5*vec/np.linalg.norm(vec,axis=-1,keepdims=True)
        stream=io.BytesIO()
        Image.fromarray(np.rint(255*np.clip(pixels,0,1)).astype('u1')).save(
            stream,format='JPEG',quality=91,subsampling=0,optimize=False)
        yield name,stream.getvalue()


def cells(rng):
    # Clip each footprint against bisectors inside the bowl. Shrunken convex
    # polygons guarantee disjoint neighbouring solids without a rigid grid.
    seeds=[]
    for _ in range(1200):
        p=rng.uniform(-.292,.292,2)
        if p@p<.289**2 and all((p-q)@(p-q)>.034**2 for q in seeds):
            seeds.append(p)
            if len(seeds)==87:
                break
    ang=np.arange(48)*np.pi/24
    for i,p in enumerate(seeds):
        poly=.299*np.stack([np.cos(ang),np.sin(ang)],axis=1)
        for j,q in enumerate(seeds):
            if i==j:
                continue
            d=(poly-(p+q)/2)@(q-p)
            if d.max()<=0:
                continue
            new=[]
            for k,b in enumerate(poly):
                a=poly[k-1]
                if (d[k-1]<0)!=(d[k]<0):
                    new.append(a+(b-a)*d[k-1]/(d[k-1]-d[k]))
                if d[k]<0:
                    new.append(b)
            poly=np.array(new)
        while len(poly)>3:
            lengths=np.linalg.norm(poly-np.roll(poly,1,axis=0),axis=1)
            if min(lengths)>.003:
                break
            poly=np.delete(poly,np.argmin(lengths),axis=0)
        yield poly


def bounded_uv(points,uv,lower,upper):
    # Bound the singular values of the local metres-to-UV derivative. Preserve
    # orientation and centroid, translating only to stay in the allocated strip.
    edges=points[1:]-points[0]
    basis=np.linalg.cholesky(edges@edges.T)
    left,values,right=np.linalg.svd(np.linalg.solve(basis,uv[1:]-uv[0]))
    if values.min()>=lower and values.max()<=upper:
        return uv
    delta=basis @ (left*np.clip(values,lower,upper)) @ right
    layout=np.vstack([np.zeros((1,2)),delta])
    return layout+uv.mean(0)-layout.mean(0)


def fix_iron(d,raw):
    from threshold_assets import iron
    acc,v,idx=iron(d,raw)
    corners=v[idx].astype(float)
    xyz=corners[:,:,:3]
    duv=corners[:,1:,6:8]-corners[:,:1,6:8]
    e=xyz[:,1:]-xyz[:,:1]
    sv=np.linalg.svd(np.linalg.solve(np.linalg.cholesky(e@e.transpose(0,2,1)),duv),compute_uv=False)
    bad=np.flatnonzero(sv[:,0]>8*sv[:,1])
    flat=np.abs(np.linalg.det(duv))<1e-12
    check((len(bad),int(flat.sum()))==(102,24),'source UV layout')
    for i in bad:
        tri=corners[i]
        p=xyz[i]
        if flat[i]:
            # Planar mapping on the six tube end caps. Keep coincident positions
            # aligned, with a coherent projected basis throughout each cap.
            normal=np.cross(*e[i])
            normal/=np.linalg.norm(normal)
            y=np.cross(normal,[1.,0.,0.])
            y/=np.linalg.norm(y)
            uv=p@np.array([np.cross(y,normal),y]).T*2+.45
        else:
            uv=bounded_uv(p,tri[:,6:8],1.28,2.4)
        tri[:,6:8]=uv
        t,b=np.linalg.solve(uv[1:]-uv[0],e[i])
        n=tri[:,3:6]
        tangent=t-n*((n@t)/(n*n).sum(1))[:,None]
        tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
        tri[:,8:11]=tangent
        tri[:,11]=np.sign(np.cross(n,tangent)@b)
    # Split seams only where the new mapping requires distinct corner channels.
    vertices,ids=np.unique(corners.reshape(-1,12).astype('<f4'),axis=0,return_inverse=True)
    for ac,x in zip(acc,[vertices[:,:3],vertices[:,3:6],vertices[:,6:8],vertices[:,8:],ids.ravel().astype('<u2')]):
        raw[ac['bufferView']]=x.tobytes()
        ac['count']=len(x)


def mesh():
    rng=np.random.default_rng(1211)
    faces=[]
    rows=[]
    def face(p,uv):
        faces.append((p,uv))
    def shade(p,uv):
        p=np.asarray(p).copy()
        p[:,2]+=(np.maximum(0,p[:,2]-1.03)*scale)
        uv=np.asarray(uv)
        low,high=(.858,.992) if uv[:,1].min()>.84 else ((.594,.832) if uv[:,1].min()>.58 else (.008,.577))
        uv=bounded_uv(p,uv,1.35,3.8)
        for k,(lo,hi) in enumerate([(.006,.994),(low,high)]):
            span=np.ptp(uv[:,k])
            if span>hi-lo:
                uv[:,k]*=(hi-lo)/span
            uv[:,k]+=max(0,lo-uv[:,k].min())+min(0,hi-uv[:,k].max())
        def unit(v):
            length=np.linalg.norm(v)
            check(length>1e-10,'degenerate')
            return v/length
        a,b=p[1:]-p[0]
        n=unit(np.cross(a,b))
        t,b=np.linalg.solve(uv[1:]-uv[0],np.array([a,b]))
        t=unit(t)
        sign=np.sign(np.dot(np.cross(n,t),b))
        def gl(v):
            return v[0],v[2],-v[1]
        for pt,tex in zip(p,uv):
            rows.append([*gl(pt),*gl(n),*tex,*gl(t),sign])
    def zbed(xy):
        return 1.004-.046*(xy@xy)/.30**2
    # A slightly domed, hidden source between the fragments.
    prev=None
    for r in np.linspace(.05,.30,6):
        a=np.arange(48)*np.pi/24
        ring=np.array([[r*np.cos(t),r*np.sin(t),1.004-.046*(r/.30)**2] for t in a])
        for i,q in enumerate(ring):
            tris=([[np.array([0,0,1.004]),ring[i-1],q]] if prev is None else
                  [[prev[i-1],ring[i-1],q],[prev[i-1],q,prev[i]]])
            for tri in tris:
                face(tri,[[.5+pt[0]*1.55,.925-pt[1]*.19] for pt in tri])
        prev=ring
    for poly in cells(rng):
        c=poly.mean(0)
        rel=poly-c
        ht=zbed(c)+rng.uniform(.027,.064)
        tilt=rng.uniform(-.36,.36,2)-.5*c
        outer=rng.uniform(.91,.985)
        lower=np.array([[*v,zbed(v)-.010] for v in c+rel*(outer-.08)])
        crown=c+rel*outer
        heights=np.maximum([zbed(v)+.012 for v in crown],
            ht+(crown-c)@tilt+rng.uniform(-.009,.009,len(crown)))
        mid=np.column_stack([crown,heights-.009])
        cap=np.column_stack([c+rel*(outer-rng.uniform(.11,.27)),heights])
        top=np.array([*c,ht+rng.uniform(.001,.012)])
        bottom=np.array([*c,zbed(c)-.010])
        angle=rng.uniform(0,2*np.pi)
        rot=np.array([[np.cos(angle),np.sin(angle)],[np.sin(angle),-np.cos(angle)]])
        offset=rng.uniform([.25,.25],[.75,.34])
        uv=lambda pt: offset+(pt[:2]-c)@rot*2.85
        u=rng.uniform(.04,.18)
        high=rng.uniform(.614,.686)
        for i,q in enumerate(cap):
            j=i-1
            face([top,cap[j],q],[uv(top),uv(cap[j]),uv(q)])
            face([bottom,lower[i],lower[j]],[uv(bottom),uv(lower[i]),uv(lower[j])])
            w=u+np.linalg.norm(crown[i]-crown[j])*1.9
            for bot,up,v0,v1 in [(lower,mid,.817,high),(mid,cap,high,.602)]:
                face([bot[j],bot[i],up[i]],[[u,v0],[w,v0],[w,v1]])
                face([bot[j],up[i],up[j]],[[u,v0],[w,v1],[u,v1]])
            u=w
    # Preserve the original height while leaving the seating surface unchanged.
    scale=(1.0847665071487427-1.03)/(np.max(np.array([p for p,uv in faces])[:,:,2])-1.03)-1
    for p,tex in faces:
        shade(p,tex)
    a=np.asarray(rows,dtype='<f4')
    check(len(a)<65536 and np.isfinite(a).all(),'vertex range')
    check(a[:,6:8].min()>.005 and a[:,6:8].max()<.995,'trim range')
    return a


def build(root,dst):
    sys.path.insert(0,str(root/'proof'))
    from threshold_assets import read,write
    check(not dst.exists() and root not in dst.parents and
          not any((d/'.git').is_file() or (d/'.git/HEAD').exists() for d in dst.parents),'new external folder required')
    d,data=read(root/'input'/NAME,PIN)
    fix_iron(d,data)
    v=mesh()
    for i,x in enumerate((v[:,:3],v[:,3:6],v[:,6:8],v[:,8:],np.arange(len(v),dtype='<u2'))):
        ac=d['accessors'][5+i]
        data[ac['bufferView']]=x.tobytes()
        ac['count']=len(x)
        if i==0:
            ac.update(min=x.min(0).tolist(),max=x.max(0).tolist())
    maps=dict(surfaces())
    for im in d['images']:
        if im['name'].startswith('T_Coals_'):
            data[im['bufferView']]=maps[im['name'].split('_')[-1]]
    dst.mkdir(parents=True)
    (dst/'textures').mkdir()
    for k,raw in maps.items():
        (dst/'textures'/('T_Coals_'+k+'.jpg')).write_bytes(raw)
    write(dst/NAME,d,data)
    print(len(v)//3,'coal triangles',sha256((dst/NAME).read_bytes()).hexdigest())


if __name__=='__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:]))
