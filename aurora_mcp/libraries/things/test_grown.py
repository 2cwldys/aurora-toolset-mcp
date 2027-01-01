"""Tests of what grows: trees and hedges from a sentence"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import demands  # noqa: E402
import gamepictures  # noqa: E402
import glb  # noqa: E402
import greens  # noqa: E402
import maker  # noqa: E402
import paintbox  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
from PIL import Image  # noqa: E402
from test_guests import hall  # noqa: E402


class Grown(base.WithToolset):
    def test_words_become_trees_of_their_kind(self):
        for words, shape in (("an old oak tree", "tree"), ("an oak", "tree"), ("a birch, 6 m tall", "birch tree"), ("a weeping willow", "willow tree"), ("an apple tree", "apple tree"), ("two pines", "fir tree"),
                             ("a christmas tree", "fir tree"), ("a tree in autumn", "autumn tree"), ("a cherry tree in bloom", "blossom tree"), ("a dead oak", "bare tree"), ("a birch without leaves", "bare tree"),
                             ("a low hedge 6 m long", "hedge")):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.shape, wish.unused), (shape, ""))
        self.assertEqual(maker.understood("a fir tree 12 m high").size[2], 12)

    def test_what_is_made_of_a_tree_or_stands_under_one_is_no_tree(self):
        for words, shape in (("an oak chest", "chest"), ("a pine table", "table"), ("a birch bench", "bench"), ("a wooden bench under a tree", "bench"), ("a stone table in the shade of an old willow", "table"),
                             ("a well beside a pine tree", "well"), ("a swing under the big tree", "swing"), ("a tree stump", "tree stump"), ("a barrel of apples", "barrel"), ("a willow basket", "basket")):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual(wish.shape, shape)
                self.assertNotIn("tree", wish.unused)
        self.assertEqual(maker.understood("a wooden bench under an oak").trim, "")
        for words in ("a tree house", "a coat tree", "a family tree", "a hedge maze", "a hedge witch"):
            with self.subTest(words), self.assertRaises(ValueError):
                maker.understood(words)

    def test_words_become_plants_of_their_kind(self):
        self.enterContext(mock.patch.object(paintbox, "opened", return_value=Image.new("RGBA", (8, 8), (120, 110, 90, 255))))  # GitHub has none of the game's
        for words, shape in (("a palm tree", "palm tree"), ("two palms", "palm tree"), ("a date palm 6 m high", "palm tree"), ("a cactus", "cactus"), ("cacti", "cactus"), ("a rose bush with red flowers", "bush"), ("berry bushes", "bush"),
                             ("a fern", "fern"), ("reeds", "reeds"), ("cattails", "reeds"), ("tall dry grass", "tall grass"), ("grass tufts", "tall grass"), ("ripe wheat", "wheat"), ("blue flowers", "flowers"), ("a flower bed", "flowers"), ("bamboo", "bamboo"),
                             ("a reed basket", "basket"), ("a hedge with white flowers", "hedge"), ("a rose arch", "flower arch"), ("a bamboo chair", "chair")):
            with self.subTest(words):
                self.assertEqual(maker.understood(words).shape, shape)

    def test_plants_stand_on_the_ground_and_are_not_heavy(self):
        """What grows low has the size that is asked for, and nobody bumps into it"""
        self.enterContext(paper.opened(test_smallgame.world()))
        for words in ("a palm tree", "a cactus", "a bush", "a fern", "reeds", "tall grass", "wheat", "flowers", "bamboo"):
            with self.subTest(words):
                parts, wish = maker.made(words)[0], maker.understood(words)
                low, high = glb.box(parts)
                self.assertAlmostEqual(low[2], 0.0, delta=0.16)
                self.assertLess(sum(len(part.faces) for part in parts), 6000)
                for a, b, size in zip(low, high, wish.size):
                    self.assertLess(b - a, 1.25 * size)
                self.assertEqual(maker.recipes.SHAPES[wish.shape].solid, words in ("a palm tree", "a cactus", "a bush", "bamboo"))

    def test_flowers_come_in_their_own_color(self):
        self.assertEqual(len({greens.in_color(words) for words in ("red silk", "blue silk", "white silk", "yellow wax", "pink silk")}), 5)
        self.assertEqual(greens.in_color(""), greens.in_color("bright red silk"))

    def test_flowers_in_a_vase_are_no_flower_bed(self):
        heard = lambda wish: [one.words for one in demands.heard(wish) if one.kind == "thing" and not one.about]
        self.assertNotIn("flowers", heard("a vase with flowers"))
        self.assertIn("a rose bush", heard("a garden with a rose bush and a well"))
        self.assertIn("a cactus", heard("a cactus beside the well"))
        self.assertIn("tall grass", heard("tall grass behind the inn"))

    def test_a_hedge_around_a_place_leaves_a_way_in(self):
        """One came in nowhere, or it was a single hedge beside the garden"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="an empty hall")
            told = str(module.call("make_thing", what="a hedge around the hall", area="Keep")[0])
            self.assertRegex(told, r"It goes all around the hall, \d+ pieces\. One comes in through a gap of 2 m on the \w+ side, at \(")
            pieces = [spot for spot in map(demands.spot, demands.opened(module.files()["keep.git"])["Placeable List"])]
            self.assertGreater(len(pieces), 8)
            module.call("make_thing", what="a hedge around the hall", area="Keep")
            self.assertEqual(len(demands.opened(module.files()["keep.git"])["Placeable List"]), len(pieces))  # the same call again makes no second one
            module.call("new_area", name="Yard", tileset="Keep", width=8, height=8, rooms="an empty hall")
            for around in ("the first well", "the second well"):  # and around another place it is another hedge, although the area has some of it
                module.call("make_thing", what=f"{around[4:]} of stone", name=around[4:].title(), area="Yard", x=14 if "first" in around else 37, y=60)
            many = []
            for around in ("first well", "second well", "second well"):
                module.call("make_thing", what=f"a hedge around the {around}", area="Yard")
                many.append(len(demands.opened(module.files()["yard.git"])["Placeable List"]))
            self.assertTrue(10 <= many[0] < many[1] == many[2], many)

    def test_a_color_is_that_of_the_leaves(self):
        self.enterContext(paper.opened(test_smallgame.world()))  # with bark and leaves that are made up: GitHub has none of the game's
        self.enterContext(mock.patch.object(gamepictures, "swatches", dict))  # nor what else is red there

        def colors(words):
            parts = maker.made(words)[0]
            return [[round(v) for v in base_color(part)] for part in parts if "_leaf" in part.material.name], [base_color(part) for part in parts if "_leaf" not in part.material.name][0]
        (green,), wood = colors("a tree")
        (red,), same = colors("a tree with red leaves")
        self.assertGreater(green[1], green[0])
        self.assertGreater(red[0], 2 * red[1])
        self.assertLess(max(abs(a - b) for a, b in zip(wood, same)), 3)  # its trunk was red
        hedge = colors("a hedge with white flowers")[0]
        self.assertEqual(len(hedge), 2)  # it stays green, and white is only what blooms
        self.assertEqual(sorted(one[1] > one[0] + 5 for one in hedge), [False, True], hedge)
        self.assertEqual(maker.understood("a crystal tree").main, "crystal")

    def test_leaves_are_seen_from_both_sides_and_have_gaps(self):
        self.enterContext(paper.opened(test_smallgame.world()))
        for words in ("a tree", "a birch", "a willow", "a fir tree", "a blossom tree"):
            parts = maker.made(words)[0]
            leaves = [part for part in parts if "_leaf" in part.material.name]
            self.assertTrue(leaves, words)
            self.assertLess(sum(len(part.faces) for part in parts), 6000, words)
            for part in leaves:
                self.assertEqual(part.material.image().getchannel("A").getextrema(), (0, 255), words)
                one, other = part.faces[0], part.faces[2]
                self.assertEqual({part.spots[n] for n in one} | {part.spots[n] for n in part.faces[1]}, {part.spots[n] for n in other} | {part.spots[n] for n in part.faces[3]})

    def test_only_the_trunk_is_in_the_way_and_a_hedge_is(self):
        """A fir closed a ring of 5 m, and an apple tree a spot below each apple that hangs low"""
        with paper.opened(test_smallgame.world()) as module:
            hall(module)
            for words, wide in (("a fir tree", 1.0), ("a willow", 2.2), ("an apple tree", 1.3), ("a tree 4 m high", 1.3), ("a dead tree 3 m high", 1.0)):
                sides = self.blocked(module, words)
                self.assertLess(max(sides), wide, words)
                self.assertGreater(min(sides), 0.2, words)
            sides = self.blocked(module, "a hedge 4 m long")
            self.assertGreater(max(sides), 3.7)
            self.assertGreater(min(sides), 0.5)

    def blocked(self, module, words):
        """How wide and how deep the ground is that nobody walks on"""
        said = str(module.call("make_thing", what=words)[0])
        self.assertNotIn("separate parts", said)
        ground = module.haks()["my_things"][re.search(r"blueprint (\w+)", said)[1] + ".pwk"].decode("ascii")
        spots = [tuple(map(float, row)) for row in re.findall(r"^    (-?[\d.]+) (-?[\d.]+) 0\.0$", ground, re.M)]
        return [max(side) - min(side) for side in zip(*spots)]


def base_color(part):
    """The mean of what can be seen of its picture"""
    from PIL import ImageStat
    picture = part.material.image()
    return ImageStat.Stat(picture.convert("RGB"), picture.getchannel("A").point(lambda v: 255 if v > 128 else 0)).mean


if __name__ == "__main__":
    unittest.main()
