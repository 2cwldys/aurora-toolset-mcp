"""Tests of rooms with a size, on pretend lands and in the small game of test_smallgame.py: neither the game nor the toolset is needed"""
import re
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used

import demands
import measures
import paper
import shelf
import test_smallgame as small

if not shelf.SHELF:
    shelf.load()


class Said(unittest.TestCase):
    def test_a_size_belongs_to_its_room(self):
        for words, bare, sizes in (("a hall 20 m long with a throne", "a hall with a throne", [("hall", {"long": 20})]), ("a great hall forty meters long and twenty meters wide, a kitchen", "a great hall, a kitchen", [("great hall", {"long": 40, "wide": 20})]),
                                   ("a hall of 20 by 30 m", "a hall", [("hall", {"long": 20, "wide": 30})]), ("a 40 m long and 20 m wide throne room", "a throne room", [("throne room", {"long": 40, "wide": 20})]),
                                   ("a square 40 m wide", "a square", [("square", {"wide": 40})]), ("a tower that is about 30 m high", "a tower", [("tower", {"high": 30})]), ("a hall with a table 3 m long", "a hall with a table 3 m long", []), ("two  halls", "two  halls", [])):
            self.assertEqual(measures.taken(words), (bare, sizes), words)
        self.assertAlmostEqual(measures.meters("a hundred feet long")["long"], 30.48)

    def test_a_size_goes_back_to_its_room(self):
        self.assertEqual(measures.put_back("a large taproom, a kitchen", [("tavern", {"wide": 30})]), "a large taproom 30 m wide, a kitchen")
        self.assertEqual(measures.put_back("a living room, a kitchen", [("hut", {"wide": 5})]), "a living room, a kitchen, hut 5 m wide")
        self.assertEqual(measures.put_back("a hall 20 m long", [("hall", {"long": 20})]), "a hall 20 m long")

    def test_a_wish_hands_it_on(self):
        for wish, call in (("A hall 20 m long with a throne.", 'new_area(name="Hall", rooms="a hall 20 m long")'), ("A 30 m long hall with two guards.", 'new_area(name="Hall", rooms="a 30 m long hall")'),
                           ("A dungeon with a chamber of 20 by 30 meters and a cell.", 'new_area(name="Dungeon", rooms="a dungeon, a chamber of 20 by 30 meters, a cell")'), ("A square 40 m wide with a fountain.", 'new_area(name="Square", rooms="a square 40 m wide, a fountain")')):
            self.assertIn(call, [one.how for one in demands.heard(wish)], wish)
        self.assertEqual([(one.words, one.many) for one in demands.heard("A dungeon with a 40 m long hall and a cell.") if one.kind == "room"], [("40 m long hall", 1), ("a cell", 1)])  # and not forty of them
        self.assertEqual([(one.words, one.about) for one in demands.heard("A tavern 20 m wide with a table 3 m long.") if one.kind == "looks"], [("20 m wide", "A tavern"), ("3 m long", "a table")])


class Made(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(small.world()))

    def made(self, name, words, size=10):
        """What new_area says of the sizes, and those of the rooms with a name, in meters"""
        said = str(self.module.call("new_area", name=name, tileset="tkeep", width=size, height=size, rooms=words)[0])
        every = paper.aurora_mcp.jobs().rooms_in(name.lower())
        return [line for line in said.splitlines() if "of open floor" in line or "NOT as said" in line], {name: sorted(10 * (max(side) - min(side)) for side in zip(*every[n][0])) for n, name in every.names.items()}

    def test_it_is_as_long_as_was_said(self):
        for n, (words, room, sides) in enumerate((("a hall 40 m long and 20 m wide, a kitchen", "hall", [20, 40]), ("a kitchen, a hall 30 by 30 m", "hall", [30, 30]), ("a 50 m long hall, a kitchen", "50 m long hall", [30, 50]))):
            said, has = self.made(f"Keep{n}", words)
            self.assertEqual(next(those for name, those in has.items() if "hall" in name), sides, (words, has))
            self.assertRegex(" ".join(said), rf"Hall, has {'30 x 30' if n == 1 else '40 x 20' if not n else '50 x 30'} m of open floor$")

    def test_what_it_can_not_be_is_said(self):
        self.assertRegex(" ".join(self.made("One", "a hall, a kitchen 15 m wide")[0]), r"Kitchen, has 20 x 10 m of open floor. Rooms grow in steps of 10 m, so 15 m became 20")
        said = self.made("Two", "a hall 12 m high, a corridor 60 m long")[0]
        self.assertEqual([re.sub(r"\. .*", "", line) for line in said], ["NOT as said: 12 m high", "NOT as said: no room of the plan is a corridor of 60 m"])
        self.assertIn("about 6 floors", " ".join(measures.too_high("tower", {"high": 30})))

    def test_wide_is_no_wide_area(self):
        """ "A tavern 30 m wide" lay in an area of 18 x 18 tiles, for "wide" is a large one"""
        side = lambda name, words: int(re.search(r"(\d+) x \d+ tiles", str(self.module.call("new_area", name=name, tileset="tkeep", rooms=words)[0]))[1])
        self.assertEqual(side("Home", "a hall 20 m wide"), side("House", "a hall"))
        self.assertGreater(side("Barn", "a wide hall"), side("Shed", "a hall 20 m wide"))

    def test_the_check_measures(self):
        self.made("Keep", "a hall 40 m long, a kitchen")
        look = lambda words, about: [(one.state, one.why) for one in demands.checked([demands.Demand(words, "looks", about=about)], self.module.files(), ["keep"])][0]
        self.assertEqual(look("40 m long", "A hall"), (demands.THERE, ""))
        self.assertEqual(look("20 m long", "A hall")[0], demands.WRONG)
        self.assertRegex(look("20 m long", "A hall")[1], r"^it is \d+ x \d+ m$")
        self.assertEqual(look("12 m high", "A hall"), (demands.WRONG, "the walls of a tileset have one height"))
        self.assertEqual(look("50 m long", "a corridor"), (demands.WRONG, "a passage is as long as its rooms lie apart"))
        self.assertEqual([one.state for one in demands.checked([demands.Demand("a 40 m long hall", "room"), demands.Demand("a 20 m long hall", "room")], self.module.files(), ["keep"])], [demands.THERE, demands.WRONG])


if __name__ == "__main__":
    unittest.main()
