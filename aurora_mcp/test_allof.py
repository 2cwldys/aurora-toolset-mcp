"""Tests of many things in a few words: who is meant by "every chest" and "all creatures in room 3"."""
import re
import unittest

import test_harness as base  # noqa: F401  (first: it keeps the tests away from the user's own files)
import allof
import aurora_mcp
import test_panels
from module_check import load_gff, read_module, variables_of

THINGS = [("placeable", 0, {"Tag": "Chest_01", "LocName": "Old Chest", "X": 5, "Y": 5, "Useable": 1, "Locked": 1}), ("placeable", 1, {"Tag": "ChestBig", "LocName": "Treasure", "X": 15, "Y": 5, "Useable": 1, "Locked": 0}),
          ("placeable", 2, {"Tag": "WELL", "LocName": "Well", "X": 25, "Y": 5, "Static": 1}), ("placeable", 3, {"Tag": "WELL", "LocName": "Dry Well", "X": 5, "Y": 25}),
          ("creature", 0, {"Tag": "wolf_a", "LocName": "Wolf", "X": 6, "Y": 6}), ("creature", 1, {"Tag": "WATCH", "LocName": "City Watchman", "X": 26, "Y": 6}), ("door", 0, {"Tag": "GATE", "LocName": "Iron Door", "X": 10, "Y": 0, "Locked": 1})]
ROOMS = {1: ({(0, 0), (1, 0)}, "kitchen"), 2: ({(2, 0)}, "taproom"), 3: ({(0, 2)}, "")}
SPOT = lambda entry: (entry["X"], entry["Y"])


def meant(said, rooms=lambda: ROOMS):
    return " ".join(f"{kind[0]}{n}" for kind, n in allof.found(said, THINGS, lambda entry: [entry["LocName"].lower()], SPOT, rooms))


class Words(unittest.TestCase):
    def test_each_sentence_means_those_and_no_others(self):
        for said, those in {"every chest": "p0 p1", "all chests": "p0 p1", "all the wells": "p2 p3", "each of the wells": "p2 p3", "all placeables": "p0 p1 p2 p3", "All creatures.": "c0 c1", "every wolf": "c0", "all wolves": "c0", "all watchmen": "c1",
                            "everything": "p0 p1 p2 p3 c0 c1 d0", "all": "p0 p1 p2 p3 c0 c1 d0", "all of them": "p0 p1 p2 p3 c0 c1 d0", "all things but doors": None, "all placeables but the chests": "p2 p3", "all placeables except the chests, the dry well": "p2",
                            "all placeables but the dry well and the treasure": "p0 p2", "every locked chest": "p0", "all unlocked chests": "p1", "all locked things": "p0 d0", "all static placeables": "p2", "all useable placeables": "p0 p1", "all iron doors": "d0",
                            "all placeables in room 1": "p0 p1", "everything in rooms 1 and 2": "p0 p1 p2 c0 c1 d0", "everything in the kitchen but the wolf": "p0 p1 d0", "all placeables but the chests in room 2": "p2", "everything in room 3": "p3",
                            "everything within 3 m of 5, 5": "p0 c0", "all creatures within 4 meters of the old chest": "c0", "everything within 3 m of the treasure but the treasure": "", "all dragons": ""}.items():
            with self.subTest(said):
                if those is None:
                    with self.assertRaisesRegex(ValueError, "Nothing is called|to be left out"):
                        meant("all things but unicorns")
                else:
                    self.assertEqual(meant(said), those)

    def test_what_nobody_can_mean_is_said(self):
        for said, why in (("everything in room 9", "There is no room 9. Rooms: 1 kitchen, 2 taproom, 3"), ("all chests in the bathroom", "No room is known as 'bathroom'"), ("everything within 3 m of the well", "2 things are called 'well'"),
                          ("all chests but the golden one", "Nothing is called 'golden'")):
            with self.subTest(said), self.assertRaisesRegex(ValueError, re.escape(why)):
                meant(said)
        self.assertEqual(meant("all men in black", dict), "")  # an area without rooms: that is a name, and nobody has it

    def test_a_name_is_no_such_sentence(self):
        for what in ("Hall", "module", "everywhere", "Hall > CHEST", "Hall > Allan", "Hall > Everyman", "Hall > every chest; WELL", "Hall > Eachna"):
            self.assertIsNone(allof.asked(what), what)
        self.assertEqual(allof.asked("Old Mill > every chest"), ("Old Mill", "every chest"))

    def test_forty_lines_that_say_the_same_are_one(self):
        self.assertEqual(allof.in_short(["Chest: Plot", "Well: Plot", "Chest: Plot", "Ada: Plot, Name"]), ["3 things: Plot (Chest 2x, Well)", "Ada: Plot, Name"])


