"""How often a wish goes the slow ways (trips.py): that it is counted right, and that docs/SPEED.md has every wish that is kept"""
import unittest
from collections import Counter
from types import SimpleNamespace

import find_game  # noqa: F401  must come before nwn.environ is used

from unittest import mock

from mcp.server.mcpserver.exceptions import ToolError

import aurora_mcp
import module_check
import paper
import shelf
import test_kept
import test_smallgame
import trips


class Counted(unittest.TestCase):
    def test_a_wish_is_counted_in_each_way(self):
        calls = [("new_area", {"name": "Green", "tileset": "tmead", "width": 3, "height": 2}), ("place", {"area": "Green", "things": [{"kind": "placeable", "what": "Well", "x": 15, "y": 10}]})]
        usual, fast, at_once = (trips.played(test_kept.world(), calls, how) for how in trips.HOW)
        self.assertEqual([one.tool for one in usual], ["new_area", "place", "make_it"])
        self.assertEqual([one.refused for one in (*usual, *fast)], [""] * 5)
        self.assertEqual((trips.together(usual[:2])["opened"], usual[2].counts["opened"]), (0, 1))  # only shown first, and after the yes it comes in once
        self.assertEqual(trips.together(fast)["opened"], 1)
        self.assertEqual([(one.tool, one.refused, one.counts["opened"], one.counts["import"], one.counts["save"]) for one in at_once], [("do_steps", "", 1, 0, 0)])

    def test_what_stood_in_the_place_of_a_function_is_gone_again(self):
        import hakbox
        import paper
        before = hakbox.write, paper.Module.open
        trips.played(test_kept.world(), [], trips.FAST)
        self.assertEqual((hakbox.write, paper.Module.open), before)

    def test_what_changed_is_told(self):
        went = lambda **counts: [trips.Went("place", Counter(counts), 0, "")]
        found = {"inn/a": (went(hak=1), went(hak=2, table=9), went(hak=1)), "inn/b": (went(), went(), went())}
        page = {name: {way: "1 / 2 / 1" if way == "hak" and name == "inn/a" else "" for way, _ in trips.WAYS} for name in found}
        self.assertEqual(trips.others(found, page), [])  # tables that are read are no trip
        page["inn/a"]["hak"] = "1 / 1 / 1"
        self.assertEqual(trips.others(found, page), ["inn/a: haks written 1 / 2 / 1, the page has 1 / 1 / 1"])
        self.assertEqual(trips.others({"inn/c": found["inn/b"]}, page), ["inn/c isn't on the page yet"])


    def test_an_import_more_for_an_opening_less_is_none_too_many(self):
        row = lambda **ways: {way: ways.get(way, "") for way, _ in trips.WAYS}
        page = {"nowhere/a": row(opened="2 / 1 / 1", **{"import": "2 / 2 / 3"}), "nowhere/b": row(opened="1 / 1 / 1", **{"import": "2 / 2 / 3"})}
        with mock.patch.object(trips, "of_case", lambda name, how: Counter()), mock.patch.object(trips, "calls_of", lambda name: []):
            self.assertEqual(trips.too_many("nowhere", page), ["nowhere/b: imports 3 in one do_steps, and only 2 in the usual way"])


