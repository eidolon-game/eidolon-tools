"""Non-destructive checks using disposable GLB copies. No test alters the kit."""
from pathlib import Path
import tempfile
import unittest
import shutil
import sys
import numpy as np
from oak_front_gate import audit,scan,front_mask,repeat
import threshold_assets as gl
from PIL import Image

ROOT,B=(Path(p).resolve() for p in sys.argv[1:])


class TestFront(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out=Path(temp.name)
        (self.out/'models').mkdir()
        shutil.copytree(B/'textures',self.out/'textures')
        self.p=self.out/'models'/gl.FILES['Leaf']
        self.d,self.c=gl.read(B/'models'/self.p.name)
        self.prim=self.d['meshes'][0]['primitives']

    def reject(self,reason):
        gl.write(self.p,self.d,self.c)
        with self.assertRaisesRegex(ValueError,reason):
            audit(ROOT,self.out)

    def change(self,key,width,func,part=-1):
        a=self.prim[part]['attributes'][key]
        j=self.d['accessors'][a]['bufferView']
        arr=np.frombuffer(self.c[j],'<f4').copy().reshape(-1,width)
        func(arr)
        self.c[j]=arr.tobytes()

    def test_delivery(self):
        stats=audit(ROOT,B)
        self.assertEqual(stats['B']['pairs'],80585)
        self.assertEqual(stats['B']['seams']['edges'],60)
        self.assertLess(stats['B']['seams']['jump_p50_p95_max'][1],2)
        self.assertLess(max(v['jump_p50_p95_max'][1] for v in stats['mips']),20)

    def test_control(self):
        _,_,parts,_=scan(ROOT/'input'/'models'/self.p.name)
        x=parts['M_OakWorn']
        with Image.open(ROOT/'input'/'textures'/'T_OakWorn_BC.jpg') as im:
            self.assertTrue(all(b['correlation']>.99 for b in repeat(x[front_mask(x)],np.asarray(im))['boards']))

    def test_missing_map(self):
        (self.out/'textures'/'T_VeyrOakFront_N.png').write_bytes(b'bad')
        self.reject('external texture')

    def test_wrong_role(self):
        self.d['materials'][-1]['normalTexture']['index']+=1
        self.reject('PBR roles')

    def test_iron(self):
        self.change('TANGENT',4,lambda a:a.__setitem__((0,3),-a[0,3]),1)
        self.reject('changed M_IronForged')

    def test_other_oak(self):
        self.change('TANGENT',4,lambda a:a.__setitem__((0,3),-a[0,3]),0)
        self.reject('other oak')

    def test_reflection(self):
        self.change('TEXCOORD_0',2,lambda a:a.__setitem__((slice(None),1),1-a[:,1]))
        self.reject('front tangent sign')

    def test_sign(self):
        self.change('TANGENT',4,lambda a:a.__setitem__((0,3),-a[0,3]))
        self.reject('front geometry or frame')

    def test_uv_wrap(self):
        self.change('TEXCOORD_0',2,lambda a:a.__setitem__((0,1),1.1))
        self.reject('atlas range')

    def test_shift(self):
        self.change('POSITION',3,lambda a:a.__setitem__((0,0),a[0,0]+.0001))
        self.reject('front geometry or frame')


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
