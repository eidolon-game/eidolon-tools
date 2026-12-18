"""Private temporary negative fixtures. Usage: python3 -B latch_tests.py ROOT CANDIDATE."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import numpy as np
from latch_gate import audit

ROOT,OUT=[Path(p).resolve() for p in sys.argv[1:]]
sys.path.append(str(ROOT/'offline'))
import threshold_assets as gl


class TestLatch(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)
        (self.out/'models').mkdir()
        self.p=self.out/'models'/gl.FILES['Leaf']
        shutil.copyfile(OUT/'models'/self.p.name,self.p)
        self.d,self.c=gl.read(self.p)

    def rejected(self):
        gl.write(self.p,self.d,self.c)
        with self.assertRaises(ValueError):
            audit(ROOT,self.out)

    def test_candidate(self):
        self.assertEqual(len(audit(ROOT,self.out)['new_iron']),6)

    def test_floating(self):
        _,old=gl.read(ROOT/'input'/'models'/self.p.name)
        self.c[0]=old[0]
        self.rejected()

    def test_mirrored_tangent(self):
        a,b,i=gl.iron(self.d,self.c)
        b[i[-1],11]*=-1
        self.c[a[3]['bufferView']]=b[:,8:].tobytes()
        self.rejected()

    def test_missing_normal(self):
        del self.d['materials'][1]['normalTexture']
        self.rejected()

    def test_mask(self):
        self.d['materials'][1]['occlusionTexture']['index']=0
        self.rejected()

    def test_scale(self):
        self.d['nodes'][0]['scale']=[.01]*3
        self.rejected()

    def test_broken_uv(self):
        a,b,i=gl.iron(self.d,self.c)
        b[i[-1],6:8]=0
        self.c[a[2]['bufferView']]=b[:,6:8].tobytes()
        self.rejected()

    def test_changed_hinge(self):
        a,b,i=gl.iron(self.d,self.c)
        b[0,6]+=.000001
        self.c[a[2]['bufferView']]=b[:,6:8].tobytes()
        self.rejected()


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
