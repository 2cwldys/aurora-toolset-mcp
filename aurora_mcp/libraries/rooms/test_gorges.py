"""Tests of a gorge or a river that cuts the land in two, on pretend lands: neither the game nor the toolset is needed"""
import itertools
import math
import random
import re
import sys
import unittest
from collections import deque
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used

import gorges
import insides
import jobs
import plans
import rooms
import test_insides as world
import tilesense

SIDES = ((0, 1), (1, 0), (0, -1), (-1, 0))
CAMP = "a stone bridge over a deep gorge, a traveler's camp, a ruined watchtower"
RIVER = "a river with a bridge, a camp, on the other side three cottages"


def country(name, deep, crossers=("Road", "Bridge"), door="", walked=("Grass",)):
    """Grass between trees, with such a deep. Trees never stand right at it. Without a bridge of its own the road leads over it. door: what lies at the door of its tower. walked: the ground that people can walk on -> (the tileset, {model: its walk map})"""
    over, tiles = crossers[-1], [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", deep), repeat=4) if not {"Trees", deep} <= {*corners}]
    grass, shore = ("Grass",) * 4, (deep, deep, "Grass", "Grass")
    tiles += [(grass, tuple(crossers[0] if side in those else "" for side in range(4)), []) for many in range(1, 5) for those in itertools.combinations(range(4), many)]
    tiles += [((deep,) * 4, (over, "", over, ""), []), (shore, (over, "", "", ""), []), (shore, (over, "", crossers[0], ""), [])]
    built = [("Tower", grass, (door, "", "", "")), ("House 1", grass, ("",) * 4), ("House 2", grass, ("",) * 4), ("Mill", ("Grass 1", "Grass", "Grass", "Grass"), ("",) * 4)]
    many = len(tiles)
    tiles += [(corners, edges, [(0, -4, 0, 0)]) for _, corners, edges in built]
    made = world.pretend(name, tiles, [(one, many + n) for n, (one, *_) in enumerate(built)], ("Trees", "Grass", deep), crossers, False, 5)
    return made, {f"{name}_{n}": world.ground(["Floor" if corner in walked else corner for corner in corners], edges) for n, (corners, edges, _) in enumerate(tiles)}


CHASM, WATER, DOORS = country("tgorge", "Chasm"), country("triver", "Water", ("Road",)), country("tdoors", "Chasm", door="Road")
FORD = country("tford", "Water", ("Road",), walked=("Grass", "Water"))


class Gorges(unittest.TestCase):
    def setUp(self):
        world.Insides.setUp(self)
        for table, more in ((world.SETS, {made.file: made for made, _ in (CHASM, WATER, DOORS, FORD)}), (world.MAPS, CHASM[1] | WATER[1] | DOORS[1] | FORD[1])):
            self.enterContext(mock.patch.dict(table, more))

    def planned(self, words, wide=12, high=12, base="tgorge"):
        plan, area, said = world.Insides.planned(self, words, wide, high, base=base)
        return plan, area, "\n".join(said)

    def walked(self, plan, area, start, without=()):
        """The square meters that one gets to on foot from there, by the finished area alone. without: tiles that are gone"""
        ground = tilesense.Ground(*(lambda tiles, wide, high: (tiles, plan.tileset(area), wide, high))(*tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], plan.tileset(area))))
        free = {spot for spot in ground.high if (spot[0] // 10, spot[1] // 10) not in without}
        first = min(free, key=lambda spot: abs(spot[0] - start[0]) + abs(spot[1] - start[1]))
        seen, todo = {first}, deque([first])
        while todo:
            x, y = todo.popleft()
            new = {(x + dx, y + dy) for dx, dy in SIDES} & free
            new -= seen
            seen |= new
            todo += new
        return seen

    @staticmethod
    def ends(told):
        """The near and the far end of the bridge, as the answer has them"""
        found = re.search(r"near end is at x ([\d.]+), y ([\d.]+), its far end at x ([\d.]+), y ([\d.]+)", told)
        return (float(found[1]), float(found[2])), (float(found[3]), float(found[4]))

    def test_the_bridge_is_the_only_way(self):
        """A deep gorge was a pond on a meadow, with "no place for a bridge", and over a chasm no plan worked out"""
        for base, words, (wide, high), number in (("tgorge", CAMP, (12, 12), 1), ("tgorge", RIVER, (18, 10), 1), ("tgorge", "a chasm, a bridge leads over it", (12, 18), 2), ("triver", RIVER, (12, 12), 1), ("triver", CAMP, (10, 16), 2)):
            with self.subTest(base, words=words, wide=wide, number=number):
                plan, area, told = self.planned(f"{words}, plan {number}", wide, high, base)
                self.assertRegex(told, "Every room can be reached on foot|OK|The ground is")
                near, far = self.ends(told)
                bridge, = plan.bridges(area)  # one, and "at the bridge" finds it
                near_side, far_side, here = self.walked(plan, area, near, bridge), self.walked(plan, area, far, bridge), self.walked(plan, area, near)
                self.assertFalse(near_side & far_side, told)
                self.assertLessEqual(near_side | far_side, here, told)
                deep = {spot for spot, (name, _) in plan.shaped.corner.items() if name in ("chasm", "water")}
                left, bottom = zip(*deep)
                self.assertTrue({min(left), max(left)} == {0, wide} or {min(bottom), max(bottom)} == {0, high}, told)  # from edge to edge
                rows = dict(re.findall(r"^(\d+)(?: \(way in\))?: .*, to ([\d, ]+)$", told, re.M))
                beyond = {*re.search(r"Beyond it lie ([\d, ]+)", told)[1].split(", ")}
                self.assertEqual(sum(to in beyond for one, tos in rows.items() if one not in beyond for to in tos.split(", ")), 1, told)  # from one end of it to the other
                for number_, tiles in plan.shaped.rooms.items():
                    self.assertTrue(any((x // 10, y // 10) in tiles for x, y in here), (number_, told))

    def test_a_broken_bridge_leads_nowhere(self):
        """A whole one stood there. What is left of it stands at both rims now, looks over the gorge, and is made by make_thing"""
        for words, base in (("a deep gorge with a broken bridge, a camp, on the other side a tower", "tgorge"), ("a collapsed old bridge over a river, a camp", "triver")):
            plan, area, told = self.planned(words, base=base)
            self.assertRegex(told, r"The bridge over it is broken.*Nobody can walk there from this side")
            self.assertIn("Every room can be reached on foot from its own side.", told)
            self.assertNotIn("with a bridge at", told)
            left = re.findall(r"a broken bridge 3 m wide and 6 m deep at (\d+), (\d+) facing (\w+)", told)
            self.assertEqual(len(left), 2, told)
            (x, y, way), (x2, y2, back) = [(int(a), int(b), c) for a, b, c in left]
            self.assertEqual({way, back} in ({"north", "south"}, {"east", "west"}), True)
            on_foot = self.walked(plan, area, (x, y))
            near = lambda a, b: any(math.dist(spot, (a, b)) < 6 for spot in on_foot)
            self.assertTrue(near(x, y))
            self.assertFalse(near(x2, y2), "somebody gets across")
            land = plan.land(area)
            self.assertTrue(all(land.fits(*tile) for tile in land.tiles()))
        self.assertNotIn("broken", self.planned(CAMP)[2])

    def test_a_bridge_of_two_ends_is_one(self):
        """Over a small lake of the forest a bridge has no middle, and "at the bridge" found nothing"""
        for along, side, back in (((0, 1), 0, 2), ((1, 0), 1, 3)):
            for middle in (0, 1, 2):
                tiles = [(3 + along[0] * n, 3 + along[1] * n) for n in range(middle + 2)]
                sides = {tile: ["Bridge" if side_ == side and tile != tiles[-1] or side_ == back and tile != tiles[0] else "" for side_ in range(4)] for tile in tiles}
                ground = mock.Mock(edge={1: "Bridge"}, set=mock.Mock(interior=False), tiles=lambda: [(x, y) for x in range(9) for y in range(9)], edges_of=lambda x, y: sides.get((x, y), [""] * 4), crossings=set)
                with mock.patch.object(plans.Plan, "land", lambda *_: ground):
                    self.assertEqual(plans.Plan({}).bridges("wood"), [tiles[1:-1] or tiles])  # where it has a middle, its ends are the way up to it

    def test_water_that_one_can_wade_through_cuts_nothing(self):
        """Then the bridge would not be the only way, whatever the answer says"""
        with self.assertRaisesRegex(ValueError, "No plan worked out"):
            self.planned("a river with a bridge, a camp", base="tford")

    def test_what_is_said_of_a_side_lies_there(self):
        for words, here, there in ((CAMP, ["Traveler's camp"], ["Ruined watchtower"]), ("a bridge over a gorge, on the other side a camp, on this side a tower", ["Tower"], ["Camp"]),
                                   ("a tower beyond the bridge, a camp, a bridge over a ravine", ["Camp"], ["Tower"]), ("a bridge over a canyon, on the far side of the canyon a tower and a camp", ["Grass"], ["Tower", "Camp"])):
            with self.subTest(words):
                told = self.planned(words, 16, 16)[2]
                lies = re.search(r"with rooms ([\d, ]+)\. Beyond it lie ([\d, ]+)", told)
                name = dict(re.findall(r"^(\d+)(?: \(way in\))?: ([^,]+),", told, re.M))
                for numbers, wanted in zip(lies.groups(), (here, there)):
                    self.assertEqual(sorted(one for n in numbers.split(", ") if not (one := name[n]).startswith(rooms.OPEN_ENDS)), sorted(wanted), told)
                self.assertRegex(told, r"\n1 \(way in\)")
                self.assertIn("1", lies[1].split(", "))  # people come in on this side

    def test_a_building_stands_on_its_own_side(self):
        """Another library would put it down anywhere: on the wrong side, or where the bridge was"""
        for base, words, name in (("tgorge", CAMP, "Tower"), ("tdoors", CAMP, "Tower"), ("triver", RIVER, "House")):
            for number in (1, 2):
                plan, area, told = self.planned(f"{words}, plan {number}", 14, 14, base)
                stand = [(one["name"], tile) for one in plan.standing(area) for tile in one["covers"] if one["name"].startswith(name)]
                self.assertEqual(len(stand), 3 if name == "House" else 1, told)
                bridge, = plan.bridges(area)
                beyond = self.walked(plan, area, self.ends(told)[1], bridge)
                for one, (x, y) in stand:
                    self.assertTrue({(10 * x + a, 10 * y + b) for a in range(-3, 13) for b in range(-3, 13)} & beyond, (one, told))
        self.assertNotRegex(self.planned("a bridge over a gorge, a mill", 14, 14)[2], "Mill at|No room for")  # that one needs a slope, so nobody tries it

    def test_a_road_leads_over_it(self):
        for base, words in (("tgorge", CAMP), ("triver", RIVER)):
            plan, area, told = self.planned(words, base=base)
            self.assertRegex(told, r"\nA road from .*, with a bridge at ")
            road = {tile for tile in plan.shaped.tiles() if any(plan.shaped.edges_of(*tile))}
            net, todo = set(), [min(road)]
            while todo:
                x, y = todo.pop()
                net.add((x, y))
                todo += [to for side, (dx, dy) in enumerate(SIDES) if plan.shaped.edges_of(x, y)[side] and (to := (x + dx, y + dy)) not in net and to in road]
            self.assertEqual(net, road, told)  # one road, with the bridge in it
            self.assertGreaterEqual(sum(x in (0, 11) or y in (0, 11) for x, y in road), 2, told)
            self.assertFalse(plan.shaped.missing())

    def test_where_it_runs_and_where_people_come_in(self):
        for words, runs, way in (("a bridge over a gorge that runs from north to south", 1, "west|east"), ("a bridge over a gorge that runs from east to west", 0, "north|south"), ("a bridge over a gorge, the entrance is in the north", 0, "north")):
            for number in (1, 2, 3):
                plan, _, told = self.planned(f"{words}, plan {number}", 13, 13)
                deep = {spot[runs] for spot, (name, _) in plan.shaped.corner.items() if name == "chasm"}
                self.assertEqual((min(deep), max(deep)), (0, 13), told)
                self.assertRegex(told, rf"\n1 \(way in\): Way out in the (?:{way})")

    def test_a_tileset_without_a_gorge_says_so(self):
        self.assertRegex(self.planned(CAMP, base="triver")[2], "The deep gorge runs from .*, as water: this tileset has nothing closer to it")
        self.assertNotIn("nothing closer", self.planned(RIVER, base="triver")[2])

    def test_too_small_is_told(self):
        with self.assertRaisesRegex(ValueError, r"needs 9 tiles from its near side to its far one and 6 along it, and here are 7 x 7"):
            self.planned(CAMP, 7, 7)

    def test_other_bridges_are_as_before(self):
        """Islands over a chasm, a brook beside the village and a cave have their own rules"""
        for words in ("four islands over a chasm with bridges", "a village with a bridge over a stream", "a lake with a bridge", "a deep gorge", "three clearings"):
            self.assertIsNone(rooms.Wish(words, CHASM[0], 144).crossing, words)
        self.assertIsNone(rooms.Wish("six chambers, a chasm with a bridge", world.CAVE, 144).crossing)

    def test_the_words_of_each_side(self):
        for words, parts in (("a camp, a tower on the other side", [(None, "a camp"), (True, "a tower")]), ("on this side a camp, a hut", [(False, "a camp, a hut")]), ("a mill, a tower and a hut on the far bank of the river", [(None, "a mill"), (True, "a tower and a hut")]),
                             ("a camp and a tower on the other side", [(None, "a camp"), (True, "a tower")]), ("a camp on this side and a tower beyond the bridge", [(False, "a camp"), (True, "a tower")]),
                             ("on the other side of the gorge lies a village, on this side stands a tower", [(True, "a village"), (False, "a tower")])):
            self.assertEqual(gorges.sided(words), parts, words)
        for words, left in ((CAMP, "a traveler's camp, a ruined watchtower"), ("a troll camp at an old bridge that leads over a deep gorge", "a troll camp"), ("a gorge, a rope bridge leads over it, a hut", "a hut"),
                            ("a canyon that runs from north to south, an old bridge over it, a hut by the canyon", "a hut"), ("a wide river with a bridge", "")):
            crossing = rooms.Wish(words, CHASM[0], 144).crossing
            self.assertEqual(", ".join(part for _, part in crossing.parts), left, words)
        self.assertEqual(rooms.Wish("a bridge over a deep dark gorge", CHASM[0], 144).crossing.called, "deep dark gorge")

    def test_a_gorge_never_leaves_the_area_nor_the_bridge(self):
        crossing = rooms.Wish(CAMP, CHASM[0], 400).crossing
        for number in range(300):
            deal = random.Random(number)
            wide, high = deal.randint(9, 32), deal.randint(9, 32)
            cut = gorges.cut((0, 0, wide, high), crossing, deal)
            self.assertTrue(all(0 <= x <= wide and 0 <= y <= high for x, y in cut.band))
            self.assertFalse(cut.band & {*cut.heads[0], *cut.heads[1]})
            self.assertEqual([{cut.side[spot] for spot in head} for head in cut.heads], [{False}, {True}])
            self.assertGreaterEqual(len(cut.tiles), 3)  # one of them at least is all over the deep: only that one is found as a bridge

    def test_a_gorge_with_a_bridge_gets_a_land_that_has_one(self):
        """In the country it was a pond"""
        for name, words, file in (("Stone Bridge", CAMP, "trm02"), ("Troll Bridge", "a bridge over a ravine", "trm02"), ("Dark Woods", "a bridge over a gorge in the forest", "ttf01"), ("Bridge", "a bridge over a canyon in the desert", "ttd01"),
                                  ("River Bridge", RIVER, "ttr01"), ("Old Bridge", "", "ttr01")):
            self.assertEqual(insides.fitting(name, words)[0], file, words)
        self.assertEqual(insides.in_climate("trm02", "snow"), "tts01")


if __name__ == "__main__":
    unittest.main(verbosity=1)