class Changed(test_panels.Window):
    """In a module of the made-up game, with our own editor"""
    def set(self, what, values, **more):
        return test_panels.called("set_properties", test_panels.by_hand("x"), what=what, values=values, **more)

    def things(self, area="hall", name="Placeable List"):
        return load_gff(read_module(self.file)[f"{area}.git"])[0].get(name, [])

    def test_all_that_are_meant_change_in_one_step(self):
        chests = len(self.things())
        self.assertEqual(chests, 2)
        said = self.set("hall > every chest", {"Plot": True, "Variable owner": "Ada"})
        self.assertRegex(said, r"2 things: .*Plot.*\(Chest 2x\)")
        self.assertEqual([(int(one["Plot"]), variables_of(one)["owner"]) for one in self.things()], [(1, "Ada")] * 2)
        self.set(f"hall > all placeables within 0.5 m of {self.things()[0]['X']:.2f}, {self.things()[0]['Y']:.2f}", {"Plot": False})
        self.assertEqual([int(one["Plot"]) for one in self.things()], [0, 1])

    def test_all_of_them_go_and_the_right_ones_stay(self):
        """The numbers of the others move up with each that goes"""
        people = [str(one["Tag"]) for one in self.things(name="Creature List")]
        self.set("hall > every chest", {"Remove": True})
        self.assertEqual((len(self.things()), [str(one["Tag"]) for one in self.things(name="Creature List")]), (0, people))

    def test_everywhere_is_each_area(self):
        self.set("hall", {"Copy To": "Hall Two"})
        other, = (name[:-4] for name in read_module(self.file) if name.endswith(".git") and name != "hall.git")
        self.assertRegex(self.set("everywhere > all chests", {"Plot": True}), "4 things")
        self.assertEqual([int(one["Plot"]) for area in ("hall", other) for one in self.things(area)], [1] * 4)
        self.set(f"{other} > all creatures", {"Remove": True})
        self.assertRegex(self.set("everywhere > all creatures", {"Plot": True}), "Plot")  # those of one area are enough
        self.assertTrue(self.things(name="Creature List"))

    def test_what_players_use_never_becomes_a_picture(self):
        self.set("hall > placeable/0", {"Static": False, "Has Inventory": True, "Useable": True})
        self.set("hall > placeable/1", {"Static": False, "Has Inventory": False, "Useable": False})
        self.assertRegex(self.set("hall > all placeables", {"Static": True}), "1 are used by players.*stay as they are: Chest")
        self.assertEqual([int(one["Static"]) for one in self.things()], [0, 1])
        with self.assertRaisesRegex(Exception, "are used by players.*Nothing was changed"):
            self.set("hall > all useable placeables", {"Static": True})

    def test_what_is_fixed_stays_and_is_named(self):
        self.set("hall > placeable/0", {"Fixed in Place": True})
        was = self.things()[0]["X"]
        self.assertRegex(self.set("hall > every chest", {"X": 25}), "1 are fixed in place and stay as they are: Chest")
        self.assertEqual((self.things()[0]["X"], round(float(self.things()[1]["X"]))), (was, 25))

    def test_nothing_is_changed_if_one_of_them_cannot_be(self):
        before = self.sum()
        for what, values, why in (("hall > every dragon", {"Plot": True}, "Nothing there is meant by 'every dragon'"), ("hall > everything", {"Strenght": 3, "Plot": True}, "Strenght"), ("hall > every chest in room 99", {"Plot": True}, "room")):
            with self.subTest(what), self.assertRaisesRegex(Exception, why):
                self.set(what, values)
            self.assertEqual(self.sum(), before)

    def test_a_shop_may_be_called_everything(self):
        self.set("hall > placeable/0", {"Name": "Everything for a Copper"})
        self.set("hall > Everything for a Copper", {"Plot": True})
        self.assertEqual([int(one["Plot"]) for one in self.things()], [1, 0])


if __name__ == "__main__":
    unittest.main()
