"""Run offline. Altered GLBs exist in memory only."""
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
import slice_gate as g

cloud, kit, review = [Path(a).resolve() for a in sys.argv[1:]]
api, checker = g.tools(cloud)
records = g.json.loads(g.pinned(kit/'manifest.json', g.KIT))
item = next(r for r in records['assets'] if r['id']=='env_asset_dorm_bunk')
fine = (cloud/'previews/art-fidelity/valdris'/Path(g.SWORD).name).read_bytes()
base = g.pinned(review/g.SWORD, g.PBR)


def inspect(raw, edit=None):
    doc, data = api.decode_glb(raw)
    if edit:
        edit(doc, data, doc['meshes'][0]['primitives'][0]['attributes'])
    return g.inspect(doc, data, None, 256 if raw == fine else 1024)


class Review(unittest.TestCase):
    def test_cap_only(self):
        before = inspect(base)
        self.assertEqual(len(before['flat']), 6)
        self.assertEqual(before['status'], 'BLOCK')
        result = g.repair(api, base)
        self.assertEqual(g.repair(api, base), result)
        doc, a = api.decode_glb(base)
        meta, b = api.decode_glb(result)
        self.assertEqual(doc, meta)
        self.assertEqual(len(a), len(b))
        uv = doc['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0']
        x = g.array(doc, a, uv, 'TEXCOORD_0')
        y = g.array(doc, b, uv, 'TEXCOORD_0')
        self.assertEqual(set(g.np.where(x[:,0]!=y[:,0])[0]), {0,3,5,6,8,11,13,14})
        y[:,0] = x[:,0]
        self.assertEqual(a, b)
        self.assertEqual(inspect(result)['flat'], [])
        self.assertEqual(inspect(result)['missing'], 18)

    def test_refined(self):
        result = inspect(fine)
        self.assertEqual((result['tangent'], result['missing'], result['flat']), (24, 0, []))
        self.assertEqual(result['envelope_cm'][0], 24.571)
        self.assertIn('UV_SPREAD', result['findings'])

    def test_corrupt_channels(self):
        for attr, col, value, reason in [('TANGENT', 3, 0, 'tangent'), ('NORMAL', 0, 4, 'normal length'),
                                         ('TEXCOORD_0', 1, float('nan'), 'non-finite')]:
            def edit(doc, data, attrs):
                g.array(doc, data, attrs[attr], attr)[0, col] = value
            with self.subTest(attr=attr), self.assertRaisesRegex(ValueError, reason):
                inspect(fine, edit)

    def test_missing_map(self):
        with self.assertRaisesRegex(ValueError, 'missing PBR'):
            inspect(fine, lambda d,b,a: d['materials'][0].pop('normalTexture'))
        with self.assertRaisesRegex(ValueError, 'embedded maps'):
            inspect(fine, lambda d,b,a: d['images'][0].pop('bufferView'))

    def test_metre_error(self):
        def scale(doc, data, attrs):
            doc['nodes'][0]['scale'] = [100]*3
        with self.assertRaisesRegex(ValueError, 'sword length'):
            inspect(fine, scale)

    def test_collision(self):
        raw = (kit/item['collision_glb']).read_bytes()
        doc, data = api.decode_glb(raw)
        def check():
            return g.inspect(doc, data, item['size_m'], None, item['collision_boxes'], 'dorm_bunk')
        self.assertEqual(check()['status'], 'PASS')
        doc['nodes'][1]['matrix'][12] += .01
        with self.assertRaisesRegex(ValueError, 'collision box'):
            check()
        doc, data = api.decode_glb((kit/item['glb']).read_bytes())
        with self.assertRaisesRegex(ValueError, 'collision contains render'):
            check()

    def test_bad_surface(self):
        def parallel(doc, data, attrs):
            g.array(doc, data, attrs['TANGENT'], 'TANGENT')[0,:3] = g.array(doc, data, attrs['NORMAL'], 'NORMAL')[0]
        with self.assertRaisesRegex(ValueError, 'invalid tangent'):
            inspect(fine, parallel)
        with self.assertRaisesRegex(ValueError, 'missing normals'):
            inspect(fine, lambda d,b,a: a.pop('NORMAL'))
        with self.assertRaisesRegex(ValueError, 'collision in visible'):
            inspect(fine, lambda d,b,a: d['nodes'][0].update(name='UCX_accidental'))

    def test_repair_lock(self):
        with self.assertRaisesRegex(ValueError, 'wrong PBR revision'):
            g.repair(api, fine)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]], verbosity=2)
