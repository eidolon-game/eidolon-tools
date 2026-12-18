"""Regression and negative controls for just the review specimen. No engine dependency."""
import json
from pathlib import Path
import struct
import sys
import unittest
import numpy as np
from timber_uv import WOOD, derive, geometry, lattice, remap, views, jacobian

SRC = Path(sys.argv.pop(1)).read_bytes()


class TimberTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.report = derive(SRC)
        cls.doc, cls.original = views(SRC)
        _, cls.variant = views(cls.out)

    def test_repeat(self):
        data, stats = derive(SRC)
        self.assertEqual(self.out, data)
        self.assertEqual(self.report, stats)

    def test_preservation(self):
        # Restore just the five accessor spans. The rest of the binary must match exactly.
        restored = bytearray(self.out)
        base = 28+struct.unpack_from("<I", SRC, 12)[0]
        self.assertEqual(restored[:base], SRC[:base])
        for i in WOOD:
            x, src, tri = geometry(self.doc, self.original, i)
            _, dst, _ = geometry(self.doc, self.variant, i)
            grid, side = lattice(x, src, tri, WOOD[i][0])
            self.assertTrue(np.array_equal(src[tri[~side]], dst[tri[~side]]))
            self.assertTrue(np.allclose(dst[grid[:, -1]]-dst[grid[:, 0]], [1, 0],
                                        rtol=0, atol=1e-6))
            primitive, = self.doc["meshes"][i]["primitives"]
            index = primitive["attributes"]["TEXCOORD_0"]
            v = self.doc["bufferViews"][self.doc["accessors"][index]["bufferView"]]
            start = base + v["byteOffset"]
            end = start + v["byteLength"]
            restored[start:end] = SRC[start:end]
        self.assertEqual(restored, SRC)

    def test_density(self):
        a, b = self.report["A"], self.report["B"]
        self.assertEqual(a["triangles"], 10752)
        self.assertAlmostEqual(a["area_m2"], b["area_m2"])
        self.assertGreater(a["above_8_m2"], 6.8)
        self.assertEqual(b["above_8_m2"], 0)
        self.assertLess(b["weighted_p50_p95"][1], 2.1)

    def test_iron_still_blocks(self):
        for state in ("before", "after"):
            info = self.report[state]
            self.assertEqual(info["all_materials"], {"status": "BLOCK", "reason": "normal winding"})
            self.assertEqual(sum(len(x["triangles"]) for x in info["winding"].values()), 34)
            self.assertTrue(all(k.startswith("Wrapped iron collar") for k in info["winding"]))
        self.assertEqual(self.report["before"]["oak_only"]["status"], "REVIEW")
        self.assertEqual(self.report["after"]["oak_only"]["status"], "PASS")

    def test_hash_rejects_reuse(self):
        with self.assertRaisesRegex(ValueError, "input drift"):
            derive(self.out)

    def test_clamp(self):
        n = struct.unpack_from("<I", SRC, 12)[0]
        doc = json.loads(SRC[20:20+n])
        doc["samplers"][0]["wrapS"] = 33071
        payload = json.dumps(doc, separators=(",", ":")).encode()
        payload += b' '*(-len(payload) % 4)
        buf = SRC[20+n:]
        with self.assertRaisesRegex(ValueError, "repeat"):
            views(SRC[:8]+struct.pack("<II", 20+len(payload)+len(buf), len(payload))+
                  b"JSON"+payload+buf)

    def test_collapsed(self):
        x, uv, tri = geometry(self.doc, self.original, 0)
        with self.assertRaisesRegex(ValueError, "singular"):
            jacobian(x, np.zeros_like(uv), tri)
        with self.assertRaisesRegex(ValueError, "grid"):
            lattice(x, np.zeros_like(uv), tri, 36)
        with self.assertRaisesRegex(ValueError, "station"):
            remap(np.zeros((37, 29, 3)), .12, .17, .032)

    def test_open_seam(self):
        x, uv, tri = geometry(self.doc, self.original, 0)
        grid, _ = lattice(x, uv, tri, 36)
        x[grid[3, -1], 0] += .005
        with self.assertRaisesRegex(ValueError, "open seam"):
            lattice(x, uv, tri, 36)


if __name__ == "__main__":
    unittest.main(verbosity=2)
