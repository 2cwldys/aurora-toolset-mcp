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

import creatures
import demands
import emptied
import jobs
import onground
import paper
import shelf
import test_smallgame as small
from land import edge

if not shelf.SHELF:
    shelf.load()


class Grass(unittest.TestCase):
    def test_how_high_the_grass_of_a_land_grows(self):
        """It is in the .set file, and nobody had looked: the boards of a stage were lower"""
        sets = {"high.set": "[GENERAL]\nName=HIGH\n[GRASS]\nGrass=1\nDensity=5.000\nHeight=1.200\nAmbientRed=0.5\n[TERRAIN TYPES]\nHeight=9", "none.set": "[GRASS]\nGrass=0\nHeight=2.0\n[PRIMARY RULES]", "old.set": "[GENERAL]\nName=OLD"}
        def found(name, haks=()):
            if name not in sets:
                raise ValueError(name)
            return sets[name].encode(), "here"
        area = lambda name: SimpleNamespace(set=name)
        files = {f"{one}.are": area(tileset) for one, tileset in (("meadow", "HIGH"), ("snow", "none"), ("hall", "old"), ("lost", "gone"))}
        with mock.patch.object(onground.terrain, "found_file", found), mock.patch.object(onground.terrain, "load_gff", lambda data: ({"Tileset": data.set}, "ARE ")):
            self.assertEqual([onground.blades(files, those) for those in (["Meadow"], ["snow"], ["hall"], ["lost"], ["nowhere"], [], ["snow", "meadow"])], [1.2, 0.0, 0.0, 0.0, 0.0, 0.0, 1.2])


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

    def test_a_road_is_walked_from_one_end_to_the_other(self):
        """A guard who walked along the path went around in the grass: nobody but a thing knew where the path was"""
        self.assertEqual(onground.down_the_road(self.plan.land("land")) in ([(35.0, y * 10 + 5.0) for y in range(6)], [(35.0, y * 10 + 5.0) for y in range(5, -1, -1)]), True)
        self.plan.roadside = lambda area: self.spots("by the path")
        beside, down = jobs.Jobs.roads(self.plan, "land")
        self.assertEqual(({(x > 35, way) for x, _, way in beside}, len(down)), ({(True, 90.0), (False, 270.0)}, 6))  # who stands in the east looks to the west, over the road
        self.plan.roadside = lambda area: []
        self.assertEqual(jobs.Jobs.roads(self.plan, "land"), ([], []))

    def test_the_water_is_what_lies_there(self):
        self.assertTrue(all(3 < abs(x - 5) < 6 for x, _ in self.spots("a bench by the stream")))
        self.assertTrue(all(40 <= x <= 60 and y < 25 for x, y in self.spots("a bench beside the lake")))
        self.assertTrue(all(self.wet(x, y) for x, y in onground.within(self.plan, "land")))
        self.wet = lambda x, y: False
        self.assertEqual(onground.within(self.plan, "land"), [])  # the lakes of the game are too deep to stand in

    def test_what_blocks_the_road_stands_on_it(self):
        """ "A cart stands in the middle of the street" stood in the middle of the village, and the street was nobody's"""
        for words in ("a cart blocks the road", "a cart in the middle of the street", "a log lies across the old road", "a barrel on the path"):
            hit = onground.IN.search(words)
            self.assertTrue(hit["road"], words)
            spots = onground.within(self.plan, "land", hit)
            self.assertEqual({x for x, _ in spots}, {35.0}, words)
            self.assertTrue(onground.lies_by(self.plan, "land", hit["how"], *spots[0]), words)
            self.assertFalse(onground.lies_by(self.plan, "land", hit["how"], 15, 22), words)
        self.assertEqual({*onground.on_the_road(self.plan, "land").values()}, {90})  # the road leads from south to north, so what lies across looks east
        self.edges = {at: name for at, name in self.edges.items() if name != "road"}
        self.assertEqual(onground.within(self.plan, "land", onground.IN.search("a cart blocks the road")), [])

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
                                  ("A forest with a path. By the path stands a barrel.", "By the path", "a barrel by the path")):
            kind, about, how = self.ways(wish)[words]
            self.assertIn((kind, how), [("thing", f'furnish(area="AREA", what="{what}")'), ("thing", f'make_thing(what="{what}", area="AREA")')], wish)  # without the game nobody has a signpost ready
            self.assertIn(about, self.ways(wish))

    def test_the_middle_of_the_street_is_one_place(self):
        """ "In the middle" was that of a room, and "street" was left over, or became a second area"""
        ways = self.ways("A cart stands in the middle of the street in a village.")
        self.assertEqual(ways["in the middle of the street"][:2], ("thing", "A cart"))
        self.assertEqual({*ways}, {"A cart", "in the middle of the street", "a village"})
        self.assertIn('rooms="a village, a road"', ways["a village"][2])  # somebody has to lay it
        ways = self.ways("A cart blocks the street in a village.")
        self.assertEqual({*ways}, {"A cart", "blocks the street", "a village"})
        self.assertNotIn("road", self.ways("A cart blocks the street in a city.")["a city"][2])  # that is all street
        for wish, does in (("A wounded thief lies in the middle of the road in a forest.", "lies in the middle of the road"), ("A beggar sits in the middle of the street of a village.", "sits in the middle of the street")):
            self.assertEqual(self.ways(wish)[does][0], "doing", wish)
            self.assertNotIn("", [kind for kind, *_ in self.ways(wish).values()], wish)
        self.assertIn("in the middle", self.ways("A chest stands in the middle of a hall."))

    def test_what_another_library_has_heard_stands_there_too(self):
        """"A snowman stands by the lake": make_thing has the snowman, and nobody asked where it stood"""
        ways = self.ways("A village with a lake. A snowman stands by the lake.")
        self.assertEqual(ways["A snowman"], ("thing", "", 'make_thing(what="A snowman by the lake", area="AREA")'))
        self.assertEqual(ways["by the lake"], ("thing", "A snowman", 'make_thing(what="A snowman by the lake", area="AREA")'))

    def test_a_lake_in_a_forest_has_water(self):
        """ The tileset called Forest has a pit instead"""
        self.assertNotIn("ttf01", self.ways("A lake in a forest.")["A lake"][2])

    def test_the_ground_and_what_is_none(self):
        self.assertEqual(self.ways("A city street with a smithy.")["A city street"][0], "area")
        self.assertNotIn("land", str(self.ways("A tavern with a maid with a bucket of water.").get("a bucket of water")))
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


