"""Mutation tests on temporary copies of the reimportable assets."""
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
import numpy as np
import threshold_assets as gl
from rivet_gate import audit,closed

ROOT,CLOSE,LIGHT=(Path(s).resolve() for s in sys.argv[1:])


class TestRivet(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out=Path(temp.name)
        (self.out/'models').mkdir()
        shutil.copytree(CLOSE/'textures',self.out/'textures')
        self.p=self.out/'models'/gl.FILES['Leaf']
        self.d,self.c=gl.read(CLOSE/'models'/self.p.name)
        self.acc,self.v,self.t=gl.iron(self.d,self.c)
        self.ids=np.unique(self.t[-240:])

    def reject(self,reason):
        for a,col in zip(self.acc,np.split(self.v,[3,6,8],axis=1)):
            self.c[a['bufferView']]=col.tobytes()
        gl.write(self.p,self.d,self.c)
        with self.assertRaisesRegex(ValueError,reason):
            audit(ROOT,self.out,LIGHT)

    def test_delivery(self):
        report=audit(ROOT,CLOSE,LIGHT)
        self.assertEqual(report['B']['triangles'],6616)
        self.assertEqual(report['C']['triangles'],4696)
        self.assertGreater(report['switch_px_1080p_90deg']['300'],2)
        for tag in 'BC':
            self.assertEqual(report[tag]['other_iron'],3232)
            self.assertTrue(all(s['gap_max_mm']<0 for s in report[tag]['seats']))

    def test_air(self):
        self.v[self.ids,2]+=.00045
        self.reject('seat')

    def test_buried(self):
        self.v[self.ids,2]-=.0003
        self.reject('seat')

    def test_overhang(self):
        self.v[self.ids,1]=1.9+(self.v[self.ids,1]-1.9)*1.25
        self.reject('overhang')

    def test_open(self):
        with self.assertRaisesRegex(ValueError,'open shell'):
            closed(self.v[self.t[-239:],:3])

    def test_nonplanar(self):
        j=self.ids[self.v[self.ids,2].argmin()]
        p=self.v[j,:3]
        self.v[np.all(self.v[:,:3]==p,axis=1),2]+=.00001
        self.reject('flat seat')

    def test_tangent(self):
        self.v[self.ids[0],11]*=-1
        self.reject('tangent sign')

    def test_iron_elsewhere(self):
        self.v[self.t[0,0],7]+=.000001
        self.reject('other iron')

    def test_map(self):
        (self.out/'textures'/'T_IronForged_ORM.jpg').write_bytes(b'invalid')
        self.reject('external map')

    def test_material(self):
        self.d['materials'][0]['name']='other'
        self.reject('material or other geometry')

    def test_swapped_levels(self):
        with self.assertRaisesRegex(ValueError,'head isolation'):
            audit(ROOT,LIGHT,CLOSE)


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
