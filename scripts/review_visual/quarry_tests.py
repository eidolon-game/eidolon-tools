"""Standard-library tests. Run with python3 -B quarry_tests.py fit.json."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import quarry_gate as gate

FIT = Path(sys.argv.pop(1)).resolve()
DATA = json.loads(FIT.read_text())
REGRESSION = gate.regression(DATA)


class QuarryTests(unittest.TestCase):
    def cli(self, expected, **edits):
        site = {**REGRESSION["example"], **edits}
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "site.json"
            path.write_text(json.dumps(site))
            proc = subprocess.run([sys.executable, "-B", gate.__file__, FIT, "--site", path],
                                  text=True, capture_output=True)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            if expected != 1:
                result = json.loads(proc.stdout)
                self.assertEqual(result["eligible_for_visual_review"], expected == 0)
                return result

    def test_survey(self):
        self.cli(0, free_cells=REGRESSION["footprint"])

    def test_import_pivot_shift(self):
        d = json.loads(FIT.read_text())
        d["B"]["offsets_m"][0][1] += 2
        with self.assertRaisesRegex(ValueError, "scale or pivot"):
            gate.regression(d)

    def test_contact_mutation(self):
        d = json.loads(FIT.read_text())
        d["B"]["post_caps_m"]["Standing hewn post 1"][1] = .001
        with self.assertRaisesRegex(ValueError, "support"):
            gate.regression(d)

    def test_missing_footprint(self):
        self.cli(2, free_cells=[[0, 0]])

    def test_door(self):
        self.assertEqual(self.cli(2, exit_cells_plus_y=[[0, 1]])["exit_aabb_hits"], [[0, 1]])
        self.cli(0, exit_cells_plus_y=[[3, 0]])

    def test_forbidden_path(self):
        self.cli(2, reserved_cells=[[0, -1]])

    def test_ceiling(self):
        self.cli(2, clear_above_m=3.70)
        self.cli(2, clear_above_m=4.72)
        self.cli(0, clear_above_m=4.73)

    def test_unmeasured(self):
        self.cli(1, flat_z0=False)
        self.cli(1, basis="track+X")
        self.cli(1, clear_above_m=float("nan"))

    def test_grid(self):
        self.assertAlmostEqual(REGRESSION["grid_nearest_error_m_ij"][0], .323044738)
        self.assertEqual(len(REGRESSION["footprint"]), 13)


if __name__ == "__main__":
    unittest.main(verbosity=2)
