"""Tests of the list of what a wish asks for. With a made-up library, for the engine knows none of the words itself"""
import json
import os
import re
import unittest
from unittest import mock

import demands
from demands import EYES, Demand, heard

WISH = "Please make a lighthouse with two red lamps, and a keeper who sings. It should be scary"


def lamps(wish, so_far):
    return [Demand("two red lamps", "thing", 2), Demand("red", "looks", about="two red lamps")] if "lamps" in wish else []


class Demands(unittest.TestCase):
    def setUp(self):
        """No library hears or checks anything here but what a test puts there, also where another test has loaded them all in the same process"""
        self.enterContext(mock.patch.multiple(demands, HEARS=[], WHOLE=[], CHECKS=[], PLACED=[], MEANT=[]))

    def of(self, wish, *hears):
        with mock.patch.object(demands, "HEARS", hears):
            return heard(wish)

    def test_a_chest_that_stands_somewhere_is_not_the_cat(self):
        """ "A cat sleeps in the kitchen, and a chest stands in the bedroom": the cat was sent to the bedroom. "A knight with a shield and a sword stands at the gate" goes on about the knight"""
        for wish, last in (("A cat sleeps in the kitchen, and a chest stands in the bedroom.", "kitchen"), ("A guard drinks; two barrels of beer lie beside him.", "drinks"), ("A maid sweeps while a big fire burns in the hearth.", "sweeps"),
                           ("A knight with a shield and a sword stands at the gate.", "."), ("Three bandits play dice, and a fourth stands at the door.", "."), ("A king sits on the throne, and stands up.", ".")):
            self.assertTrue(wish[:demands.its_end(wish, 6, len(wish))].rstrip().endswith(last), wish)
    def test_something_is_one(self):
        """"Something with tentacles" were two, for tentacles are several"""
        self.assertEqual([demands.number(words, words.split()[-1]) for words in ("something with tentacles", "somebody in boots", "tentacles", "three monsters", "a guard")], [1, 1, 2, 3, 1])

    def test_the_second_call_is_about_the_same_one(self):
        """"The captive is tied to a stake, without weapons" made a new captive each time that it was tried again, until four sat there"""
        there = Demand("A captive", "person", state=demands.THERE)
        does = Demand("is tied to a stake", "doing", about="A captive", state=demands.WRONG, how='make_person(area="AREA", who="A captive is tied to a stake, without weapons")')
        self.assertEqual(demands.of_those_there(does, [there]).how, 'make_person(area="AREA", who="the captive is tied to a stake")')
        self.assertEqual(demands.of_those_there(does, [there._replace(state=demands.MISSING)]).how, does.how)  # nobody is there yet

    def test_who_is_greeted_stands_there(self):
        """"A priest greets the guard": the greeting was heard as a whole, and nobody was there to be greeted"""
        said = "A priest greets the guard at the door."
        one = demands.Demand("greets the guard", "doing", 1, "A priest", 9)
        with mock.patch.object(demands, "WHOLE", [lambda *_: [one]]):
            self.assertEqual(demands.apart(said), ([one], "A priest beside the guard at the door."))
            self.assertEqual(demands.apart(said + " Six guards sit there.")[1].split(), ["A", "priest", "at", "the", "door.", "Six", "guards", "sit", "there."])  # it is one of the six
        for words in ("greets dwarves", "greets the player", "greets the guests", "greets the old visitor", "greets everybody"):
            self.assertEqual(demands.who_is_greeted(one._replace(words=words), f"A priest {words}."), -1, words)

    def test_what_no_library_hears_stays_in_the_list(self):
        """Without any library everything the user said is still there, so that nothing gets lost in silence"""
        said = self.of(WISH)
        self.assertEqual([one.words for one in said], ["lighthouse with two red lamps", "keeper who sings", "scary"])
        self.assertEqual([(one.kind, one.state, bool(one.why)) for one in said], [("", demands.OPEN, True)] * 2 + [("", EYES, False)])  # no file can say what is scary

    def test_what_somebody_only_knows_of_is_no_thing(self):
        """"A monk knows of a hidden door" made a door, for a library that is asked before all others took it out of his mouth"""
        door = lambda wish, so_far=(): [Demand("a hidden door", "thing", start=wish.find("a hidden door"))] if "a hidden door" in wish else []
        with mock.patch.object(demands, "WHOLE", (door,)):
            self.assertEqual([one.words for one in demands.heard("A monk knows of a hidden door") if one.kind == "thing"], [])
            self.assertEqual([one.words for one in demands.heard("A monk stands at a hidden door") if one.kind == "thing"], ["a hidden door"])

    def test_a_library_hears_what_it_knows(self):
        said = self.of(WISH, lamps)
        self.assertEqual([(one.words, one.kind, one.many) for one in said], [("lighthouse", "", 1), ("two red lamps", "thing", 2), ("red", "looks", 1), ("keeper who sings", "", 1), ("scary", "", 1)])
        for one in said:
            self.assertEqual(WISH[one.start:one.end], one.words)
        self.assertEqual(self.of("a hall", lamps)[0].words, "hall")

    def test_only_the_users_own_words_count(self):
        """And a library with a fault, or one that hears the same as another, changes nothing"""
        def broken(wish, so_far):
            raise KeyError("wick")
        made_up = lambda wish, so_far: [Demand("three candles", "thing"), Demand("", "thing"), Demand("lighthouse", "no such kind")]
        self.assertEqual(self.of(WISH, broken, lamps, made_up, lamps), self.of(WISH, lamps))

    def test_a_library_that_breaks_is_named(self):
        """One wrong name in it, and a wish of forty people had none: nobody was told, for the error went by in silence"""
        def broken(wish, so_far):
            raise AttributeError("no such field")
        with mock.patch.dict(os.environ):
            os.environ.pop("AURORA_LOUD", None)
            some = self.of(WISH, broken, lamps)
            self.assertIn("A fault of ours, and none of this wish", demands.told(some))
            self.assertIn("AttributeError: no such field", demands.told(some))
            self.assertNotIn("A fault of ours", demands.told(self.of(WISH, lamps)))
            os.environ["AURORA_LOUD"] = "1"  # as in all our tests
            self.assertRaises(AttributeError, self.of, WISH, broken)

    def test_each_library_hears_what_was_heard_before(self):
        seen = []
        self.of(WISH, lambda wish, so_far: seen.append(so_far) or [], lamps)
        self.assertEqual([[one.words for one in some] for some in seen], [[], ["two red lamps", "red"], ["two red lamps", "red"]])  # also what others hear who come later

    def test_what_belongs_together_is_heard_by_one(self):
        """A lamp that is only spoken of is none to build, and the words behind it keep their place"""
        wish = "A keeper who says 'two red lamps', and two red lamps"
        says = lambda text, so_far: [Demand("says 'two red lamps'", "talk", start=13)]
        found = lambda text, so_far: [Demand("two red lamps", "thing", 2, start=text.find("two red lamps"))]
        with mock.patch.object(demands, "WHOLE", [says]):
            self.assertEqual([(one.words, one.start) for one in self.of(wish, found) if one.kind], [("says 'two red lamps'", 13), ("two red lamps", 39)])
            some, left = demands.apart(wish)  # for whoever looks into a wish without asking the libraries
            self.assertEqual(([one.words for one in some], left), (["says 'two red lamps'"], "A keeper who" + " " * 21 + ", and two red lamps"))
        with mock.patch.object(demands, "WHOLE", [mock.Mock(side_effect=KeyError("wick"))]):
            self.assertEqual(demands.apart(wish), ([], wish))

    def test_a_wish_without_what_goes_to_somebody_else(self):
        """What joined it to the rest goes with it, and nothing else does"""
        for wish, words, left in (("a crypt where four skeletons ambush the party, and an old priest", "four skeletons ambush the party", "a crypt, and an old priest"), ("a hall with a red lantern and a bed", "a red lantern", "a hall, and a bed"), ("a red lantern, please", "a red lantern", ""),
                                  ("A cook\na red lantern\nA bard", "a red lantern", "A cook\nA bard"), ("Rooms: two. A red lantern hangs there. A bed.", "A red lantern hangs there", "Rooms: two. A bed."), ("Last room: a red lantern, a bed", "a red lantern", "Last room: a bed"),
                                  ("A hall. Last room: a red lantern. First room: a bed", "a red lantern", "A hall. First room: a bed"), ("a red lantern", "a red lantern", ""), ("a table", "", "a table")):
            self.assertEqual(demands.without(wish, [Demand(words, start=wish.index(words))] if words else []), left, wish)

    def test_the_same_words_twice(self):
        """A place that is given counts, otherwise it is the first one"""
        wish = "a lamp at the door and a lamp at the well"
        both = self.of(wish, lambda wish, so_far: [Demand("a lamp", "thing"), Demand("a lamp", "thing", start=wish.rindex("a lamp"))])
        self.assertEqual([one.start for one in both if one.kind], [0, wish.rindex("a lamp")])

    def test_how_many_and_whose_words(self):
        for wish, noun, words, many in (("put three old lamps there", "lamps", "three old lamps", 3), ("a row of lamps", "lamps", "a row of lamps", 2), ("many candles", "candles", "many candles", demands.MANY), ("a dozen lamps", "lamps", "a dozen lamps", 12),
                                        ("with two groups of orcs", "orcs", "two groups of orcs", 4), ("near the well", "well", "the well", 1), ("the three guards", "guards", "three guards", 3), ("a pack of four wolves", "wolves", "four wolves", 4), ("thirty barrels", "barrels", "thirty barrels", 30),
                                        ("two dwarves stir, two roll barrels", "barrels", "barrels", 2), ("a chest that holds two rings", "rings", "two rings", 2), ("behind the bar stands Berta", "Berta", "Berta", 1), ("a four poster bed", "bed", "a four poster bed", 1), ("a cave full of old bats", "bats", "old bats", 2),
                                        ("a squat dwarf sits there", "dwarf", "a squat dwarf", 1), ("on the throne sits King Aldric", "Aldric", "King Aldric", 1)):
            start = wish.index(noun)
            said = wish[demands.whole(wish, start):start + len(noun)]
            self.assertEqual((said, demands.number(said, noun)), (words, many), wish)

    def test_the_order_of_making(self):
        some = [Demand("a talk", "talk", start=0), Demand("odd", start=3), Demand("a king", "person", start=9), Demand("a throne", "thing", start=20), Demand("a table", "thing", start=12)]
        self.assertEqual([one.words for one in demands.in_order(some)], ["a table", "a throne", "a king", "a talk", "odd"])

    def test_what_hangs_behind_somebody_waits_for_them(self):
        """"A painting behind the judge" was asked for before there was a judge, and hung somewhere"""
        fits = lambda what: f'furnish(area="AREA", what="{what}")\nmake_thing(what="{what}", area="AREA")'
        some = [Demand("a painting", "thing", start=0, how=fits("a painting of a queen hangs behind the judge")), Demand("a chest", "thing", start=5, how=fits("a chest behind the counter")),
                Demand("a brazier", "thing", start=8, how=fits("a brazier before the judge's bench")), Demand("Judge Harrow", "person", start=20), Demand("two guards", "person", start=30),
                Demand("a table", "thing", start=40, how=fits("a table before Judge Harrow")), Demand("a crate", "thing", start=50, how=fits("a crate before the guard post"))]
        self.assertEqual([one.words for one in demands.in_order(some)], ["a chest", "a brazier", "a crate", "Judge Harrow", "two guards", "a painting", "a table"])

    def test_goods_wait_for_their_merchant(self):
        """"A merchant sells wool" laid the wool next to a merchant who wasn't there yet, and it was refused three times"""
        cloth = 'place(area="AREA", things=[{"kind": "placeable", "what": "cloth", "next_to": "merchant"}])'
        some = [Demand("a merchant", "person", start=0, state=demands.MISSING), Demand("wool", "thing", start=17, how=cloth, state=demands.MISSING), Demand("a wolf", "person", start=30, state=demands.MISSING),
                Demand("a cart", "thing", start=40, state=demands.MISSING), Demand("red", "looks", start=50, about="a wolf", state=demands.MISSING)]
        self.assertEqual([one.words for one in demands.in_order(some)], ["a cart", "a merchant", "a wolf", "wool", "red"])
        shop = demands.Demand("The merchant Ada sells wool", "shop", 1, "", 0, how='make_shop(area="AREA", what="The merchant Ada sells wool")')  # whoever keeps a shop comes with it
        shield = demands.Demand("A shield", "thing", 1, "", 29, how='furnish(area="AREA", what="A shield hangs behind Ada")')
        self.assertEqual([one.words for one in demands.in_order([shop, shield])], ["The merchant Ada sells wool", "A shield"])
        self.assertEqual([one.words for one in demands.next_ones(some)], ["a cart"])
        self.assertEqual([one.words for one in demands.next_ones(some[:1] + some[2:3] + some[1:2])], ["a merchant", "a wolf"])

    def test_who_is_there_already_is_not_made_once_more(self):
        """Three cooks stood in the galley of a ship: no check knew the galley, so "a cook stirs the soup in the galley" was made again and again"""
        some = [Demand("A cook", "person", 1, start=0, how='make_person(area="AREA", who="A cook stirs the soup")'), Demand("stirs the soup", "doing", 1, "A cook", 7, how='make_person(area="AREA", who="A cook stirs the soup")')]
        for there, who in ((demands.THERE, "the cook"), (demands.MISSING, "A cook")):
            with mock.patch.object(demands, "CHECKS", [lambda one, files, areas, there=there: (there if one.kind == "person" else demands.WRONG, "")]):
                self.assertEqual([one.how for one in demands.checked(some, {}, ("ship",))][1], f'make_person(area="AREA", who="{who} stirs the soup")')

    def test_a_stone_hut_is_no_stone(self):
        heard_ = self.of("a stone hut and a stone", lambda wish, so_far: [Demand("a stone", "thing", start=0), Demand("a stone hut", "room", start=0), Demand("a stone", "thing", start=16)])
        self.assertEqual([(one.words, one.start) for one in heard_ if one.kind], [("a stone hut", 0), ("a stone", 16)])

    def test_it_can_be_written_down(self):
        some = self.of(WISH, lamps)
        rows = json.loads(json.dumps(demands.plain(some)))
        self.assertEqual(demands.read([{**row, "of a newer version": 1} for row in rows]), some)

    def test_a_question_is_no_wish(self):
        """ "Why doesn't the guard walk?" had three demands, and only two of them were found"""
        for words, asks in (("why doesn't the guard walk?", True), ("the ghoul never moves", True), ("who patrols where?", True), ("The guard is stuck. Why?", True), ("but the cook doesn’t walk", True), ("is it too empty", True),
                            ("a guard who never moves", False), ("can you make a guard who never sleeps?", False), ("Why doesn't he walk? Make him walk.", False), ("the guard shall not move", False), ("a crypt", False)):
            self.assertEqual(demands.only_asks(words), asks, words)

    def test_an_empty_wish_asks_for_nothing(self):
        self.assertEqual([self.of(wish) for wish in ("", "please make it", "...")], [[]] * 3)

    def test_what_the_files_show(self):
        """Only what a library has seen counts as met. A check that breaks, or that says something else than a state, has seen nothing"""
        some = [Demand("two lamps", "thing", 2), Demand("a keeper", "person"), Demand("red", "looks"), Demand("sings"), Demand("scary", state=EYES), Demand("a dog", "person", state=demands.CROSSED), Demand("a bell", "thing")]
        def broken(one, files, areas):
            raise ValueError("no such table")
        def lamp(one, files, areas):
            self.assertEqual((files, areas), ({"a.git": b""}, ("a",)))
            return {"two lamps": (demands.THERE, ""), "a keeper": (demands.MISSING, "nobody there"), "red": (demands.WRONG, "it is blue"), "a dog": (demands.THERE, ""), "a bell": ("fine", "")}.get(one.words)
        with mock.patch.object(demands, "CHECKS", (broken, lamp)):
            seen = demands.checked(some, {"a.git": b""}, ("a",))
        self.assertEqual([one.state for one in seen], [demands.THERE, demands.MISSING, demands.WRONG, demands.OPEN, EYES, demands.CROSSED, demands.OPEN])
        self.assertEqual(demands.counted(seen), (1, 5))
        said = demands.told(seen)
        for line in ("1 of 5 demands of the user were found in the files (20 %).", "Missing: 'a keeper': nobody there.", "Not as they said: 'red': it is blue.", "look yourself: 'sings'; 'a bell'.", "For the user's own eyes: scary."):
            self.assertIn(line, said)
        self.assertIn("'sings'; and 1 more.", demands.told(seen, 1))
        with mock.patch.object(demands, "CHECKS", ()):
            self.assertEqual(demands.counted(demands.checked(some, {}, ())), (0, 5))  # without any library nothing is called right

    def test_the_last_word_of_a_check(self):
        """A shelf at the wall was right for "a shelf with six books", for a second library had only looked for a shelf"""
        some, sees = [Demand("a shelf with six books", "thing")], lambda one, files, areas: (demands.THERE, "")
        for last, state in (((demands.MISSING, "2 of 6 books", True), demands.MISSING), ((demands.MISSING, "2 of 6 books"), demands.THERE)):
            with mock.patch.object(demands, "CHECKS", (lambda *_: last, sees)):
                self.assertEqual(demands.checked(some, {}, ())[0].state, state)

    def test_what_is_wrong_next_door_is_said_as_it_is_there(self):
        """"nobody is there who could ask" was said in the village of somebody who stands in the tavern and is silent"""
        check = lambda one, files, areas: (demands.WRONG, "is silent") if areas == ("inn",) else (demands.MISSING, "nobody is there who could say it")
        with mock.patch.object(demands, "CHECKS", [check]):
            some, _ = demands.next_door(demands.checked([Demand("asks for help", "talk", about="Marta")], {}, ("village",)), {}, [{"from_area": "village", "to_area": "inn"}], "village")
        self.assertEqual([(one.state, one.why, one.area) for one in some], [(demands.WRONG, "is silent", "inn")])

    def test_what_stands_behind_a_door_is_not_missing(self):
        """A harbor village, its tavern and the cellar below were one wish. Asked about the tavern the answer was 11 of 34, for all that stood in the other two"""
        some = [Demand("a bar", "thing"), Demand("gulls", "mood"), Demand("four barrels", "thing", 4), Demand("rainy", "mood"), Demand("a lion", "person"), Demand("no dogs", "person", 0), Demand("scary")]
        stand = {"tavern": {"a bar"}, "village": {"gulls", "rainy"}, "cellar": {"four barrels"}, "far_away": {"a lion"}}
        def sees(one, files, areas):
            if one.words == "scary":
                return None
            if one.words == "no dogs":
                return demands.WRONG, "a dog"
            return (demands.THERE, "") if any(one.words in stand[area] for area in areas) else (demands.WRONG, "no weather inside") if one.words == "rainy" else (demands.MISSING, "")
        links = [{"from_area": a, "to_area": b} for a, b in (("tavern", "village"), ("village", "tavern"), ("tavern", "cellar"), ("cellar", "tavern"), ("village", None))]
        with mock.patch.object(demands, "CHECKS", (sees,)):
            seen, beside = demands.next_door(demands.checked(some, {}, ("tavern",)), {}, links, "tavern")
        self.assertEqual(beside, {"village": ["gulls", "rainy"], "cellar": ["four barrels"]})
        self.assertEqual([(one.state, one.area) for one in seen], [(demands.THERE, "tavern"), (demands.THERE, "village"), (demands.THERE, "cellar"), (demands.THERE, "village"), (demands.MISSING, "tavern"),
                                                                  (demands.WRONG, "tavern"), (demands.OPEN, "tavern")])
        self.assertIn("Of these in The Cellar, where a way leads from here: four barrels.", demands.told(seen, beside={"The Cellar": beside["cellar"]}))
        with mock.patch.object(demands, "CHECKS", (sees,)):  # without any way it is as before
            self.assertEqual(demands.next_door(demands.checked(some, {}, ("tavern",)), {}, [], "tavern")[1], {})

    def test_a_file_is_read_once_for_all_checks(self):
        """Counting a hall took seven seconds after each call, for thirty checks read its file again"""
        demands.opened.cache_clear()
        with mock.patch.object(demands, "load_gff", side_effect=lambda data: ({"it": data}, "GIT")) as reads:
            self.assertIs(demands.opened(b"a hall"), demands.opened(b"a hall"))
        demands.opened.cache_clear()
        self.assertEqual(reads.call_count, 1)

    def test_who_has_seen_it_is_right(self):
        """One library knows only what is inside, another only what is outside"""
        lacks, sees = lambda one, files, areas: (demands.MISSING, "none inside"), lambda one, files, areas: (demands.THERE, "")
        for checks, many, state in (((lacks, sees), 1, demands.THERE), ((lacks, lacks), 1, demands.MISSING), ((sees, lambda *_: (demands.WRONG, "one is left")), 0, demands.WRONG)):
            with mock.patch.object(demands, "CHECKS", checks):
                self.assertEqual(demands.checked([Demand("a smithy", "room", many)], {}, ())[0].state, state)

    def test_what_words_mean(self):
        """Each library names its own, and one with a fault takes nothing away"""
        def broken(words, files, areas):
            raise KeyError("wick")
        lamp, king = {"X": 1.0, "Y": 2.0, "Z": 0.5}, {"XPosition": 3.0, "YPosition": 4.0, "ZPosition": 0.0}
        with mock.patch.object(demands, "MEANT", (broken, lambda words, files, areas: [("hall", lamp)] if "lamp" in words else None, lambda words, files, areas: [("hall", king)])):
            self.assertEqual(demands.meant("the lamp", {}, ("hall",)), [("hall", lamp), ("hall", king)])
            self.assertEqual([demands.spot(one) for _, one in demands.meant("the lamp", {}, ())], [(1, 2, 0.5), (3, 4, 0)])

    def test_the_share_is_never_rounded_up(self):
        self.assertEqual([demands.share(*one) for one in ((19, 20), (948, 1000), (949, 1000), (0, 3), (0, 0))], [95, 94, 94, 0, 100])
        self.assertEqual(demands.told([]), "")

    def test_what_comes_next(self):
        """A few at a time, those that others need first, and nothing that failed often enough"""
        row = lambda words, kind, start, state=demands.MISSING, about="": Demand(words, kind, about=about, start=start, state=state)
        some = [row("a king", "person", 0), row("red", "looks", 8, about="a king"), row("a cook", "person", 20, demands.THERE), row("white", "looks", 30, demands.WRONG, "a cook"), row("a throne", "thing", 40), row("sings", "", 50, demands.OPEN)]
        names = lambda **more: [one.words for one in demands.next_ones(some, **more)]
        self.assertEqual(names(), ["a throne"])
        tried = {(40, "a throne"): 3}
        self.assertEqual(names(tries=tried), ["a king"])
        self.assertEqual(names(tries=tried | {(0, "a king"): 3}), ["white"])  # the king's red is not asked for: there is no king who could wear it
        self.assertEqual(names(tries=tried | {(0, "a king"): 3, (30, "white"): 3}), [])
        self.assertEqual(len(demands.next_ones([row(f"a cook {n}", "person", n) for n in range(9)])), 6)

    def test_a_long_wish_gets_an_order(self):
        kinds = ("person", "talk", "thing", "room", "loot", "mood", "")
        some = [Demand(f"{kind or 'odd'} {n}", kind, start=n) for n in range(2) for kind in kinds]
        lines = demands.outline(some).splitlines()
        self.assertEqual([line.rpartition(": ")[2] for line in lines], ["room 0; mood 0; room 1; mood 1", "thing 0; thing 1", "person 0; person 1", "talk 0; talk 1", "loot 0; loot 1", "odd 0; odd 1"])
        self.assertEqual(demands.outline(some[:5]), "")

    def test_another_way_after_each_try(self):
        one = Demand("a well", how="place(...)\nmake_thing(...)")
        self.assertEqual([demands.way(one, tries) for tries in range(3)], ["place(...)", "make_thing(...)", "make_thing(...)"])

    def test_the_count_for_the_user(self):
        some = [Demand("a king", "person", state=demands.THERE), Demand("blue", "looks", about="a queen", state=demands.WRONG), Demand("a cook", "person", state=demands.MISSING), Demand("sings"), Demand("scary", state=EYES)]
        self.assertEqual(demands.short(some), "1 of 4 that you asked for. Missing: a cook. Not as you said: blue (a queen). I can't check: sings. For your own eyes: scary.")

    def test_what_a_preview_still_lacks(self):
        """Short, the first thing to make first, and nothing if there is nothing to do"""
        some = [Demand("a king", "person", state=demands.THERE), Demand("blue", "looks", about="a king", state=demands.WRONG, why="it is red"), Demand("a cook", "person", state=demands.MISSING, how='make_person(area="AREA", who="a cook")'), Demand("sings"), Demand("scary", state=EYES)]
        self.assertEqual(demands.gap(some, "hall"), 'What was asked for: 1 of 4 are there. Missing: a cook; blue (a king): it is red. 1 more can\'t be checked. Add what is missing to this preview before you ask for the yes. First: make_person(area="hall", who="a cook")')
        self.assertEqual(demands.gap([one for one in some if one.state not in (demands.MISSING, demands.WRONG)]), "")
        self.assertIn('First: make_person(area="the area", who="a cook")', demands.gap([Demand("a cart track", "area", state=demands.MISSING), *some]))  # nobody knows a call for the track
        self.assertIn("; and 4 more. ", demands.gap([Demand(f"a cook {n}", "person", state=demands.MISSING) for n in range(9)]))

    def test_what_they_cross_out_stays_out(self):
        """On the page or in words, and also when they add something to the wish afterwards"""
        with mock.patch.multiple(demands, HEARS=(lamps,), CHECKS=()):
            ledger, wish = demands.Ledger(), "two red lamps and a bell"
            state = lambda words: [(one.words, one.state) for one in ledger.now(words, "a", {})]
            state(wish)
            self.assertFalse(ledger.cross("without the bell, please"))
            self.assertTrue(ledger.cross('Leave out: "bell"'))
            self.assertEqual(demands.counted(ledger.some), (0, 2))
            self.assertEqual(state(f'{wish}. Leave out: "two red lamps". A keeper'), [("two red lamps", demands.CROSSED), ("red", demands.OPEN), ("bell", demands.CROSSED), ("keeper", demands.OPEN)])
            self.assertEqual(state("a bell"), [("bell", demands.OPEN)])  # another wish

    def test_the_list_for_the_page(self):
        self.assertEqual(demands.ticks([Demand("red", "looks", about="a king", state=demands.WRONG, why="it is blue", area="hall")]), [{"words": "red", "state": "wrong", "why": "it is blue", "area": "hall", "about": "a king"}])

    def test_only_what_changed_since_the_wish_counts(self):
        """Two guards who stood there before are not the ones that were asked for now"""
        seen = []
        look = lambda one, files, areas: seen.append(areas) or ((demands.THERE, "") if areas else (demands.MISSING, "nothing new"))
        with mock.patch.multiple(demands, HEARS=(lamps,), CHECKS=(look,)):
            ledger, old = demands.Ledger(), {"old.git": b"1", "old.are": b"1", "module.ifo": b"1"}
            state = lambda words, files, module="a": next(one for one in ledger.now(words, module, files) if one.words == "two red lamps").state
            self.assertEqual(state("two red lamps", old), demands.MISSING)
            self.assertEqual((state("two red lamps", old | {"new.git": b"1"}), seen[-1]), (demands.THERE, ("new",)))
            many = len(seen)
            state("two red lamps", old | {"new.git": b"1"})
            self.assertEqual(len(seen), many)  # nothing changed, so nothing is looked at again
            self.assertEqual(state("two red lamps. And a bell", old | {"new.git": b"1"}), demands.THERE)  # what they add belongs to the same wish
            self.assertEqual(state("hang up two red lamps", old | {"new.git": b"1"}), demands.MISSING)  # another wish begins with what is there
            self.assertEqual(state("hang up two red lamps", {"other.git": b"1"}, "b"), demands.MISSING)  # and so does another module

    def test_what_was_made_for_another_place_of_the_wish_counts(self):
        """The four barrels stood in the cellar, and the list of the preview had them as missing in the village"""
        hears = lambda wish, so_far: [Demand("a village", "area", place="Village"), Demand("four barrels", "thing", place="Village"), Demand("a bed", "thing", place="Tavern")]
        look = lambda one, files, areas: (demands.THERE, "") if one.kind == "area" or areas == ("cellar",) else (demands.MISSING, "")
        with mock.patch.multiple(demands, HEARS=(hears,), CHECKS=(look,)), mock.patch.object(demands, "homes", lambda some, files, areas: {name: name.lower() for name in ("Village", "Tavern") if name.lower() in areas}):
            some = demands.Ledger().now("a village with a tavern, four barrels, a bed", "a", {f"{name}.git": b"1" for name in ("village", "tavern", "cellar")}, {"module.ifo": b"1"})
        self.assertEqual([(one.words, one.state, one.area) for one in some if one.kind], [("a village", demands.THERE, "village"), ("four barrels", demands.THERE, "cellar"), ("a bed", demands.MISSING, "tavern")])

    def test_a_rule_of_the_module_is_there_as_soon_as_the_module_has_it(self):
        """"An agent can lead this module" was missing in its own preview: it stands in module.ifo alone, and nobody looked again when only that had changed"""
        hears = lambda wish, so_far: [Demand("a rule", "rule")]
        look = lambda one, files, areas: (demands.THERE, "") if files["module.ifo"] == b"ruled" else (demands.MISSING, "")
        with mock.patch.multiple(demands, HEARS=(hears,), CHECKS=(look,)):
            ledger = demands.Ledger()
            state = lambda module: next(one.state for one in ledger.now("a rule", "a", {"hall.git": b"1", "module.ifo": module}) if one.kind)
            self.assertEqual([state(b"1"), state(b"ruled"), state(b"1")], [demands.MISSING, demands.THERE, demands.MISSING])

    def test_a_rule_of_the_game_is_looked_for_in_the_tables(self):
        """No area tells of it: a table that is only shown counts at once, and after a hak was written each check looks again"""
        hak = {}
        hears = lambda wish, so_far: [Demand(hit[0], "rule", start=hit.start()) for hit in re.finditer(r"arrows stack to \d+", wish)]
        table = lambda one, files, areas: (demands.THERE, "") if (files | hak).get("baseitems.2da") == one.words.split()[-1].encode() else (demands.MISSING, "")
        with mock.patch.multiple(demands, WHOLE=(hears,), HEARS=(lamps,), CHECKS=(table,)):
            ledger = demands.Ledger()
            state = lambda files: ledger.now("arrows stack to 500", "a", files)[0].state
            self.assertEqual([state({}), state({"baseitems.2da": b"99"}), state({"baseitems.2da": b"500"}), state({})], [demands.MISSING, demands.MISSING, demands.THERE, demands.MISSING])
            hak["baseitems.2da"] = b"500"
            self.assertEqual(state({}), demands.MISSING)  # nobody has said that a hak was written
            ledger.look_again()
            self.assertEqual(state({}), demands.THERE)
        long = [Demand("arrows stack to 500", "rule"), *(Demand(f"a lamp {n}", "thing") for n in range(12))]
        self.assertTrue(demands.outline(long).endswith("\n2. And also: arrows stack to 500"))  # no part of the area, so it comes last


if __name__ == "__main__":
    unittest.main()
