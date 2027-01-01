"""Tests of what a wish says of rooms, furniture and doors, and of whether that is there. The areas are made up, neither the game nor the toolset is needed"""
import io
import math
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
import furniture
import leftright
import shelf

shelf.load()
import fittings  # noqa: E402  the shelf knows where it stands
from demands import MISSING, THERE, WRONG  # noqa: E402

PALETTE = [{"path": ["Misc", name]} for name in ("Stand", "Gold", "Gong", "Well, Stone", "Rowboat")]
HALL, KITCHEN = {(0, 0), (1, 0)}, {(4, 0)}


def thing(role, x, y, z=0.0, name="Thing"):
    return gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("X"), TemplateResRef=gff.ResRef("x"), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(z),
                      VarTable=gff.List([gff.Struct(0, Name=gff.CExoString(furniture.GOES_FOR), Type=gff.Dword(3), Value=gff.CExoString(role))]))


def door(locked):
    return gff.Struct(8, LocName=creatures.text("Door"), Tag=gff.CExoString("D"), Locked=gff.Byte(locked))


def area(*things, doors=()):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Placeable List"], root["Door List"] = gff.List([*things]), gff.List([*doors])
    gff.write(out, root, b"GIT ")
    return {"hall.are": b"", "hall.git": out.getvalue()}


DINING = [thing("long table", 5, 5), thing("throne", 2, 5), *[thing("bench", 5, 3 + 4 * n) for n in range(2)], *[thing("candle", 4 + n / 2, 5, 0.9) for n in range(5)], *[thing("banner", 1 + n, 9) for n in range(3)]]
COOKING = [thing("stove", 42, 5), thing("barrel", 44, 5), thing("cauldron", 45, 5)]


