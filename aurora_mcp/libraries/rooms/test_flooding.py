"""Tests of the water that stands in rooms: which words mean it, where it lies, and who sees it afterwards. Only the small made-up game is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import paper
import shelf
import test_smallgame
from module_check import load_gff

shelf.load()
import flooding  # noqa: E402  the shelf knows where it stands


def world():
    """The small game with the sheets of water that the real one has among its things"""
    small = test_smallgame.with_lids()  # a pearl on a pedestal can be taken, and that is heard
    return small.with_files({f"{code}{n}x{n}.utp": small.files["plc_barrel.utp"] for code in flooding.CODES.values() for n in flooding.SIDES})


class Words(unittest.TestCase):
    def test_what_the_plan_hears_and_what_stands_on_the_floor(self):
        """The planner took "a flooded cellar" for a cellar with a lake in it, and where the tileset has no water it was "not understood" """
        for text, rest, about, deep in (("a hall, a flooded cellar", "a hall, a cellar", "cellar", 0.45), ("a temple, half under water, a hall", "a temple, a hall", "temple", 0.6),
                                        ("a crypt with knee-deep water", "a crypt", "crypt", 0.45), ("a kitchen, waist-deep water in the cellar", "a kitchen, the cellar", "cellar", 0.95)):
            left, floods = flooding.taken(text)
            self.assertEqual((left, [(one.about, one.deep) for one in floods]), (rest, [(about, deep)]), text)
        self.assertEqual([one.color for one in flooding.said("the hall is flooded, knee-deep sea water in the crypt")], ["green", "blue"])

    def test_what_is_no_water_on_a_floor(self):
        """A village by a flooded river is no room, a cave has a lake of its own, and "the cellar is not flooded" is dry"""
        for text in ("a flooded valley", "a flooded cave", "the cellar is not flooded", "a barrel of water", "a village by the water", "a harbor under a blue sky"):
            self.assertEqual(flooding.taken(text), (text, []), text)
        self.assertEqual(flooding.taken("half under water, two rooms", wet=True)[1], [])  # its tileset has water of its own
        for text in ("two cells, a flooded cellar", "two cells, a cellar with knee-deep water"):  # but not in that room, and none of that depth
            self.assertEqual([one.about for one in flooding.taken(text, wet=True)[1]], ["cellar"], text)

    def test_the_sheets_cover_each_tile_once(self):
        tiles = {(x, y) for x in range(5) for y in range(4)} - {(4, 3)}
        rows = flooding.sheets(tiles)
        self.assertEqual(sorted((x + a, y + b) for wide, x, y in rows for a in range(wide) for b in range(wide)), sorted(tiles))
        self.assertEqual((rows[0], len(rows)), ((4, 0, 0), 4))  # and not one for each of nineteen tiles

    def test_a_wish_for_it_is_heard(self):
        wish = "A temple with a hall. On the right is a flooded passage. The cellar is flooded."
        water = [(one.kind, one.words, one.how) for one in demands.heard(wish) if one.kind == "looks" and flooding.said(one.words)]
        self.assertEqual(water[0], ("looks", "a flooded passage", 'furnish(area="AREA", what="flooded", where="the passage")'))
        self.assertIn('what="is flooded", where="the cellar"', water[1][2])

    def test_a_room_that_shall_be_dry_is_no_new_one(self):
        """ "The kitchen shall be dry" asked for a kitchen, and "dry" was left over"""
        for wish in ("The kitchen shall be dry.", "Drain the kitchen.", "The old kitchen is dry again."):
            self.assertEqual([(one.kind, one.how) for one in demands.heard(wish)], [("looks", 'furnish(area="AREA", what="dry", where="the kitchen")')], wish)
        self.assertEqual([one.kind for one in demands.heard("An inn. The cellar is dry.")].count("room"), 2)  # and that one is new

    def test_its_color_belongs_to_it_and_no_lake_comes_into_the_house(self):
        """Of "a cellar flooded with blue water" the color was left over, and the plan of the cellar got a room called water"""
        for wish, words in (("A cellar flooded with blue water.", "flooded with blue water"), ("The crypt is flooded with dark water.", "is flooded with dark water"), ("A cellar with knee-deep water and three barrels.", "knee-deep water")):
            some = demands.heard(wish)
            self.assertEqual([one.words for one in some if flooding.said(one.words)], [words], wish)
            self.assertFalse([one.words for one in some if one.kind == "area" and "water" in one.words], wish)
            self.assertNotIn("water", next(one.how for one in some if one.kind == "room"), wish)
        self.assertEqual([one.color for one in flooding.said("the kitchen, flooded with blue water")], ["blue"])


class OnPaper(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(world()))

    def water(self, area):
        return flooding.wet_tiles(load_gff(self.module.files()[f"{area}.git"])[0])

    def test_it_lies_in_the_room_that_was_named_and_goes_again(self):
        self.module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="a hall, a flooded chamber")
        rooms = {name: paper.aurora_mcp.jobs().rooms_in("hall")[n][0] for n, name in paper.aurora_mcp.jobs().rooms_in("hall").names.items()}
        there = self.water("hall")
        self.assertTrue(there)
        self.assertLessEqual(there.keys(), rooms["chamber"])
        self.assertEqual({round(high, 2) for high in there.values()}, {flooding.USUAL})
        said = str(self.module.call("furnish", area="Hall", what="waist-deep water", where="the hall"))
        self.assertIn("Water stands 0.95 m high", said)
        self.assertEqual(there.items() - self.water("hall").items(), set())  # that of the chamber stays
        self.module.call("furnish", area="Hall", what="dry", where="the hall")
        self.assertEqual(self.water("hall"), there)
        state = lambda: demands.checked(demands.heard("Drain the chamber."), self.module.files(), ["hall"])[0].state
        self.module.call("furnish", area="Hall", what="dry", where="the chamber")
        self.assertEqual(state(), demands.THERE)

    def test_a_room_with_water_is_not_all_of_the_house(self):
        """"A hall, a chamber with knee-deep water" stood under water from the door to the last corner"""
        self.module.call("new_area", name="House", tileset="tkeep", width=10, height=10, rooms="a hall, a chamber with knee-deep water")
        rooms = paper.aurora_mcp.jobs().rooms_in("house")
        self.assertLessEqual(self.water("house").keys(), next(rooms[n][0] for n, name in rooms.names.items() if name == "chamber"))
        self.assertTrue(self.water("house"))

    def test_a_check_sees_it(self):
        some = lambda: [one.state for one in demands.checked([demands.Demand("a flooded chamber", "looks", about="chamber", start=0)], self.module.files(), ["hall"])]
        self.module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="a hall, a chamber")
        self.assertEqual(some(), [demands.MISSING])
        self.module.call("furnish", area="Hall", what="flooded", where="the chamber")
        self.assertEqual(some(), [demands.THERE])


if __name__ == "__main__":
    unittest.main()
