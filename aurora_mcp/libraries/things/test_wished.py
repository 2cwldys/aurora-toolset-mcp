"""Tests of tools and nature in a wish. The areas are made up, neither the game nor the toolset is needed"""
import io
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import enclosing
import furniture
import madeof
import shelf

shelf.load()
import maker  # noqa: E402  the shelf knows where they stand
import wished  # noqa: E402
import workshop  # noqa: E402
from demands import MISSING, THERE, WRONG  # noqa: E402


def area(*names):
    """(a name, its row in placeables.2da)"""
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("X"), Appearance=gff.Dword(row)) for name, row in names])
    gff.write(out, root, b"GIT ")
    return {"mine.git": out.getvalue()}


class Wished(unittest.TestCase):
    def setUp(self):
        for what, name, its in ((demands, "HEARS", [wished.hears]), (demands, "CHECKS", [wished.checks]), (wished.walk, "column", lambda *_: ("****", "6"))):  # alone, so that no palette counts
            here = mock.patch.object(what, name, its)
            here.start()
            self.addCleanup(here.stop)

    def states(self, wish, files):
        return [(one.words, one.state) for one in demands.checked(demands.heard(wish), files, ("mine",)) if one.kind]

    def test_a_roast_on_its_spit_is_one_thing(self):
        """"A boar roasts on a spit over the fire" was a boar, a roast and a place, and any campfire counted as it"""
        for wish, name in (("A boar roasts on a spit over the fire.", "Boar on a Spit"), ("Two lambs on a spit.", "Lamb on a Spit")):
            (one,) = [one for one in demands.heard(wish) if one.kind == "thing"]
            self.assertEqual((one.words, f'name="{name}"' in one.how), (wish[:-1], True))
            with mock.patch.object(wished, "shapes_made", lambda *_: iter(["campfire"])):
                self.assertEqual(wished.roasts(one, {}, ())[0], MISSING)
            with mock.patch.object(wished, "shapes_made", lambda *_: iter(["roasting spit"])):
                self.assertEqual(wished.roasts(one, {}, ())[0], THERE)
        self.assertEqual([one.words for one in demands.heard("A garden with a flower arch.") if one.kind == "thing"], ["a flower arch"])

    def test_what_a_thing_is_made_of_is_no_thing(self):
        """"A black stone obelisk" was a black stone, and the obelisk was heard by nobody. "A hay cart" was hay"""
        for wish, words, many in (("A stone quern stands in a mill.", "A stone quern", 1), ("A hay cart stands in a meadow.", "A hay cart", 1), ("Two stone arches stand in a park.", "Two stone arches", 2), ("a cave with a rock pool", "a rock pool", 1),
                                  ("A stone lies there.", "A stone", 1), ("A stone marks the grave.", "A stone", 1), ("A stone, 2 m high, stands there.", "A stone", 1), ("a stone in the ground", "a stone", 1), ("Three stones lie there.", "Three stones", 3)):
            self.assertEqual([(one.words, one.many) for one in demands.heard(wish) if one.kind == "thing" and not one.about], [(words, many)], wish)
            self.assertIn(f'make_thing(what="{words}', next(one.how for one in demands.heard(wish) if one.kind == "thing"), wish)

    def test_furnish_leaves_only_what_has_a_shape(self):
        """furnish refuses "an iron chest" and names make_thing. What make_thing can't make either, furnish keeps: or both had sent the user to the other one"""
        for role in furniture.ROLES:
            if any(madeof.lacks(role, what) for what in madeof.SAID):
                for what in ("a stone", "an iron", "a golden"):
                    self.assertTrue(maker.understood(f"{what} {role}").shape, role)

    def test_a_building_of_stone_is_left_to_who_builds_it(self):
        """Whoever builds "a stone tower" steps back if somebody hears a thing in the same words"""
        for wish in ("A black stone tower stands in a forest.", "A stone hut stands there.", "A rock garden lies behind a house.", "A stone cutter works in a yard."):
            self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "thing"], [], wish)

    def test_what_a_plan_leaves_over_is_made_in_its_room(self):
        """new_area said "No tool knows these words" of nets and a star chart, and make_thing has a shape for both"""
        for words, line in (("nets in room 3", "nets in room 3"), ("amphoras", "2 amphoras"), ("Oak Chairs: two oak chairs", "Oak Chairs: two oak chairs"), ("a star chart in the study", "a star chart in the study"), ("a pearl as big as a fist on a pedestal", "a pearl as big as a fist on a pedestal"),
                            ("a gleeb", None), ("a table with a strange glow", None)):
            self.assertEqual(workshop.lines(words), [line] if line else [], words)
        where = shelf.Where({"area": "temple"})
        where.tool, where.spoken = "new_area", "the chamber"
        self.assertEqual([given["what"] for _, _, given, _ in shelf.shared_out([("amphoras", where)])[0]], ["2 amphoras in the chamber"])
        where.tool = "make_person"  # what nobody can wear doesn't stand beside them
        self.assertEqual(shelf.shared_out([("amphoras", where)])[0], [])

    def test_a_pearl_on_its_pedestal_is_one_demand(self):
        some = demands.heard("A temple. A pearl as big as a fist lies on a pedestal. On the right is a passage with a broken bridge.")
        self.assertEqual({one.how for one in some if one.words in ("A pearl as big as a fist", "on", "a pedestal")}, {'make_thing(what="A pearl as big as a fist on a pedestal", area="AREA")'})
        self.assertEqual([one.how for one in some if "bridge" in one.words], ['make_thing(what="a broken bridge", area="AREA")'])
        self.assertNotIn("make_thing", "".join(one.how for one in demands.heard("A deep gorge with a broken bridge.") if "bridge" in one.words))

    def test_a_flame_has_the_color_that_was_said(self):
        """Of "four candles burn blue" the four were candles like any other"""
        for wish, some in (("A crypt. Four candles burn blue.", [("Four candles", 4, "Four candles with blue flames"), ("burn blue", 1, "Four candles with blue flames")]),
                           ("A cave with two braziers with green flames.", [("two braziers", 2, "two braziers with green flames"), ("with green flames", 1, "two braziers with green flames")]),
                           ("The candles burn.", []), ("Two torches burn at the door.", []), ("Four blue candles burn.", [])):
            self.assertEqual([(one.words, one.many, re.search(r'what="([^"]+)"', one.how)[1]) for one in wished.burning(wish)], some, wish)
        for what, light, unused in (("four candles that burn blue", "glowing blue light", ""), ("a brazier with green flames", "glowing green light", "")):
            self.assertEqual((maker.understood(what).light, maker.understood(what).unused), (light, unused))
        self.assertEqual([(one.words, one.many, re.search(r'what="([^"]+)"', one.how)[1]) for one in wished.raised("A pearl as big as a fist lies on a pedestal.")][1], ("A pearl as big as a fist", 1, "A pearl as big as a fist on a pedestal"))
        demand = wished.burning("Four candles burn blue.")[1]
        for made_of, state in (("four candles with blue flames", demands.THERE), ("four candles", demands.WRONG), ("a brazier with blue flames", demands.WRONG)):
            with mock.patch.object(wished, "sentences", lambda *_: [made_of]):
                self.assertEqual(wished.burns_so(demand, {}, ())[0], state, made_of)

    def test_what_is_in_it_and_where_it_stands_belong_to_it(self):
        """"A cart with hay" was a cart and a heap of hay, of "a barrel of beer" the beer was left over, and an organ "beside the altar" stood anywhere"""
        for wish, some in (("A farm. A cart with hay and a barrel of beer stand there.", [("A cart with hay", 1, "A cart with hay"), ("a barrel of beer", 1, "a barrel of beer")]),
                           ("A cellar with three barrels of red wine and a sack of flour.", [("three barrels of red wine", 3, "three barrels of red wine"), ("a sack of flour", 1, "a sack of flour")]),
                           ("A yard. A cart full of hay stands beside the well.", [("A cart full of hay", 1, "A cart full of hay beside the well"), ("beside the well", 1, "A cart full of hay beside the well")]),
                           ("A hall. An organ stands beside the altar.", [("An organ", 1, "An organ beside the altar"), ("beside the altar", 1, "An organ beside the altar")]),
                           ("A square. The market cross stands in the middle.", [("The market cross", 1, "The market cross in the middle"), ("in the middle", 1, "The market cross in the middle")]),
                           ("A mill. Flour sacks stand there.", [("Flour sacks", 2, "2 Flour sacks")]), ("A cellar with two wine barrels.", [("two wine barrels", 2, "two wine barrels")]),
                           ("A barn. Sacks of grain stand there.", [("Sacks of grain", 2, "2 Sacks of grain")]),
                           ("A merchant sells barrels of beer.", [])):
            self.assertEqual([(one.words, one.many, re.search(r'what="([^"]+)"', one.how)[1]) for one in wished.stands(wish)], some, wish)

    def test_the_words_for_it(self):
        self.assertEqual([(one.words, one.kind, one.many, one.about) for one in demands.heard("glowing mushrooms, picks and two shovels, some ore. A smith at the anvil") if one.kind],
                         [("glowing", "looks", 1, "mushrooms"), ("mushrooms", "thing", 2, ""), ("picks", "thing", 2, ""), ("two shovels", "thing", 2, ""), ("some ore", "thing", 1, "")])

    def test_two_sizes_are_one_thing(self):
        """"20 m wide" of "a hall 40 m long and 20 m wide" was a thing to be made, and a wall lost its height"""
        with mock.patch.object(demands, "WHOLE", [wished.measured]):
            some = demands.heard("A yard. A wall 20 m long and 3 m high stands there.")
            self.assertIn(("20 m long and 3 m high", 'make_thing(what="A wall 20 m long and 3 m high", area="AREA")'), [(one.words, one.how) for one in some])
            self.assertEqual([one.words for one in demands.heard("A castle with a hall 40 m long and 20 m wide.") if one.kind == "thing"], [])

    def test_both_sizes_are_looked_at(self):
        for made, state in (("A wall 20 m long and 3 m high", "there"), ("A wall 20 m long and 5 m high", "missing")):
            with mock.patch.object(wished, "sentences", lambda *_: [made]):
                self.assertEqual(wished.as_large(demands.Demand("20 m long and 3 m high", "looks", about="A wall"), {}, ())[0], getattr(demands, state.upper()), made)

    def test_counted_trees_stand_there_and_the_trees_are_the_wood(self):
        """"There are three trees" was a wood for villages, and "an apple tree" an apple for the rooms"""
        with mock.patch.object(demands, "WHOLE", [wished.grows]), mock.patch.object(demands, "HEARS", []):
            def told(wish):
                return [(one.words, one.many, one.how.split("(")[0]) for one in demands.heard(wish) if one.kind == "thing"]
            self.assertEqual(told("There are three trees."), [("three trees", 3, "furnish")])
            self.assertEqual(told("A village with a tree and two birches."), [("a tree", 1, "furnish"), ("two birches", 2, "make_thing")])  # the game has trees, and no apple tree by that name
            self.assertEqual(told("Behind the house grows an apple tree."), [("an apple tree", 1, "make_thing")])
            for wish in ("A camp among the trees.", "The trees are full of birds.", "A path through the trees.", "Trees all around.", "A town with many trees.", "Forty trees and a hut.", "A gardener plants a tree.", "A tree house.",
                         "An old man sits under a tree.", "A family tree."):
                self.assertEqual(told(wish), [], wish)

    def test_a_hedge_around_the_garden_goes_all_around_it(self):
        """It was one hedge of 3 m, and "the fence around the inn" was there as soon as there was an inn"""
        with mock.patch.object(demands, "WHOLE", [wished.closes]):
            for wish, words, how in (("A hedge around the garden.", "A hedge around the garden", "a hedge around the garden"), ("A grave. There is an iron fence around it.", "an iron fence around it", "an iron fence around the grave"),
                                     ("A low stone wall runs around the inn.", "A low stone wall runs around the inn", "a low stone wall runs around the inn")):
                one = next(one for one in demands.heard(wish) if one.words == words)
                self.assertEqual((one.kind, one.how), ("thing", f'make_thing(what="{how}", area="AREA")'))
            for wish in ("A town with a wall around it.", "A castle with a wall around it.", "A man with a cloak around him."):
                self.assertEqual(wished.closes(wish), [], wish)  # the wall of a town is ground
            wish = demands.heard("A hedge around the well.")

        def garden(*spots, well=(20.0, 20.0)):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("X"), Appearance=gff.Dword(1), X=gff.Float(x), Y=gff.Float(y)) for name, (x, y) in [("Well", well), *(("Hedge", spot) for spot in spots)]])
            gff.write(out, root, b"GIT ")
            return {"mine.git": out.getvalue()}
        around = [(x, y) for x in (17.0, 20.0, 23.0) for y in (17.0, 20.0, 23.0) if (x, y) != (20.0, 20.0)]
        well = lambda words, files, areas: [("mine", one) for one in demands.opened(files["mine.git"])["Placeable List"] if creatures.called(one) == "Well"]
        with mock.patch.object(demands, "CHECKS", [wished.closed_in]), mock.patch.object(demands, "MEANT", [well]):
            state = lambda files: demands.checked(wish, files, ("mine",))[0].state
            self.assertEqual([state(garden(*around)), state(garden(*around[1:])), state(garden(around[0])), state(garden((5.0, 5.0), (8.0, 5.0), (11.0, 5.0), (14.0, 5.0))), state(garden(*around, well=(40.0, 40.0)))],
                             [THERE, THERE, MISSING, MISSING, MISSING])

    def test_other_words_for_a_ring(self):
        with mock.patch.object(demands, "WHOLE", [wished.closes]):
            for wish, words, how in (("A camp. A palisade closes it in.", "A palisade closes it in", "A palisade around the camp"), ("A garden. A white fence surrounds it.", "A white fence surrounds it", "a white fence around the garden"),
                                     ("A grave. Around the grave runs an iron fence.", "Around the grave runs an iron fence", "an iron fence around the grave"), ("A camp behind a palisade.", "behind a palisade", "a palisade around the camp"),
                                     ("A yard. A palisade around the camp.", "A palisade around the camp", "a palisade around the camp"),
                                     ("A fishing village. A low wall runs around it.", "A low wall runs around it", "a low wall runs around the village"), ("A palisade around the village.", "A palisade around the village", "a palisade around the village")):
                one = next((one for one in demands.heard(wish) if one.words == words), None)
                self.assertIsNotNone(one, wish)
                self.assertEqual(one.how.lower(), f'make_thing(what="{how}", area="AREA")'.lower())
                self.assertEqual(wished.closed_in(one, {}, ())[0], MISSING)  # one that is looked for as a ring
            self.assertEqual(wished.closes("A man hides behind a hedge."), [])

    def test_a_house_behind_a_wall_and_a_gap_with_a_gate(self):
        """A wall that a house stands behind was heard by nobody, a village with a palisade got a single piece of it, and the gap was wherever it was"""
        def told(wish):
            return [(one.words, one.kind, one.how) for one in wished.closes(wish)]
        call = lambda what: f'make_thing(what="{what}", area="AREA")'
        with mock.patch.object(demands, "WHOLE", [wished.closes]):
            for wish, those in (("A village with a manor. The manor stands behind a high wall.", [("stands behind a high wall", "thing", call("a high wall around the manor"))]),
                                ("A village with a palisade.", [("a palisade", "thing", call("a palisade around the village"))]),
                                ("A camp behind a palisade with a gate.", [("behind a palisade", "thing", call("a palisade around the camp")),
                                                                           ("a gate", "looks", call("a palisade around the camp") + ", then " + call("an open wooden gate in the gap of the palisade"))]),
                                ("A camp with a palisade. It has a gap in the north.", [("a palisade", "thing", call("a palisade around the camp with a gap in the north")), ("It has a gap in the north", "looks", call("a palisade around the camp with a gap in the north"))]),
                                ("A low stone wall with a gate in the west runs around the well.", [("A low stone wall with a gate in the west runs around the well", "thing", call("a low stone wall runs around the well with a gap in the west")),
                                                                                                    ("a gate in the west", "looks", call("a low stone wall runs around the well with a gap in the west") + ", then " + call("a low open iron gate in the gap of the wall in the west"))]),
                                ("A temple behind a wall.", []), ("A man stands behind a wall.", []), ("A castle behind a wall.", []), ("A room with a fence.", []), ("A town behind a wall.", [])):
                self.assertEqual(told(wish), those, wish)

    def test_whether_its_gap_is_there_and_a_gate_in_it(self):
        def camp(side, gate=None):
            ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.4, [], (0, 0), lambda x, y: True, wanted=side)
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("X"), Appearance=gff.Dword(1), X=gff.Float(x), Y=gff.Float(y))
                                               for name, (x, y) in [*(("Palisade", one[:2]) for one in ring.pieces), *([("Wooden Open Gate", ring.gap if gate == "there" else (25.0, 25.0))] if gate else [])]])
            gff.write(out, root, b"GIT ")
            return {"mine.git": out.getvalue()}
        with mock.patch.object(wished.onground.walk, "ground_of", lambda *_: (-1.5, -0.2, 1.5, 0.2)):
            for words, files, state in (("a gap in the north", camp("north"), THERE), ("a gap in the north", camp("south"), wished.WRONG), ("a gate", camp("south"), MISSING), ("a gate", camp("south", "elsewhere"), MISSING), ("a gate", camp("south", "there"), THERE),
                                        ("The palisade has a gate in the east", camp("east", "there"), THERE), ("a gap", {}, MISSING)):
                self.assertEqual(wished.opened(demands.Demand(words, "looks", about="the palisade"), files, ("mine",))[0], state, words)
        self.assertIsNone(wished.opened(demands.Demand("red", "looks", about="the palisade"), {}, ("mine",)))

    def test_whether_a_boat_lies_on_water(self):
        """No room is called "the stream", so a boat in the middle of it was said to be somewhere else"""
        ground = SimpleNamespace(surface=lambda x, y, lakes: -0.5 if x > 20 else None)
        boat = lambda words: demands.Demand(words, "thing", 1, about="A red boat", how="make_thing()")
        with mock.patch.object(wished.plans, "Plan", lambda *_: SimpleNamespace(ground=lambda area: ground)):
            for those, state in (([("lake", {"X": 30.0, "Y": 5.0})], THERE), ([("lake", {"X": 10.0, "Y": 5.0})], wished.WRONG), ([("lake", {"X": 10.0, "Y": 5.0, "Building": True})], THERE), ([], MISSING)):
                with mock.patch.object(demands, "meant", lambda *_: those), mock.patch.object(demands, "spot", lambda one: (one["X"], one["Y"], 0.0)):
                    self.assertEqual(wished.floats(boat("in the stream"), {}, ("lake",))[0], state, those)
            self.assertIsNone(wished.floats(boat("in the barn"), {}, ("lake",)))

    def test_an_open_gate_is_open(self):
        """An open gate was one of bars from post to post, and nobody came through"""
        for words, shape in (("an open wooden gate", "open gate"), ("a low open iron gate, 4.6 m wide", "open gate"), ("a gateway", "open gate"), ("an iron gate", "gate")):
            self.assertEqual(maker.understood(words).shape, shape, words)
        self.assertEqual(maker.understood("a palisade, with a gap in the north").unused, "")  # that says where it stands

    def test_an_organ_and_a_palisade_are_heard_anywhere(self):
        """Only a list of things knew them: "a market cross" was a market, "A palisade." an area by that name, and an organ nobody heard"""
        with mock.patch.object(demands, "WHOLE", [wished.closes, wished.stands]), mock.patch.object(demands, "HEARS", [wished.hears]):
            told = lambda wish: [(one.words, one.many, one.about, one.how.partition('what="')[2].partition('"')[0]) for one in demands.heard(wish) if one.kind == "thing"]
            for wish, those in (("An organ, and a bard plays it.", [("An organ", 1, "", "An organ")]), ("a grand piano and a man", [("a grand piano", 1, "", "a grand piano")]), ("A market with a market cross.", [("a market cross", 1, "", "a market cross")]),
                                ("The market cross stands there.", [("The market cross", 1, "", "The market cross")]), ("A hall with two pianos and a harpsichord.", [("two pianos", 2, "", "two pianos"), ("a harpsichord", 1, "", "a harpsichord")]),
                                ("A yard. A palisade.", [("A palisade", 1, "", "A palisade")]), ("A yard with an awning on four posts.", [("an awning on four posts", 1, "", "an awning on four posts")]),
                                ("A yard. A red and white striped awning.", [("A red and white striped awning", 1, "", "A red and white striped awning")]), ("A wood under a canopy of leaves.", []),
                                ("Two men squat in the shade of a sunshade.", [("a sunshade", 1, "", "a sunshade")]), ("A yard. A palisade around the camp.", [("A palisade around the camp", 1, "", "a palisade around the camp")]),
                                ("A village with a palisade around it.", [("a palisade around it", 1, "", "a palisade around the village")]), ("A village. Around the village runs a palisade.", [("Around the village runs a palisade", 1, "", "a palisade around the village")]),
                                ("A bard plays the piano.", [("the piano", 1, "", "a piano")]), ("He sits at the organ.", [("the organ", 1, "", "an organ")]), ("An old man sits at the organ. An organ stands there.", [("An organ", 1, "", "An organ")]),
                                ("Organ music fills the church.", []), ("The heart is an organ.", []), ("A piano player.", []), ("He builds an organ.", [])):
                self.assertEqual(told(wish), those, wish)

    def test_a_snowman_is_a_thing(self):
        self.assertEqual([(one.words, one.kind, one.how) for one in demands.heard("There is a snowman.")], [("a snowman", "thing", 'make_thing(what="a snowman", area="AREA")')])

    def test_the_call_that_brings_it_is_understood(self):
        for one in demands.heard("glowing mushrooms, picks and shovels, gold ore"):
            if one.kind:
                self.assertIn(maker.understood(one.how.split('"')[1]).shape, ("mushroom", "pickaxe", "shovel", "ore"), one.how)
        self.assertEqual(maker.understood("pick a nice chest").shape, "chest")

    def test_they_are_counted_by_their_names(self):
        self.assertEqual(self.states("picks and a shovel", area(("Pickaxe", 0), ("Rusty Pickaxe", 0), ("Shovel", 0))), [("picks", THERE), ("a shovel", THERE)])
        self.assertEqual(self.states("picks and a shovel", area(("Pickaxe", 0))), [("picks", MISSING), ("a shovel", MISSING)])

    def with_a_place(self, wish):
        """Somebody else has heard the first two words as the place"""
        words = " ".join(wish.split()[:2])
        with mock.patch.object(demands, "HEARS", [lambda wish, so_far=(): [demands.Demand(words, "area", start=0)], wished.hears]):
            return demands.heard(wish)

    def test_what_a_list_names_and_nobody_knows_is_made(self):
        wish = "a loft with looms, a dye vat and two spindles: ropes and a pulley"
        self.assertEqual([(one.words, one.many) for one in self.with_a_place(wish) if one.kind == "thing"], [("looms", 2), ("a dye vat", 1), ("two spindles", 2), ("ropes", 2), ("a pulley", 1)])
        self.assertEqual(next(one.how for one in self.with_a_place(wish) if one.kind == "thing"), 'furnish(area="AREA", what="2 looms")\nmake_thing(what="2 looms", area="AREA")')  # the game has a loom
        some = demands.checked(self.with_a_place("a loft with a loom and two spindles"), area(("Oak Loom", 0), ("Spindle", 0)), ("mine",))
        self.assertEqual([(one.words, one.state) for one in some if one.kind == "thing"], [("a loom", THERE), ("two spindles", MISSING)])

    def test_what_is_no_thing_is_not_made(self):
        for wish in ("a cellar with a story", "a yard with three entrances", "a fair with the best of all", "a tower with his books", "a den with three ways out", "a cart with a trader", "a house with a secret"):
            self.assertEqual([one.words for one in self.with_a_place(wish) if one.kind == "thing"], [], wish)

    def test_what_they_do_is_no_thing(self):
        """Verbs of a list were made: "one shovels coal" brought a shovel, and "tastes" and "walks" a thing of that name"""
        for wish in ("a brewery: one shovels coal, one tastes the beer", "a mill: a man walks to and fro, and a boy shouts", "a yard: he rows the boat"):
            self.assertEqual([one.words for one in self.with_a_place(wish) if one.kind == "thing" and re.search("shovel|taste|walk|shout|row", one.words)], [], wish)

    def test_what_glows_gives_light(self):
        wish = "glowing mushrooms"
        self.assertEqual(self.states(wish, area(("Mushroom", 1), ("Mushroom", 0))), [("glowing", THERE), ("mushrooms", THERE)])
        self.assertEqual(self.states(wish, area(("Mushroom", 0), ("Mushroom", 0))), [("glowing", WRONG), ("mushrooms", THERE)])
        self.assertEqual(self.states(wish, area()), [("glowing", MISSING), ("mushrooms", MISSING)])


    def test_places_measures_and_people_in_a_list_are_no_things(self):
        nuns = lambda wish, so_far=(): [demands.Demand("Ten nuns", "person", 10, start=0)] if wish.startswith("Ten nuns") else []  # as those who know people hear them
        with mock.patch.object(demands, "HEARS", [nuns, wished.hears]):
            for wish in ("a hall: two breweries", "a hall: pillars twenty meters apart", "Ten nuns live there: three write, two brew beer"):
                self.assertFalse([one.words for one in demands.heard(wish) if one.kind == "thing" and "pillar" not in one.words], wish)

    def test_where_it_stands_goes_along(self):
        """The owl of "a stuffed owl stands on the shelf" was made, and nobody was told where it belongs"""
        for wish, what, at in (("A stuffed owl stands on the shelf.", "A stuffed owl on the shelf", "on the shelf"), ("A clock ticks loudly. An old clock stands on the mantelpiece.", "An old mantel clock on the mantelpiece", "on the mantelpiece")):
            said = [(one.words, one.about, one.how) for one in wished.hears(wish, (demands.Demand("x", "mood"),)) if one.kind == "thing"][-2:]
            self.assertEqual([one[2] for one in said], [f'make_thing(what="{what}", area="AREA")'] * 2)
            self.assertEqual((said[1][0], said[1][1]), (at, said[0][0]))
        self.assertIn('what="An old clock in the corner"', wished.hears("An old clock stands in the corner.", (demands.Demand("x", "mood"),))[0].how)

    def test_beasts_of_stone_have_a_shape(self):
        """"A bronze horse" and "four stone dolphins" were any statue that the game has, and nobody saw a horse"""
        for wish, how in (("A square with a bronze horse.", 'make_thing(what="a statue of a horse, of bronze", area="AREA")'), ("A plaza with four stone dolphins.", 'make_thing(what="4 statues of a dolphin, of stone", area="AREA")'),
                          ("A temple with a marble unicorn.", 'make_thing(what="a statue of a unicorn, of marble", area="AREA")'), ("A square with a bronze eagle.", 'furnish(area="AREA", what="a statue")')):
            self.assertEqual([one.how for one in wished.carved(wish)], [how], wish)
        self.assertEqual(wished.carved("A golden horse grazes in a meadow."), [])

    def test_things_in_rows(self):
        """"Two rows of pillars" were two of something, and of "six pillars in two rows" the rows were left over"""
        heard = lambda wish: [(one.words, one.many, one.about, re.search(r'what="([^"]+)"', one.how)[1]) for one in wished.lined_up(wish)]
        six = "six cracked pillars in two rows"
        self.assertEqual(heard(f"A temple with {six}."), [("six cracked pillars", 6, "", six), ("in two rows", 1, "six cracked pillars", six)])
        self.assertEqual(heard("A temple. Six pillars stand in two rows."), [("Six pillars", 6, "", "Six pillars in two rows"), ("in two rows", 1, "Six pillars", "Six pillars in two rows")])
        self.assertEqual(heard("Two rows of four pillars lead to the altar."), [("Two rows of four pillars", 8, "", "Two rows of four pillars"), ("lead to the altar", 1, "Two rows of four pillars", "Two rows of four pillars")])
        for wish in ("Six guards stand in two rows.", "A market with two rows of stalls.", "A church with ten benches in two rows.", "In a row of houses lives a smith.", "A temple with six pillars."):  # furnish sets seats and stalls, and people stand as they are told
            self.assertEqual(heard(wish), [], wish)

    def test_whether_they_stand_in_rows(self):
        def standing(*spots):
            files, out = area(*(("Pillar", 1),) * len(spots)), io.BytesIO()
            root = gff.read(io.BytesIO(files["mine.git"]))[0]
            for one, (x, y) in zip(root["Placeable List"], spots):
                one["X"], one["Y"], one["Z"] = map(gff.Float, (x, y, 0))
            gff.write(out, root, b"GIT ")
            return {"mine.git": out.getvalue()}
        rows, heap = [(x, y) for x in (5, 15) for y in (4, 9, 14)], [(5, 4), (6.5, 5.1), (8, 4), (5.9, 7), (7.7, 7.9), (9.3, 6.4)]
        for wish in ("A temple. Six pillars stand in two rows.", "A temple with two rows of three pillars."):
            one = wished.lined_up(wish)[-1]
            self.assertEqual([wished.in_line(one, standing(*spots), ("mine",))[0] for spots in (rows, heap, rows[:4])], [demands.THERE, demands.WRONG, demands.MISSING], wish)

    def test_a_clock_that_ticks_is_there(self):
        """"A clock ticks on the wall" was heard by nobody"""
        said = lambda wish: [(one.words, one.about, one.how) for one in wished.hears(wish, (demands.Demand("x", "mood"),)) if one.kind == "thing"]
        self.assertEqual(said("A clock ticks on the wall."), [("A clock", "", 'make_thing(what="A clock at the wall", area="AREA")'), ("on the wall", "A clock", "")])
        self.assertEqual(said("The room is silent, and an old clock ticks loudly.")[0][::2], ("an old clock", 'make_thing(what="an old clock", area="AREA")'))
        self.assertEqual([one[0] for one in said("A clock ticks loudly. An old clock stands on the shelf.")], ["An old clock", "on the shelf"])  # one and the same
        self.assertEqual(said("He comes at ten o'clock, and the clock strikes twelve."), [])

    def test_the_shelf_may_be_said_first(self):
        for wish, what, at in (("On the shelf stands a stuffed owl.", "a stuffed owl on the shelf", "On the shelf"), ("In the corner lies an anchor.", "an anchor in the corner", "In the corner")):
            said = {one.words: one for one in wished.hears(wish, (demands.Demand("x", "mood"),)) if one.kind == "thing"}
            (thing, its), = [(words, one) for words, one in said.items() if not one.about]
            self.assertEqual((its.how, said[at].about), (f'make_thing(what="{what}", area="AREA")', thing), wish)

    def test_a_wish_for_nothing_else_is_heard_too(self):
        """An anchor is told of in the second round only, and that came with nothing to go by if nobody had heard anything in the first"""
        with mock.patch.object(demands, "HEARS", [wished.hears]), mock.patch.object(demands, "WHOLE", []), mock.patch.object(demands, "PLACED", []):
            self.assertEqual([one.words for one in demands.heard("An anchor lies there.") if one.kind == "thing"], ["An anchor"])

    def test_what_stands_or_lies_somewhere_is_a_thing_without_a_list_too(self):
        for wish, things in (("On three pedestals stand a jeweled crown and a ledger.", ["three pedestals", "a jeweled crown", "a ledger"]), ("A broken staff lies there.", ["A broken staff"]), ("An army lies before the gate.", []), ("a room with a stage", ["a stage"])):
            self.assertEqual(sorted(one.words for one in wished.hears(wish, (demands.Demand("x", "mood"),)) if one.kind == "thing"), sorted(things), wish)

    def test_ribbons_belong_to_the_maypole(self):
        """White ribbons were made as a thing of their own, beside the maypole"""
        with mock.patch.object(demands, "HEARS", [lambda wish, so_far=(): [demands.Demand("A maypole", "thing", start=wish.index("A maypole"))], wished.hears]):
            self.assertEqual([one.words for one in demands.heard("Fine. A maypole with red and white ribbons stands on the meadow.") if one.kind], ["A maypole", "with red and white ribbons"])


if __name__ == "__main__":
    unittest.main()
