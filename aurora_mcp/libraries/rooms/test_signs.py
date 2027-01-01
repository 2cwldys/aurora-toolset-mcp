"""Tests of the names of places that stand alone in a wish. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import ready
import shelf

shelf.load()
import signs  # noqa: E402  the shelf knows where it stands
import titles  # noqa: E402


class Signs(unittest.TestCase):
    def calls(self, wish):
        """[(name, rooms, what it lies behind)] of the places that are asked for"""
        return [*dict.fromkeys((given["name"], given.get("rooms", ""), given.get("inside_of", "")) for one in demands.heard(wish) for tool, given in ready.calls(demands.way(one)) if tool == "new_area" and "tileset" not in given)]

    def folk(self, wish):
        return [one.words for one in demands.heard(wish) if one.kind == "person"]

    def test_the_lion_of_a_tavern_is_nobody(self):
        """"The Stone Lion is a tavern" put somebody called The Stone Lion into a tavern without a name"""
        for wish, name, rooms in (("The Stone Lion is a tavern.", "The Stone Lion", "a tavern"), ("The Bronze Dragon is an old inn.", "The Bronze Dragon", "an old inn"), ("The King's Head is a tavern by the road.", "The King's Head", "a tavern"),
                                  ("The Drunken Sailor, a tavern.", "The Drunken Sailor", "a tavern"), ("The tavern The Prancing Knight stands at the road.", "The Prancing Knight", "a tavern"), ("The Stone Lion Tavern.", "The Stone Lion Tavern", "a tavern"),
                                  ("Build me the Drunken Sailor Inn.", "The Drunken Sailor Inn", "an inn"), ("A tavern called The Stone Lion.", "The Stone Lion", "a tavern")):
            self.assertEqual((self.calls(wish), self.folk(wish)), ([(name, rooms, "")], []), wish)

    def test_an_inn_with_a_name_is_a_place_behind_its_door(self):
        for wish, name in (("A village with an inn, the Golden Knight.", "The Golden Knight"), ("A village. The Golden Knight is an inn.", "The Golden Knight"), ("A village with the Golden Knight Inn.", "The Golden Knight Inn")):
            self.assertEqual((self.calls(wish), self.folk(wish)), ([("Village", "a village, an inn", ""), (name, "", "Village > inn")], []), wish)

    def test_who_is_in_a_tavern_stays_somebody(self):
        for wish, folk in (("Bruno is a tavern keeper.", ["Bruno is a tavern keeper"]), ("The Golden Knight is a hero.", ["The Golden Knight", "a hero"]), ("The Old Smith lives in a tavern.", ["The Old Smith"]), ("Marta is an innkeeper in a tavern.", ["Marta is an innkeeper"]),
                           ("A tavern, the old smith stands at the bar.", ["the old smith"]), ("The Stone Lion is a tavern. The Golden Knight sits at the bar.", ["The Golden Knight"])):
            self.assertEqual(self.folk(wish), folk, wish)

    def test_the_name_has_to_be_there(self):
        one = next(one for one in demands.heard("The Stone Lion is a tavern.") if one.kind == "looks")
        for there, state in ((["the stone lion"], demands.THERE), (["tavern"], demands.MISSING)):
            with mock.patch.object(titles, "names_in", lambda files, areas: there):
                self.assertEqual(signs.checks(one, {}, ())[0], state)
        self.assertIsNone(signs.checks(one._replace(words="red"), {}, ()))
        self.assertIsNone(signs.checks(one._replace(about="a fat man"), {}, ()))


if __name__ == "__main__":
    unittest.main()
