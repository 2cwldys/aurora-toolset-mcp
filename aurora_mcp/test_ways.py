"""Tests of the ways through an area: who gets through a door and not over a fence, how wide it is somewhere, and which course a way takes. On made-up ground, without the game"""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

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


def strips(*some):
    """The walk map of a tile in strips that lie side by side: (left, right, how high, its kind of ground)"""
    spots = [(x, y, up) for left, right, up, _ in some for x, y in ((left, -5), (right, -5), (right, 5), (left, 5))]
    faces = [f"{4 * n} {4 * n + a} {4 * n + b} 1 0 0 0 {kind}" for n, (*_, kind) in enumerate(some) for a, b in ((1, 2), (2, 3))]
    return "\n".join(["position 0 0 0", "orientation 0 0 0 0", f"verts {len(spots)}", *(f"{x} {y} {up}" for x, y, up in spots), f"faces {len(faces)}", *faces, ""]).encode()


def seen(half):
    """The model of a tile with a stream along its middle: one sees its water 1 m under the grass, 2 * half wide"""
    return f"""newmodel brook
beginmodelgeom brook
node dummy brook
  parent NULL
endnode
node trimesh water
  parent brook
  position 0 0 -1
  bitmap my_water01
  verts 4
    {-half} -5 0
    {half} -5 0
    {half} 5 0
    {-half} 5 0
  faces 2
    0 1 2 1 0 0 0 1
    0 2 3 1 0 0 0 1
endnode
endmodelgeom brook
donemodel brook
""".encode()


class Water(unittest.TestCase):
    """Who stands next to it"""
    GRASS, DIRT, WATER = 3, 1, 6

    def test_nobody_stands_in_it_if_dry_ground_is_near(self):
        """"A fisherman next to the stream" stood in it up to the shins. One can wade through it, so its ground was like any other. And at its edge the walk map says "dirt", a hand under the water that one sees"""
        bank = (-5, -3, -0.2, self.GRASS), (-3, -2, -1.1, self.DIRT), (-2, 2, -1.3, self.WATER), (2, 3, -1.1, self.DIRT), (3, 5, -0.2, self.GRASS)
        files = {"brook.wok": strips(*bank), "brook.mdl": seen(3), "lake.wok": strips((-5, 5, -1.3, self.WATER)), "lake.mdl": seen(5), "field.wok": strips((-5, 5, 0, self.GRASS))}

        def found_file(name, haks=()):
            if name not in files:
                raise ValueError(name)
            return files[name], "here"
        with mock.patch.multiple(walk, found_file=found_file, water=lambda: {self.WATER}, solid=lambda: {7}):
            self.addCleanup(walk.forget)
            for model, dry in (("brook", True), ("lake", False)):  # beside a tile that is all water there is no dry ground near enough
                with self.subTest(model):
                    walk.forget()
                    ground = walk.Walk.__new__(walk.Walk)
                    ground.width, ground.height, ground.set, ground.haks, ground.things, ground.people, ground.small = 3, 3, mock.Mock(models={0: model, 1: "field"}), (), [], [], []
                    ground.tiles = [(0, 0)] * 9 if not dry else [(0, 0)] * 4 + [(0, 1)] + [(1, 0)] * 4  # the one in the middle is turned
                    self.assertEqual([ground.wet(*spot) for spot in ((5, 5), (7.5, 5), (9, 5), (15, 12.5), (-3, 5))], [True, True, not dry, True, False])
                    spots = ground.beside((5, 5, 0, (-0.5, -0.5, 0.5, 0.5)), many=2)
                    self.assertEqual(([ground.wet(*spot) for spot in spots], len(set(spots))), ([not dry] * 2, 2))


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
