"""Tests of several things in one call: how they stand to each other, and what is fixed in place."""
import math
import unittest

import test_harness as base  # noqa: F401  (first: it keeps the tests away from the user's own files)
import fixed
import lining
from module_check import variables_of
from nwn import gff

SPOTS = [(1, 1), (9, 2), (3, 4)]


class Rows(unittest.TestCase):
    def ends(self, said, spots=SPOTS, facings=(0, 90, 45)):
        """Where each stands and looks afterwards"""
        return [(new.get("X", x), new.get("Y", y), new.get("Facing", facing)) for new, (x, y), facing in zip(lining.arranged(said, spots, facings), spots, facings)]

    def test_the_last_one_stays_and_the_others_go_by_it(self):
        self.assertEqual(self.ends("in one row"), [(1, 4, 0), (9, 4, 90), (3, 4, 45)])
        self.assertEqual(self.ends("facing one way"), [(1, 1, 45), (9, 2, 45), (3, 4, 45)])
        self.assertEqual(self.ends("evenly apart"), [(1, 1, 0), (9, 2, 90), (5, 4, 45)])
        self.assertEqual(self.ends("in one row, evenly apart and facing one way"), [(1, 4, 45), (9, 4, 45), (5, 4, 45)])

    def test_the_longer_side_says_which_way_the_row_runs(self):
        self.assertEqual(self.ends("line them up", [(1, 1), (2, 9), (4, 3)]), [(4, 1, 0), (4, 9, 90), (4, 3, 45)])

    def test_left_becomes_right_and_who_looked_west_looks_east(self):
        self.assertEqual(self.ends("mirrored"), [(9, 1, 0), (1, 2, 270), (7, 4, 315)])
        self.assertEqual(self.ends("mirrored", [(1, 1), (1, 9)], (0, 90)), [(1, 9, 180), (1, 1, 90)])

    def test_seats_around_a_fire_look_at_it(self):
        seats = self.ends("in a circle", [(4, 0), (0, 4), (-4, 1), (1, -4), (3, 3)], (0, 0, 0, None, 0))
        middle = (0, 0)
        self.assertEqual(len({round(math.dist(one[:2], middle), 1) for one in seats}), 1)
        for x, y, facing in (one for one in seats if one[2] is not None):
            ahead = x - math.sin(math.radians(facing)), y + math.cos(math.radians(facing))
            self.assertAlmostEqual(math.dist(ahead, middle), math.dist((x, y), middle) - 1, delta=0.01)
        turns = sorted(math.atan2(y, x) for x, y, _ in seats)
        for one, other in zip(turns, turns[1:]):
            self.assertAlmostEqual(other - one, math.tau / 5, delta=0.02)
        close = self.ends("around it", [(0, 0), (0.1, 0), (0, 0.1), (0.1, 0.1)], (0,) * 4)
        self.assertGreater(min(math.dist(a[:2], b[:2]) for a in close for b in close if a is not b), 1, "nobody sits on somebody's lap")

    def test_who_stands_right_already_gets_nothing(self):
        self.assertEqual(lining.arranged("in one row", [(1, 4), (3, 4)], [0, 0]), [{}, {}])

    def test_what_says_no_way_is_told(self):
        for said, spots, why in (("nicely", SPOTS, "says no way"), ("in one row", SPOTS[:1], "two things"), ("in a circle, facing one way", SPOTS, "stands alone")):
            with self.subTest(said), self.assertRaisesRegex(ValueError, why):
                lining.arranged(said, spots, [0] * len(spots))

    def test_several_are_named_with_a_semicolon(self):
        self.assertEqual(lining.several("Hall > CHAIR at 3, 4; Big Table ;creature/1"), ("Hall", ["CHAIR at 3, 4", "Big Table", "creature/1"]))
        for one in ("Hall > CHAIR", "Hall", "module", "Hall > CHAIR;"):
            self.assertIsNone(lining.several(one))


class Fixed(unittest.TestCase):
    def test_nothing_moves_it_until_it_is_let_go(self):
        throne = gff.Struct(9)
        self.assertEqual(fixed.refused(throne, "Throne", {"x": 1}), "")
        self.assertEqual(fixed.put(throne, "Throne", True), "Throne is fixed in place")
        for name in ("x", "nextto", "facing", "remove", "scale", "arrange"):
            self.assertIn("lets it go", fixed.refused(throne, "Throne", {name: 1}))
        self.assertEqual(fixed.refused(throne, "Throne", {"name": "Old", "plot": True, "copyto": "3, 4"}), "", "all else of it can be changed")
        self.assertEqual(fixed.refused(throne, "Throne", {"fixedinplace": "false", "x": 1}), "", "let go and moved in one call")
        self.assertIn("lets it go", fixed.refused(throne, "Throne", {"fixedinplace": "true", "x": 1}), "fixed already, and moved nevertheless")
        self.assertEqual(fixed.put(throne, "Throne", False), "Throne can be moved again")
        self.assertEqual((variables_of(throne), fixed.is_so(throne)), ({}, False))


if __name__ == "__main__":
    unittest.main()
