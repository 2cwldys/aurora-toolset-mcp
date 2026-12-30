"""Tests of what stands in a drowned temple and by the water, of sizes in words, and of figures of stone. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import shelf

shelf.load()
import glb  # noqa: E402  the shelf knows where they stand
import maker  # noqa: E402


class Shapes(unittest.TestCase):
    def test_each_has_its_words(self):
        for words, shape in (("six cracked marble pillars", "cracked pillar"), ("an amphora", "amphora"), ("two amphorae", "amphora"), ("a pot", "pot"), ("fishing nets hung up to dry", "drying nets"), ("nets that hang to dry between two poles", "drying nets"),
                             ("skulls on poles", "skull pole"), ("a stake with a skull on top", "skull pole"), ("a black stone idol with the head of an octopus", "octopus idol"), ("a statue of a sea god with tentacles instead of a beard", "octopus idol"),
                             ("an idol", "idol"), ("a boardwalk over wet ground", "boardwalk"), ("a broken bridge", "broken bridge"), ("pink water lilies", "water lilies"), ("a golden crown", "crown"), ("a pillar", "pillar"), ("a post", "post")):
            wish = maker.understood(words)
            self.assertEqual((wish.shape, wish.unused), (shape, ""), words)

    def test_what_it_is_made_of_stays_and_lilies_bloom_in_their_color(self):
        self.assertEqual(maker.understood("a black stone idol with the head of an octopus").main, "black stone")
        lilies = maker.understood("pink water lilies")
        self.assertEqual((lilies.main, lilies.trim), ("", "pink porcelain"))
        self.assertEqual(maker.title_of(maker.understood("a black pearl")), "Black Pearl")

    def test_they_stand_on_the_ground_and_are_as_large_as_they_say(self):
        for name, over, under in (("cracked pillar", 3.3, 0.1), ("amphora", 1.15, 0.05), ("drying nets", 2.2, 0.3), ("skull pole", 2.4, 0.3), ("octopus idol", 2.4, 0.05), ("boardwalk", 0.5, 0.3), ("broken bridge", 1.6, 0.3), ("water lilies", 0.25, 0.05), ("crown", 0.2, 0.02)):
            low, high = glb.box(maker.made(f"a {name}")[0])
            self.assertTrue(-under <= low[2] <= 0.08 and high[2] <= over, (name, low, high))

    def test_a_boardwalk_is_as_long_as_it_shall_be(self):
        low, high = glb.box(maker.made("a boardwalk 8 m long")[0])
        self.assertTrue(7.8 < high[0] - low[0] < 8.3 and high[1] - low[1] < 2.2, (low, high))


class Sizes(unittest.TestCase):
    def test_a_size_in_words(self):
        for words, axis, meters in (("a statue 4 m high", 2, 4), ("a fountain three meters wide", 0, 3), ("a two-meter high cage", 2, 2), ("a red ball two and a half meters wide", 0, 2.5), ("a statue of a king twice as tall as a man", 2, 3.6),
                                    ("a stone as tall as a man", 2, 1.8), ("a pillar three times as high as a man", 2, 5.4), ("a waist-high wall", 2, 1.0), ("a marble statue ten feet tall", 2, 3.05)):
            self.assertAlmostEqual(maker.understood(words).size[axis], meters, 1, words)

    def test_a_statue_of_nobody_needs_a_size(self):
        """Without one the game has enough of them"""
        self.assertEqual([maker.understood(words).shape for words in ("a statue 4 m high", "a statue of a god, 3.6 m high", "two statues of a goddess 4 m high")], ["king statue", "king statue", "woman statue"])
        for words in ("a statue", "a statue of a god", "a statue of a dragon 4 m high"):
            with self.assertRaises(ValueError, msg=words):
                maker.understood(words)


if __name__ == "__main__":
    unittest.main()
