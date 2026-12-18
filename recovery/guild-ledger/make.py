"""Blender 4.3.2. Original bound ledger in metres, Z up, reader at -Y."""
import bpy,bmesh,struct,json,math
from math import sin,cos,pi,exp
from pathlib import Path
from mathutils import Vector
from random import Random
out=Path('export')
name='SM_Guild_Ledger_S05'
def uv(x,y):return (x/2048,1-y/2048)
def v(p):
    verts.append(p)
    return len(verts)-1
def face(indices,tex):
    faces.append(indices)
    uvs.append(tex)
def rect(x,y,X,Y):
    return [uv(x,y),uv(X,y),uv(X,Y),uv(x,Y)]
def sleeve(a,b,lo,hi,x0=16,x1=2032):
    n=len(a)
    length=[0]
    for i in range(n):length.append(length[-1]+(Vector(verts[a[i]])-Vector(verts[a[(i+1)%n]])).length)
    for i in range(n):
        j=(i+1)%n
        l,r=[x0+(x1-x0)*length[k]/length[-1] for k in (i,i+1)]
        face([a[i],a[j],b[j],b[i]],rect(l,lo,r,hi))
def section(cx,cy,outline,profiles,metal=False):
    rings=[]
    def project(i):
        x,y,z=verts[i]
        return uv(1524+(x-cx)*5500,1984+(y-cy)*1450) if metal else uv(1024+x*3960,1792+y*640)
    for sc,z in profiles:
        rings.append([v((cx+x*sc,cy+y*sc,z)) for x,y in outline])
    for r in [rings[0][::-1],rings[-1]]:face(r,list(map(project,r)))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        sleeve(a,b,1935,2031,1060,2023) if metal else sleeve(a,b,[1679,1692,1713][i],[1692,1713,1726][i])
def binding():
    outline=[]
    for j in range(4):
        for k in range(6 if not low else 3):
            a=(j+k/(2 if low else 5))*pi/2
            outline.append(((.239 if j in (0,3) else -.239)+.01*cos(a),(.163 if j<2 else -.163)+.01*sin(a)))
    section(0,0,outline,[(.994,0),(1,.0015),(1,.0049),(.995,.0065)])
    for s in (-1,1):
        for t in (-1,1):
            cx,cy=s*.239,t*.163
            corner=[(s*x*.001,t*y*.001) for x,y in [(-29,6),(-27,2),(-9,-1),(-4,-4),(-1,-10),(2,-26),(6,-28),(8,-25),(8,0),(7,4),(4,7),(0,8),(-26,8)]]
            section(cx,cy,corner,[(1,.0061),(1,.00755),(.957,.00805)],True)
            if not low:
                for dx,dy in [(2,2),(-21,5),(5,-20)]:
                    section(cx+dx*s*.001,cy+dy*t*.001,[(.00175*cos(k*pi/5),.00175*sin(k*pi/5)) for k in range(10)],[(1,.0078),(.89,.0087),(.48,.0091)],True)
    # The raised spine and four endbands. Bound into the leather board.
    for k in range(5 if not low else 1):
        rings=[]
        start,end=(-.171,.171) if not k else (-.14+.085*(k-1),-.132+.085*(k-1))
        for y,rad in [(start,.89),(start+.001,1),(end-.001,1),(end,.89)]:
            rings.append([v((.006*cos(a*pi/8)*rad,y,.008+(.0045 if not k else .0053)*sin(a*pi/8)*rad)) for a in range(16)])
        for r in (rings[0],rings[-1]):face(r,[uv(1024+verts[i][0]*25000,1792+(verts[i][2]-.008)*19200) for i in r])
        for a,b in zip(rings,rings[1:]):sleeve(a,b,1674,1908)
