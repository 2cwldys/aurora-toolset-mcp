"""Tests of a coast: the sea along a whole side, a shore before it, and what stands there. On a pretend land, neither the game nor the toolset is needed"""
import itertools
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used

import demands
import insides
import palette
import ready
import rooms
import test_insides as world


def beach():
    """Trees, grass, sand and water, with a tile for every corner"""
    return world.pretend("tbeach", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", "Sand", "Water"), repeat=4)], [], ("Trees", "Grass", "Sand", "Water"), (), False)


BEACH, FORD = beach(), world.ford()


class Coasts(unittest.TestCase):
    def setUp(self):
        world.Insides.setUp(self)
        self.enterContext(mock.patch.dict(world.SETS, {BEACH.file: BEACH, FORD.file: FORD}))

    def corners(self, words, base="tford", size=12):
        plan, area, said = world.Insides.planned(self, words, size, size, base=base)
        land = plan.land(area)
        return {at: name for at, (name, _) in land.corner.items()}, size, "\n".join(said)

    def sea_side(self, corner, size):
        """The sides of which every corner is water"""
        sides = {"west": [(0, n) for n in range(size + 1)], "east": [(size, n) for n in range(size + 1)], "south": [(n, 0) for n in range(size + 1)], "north": [(n, size) for n in range(size + 1)]}
        return [side for side, those in sides.items() if all(corner[at] == "water" for at in those)]

    def test_the_sea_lies_along_a_whole_side(self):
        """"A rocky coast" had a pond in the middle of a wood"""
        for words in ("a coast", "a village at the sea", "a clearing at the seaside"):
            corner, size, said = self.corners(words)
            self.assertEqual(len(self.sea_side(corner, size)), 1, (words, said))
            self.assertNotIn("Not understood", said, words)
        corner, size, _ = self.corners("a clearing by a lake")
        self.assertEqual(self.sea_side(corner, size), [])

    def test_a_swamp_has_water(self):
        """No tileset knows the word, so "a path through a swamp" was a dry meadow with a name"""
        wet = lambda words: sum(name == "water" for name in self.corners(words)[0].values())
        self.assertGreater(wet("a path, a swamp"), 3)
        self.assertGreater(wet("the old marsh"), 3)
        self.assertEqual(wet("a swamp without water"), 0)
        self.assertEqual(wet("a clearing, a swamp witch's garden"), 0)

    def test_sand_lies_between_the_water_and_the_grass(self):
        corner, size, said = self.corners("a sandy beach", "tbeach")
        self.assertEqual(len(self.sea_side(corner, size)), 1, said)
        beside = lambda at, name: any(corner.get((at[0] + a, at[1] + b)) == name for a in (-1, 0, 1) for b in (-1, 0, 1))
        sand = [at for at, name in corner.items() if name == "sand"]
        self.assertTrue(sand, said)
        self.assertGreater(sum(beside(at, "water") for at in sand), 0.3 * len(sand))
        self.assertFalse([at for at, name in corner.items() if name == "trees" and beside(at, "water")], said)  # no wood stands in the surf

    def test_which_words_mean_it(self):
        for words in ("a coast", "the seashore", "a beach", "a village by the sea", "the shore"):
            self.assertTrue(rooms.COAST.search(words), words)
        for words in ("a sea cave", "the shore of a lake", "a sea captain"):
            self.assertFalse(rooms.COAST.search(words), words)

    def test_a_lighthouse_gets_the_land_that_has_one(self):
        """In the others it was a tower without a door, so nobody could go in"""
        for name, parts in (("Coast", "a coast, a lighthouse"), ("Beach", "a beach, a light house")):
            self.assertEqual(insides.fitting(name, parts)[0], "ttz01", parts)
        self.assertEqual(insides.fitting("Coast", "a coast, a watchtower")[0], "ttr01")

    def test_what_brings_its_own_water_belongs_to_the_shore(self):
        """The lighthouse of the game has a piece of the sea with it: in the middle of a wood it stood at a pond of its own"""
        light = world.pretend("tlight", [*[(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", "Water"), repeat=4)], (("Water", "Water", "Grass", "Grass"), ("",) * 4, [(0, -5, 0, 0)])],
                              [("Lighthouse", 81)], ("Trees", "Grass", "Water"), (), False)
        with mock.patch.dict(world.SETS, {light.file: light}):
            plan, area, _ = world.Insides.planned(self, "a clearing", 8, 8, base="tlight")
            land = plan.land(area)
        for at in land.corner:
            land.corner[at] = ("water" if at[1] > 5 else "grass", 0)
        number = next(n for n, group in enumerate(land.set.groups) if "ighthouse" in str(group))
        self.assertEqual(land.moved(number, 3, 5, 0), (0, False))  # the sea begins right there, and nothing has to change
        self.assertEqual(land.moved(number, 3, 2, 0), (2, True))  # dry all around, so it would dig a pond


class Apart(unittest.TestCase):
    """Who belongs into a building, and who to the land around it"""
    def heard(self, wish):
        with mock.patch.object(palette, "rows", lambda *_: []):
            return demands.heard(wish)

    def places(self, wish):
        return {one.words.split()[-1]: one.place for one in self.heard(wish) if one.kind == "person"}

    def test_who_loads_a_cart_does_it_outside(self):
        """All of them stood inside the windmill, and the count said that it was right"""
        self.assertEqual(self.places("A windmill on a green hill. A farmer carries a sack of flour to his cart, and a guard sleeps in the bed."), {"farmer": "Green Hill", "guard": "Windmill"})
        self.assertEqual(self.places("A lighthouse at the sea. A guard reads at the table. Two farmers mend nets on the beach."), {"guard": "Lighthouse", "farmers": "Sea"})

    def test_who_only_speaks_of_it_stays_inside(self):
        self.assertEqual(self.places("A lighthouse at the sea. A guard tells of a sunken boat."), {"guard": "Lighthouse"})
        self.assertEqual(self.places("A barn on a green hill. A farmer feeds the cows."), {"farmer": "Barn"})

    def test_the_sea_becomes_a_coast(self):
        """Nobody builds in the sea, and the area "Sea" had nothing but trees"""
        calls = [given for one in self.heard("A lighthouse at the sea.") for tool, given in ready.calls(demands.way(one)) if tool == "new_area" and "rooms" in given]
        self.assertEqual({given["rooms"] for given in calls}, {"a coast, a lighthouse"})


if __name__ == "__main__":
    unittest.main()
