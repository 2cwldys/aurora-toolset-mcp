"""Tests of the statues on a pedestal"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import glb  # noqa: E402
import maker  # noqa: E402
import statues  # noqa: E402

ALL = ("a statue of a knight", "a statue of a king", "a statue of a queen", "a statue of a woman", "a statue of a woman with a jug", "a statue of an angel", "a statue of a lion")


class Statues(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_whom_they_show(self):
        for words, shape, title in (("a statue of a knight", "knight statue", "Statue Of A Knight"), ("a statue of the old king Harald", "king statue", "Statue Of The Old King Harald"), ("a queen statue", "queen statue", "Queen Statue"),
                                    ("a sculpture of a sleeping maiden", "woman statue", None), ("a statue of a woman with a jug", "jug bearer", None), ("a statue of a girl carrying a water jug", "jug bearer", None),
                                    ("a stone angel", "angel statue", "Stone Angel"), ("two marble lions", "lion statue", None), ("a monument to the fallen soldiers", "knight statue", None)):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.shape, wish.unused.replace("sleeping", "")), (shape, ""))
                if title:
                    self.assertEqual(maker.title_of(wish), title)

    def test_what_they_are_of(self):
        for words, main, trim in (("a bronze statue of an angel", "bronze", ""), ("a statue of a knight with gold trim", "", "gold"), ("a statue of a king of white marble", "white marble", ""), ("a bronze lion", "bronze", ""), ("a stone lion", "", "")):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.main, wish.trim, wish.unused), (main, trim, ""))

    def test_what_they_have_anyway_is_no_word_too_many(self):
        for words in ("a statue of a knight with a sword and a closed helmet", "a statue of a king with a crown", "a statue of an angel with wings"):
            with self.subTest(words):
                self.assertEqual(maker.understood(words).unused, "")
        self.assertEqual(maker.understood("a statue of a knight with a banjo").unused, "banjo")

    def test_what_they_do_there_is_no_word_for_them(self):
        """"A statue of an angel stands behind the throne" was a marble stand"""
        for words, shape, title in (("a marble statue of an angel stands behind the throne", "angel statue", "Marble Statue Of An Angel"), ("two statues of old kings that stand at the wall", "king statue", "Old King Statue")):
            wish = maker.understood(words)
            self.assertEqual((wish.shape, maker.title_of(wish)), (shape, title))
        self.assertEqual(maker.understood("a marble stand").shape, "pedestal")

    def test_nobody_else_is_one(self):
        """A living one is made by others, and one that no shape shows is sculpted"""
        for words in ("a knight", "a lion", "a king", "a statue of a dragon", "a statue of a wizard", "a statue of a knight's horse", "a statue of the king's dog", "a bust of a king"):
            with self.subTest(words), self.assertRaises(ValueError):
                maker.understood(words)

    def test_they_stand_on_the_ground_as_large_as_asked(self):
        for words in ALL:
            with self.subTest(words):
                wish, parts = maker.understood(words), maker.made(words)[0]
                low, top = glb.box(parts)
                for one, wanted, much in zip((b - a for a, b in zip(low, top)), wish.size, (0.15, 0.15, 0.06)):
                    self.assertAlmostEqual(one, wanted, delta=much * wanted)
                self.assertAlmostEqual(low[2], 0, delta=0.01)
                self.assertLess(sum(len(part.faces) for part in parts), 9000)
        low, top = glb.box(maker.made("a statue of a knight 4 m high")[0])
        self.assertAlmostEqual(top[2] - low[2], 4, delta=0.2)

    def test_the_face_looks_ahead(self):
        """The tip of the nose is the foremost of the head, and in its middle"""
        spots = [p for part in maker.made("a statue of a woman")[0] for p in part.spots if p[2] > 2.3]
        self.assertAlmostEqual(min(spots, key=lambda p: p[1])[0], 0, delta=0.03)

    def test_a_line_through_a_table_is_soft(self):
        rows = [(0, 0.0), (1, 1.0), (2, 0.0)]
        self.assertEqual([statues.between(rows, z)[0] for z in (-1, 0, 1, 2, 3)], [0.0, 0.0, 1.0, 0.0, 0.0])
        self.assertGreater(statues.between(rows, 0.9)[0], 0.9)


if __name__ == "__main__":
    unittest.main()