class Fittings(unittest.TestCase):
    def setUp(self):
        self.interior, self.title, self.name = True, "Castle Interior", "The Hall"
        plan = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=self.interior, title=self.title), shown=lambda area: self.name, land=lambda area: "land", haks=lambda: ())
        for what, name, does in ((fittings, "rows", lambda: PALETTE), (fittings.plans, "Plan", lambda *_: plan), (fittings.roomsense, "found", lambda land: {1: HALL, 2: KITCHEN}), (fittings.roomsense, "ready", lambda land, tiles: "")):
            here = mock.patch.object(what, name, does)
            here.start()
            self.addCleanup(here.stop)

    def heard(self, wish):
        return [(one.words, one.kind, one.many, one.about) for one in demands.heard(wish) if one.kind in ("area", "room", "thing")]

    def states(self, wish, files):
        return [(one.words, one.state) for one in demands.checked(demands.heard(wish), files, ("hall",)) if one.kind in ("area", "room", "thing")]

    def test_several_of_a_thing_of_our_own_are_several(self):
        """furnish knows that "gongs" are two at least, and make_thing made one"""
        ways = {one.words: one.how for one in demands.heard("a hall with gongs and two bells") if one.kind == "thing"}
        self.assertIn('make_thing(what="2 gongs", area="AREA")', ways["gongs"])
        self.assertIn('make_thing(what="two bells", area="AREA")', ways["two bells"])

    def test_what_a_thing_is_made_of_is_no_piece_of_its_own(self):
        """The palette has a "Stone" and an "Obelisk": the first one was taken, and the second one, right behind it, was held for what the stone does"""
        with mock.patch.object(fittings, "rows", lambda: [*PALETTE, *({"path": ["Misc", name]} for name in ("Stone", "Obelisk", "Stone Blocks"))]):
            for wish, words, many in (("A black stone obelisk stands there.", "A black stone obelisk", 1), ("Two stone obelisks stand there.", "Two stone obelisks", 2), ("Stone benches stand there.", "Stone benches", 2), ("Black stone benches stand there.", "Black stone benches", 2),
                                      ("A black stone lies there.", "A black stone", 1), ("Six stone blocks lie there.", "Six stone blocks", 6)):
                self.assertEqual([one[:3] for one in self.heard(wish)], [(words, "thing", many)], wish)
            self.assertEqual([one[:3] for one in self.heard("A black stone blocks the way.")], [("A black stone", "thing", 1), ("blocks the way", "thing", 1)])  # that is where it lies

    def test_a_wooden_chest_is_no_iron_one(self):
        """The game has none of iron, and the check took any chest for it"""
        call = lambda wish: next(one.how for one in demands.heard(wish) if one.kind == "thing").split("(")[0]
        self.assertEqual([call(wish) for wish in ("An iron chest stands there.", "A chest made of iron stands there.", "A stone bench stands there.", "A wooden chest stands there.")], ["make_thing", "make_thing", "furnish", "furnish"])
        def piece(role, code):
            one = thing(role, 5, 5, name=role)
            one["TemplateResRef"] = gff.ResRef(code)
            return one
        for wish, code, state in (("An iron chest stands there.", "plc_chest1", WRONG), ("An iron chest stands there.", "iron_chest", THERE), ("A chest made of iron stands there.", "plc_chest1", WRONG), ("A wooden chest stands there.", "plc_chest1", THERE),
                                  ("A chest stands there.", "plc_chest1", THERE)):
            self.assertEqual([state for _, state in self.states(wish, area(piece("chest", code)))], [state], (wish, code))
        self.assertEqual([state for _, state in self.states("A stone bench stands there.", area(piece("bench", "plc_bench"), piece("bench", "nw_plc_dwarfbnch")))], [THERE])

    def test_rooms_and_their_things_in_the_users_words(self):
        self.assertEqual(self.heard("Make a dining hall in a castle interior, with two long tables, many candles and food on the table"),
                         [("a dining hall", "room", 1, ""), ("a castle interior", "area", 1, ""), ("two long tables", "thing", 2, ""), ("many candles", "thing", 5, ""), ("food", "thing", 1, ""), ("on the table", "thing", 1, "food")])
        self.assertEqual(self.heard("a kitchen table"), [("a kitchen table", "thing", 1, "")])
        self.assertEqual(self.heard("a gong and a locked door"), [("a gong", "thing", 1, ""), ("a locked door", "thing", 1, "")])

    def test_what_is_no_furniture(self):
        self.assertEqual(self.heard("Two guards with halberds stand at the gate"), [])
        self.assertEqual(self.heard("banners in blue and gold"), [("banners in blue and gold", "thing", 2, "")])
        self.assertEqual(self.heard("a merchant with barrels around him"), [("barrels", "thing", 2, "")])
        self.assertEqual(self.heard("a king sits at the table"), [])

    def test_what_the_game_has_and_no_word_found(self):
        """All of these stand ready in the game, and the count said that nobody knows them"""
        self.assertEqual([words for words, kind, *_ in self.heard("a cave with cobwebs, three eggs, two corpses, a furnace, bear skins and a chandelier") if kind == "thing"], ["cobwebs", "three eggs", "two corpses", "a furnace", "bear skins", "a chandelier"])
        self.assertEqual([furniture.of_words(words) if hasattr(furniture, "of_words") else [role for *_, role in furniture.spans(words)] for words in ("a nest with three eggs", "a big pyre", "a mountain of gold", "a cake")], [["nest with eggs"], ["pyre"], ["treasure"], ["food"]])
        self.assertEqual(self.heard("Smoke rises from the chimney")[0][:2], ("Smoke rises from the chimney", "thing"))
        self.assertNotIn("smoke", [words for words, *_ in self.heard("two guests smoke")])
        self.assertEqual(self.heard("Four kobolds guard the entrance with spears"), [])  # they hold them
        self.assertEqual([words for words, kind, *_ in self.heard("a hall where eight chairs stand in the middle") if kind == "thing"], ["eight chairs", "in the middle"])

    def test_a_fire_is_a_fire_whatever_it_is_called(self):
        fire = demands.Demand("a great fire", "thing")
        self.assertEqual([fittings.checks(fire, area(thing("", 5, 5, name=name)), ("hall",))[0] for name in ("Campfire", "Fireplace", "Barrel")], [THERE, THERE, MISSING])

    def test_how_it_is_brought(self):
        self.assertIn('furnish(area="AREA", what="food on the table")', [one.how for one in demands.heard("food on the table")])

    def test_a_room_is_what_stands_in_it(self):
        self.assertEqual(self.states("a dining hall and a kitchen", area(*DINING, *COOKING)), [("a dining hall", THERE), ("a kitchen", THERE)])
        self.assertEqual(self.states("a dining hall and a kitchen", area(*DINING)), [("a dining hall", THERE), ("a kitchen", MISSING)])

    def test_outside_a_room_is_somebody_elses(self):
        self.interior = False
        demand = next(one for one in demands.heard("a smithy") if one.kind == "room")
        self.assertIsNone(fittings.checks(demand, area(*DINING), ("hall",)))

    def test_the_kind_of_area(self):
        self.assertEqual(self.states("a castle interior", area()), [("a castle interior", THERE)])
        self.title = "City Interior"
        self.assertEqual(self.states("a castle interior", area()), [("a castle interior", WRONG)])
        self.interior = False
        self.assertEqual(self.states("a castle interior", area()), [("a castle interior", WRONG)])

    def test_things_are_counted(self):
        self.assertEqual(self.states("many candles and four banners", area(*DINING)), [("many candles", THERE), ("four banners", MISSING)])
        self.assertEqual(self.states("a well", area(thing("", 5, 5, name="Old Well"))), [("a well", THERE)])
        self.assertEqual(self.states("without any candles", area(*DINING)), [("without any candles", WRONG)])
        self.assertEqual(self.states("without any candles", area()), [("without any candles", THERE)])

    def test_names_that_say_it_in_another_way(self):
        plates = [thing("plate", 5 + n / 9, 5, 0.9, "Plate, White - Stew") for n in range(3)]
        self.assertEqual(self.states("food on the table and a crate", area(*DINING, *plates, thing("", 9, 9, name="Wooden Open Box"))), [("food", THERE), ("on the table", THERE), ("a crate", THERE)])
        self.assertEqual(self.states("a chest", area(thing("drawers", 5, 5, name="Chest of Drawers"))), [("a chest", MISSING)])

    def test_on_the_table_is_not_on_the_floor(self):
        self.assertEqual(self.states("food on the table", area(*DINING, thing("food", 5, 5, 0.9)))[-1], ("on the table", THERE))
        self.assertEqual(self.states("food on the table", area(*DINING, thing("food", 5, 5, 0)))[-1], ("on the table", WRONG))
        self.assertEqual(self.states("food on the table", area(*DINING, thing("food", 15, 5, 0.9)))[-1], ("on the table", WRONG))
        self.assertEqual(self.states("food on the table", area(*DINING))[-1], ("on the table", MISSING))

    def test_what_hangs_on_a_wall_is_where_it_was_wished(self):
        """No file has a thing called wall, so "spears on the walls" was asked for again and again, and there were twelve racks"""
        self.assertEqual(self.states("banners on the walls", area(thing("banner", 5, 5), thing("banner", 9, 5)))[-1], ("on the walls", THERE))
        self.assertEqual(self.states("banners on the walls", area())[-1], ("on the walls", MISSING))

    def test_where_in_a_room_it_stands_goes_along(self):
        """"In the middle stands a statue" asked for a statue, and nobody told where. Furnish knows these places"""
        said = lambda wish: [(one.words, one.about, one.how.split("\n")[0].partition('what="')[2][:-2]) for one in sorted(fittings.hears(wish), key=lambda one: one.start) if one.kind == "thing"]
        for wish, those in (("In the middle of the great hall stands a large statue.", [("In the middle of the great hall", "a large statue", ""), ("a large statue", "", "a large statue in the middle of the great hall")]),
                            ("A throne stands at the wall.", [("A throne", "", "A throne at the wall"), ("at the wall", "A throne", "")]),
                            ("On the left stands a fountain, on the right a statue.", [("On the left", "a fountain", ""), ("a fountain", "", "a fountain on the left"), ("on the right", "a statue", ""), ("a statue", "", "a statue on the right")]),
                            ("In the corner stands a statue, and in the middle an anvil.", [("In the corner", "a statue", ""), ("a statue", "", "a statue in the corner"), ("in the middle", "an anvil", ""), ("an anvil", "", "an anvil in the middle")]),
                            ("A chest stands to the right of the throne.", [("A chest", "", "A chest stands to the right of the throne"), ("to the right of the throne", "A chest", "A chest stands to the right of the throne")]),
                            ("To the right of the throne stands a chest.", [("To the right of the throne", "a chest", "a chest to the right of the throne"), ("a chest", "", "a chest to the right of the throne")]),
                            ("an anvil in the middle", [("an anvil", "", "an anvil in the middle"), ("in the middle", "an anvil", "")]),
                            ("In the corner stand a barrel and a chest.", [("In the corner", "a barrel", ""), ("a barrel", "", "a barrel in the corner"), ("a chest", "", "a chest in the corner")]),
                            ("In the middle stands a statue, and two chests in the corners.", [("In the middle", "a statue", ""), ("a statue", "", "a statue in the middle"), ("two chests", "", "two chests in the corners"), ("in the corners", "two chests", "")]),
                            ("A long table with eight chairs stands in the middle.", [("A long table", "", "A long table in the middle"), ("eight chairs", "", "eight chairs"), ("in the middle", "A long table", "")]),
                            ("In the middle of the room lies a red rug.", [("In the middle of the room", "a red rug", ""), ("a red rug", "", "a red rug in the middle of the room")]),
                            ("On the table lies a book.", [("On the table", "a book", "a book on the table"), ("a book", "", "a book on the table")]),
                            ("Above the fireplace hangs a painting.", [("Above the fireplace", "a painting", "a painting above the fireplace"), ("a painting", "", "a painting above the fireplace")])):
            self.assertEqual(said(wish), those, wish)
        ways = next(one.how for one in fittings.hears("A throne stands at the wall.") if not one.about).split("\n")
        self.assertEqual(ways[1], 'furnish(area="AREA", what="A throne")')  # for when no wall has room for it

    def test_whether_it_stands_there(self):
        """In a hall of 20 by 12 m"""
        def open_for(x, y, way, most):
            a, b = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[way]
            return next(far for far in range(1, most) if not (0 <= x + far * a <= 20 and 0 <= y + far * b <= 12))
        plan = SimpleNamespace(drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"hall.are": b""})), tileset=lambda area: None, haks=lambda: ())
        with mock.patch.object(leftright.walk, "Walk", lambda *_: SimpleNamespace(open_for=open_for)):
            there = {part: [fittings.lies_in(SimpleNamespace(at=spot), part, plan, "hall") for spot in ((10, 6), (12, 7), (1, 6), (1, 1), (17, 10))] for part in ("middle", "wall", "corner", "head")}
        self.assertEqual(there, {"middle": [True, True, False, False, False], "wall": [False, False, True, True, True], "corner": [False, False, False, True, True], "head": [None] * 5})

    def test_on_which_side_of_the_room_it_stands(self):
        """"Three barrels on the right" wanted something that is called "the right": nothing is, the call was made three times, and there were nine barrels"""
        with mock.patch.object(fittings.leftright, "lies", lambda plan, area, x, y: "left" if y > 7 else "right" if y < 5 else "middle"):
            for y, state in ((2, THERE), (6, WRONG), (9, WRONG)):
                self.assertEqual(self.states("a barrel on the right side of the room", area(thing("barrel", 5, y)))[-1], ("on the right side of the room", state))
        with mock.patch.object(fittings.leftright, "lies", lambda *_: None):  # outdoors: whoever wished it has to look
            self.assertEqual(self.states("a barrel on the right", area(thing("barrel", 5, 2)))[-1], ("on the right", demands.OPEN))

    def test_what_hangs_above_or_behind_somebody(self):
        """"Of a queen" stood between the painting and its place, "above" was no place, and neither was a person"""
        calls = lambda wish: [(one.words, one.about, one.how.split("\n")[0].partition('what="')[2][:-2]) for one in demands.heard(wish) if one.kind == "thing"]
        self.assertEqual(calls("a study with a fireplace, a painting of the late master Corwin hangs above the fireplace")[1:],
                         [("a painting", "", "a painting of the late master Corwin hangs above the fireplace"), ("of the late master Corwin", "a painting", "a painting of the late master Corwin hangs above the fireplace"), ("above the fireplace", "a painting", "a painting of the late master Corwin hangs above the fireplace")])
        judge = demands.Demand("Judge Harrow", "person", start=0)
        for who in ("the judge", "Harrow"):
            said = [(one.words, one.about) for one in fittings.hears(f"Judge Harrow sits there. A painting of a queen hangs behind {who}.", (judge,))]
            self.assertEqual(said, [("A painting", ""), ("of a queen", "A painting"), (f"behind {who}", "A painting")])
        self.assertEqual(calls("Two statues of white marble stand at the door")[0][:2], ("Two statues of white marble", ""))
        self.assertEqual(calls("a statue of a griffin stands in the left corner"), [("a statue", "", "a statue of a griffin in the left corner"), ("of a griffin", "a statue", "a statue of a griffin in the left corner"), ("in the left corner", "a statue", "")])

    def test_a_statue_that_has_a_shape_is_made(self):
        """"A statue of a knight" got the game's own statue, with that name on it"""
        ways = lambda wish: [[re.sub(r'(, area="AREA"|area="AREA", )', "", way) for way in one.how.split("\n")] for one in demands.heard(wish) if one.kind == "thing" and not one.about]
        self.assertEqual(ways("a statue of a lion stands in the left corner"), [['make_thing(what="a statue of a lion in the left corner")', 'make_thing(what="a statue of a lion")', 'furnish(what="a statue of a lion in the left corner")', 'furnish(what="a statue of a lion")']])
        for wish, tool in (("a marble statue of the old queen Mara", "make_thing"), ("Two statues of kings stand beside the throne.", "make_thing"), ("a knight statue", "make_thing"), ("a statue of an angel and a chest", "make_thing"), ("a statue", "furnish"),
                           ("a statue of a dwarf king", "furnish"), ("a statue of the king's dog", "furnish"), ("a statue of a knight on a horse", "furnish"), ("a statue of a king and his queen", "furnish"), ("a statue of the griffin Xar", "furnish"), ("a statue of the dragon Xar", "make_thing"), ("a painting of a king", "furnish")):
            self.assertEqual(ways(wish)[0][0].partition("(")[0], tool, wish)
        self.assertEqual([(one.words, one.about) for one in demands.heard("A statue of a woman with a jug stands in the corner.") if one.kind == "thing"], [("A statue", ""), ("of a woman with a jug", "A statue"), ("in the corner", "A statue")])  # it is no jug that stands there
        with mock.patch.object(demands, "STATUES", []):  # without the library things
            self.assertEqual(ways("a statue of a lion")[0][0], 'furnish(what="a statue of a lion")')

    def test_either_statue_will_do(self):
        for name, more, state in (("Statue Of A Woman With A Jug", (), THERE), ("Statue of a woman", (thing("pots", 6, 5, name="Pots"),), THERE), ("Statue of a woman", (), WRONG), ("Statue", (), WRONG)):
            self.assertEqual(self.states("a statue of a woman with a jug", area(thing("statue", 5, 5, name=name), *more))[-1], ("of a woman with a jug", state), name)
        for name in ("King Statue", "Statue of kings"):
            self.assertEqual(self.states("two statues of kings", area(*[thing("statue", x, 5, name=name) for x in (3, 5)])), [("two statues", THERE), ("of kings", THERE)], name)

    def test_a_picture_says_whom_it_shows(self):
        """"Of a queen" was left to the user, for nothing told what was on it"""
        for name, state in (("Painting of a queen", THERE), ("Painting", WRONG), ("Painting of a king", WRONG)):
            self.assertEqual(self.states("a painting of the queen", area(thing("painting", 5, 5, name=name)))[-1], ("of the queen", state), name)
        self.assertEqual(self.states("a painting of a queen", area(thing("chair", 5, 5, name="Queen")))[-1], ("of a queen", MISSING))

    def test_above_is_right_there(self):
        """How high it hangs no file tells: a painting has its height in its model"""
        for x, state in ((5, THERE), (9, WRONG)):
            self.assertEqual(self.states("a banner above the fireplace", area(thing("fireplace", 5, 5), thing("banner", x, 5)))[-1], ("above the fireplace", state), x)

    def test_behind_somebody_is_the_wall_they_turn_their_back_to(self):
        """Far away is fine, for that is where the wall is. In the next room it is not, on whichever side of the wall between them it hangs"""
        judge = gff.Struct(4, FirstName=creatures.text("Judge Harrow"), LastName=creatures.text(""), Tag=gff.CExoString("J"), TemplateResRef=gff.ResRef("j"), XPosition=gff.Float(17), YPosition=gff.Float(5), ZPosition=gff.Float(0), XOrientation=gff.Float(1), YOrientation=gff.Float(0))
        for x, y, way, state in ((0.1, 5, 90, THERE), (0.1, 9.5, 90, THERE), (19.8, 5, 270, WRONG), (-0.1, 5, 270, WRONG), (0.1, 5, 270, WRONG), (0.1, 25, 90, WRONG)):
            painting = thing("painting", x, y)
            painting["Bearing"] = gff.Float(math.radians(way))
            files = area(painting)
            root = demands.opened(files["hall.git"])
            root["Creature List"], out = gff.List([judge]), io.BytesIO()
            gff.write(out, root, b"GIT ")
            demand = demands.Demand("behind the judge", "thing", about="A painting", start=1)
            self.assertEqual(fittings.checks(demand, files | {"hall.git": out.getvalue()}, ("hall",))[0], state, (x, y))

    def test_behind_a_throne_is_the_wall_at_its_back(self):
        """What hung 5 m away in any direction was behind it, and what hung right behind it at the end of the hall was not"""
        throne = thing("throne", 10, 5)
        throne["Bearing"] = gff.Float(math.radians(270))  # it looks to the west, and its back is to the east
        for x, y, way, state in ((19.8, 5, 270, THERE), (19.8, 6.2, 270, THERE), (19.8, 8, 270, WRONG), (10, 9.8, 0, WRONG), (6, 5, 90, WRONG)):
            painting = thing("painting", x, y)
            painting["Bearing"] = gff.Float(math.radians(way))
            self.assertEqual(self.states("a throne and a painting behind the throne", area(throne, painting))[-1], ("behind the throne", state), (x, y))

    def test_the_table_that_somebody_sits_behind(self):
        """Nothing asked for it: "behind a high table" was only how the judge sits"""
        wish = "Judge Harrow sits between two guards behind a high table."
        so_far = demands.Demand("Judge Harrow", "person", start=0), demands.Demand("sits between", "doing", about="Judge Harrow", start=13)
        self.assertEqual([(one.words, one.how) for one in fittings.hears(wish, so_far)], [("a high table", 'furnish(area="AREA", what="a high table before Judge Harrow")')])
        self.assertEqual([one.words for one in fittings.hears("Judge Harrow sits there. Behind a high table is a door.", so_far)], ["a door"])  # that is not how somebody sits
        there = demands.Demand("two high tables", "thing", 2, start=60)
        self.assertEqual(fittings.hears(wish, (*so_far, there)), [])  # one of those is meant

    def test_others_can_ask_for_its_things(self):
        self.assertEqual([demands.spot(one) for _, one in demands.meant("the throne", area(*DINING), ("hall",))], [(2, 5, 0)])
        self.assertEqual(len(demands.meant("the door", area(doors=[door(0)]), ("hall",))), 1)

    def test_doors_and_their_locks(self):
        self.assertEqual(self.states("two doors", area(doors=[door(0), door(1)])), [("two doors", THERE)])
        self.assertEqual(self.states("a locked door", area(doors=[door(0)])), [("a locked door", MISSING)])

        locked = lambda *doors: fittings.checks(demands.Demand("two locked doors", "thing", 2), area(doors=[door(one) for one in doors]), ("hall",))
        self.assertEqual((locked(1, 0, 1), locked(1, 0)), ((THERE, ""), (MISSING, "1 of 2")))

    def test_a_room_that_was_planned_by_a_name_is_found_by_it(self):
        """Nobody can see from its furniture that a chamber is that of the chief"""
        told = SimpleNamespace(names={(1, 0): "guard room", (2, 0): "guard room", (3, 0): "hall of the chief"})
        with mock.patch.object(fittings.bench, "open_now", lambda: SimpleNamespace(rooms="told"), create=True), mock.patch.object(fittings.bench, "module_haks", lambda: (), create=True):
            plan = fittings.plans.Plan()
            plan.drv, plan.as_told = SimpleNamespace(), lambda area: told
            checked = lambda words, many=1: fittings.checks(demands.Demand(words, "room", many), area(), ("hall",))
            self.assertEqual(checked("the hall of the chief"), (THERE, ""))
            self.assertEqual(checked("two guard rooms", 2), (THERE, ""))
            self.assertEqual(checked("three guard rooms", 3)[0], MISSING)
            self.assertEqual(checked("the chamber of the oracle"), (MISSING, "no room was planned by that name"))
            plan.shown = lambda area: "Inn"
            self.assertEqual(fittings.checks(demands.Demand("the inn", "room", place="Inn"), area(), ("hall",)), (THERE, ""))  # a place of its own behind a door
            self.assertEqual(fittings.checks(demands.Demand("the inn", "room", place="Yard"), area(), ("hall",))[0], MISSING)

    def test_a_thing_may_be_a_part_of_a_ready_made_room(self):
        """It is a part of the tile then, and no file lists it"""
        gong = demands.Demand("a gong", "thing")
        self.assertEqual(fittings.checks(gong, area(), ("hall",))[0], MISSING)
        with mock.patch.object(fittings.roomsense, "ready", lambda land, tiles: "temple with a gong"):
            self.assertIsNone(fittings.checks(gong, area(), ("hall",)))

    def test_without_an_area_nothing_is_there(self):
        self.assertEqual(fittings.checks(demands.Demand("a gong", "thing"), {}, ("hall",)), (MISSING, "there is no area yet"))

    def test_a_ring_around_something_and_an_event(self):
        """Benches in a circle around the maypole stood anywhere, and a pie contest brought a pie"""
        said = {one.words: one.how for one in fittings.hears("Benches stand in a circle around the maypole")}
        self.assertEqual([*said], ["Benches", "in a circle around the maypole"])
        self.assertIn('what="Benches stand around the maypole"', said["Benches"])
        self.assertEqual([one.words for one in fittings.hears("The baker judges a pie contest at a table with six pies")], ["six pies"])

    def test_what_hangs_between_the_houses(self):
        """Four lanterns "between the houses" stood in one row on the green"""
        for wish, words, where in (("Lanterns hang between the houses.", "Lanterns", "between the houses"), ("Between the houses hang garlands.", "garlands", "Between the houses"), ("Garlands from house to house.", "Garlands", "from house to house")):
            said = {one.words: (one.about, one.how.split("\n")[0]) for one in fittings.hears(wish)}
            how = f'furnish(area="AREA", what="{words} {where[0].lower()}{where[1:]}")'
            self.assertEqual(said, {words: ("", how), where: (words, how)}, wish)
            self.assertTrue(all(wish[one.start:].startswith(one.words) for one in fittings.hears(wish)), wish)
        place = next(one for one in fittings.hears("Lanterns hang between the houses.") if one.about)
        plan, self.interior = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=self.interior)), False
        state = lambda *spots, houses=((10, 10),): (mock.patch.object(fittings.housing, "between_houses", lambda *_: list(houses)), area(*[thing("lantern", *spot, name="Lantern") for spot in spots]))
        for given, its in ((state((12, 9)), THERE), (state((30, 30)), WRONG), (state(), MISSING), (state((12, 9), houses=()), None)):
            with given[0]:
                self.assertEqual((fittings.thing_checked(place, plan, given[1], ["hall"]) or [None])[0], its)

    def test_what_stands_before_the_houses(self):
        """furnish put two torches beside the doors, and the wish asked for them in the middle of the green"""
        for wish, words, where in (("Two torches burn before the houses.", "Two torches", "before the houses"), ("Lanterns in front of the houses.", "Lanterns", "in front of the houses"), ("Outside the houses stand barrels.", "barrels", "Outside the houses")):
            said = {one.words: (one.about, one.how.split("\n")[0]) for one in fittings.hears(wish)}
            how = f'furnish(area="AREA", what="{words} {where[0].lower()}{where[1:]}")'
            self.assertEqual(said, {words: ("", how), where: (words, how)}, wish)
        place = next(one for one in fittings.hears("Lanterns stand before the houses.") if one.about)
        plan = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=False))
        with mock.patch.object(fittings.housing, "before_houses", lambda *_: [(10, 10)]):
            for spots, its in ((((12, 9),), THERE), (((30, 30),), WRONG), ((), MISSING)):
                there = area(*[thing("lantern", *spot, name="Lantern") for spot in spots])
                self.assertEqual(fittings.thing_checked(place, plan, there, ["hall"])[0], its)

    def ways(self, wish):
        """{the words: (what they are said of, the first call)}"""
        return {one.words: (one.about, one.how.split("\n")[0]) for one in demands.heard(wish) if one.kind == "thing"}

    def test_what_is_said_of_a_list_holds_for_each(self):
        """"A cart and a barrel stand by the road": the barrel got the place, and the cart stood anywhere"""
        for wish, things, where in (("A hall. A bed and a chest stand in the corner.", ("A bed", "a chest"), "in the corner"), ("A village with a road. A barrel, a crate and a chest stand by the road.", ("A barrel", "a crate", "a chest"), "by the road"),
                                    ("A hall. A chest and a barrel stand beside the throne.", ("A chest", "a barrel"), "beside the throne")):
            ways, abouts = self.ways(wish), {one.about for one in demands.heard(wish) if one.words == where}
            for one in things:
                self.assertRegex(ways[one][1], rf'what="{one} (?:stand )?{where}"', wish)
            self.assertEqual(abouts, {*things}, wish)
        ways = self.ways("A tavern with a chest, two guards stand at the door.")
        self.assertNotIn("door", ways["a chest"][1])  # that is said of the guards

    def test_it_is_what_was_spoken_of_before(self):
        """"Before it stands an obelisk": nobody heard "before", and the obelisk stood anywhere"""
        for wish, one, its, where in (("A temple. A statue stands at the far end. Before it stands a chest.", "a chest", "Before it", "before the statue"), ("A hall. A table stands in the corner, and a candle stands on it.", "a candle", "on it", "on the table"),
                                      ("A hall. A table stands in the corner. On it lies a book. Beside it stands a chest.", "a chest", "Beside it", "beside the table"),
                                      ("A village with a church. Before it stands a chest.", "a chest", "Before it", "before the church")):
            ways = self.ways(wish)
            self.assertEqual((ways[one], ways[its]), (("", f'furnish(area="AREA", what="{one} {where}")'), (one, f'furnish(area="AREA", what="{one} {where}")')), wish)
        self.assertNotIn("Before it", self.ways("A temple. Before it stands a chest."))  # from inside of it nobody sees that
        wish = "A hall. A table stands there. On it stands a candle."
        for up, its in ((0.9, THERE), (0, WRONG)):
            self.assertIn(("On it", its), self.states(wish, area(thing("table", 5, 5), thing("candle", 5, 5, up))))

    def test_what_a_table_is_told_to_have_stands_on_it(self):
        """"A table with a candle and a book stands in the corner": the book stood in the corner, and the candle somewhere"""
        ways = self.ways("A hall. A table with a candle and a book stands in the corner.")
        self.assertEqual([ways[one] for one in ("A table", "a candle", "a book")], [("", f'furnish(area="AREA", what="{what}")') for what in ("A table in the corner", "a candle on the table", "a book on the table")])
        self.assertEqual((ways["with a candle"][0], ways["and a book"][0]), ("a candle", "a book"))
        self.assertNotIn("on the table", str(self.ways("A hall. A table with four chairs stands in the corner.")))
        self.assertNotIn("on the altar", self.ways("A crypt. A grave with flowers lies there. An altar stands at the end.")["flowers"][1])
        for spot, its in (((5, 5, 0.9), THERE), ((15, 5, 0.9), WRONG)):
            self.assertIn(("with a candle", its), self.states("A hall. A table with a candle stands there.", area(thing("table", 5, 5), thing("candle", *spot))))

    def test_between_two_of_them(self):
        """"An altar stands between two pillars": no pillar was made, or two "between two cracked pillars" anywhere"""
        ways = self.ways("A temple. An altar stands between two braziers.")
        self.assertEqual([ways[one] for one in ("An altar", "two braziers", "between two braziers")], [("", 'furnish(area="AREA", what="An altar")'), ("", 'furnish(what="two braziers beside the altar", area="AREA")'), ("An altar", 'furnish(what="two braziers beside the altar", area="AREA")')])
        both = 'furnish(area="AREA", what="an altar, two braziers beside the altar")'
        self.assertEqual({how for _, how in self.ways("A temple. Between two braziers stands an altar.").values()}, {both})  # neither can have its place before the other is there
        for spots, its in (((3, 7), THERE), ((6, 7), WRONG), ((3,), WRONG)):
            self.assertIn(("between two braziers", its), self.states("A temple. An altar stands between two braziers.", area(thing("altar", 5, 5), *[thing("brazier", x, 5) for x in spots])))

    def test_outside_a_house(self):
        """"Barrels stand outside the inn": they stood anywhere in the village, and nobody checked it"""
        for where in ("outside the inn", "in the garden of the inn", "at the door of the inn"):
            how = f'furnish(area="AREA", what="Barrels {where}")'
            ways = self.ways(f"A village with an inn. Barrels stand {where}.")
            self.assertEqual((ways["Barrels"], ways[where]), (("", how), ("Barrels", how)))
        self.assertNotIn("outside", str(self.ways("A village. Barrels stand outside the village.")))
        place, self.interior = next(one for one in demands.heard("A village with an inn. Barrels stand outside the inn.") if one.about), False
        plan = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=False))
        inn = ("hall", {"Tag": "Inn", "X": 25.0, "Y": 25.0, "Z": 0.0, "Building": True, "Covers": [(2, 2)]})
        for there, spot, its in (([inn], (33, 25), THERE), ([inn], (55, 25), WRONG), ([], (33, 25), None)):
            with mock.patch.object(demands, "meant", lambda *_: there), mock.patch.object(fittings.onground, "front_of", lambda *_: None):
                self.assertEqual((fittings.thing_checked(place, plan, area(thing("barrel", *spot, name="Barrel")), ["hall"]) or [None])[0], its)
        place = next(one for one in demands.heard("A village with an inn. Barrels stand before the inn.") if one.about)
        for front, its in ((((29, 25), (1, 0)), THERE), (((21, 25), (-1, 0)), WRONG)):  # the same spot, and the door on this side or on the other
            with mock.patch.object(demands, "meant", lambda *_: [inn]), mock.patch.object(fittings.onground, "front_of", lambda *_: front):
                self.assertEqual(fittings.thing_checked(place, plan, area(thing("barrel", 32, 25, name="Barrel")), ["hall"])[0], its)

    def test_a_garden_of_a_house_is_no_room(self):
        """"In the garden of the inn" was looked for as a room of that name, and a kennel behind the inn was not there"""
        import wherein
        ask = lambda words: demands.Demand(words, "thing", 1, about="A kennel", how=f'make_thing(what="A kennel {words}", area="AREA")')
        with mock.patch.object(demands, "meant", lambda *_: [("hall", {})]), mock.patch.object(wherein.plans, "Plan", mock.MagicMock()):
            self.assertIsNone(wherein.checks(ask("in the garden of the inn"), {}, ("hall",)))
            self.assertIsNotNone(wherein.checks(ask("in the kitchen"), {}, ()))

    def test_a_cart_of_our_own_stands_before_the_house_too(self):
        """make_thing took "in front of the inn" for any side of it, and dropped every other word"""
        for where in ("outside the inn", "in front of the inn", "before the inn", "behind the inn", "in the garden of the inn"):
            ways = self.ways(f"A village with an inn. A snowman stands {where}.")
            self.assertEqual((ways["A snowman"], ways[where]), (("", f'make_thing(what="A snowman {where}", area="AREA")'), ("A snowman", f'make_thing(what="A snowman {where}", area="AREA")')))


if __name__ == "__main__":
    unittest.main()
