"""Tests of what stories ask for: a chart of the stars, chestnuts, mittens, a pearl and a roast on a spit"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import glb  # noqa: E402
import maker  # noqa: E402
import shapebox  # noqa: E402


class Tales(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_each_is_found_by_the_words_of_a_wish(self):
        for words, shape in (("a star chart", "star chart"), ("a map of the stars", "star chart"), ("a sky map", "star chart"), ("roasted chestnuts", "roasted chestnuts"), ("a pan of roasted chestnuts", "roasted chestnuts"), ("a pan", "pan"),
                             ("a bag of chestnuts", "bag of chestnuts"), ("a bag", "sack"), ("a pair of red mittens", "mittens"), ("a pearl", "pearl"),
                             ("a boar on a spit", "roasting spit"), ("a roasting spit", "roasting spit"), ("a spit over a fire", "roasting spit"), ("a campfire", "campfire"), ("a pedestal", "pedestal"), 
                             ("a chestnut tree", "tree")):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.shape, wish.unused), (shape, ""))

    def test_they_have_the_size_of_the_real_ones(self):
        for words, tall in (("a star chart", 1.7), ("roasted chestnuts", 0.12), ("a bag of chestnuts", 0.3), ("mittens", 0.07), ("a pearl", 0.3), ("a pearl on a pedestal", 1.4), ("a roasting spit", 1.2)):
            low, top = glb.box(maker.made(words)[0])
            self.assertAlmostEqual(top[2] - low[2], tall, delta=0.15 * tall + 0.02, msg=words)
            self.assertAlmostEqual(low[2], 0, delta=0.03, msg=words)

    def test_the_sheet_of_the_chart_hangs_before_the_legs_of_its_stand(self):
        """They ran across it, for the stand leans back as the sheet does"""
        parts = maker.made("a star chart")[0]
        spots = [p for part in parts for p in part.spots]
        front = lambda low, high, left, right: min(p[1] for p in spots if low < p[2] < high and left < p[0] < right)
        self.assertLess(front(0.75, 1.65, -0.1, 0.1), min(front(1.6, 1.8, x - 0.06, x + 0.06) for x in (-0.36, 0.36)) + 0.02)

    def test_a_pearl_lies_on_its_pedestal(self):
        """A shape of its own was made for the two, and took the marble out of "a marble pedestal". What stands on something else is put there without one"""
        told = maker.made("a black pearl on a marble pedestal")[3]
        self.assertEqual(sorted(one[0].shape for one in told), ["pearl", "pedestal"])
        self.assertEqual({one[0].shape: one[0].main for one in told}, {"pearl": "black marble", "pedestal": "marble"})

    def test_the_trim_of_mittens_is_their_cuff_and_a_roast_is_no_barrel(self):
        """"Blue mittens with white trim" had thumbs with stripes, and the roast had the grain of wood"""
        used = []
        def noted(real):
            return lambda box, path, thick, look=None, **more: used.append(look or box.trim) or real(box, path, thick, look, **more)
        with mock.patch.object(shapebox.Builder, "rod", noted(shapebox.Builder.rod)):
            maker.made("blue mittens with white trim")
            self.assertEqual([look.patterns for look in used], [(), ()])  # the thumbs
            used.clear()
            maker.made("blue mittens with white stripes")
            self.assertEqual([look.patterns for look in used], [("stripes",), ("stripes",)])  # who wants them gets them
            used.clear()
            maker.made("a boar on a spit")
        self.assertFalse({look.stuff.kind for look in used} - {"wood", "metal", "polished"})  # posts, spit and legs: nothing is of leather

    def test_a_spit_has_a_fire_that_takes_the_color_somebody_says(self):
        self.assertEqual(maker.understood("a roasting spit with blue flames").light, "glowing blue light")
        self.assertTrue(any(part.material.shines for part in maker.made("a boar on a spit")[0]))


if __name__ == "__main__":
    unittest.main()
