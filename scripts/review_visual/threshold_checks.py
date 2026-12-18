"""Reproducibility, material isolation and negative controls for R10."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import subprocess
import unittest
import numpy as np
import threshold_assets as a

source,base,detail=(Path(p).resolve() for p in sys.argv[1:4])


def payload(doc,parts,idx):
    return parts[doc['accessors'][idx]['bufferView']]


def compare(A,B,oak=False):
    d,b=A
    g,c=B
    for key in ('nodes','scenes','meshes','materials','textures','samplers'):
        if d[key]!=g[key]:
            raise ValueError('contract')
    for i,img in enumerate(d['images']):
        changed=b[img['bufferView']]!=c[g['images'][i]['bufferView']]
        if changed != (oak and img['name'].startswith('T_OakWorn_')):
            raise ValueError('unexpected image')
    for prim in d['meshes'][0]['primitives']:
        if not oak and d['materials'][prim['material']]['name']=='M_IronForged':
            continue
        for idx in [prim['indices'],*prim['attributes'].values()]:
            if payload(d,b,idx)!=payload(g,c,idx):
                raise ValueError('unexpected geometry')


class Mechanics(unittest.TestCase):
    def test_isolation(self):
        for kind in ('Frame','Leaf'):
            name=a.FILES[kind]
            A=a.read(source/name,a.PINS[kind])
            B=a.read(base/name)
            C=a.read(detail/name)
            compare(A,B)
            compare(B,C,oak=True)
            C[0]['nodes'][0]['translation']=[.01,0,0]
            with self.assertRaisesRegex(ValueError,'contract'):
                compare(B,C,oak=True)
            B[1][B[0]['images'][0]['bufferView']]=bytes(10)
            with self.assertRaisesRegex(ValueError,'image'):
                compare(A,B)

    def test_regeneration(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            for k in ('Frame','Leaf'):
                a.build(source/a.FILES[k],out/a.FILES[k],k)
            a.preview(out)
            for path in out.glob('*.glb'):
                self.assertEqual(path.read_bytes(),(base/path.name).read_bytes())

    def test_bearing(self):
        # A horizontal section through the knuckle is an open bore around the pin.
        for z in a.LEVELS:
            rows=a.generated(np.array([0,0,z]),True)
            xyz=rows[:,[0,2,1]]*[1,-1,1]
            tris=xyz.reshape(-1,3,3)
            xy=tris[:640,:,:2]
            # Distance from axis to closest point of each edge of the bore.
            delta=np.roll(xy,-1,axis=1)-xy
            t=np.clip(-np.sum(xy*delta,axis=2)/np.maximum(np.sum(delta**2,axis=2),1e-20),0,1)
            min_rad=np.linalg.norm(xy+t[:,:,None]*delta,axis=2).min()
            self.assertGreater(min_rad,.00575)
            pin=a.generated(np.array([0,0,z]),False)
            shaft=pin[(pin[:,1]>z-.0085)&(pin[:,1]<z+.043)]
            self.assertTrue(np.any(np.isclose(np.linalg.norm(shaft[:,[0,2]],axis=1),.00465)))
            self.assertGreater(min_rad-.00465,.0011)

    def test_new_faces(self):
        for leaf in (False,True):
            rows=a.generated(np.zeros(3),leaf)
            self.assertTrue(np.isfinite(rows).all())
            p,n,uv,t=np.split(rows,[3,6,8],axis=1)
            self.assertTrue(np.allclose(np.linalg.norm(n,axis=1),1))
            self.assertTrue(np.allclose(np.linalg.norm(t[:,:3],axis=1),1))
            self.assertTrue((abs((t[:,:3]*n).sum(1))<1e-5).all())
            tri=p.reshape(-1,3,3)
            edges=tri[:,1:]-tri[:,:1]
            norms=np.cross(edges[:,0],edges[:,1])
            self.assertTrue((np.sum(norms*n[::3],axis=1)>1e-12).all())
            uv=uv.reshape(-1,3,2)
            self.assertTrue((np.linalg.det(uv[:,1:]-uv[:,:1])<0).all())

    def test_safety(self):
        def forbidden(dst,why):
            p=subprocess.run([sys.executable,'-B',a.__file__,source,dst],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn(why,p.stderr)
        forbidden(base,'new external output')
        forbidden(source/'candidate','new external output')
        with self.assertRaisesRegex(ValueError,'input drift'):
            a.read(base/a.FILES['Leaf'],a.PINS['Leaf'])


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
