"""Tests of things that stand by a path or in the water, and of rooms that stay empty, in the small game of test_smallgame.py: neither the game nor the toolset is needed"""
import itertools
import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used

import demands
import emptied
import onground
import paper
import shelf
import test_smallgame as small
from land import edge

if not shelf.SHELF:
    shelf.load()


class Country(unittest.TestCase):
    """A land of 6 x 6 tiles: a road through its middle column, a stream through the first one, and a lake in the southeast"""
    def setUp(self):
        self.edges = {edge(3, y, 0): "road" for y in range(-1, 6)} | {edge(0, y, 0): "stream" for y in range(-1, 6)}
        self.corner = {(x, y): ("water" if x >= 5 and y <= 1 else "grass", 0) for x in range(7) for y in range(7)}
        tiles = [*itertools.product(range(6), repeat=2)]
        land = SimpleNamespace(set=SimpleNamespace(called={}, terrains=("grass", "water"), models={}, tiles={}, file="x"), size=(6, 6), corner=self.corner, tiles=lambda: tiles, edges_of=lambda x, y: [self.edges.get(edge(x, y, side), "") for side in range(4)])
        self.wet = lambda x, y: abs(x - 5) < 2
        ground = SimpleNamespace(stands=lambda x, y: not (x > 46 and y < 14), wet=lambda x, y: self.wet(x, y))
        self.plan = SimpleNamespace(land=lambda area: land)
        for what, new in (("ground_of", lambda plan, area: ground),):
            self.enterContext(mock.patch.object(onground, what, new))

    def spots(self, words):
        return onground.beside(self.plan, "land", onground.BY.search(words))

    def test_beside_a_road_is_not_on_it(self):
        spots = self.spots("a signpost by the path")
        self.assertTrue(spots)
        self.assertEqual({round(abs(x - 35), 1) for x, _ in spots}, {3.4})
        self.assertLess(math.dist(spots[0], (30, 30)), math.dist(spots[-1], (30, 30)))

    def test_the_water_is_what_lies_there(self):
        self.assertTrue(all(3 < abs(x - 5) < 6 for x, _ in self.spots("a bench by the stream")))
        self.assertTrue(all(40 <= x <= 60 and y < 25 for x, y in self.spots("a bench beside the lake")))
        self.assertTrue(all(self.wet(x, y) for x, y in onground.within(self.plan, "land")))
        self.wet = lambda x, y: False
        self.assertEqual(onground.within(self.plan, "land"), [])  # the lakes of the game are too deep to stand in

    def test_the_check_measures_from_there(self):
        for words, spot, right in (("by the path", (38, 22), True), ("by the path", (15, 22), False), ("in the water", (5, 22), True), ("in the water", (25, 22), False), ("on the table", (5, 5), None)):
            self.assertIs(onground.lies_by(self.plan, "land", words, *spot), right, words)

    def test_no_ground_is_meant(self):
        for words in ("a barrel by the water barrel", "a table in the lake house", "a letter by the king"):
            self.assertIsNone(onground.BY.search(words) or onground.IN.search(words), words)


class Heard(unittest.TestCase):
    def ways(self, wish):
        return {one.words: (one.kind, one.about, one.how.splitlines()[0] if one.how else "") for one in demands.heard(wish)}

    def test_where_a_thing_stands_is_heard(self):
        for wish, words, what in (("A forest with a path. A signpost stands by the path.", "by the path", "A signpost by the path"), ("A village with a stream. A statue stands in the water.", "in the water", "A statue in the water"),
                                  ("A forest with a path. By the path stands a signpost.", "By the path", "a signpost by the path")):
            kind, about, how = self.ways(wish)[words]
            self.assertEqual((kind, how), ("thing", f'furnish(area="AREA", what="{what}")'), wish)
            self.assertIn(about, self.ways(wish))

    def test_a_lake_in_a_forest_has_water(self):
        """ The tileset called Forest has a pit instead"""
        self.assertNotIn("ttf01", self.ways("A lake in a forest.")["A lake"][2])

    def test_the_ground_and_what_is_none(self):
        self.assertEqual(self.ways("A city street with a smithy.")["A city street"][0], "area")
        self.assertNotIn("a bucket of water", self.ways("A tavern with a maid with a bucket of water."))
        gate = self.ways("A temple gate with two guards.")
        self.assertEqual(gate["A temple gate"], ("area", "", 'new_area(name="Temple Gate", rooms="a temple gate")'))

    def test_the_ground_is_no_material(self):
        """"A gong in the water" was one made of water"""
        import maker
        self.assertNotIn("water", str(maker.understood("a gong in the water")[1:3]).lower())
        self.assertEqual(maker.understood("a gong in the water")[1:3], maker.understood("a gong")[1:3])

    def test_one_of_them_is_empty(self):
        for wish, words, rooms in (("A dungeon with three cells. The third is empty.", "The third is empty", "three cells, the third cell is empty"), ("A cave with four chambers: the last chamber is empty.", "the last chamber is empty", "four chambers, the last chamber is empty"),
                                   ("A dungeon with three cells. The first and the third are empty.", "The first and the third are empty", "three cells, the first cell is empty, the third cell is empty")):
            ways = self.ways(wish)
            self.assertEqual(ways[words][:2], ("looks", rooms.partition(",")[0]), wish)
            self.assertIn(rooms, " ".join(how for *_, how in ways.values()), wish)
        self.assertNotIn("The third is empty", self.ways("A crypt with four coffins. The third is empty."))  # a coffin is no room


class Empty(unittest.TestCase):
    def test_it_stays_empty_and_the_check_looks(self):
        module = self.enterContext(paper.opened(small.world()))
        module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="three kitchens, the third kitchen is empty")
        state = lambda which: demands.checked([demands.Demand(f"the {which} is empty", "looks", about="three kitchens")], module.files(), ["hall"])[0]
        self.assertEqual((state("third").state, state("first").state), (demands.THERE, demands.WRONG))
        self.assertRegex(state("first").why, r"^\d+ pieces stand in it$")


if __name__ == "__main__":
    unittest.main()
