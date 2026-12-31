"""Tests of what furniture is made of. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used

import furniture
import madeof


class MadeOf(unittest.TestCase):
    def test_the_table_only_names_what_furnish_has(self):
        self.assertEqual([code for codes in madeof.OF.values() for code in codes if code not in furniture.ROLE_OF], [])
        self.assertEqual(sorted(madeof.NO_SHAPE - furniture.ROLES.keys()), [])

    def test_what_the_words_say(self):
        for words, said in (("a stone bench", {"bench": "stone"}), ("an old round table of dark oak", {"round table": "wood"}), ("a table made of white marble", {"table": "stone"}), ("a chair, which is made of iron", {"chair": "iron"}),
                            ("a golden throne and two wooden benches", {"throne": "gold", "bench": "wood"}), ("a chest of gold", {}), ("a chest of solid gold", {"chest": "gold"}), ("a crate of iron", {}), ("a bench", {}),
                            ("a throne room with a wooden throne", {"throne": "wood"}), ("a bench beside the stone wall", {}), ("a stone wall, a bench", {}), ("a stone floor with a bench", {}), ("a stone bench and a wooden bench", {}), ("an ironclad chest", {})):
            self.assertEqual(madeof.named(words), said, words)

    def test_the_games_own_ones_of_it(self):
        self.assertEqual([madeof.pieces("throne", what, "royal") for what in ("wood", "stone", "gold", "ice")], [("x0_thronewood",), ("plc_thronegood",), ("plc_thronegood",), ()])
        self.assertEqual(madeof.pieces("throne", "stone", "dark"), ("plc_throneevil",))  # those of the style come first
        self.assertIsNone(madeof.pieces("cup", "silver"))  # nobody looked at it, so nobody says that it is wrong
        self.assertIsNone(madeof.pieces("throne", ""))
        self.assertEqual([madeof.is_other(*one) for one in (("plc_chest1", "iron"), ("plc_chest1", "wood"), ("PLC_CHEST1", "iron"), ("my_chest", "iron"), ("plc_chest1", ""), ("x0_bookcase2", "stone"))], ["wood", "", "wood", "", "", ""])

    def test_what_only_make_thing_has_is_left_over(self):
        for words, left in (("an iron chest", ["an iron chest"]), ("a bench and two chests made of iron", ["two chests made of iron"]), ("a stone bench", []), ("a throne room with a throne of ice", ["a throne of ice"]),
                            ("a bronze statue", []), ("a silver cup", [])):  # make_thing has no shape for a statue of nobody
            self.assertEqual([what for _, what in madeof.left_over(words)], left, words)
        self.assertEqual(madeof.not_so("a bronze statue", ["plc_statue1"]), ["LOOK: the statue is of stone, not of bronze: the game has none, and make_thing has no shape for it"])
        self.assertEqual(madeof.not_so("a marble statue", ["plc_statue1"]), [])


if __name__ == "__main__":
    unittest.main()
