"""What somebody does, chosen from a list in our own toolset: which deeds and places it offers, what stands there now, and that the calls that come of it do just that. With the made-up game"""
import json
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import aurora_mcp
import chores
import doing
import living
import test_panels
from module_check import load_gff, read_module, variables_of

ADA = "thing:hall/creature/0"


class Hall(test_panels.Window):
    """The hall with Ada, open in our own toolset"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.multiple(aurora_mcp, open_module=test_panels.OPEN, close_toolset=test_panels.CLOSE))

    def root(self, area="hall"):
        return load_gff(read_module(self.file)[f"{area}.git"])[0]

    def ada(self, n=0):
        """(her variables that say what she does, where she stands, how she is turned)"""
        one = self.root()["Creature List"][n]
        return {name: str(value) for name, value in variables_of(one).items() if name[:5] in ("AU_DO", "AU_AT")}, tuple(round(at, 1) for at in living.spot_of(one)), living.looks(one)

    def boxes(self, key=ADA):
        its = test_panels.reads(aurora_mcp.its_choices, f"button doing of {key}")
        self.assertNotIn("trouble", its)
        return {box["name"]: box for box in its["boxes"]}

    def now(self, key=ADA):
        return {name: box["now"] for name, box in self.boxes(key).items() if box["now"] and not box["tick"]}

    def steps(self, key=ADA, **answers):
        return test_panels.reads(aurora_mcp.its_choices, f"answers of doing of {key} {json.dumps(answers)}")

    def does(self, key=ADA, **answers):
        made = self.steps(key, **answers)
        self.assertNotIn("trouble", made)
        return made["says"], test_panels.called("do_steps", test_panels.by_hand(made["says"]), steps=made["steps"])


class Chosen(Hall):
    def test_whoever_stands_in_an_area_has_the_button_and_a_thing_or_a_blueprint_has_none(self):
        about = [test_panels.reads(aurora_mcp.its_settings, key).get("buttons") for key in (ADA, "thing:hall/placeable/0", "blueprint:ada.utc")]
        self.assertEqual([[one["name"] for one in some or ()] for some in about], [["doing"], [], []])
        self.assertIn("has no button", test_panels.reads(aurora_mcp.its_choices, "button doing of thing:hall/placeable/0")["trouble"])
        self.assertIn("No library has a button", test_panels.reads(aurora_mcp.its_choices, f"button flying of {ADA}")["trouble"])

    def test_the_list_has_each_deed_and_what_stands_there(self):
        boxes = self.boxes()
        self.assertLessEqual({*chores.DEEDS}, {row[0] for row in boxes["day"]["rows"]})
        self.assertEqual([row[:2] for row in boxes["place"]["rows"] if row[0] in ("", "chest")], [["", "Where they are now"], ["chest", "Chest (2 of them)"]])
        for name, box in boxes.items():  # nothing is asked that no answer can open
            self.assertLessEqual({*(box["only"] or ("", ()))[1]}, {row[0] for row in boxes[box["only"][0]]["rows"]} if box["only"] else set(), name)

    def test_each_deed_of_the_list_is_one_that_the_sentence_means(self):
        """A title that says one thing, and a verb that is read as another one"""
        for word, (_, verb) in chores.DEEDS.items():
            with self.subTest(word):
                rest, does = doing.understood(f"Ada {verb}")
                self.assertEqual((rest, "dead" if does.day.dead else does.day.do), ("Ada", word))

    def test_who_lies_dead_does_so_at_night_too(self):
        self.assertNotIn("dead", [row[0] for row in self.boxes()["night"]["rows"]])
        says, _ = self.does(day="dead", night="sleep")
        self.assertEqual((says, self.now()), ("Ada: lie dead by day", {"day": "dead"}))

    def test_whoever_gets_something_to_do_stays_where_they_stand(self):
        _, spot, turned = self.ada()
        says, _ = self.does(day="sweep")
        self.assertEqual((says, self.ada(), self.now()), ("Ada: sweep by day", ({"AU_DO": "sweep"}, spot, turned), {"day": "sweep"}))
        self.does(day="work", place="chest")
        does, there, _ = self.ada()
        self.assertEqual(does, {"AU_DO": "work"})
        self.assertLess(min(math.dist(there, living.spot_of(chest)) for chest in self.root()["Placeable List"]), 1.5)

    def test_a_round_goes_from_one_place_to_another(self):
        self.does(day="patrol", **{"from": "chest", "to": "gate"})
        self.assertEqual(sorted(str(one["Tag"]) for one in self.root()["WaypointList"] if "ADA" in str(one["Tag"])), ["WP_ADA_01", "WP_ADA_02"])
        self.assertEqual(self.now(), {"day": "patrol"})
        for wrong in ({"from": "chest"}, {"to": "gate"}, {"from": "gate", "to": "gate"}):
            self.assertIn("needs two places", self.steps(day="patrol", **wrong)["trouble"])
        self.does(day="guard", place="chest")
        self.assertEqual((self.now(), [str(one["Tag"]) for one in self.root()["WaypointList"] if "ADA" in str(one["Tag"])]), ({"day": "guard"}, ["POST_ADA"]))

    def test_the_night_may_be_in_another_area(self):
        """A second Ada stood in the mill instead, for its name was no word for a building"""
        test_panels.called("set_properties", test_panels.by_hand("x"), what="hall", values={"Copy To": "The Old Mill"})
        mill = next(row[0] for row in self.boxes()["bed"]["rows"] if row[1] == "The Old Mill").removeprefix("in ")
        many = len(self.root(mill)["Creature List"])
        test_panels.called("set_properties", test_panels.by_hand("x"), what=f"{mill} > creature/0", values={"Tag": "MILLER", "First Name": "Mill"})
        _, spot, turned = self.ada()
        says, _ = self.does(day="read", night="sleep", bed=f"in {mill}")
        does, there, looks = self.ada()
        self.assertEqual((says, there, looks), ("Ada: read by day, sleep at night", spot, turned))
        self.assertEqual((does["AU_DO"], does["AU_DO_N"], len(self.root(mill)["Creature List"])), ("read", "sleep", many))
        self.assertIn(does["AU_AT_N"], {str(one["Tag"]) for one in self.root(mill)["WaypointList"]})
        self.assertEqual(self.now(), {"day": "read", "night": "sleep", "bed": f"in {mill}"})

    def test_of_two_with_one_name_only_the_chosen_one_is_meant(self):
        test_panels.called("do_steps", test_panels.by_hand("x"), steps=[{"tool": "place", "area": "Hall", "things": [{"what": "ada", "x": 30, "y": 25}]}])
        second = "thing:hall/creature/1"
        first = self.ada()
        made = self.steps(second, day="dance")
        self.assertEqual([step["tool"] for step in made["steps"]], ["set_properties", "make_person"])
        self.does(second, day="dance")
        self.assertEqual((self.ada(), self.ada(1)[0]), (first, {"AU_DO": "dance"}))

    def test_nothing_that_is_no_deed(self):
        self.assertIn("Choose what they do", self.steps()["trouble"])
        self.assertIn("Nobody here can do", self.steps(day="fly")["trouble"])
        self.assertIn("Nobody here can do", self.steps(day="sit", night="fly")["trouble"])


class Said(Hall):
    """The same for whoever says it: an agent, or somebody in their own words"""
    def test_a_spot_counts_for_somebody_who_is_there_already(self):
        """x and y were left out in silence"""
        test_panels.called("make_person", who="Ada sweeps", area="Hall", x=22.9, y=20.1)
        self.assertEqual(self.ada()[:2], ({"AU_DO": "sweep"}, (22.9, 20.1)))

    def test_where_she_stands_is_a_place(self):
        for words in ("Ada sweeps where she stands", "Ada sweeps right where she is now", "Ada sweeps on the spot"):
            with self.subTest(words):
                before = self.ada()[1:]
                test_panels.called("make_person", who=words, area="Hall")
                self.assertEqual(self.ada(), ({"AU_DO": "sweep"}, *before))

    def test_somebody_new_may_sleep_in_another_area_too(self):
        test_panels.called("set_properties", test_panels.by_hand("x"), what="hall", values={"Copy To": "Old Mill"})
        mill = next(row[0] for row in self.boxes()["bed"]["rows"] if row[1] == "Old Mill").removeprefix("in ")
        many = len(self.root(mill)["Creature List"])
        test_panels.called("make_person", who="Bert: a commoner who sweeps, at night sleeps in the Old Mill", area="Hall")
        self.assertEqual((len(self.root()["Creature List"]), len(self.root(mill)["Creature List"])), (2, many))
        self.assertEqual({name: value for name, value in self.ada(1)[0].items() if name.startswith("AU_DO")}, {"AU_DO": "sweep", "AU_DO_N": "sleep"})
        test_panels.called("make_person", who="Cora: a commoner who sweeps in the Old Mill", area="Hall")  # by day it is where she stands
        self.assertEqual((len(self.root()["Creature List"]), len(self.root(mill)["Creature List"])), (2, many + 1))
        for title in ("The Rusty Inn", "The Old Mill", "Emberfall"):  # a kind of place, or a name that says nothing
            rest, does, _ = living.read(f"Cora sweeps in {title}", ["Ada"], [title])
            self.assertEqual((rest.lower().endswith(title.lower()), does.day.do, does.day.what), (True, "sweep", ""), title)


if __name__ == "__main__":
    unittest.main()