class InOneDoSteps(unittest.TestCase):
    """do_steps with whole tools: in fast mode all of it comes into the module in one go"""
    def steps(self, *steps, fast=True, world=None):
        out = []
        with paper.opened(world or test_kept.world(), looks_first=not fast) as module, trips.counted() as counts:
            if fast:
                module.call("fast_mode", on=True)
            for some in steps:
                out.append(module.call("do_steps", steps=some))
            self.areas = [name for name in module.files() if name.endswith(".are")]
            self.git = {name: data for name, data in module.files().items() if name.endswith(".git")}
        return ["\n".join(one for one in answer if isinstance(one, str)) for answer in out], counts, out

    AREA = {"tool": "new_area", "name": "Green", "tileset": "tmead", "width": 3, "height": 2}
    WELL = {"tool": "place", "area": "Green", "things": [{"kind": "placeable", "what": "Well", "x": 15, "y": 10}]}

    def test_what_works_is_made_and_what_does_not_is_told(self):
        """It stopped at the first step that couldn't be done, and an agent had to send all the others again"""
        dragon = {"tool": "place", "area": "Green", "things": [{"kind": "placeable", "what": "Dragon", "x": 5, "y": 5}]}
        other = {"tool": "place", "area": "Green", "things": [{"kind": "placeable", "what": "Well", "x": 5, "y": 5}]}
        (text,), _, _ = self.steps([self.AREA, self.WELL, dragon, other])
        self.assertRegex(text, r"(?s)^Step 1: .*\nStep 2: .*Well.*\nStep 3: NOT DONE: .*Dragon.*\nStep 4: .*Well.*\n3 of 4 steps done\. NOT DONE: step 3\. Put it right and send only that one again\.$")
        self.assertEqual(self.areas, ["green.are"])
        self.assertEqual(len(module_check.load_gff(self.git["green.git"])[0]["Placeable List"]), 2)

    def test_what_belongs_into_an_area_that_is_not_there_waits(self):
        """Without a word about its area it would have landed in the one before"""
        wrong, there = self.AREA | {"name": "Swamp", "tileset": "no such ground"}, {"tool": "area_map", "area": "Green"}
        well = lambda **more: {"tool": "furnish", "what": "a well", **more}
        (text,), _, _ = self.steps([self.AREA, wrong, well(area="Swamp"), {"tool": "make_person", "who": "a farmer"}, there])
        self.assertRegex(text, r"(?s)Step 2: NOT DONE: .*\nStep 3: NOT DONE: its area is that of step 2, which was not done\nStep 4: NOT DONE: it belongs into the area of step 2, which was not done\nStep 5: .*2 of 5 steps done\. NOT DONE: steps 2, 3, 4\.")
        self.assertEqual(len(module_check.load_gff(self.git["green.git"])[0]["Creature List"]), 0)

    def test_nothing_is_taken_away_after_a_step_that_failed(self):
        """Moving a chest is a copy there and a remove here. Without the copy it would have been lost"""
        change = lambda what, **values: {"tool": "set_properties", "what": what, "values": {key.replace("_", " "): value for key, value in values.items()}}
        for gone in (change("Green > Well", Remove=True), {"tool": "shape_terrain", "area": "Green", "steps": [{"do": "remove", "tiles": [[0, 0]]}]}):
            (text,), _, _ = self.steps([self.AREA, self.WELL, change("Green > Well", Copy_To="Nowhere at 5, 5"), gone, change("Green > Well", Name="Old Well")])
            self.assertRegex(text, r"(?s)Step 3: NOT DONE: .*\nStep 4: NOT DONE: it takes something away, and that waits for step 3, which was not done\nStep 5: NOT DONE: it goes on with the same thing as step 3, which was not done\n2 of 5 ")
            self.assertEqual(len(module_check.load_gff(self.git["green.git"])[0]["Placeable List"]), 1)
        (text,), _, _ = self.steps([self.AREA, self.WELL, change("Green > Well", Copy_To="Green at 5, 5"), change("Green > Well at 15, 10", Remove=True)])
        self.assertIn("All 4 steps done", text)
        self.assertEqual([one["X"] for one in module_check.load_gff(self.git["green.git"])[0]["Placeable List"]], [5.0])
        for given, takes in (({"values": {"Remove": True}}, True), ({"values": {"Remove": False}}, False), ({"remove": ["a.mdl"]}, True), ({"steps": [{"do": "paint"}, {"do": "clear"}]}, True), ({"what": "remove the old well"}, False),
                             ({"values": {"Name": "Remove"}}, False)):
            self.assertEqual(aurora_mcp.takes_away(given), takes, given)

    def test_an_area_that_is_all_wall_gets_a_hall_if_something_comes_into_it(self):
        crypt, stool = {"tool": "new_area", "name": "Old Crypt", "tileset": "tkeep", "width": 4, "height": 4}, {"tool": "make_thing", "what": "a wooden stool", "area": "Old Crypt"}
        (text,), _, _ = self.steps([crypt, stool], world=test_smallgame.world())
        self.assertRegex(text, r"(?s)^Step 1: .*\nNobody named its rooms, and something comes into it, so it got an empty hall\.\nStep 2: .*All 2 steps done\.$")
        self.assertEqual(len(module_check.load_gff(self.git["oldcrypt.git"])[0]["Placeable List"]), 1)
        for steps in ([crypt], [crypt, {"tool": "shape_terrain", "area": "oldcrypt", "steps": [{"do": "rooms", "what": "an empty hall"}]}, stool], [self.AREA, self.WELL]):  # nothing comes, they make their own, or it is outside
            (text,), _, _ = self.steps(steps, world=test_smallgame.world() if steps[0] is crypt else None)
            self.assertNotIn("Nobody named", text)

    def test_what_only_looks_sees_what_came_before_it(self):
        (text,), counts, _ = self.steps([self.AREA, {"tool": "area_map", "area": "Green"}, self.WELL])
        self.assertIn("All 3 steps done.", text)
        self.assertEqual((counts["opened"], counts["import"]), (1, 0))  # and the way in one go isn't lost by it

    def test_a_hak_that_is_added_between_them_costs_no_trip(self):
        """The guide says make your models, then add_haks, then place. All before it came in alone, and what follows was one more opening"""
        tower = {"tool": "make_placeable", "hak": "my_things", "code": "my_tower", "name": "Small Tower", "model": "tower.glb"}
        hall, stands = {"tool": "new_area", "name": "Hall", "tileset": "tkeep", "width": 4, "height": 4, "rooms": "an empty hall"}, {"tool": "place", "area": "Hall", "things": [{"kind": "placeable", "what": "Small Tower", "x": 15, "y": 25}]}
        for haks, trip in ((["my_things"], (1, 2, 1)), (["others"], (1, 2, 1))):
            (text,), counts, _ = self.steps([hall, tower, {"tool": "add_haks", "haks": haks, "on_top": True}, stands], world=test_smallgame.world())
            self.assertRegex(text, r"(?s)Step 3: Nothing to do: that hak comes into the module with these steps\.\nStep 4: .*All 4 steps done" if haks == ["my_things"] else r"(?s)Step 3: NOT DONE: .*Not in the game's hak folder: others.*\nStep 4: OK.*3 of 4 steps done")
            self.assertEqual(tuple(counts[way] for way in ("hak", "opened", "import")), trip)

    def test_in_the_usual_way_it_is_one_wish_that_waits_for_a_yes(self):
        (text,), counts, _ = self.steps([self.AREA, self.WELL], fast=False)
        self.assertEqual((text.count("SHOWN ONLY"), self.areas, counts["opened"]), (2, [], 0))
        self.assertIn("Preview 1, step 2", text)

    def test_nothing_is_done_if_a_step_is_wrong(self):
        for step, why in (({"tool": "make_it", "user_said": "yes"}, "make_it needs a call of its own"), ({"tool": "bake_cake"}, "there is no tool bake_cake"), ({"tool": "place", "aera": "Green"}, "place has no aera")):
            with self.assertRaisesRegex(ToolError, f"(?s)Step 2.*{why}.*Nothing was done"):
                self.steps([self.AREA, step])

    def test_a_maker_shows_no_picture_in_fast_mode(self):
        with mock.patch.object(aurora_mcp, "fast_until", 0):
            self.assertFalse(shelf.bench.hurried())
        with mock.patch.object(aurora_mcp, "fast_until", 1):
            self.assertTrue(shelf.bench.hurried())


