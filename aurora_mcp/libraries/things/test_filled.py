"""Tests of what is in a bucket, a bowl or a basket"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import filled  # noqa: E402
import glb  # noqa: E402
import maker  # noqa: E402
import whereto  # noqa: E402
import wished  # noqa: E402


class Filled(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_what_is_in_it_is_no_material(self):
        """A bucket of water was made of water, and the soup was a word that nobody used"""
        for words, shape, main, goods, title in (("a bucket of water", "bucket", "", "water", "Bucket of Water"), ("a wooden pail full of milk", "bucket", "wooden", "milk", None), ("a bowl of hot soup", "bowl", "", "soup", "Bowl of Hot Soup"),
                                                 ("a basket with apples", "basket", "", "apples", "Basket of Apples"), ("three baskets of apples and pears", "basket", "", "apples pears", None), ("a mug of beer", "goblet", "oak", "beer", None),
                                                 ("a tub of water", "bathtub", "", "water", None), ("a golden goblet filled with wine", "goblet", "gold", "wine", None)):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.shape, wish.main, wish.goods, wish.unused), (shape, main, goods, ""))
                if title:
                    self.assertEqual(maker.title_of(wish), title)
        for words in ("a basket of water", "a bowl with golden runes", "a pot with a lid", "a bucket"):
            self.assertIsNone(filled.said_in(words), words)

    def test_one_sees_it_from_above(self):
        """It lies within the rim, and what is heaped rises over it"""
        highest = lambda words, near: max(p[2] for part in maker.made(words)[0] for p in part.spots if abs(p[0]) < near and abs(p[1]) < near)
        self.assertAlmostEqual(highest("a bowl of soup", 0.05), 0.115, delta=0.03)
        self.assertLess(highest("a bowl", 0.05), 0.03)
        self.assertGreater(highest("a bowl of apples", 0.05), 0.16)
        for name in filled.FLUIDS:
            self.assertTrue(maker.made(f"a bowl of {'mud' if name == 'dirty' else name}")[0], name)
        for name in filled.PIECES:
            low, top = glb.box(maker.made(f"a basket of {name}")[0])
            self.assertLess(max(top[0] - low[0], top[1] - low[1]), 0.62, name)
            self.assertLess(sum(len(part.faces) for part in maker.made(f"a basket of {name}")[0]), 7000, name)

    def test_it_is_one_thing_in_a_wish(self):
        """The water was one of the ground, the soup was left over, and the apples lay beside their basket"""
        heard = lambda wish: [(one.words, one.many, one.about, one.how) for one in wished.in_vessels(wish)]
        call = lambda what: f'make_thing(what="{what}", area="AREA")'
        self.assertEqual(heard("A kitchen with a bucket of water."), [("a bucket of water", 1, "", call("a bucket of water"))])
        self.assertEqual([one[0] for one in heard("A kitchen with a bowl of soup and a basket with apples.")], ["a bowl of soup", "a basket with apples"])
        self.assertEqual(heard("Two baskets of apples stand there."), [("Two baskets of apples", 2, "", call("Two baskets of apples"))])
        for wish, where in (("A tavern with a bowl of soup on the table.", "on the table"), ("A bucket of water stands by the well.", "by the well"), ("A yard. Beside the well stands a bucket of water.", "Beside the well")):
            what = "A bucket of water" if wish.startswith("A bucket") else "a bucket of water" if "bucket" in wish else "a bowl of soup"
            how = call(f"{what} {where[0].lower()}{where[1:]}")
            self.assertEqual(heard(wish), [(what, 1, "", how), (where, 1, what, how)])

    def test_what_somebody_has_stays_theirs(self):
        for wish in ("A maid with a bucket of water scrubs the floor.", "A maid carries a bucket of water to the stable.", "A woman with a basket of apples stands at the well.", "The cook stirs a pot of stew.", "The guard drinks a mug of beer.",
                     "A woman sells baskets of apples."):
            self.assertEqual(wished.in_vessels(wish), [], wish)

    def test_it_can_stand_on_a_table(self):
        """"A bowl of soup on the table" was a new table with a bowl. A painting of a dog on a table still hangs on a wall"""
        place = lambda text: whereto.taken_out(text, {}, lambda area: ["Long Table"], "hall", on_top=True)
        text, found = place("a bowl of soup on the table")
        self.assertEqual((text, found.get("next_to")), ("a bowl of soup", "on table"))
        self.assertNotIn("next_to", place("a painting of a dog on the table")[1])


if __name__ == "__main__":
    unittest.main()
