"""Mutation tests on disposable copies of the GLB."""
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
from gate_studs_audit import audit,NAME
from gate_studs_fit import fit
from threshold_assets import read,write

ROOT,MODEL=[Path(s).resolve() for s in sys.argv[1:]]


class Gate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        (self.folder/'models').mkdir()
        self.path=self.folder/'models'/NAME
        self.d,self.b=read(MODEL/'models'/NAME)
        p=self.d['meshes'][0]['primitives'][2]
        self.k=self.d['accessors'][p['attributes']['POSITION']]['bufferView']
        self.v=np.frombuffer(self.b[self.k],'<f4').copy().reshape(-1,3)
        self.stud=(abs(self.v[:,0]-.223)<.017)&(abs(self.v[:,1]-.75)<.017)&(self.v[:,2]>0)

    def rejected(self,why):
        self.b[self.k]=self.v.tobytes()
        write(self.path,self.d,self.b)
        with self.assertRaisesRegex(ValueError,why):
            audit(ROOT,self.folder)

    def test_delivery(self):
        self.assertEqual(audit(ROOT,MODEL)['changed_vertices'],480)
        self.assertEqual(fit(ROOT,MODEL)['open_box_aperture_cm'],[150,240])

    def test_original(self):
        with self.assertRaisesRegex(ValueError,'row spacing'):
            audit(ROOT,ROOT/'input')

    def test_back_on_crack(self):
        self.v[self.stud,0]+=.0245
        self.rejected('row spacing')

    def test_floating(self):
        self.v[self.stud,2]+=.004
        self.rejected('depth')

    def test_single_corner(self):
        self.v[np.flatnonzero(self.stud)[0],2]-=.001
        self.rejected('nonrigid')

    def test_wrong_z(self):
        self.v[self.stud,1]-=.002
        self.rejected('nonrigid')

    def test_hardware(self):
        self.v[0,0]-=.004
        self.rejected('outside')

    def test_map(self):
        self.b[self.d['images'][1]['bufferView']]=self.b[self.d['images'][0]['bufferView']]
        self.rejected('GLB metadata|changed stream')

    def test_scale(self):
        self.d['nodes'][0]['scale']=[.25,2.4,1.5]
        self.rejected('GLB metadata')


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
