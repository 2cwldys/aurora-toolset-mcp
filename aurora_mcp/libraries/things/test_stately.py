"""Tests of the best piece of a hall, a temple, a workshop and a market"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import glb  # noqa: E402
import maker  # noqa: E402


class Stately(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_words_become_them_and_nobody_who_plays_them(self):
        for words, shape in (("an old tavern piano", "piano"), ("a spinet", "piano"), ("a white grand piano", "grand piano"), ("a harpsichord", "grand piano"), ("an organ", "organ"), ("a church organ 6 m high", "organ"),
                             ("a golden idol", "idol"), ("a stone god", "idol"), ("a grindstone", "grindstone"), ("a whetstone", "grindstone"), ("a market cross", "market cross"), ("a stone cross on steps", "market cross"),
                             ("a stone cross", "grave cross"), ("a market", "market stall"), ("stone steps", "stairs"), ("a piano stool", "stool")):
            with self.subTest(words):
                self.assertEqual(maker.understood(words).shape, shape)
        for words in ("an organ grinder", "a piano player"):
            with self.subTest(words), self.assertRaises(ValueError):
                maker.understood(words)
        self.assertEqual(maker.understood("an idol of a snake god").unused, "snake god")  # so that it is said, and sculpted

    def test_they_have_the_size_of_the_real_ones(self):
        """Whoever sits at the keys reaches them: about 70 cm above the ground"""
        for words, wide, deep, high in (("a piano", 1.5, 0.7, 1.3), ("a grand piano", 1.5, 2.2, 1.5), ("an organ", 3.3, 1.3, 4.4), ("an idol", 0.9, 0.9, 1.7), ("a grindstone", 0.85, 1.2, 1.05), ("a market cross", 3.0, 3.0, 4.6)):
            with self.subTest(words):
                parts = maker.made(words)[0]
                low, top = glb.box(parts)
                for one, wanted in zip((b - a for a, b in zip(low, top)), (wide, deep, high)):
                    self.assertAlmostEqual(one, wanted, delta=0.12 * wanted)
                self.assertAlmostEqual(low[2], 0, delta=0.02)
                self.assertLess(sum(len(part.faces) for part in parts), 5000)
        for words in ("a piano", "a grand piano", "an organ"):
            white = self.keys(words)
            self.assertTrue(0.6 < white < 0.95, (words, white))

    def keys(self, words):
        """How high the front of the keys is: the highest level spot that is nearest to who plays"""
        spots = [p for part in maker.made(words)[0] for face in part.faces for p in [part.spots[n] for n in face] if part.normals[face[0]][2] > 0.99 and p[2] > 0.3]
        front = min(p[1] for p in spots)
        return max(p[2] for p in spots if p[1] < front + 0.06 and abs(p[0]) < 0.2)

    def test_the_eyes_of_an_idol_have_the_color_somebody_says(self):
        wish = maker.understood("a golden idol with glowing green eyes")
        self.assertEqual((wish.main, wish.light, wish.unused), ("gold", "glowing green light", ""))
        self.assertTrue(any(part.material.shines for part in maker.made("an idol")[0]))


if __name__ == "__main__":
    unittest.main()
