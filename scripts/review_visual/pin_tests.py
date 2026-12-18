"""Standard-library test runner. Requires NumPy and Pillow like R7."""
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from pin_verify import array, compare, hull, read, separation, views

A, B, D = [Path(p).read_bytes() for p in sys.argv[1:4]]
CAM = json.loads(Path(sys.argv[4]).read_text())
del sys.argv[1:]


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = compare(A, B, D, CAM)

    def test_gate(self):
        for label, count, status in [("A", 31416, "REVIEW"), ("B", 24472, "PASS"),
                                     ("distance", 23800, "PASS")]:
            g = self.info[label]["gate"]
            self.assertEqual(g["status"], status)
            self.assertEqual(g["triangles"], count)
            self.assertEqual(g["tangent"], 15)

    def test_wrong_input(self):
        with self.assertRaisesRegex(ValueError, "R16 pin"):
            compare(B, A, D, CAM)

    def test_unrelated_uv(self):
        data = bytearray(B)
        doc, buf = views(data)
        uv = array(doc, buf, 2, "TEXCOORD_0")
        uv[:, 0] += .02
        with self.assertRaisesRegex(ValueError, "unrelated"):
            compare(A, data, D, CAM)

    def test_pin_flip(self):
        data = bytearray(B)
        doc, buf = views(data)
        p = doc["meshes"][5]["primitives"][0]
        tri = array(doc, buf, p["indices"], "indices").reshape(-1, 3)
        tri[:] = tri[:, ::-1].copy()
        with self.assertRaisesRegex(ValueError, "shell"):
            read(data)

    def test_coincident(self):
        x = hull(np.array([[0, 0], [1, 1], [1, 0], [0, 1], [.5, .5]]))
        self.assertEqual(len(x), 4)
        self.assertAlmostEqual(separation(x, x), 0)
        self.assertAlmostEqual(separation(x, x+[3, 4]), 5)
        self.assertAlmostEqual(separation(x*.5+.25, x), 0)
        with self.assertRaisesRegex(ValueError, "degenerate hull"):
            hull(np.zeros((3, 2)))

    def test_lod(self):
        result = self.info["projections_1920x1080"]
        self.assertEqual(len(result["detail"]), 2)
        self.assertTrue(all(v["envelope_delta_px"] > 10 for v in result["detail"].values()))
        self.assertTrue(all(v["envelope_delta_px"] < .8 for v in result["orbit"].values()))

    def test_lod_too_near(self):
        camera = {"views": {"orbit": [[-5.5, -1.5, 3.83], [0, 0, 3.83], 18]}}
        with self.assertRaisesRegex(ValueError, "orbit LOD"):
            compare(A, B, D, camera)


if __name__ == "__main__":
    unittest.main(verbosity=2)
