"""Tests of houses, roads and water in a wish. With the made-up meadow of test_hamlet.py: neither the game nor the toolset is needed"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_hamlet as world  # noqa: E402  it loads the shelf

from nwn import gff

import creatures
import demands
import homes
import plans
from demands import MISSING, THERE, WRONG
from module_check import load_gff, packed


class Homes(unittest.TestCase):
    def setUp(self):
        self.plan = plans.Plan({}, (), lambda name: world.GREEN)
        self.area = self.plan.new_area("Green", "tgreen", 12, 12)
        for what, does in (("plan_of", lambda files: self.plan),):
            here = mock.patch.object(homes, what, does)
            here.start()
            self.addCleanup(here.stop)

    def heard(self, wish):
        return [(one.words, one.kind, one.many) for one in demands.heard(wish) if one.kind in ("area", "room")]

    def states(self, wish):
        files = self.plan.drv.check.files()
        return [homes.checks(one, files, (self.area,)) for one in homes.hears(wish)]

    def test_the_words_for_it(self):
        self.assertEqual(self.heard("a small harbor town: a quay with two boats, and four houses around a square"),
                         [("a small harbor town", "area", 1), ("a quay", "area", 1), ("two boats", "room", 2), ("four houses", "room", 4), ("a square", "area", 1)])
        self.assertEqual([one.words for one in homes.hears("two cottages around a well")], ["two cottages", "a well"])
        self.assertEqual(homes.hears("a well", (demands.Demand("a well", "thing", start=0),)), [])  # others know it as a thing
        self.assertEqual(self.heard("a captain walks from the quay to the inn"), [])  # that is his way
        self.assertEqual(self.heard("a captain. The captain tells of a ship that never came back"), [])
        self.assertEqual(self.heard("a village without a road"), [("a village", "area", 1), ("without a road", "area", 0)])

    def test_a_red_boat_is_one_of_our_own(self):
        """The ships of the game are brown, and "a red boat" was there as soon as one of them was"""
        for wish, how in (("A red boat lies in the stream.", "a red boat in the stream"), ("A village. A white boat lies at the pier.", "a white boat at the pier"), ("Two blue rowing boats lie at the shore.", "two blue rowing boats")):
            one = next(one for one in homes.hears(wish) if "boat" in one.words)
            self.assertEqual((one.kind, one.how), ("thing", f'make_thing(what="{how}", area="AREA")'), wish)
        self.assertEqual([one.kind for one in homes.hears("A boat lies in the lake.") if "boat" in one.words], ["room"])

    def test_a_pier_that_is_missing_can_be_built(self):
        pier = next(one for one in homes.hears("A village with a pier.") if one.words == "a pier")
        self.assertEqual(homes.checks(pier, self.plan.drv.check.files(), (self.area,)), (MISSING, "the ground has none"))  # this land has no such building
        with mock.patch.object(homes.hamlet, "kin", lambda land, what: [{}]):
            self.assertEqual(homes.checks(pier, self.plan.drv.check.files(), (self.area,))[3], 'place(area="AREA", things=[{"kind": "building", "what": "pier"}])')

    def test_a_camp_is_a_fire_with_something_to_sleep_on(self):
        """It was made as a building that nobody could place, or one bedroll was the whole camp"""
        camp = next(one for one in demands.heard("A bridge over a river. A camp of travelers with tents stands beside it.") if one.words == "A camp")
        self.assertEqual(camp.how, 'furnish(area="AREA", what="a camp")')
        thing = lambda name, x: gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("T"), TemplateResRef=gff.ResRef("x"), X=gff.Float(x), Y=gff.Float(20.0), Z=gff.Float(0))
        root, kind = load_gff(self.plan.drv.check.files()[f"{self.area}.git"])
        for some, state in (([], MISSING), ([("Campfire", 20.0)], MISSING), ([("Campfire", 20.0), ("Bedroll", 60.0)], MISSING), ([("Campfire", 20.0), ("Bedroll", 24.0)], THERE)):
            root["Placeable List"] = gff.List([thing(*one) for one in some])
            self.assertEqual(homes.checks(camp, self.plan.drv.check.files() | {f"{self.area}.git": packed(root, kind)}, (self.area,))[0], state, some)

    def test_a_market_hall_is_a_hall(self):
        """ "Two market halls" were two markets, too, and these were built beside them"""
        for words, those in (("two market halls", ["two market halls"]), ("a market square with a well", ["a market square", "a well"]), ("two markets", ["two markets"]), ("a village with a market", ["a village", "a market"])):
            self.assertEqual([one.words for one in demands.heard(words)], those, words)

    def test_a_village_and_its_land_need_an_area_first(self):
        village, forest = demands.Demand("a small village", "area"), demands.Demand("a deep forest", "area")
        self.assertEqual(homes.checks(village, {}, (self.area,)), (MISSING, "there is no area outside yet"))
        self.assertEqual(homes.checks(forest, {}, (self.area,)), (MISSING, "there is no area yet"))
        with mock.patch.object(self.plan, "tileset", lambda area: mock.Mock(interior=True)):  # a cellar is no village
            self.assertEqual(homes.checks(village, self.plan.drv.check.files(), (self.area,)), (MISSING, "there is no area outside yet"))

    def test_hills_are_ground_that_is_higher(self):
        hills = demands.Demand("green hills", "area")
        self.assertEqual(homes.checks(hills, self.plan.drv.check.files(), (self.area,)), (MISSING, "the ground has none"))
        flat = self.plan.land(self.area)
        raised = mock.Mock(corner={**flat.corner, next(iter(flat.corner)): (next(iter(flat.corner.values()))[0], 1)}, edge=flat.edge, set=flat.set)
        with mock.patch.object(self.plan, "land", lambda area: raised):
            self.assertEqual(homes.checks(hills, self.plan.drv.check.files(), (self.area,)), (THERE, ""))

    def test_a_quay_is_paving_that_meets_water(self):
        """"The ground has none" was said of a harbor with boats and three fishermen at the quay: the tileset of a city has no name for it"""
        quay, flat = demands.Demand("a quay", "area"), self.plan.land(self.area)
        for corners, state in ((("Water", "Cobble"), THERE), (("Water", "Grass"), MISSING), (("Cobble", "Grass"), MISSING)):
            land = mock.Mock(corner=flat.corner, edge={}, set=flat.set, tiles=lambda: [(0, 0)], corners_of=lambda *_, those=corners: [(name, 0) for name in those])
            with self.subTest(corners), mock.patch.object(self.plan, "land", lambda area: land), mock.patch.object(homes.terrain, "wet", lambda _: {"Water"}):
                self.assertEqual(homes.checks(quay, self.plan.drv.check.files(), (self.area,))[0], state)

    def test_land_that_is_only_painted_or_a_heap_is_none(self):
        """A theater with a painted forest was built in a forest, and a cave with a mountain of gold on a mountain"""
        for wish in ("a painted forest as scenery", "a picture of a lake", "a mountain of gold", "rivers of lava"):
            self.assertEqual([one.words for one in homes.hears(wish) if one.kind == "area"], [], wish)
        self.assertEqual([one.words for one in homes.hears("a deep forest and the mountains of the north") if one.kind == "area"][:1], ["a deep forest"])

    def test_a_few_trees_are_no_wood(self):
        """"There are three trees" asked for ground with trees. They are things that stand there"""
        for wish, those in (("three trees", []), ("a banner with several old trees", []), ("twelve trees", []), ("the trees", ["the trees"]), ("a camp among the trees", ["a camp", "the trees"]), ("many trees", ["many trees"]), ("forty trees", ["forty trees"]), ("trees all around", ["trees"]), ("three forests", ["three forests"])):
            self.assertEqual([one.words for one in homes.hears(wish)], those, wish)

    def test_land_keeps_the_side_that_was_said(self):
        """Of "water along the south" the call for the village had only "water" """
        self.assertEqual([one.words for one in homes.hears("a harbor village with water along the south, hills to the north-east. In the west lies a forest, a river runs from east to west") if one.kind == "area"],
                         ["a harbor village", "water along the south", "hills to the north-east", "In the west lies a forest", "a river runs from east to west"])

    def test_how_it_is_brought(self):
        self.assertEqual(homes.hears("two houses")[0].how, 'place(area="AREA", things=[{"kind": "building", "what": "house"}, {"kind": "building", "what": "house"}])')

    def test_houses_are_counted(self):
        self.assertEqual(self.states("two cottages"), [(MISSING, "0 of 2 stand there")])
        self.assertEqual(self.states("a village")[0][0], WRONG)
        self.plan.place(self.area, [{"kind": "building", "what": what} for what in ("House 1", "Turf House", "Temple")])
        self.assertEqual(self.states("two cottages"), [(THERE, "")])
        self.assertEqual(self.states("a village"), [(THERE, "")])
        self.assertEqual(self.states("no houses")[0][0], WRONG)
        self.assertEqual(self.states("a well"), [(MISSING, "0 of 1 stand there")])
        self.assertEqual(self.states("an inn"), [(MISSING, "0 of 1 stand there")])

    def test_a_village_with_one_house_needs_houses(self):
        """And not another village: its name was looked for first, and new_area was the advice"""
        said = demands.checked([one for one in demands.heard("a small village with a well") if one.kind == "area"], self.plan.drv.check.files(), (self.area,))[0]
        self.assertEqual((said.state, said.why), (demands.WRONG, "only 0 buildings stand there"))
        self.assertIn('place(area="AREA"', said.how)

    def test_others_can_ask_for_a_building(self):
        self.plan.place(self.area, [{"kind": "building", "what": "Temple", "x": 3, "y": 4}])
        self.assertEqual([demands.spot(one)[:2] for _, one in homes.meant_by("the church", self.plan.drv.check.files(), (self.area,))], [(35, 45)])

    def test_a_house_with_a_sign_is_a_warehouse(self):
        """No tileset has a warehouse, so it was a yard with crates, and nobody who came there knew what it is"""
        town, shed = demands.Demand("a port", "area", place="Port"), demands.Demand("a warehouse", "room", place="Port", how='furnish(area="AREA", what="a warehouse")')
        how = homes.settles("", [town, shed])[1].how
        self.assertRegex(how, r'"what": "house".*, then make_thing\(what="a shop sign", name="Warehouse", .*next_to="house"\), then furnish\(')
        self.assertEqual(homes.settles("", [town, shed._replace(place="Cellar")])[1].how, shed.how)  # inside it is a room
        self.assertEqual(self.states("a warehouse"), [(MISSING, "0 of 1 stand there")])
        with mock.patch.object(homes.creatures, "called", lambda one: "Warehouse"), mock.patch.object(homes.demands, "opened", lambda _: {"Placeable List": [{}]}):
            self.assertEqual(self.states("a warehouse"), [(THERE, "")])

    def test_a_church_where_no_tileset_has_one_is_a_house_with_a_sign(self):
        """Below a castle in the mountains no church is known, so there was an altar between the trees, and then it was told as missing"""
        village, church = demands.Demand("a village", "area", place="Village"), demands.Demand("a church", "room", place="Village", how='furnish(area="AREA", what="a church")')
        self.assertRegex(homes.settles("", [village, church])[1].how, r'^place\(.*"what": "church".*\nplace\(.*"what": "house".*, then make_thing\(what="a shop sign", name="Church"')
        smithy = church._replace(words="a smithy", how='furnish(area="AREA", what="a smithy")')
        self.assertRegex(homes.settles("", [village, smithy])[1].how, r'^place\(.*"what": "house".*name="Smithy".*, then furnish\(area="AREA", what="a forge next to Smithy, an anvil')
        barn = church._replace(words="a barn", how='furnish(area="AREA", what="a barn")')
        self.assertRegex(homes.settles("", [village, barn])[1].how, r'^place\(.*"what": "barn".*\nfurnish\(')
        with mock.patch.object(homes.creatures, "called", lambda one: one["is"]), mock.patch.object(homes.demands, "opened", lambda _: {"Placeable List": [{"is": "Church"}, {"is": "Forge"}]}), mock.patch.object(homes.demands, "meant", lambda *_: []):
            self.assertEqual((self.states("a church"), self.states("a smithy"), self.states("two churches")[0][0]), ([(THERE, "")], [(THERE, "")], MISSING))

    def test_who_sells_has_a_shop(self):
        """A merchant at a stall sold, and the review said that no shop stands there: it looked for a house called shop"""
        root, kind = load_gff(self.plan.drv.check.files()[f"{self.area}.git"])
        for wish, stores, state in (("a shop", 0, MISSING), ("a shop", 1, THERE), ("a store", 1, THERE), ("two shops", 1, MISSING), ("two shops", 2, THERE), ("a warehouse", 1, MISSING)):
            root["StoreList"] = gff.List([gff.Struct(11, Tag=gff.CExoString(f"SHOP_{number}")) for number in range(stores)])
            files = self.plan.drv.check.files() | {f"{self.area}.git": packed(root, kind)}
            self.assertEqual([homes.checks(one, files, (self.area,))[0] for one in homes.hears(wish)], [state], (wish, stores))

    def test_the_ground(self):
        self.assertEqual(self.states("a river"), [(MISSING, "the ground has none")])
        self.assertEqual(self.states("no river"), [(THERE, "")])

    def test_the_last_word_of_each_kind_is_whole(self):
        """"mill" was looked for as "mil", so a village with a mill had none, and nobody said so"""
        for wish, words in (("A village with a mill.", "a mill"), ("A city with a gate.", "a gate"), ("A farm with a granary.", "a granary")):
            self.assertIn((words, "room", 1), self.heard(wish), wish)
        for wish in ("A kitchen with a pepper mill.", "A village with a palisade and a gate.", "A forest with a footbridge."):
            self.assertFalse([one for one in self.heard(wish) if re.search("mill|gate|bridge", one[0])], wish)

    def test_a_stall_is_no_building(self):
        """"Two bakery stalls" became two bakeries, and lanterns "between the houses" more houses"""
        self.assertEqual([one.words for one in homes.hears("Two bakery stalls and a bakery. Lanterns hang between the houses.")], ["a bakery"])

    def test_a_watchtower_of_a_camp_is_one_of_wood(self):
        """It was a guardroom with a cage, for no land with trees has such a building"""
        hows = [one.how for one in demands.heard("A camp with a watchtower.") if "tower" in one.words]
        self.assertTrue(any("make_thing" in how for how in hows), hows)

    def test_a_village_in_the_mountains_is_wanted(self):
        """"The mountains" were spoken of as if they were there already"""
        for wish, land in (("A village in the mountains.", "mountains"), ("A camp in the hills.", "hills")):
            self.assertNotIn(land, " ".join(one.words for one in demands.heard(wish) if not one.kind or one.kind == "LOST"), wish)


if __name__ == "__main__":
    unittest.main()