class Beside(unittest.TestCase):
    def test_what_is_a_part_of_the_ground_has_a_beside_too(self):
        """The well of a village is a tile and no object: a bench "by the well" stood 8 m away, and the answer said that no well is known"""
        well, house = (SimpleNamespace(stands=lambda x, y, far=far: max(abs(x - 25), abs(y - 25)) > far) for far in (0.9, 4.2))
        spots = onground.around_it(well, (25, 25), [(2, 2)], True)
        self.assertTrue(spots and all(1 < math.dist(spot, (25, 25)) < 4 for spot in spots), spots)
        spots = onground.around_it(house, (25, 25), [(2, 2)], False)
        self.assertTrue(spots and all(4.1 < max(abs(x - 25), abs(y - 25)) < 7 for x, y in spots), spots)
        far = lambda tag, *at: onground.from_building({"Tag": tag, "X": 25.0, "Y": 25.0, "Covers": [(2, 2)]}, at)
        self.assertEqual((far("Well", 33, 25), far("House 1", 33, 25), far("House 1", 26, 26)), (8, 3, 0))

    def test_by_the_well_is_beside_it(self):
        """"A bench by the well" stood where there was room, and nobody asked for more"""
        for wish, words in (("A village with a well. A bench stands by the well.", "by the well"), ("A village with a well. By the well stands a bench.", "By the well"), ("A village with a well. A bench beside the well.", "beside the well")):
            heard = {one.words: (one.kind, one.about.lower()) for one in demands.heard(wish)}
            self.assertEqual(heard.get(words), ("thing", "a bench"), wish)
        module = self.enterContext(paper.opened(small.world()))
        module.call("new_area", name="Hall", tileset="tkeep", width=8, height=8, rooms="a large hall")
        module.call("furnish", area="Hall", what="a table")
        module.call("furnish", area="Hall", what="a barrel by the table")
        root = demands.opened(module.files()["hall.git"])
        table, barrel = (next(demands.spot(one)[:2] for one in root["Placeable List"] if word in creatures.called(one).lower()) for word in ("table", "barrel"))
        self.assertLess(math.dist(table, barrel), 4)


