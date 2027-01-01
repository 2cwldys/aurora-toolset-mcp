"""Tests of what is worth stealing, and of the figures that watch over it"""
import sys
import types
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import demands  # noqa: E402
import glb  # noqa: E402
import jobs  # noqa: E402
import maker  # noqa: E402
import recipes  # noqa: E402
import relics  # noqa: E402

OURS = [name for name, shape in recipes.SHAPES.items() if shape.build.__module__ == relics.__name__]


class Relics(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_each_is_found_by_the_words_of_a_wish(self):
        for words, shape in (("a sword", "sword"), ("an ancient blade", "sword"), ("a silver dagger", "dagger"), ("a crystal skull", "skull"), ("a golden mask", "mask"), ("a dragon's egg", "dragon egg"), ("a royal scepter", "scepter"),
                             ("a golden sceptre", "scepter"), ("a necklace", "amulet"), ("an old talisman", "amulet"), ("a knight's shield", "shield"), ("a suit of armor", "suit of armor"), ("two suits of black armor", "suit of armor"),
                             ("a suit of armour", "suit of armor"), ("a statue of a dragon", "dragon statue"), ("a stone dragon", "dragon statue"), ("a marble statue of a dragon with spread wings", "dragon statue"),
                             ("a statue of a knight", "knight statue"), ("a shield rack", "shelf"), ("a sword rack", "shelf")):
            with self.subTest(words):
                self.assertEqual(maker.understood(words).shape, shape)

    def test_each_stands_on_the_ground_as_large_as_it_says(self):
        self.assertEqual(len(OURS), 10)
        for name in OURS:
            with self.subTest(name):
                shape = recipes.SHAPES[name]
                low, top = glb.box(maker.made("a statue of a dragon" if name == "dragon statue" else name)[0])
                self.assertAlmostEqual(low[2], 0, delta=0.03)
                for n in range(3):
                    self.assertAlmostEqual(top[n] - low[n], shape.size[n], delta=0.2 * shape.size[n] + 0.05)

    def test_swords_on_a_wall_hang_there(self):
        """And do not stand on top of it, since a single sword has a shape"""
        for words, shape in (("old swords on the wall", "crossed swords"), ("two crossed swords on the wall", "crossed swords"), ("a pair of axes on a wall", "crossed axes"), ("a sword on a table", "table")):
            self.assertEqual(maker.first_of(words).shape, shape, words)

    def test_whoever_steals_it_leaves_an_empty_pedestal(self):
        """What lies alone on a pedestal is a piece of its own, which the game can let down into the stone: as far as it is high"""
        for words in ("a sword on a pedestal", "a golden crown on a pedestal", "a skull on a pedestal"):
            with self.subTest(words):
                parts, moves, *_ = maker.made(words)
                self.assertIn(maker.LOOSE, [part.name for part in parts])
                below = moves["switch"]["slide"][maker.LOOSE][2]
                low, top = glb.box([part for part in parts if part.name == maker.LOOSE])
                self.assertLess(below, low[2] - top[2])
        for words in ("a candle on a table", "two skulls on a pedestal", "a pedestal"):
            self.assertFalse((maker.made(words)[1] or {}).get("switch"), words)

    def test_a_treasury_has_a_mask_and_a_king_wears_one(self):
        """Crowns and masks are worn, so no list of things had them, and "a treasury with a golden mask" was left unheard"""
        for wish, some in (("A treasury with a golden mask and a silver crown.", ["a golden mask", "a silver crown"]), ("A gallery with two suits of armor and a dragon egg.", ["two suits of armor", "a dragon egg"]),
                           ("A king with a golden crown and a mask.", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "thing" and not one.about], some)

    def test_several_figures_go_along_the_walls(self):
        """By the blueprint's name, which is cut at "of": four statues stood in a heap in the middle of the temple"""
        for name, figure in (("Statue of a Knight", True), ("Knight Statue", True), ("Suit of Armor", True), ("Sword on a Pedestal", False), ("Table", False)):
            with unittest.mock.patch.object(jobs, "load_gff", lambda data: ({"LocName": name}, "UTP")):
                work = types.SimpleNamespace(tileset=lambda area: types.SimpleNamespace(interior=True), drv=types.SimpleNamespace(check=types.SimpleNamespace(files=lambda: {"x.utp": b"x"})))
                self.assertEqual(jobs.Jobs.is_called(work, "hall", "x", jobs.A_FIGURE), figure, name)

    def test_a_stone_dragon_is_no_dragon(self):
        one = next(one for one in demands.heard("A hall with a stone dragon and a chest.") if "dragon" in one.words)
        self.assertEqual((one.kind, one.how), ("thing", 'make_thing(what="a statue of a dragon, of stone", area="AREA")'))


if __name__ == "__main__":
    unittest.main()
