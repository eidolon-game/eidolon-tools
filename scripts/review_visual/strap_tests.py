"""Mutation tests on disposable copies of the GLB and texture directory."""
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
import numpy as np
from strap_gate import audit, survey
import threshold_assets as gl

ROOT,VARIANT=(Path(s).resolve() for s in sys.argv[1:])


class TestStraps(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out=Path(temp.name)
        (self.out/'models').mkdir()
        shutil.copytree(VARIANT/'textures',self.out/'textures')
        self.p=self.out/'models'/gl.FILES['Leaf']
        self.d,self.c=gl.read(VARIANT/'models'/self.p.name)
        self.acc,self.v,self.t=gl.iron(self.d,self.c)
        self.ix=np.concatenate(survey(self.v[self.t]))
        self.ids=np.unique(self.t[self.ix])

    def reject(self,reason):
        for a,col in zip(self.acc,np.split(self.v,[3,6,8],axis=1)):
            self.c[a['bufferView']]=col.tobytes()
        gl.write(self.p,self.d,self.c)
        with self.assertRaisesRegex(ValueError,reason):
            audit(ROOT,self.out)

    def test_delivery(self):
        report=audit(ROOT,VARIANT)
        self.assertEqual(report['affected_faces'],88)
        self.assertEqual(report['B']['findings'],['UV_SPREAD'])
        self.assertEqual(report['B']['straps']['seams']['samples'],4753)

    def test_original(self):
        with self.assertRaisesRegex(ValueError,'stretch'):
            audit(ROOT,ROOT/'input')

    def test_area(self):
        self.v[self.ids,6:8]*=.5
        self.reject('repeat')

    def test_stretched(self):
        self.v[self.ids,6]*=10.
        self.reject('stretch')

    def test_sign(self):
        self.v[self.ids[0],11]*=-1
        self.reject('tangent sign')

    def test_reflection(self):
        self.v[self.ids,7]*=-1
        self.reject('UV winding')

    def test_degenerate(self):
        self.v[self.ids,7]=0
        self.reject('UV winding')

    def test_iron_elsewhere(self):
        i=np.setdiff1d(np.arange(len(self.v)),self.ids)[0]
        self.v[i,7]+=.001
        self.reject('unrelated iron')

    def test_shift(self):
        self.v[self.ids,0]+=.0001
        self.reject('iron geometry')

    def test_map(self):
        (self.out/'textures'/'T_IronForged_ORM.jpg').write_bytes(b'invalid')
        self.reject('external map')

    def test_material(self):
        self.d['materials'][0]['name']='other'
        self.reject('other channels or materials')


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
