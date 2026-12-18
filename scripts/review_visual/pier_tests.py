"""Tests for the isolated pier only. Negative controls never mutate input files."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import numpy as np

sys.dont_write_bytecode = True
import pier_tangents as mod

api, item, src = mod.inputs(*(Path(p).resolve() for p in sys.argv[1:3]))
candidate = mod.build(api, src)
xyz = np.array([[0., 0, 0], [1., 0, 0], [0., 1, 0]])
normal = np.array([[0., 0, 1]]*3)
tri = np.array([[0, 1, 2]])
uv = np.array([[0., 1], [1., 1], [0., 0]])


def corrupt(column, value):
    doc, buf = api.decode_glb(candidate)
    t = mod.array(doc, buf, len(doc['accessors'])-1, 'TANGENT')
    t[0, column] *= value
    return api.encode_glb(doc, buf)


class Pier(unittest.TestCase):
    def test_only_tangents(self):
        self.assertEqual(mod.build(api, src), candidate)
        report = mod.verify(api, src, candidate, item)
        self.assertEqual(report['added_binary_bytes'], 576)
        self.assertEqual(report['before']['missing'], 3)
        self.assertEqual(report['after']['tangent'], 3)
        self.assertEqual(report['after']['status'], 'PASS')
        self.assertEqual(len(report['sign']), 3)
        for sign in report['sign'].values():
            self.assertEqual(sign, dict(positive=18, negative=18))

    def test_mirrored_charts(self):
        for axis, expected in [(None, [1,0,0,1]), (0, [-1,0,0,-1]), (1, [1,0,0,-1])]:
            chart = uv.copy()
            if axis is not None:
                chart[:, axis] = 1-chart[:, axis]
            out = mod.frame(xyz, normal, chart, tri)
            np.testing.assert_array_equal(out, [expected]*3)

    def test_degeneracy(self):
        for bad in (np.zeros_like(uv), uv*[1,1e-9]):
            with self.assertRaisesRegex(ValueError, 'degenerate UV'):
                mod.frame(xyz, normal, bad, tri)
        with self.assertRaisesRegex(ValueError, 'degenerate face'):
            mod.frame(xyz*0, normal, uv, tri)
        with self.assertRaisesRegex(ValueError, 'split corners'):
            mod.frame(xyz, normal, uv, np.array([[0, 0, 1]]))
        with self.assertRaisesRegex(ValueError, 'flat shading'):
            mod.frame(xyz, -normal, uv, tri)
        with self.assertRaisesRegex(ValueError, 'attribute layout'):
            mod.frame(xyz, normal, np.full_like(uv, np.nan), tri)

    def test_orientation_not_just_length(self):
        for col, reason in [(3, 'orientation'), (1, 'direction')]:
            wrong = corrupt(col, -1)
            doc, data = api.decode_glb(wrong)
            # A unit-length, orthogonal frame can still point in the wrong direction.
            self.assertEqual(mod.r7.inspect(doc, data, item['size_m'], 128, item['collision_boxes'])['status'], 'PASS')
            with self.assertRaisesRegex(ValueError, reason):
                mod.verify(api, src, wrong, item)

    def test_preservation(self):
        doc, data = api.decode_glb(candidate)
        doc['materials'][0]['normalTexture']['scale'] = .5
        with self.assertRaisesRegex(ValueError, 'original JSON'):
            mod.verify(api, src, api.encode_glb(doc, data), item)
        data[12] ^= 1
        with self.assertRaisesRegex(ValueError, 'original binary'):
            mod.verify(api, src, api.encode_glb(doc, data), item)
        with self.assertRaisesRegex(ValueError, 'existing frames'):
            mod.build(api, candidate)

    @unittest.skipUnless('--blender' in sys.argv, 'optional independent importer control')
    def test_blender_rejects_flipped_sign(self):
        with TemporaryDirectory() as tmp:
            bad = Path(tmp)/'bad.glb'
            bad.write_bytes(corrupt(3, -1))
            proc = subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1',
                                   '-P', str(Path(__file__).with_name('pier_blender.py').resolve()), '--',
                                   str(Path(sys.argv[2])/item['glb']), str(bad), str(Path(tmp)/'out')],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('ValueError: bitangent sign mismatch', proc.stdout)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]], verbosity=2)