def height(d,y,s):
    arc=.013+.021*(1-exp(-d/.026))-.006*(d/.23)**2
    wear=.00053*sin(54*d+19*y+s)+.00031*cos(72*y-17*d+s)+.00027*sin(108*d-35*y)
    curl=max(0,(d-.188)/.044)**2*max(0,(-y-.109)/.053)**2*(.008 if s==1 else .002)
    return arc+wear+curl
def sheets(s):
    n=2 if low else 8
    for k in range(n):
        top=k==n-1
        nx,ny=((12,6) if top else (7,4)) if low else ((29,19) if top else (13,8))
        a=.0065
        stack=[]
        for upper in (0,1):
            g=[]
            for j in range(ny+1):
                row=[]
                for i in range(nx+1):
                    t=i/nx
                    d=.002+(.229+.00083*sin(2.55*k+s)+.0004*sin(2*j+k)+.00032*cos(.7*j+k))*t**1.35
                    y=(2*j/ny-1)*(.161+.00057*cos(k*2+s)+.00043*sin(i*3+k)+.00013*sin(i+k*3))
                    layer=(k+upper)/n
                    z=a+(height(d,y,s)-a)*layer
                    if upper and not top:z-=.00011
                    if top:z+=(max(0,(d-.184)/.05)**3)*.0009*(.8+.5*sin(40*y))
                    row.append(v((s*d,y,z)))
                g.append(row)
            def page(i,j):
                return uv(1024+(i/nx-.5+.5)*s*980,1418-1396*j/ny)
            for j in range(ny):
                for i in range(nx):
                    ids=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                    face([g[l][m] for m,l in ids],[page(m,l) for m,l in ids])
            stack.append(g[0]+[r[-1] for r in g[1:]]+g[-1][-2::-1]+[r[0] for r in g[-2:0:-1]])
        sleeve(*stack,1656-208*k/n,1656-208*(k+1)/n)
def silk():
    # Woven ribbon, outer face and lining, turns over the foot of the spine.
    path=[]
    for j in range(9 if low else 24):
        f=j/(8 if low else 23)
        path.append((.122-.281*f,.0008*sin(7*f),.0201+.0006*sin(12*f)))
    path += [(-.162,.0002,.0175),(-.165,.0006,.0171),(-.169,.0012,.0165),(-.172,.0017,.0152),(-.174,.0022,.0131),(-.176,.003,.0092),(-.177,.0037,.0054),(-.178,.0047,.0034),(-.180,.0062,.002),(-.183,.009,.00107),(-.186,.012,.00077),(-.189,.014,.00068)]
    strips=[]
    segments=4 if low else 10
    for surf in (0,1):
        g=[]
        for j,(y,x,z) in enumerate(path):
            row=[]
            for i in range(segments+1):
                t=i/segments*2-1
                xx=x+.006*t
                yy=y+(.0024*(1-abs(t)) if j==len(path)-1 else 0)
                zz=z+surf*.00051+.00022*sin(6*t+j*.47)
                if j<=len(path)-12:
                    seat=height(max(.002,abs(xx)),yy,1 if xx>0 else -1)+.00024+.00012*sin(6*t+j*.47)
                    blend=max(0.,min(1.,(j-len(path)+16)/4))
                    zz=seat*(1-blend)+max(seat,.0177+.00055*t*t)*blend+surf*.00051
                elif j<len(path)-7:zz+=.00052*t*t
                row.append(v((xx,yy,zz)))
            g.append(row)
        def sample(i,j):return uv(18+980*j/(len(path)-1),1931+106*i/segments)
        for j in range(len(path)-1):
            for i in range(segments):
                idx=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                face([g[l][m] for m,l in idx],[sample(m,l) for m,l in idx])
        strips.append(g[0]+[r[-1] for r in g[1:]]+g[-1][-2::-1]+[r[0] for r in g[-2:0:-1]])
    sleeve(*strips,1932,1943,18,996)
    if not low:
        rand=Random(753)
        for i in range(19):
            t=2*i/18-1
            start=-.1886+.0024*(1-abs(t))
            x0=.014+.006*t
            ln=rand.uniform(.0017,.0048)
            dx=rand.uniform(-.00019,.001)
            rows=[]
            for j in range(4):
                r=.000143*(1-.21*j)
                rows.append([v((x0+j*dx/3+r*cos(i*pi/2),start-j*ln/3,.000857-j*.00022+r*sin(i*pi/2))) for i in range(4)])
            for a,b in zip(rows,rows[1:]):sleeve(a,b,1950,1964,13,50)
            for a in (rows[0],rows[-1]):face(a,rect(13,1950,50,1964))

