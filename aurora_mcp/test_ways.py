"""Tests of the ways through an area: who gets through a door and not over a fence, how wide it is somewhere, and which course a way takes. On made-up ground, without the game"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used

import walk
import ways


class Ground:
    """30 x 30 m of open floor. wall: whether nobody can be there, as walk.Walk tells it: with the room that somebody needs around them already taken off"""
    width, height = 3, 3

    def __init__(self, wall=lambda x, y: False):
        self.wall = wall

    def stands(self, x, y):
        return 0 < x < 30 and 0 < y < 30 and not self.wall(x, y)


class Ways(unittest.TestCase):
    def test_people_get_through_every_doorway(self):
        """A door of two meters leaves 0.8 m for the middle of somebody. Wherever it lies in the wall, they get to the room behind it"""
        for door in range(2, 28):
            for at in (door, door + 0.25, door + 0.5, door + 0.75):
                those = ways.Ways(Ground(lambda x, y, at=at: 14.4 < x < 15.6 and not at - 0.4 <= y <= at + 0.4), [(5.0, 5.0)])
                self.assertIsNotNone(those.near(25, 25), f"door at {at}")
                self.assertLess(those.meters(25, 25), 60)

    def test_nobody_steps_over_a_fence(self):
        """A fence as thin as a board: people keep their distance from it on both sides, and that is wider than a step"""
        fence = 2 * walk.ROOM
        for at in (10.0, 10.3, 14.9, 15.0, 15.2):
            those = ways.Ways(Ground(lambda x, y, at=at: at - fence / 2 <= x <= at + fence / 2), [(5.0, 5.0)])
            self.assertIsNone(those.near(25, 25), f"fence at {at}")
            aslant = ways.Ways(Ground(lambda x, y, at=at: abs(x - y - at + 10) <= fence / 2 * math.sqrt(2)), [(25.0, 5.0)])
            self.assertIsNone(aslant.near(5, 25), f"fence aslant at {at}")

    def test_a_tile_holds_whole_steps(self):
        """So equal tiles are looked at in the same spots, and walk.stands knows them already"""
        self.assertAlmostEqual(ways.TILE / ways.STEP, round(ways.TILE / ways.STEP))
        self.assertLess(ways.STEP * math.sqrt(2), 2 * walk.ROOM)

    def test_how_wide_it_is_is_told_in_meters(self):
        those = ways.Ways(Ground(lambda x, y: 10 < x < 20 and not 13 < y < 16), [(5.0, 5.0)])
        self.assertAlmostEqual(those.wide(15, 14.5), 3, delta=ways.STEP)
        self.assertGreater(those.wide(5, 15), 8)
        self.assertLessEqual(those.wide(5, 15, most=2), 4 + 2 * ways.STEP)

    def test_a_way_has_one_course_though_it_goes_in_steps(self):
        """From one spot to the next it goes straight or aslant. What lies across it has to be as straight as the way"""
        those = ways.Ways(Ground(), [(2.0, 2.0)])
        way = those.way(27, 14)
        self.assertAlmostEqual(math.degrees(ways.course(way, len(way) // 2, reach=8)), math.degrees(math.atan2(12, 25)), delta=20)
        straight = [(float(n), 5.0) for n in range(10)]
        self.assertEqual([ways.course(straight, at) for at in (0, 5, 9)], [0, 0, 0])
        self.assertEqual(ways.course([(1.0, 1.0)], 0), 0)


if __name__ == "__main__":
    unittest.main()
