"""Tests of the things that a wish puts into one of several rooms: which room is meant, and whether they stand in it. Only the small made-up game is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import paper
import roomsense
import shelf
import test_smallgame

shelf.load()
import asked  # noqa: E402  the shelf knows where they stand
import fittings  # noqa: E402
import wherein

THINGS = [{"path": ["Miscellaneous", name], "resref": code, "tab": "Standard"} for name, code in (("Chest", "plc_chest1"), ("Barrel", "plc_barrel"), ("Altar", "plc_altar"))]


def of_things(wish):
    """{the words of a place: whose it is, and the first call}"""
    with mock.patch.object(fittings, "rows", lambda *_: THINGS):
        return {one.words: (one.about, one.how.split("\n")[0]) for one in demands.heard(wish) if one.about and wherein.INSIDE.match(one.words) and "where=" in one.how}


class Words(unittest.TestCase):
    def test_which_of_several_rooms(self):
        """"In the second lies a skeleton" behind "a prison with three cells" was looked for in a thing called second"""
        wish = "A prison with three cells. In the second lies a skeleton. An old man sits in the first and weeps. A guard walks from the first to the last. An altar stands in the third."
        dead = [{"path": ["Undead", "Skeleton"], "resref": "nw_skeleton", "tab": "Standard"}]
        with mock.patch.object(fittings, "rows", lambda *_: THINGS), mock.patch.object(asked, "rows", lambda: dead):
            calls = {one.words: one.how.split("\n")[0] for one in demands.heard(wish) if one.start > 20}
        for words, said in (("a skeleton", "a skeleton lies in the second cell"), ("An old man", "An old man sits in the first cell and weeps"), ("A guard", "A guard walks from the first cell to the last cell"), ("An altar", 'what="An altar", where="the third cell"')):
            self.assertIn(said, calls[words])
        self.assertEqual(roomsense.in_which("in the second cell, in the first", "three guards in a hall"), "in the second cell, in the first")  # nobody counted rooms
        self.assertEqual(roomsense.in_which('make_person(who="a dog in the second one")', "two caves, a hall"), 'make_person(who="a dog in the second cave")')
        wet = next(one for one in demands.heard("A temple with three chambers. The first is flooded.") if "flooded" in one.words)
        self.assertEqual((wet.words, wet.how), ("The first is flooded", 'furnish(area="AREA", what="is flooded", where="the first chamber")'))

    def test_the_room_stands_behind_it_or_before_it(self):
        call = 'furnish(area="AREA", what="%s", where="%s")'
        for wish, wanted in (("An altar stands in the second room, and two barrels in the third.", {"in the second room": ("An altar", call % ("An altar", "the second room")), "in the third": ("two barrels", call % ("two barrels", "the third room"))}),
                             ("In the last chamber stands an altar.", {"In the last chamber": ("an altar", call % ("an altar", "the last chamber"))}),
                             ("A chest guarded by a thief stands in the last chamber.", {"in the last chamber": ("A chest", call % ("A chest", "the last chamber"))})):
            self.assertEqual(of_things(wish), wanted, wish)

    def test_two_things_share_the_room_of_their_sentence(self):
        with mock.patch.object(fittings, "rows", lambda *_: THINGS):
            those = [one for one in demands.heard("An altar and a chest stand in the last chamber. A barrel stands outside.") if one.kind == "thing" and not one.about]
        self.assertEqual([one.words for one in those if 'where="the last chamber"' in one.how], ["An altar", "a chest"])
        self.assertEqual(len(those), 3)

    def test_what_is_no_room_of_several(self):
        """ "The middle" and "the wall" are parts of a room, and the hall is a room only if the wish has one"""
        for wish in ("An altar stands in the middle.", "A chest stands in the grass.", "A chest stands in the corner."):
            self.assertEqual(of_things(wish), {}, wish)


class OnPaper(unittest.TestCase):
    def test_the_first_and_the_last_are_not_the_same_room(self):
        """Whoever waits "in the first cave" was sought by a name that no room has, and "in the first cell" was true in any of the cells"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="a hall, a chamber")
            floors = [{(int(one["X"] // 10), int(one["Y"] // 10)) for _, one in fittings.rooms_meant(words, module.files(), ["hall"])} for words in ("the first room", "the last room", "the second cave", "the seventh room")]
        self.assertTrue(floors[0] and floors[1] and not floors[0] & floors[1])
        self.assertEqual(floors[2:], [floors[1], set()])

    def test_it_counts_where_it_stands(self):
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=10, height=10, rooms="a hall, a chamber")
            one = next(one for one in wherein.settles("A bench stands in the chamber.", [demands.Demand("a chamber", "room", start=-1), demands.Demand("A bench", "thing", start=0, how='furnish(area="AREA", what="A bench")')]) if one.about)
            state = lambda: wherein.checks(one, module.files(), ["hall"])[0]
            self.assertEqual(state(), demands.WRONG)  # the hall has two, and the chamber is a store
            module.call("furnish", area="Hall", what="a bench", where="the chamber")
            self.assertEqual(state(), demands.THERE)


if __name__ == "__main__":
    unittest.main()