class Made(unittest.TestCase):
    """What make_thing does with such words, see jobs.on_the_ground"""
    def setUp(self):
        self.work = SimpleNamespace(is_outside=lambda area: True, ground=lambda area: SimpleNamespace(things=[]))
        self.wade = [(5.0, 25.0)]
        for name, new in (("within", lambda plan, area, hit=None: self.wade), ("beside", lambda plan, area, hit: [(38.4, 25.0)])):
            self.enterContext(mock.patch.object(onground, name, new))
        self.put = lambda sentence: jobs.Jobs.on_the_ground(self.work, "wood", sentence)

    def test_the_words_become_a_spot(self):
        self.assertEqual(self.put("a mossy altar with runes by the path"), ("a mossy altar with runes at 38.4, 25", ""))
        self.assertEqual(self.put("a black obelisk stands in the stream"), ("a black obelisk at 5, 25", ""))
        for same in ("a painting of a boat in the water", "a mossy altar", "a barrel by the water barrel"):
            self.assertEqual(self.put(same), (same, ""))

    def test_a_lake_is_too_deep(self):
        self.wade = []
        self.assertEqual(self.put("an obelisk in the lake"), ("an obelisk at 38.4, 25", "NOT in the lake: the water here is too deep to stand in, so it is at the shore"))

    def test_before_the_inn_is_before_its_door(self):
        """"A cart in front of the inn" stood beside it, at whichever wall had room, and so did a kennel in its garden"""
        flat = SimpleNamespace(stands=lambda x, y: not (20 <= x <= 40 and 20 <= y <= 30), up=lambda x, y: 0.0)
        work = SimpleNamespace(is_outside=lambda area: True, standing=lambda area: [{"name": "Inn", "covers": [(2, 2), (3, 2)]}], called_so=lambda area, name, rows: rows if "inn" in name else [])
        work.at_the_house = lambda *given: jobs.Jobs.at_the_house(work, *given)
        around = [(16.5, 25.0), (30.0, 32.5), (43.5, 25.0), (30.0, 17.5)]
        for door, ahead, axis in (((30.0, 20.0), (0, -1), 1), ((40.0, 25.0), (1, 0), 0)):
            with mock.patch.object(onground, "front_of", lambda *_: (door, ahead)), mock.patch.object(onground, "ground_of", lambda *_: flat), mock.patch.object(onground, "around_it", lambda *_: around):
                where, work.ground = {}, lambda area: SimpleNamespace(things=[])
                for how in ("in front of", "before", "outside", "behind", "in the garden of"):
                    said, told = jobs.Jobs.on_the_ground(work, "green", f"a red cart {how} the inn")
                    self.assertRegex(said, r"^a red cart at [\d.]+, [\d.]+$", how)
                    where[how] = [float(one) for one in said.removeprefix("a red cart at ").split(", ")]
                    self.assertEqual(told, "")
                before = {how: (at[axis] - door[axis]) * ahead[axis] > 0 for how, at in where.items()}
                self.assertEqual(before, {"in front of": True, "before": True, "outside": True, "behind": False, "in the garden of": False}, (door, where))
        for same in ("a red cart beside the inn", "a red cart in front of the temple"):  # what make_thing knows of itself, and a house that is not there
            self.assertEqual(jobs.Jobs.on_the_ground(work, "green", same), (same, ""))

    def test_a_gate_stands_in_the_gap_of_the_palisade(self):
        import enclosing
        ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.4, [], (0, 0), lambda x, y: True, wanted="west")
        pieces = [{"LocName": "Palisade", "X": x, "Y": y} for x, y, _ in ring.pieces]
        work = SimpleNamespace(haks=lambda: (), shown=lambda area: "Camp", drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"camp.git": b""})), ground=lambda area: SimpleNamespace(stands=lambda x, y: True))
        work.in_the_gap = lambda *given: jobs.Jobs.in_the_gap(work, *given)
        put = lambda sentence: jobs.Jobs.on_the_ground(work, "camp", sentence)
        with mock.patch.object(jobs, "load_gff", lambda data: ({"Placeable List": pieces}, "GIT ")), mock.patch.object(jobs, "names_of", lambda one: [one["LocName"]]), mock.patch.object(onground.walk, "ground_of", lambda *_: (-1.5, -0.2, 1.5, 0.2)):
            x, y = ring.gap
            for said in ("an open gate in the gap of the palisade", "an open gate in the gap of the palisade in the west"):
                self.assertEqual(put(said), (f"an open gate at {x:.4g}, {y:.4g} facing west", ""))
            with self.assertRaisesRegex(ValueError, "No fence goes around anything in Camp yet"):
                put("an open gate in the gap of the fence")

    def test_a_path_is_found_by_its_name(self):
        for name in ("the path", "path", "the old road", "the roadside", "the road's edge"):
            self.assertTrue(onground.A_ROAD.fullmatch(name), name)
        self.assertFalse(onground.A_ROAD.fullmatch("the street lamp"))


class Empty(unittest.TestCase):
    def test_it_stays_empty_and_the_check_looks(self):
        module = self.enterContext(paper.opened(small.world()))
        module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="three kitchens, the third kitchen is empty")
        state = lambda which: demands.checked([demands.Demand(f"the {which} is empty", "looks", about="three kitchens")], module.files(), ["hall"])[0]
        self.assertEqual((state("third").state, state("first").state), (demands.THERE, demands.WRONG))
        self.assertRegex(state("first").why, r"^\d+ pieces stand in it$")


if __name__ == "__main__":
    unittest.main()
