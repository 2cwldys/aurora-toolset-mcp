"""Tests of who is asked for in a wish. The palette is made up, neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import shelf

shelf.load()
import asked  # noqa: E402  the shelf knows where it stands

ROWS = [{"path": ["Animals", name], "resref": name.lower(), "tab": "Standard"} for name in ("Dog", "Wolf", "Goblin", "Six")]


class Asked(unittest.TestCase):
    def heard(self, wish):
        with mock.patch.object(asked, "rows", lambda: ROWS):
            return [(one.words, one.many, one.about) for one in asked.hears(wish)]

    def test_who_and_how_many(self):
        for wish, folk in (("Six guests", [("Six guests", 6)]), ("Twelve people live there", [("Twelve people", 12)]), ("the king and his loyal servants", [("the king", 1), ("his loyal servants", 2)]), ("a dozen human priests pray", [("a dozen human priests", 12)]),
                           ("The harbor master walks to an old beggar woman", [("The harbor master", 1), ("an old beggar woman", 1)]), ("four groups of goblins", [("four groups of goblins", 8)]),
                           ("fifteen dwarf guards and a dwarf foreman", [("fifteen dwarf guards", 15), ("a dwarf foreman", 1)]), ("at the end an ogre chief", [("an ogre chief", 1)]),
                           ("the king's throne in a tavern called The Old Knight", [])):
            self.assertEqual([(words, many) for words, many, _ in self.heard(wish)], folk, wish)

    def test_who_was_spoken_of_already_is_nobody_new(self):
        self.assertEqual([one[0] for one in self.heard("A king sits there. A thief kneels before the king, and the thief weeps. Another thief laughs")], ["A king", "A thief", "Another thief"])

    def test_what_they_wear_and_hold(self):
        for wish, looks in (("Two guards in blue with halberds stand at the gate", ["blue", "halberds"]), ("the general in red plate and a red cloak talks to a bard", ["red plate", "a red cloak"]),
                            ("a king with a white beard and a golden crown", ["a white beard", "a golden crown"]), ("a priestess in white prays", ["white"]), ("an elf in green and gold", ["green and gold"]),
                            ("an ambassador from the desert in white", ["white"]), ("a smith with a hammer, who sings", ["a hammer"]), ("a guard with a dog", []), ("A hag gives the boy free when one brings her the staff", []), ("give the king a red cloak", ["a red cloak"]), ("a maid in the kitchen", [])):
            self.assertEqual([words for words, _, about in self.heard(wish) if about], looks, wish)
        self.assertEqual(self.heard("two maids in white")[1], ("white", 1, "two maids"))

    def test_looks_said_later_belong_to_who_was_named_before(self):
        self.assertIn(("a red cloak", 1, "An old king"), self.heard("An old king sits there. The king wears a red cloak"))
        self.assertIn(("clothes", 1, "everybody"), self.heard("a hall with servants. Do their dialogue and clothes"))

    def test_who_shall_not_be_there(self):
        for wish, gone in (("a hall without guards", [("without guards", 0)]), ("two servants, no dogs", [("two servants", 2), ("no dogs", 0)]), ("remove the old man", [("remove the old man", 0)]), ("no windows", [])):
            self.assertEqual([(words, many) for words, many, _ in self.heard(wish)], gone, wish)

    def test_the_list_hears_them_and_loses_nothing(self):
        """What people do the library life hears, and nothing is heard twice"""
        with mock.patch.object(asked, "rows", lambda: ROWS):
            said = demands.heard("Two guards in blue stand at the gate")
        self.assertEqual([(one.words, one.kind) for one in said if one.kind in ("person", "looks", "doing", "")], [("Two guards", "person"), ("blue", "looks"), ("stand at the gate", "doing")])

    def test_animals_are_known_by_the_palette(self):
        with mock.patch.object(asked, "bench", object()), mock.patch.object(asked.palette, "rows", lambda kind, files, haks: ROWS if (kind, files, haks) == ("creature", {}, ()) else 1 / 0):
            self.assertEqual([one.words for one in asked.hears("a guard with two wolves")], ["a guard", "two wolves"])


    def test_who_has_no_trade_that_a_list_knows(self):
        for wish, folk in (("Hedwig, a woman in gray, sits there", ["Hedwig"]), ("The ferrywoman, a tall dwarf, waits", ["The ferrywoman"]), ("a chandler, five bidders and an auctioneer", ["five bidders", "an auctioneer"]), ("Three pale students hide behind a wall", ["Three pale students"])):
            self.assertEqual([words for words, _, about in self.heard(wish) if not about], folk, wish)

    def test_a_room_or_a_place_named_after_people_is_nobody(self):
        for wish in ("a guard room with a table", "a guard tower", "a troll hide", "a camp of refugees"):
            self.assertEqual(self.heard(wish), [], wish)

    def test_what_is_only_heard_is_nobody(self):
        with mock.patch.object(asked, "rows", lambda: [*ROWS, {"path": ["Animals", "Owl"], "resref": "owl", "tab": "Standard"}]):
            self.assertEqual([one.words for one in demands.heard("a yard. Dogs, an owl, and a bell that tolls.") if one.kind == "person"], [])


if __name__ == "__main__":
    unittest.main()
