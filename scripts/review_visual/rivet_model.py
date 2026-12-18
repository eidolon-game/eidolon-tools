"""Private R22. Fit only the ten unsupported iron heads of the R21 test leaf."""
from pathlib import Path
import sys
import shutil
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from strap_uv import strips, store

LEAF='bf26e1cc652078e2321f9eb388c04250dd1ee9306cc18fc45da072678bd6dffb'
FBX='d23c09dd000f9b67fe2398edbb50678f8abd1f341a570eb33dea6606ac016eae'
CLIP='5e3fae9daaf6ba74f9ba41af9ffaabed34f8b0fefde3e76060eb4cf7dbfc1913'
# Radius fraction, relief (mm), outward normal angle away from the crown.
PROFILE=np.array([[1.,-.16,90],[1.,.43,83],[.958,1.35,64],
                  [.842,2.52,42],[.64,3.54,23],[.43,3.95,6]])
PHASES=[(.33,.31),(.49,.41),(.83,.71),(.68,.21),(.68,.78),
        (.59,.84),(.19,.62),(.46,.29),(.81,.43),(.37,.59)]


def seat(x,z,plate):
    # Intersect the actual sloping planar triangles at the old centre.
    xz=np.concatenate([plate[:,:,[0,2]],np.ones((len(plate),3,1))],axis=2)
    uvw=np.array([x,z,1.])@np.linalg.inv(xz)
    return (uvw*plate[:,:,1]).sum(1)[(uvw>=-1.e-7).all(1)].min()


def locations(gl,v,t):
    xyz=v[:,[0,2,1]]*[1,-1,1]+gl.AXIS
    groups={}
    for faces,vs in gl.islands(xyz,t):
        lo,hi=xyz[vs].min(0),xyz[vs].max(0)
        if len(faces)!=28 or not np.allclose([lo[1],hi[1]],[-.101,-.097],atol=2.e-6):
            continue
        cx,_,cz=(lo+hi)*.5
        a,b=np.argmin(abs(cz-np.asarray(gl.LEVELS))),np.argmin(abs(cx-np.linspace(-.52,.22,5)))
        if abs(cx-np.linspace(-.52,.22,5)[b])<1.e-6 and abs(cz-gl.LEVELS[a])<1.e-6:
            gl.check((a,b) not in groups,'duplicate head')
            groups[a,b]=faces
    gl.check(len(groups)==10,'ten R21 heads')
    for a,faces in enumerate(strips(gl,v,t)):
        plate=xyz[t[faces]]
        for b,cx in enumerate(np.linspace(-.52,.22,5)):
            cz=gl.LEVELS[a]
            yield a*5+b,groups[a,b],np.array([cx,seat(cx,cz,plate),cz])


def head(gl,station,centre,level):
    # World millimetres around a front-facing centre. Keep the end heads
    # inside the narrow flat rather than letting the rim straddle the bevel.
    n,rows=(20,[0,1,2,3,4,5]) if level==0 else (8,[0,3,5])
    radius=5.65 if station%5==4 else 7.5
    def vertex(i,k,base=False):
        a=k*2*np.pi/n
        co,si=np.cos(a),np.sin(a)
        phase=station*1.83
        if i is None:
            r,h,angle=0.,(-.16 if base else 4.),0.
        else:
            r,h,angle=PROFILE[i]
            r*=radius*(1+.013*np.cos(3*a+phase)+.008*np.sin(5*a-phase))
            if i>0:
                h+=.045*np.sin(3*a+phase)+.028*np.cos(2*a-phase)
                angle+=1.75*np.cos(3*a-phase)
        angle=np.deg2rad(angle)
        normal=[0,0,-1] if base else [co*np.sin(angle),si*np.sin(angle),np.cos(angle)]
        rad=r if base else r+.68*(4-h)
        uv=np.array(PHASES[station])+np.array([co,-si])*rad/180
        x,y,z=centre-gl.AXIS
        pos=np.array([x,z,-y])+np.array([co*r,si*r,h])*.001
        return [*pos,*normal,*uv,1.,0.,0.,1.]
    ring=[[vertex(i,k) for k in range(n)] for i in rows]
    back=[vertex(0,k,True) for k in range(n)]
    tris=[]
    for k in range(n):
        l=(k+1)%n
        for lower,upper in zip(ring,ring[1:]):
            tris.extend([(lower[k],lower[l],upper[k]),(upper[k],lower[l],upper[l])])
        tris.append((ring[-1][k],ring[-1][l],vertex(None,0)))
        tris.append((back[l],back[k],vertex(None,0,True)))
    return np.array(tris,dtype='<f4')


def basis(gl,lab,path):
    # No R19 fixed triangle-count assumption. Check every corner before
    # transferring Blender MikkTSpace, including the glTF-to-Blender V flip.
    lab.reset()
    m=lab.load(path).data
    m.calc_tangents()
    _,v,t=gl.iron(*gl.read(path))
    loops=[i for p in m.polygons if m.materials[p.material_index].name=='M_IronForged'
           for i in p.loop_indices]
    xyz=np.array([m.vertices[m.loops[i].vertex_index].co[:] for i in loops])
    uv=np.array([m.uv_layers.active.data[i].uv[:] for i in loops])
    ref=v[t.ravel()]
    gl.check(np.max(abs(xyz-ref[:,[0,2,1]]*[1,-1,1]))<1e-6,'Mikk correspondence')
    gl.check(np.max(abs(uv-ref[:,6:8]*[1,-1]-[0,1]))<2e-6,'Mikk UV')
    b=np.array([[*m.loops[i].tangent[:],m.loops[i].bitangent_sign] for i in loops])
    return (b[:,[0,2,1,3]]*[1,1,-1,1]).astype('<f4').reshape(-1,3,4)


def build(root,out,level):
    import endgrain_finish as r19
    gl,lab=r19.imports(root)
    src=root/'input'/'models'
    name=gl.FILES['Leaf']
    fbx=Path(name).with_suffix('.fbx')
    for file,pin in [(name,LEAF),(fbx,FBX),(r19.CLIP,CLIP)]:
        gl.check(r19.digest(src/file)==pin,'R21 only')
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
    keep=np.ones(len(t),dtype=bool)
    new=[]
    for i,faces,centre in locations(gl,v,t):
        keep[faces]=False
        new.append(head(gl,i,centre,level))
    gl.check(int(keep.sum())==3232,'retained faces')
    stream=np.concatenate([v[t[keep]],*new])
    store(gl,models/name,d,c,acc,stream)
    mikk=basis(gl,lab,models/name)
    stream[keep.sum():,:,8:]=mikk[keep.sum():]
    store(gl,models/name,d,c,acc,stream)
    gl.preview(models)
    r19.export_leaf(out,boxes)


if __name__=='__main__':
    root,out,level=sys.argv[sys.argv.index('--')+1:]
    sys.path.append(str(Path(root).resolve()/'offline'))
    if level not in ('0','1'):
        raise ValueError('level')
    build(Path(root).resolve(),Path(out).resolve(),int(level))
