"""Contract checks and mutations. Run with R15 followed by the proposed derivative."""
from pathlib import Path
import struct
import sys
import unittest
import numpy as np
from iron_verify import compare, shell, views, validate_unchanged, array

A, B = (Path(s).read_bytes() for s in sys.argv[1:])
del sys.argv[1:]


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = compare(A, B)

    def test_scoped(self):
        r = self.report
        self.assertEqual(r["A"]["gate"]["all_materials"]["status"], "BLOCK")
        self.assertEqual(r["B"]["gate"]["all_materials"]["status"], "REVIEW")
        self.assertEqual(r["B"]["gate"]["bands_only"]["status"], "PASS")
        self.assertEqual(r["A"]["gate"]["oak_only"], r["B"]["gate"]["oak_only"])
        self.assertEqual(r["A"]["other_stretch"], r["B"]["other_stretch"])

    def test_topology(self):
        for row in self.report["B"]["bands"].values():
            self.assertEqual(row["euler"], 0)
            self.assertGreater(row["volume_m3"], 0)
            self.assertEqual(row["triangles"], 2016)
            self.assertEqual(row["stretched"], 0)

    def test_reversed_whole(self):
        d, b = views(B)
        p = d["meshes"][2]["primitives"][0]
        tri = array(d, b, p["indices"], "indices").reshape(-1, 3)
        pts = array(d, b, p["attributes"]["POSITION"], "POSITION").astype(float)
        self.assertLess(shell(pts, tri[:, ::-1])["volume_m3"], 0)
        with self.assertRaisesRegex(ValueError, "edge"):
            shell(pts, tri[1:])
        t = tri.copy()
        t[0] = t[0, ::-1]
        with self.assertRaisesRegex(ValueError, "edge"):
            shell(pts, t)

    def test_oak_drift(self):
        data = bytearray(B)
        doc, _ = views(data)
        offset = 28+struct.unpack_from("<I", data, 12)[0]
        data[offset+doc["bufferViews"][2]["byteOffset"]] ^= 1
        with self.assertRaisesRegex(ValueError, "unrelated"):
            validate_unchanged(A, data)

    def test_changed_input(self):
        with self.assertRaisesRegex(ValueError, "R15 pin"):
            compare(B, A)

    def test_invalid_basis(self):
        raw = bytearray(B)
        doc, data = views(raw)
        p = doc["meshes"][3]["primitives"][0]
        t = array(doc, data, p["attributes"]["TANGENT"], "TANGENT")
        t[0, 3] = 0
        with self.assertRaisesRegex(ValueError, "tangent"):
            compare(A, raw)

    def test_zero_uv(self):
        raw = bytearray(B)
        doc, data = views(raw)
        p = doc["meshes"][2]["primitives"][0]
        t = array(doc, data, p["attributes"]["TEXCOORD_0"], "TEXCOORD_0")
        t[:] = 0
        with self.assertRaisesRegex(ValueError, "singular"):
            compare(A, raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
