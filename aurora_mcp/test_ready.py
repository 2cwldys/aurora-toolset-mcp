"""Tests of the calls that a program takes out of a wish by itself, and of the places of a wish. With a made-up library, for the engine knows none of the words"""
import io
import unittest
from unittest import mock

import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import ready
from demands import MISSING, THERE, Demand


def area(name):
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, Name=creatures.text(name)), b"ARE ")
    return out.getvalue()


class Ready(unittest.TestCase):
    def test_whole_calls_are_read(self):
        said = 'new_area(name="Mill (old)", rooms="a hall"), then place(area="AREA", things=[{"kind": "placeable", "what": "Barrel"}])'
        self.assertEqual(ready.calls(said), [("new_area", {"name": "Mill (old)", "rooms": "a hall"}), ("place", {"area": "AREA", "things": [{"kind": "placeable", "what": "Barrel"}]})])

    def test_what_a_reader_has_to_fill_in_is_no_call(self):
        for said in ('make_thing(what="a bell", name="its name")', "Write that talk yourself", 'grade(area=HERE, what="loot")', "", 'write_conversation(lines=[...])', "place(1, 2"):
            self.assertEqual(ready.calls(said), [], said)

    def test_who_comes_into_one_area_comes_in_one_call(self):
        come = lambda who, place="": Demand(who, "person", start=len(who), state=MISSING, place=place, how=f'make_person(area="AREA", who="{who}")')
        tries, some = {}, [come("a monk"), come("two nuns"), come("a drunken friar", "Cellar"), Demand("a bell", "person", start=90, state=MISSING)]
        todo, without = ready.next_calls(some, tries, "abbey")
        self.assertEqual(todo, [("make_person", {"area": "abbey", "who": "a monk\ntwo nuns"}), ("make_person", {"area": "Cellar", "who": "a drunken friar"})])
        self.assertEqual([one.words for one in without], ["a bell"])
        self.assertEqual({*tries.values()}, {1})

    def test_who_is_there_already_is_not_made_again(self):
        """A second round said "a monk sweeps", and two monks stood there"""
        sweeps = Demand("sweeps", "doing", start=9, state=MISSING, how='make_person(area="AREA", who="a monk, without weapons sweeps the floor")')
        monk = Demand("a monk", "person", start=0, state=MISSING, how='make_person(area="AREA", who="a monk")')
        self.assertEqual(ready.next_calls([sweeps], {}, "abbey")[0], [("make_person", {"area": "abbey", "who": "the monk sweeps the floor"})])
        self.assertIn("a monk", ready.next_calls([monk, sweeps], {}, "abbey")[0][0][1]["who"].split("\n"))

    def test_a_new_area_is_counted_before_it_is_furnished(self):
        some = [Demand("a school", "room", start=0, state=MISSING, how='new_area(name="School", rooms="a library")'), Demand("a library", "room", start=9, state=MISSING, how='furnish(area="AREA", what="a library")')]
        self.assertEqual([tool for tool, _ in ready.next_calls(some, {}, "")[0]], ["new_area"])
        self.assertEqual([tool for tool, _ in ready.next_calls(some[1:], {}, "school")[0]], ["furnish"])

    def test_the_same_call_comes_once(self):
        some = [Demand(words, "thing", start=n, state=MISSING, how='furnish(area="AREA", what="a table with candles")') for n, words in enumerate(("a table", "candles"))]
        self.assertEqual(len(ready.next_calls(some, {}, "hall")[0]), 1)


class Places(unittest.TestCase):
    """demands.PLACED: which part of a wish belongs into which of its areas"""
    def test_a_library_says_where_something_belongs(self):
        place = lambda wish, some: [one._replace(place="Cellar" if "wine" in one.words else "Tavern", how="furnish it") for one in some]
        with mock.patch.object(demands, "HEARS", [lambda wish, so_far: [Demand("a bar", "thing"), Demand("wine", "thing")]]), mock.patch.object(demands, "PLACED", [place]):
            self.assertEqual([(one.words, one.place) for one in demands.heard("a bar and wine") if one.kind], [("a bar", "Tavern"), ("wine", "Cellar")])

    def test_a_library_with_a_fault_changes_nothing(self):
        def broken(wish, some):
            raise KeyError("cellar")
        with mock.patch.object(demands, "HEARS", [lambda wish, so_far: [Demand("a bar", "thing")]]), mock.patch.object(demands, "PLACED", [broken]):
            self.assertEqual([one.words for one in demands.heard("a bar") if one.kind], ["a bar"])

    def test_it_is_only_looked_for_where_it_belongs(self):
        files, some = {"one.are": area("Tavern"), "two.are": area("Cellar"), "three.are": b"broken"}, [Demand("wine", "thing", place="Cellar"), Demand("a bar", "thing"), Demand("a cat", "thing", place="Attic")]
        seen = []
        with mock.patch.object(demands, "CHECKS", [lambda one, files, areas: seen.append((one.words, areas)) or ((THERE, "") if "two" in areas else (MISSING, ""))]):
            demands.checked(some, files, ("one", "two", "three"))
        self.assertEqual(seen, [("wine", ("two",)), ("a bar", ("one", "two", "three")), ("a cat", ("one", "two", "three"))])  # nobody made an attic yet

    def test_a_place_that_no_library_knows_is_known_by_its_name(self):
        one = Demand("a school", "area", place="School of Magic", how='new_area(name="School of Magic")')
        with mock.patch.object(demands, "CHECKS", []):
            for name, state in (("Village", MISSING), ("School of Magic", THERE)):
                self.assertEqual(demands.checked([one], {"a.are": area(name)}, ("a",))[0].state, state)
            self.assertEqual(demands.checked([one._replace(place="")], {"a.are": area("Village")}, ("a",))[0].state, demands.OPEN)
            rooms = Demand("Three chambers", "room", 3, place="Chambers", how='new_area(name="Chambers")')
            self.assertEqual(demands.checked([rooms], {"a.are": area("Keep")}, ("a",))[0].state, demands.OPEN)  # a number of rooms is no name, so nobody misses an area called Chambers

    def test_the_call_goes_to_its_place(self):
        one = Demand("wine", "thing", place="Cellar", how='furnish(area="AREA", what="wine")')
        self.assertEqual(demands.filled(one, area="tavern"), 'furnish(area="Cellar", what="wine")')
        self.assertEqual(demands.filled(one._replace(place=""), area="tavern"), 'furnish(area="tavern", what="wine")')


    def test_a_place_that_stands_is_not_made_again_and_the_rest_goes_on(self):
        area = Demand("a mill", "area", 1, "", 0, "Mill", demands.THERE, place="Mill")
        pond = Demand("a pond", "area", 1, "", 9, "", demands.MISSING, place="Mill", how='new_area(name="Mill", rooms="a pond")')
        cat = Demand("a cat", "person", 1, "", 20, "", demands.MISSING, how='make_person(area="AREA", who="a cat")')
        self.assertEqual([tool for tool, _ in ready.next_calls([area, pond, cat], {}, "Mill")[0]], ["make_person"])


if __name__ == "__main__":
    unittest.main()
