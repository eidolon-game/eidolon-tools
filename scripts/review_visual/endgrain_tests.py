"""Private mutation tests. Run on a copy extracted outside the repositories."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import numpy as np
from endgrain_gate import audit
from threshold_assets import read, write, iron, FILES

ROOT,FIX,FINAL=(Path(p).resolve() for p in sys.argv[1:])


class TestEndgrain(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)
        (self.out/'models').mkdir()
        shutil.copytree(FINAL/'textures',self.out/'textures')
        self.p=self.out/'models'/FILES['Leaf']
        self.d,self.c=read(FINAL/'models'/FILES['Leaf'])
        self.bar=self.d['meshes'][0]['primitives'][-1]

    def reject(self,reason):
        write(self.p,self.d,self.c)
        with self.assertRaisesRegex(ValueError,reason):
            audit(ROOT,FIX,self.out)

    def test_delivery(self):
        stats=audit(ROOT,FIX,FINAL)
        self.assertEqual(stats['triangles'],4496)
        self.assertEqual(stats['B']['seams']['samples'],612)
        self.assertLess(stats['B']['seams']['delta_p50_p95_max'][1],stats['A']['seams']['delta_p50_p95_max'][1])

    def test_reject_original_sign(self):
        with self.assertRaisesRegex(ValueError,'iron tangent sign'):
            audit(ROOT,ROOT/'input',FINAL)

    def test_single_iron_sign(self):
        a,b,tri=iron(self.d,self.c)
        b[tri[-1,0],11]*=-1
        self.c[a[3]['bufferView']]=b[:,8:].tobytes()
        self.reject('iron tangent sign')

    def test_occlusion(self):
        self.d['materials'][-1]['occlusionTexture']['index']=0
        self.reject('AO slot')

    def test_normal(self):
        self.d['materials'][-1]['normalTexture']['index']=0
        self.reject('texture role')

    def test_map_payload(self):
        (self.out/'textures'/'T_VeyrOakBar_BC.png').write_bytes(b'bad')
        self.reject('external map')

    def mutate(self,role,width):
        idx=self.d['accessors'][self.bar['attributes'][role]]['bufferView']
        return idx,np.frombuffer(self.c[idx],'<f4').copy().reshape(-1,width)

    def test_displaced_vertex(self):
        i,v=self.mutate('POSITION',3)
        v[0,2]+=.0002
        self.c[i]=v.tobytes()
        self.reject('corner change')

    def test_stretched(self):
        i,v=self.mutate('TEXCOORD_0',2)
        v[:,1]*=.05
        self.c[i]=v.tobytes()
        self.reject('UV singular or stretched')

    def test_overlapping_ends(self):
        i,v=self.mutate('TEXCOORD_0',2)
        v[(v[:,0]>.90)&(v[:,1]>.25),1]-=131/512
        self.c[i]=v.tobytes()
        self.reject('atlas separation')

    def test_bar_w(self):
        i,v=self.mutate('TANGENT',4)
        v[3,3]*=-1
        self.c[i]=v.tobytes()
        self.reject('oak basis')


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
