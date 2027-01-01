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
    width, height, things = 3, 3, ()

    def __init__(self, wall=lambda x, y: False):
        self.wall = wall

    def stands(self, x, y):
        return 0 < x < 30 and 0 < y < 30 and not self.wall(x, y)


class Walled(Ground):
    """The same with walls: [(left, low, right, high)]. How near one comes to them depends on how much room one needs"""
    def __init__(self, *walls, turned=False):
        self.walls, self.turned = walls, turned

    def stands(self, x, y, room=walk.ROOM):
        a, b = ((x + y) / math.sqrt(2), (y - x) / math.sqrt(2)) if self.turned else (x, y)
        return 0 < x < 30 and 0 < y < 30 and all(math.hypot(max(left - a, 0, a - right), max(low - b, 0, b - high)) >= room for left, low, right, high in self.walls)

    def slips(self, x, y):
        return self.stands(x, y, walk.SLIM)

    def up(self, x, y, free=False):
        return 0.0


def gap(*those, wide=1.1, left=14.0, right=16.5):
    """A wall across the whole area with narrow stairs through it, each so many meters wide"""
    ends = [0.0, *(end for at in those for end in (at - wide / 2, at + wide / 2)), 30.0]
    return Walled(*((left, low, right, high) for low, high in zip(ends[::2], ends[1::2])))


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
                    ground.levels = [0] * 8 + [5.0]  # meters. The last one lies up on a hill
                    ground.tiles = [(0, 0)] * 9 if not dry else [(0, 0)] * 4 + [(0, 1)] + [(1, 0)] * 4  # the one in the middle is turned
                    self.assertEqual([ground.wet(*spot) for spot in ((5, 5), (7.5, 5), (9, 5), (15, 12.5), (-3, 5))], [True, True, not dry, True, False])
                    over, below = ground.surface(5, 5)
                    self.assertEqual((round(over, 2), round(below, 2)), (-1, -1.3))  # what one sees, and what one stands on
                    self.assertEqual(ground.surface(25, 25)[0], None if dry else 4)
                    self.assertEqual(ground.surface(-3, 5), (None, None))
                    spots = ground.beside((5, 5, 0, (-0.5, -0.5, 0.5, 0.5)), many=2)
                    self.assertEqual(([ground.wet(*spot) for spot in spots], len(set(spots))), ([not dry] * 2, 2))


    def test_the_pool_of_an_oasis_lies_over_the_tiles_around_it(self):
        """The game's oasis has its water as one sheet in the middle tile. The eight around it count as dry, and merchants rested in it up to the waist"""
        files = {"pool.wok": strips((-5, 5, -1.9, self.WATER)), "pool.mdl": seen(8), "shore.wok": strips((-5, 0, -1.5, self.GRASS), (0, 5, 0, self.GRASS))}

        def found_file(name, haks=()):
            if name not in files:
                raise ValueError(name)
            return files[name], "here"
        with mock.patch.multiple(walk, found_file=found_file, water=lambda: {self.WATER}, solid=lambda: {7}):
            self.addCleanup(walk.forget)
            walk.forget()
            ground = walk.Walk.__new__(walk.Walk)
            ground.width, ground.height, ground.set, ground.haks, ground.things, ground.people, ground.small = 3, 1, mock.Mock(models={0: "pool", 1: "shore"}), (), [], [], []
            ground.levels, ground.tiles = [0, 0, 0], [(0, 0), (1, 0), (1, 0)]
            self.assertEqual([ground.wet(*spot) for spot in ((5, 5), (12, 5), (14, 5), (16, 5), (22, 5))], [True, True, False, False, False])
            self.assertTrue(walk.reaches_over(walk.pools, "pool"))
            self.assertFalse(walk.reaches_over(walk.pools, "shore"))
        self.assertEqual([walk.flows(name) for name in ("zz_wtrgrad", "zz_sand", "zz_water01")], [True, False, True])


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

    def test_a_slim_person_gets_up_narrow_stairs(self):
        """The stairs to the wheel of a ship are 1.15 m wide. With 60 cm to each side nobody came up there, and a helmsman stood where no way led. In the game a person needs 30 cm"""
        for at in (14.0, 14.1, 14.25, 14.4, 14.6, 14.75, 14.9):
            ground = gap(at)
            those = ways.Ways(ground, [(5.0, 5.0)])
            self.assertLess(those.meters(25, 25), 60, f"stairs at {at}")
            self.assertFalse(those.map()["cut"])
            there = those.map()["there"]
            on = [there[n:n + 2] for n in range(0, len(there), 3) if 14.2 < there[n] < 16.3]
            self.assertTrue(on and all(abs(y - at) <= 0.3 for _, y in on), on)  # in the gap itself, not in the middle of a step beside it
            for start, goal in (((5, 5), (25, 25)), ((25, 25), (5, 5))):
                way = ways.between(ground, start, goal)
                self.assertEqual((way[0], way[-1]), (start, goal))
                for a, b in zip(way, way[1:]):
                    self.assertTrue(all(ground.stands(a[0] + (b[0] - a[0]) * n / 90, a[1] + (b[1] - a[1]) * n / 90, walk.SLIM - 0.05) for n in range(91)), way)
                self.assertLess(len(way), 9)
        self.assertIsNone(ways.Ways(gap(14.5, wide=0.55), [(5.0, 5.0)]).near(25, 25))
        self.assertEqual(ways.between(gap(14.5, wide=0.55), (5, 5), (25, 25)), [])

    def test_both_stairs_can_be_used(self):
        """Behind the second ones there is nothing new, for one has come there by the first. But they save the way around"""
        those = ways.Ways(gap(3.0, 26.0), [(5.0, 5.0)])
        self.assertEqual({round(y / 10) for x, y in those.thin.values() if 14.5 < x < 16}, {0, 3})
        self.assertFalse(ways.Ways(Walled((14, 10, 15, 13.9), (14, 15, 15, 20)), [(5.0, 5.0)]).thin)  # around it is hardly longer

    def test_a_slim_person_steps_over_no_fence_either(self):
        for at in (10.0, 10.3, 14.9, 15.0, 15.2, 15.36):
            for turned in (False, True):
                fence = Walled((at, -40, at + 0.02, 40), turned=turned)
                self.assertIsNone(ways.Ways(fence, [(2.0, 2.0)]).near(27, 27), f"fence at {at}")
                self.assertEqual(ways.between(fence, (2, 2), (27, 27)), [])

    def test_a_tile_holds_whole_steps(self):
        """So equal tiles are looked at in the same spots, and walk.stands knows them already"""
        self.assertAlmostEqual(ways.TILE / ways.STEP, round(ways.TILE / ways.STEP))
        self.assertLess(ways.STEP * math.sqrt(2), 2 * walk.ROOM)
        self.assertLess(ways.STEP / 2, 2 * walk.SLIM)

    def test_a_door_that_stays_shut_is_gone_around_or_nothing_leads_there(self):
        """Play walked through a locked door in the middle of a house, and told that the cellar behind it can be reached"""
        room = Walled((14.8, -40, 15.2, 13.8), (14.8, 16.2, 15.2, 70))  # a wall with a doorway of 2.4 m at 15, 15
        self.assertTrue(ways.between(room, (5, 15), (25, 15)))
        self.assertEqual(ways.between(room, (5, 15), (25, 15), shut=[(15, 15)]), [])
        two = Walled((14.8, -40, 15.2, 3.8), (14.8, 6.2, 15.2, 13.8), (14.8, 16.2, 15.2, 70))  # and a second one at 15, 5
        way = ways.between(two, (5, 15), (25, 15), shut=[(15, 15)])
        self.assertTrue(any(y < 7 for _, y in way), way)

    def test_what_would_cut_the_ground_in_two(self):
        """A gate with its towers across a pass, and the land behind it was lost. Around the gate, and not around half the area, has to be a way"""
        wall = lambda x, half: (x, 15.0, 0, (-0.3, -half, 0.3, half))
        self.assertFalse(ways.parted(Ground(), [wall(15, 8)]))
        self.assertTrue(ways.parted(Ground(), [wall(15, 15)]))
        narrow = Walled((-5, -5, 35, 10), (-5, 20, 35, 35))  # a pass of ten meters
        self.assertFalse(ways.parted(narrow, [wall(15, 2)]))
        self.assertTrue(ways.parted(narrow, [wall(15, 4.5)]))
        self.assertTrue(ways.parted(narrow, [(15.0, 12.5, 0, (-0.3, -2, 0.3, 2)), (15.0, 17.5, 0, (-0.3, -2, 0.3, 2))]))  # two of them, and the gap between is none
        taken = Ground()
        taken.things = [(15.0, 5.0, 0, (-0.3, -7, 0.3, 7)), (15.0, 25.0, 0, (-0.3, -7, 0.3, 7))]  # what stands there already counts
        self.assertTrue(ways.parted(taken, [wall(15, 2.5)]))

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