class ThePage(unittest.TestCase):
    def test_no_library_makes_a_trip_too_many(self):
        """Also one that has no such test of its own"""
        page = trips.on_page()
        for library in sorted({name.split("/")[0] for name in page}):
            with self.subTest(library):
                self.assertEqual(trips.too_many(library, page), [])

    def test_one_too_many_is_told(self):
        page = {"inn/a": {way: "1 / 3 / 2" if way == "import" else "" for way, _ in trips.WAYS}}
        with mock.patch.object(trips, "of_case", lambda name, how: [trips.Went("do_steps", Counter({"import": 3}), 0, "")]):
            self.assertEqual([one.split(".")[0] for one in trips.too_many("inn", page)], ["inn/a: imports 2 in one do_steps, and only 1 in the usual way", "inn/a: imports 3 in one do_steps, the page says 2"])

    def test_a_call_that_breaks_is_no_cheap_one(self):
        """It made no trip because it did nothing, and the page once took that for its price"""
        page = {"inn/a": {way: "" for way, _ in trips.WAYS}}
        for refused, told in (("TypeError: Jobs.meant() takes 2 positional arguments but 3 were given", 1), ("There is no area Green. Nothing was changed.", 0), ("", 0)):
            went = [trips.Went("new_area", Counter(), 0, refused)]
            with self.subTest(refused), mock.patch.object(trips, "of_case", lambda name, how, went=went: went):
                self.assertEqual(len(trips.too_many("inn", page)), told)
        said = []
        with mock.patch.multiple(trips, measured=lambda names, say: {"inn/a": ([trips.Went("new_area", Counter(), 0, "KeyError: 'x'")],) * 3}, on_page=lambda: page, PAGE=None), mock.patch("builtins.print", lambda *words: said.append(str(words))):
            self.assertEqual(trips.main(["write"]), 1)
        self.assertIn("Nothing was written", said[-1])

    def test_an_answer_of_the_user_is_a_trip_of_its_own(self):
        """What asks the user something is only shown in the usual way, and the call with their answer takes its place"""
        own = SimpleNamespace(instead=lambda given: given["what"].split(":")[0])
        take = lambda *said: [("take_in", {"what": what}) for what in said]
        page = {"inn/a": {way: "1 / 2 / 2" if way == "opened" else "" for way, _ in trips.WAYS}}
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "take_in" else None):
            self.assertEqual([trips.answers(calls) for calls in (take("his", "his: yes"), take("his", "hers"), [("place", {"what": "his"})] * 2, [])], [1, 0, 0, 0])
            for said, told in ((("his", "his: yes"), 0), (("his", "hers"), 1)):
                with mock.patch.multiple(trips, calls_of=lambda name, said=said: take(*said), of_case=lambda name, how: [trips.Went("do_steps", Counter({"opened": 2}), 0, "")]):
                    self.assertEqual(len(trips.too_many("inn", page)), told, said)

    def test_every_kept_wish_is_on_it(self):
        self.assertEqual(sorted(trips.on_page()), sorted(case.name for case in trips.cases()), "trips.py write makes docs/SPEED.md anew")


if __name__ == "__main__":
    unittest.main()
