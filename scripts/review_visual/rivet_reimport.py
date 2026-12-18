"""Reimport static GLB and FBX, measure true mesh contacts and replay the clip."""
import sys
import json
from pathlib import Path
from types import SimpleNamespace
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from rivet_model import basis,LEAF,CLIP
from veyr_fbx import geometry,load_fbx,compare,fbx_header,NAMES,check,sweep,AXIS
from latch_build import digest
import endgrain_finish as r19


def contact(ref,level):
    # Work in the reimported mesh. Intersections should be confined to
    # each head's own mounting strip. Ignore no other geometry in the leaf.
    xyz=(ref[0].reshape(-1,3,3)+AXIS)*1000
    def tree(tri):
        points=tri.reshape(-1,3)
        return BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)
    plates=[]
    caps=[]
    for z in (400,1900):
        edge=(abs(xyz[:,:,0]+614)<1.2)|(abs(xyz[:,:,0]-304)<1.2)
        band=np.all(edge&(abs(xyz[:,:,2]-z)<28)&(abs(xyz[:,:,1]+94)<3.4),axis=1)
        check(band.sum()==44,'strap')
        plates.append(band)
        for cx in (-520,-335,-150,35,220):
            inside=np.all((abs(xyz[:,:,0]-cx)<8)&(abs(xyz[:,:,2]-z)<8)&(xyz[:,:,1]<-96.),axis=1)
            check(int(inside.sum())==[28,240,48][level],'heads')
            caps.append(inside)
    found=[]
    for i,cap in enumerate(caps):
        obj=tree(xyz[cap])
        plate=plates[i//5]
        pairs=obj.overlap(tree(xyz[plate]))
        check(bool(pairs)==bool(level),'unexpected strap contact')
        check(not obj.overlap(tree(xyz[~(plate|cap)])),'other intersection')
        found.append(len(pairs))
    return dict(seated=sum(n>0 for n in found),pairs=found,other_intersections=0)


def verify(root,out,level):
    gl,lab=r19.imports(root)
    src=root/'input'/'models'
    models=out/'models'
    leaf=gl.FILES['Leaf']
    gl.read(src/leaf,LEAF)
    check(digest(src/r19.CLIP)==CLIP,'A clip')
    _,frame=load_fbx(src/(NAMES[0]+'.fbx'))
    _,boxes=load_fbx(src/(NAMES[1]+'.fbx'))
    d,c=gl.read(models/leaf)
    _,v,t=gl.iron(d,c)
    supplied=v[t][:,:,8:]
    recalculated=basis(gl,lab,models/leaf)
    err=float(np.linalg.norm(supplied[:,:,:3]-recalculated[:,:,:3],axis=2).max())
    check(err<.001 and np.array_equal(supplied[:,:,3],recalculated[:,:,3]),'Mikk')
    lab.reset()
    ref=geometry(lab.load(models/leaf))
    mesh,proxy=load_fbx(models/(NAMES[1]+'.fbx'))
    result=compare(ref,mesh)
    seats=contact(ref,level)
    fbx_seats=contact(geometry(mesh),level)
    check(np.max(abs(boxes-proxy))<1e-6,'proxy drift')
    units=fbx_header(models/(NAMES[1]+'.fbx'))
    for ext in ('.glb','.fbx'):
        name=NAMES[0]+ext
        check(digest(src/name)==digest(models/name),'frame changed')
    f=gl.read(models/r19.CLIP)
    a=gl.read(src/r19.CLIP)
    check(f[0]['nodes']==a[0]['nodes'] and f[0]['animations']==a[0]['animations']
          and f[1][-2:]==a[1][-2:],'clip keys')
    check(f[1][-2-len(c):-2]==c,'clip leaf')
    for im in d['images']:
        tex=out/'textures'/(im['name']+'.jpg')
        check(tex.read_bytes()==c[im['bufferView']],'external map')
    lab.opt=SimpleNamespace(candidate=models,quick=True)
    clip=lab.animate()
    motion=sweep(frame,proxy[0])
    check(motion['continuous_lower_mm']>0,'overlap')
    return dict(glb_contacts=seats,fbx_contacts=fbx_seats,fbx=result,fbx_units=units,proxy=motion,
                clip=clip,iron_corners=int(t.size),mikk_error=err,sign_mismatch=0)


if __name__=='__main__':
    root,close,light=(Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:])
    report=dict(blender=bpy.app.version_string,unreal='NOT_RUN')
    for level,model in enumerate([root/'input',close,light]):
        report['ABC'[level]]=verify(root,model,level)
    print('R22_CHECK '+json.dumps(report,sort_keys=True,allow_nan=False))
