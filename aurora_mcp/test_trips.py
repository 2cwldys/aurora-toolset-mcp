"""How often a wish goes the slow ways (trips.py): that it is counted right, and that docs/SPEED.md has every wish that is kept"""
import unittest
from collections import Counter

import find_game  # noqa: F401  must come before nwn.environ is used

import test_kept
import trips


class Counted(unittest.TestCase):
    def test_a_wish_is_counted_in_both_ways(self):
        calls = [("new_area", {"name": "Green", "tileset": "tmead", "width": 3, "height": 2}), ("place", {"area": "Green", "things": [{"kind": "placeable", "what": "Well", "x": 15, "y": 10}]})]
        usual, fast = (trips.played(test_kept.world(), calls, fast) for fast in (False, True))
        self.assertEqual([one.tool for one in usual], ["new_area", "place", "make_it"])
        self.assertEqual([one.refused for one in (*usual, *fast)], [""] * 5)
        self.assertEqual((trips.together(usual[:2])["opened"], usual[2].counts["opened"]), (0, 1))  # only shown first, and after the yes it comes in once
        self.assertEqual(trips.together(fast)["opened"], 1)

    def test_what_stood_in_the_place_of_a_function_is_gone_again(self):
        import hakbox
        import paper
        before = hakbox.write, paper.Module.open
        trips.played(test_kept.world(), [], True)
        self.assertEqual((hakbox.write, paper.Module.open), before)

    def test_what_changed_is_told(self):
        went = lambda **counts: [trips.Went("place", Counter(counts), 0, "")]
        found = {"inn/a": (went(hak=1), went(hak=2, table=9)), "inn/b": (went(), went())}
        page = {name: {way: "1 / 2" if way == "hak" and name == "inn/a" else "" for way, _ in trips.WAYS} for name in found}
        self.assertEqual(trips.others(found, page), [])  # tables that are read are no trip
        page["inn/a"]["hak"] = "1 / 1"
        self.assertEqual(trips.others(found, page), ["inn/a: haks written 1 / 2, the page has 1 / 1"])
        self.assertEqual(trips.others({"inn/c": found["inn/b"]}, page), ["inn/c isn't on the page yet"])


class ThePage(unittest.TestCase):
    def test_every_kept_wish_is_on_it(self):
        self.assertEqual(sorted(trips.on_page()), sorted(case.name for case in trips.cases()), "trips.py write makes docs/SPEED.md anew")


if __name__ == "__main__":
    unittest.main()
