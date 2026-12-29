"""Places under the open sky: how they are called, and where everybody finds the middle of one"""
import math
import unittest
from types import SimpleNamespace

import openair


def meadow(wide=40, high=40):
    """Open ground of so many cells of a quarter of a meter, with the way to its edge"""
    floor = {(a, b): 0.0 for a in range(wide) for b in range(high)}
    away = {(a, b): min(a, b, wide - 1 - a, high - 1 - b) / 4 for a, b in floor}
    return SimpleNamespace(high=floor, away=away, doors=[(0, 5), (3, 3)], spot=lambda cell: ((cell[0] + 0.5) / 4, (cell[1] + 0.5) / 4))


class Names(unittest.TestCase):
    def test_a_place_is_called_by_its_noun(self):
        for said, name in (("a small traveler's camp with a fire", "traveler's camp"), ("Near end of the bridge", "bridge"), ("a ruined watchtower where a hermit lives", "ruined watchtower"), ("the old mill, by the river", "mill"), ("", "")):
            self.assertEqual(openair.name_of(said), name)

    def test_the_bridge_is_where_one_comes_to_it(self):
        """Its two ends are two places. "At the bridge" is the one that is told first, and "the camp" is found in "traveler's camp" """
        names = {2: "traveler's camp", 3: "bridge", 4: "bridge", 5: "ruined watchtower"}
        self.assertEqual([openair.called(words, names) for words in ("the bridge", "The camp", "a watchtower", "the tower", "the", "")], [3, 2, 5, 0, 0, 0])


class Ground(unittest.TestCase):
    def test_all_who_ask_get_the_same_middle(self):
        """Each tool looked for a corner of its own, and the arch of a wedding stood thirty meters from the bride"""
        room = meadow()
        self.assertLess(math.dist(openair.heart(room), (5, 5)), 0.5)
        room.away = dict.fromkeys(room.away, 0.0)  # something stands there by now
        self.assertLess(math.dist(openair.heart(room), (5, 5)), 0.5)

    def test_an_edge_of_the_grass_is_no_door(self):
        self.assertEqual(openair.opened(meadow(), [(3, 3.05)]).doors, [(3, 3)])

    def test_the_front_looks_to_the_goal(self):
        """Turn 0 looks to the south"""
        self.assertEqual([round(openair.to_heart(x, y, (0, 0))) for x, y in ((0, 5), (-5, 0), (0, -5), (5, 0))], [0, 90, 180, 270])


if __name__ == "__main__":
    unittest.main()
