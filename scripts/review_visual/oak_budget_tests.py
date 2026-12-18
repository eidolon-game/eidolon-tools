"""Private R24 control tests, all mutations in memory."""
from pathlib import Path
import unittest
import sys
import numpy as np
from oak_budget import integrate
from oak_budget_gate import compare_streams,read_maps,audit,FILES,TARGET,mip_bytes
from threshold_assets import read
from oak_front import PREFIX
from oak_front_gate import repeat,scan,LABEL
from PIL import Image

BASE,B=(Path(p).resolve() for p in sys.argv[1:])


class TestBudget(unittest.TestCase):
    def setUp(self):
        leaf=Path('models')/FILES['Leaf']
        self.a,self.x=read(BASE/leaf)
        self.b,self.y=read(B/leaf)

    def rejected(self):
        with self.assertRaisesRegex(ValueError,'non-target|GLB contract'):
            compare_streams(self.a,self.x,self.b,self.y)

    def test_delivery(self):
        stats=audit(BASE,B)
        self.assertEqual(stats['B']['pairs'],80585)
        self.assertEqual(stats['B']['seams']['edges'],60)
        # Compare with R23 already sampled one quarter as densely along U.
        self.assertLess(stats['B']['seams']['jump_p50_p95_max'][1],5.30)
        self.assertLess(stats['B']['assumed_block_bytes_all_mips'],8.01*2**20)

    def test_linear_bc(self):
        p=np.array([[[0]*3,[255]*3]*2],dtype='u1')
        np.testing.assert_array_equal(integrate('BC',p),np.full((1,1,3),188))

    def test_rms_orm(self):
        p=np.array([[[0,0,0],[255,255,0]]*2],dtype='u1')
        np.testing.assert_array_equal(integrate('ORM',p),[[[128,180,0]]])

    def test_normals(self):
        p=np.array([[[255,128,255],[0,127,255]]*2],dtype='u1')
        np.testing.assert_array_equal(integrate('N',p),[[[128,128,255]]])
        with self.assertRaisesRegex(ValueError,'zero normal'):
            integrate('N',np.array([[[0,0,0],[255,255,255]]*2],dtype='u1'))

    def test_one_texel_tail(self):
        self.assertEqual(mip_bytes(1,1),48)
        self.assertEqual(mip_bytes(2,1),96)

    def test_unmodified_fails(self):
        with self.assertRaisesRegex(ValueError,'missing change'):
            compare_streams(self.a,self.x,self.a,self.x)

    def test_roles(self):
        self.b['materials'][-1]['normalTexture']['index']+=1
        self.rejected()
        with self.assertRaisesRegex(ValueError,'PBR roles'):
            read_maps(self.b,self.y,B,TARGET)

    def test_dimensions(self):
        with self.assertRaisesRegex(ValueError,'PNG'):
            read_maps(self.a,self.x,BASE,TARGET)

    def test_original_map(self):
        j=self.b['images'][0]['bufferView']
        self.y[j]=self.y[j][::-1]
        self.rejected()

    def change(self,key):
        i=self.b['meshes'][0]['primitives'][-1]['attributes'][key]
        j=self.b['accessors'][i]['bufferView']
        p=np.frombuffer(self.y[j],'<f4').copy()
        p[-1]*=-1
        self.y[j]=p.tobytes()
        self.rejected()

    def test_sign(self):
        self.change('TANGENT')

    def test_position(self):
        self.change('POSITION')

    def test_uv(self):
        self.change('TEXCOORD_0')

    def test_footprint(self):
        _,_,parts,_=scan(B/'models'/FILES['Leaf'])
        with Image.open(B/'textures'/(PREFIX+'BC.png')) as im:
            data=np.asarray(im)
        with self.assertRaisesRegex(ValueError,'front distortion'):
            repeat(parts[LABEL],data)
        with self.assertRaisesRegex(ValueError,'front distortion'):
            repeat(parts[LABEL],data[:,::2],max_ratio=4)


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
