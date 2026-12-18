"""Private offline regressions. All negative cases are in-memory copies."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

import door_clearance as dc

game, cloud, inputs = (Path(x).resolve() for x in sys.argv[1:4])


class Passage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capsule, cls.level = dc.campaign(game)
        cls.contact = dc.study(cloud, inputs, cls.capsule)

    def test_different_apertures(self):
        self.assertEqual(self.capsule, (42, 96))
        for result, margin, overhead in [(self.level, 33, 48), (self.contact, 18, 28)]:
            self.assertEqual(result['overhead_cm'], overhead)
            obs = result['open_by_offset_cm']
            for y in (0, -25, 25, -margin, margin, margin-1, margin+1):
                self.assertAlmostEqual(obs[str(y)]['axis_gap_minus_radius_cm'], margin-abs(y), places=3)
        self.assertLess(self.contact['max_proxy_vs_placed_cm'], dc.EPS)
        self.assertEqual(self.level['closed_centre_first_contact_cm'], -54.5)

    def test_continuous_contact_missed_by_endpoints(self):
        parts = {'thin':dc.box([0, 0, 96], [2, .1, 192])}
        for start in (-100, 99):
            self.assertEqual(dc.sweep(parts, [start,start+1], 0, self.capsule)['state'], 'clear')
        self.assertEqual(dc.sweep(parts, [-100,100], 0, self.capsule)['state'], 'intersect')

    def test_rounded_top_not_a_box(self):
        # Closest point is (30,0,180) relative to a spine ending at z=150.
        parts = {'corner':dc.box([31,0,181], [2,2,2])}
        self.assertEqual(dc.sweep(parts, [-100,100], 0, self.capsule)['state'], 'clear')
        self.assertEqual(dc.sweep(parts, [-100,100], 1, self.capsule)['state'], 'intersect')

    def test_seam_step_scale_and_off_floor(self):
        parts = {k:np.asarray(v) for k,v in self.level['frame_cm'].items()}
        for axis, why in [(1,'seam'),(2,'support'),(None,'scale')]:
            floors = np.array(self.level['floors_cm'])
            if axis is None:
                floors[1] *= 100
            else:
                floors[1, :, axis] += 1
            with self.assertRaisesRegex(ValueError, why):
                dc.check(floors, 1, parts, [-100,100], self.capsule, 150, 240)
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            dc.check(np.array(self.level['floors_cm']), 1, parts, [-201,100], self.capsule, 150, 240)

    def test_one_centimetre_placement_drift(self):
        original = dc.bounds
        for name, why in [('UCX_door_frame_00', 'placed proxy'),
                          ('floor_stone_4_0', 'visual pivot')]:
            def shift(*args):
                data = original(*args)
                if name in data:
                    data[name][:, 0] += 1
                return data
            with patch.object(dc, 'bounds', shift), self.assertRaisesRegex(ValueError, why):
                dc.study(cloud, inputs, self.capsule)

    def test_reject_solid_in_opening(self):
        parts = {k:np.asarray(v) for k,v in self.level['frame_cm'].items()}
        parts['extra'] = dc.box([0, 3, 100], [150, 2, 200])
        with self.assertRaisesRegex(ValueError, 'unexpected'):
            dc.check(np.array(self.level['floors_cm']), 1, parts, [-100,100], self.capsule, 150, 240)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]], verbosity=2)
