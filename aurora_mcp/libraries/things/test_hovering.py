"""Tests of books and candles that float in the air: the shapes, how they move, and what a wish says of them. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import demands
import shelf

shelf.load()
import glb  # noqa: E402  the shelf knows where they stand
import hovering  # noqa: E402
import maker  # noqa: E402
import test_drowned as scenes  # noqa: E402
from demands import MISSING, THERE  # noqa: E402


class Hovering(unittest.TestCase):
    def setUp(self):
        wood = Image.effect_noise((64, 64), 40).convert("RGBA")
        self.enterContext(mock.patch.object(maker.shapebox.gamepictures, "opened", lambda name, haks=(): wood))  # the pictures of the game are made up

    def test_a_whole_group_of_them_hangs_in_the_air(self):
        for words, many in (("floating books", 5), ("books that float in the air", 5), ("floating candles", 7), ("hovering old tomes", 5)):
            self.assertIn(maker.understood(words).shape, hovering.WORDS, words)
            parts, moves, *_ = maker.made(words)
            low, high = glb.box(parts)
            self.assertTrue(0.6 < low[2] and high[2] < 2.7, (words, low, high))
            self.assertEqual(len(moves["idle"]["slide"]), many, words)
        for words in ("a book", "a candle"):
            self.assertNotIn(maker.understood(words).shape, hovering.WORDS, words)

    def test_they_come_back_to_where_they_began(self):
        """The game begins again at once: whatever is elsewhere at the end jumps"""
        spec = hovering.swaying(7, 0.05)(1, 1, 1)["idle"]
        for rows in (*spec["slide"].values(), *spec["parts"].values()):
            self.assertEqual((rows[0][0], rows[-1][0]), (0, spec["seconds"]))
            for first, last in zip(rows[0][1:], rows[-1][1:]):
                self.assertAlmostEqual(first, last, 3)
            self.assertTrue(all(abs(z) <= 0.11 for *_, z in spec["slide"]["loose_1"]))

    def test_a_wish_speaks_of_them(self):
        for wish, words, how in (("A tower. Books float above the desk, and a cook sings", "Books float above the desk", 'what="floating books on the desk"'), ("A hall with floating candles", "floating candles", 'what="floating candles"'),
                                 ("Old tomes drift around the room", "Old tomes drift around the room", "floating books next to the room")):
            one, = hovering.hears(wish)
            self.assertEqual(one.words, words)
            self.assertIn(how, one.how)
        for wish in ("Books lie on the desk", "A candle burns on the table", "A boat floats on the lake", "She reads books"):
            self.assertEqual(hovering.hears(wish), [], wish)

    def test_fireflies_are_never_still(self):
        """They flew nowhere: no library knew the word"""
        for words in ("fireflies", "a swarm of fireflies", "glowworms"):
            self.assertEqual(maker.understood(words).shape, hovering.ALWAYS, words)
        slide = maker.made("fireflies")[1]["idle"]["slide"]
        self.assertEqual(len(slide), len(hovering.FAR))
        for rows in slide.values():
            self.assertEqual(rows[0][1:], rows[-1][1:])
            self.assertGreater(max(abs(x) + abs(y) for _, x, y, _ in rows), 0.1)
        one, = hovering.hears("A lake in a forest. Fireflies dance over the lake, and two wolves wait")
        self.assertEqual((one.words, "over the lake" in one.how or "the lake" in one.how), ("Fireflies dance over the lake", True))

    def test_books_on_a_shelf_do_not_float(self):
        """The check for furniture counted those, and nobody made any that float"""
        one, = hovering.hears("Books float above the desk")
        area = scenes.standing("a book")
        self.assertEqual(hovering.checks(one, area, ["mine"])[::2], (MISSING, True))
        self.assertEqual(hovering.checks(one, scenes.standing("floating books"), ["mine"])[0], THERE)
        self.assertIsNone(hovering.checks(one._replace(words="a desk"), area, ["mine"]))


if __name__ == "__main__":
    unittest.main()
