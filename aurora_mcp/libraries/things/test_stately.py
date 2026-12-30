"""Tests of the best piece of a hall, a temple, a workshop and a market"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import demands  # noqa: E402
import furniture  # noqa: E402
import glb  # noqa: E402
import maker  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
from module_check import variables_of  # noqa: E402


class Stately(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_a_shade_stands_on_its_posts(self):
        """It was one of its posts, and an awning was of straw"""
        for words, shape, main in (("a palm-roofed shade on four posts", "sunshade", ""), ("a palm roof on four posts", "sunshade", ""), ("a sunshade", "sunshade", ""), ("an awning on two wooden poles", "sunshade", "linen"), ("a blue awning", "sunshade", "blue linen"),
                                   ("a red cloth canopy", "sunshade", "red linen"), ("a canvas awning", "sunshade", "canvas"), ("a canopy bed", "bed", ""), ("a market stall with a red awning", "market stall", ""), ("a post", "post", "")):
            wish = maker.understood(words)
            self.assertEqual((wish.shape, wish.main), (shape, main), words)
        striped = maker.understood("a red and white striped awning")
        self.assertEqual((striped.shape, striped.main, striped.trim or striped.other, striped.patterns), ("sunshade", "red linen", "white linen", ("stripes",)))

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
        for words, wide, deep, high in (("a piano", 1.5, 1.3, 1.3), ("a grand piano", 1.5, 2.8, 1.5), ("an organ", 3.3, 1.9, 4.4), ("an idol", 0.9, 0.9, 1.7), ("a grindstone", 0.85, 1.2, 1.05), ("a market cross", 3.0, 3.0, 4.6)):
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
        spots = [p for part in maker.made(words)[0] for face in part.faces for p in [part.spots[n] for n in face] if part.normals[face[0]][2] > 0.99 and p[2] > 0.55]  # above the bench
        front = min(p[1] for p in spots)
        return max(p[2] for p in spots if p[1] < front + 0.06 and abs(p[0]) < 0.2)

    def test_the_bench_stands_before_the_keys(self):
        """Not under them: whoever sits there has room for the knees"""
        for words in ("a piano", "a grand piano", "an organ", "an organ 6 m high"):
            with self.subTest(words):
                parts = maker.made(words)[0]
                seat = [p for part in parts for p in part.spots if 0.44 < p[2] < 0.48 and abs(p[0]) < 0.6 and p[1] < glb.box(parts)[0][1] + 0.4]
                keys = [p for part in parts for p in part.spots if 0.6 < p[2] < 1.2 and abs(p[0]) < 0.2]
                self.assertTrue(seat)
                self.assertGreater(min(p[1] for p in keys) - max(p[1] for p in seat), 0.12)

    def test_what_has_its_back_to_a_wall(self):
        for words in ("Organ", "Tavern Piano", "a spinet", "Dark Oak Bookcase", "Grandfather Clock"):
            self.assertTrue(furniture.AT_WALL.search(words), words)
        for words in ("Grand Piano", "a concert piano", "Mantel Clock", "Harpsichord", "Table", "Statue"):
            self.assertFalse(furniture.AT_WALL.search(words), words)

    def test_an_organ_stands_at_the_wall_and_who_plays_it_sits_at_the_keys(self):
        """It stood in the middle of the hall with its back to nobody, and the bard beside it"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="an empty hall")
            for words in ("an organ", "Old Bess: a tavern piano", "a grand piano"):
                module.call("make_thing", what=words, area="Keep")
            for words in ("Tom: a man plays the organ", "Ann: a woman plays the grand piano"):
                self.assertNotIn("lute", str(module.call("make_person", who=words, area="Keep")[0]))
            area = demands.opened(module.files()["keep.git"])
            stands = {str(one["TemplateResRef"]): (*demands.spot(one)[:2], math.degrees(float(one["Bearing"]))) for one in area["Placeable List"] if str(one["TemplateResRef"]) != "plc_invisobj"}
            ground = aurora_mcp.jobs().ground("keep")
            for name in ("organ", "old_bess"):
                x, y, turn = stands[name]
                back = -math.sin(math.radians(turn)), math.cos(math.radians(turn))
                self.assertFalse(ground.stands(x + 1.6 * back[0], y + 1.6 * back[1]), name)
                self.assertTrue(ground.stands(x - 2.2 * back[0], y - 2.2 * back[1]), name)  # and one can come to its keys
            seats = [(*demands.spot(one)[:2], math.degrees(float(one["Bearing"]))) for one in area["Placeable List"] if str(one["TemplateResRef"]) == "plc_invisobj"]
            for (x, y, turn), name in zip(seats, ("organ", "grand_piano"), strict=True):
                its_x, its_y, its_turn = stands[name]
                self.assertTrue(0.5 < math.dist((x, y), (its_x, its_y)) < 1.4, name)
                self.assertAlmostEqual((turn - its_turn) % 360, 180, delta=1)  # they look at one another
            self.assertEqual([variables_of(one)["AU_DO"] for one in area["Creature List"]], ["sit", "sit"])

    def test_the_eyes_of_an_idol_have_the_color_somebody_says(self):
        wish = maker.understood("a golden idol with glowing green eyes")
        self.assertEqual((wish.main, wish.light, wish.unused), ("gold", "glowing green light", ""))
        self.assertTrue(any(part.material.shines for part in maker.made("an idol")[0]))


if __name__ == "__main__":
    unittest.main()
