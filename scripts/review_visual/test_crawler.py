"""Exercise the user CLI. Pass the path to the pinned Tools tree."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import crawler as c
root = None


class TestCrawler(unittest.TestCase):
    def cli(self, *args, fail=None):
        run = subprocess.run([sys.executable, "-B", c.__file__, str(root), *map(str, args)],
                             capture_output=True, text=True)
        log = run.stdout + run.stderr
        if fail:
            self.assertNotEqual(run.returncode, 0, log)
            self.assertIn(fail, log)
        else:
            self.assertEqual(run.returncode, 0, log)
            self.assertIn("PASS", log)

    def test_round_trip(self):
        if root is None:
            self.skipTest("run test_crawler.py with the pinned Tools tree")
        self.cli("--check", root / c.REF, fail="93 normal-mapped primitives")
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "result"
            self.cli("--out", output)
            self.cli("--out", output, fail="new, external directory")
            model = output / c.MODEL
            self.cli("--check", model)
            sys.path.insert(0, str(root / "scripts/assets"))
            import refine_catalog_surfaces as api
            doc, data = api.decode_glb(model.read_bytes())
            broken = Path(temp) / "broken.glb"
            last = doc["bufferViews"][-1]["byteOffset"]
            struct.pack_into("<f", data, last + 12, 0)
            broken.write_bytes(api.encode_glb(doc, data))
            self.cli("--check", broken, fail="handedness")
            doc, data = api.decode_glb(model.read_bytes())
            data[doc["bufferViews"][doc["images"][0]["bufferView"]]["byteOffset"]] ^= 1
            broken.write_bytes(api.encode_glb(doc, data))
            self.cli("--check", broken, fail="binary data changed")
            doc, data = api.decode_glb(model.read_bytes())
            doc["nodes"][0]["scale"] = [100, 100, 100]
            broken.write_bytes(api.encode_glb(doc, data))
            self.cli("--check", broken, fail="structure changed")


if __name__ == "__main__":
    root = Path(sys.argv.pop(1)).resolve()
    unittest.main()
