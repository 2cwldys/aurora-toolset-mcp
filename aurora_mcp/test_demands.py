"""Tests of the list of what a wish asks for. With a made-up library, for the engine knows none of the words itself"""
import json
import unittest
from unittest import mock

import demands
from demands import EYES, Demand, heard

WISH = "Please make a lighthouse with two red lamps, and a keeper who sings. It should be scary"


def lamps(wish, so_far):
    return [Demand("two red lamps", "thing", 2), Demand("red", "looks", about="two red lamps")] if "lamps" in wish else []


class Demands(unittest.TestCase):
    def of(self, wish, *hears):
        with mock.patch.object(demands, "HEARS", hears):
            return heard(wish)

    def test_what_no_library_hears_stays_in_the_list(self):
        """Without any library everything the user said is still there, so that nothing gets lost in silence"""
        said = self.of(WISH)
        self.assertEqual([one.words for one in said], ["lighthouse with two red lamps", "keeper who sings", "scary"])
        self.assertEqual([(one.kind, one.state, bool(one.why)) for one in said], [("", demands.OPEN, True)] * 2 + [("", EYES, False)])  # no file can say what is scary

    def test_a_library_hears_what_it_knows(self):
        said = self.of(WISH, lamps)
        self.assertEqual([(one.words, one.kind, one.many) for one in said], [("lighthouse", "", 1), ("two red lamps", "thing", 2), ("red", "looks", 1), ("keeper who sings", "", 1), ("scary", "", 1)])
        for one in said:
            self.assertEqual(WISH[one.start:one.end], one.words)
        self.assertEqual(self.of("a hall", lamps)[0].words, "hall")

    def test_only_the_users_own_words_count(self):
        """And a library with a fault, or one that hears the same as another, changes nothing"""
        def broken(wish, so_far):
            raise KeyError("wick")
        made_up = lambda wish, so_far: [Demand("three candles", "thing"), Demand("", "thing"), Demand("lighthouse", "no such kind")]
        self.assertEqual(self.of(WISH, broken, lamps, made_up, lamps), self.of(WISH, lamps))

    def test_each_library_hears_what_was_heard_before(self):
        seen = []
        self.of(WISH, lamps, lambda wish, so_far: seen.append(so_far) or [])
        self.assertEqual([one.words for one in seen[0]], ["two red lamps", "red"])

    def test_the_same_words_twice(self):
        """A place that is given counts, otherwise it is the first one"""
        wish = "a lamp at the door and a lamp at the well"
        both = self.of(wish, lambda wish, so_far: [Demand("a lamp", "thing"), Demand("a lamp", "thing", start=wish.rindex("a lamp"))])
        self.assertEqual([one.start for one in both if one.kind], [0, wish.rindex("a lamp")])

    def test_the_order_of_making(self):
        some = [Demand("a talk", "talk", start=0), Demand("odd", start=3), Demand("a king", "person", start=9), Demand("a throne", "thing", start=20), Demand("a table", "thing", start=12)]
        self.assertEqual([one.words for one in demands.in_order(some)], ["a table", "a throne", "a king", "a talk", "odd"])

    def test_it_can_be_written_down(self):
        some = [one._replace(tried=("furnish",)) for one in self.of(WISH, lamps)]
        rows = json.loads(json.dumps(demands.plain(some)))
        self.assertEqual(demands.read([{**row, "of a newer version": 1} for row in rows]), some)

    def test_an_empty_wish_asks_for_nothing(self):
        self.assertEqual([self.of(wish) for wish in ("", "please make it", "...")], [[]] * 3)


if __name__ == "__main__":
    unittest.main()
