"""Tests of standing stones, carts of ore with their rails, and weapons that hang on a wall: the shapes and what a wish says of them. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import demands
import furniture
import shelf

shelf.load()
import glb  # noqa: E402  the shelf knows where they stand
import maker  # noqa: E402
import mined  # noqa: E402
import test_drowned as scenes  # noqa: E402
from demands import MISSING, THERE  # noqa: E402


class Mined(unittest.TestCase):
    def setUp(self):
        picture = Image.new("RGB", (64, 64), (120, 110, 100))
        self.enterContext(mock.patch.object(maker.shapebox.gamepictures, "opened", lambda name, haks=(): picture))  # their sizes need none of the game's pictures

    def test_each_way_to_say_it_has_its_shape(self):
        for words, shape in (("a standing stone", "standing stone"), ("an old mossy menhir", "standing stone"), ("a mine cart", "mine cart"), ("a cart full of ore", "ore cart"), ("an old wagon loaded with coal", "ore cart"),
                             ("a cart full of ore on rails", "railed ore cart"), ("crossed swords", "crossed swords"), ("old swords on the wall", "crossed swords"), ("battle axes that hang on the wall", "crossed axes"),
                             ("rails", "rails")):
            self.assertEqual(maker.understood(words).shape, shape, words)
        for words in ("a cart", "a hay cart", "an obelisk"):
            self.assertNotIn(maker.understood(words).shape, ("ore cart", "mine cart", "crossed swords", "crossed axes", "standing stone"), words)

    def test_they_are_as_large_as_people_know_them(self):
        for words, tall, wide in (("a standing stone", (2.5, 3.1), 1.7), ("a mine cart", (0.9, 1.2), 1.3), ("a cart full of ore", (1.2, 1.5), 1.3), ("rails", (0.08, 0.3), 1.4), ("crossed swords", (2.0, 2.5), 1.4)):
            low, high = glb.box(maker.made(words)[0])
            self.assertTrue(tall[0] < high[2] < tall[1] and high[0] - low[0] < wide, (words, low, high))

    def test_weapons_hang_as_high_as_eyes_look(self):
        low, _ = glb.box(maker.made("crossed axes")[0])
        self.assertGreater(low[2], 1.2)
        self.assertTrue(furniture.AT_WALL.search("crossed axes") and furniture.AT_WALL.search("crossed swords"))

    def test_a_wish_speaks_of_them(self):
        one, = mined.hears("In a druid's grove three standing stones glow softly.")
        self.assertEqual((one.words, one.many), ("three standing stones glow softly", 3))
        self.assertIn("3 standing stones with glowing runes", one.how)
        self.assertIn("with glowing blue runes", mined.hears("A menhir glows blue")[0].how)
        self.assertEqual(mined.hears("Standing stones and a fire that glows"), [])
        one, = mined.on_rails("Rails lead into the dark, and a cart full of ore stands on them")
        self.assertEqual(one.words, "a cart full of ore stands on them")
        self.assertEqual(len(mined.on_rails("A mine cart stands on the rails")), 1)
        self.assertEqual(mined.on_rails("Two planks, and a cart full of ore stands on them"), [])

    def test_as_many_stand_there(self):
        one, = mined.hears("Two standing stones glow")
        self.assertEqual(mined.checks(one, scenes.standing("a standing stone"), ["mine"])[::2], (MISSING, True))
        self.assertEqual(mined.checks(one._replace(many=1), scenes.standing("a standing stone"), ["mine"])[0], THERE)
        self.assertIsNone(mined.checks(one._replace(words="a desk"), scenes.standing("a book"), ["mine"]))


if __name__ == "__main__":
    unittest.main()
