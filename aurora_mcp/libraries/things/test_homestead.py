"""Tests of what stands around a farm, a village square and a workshop"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import demands  # noqa: E402
import glb  # noqa: E402
import homestead  # noqa: E402
import maker  # noqa: E402
import recipes  # noqa: E402

OURS = [name for name, shape in recipes.SHAPES.items() if shape.build.__module__ == homestead.__name__]


class Homestead(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)

    def test_each_is_found_by_the_words_of_a_wish(self):
        for words, shape in (("a gallows", "gallows"), ("an old gibbet", "gallows"), ("a gallows tree", "bare tree"), ("the stocks", "pillory"), ("a wooden watchtower", "watchtower"), ("a lookout post", "watchtower"), ("a pigeon house", "dovecote"),
                             ("a henhouse", "chicken coop"), ("a chicken coop", "chicken coop"), ("a sheep pen", "pen"), ("a pen for goats", "pen"), ("a pig pen", "pigsty"), ("a pigsty", "pigsty"), ("an outhouse", "outhouse"),
                             ("a covered wagon", "covered wagon"), ("a wagon", "cart"), ("a cart covered with moss", "cart"), ("a wheelbarrow", "wheelbarrow"), ("a raft", "raft"), ("a hitching post", "hitching post"), ("a post", "post"),
                             ("laundry on a clothesline", "clothesline"), ("a washing line", "clothesline"), ("a sundial", "sundial"), ("a clock", "clock"), ("a weaver's loom", "loom"), ("a spinning wheel", "spinning wheel"), ("a wheel", "wheel"),
                             ("a butter churn", "butter churn"), ("bellows", "bellows"), ("a sealed letter", "sealed letter"), ("clean towels", "towels"), ("a stuffed crocodile", "stuffed crocodile"), ("a stuffed owl", "stuffed owl"),
                             ("a picket fence", "fence")):
            with self.subTest(words):
                self.assertEqual(maker.understood(words).shape, shape)

    def test_each_stands_on_the_ground_as_large_as_it_says(self):
        for name in OURS:
            with self.subTest(name):
                shape = recipes.SHAPES[name]
                low, top = glb.box(maker.made(name)[0])
                self.assertAlmostEqual(low[2], 0, delta=0.06)
                for n in range(3):
                    self.assertAlmostEqual(top[n] - low[n], shape.size[n], delta=0.2 * shape.size[n] + 0.05)

    def test_animals_get_into_a_pen_and_nobody_through_a_gallows(self):
        for words, solid in (("a sheep pen", False), ("a pigsty", False), ("a clothesline", False), ("a gallows", True), ("a watchtower", True), ("a covered wagon", True)):
            self.assertEqual(recipes.SHAPES[maker.understood(words).shape].solid, solid, words)

    def test_a_pen_has_its_gate_in_front_however_wide_it_is(self):
        """Posts stand on both sides of the gate, and none in the middle of it"""
        for words in ("a sheep pen", "a sheep pen 8 meters wide"):
            low, top = glb.box(maker.made(words)[0])
            spots = [p for part in maker.made(words)[0] for p in part.spots if p[1] < low[1] + 0.25 and p[2] > 0.93 * (top[2] - low[2])]
            self.assertTrue(spots)
            self.assertGreater(min(abs(p[0]) for p in spots), 0.5, words)

    def test_a_wish_hears_them(self):
        things = lambda wish: [(one.words, one.many) for one in demands.heard(wish) if one.kind == "thing" and not one.about]
        for wish, some in (("A village square with a gallows, a pillory and a sundial.", [("a gallows", 1), ("a pillory", 1), ("a sundial", 1)]),
                           ("A farm. A chicken coop, a pigsty and a dovecote stand there.", [("A chicken coop", 1), ("a pigsty", 1), ("a dovecote", 1)]),
                           ("A farm with a sheep pen. Six sheep stand in the pen.", [("a sheep pen", 1)]), ("A camp with three covered wagons.", [("three covered wagons", 3)]),
                           ("A yard. Two horses are tied to a hitching post.", [("a hitching post", 1)]), ("A garden. Laundry hangs on a clothesline.", [("Laundry hangs on a clothesline", 1)])):
            with self.subTest(wish):
                self.assertEqual(things(wish), some)
        self.assertEqual(things("A storm looms over the village."), [])  # this was two looms
        self.assertEqual([(one.words, one.many) for one in demands.heard("A farm with a sheep pen. Six sheep stand in the pen.") if one.kind == "person"], [("Six sheep", 6)])  # a pen is no sheep

    def test_a_plain_one_is_that_of_the_game_and_one_with_a_look_is_ours(self):
        """The game has a loom, a gallows and a raft: these need no hak. They are looked for first, and made only if they aren't there"""
        calls = lambda wish: next([line.split("(")[0] for line in one.how.split("\n")] for one in demands.heard(wish) if one.kind == "thing")
        for wish, tools in (("A room with a loom.", ["furnish", "make_thing"]), ("A yard with a wooden gallows.", ["furnish", "make_thing"]), ("A yard with a wheelbarrow with hay.", ["make_thing"]), ("A yard with a blue loom.", ["make_thing"]),
                            ("A yard with a covered wagon.", ["make_thing"])):
            with self.subTest(wish):
                self.assertEqual(calls(wish), tools)


if __name__ == "__main__":
    unittest.main()