def glb(mesh,label,path):
    # Store the PNGs verbatim with UV origin at top left in glTF.
    buf=bytearray()
    views=[];acc=[]
    def insert(b):
        while len(buf)%4:buf.append(0)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(b)))
        buf.extend(b)
        return len(views)-1
    def channel(vals,kind,ctype=5126):
        data=b''.join(struct.pack('<'+str(len(t))+('f' if ctype==5126 else 'I'),*t) for t in vals)
        field=dict(bufferView=insert(data),componentType=ctype,count=len(vals),type=kind)
        if kind=='VEC3':
            field.update(min=list(map(min,zip(*vals))),max=list(map(max,zip(*vals))))
        acc.append(field)
        return len(acc)-1
    mesh.calc_tangents()
    unique={};ids=[]
    for l in mesh.loops:
        p=mesh.vertices[l.vertex_index].co
        q=l.normal;t=l.tangent
        u,w=mesh.uv_layers.active.data[l.index].uv
        key=(p.x,p.z,-p.y,q.x,q.z,-q.y,t.x,t.z,-t.y,-l.bitangent_sign,u,1-w)
        ids.append((unique.setdefault(key,len(unique)),))
    attrs={k:channel([a[start:end] for a in unique],ty) for k,start,end,ty in [('POSITION',0,3,'VEC3'),('NORMAL',3,6,'VEC3'),('TANGENT',6,10,'VEC4'),('TEXCOORD_0',10,12,'VEC2')]}
    primitive=dict(attributes=attrs,indices=channel(ids,'SCALAR',5125),material=0)
    imgs=[dict(name='T_S05_'+k,mimeType='image/png',bufferView=insert((out/f'T_S05_{k}.png').read_bytes())) for k in ('BC','N','ORM')]
    mat=dict(name='M_S05_Binding',pbrMetallicRoughness=dict(baseColorTexture={'index':0},metallicRoughnessTexture={'index':2}),normalTexture={'index':1},occlusionTexture={'index':2})
    meta=dict(asset=dict(version='2.0',generator='EIDOLON S05'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=label)],meshes=[dict(name=label,primitives=[primitive])],bufferViews=views,accessors=acc,images=imgs,textures=[dict(source=i) for i in range(3)],materials=[mat],buffers=[dict(byteLength=len(buf))])
    js=json.dumps(meta,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    buf.extend(b'\0'*(-len(buf)%4))
    path.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf)
    mesh.free_tangents()
for low in (False,True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    label=name+('_LOD1' if low else '')
    verts=[];faces=[];uvs=[]
    binding()
    sheets(-1);sheets(1)
    silk()
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(verts,[],faces)
    layer=mesh.uv_layers.new()
    for p,coords in zip(mesh.polygons,uvs):
        for i,c in zip(p.loop_indices,coords):layer.data[i].uv=c
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for e in bm.edges:
        assert e.is_manifold
        e.smooth=e.calc_face_angle()<.92
    for f in bm.faces:f.smooth=True
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    print(label,'triangles',len(mesh.polygons))
    obj=bpy.data.objects.new(label,mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials.new('M_S05_Binding'))
    glb(mesh,label,out/(label+'.glb'))
    bpy.ops.export_scene.fbx(filepath=str((out/(label+'.fbx')).resolve()),use_tspace=True,use_mesh_modifiers=False,object_types={'MESH'},bake_anim=False,add_leaf_bones=False)
