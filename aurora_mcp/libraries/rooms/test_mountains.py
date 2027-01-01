"""Tests of hills and mountains around the clearings, on a pretend land: neither the game nor the toolset is needed"""
import itertools
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used

import insides
import interiors
import rooms
import test_insides as world
import tilesense



def heights():
    """Grass on two heights and trees on the lower one, with a tile for every corner -> (the tileset, {model: its walk map}). All of its slopes are cliffs"""
    tiles = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", "Grass 1"), repeat=4)]
    maps = []
    for corners, *_ in tiles:
        flat = world.ground(["Floor" if c != "Trees" else c for c in corners], ("",) * 4)
        lift = {(x + a, y + b) for c, (x, y) in zip(corners, world.QUARTERS) if c == "Grass 1" for a in range(5) for b in range(5)}
        maps.append(tuple(None if z is None else 5.0 if (n % 10, n // 10) in lift else 0.0 for n, z in enumerate(flat)))
    return world.pretend("tmount", tiles, [], ("Trees", "Grass"), (), False, 5), {f"tmount_{n}": grid for n, grid in enumerate(maps)}


DOWNS = heights()


class Mountains(unittest.TestCase):
    def setUp(self):
        world.Insides.setUp(self)
        for table, more in ((world.SETS, {DOWNS[0].file: DOWNS[0]}), (world.MAPS, DOWNS[1])):
            self.enterContext(mock.patch.dict(table, more))

    def high(self, words):
        """(the heights of all corners, what was told) of a place with these words"""
        plan, area, said = world.Insides.planned(self, words, 16, 16, base="tmount")
        tiles = tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], plan.tileset(area))
        ground = tilesense.Ground(tiles[0], plan.tileset(area), *tiles[1:])
        return {round(z) for z in ground.high.values()}, "\n".join(said)

    def test_the_land_rises_between_the_clearings(self):
        """"Mountains" gave two humps of earth and nothing else, or was a word that nobody knew"""
        for words in ("a clearing, mountains", "two clearings, the hills"):
            self.assertRegex(words, rooms.LEDGE)
            heights, told = self.high(words)
            self.assertGreater(max(heights), 0, words)
            self.assertNotIn("No room for", told)
        self.assertEqual(max(self.high("two clearings")[0]), 0)

    def test_a_single_hill_is_still_a_hill(self):
        for words in ("a hill", "hills with a tower on top", "a cliff"):
            self.assertIsNone(rooms.MOUNTAINS.fullmatch(words), words)
        for words in ("mountains", "the hills", "high mountains all around"):
            self.assertIsNotNone(rooms.MOUNTAINS.fullmatch(words), words)

    def test_whose_camp_has_cages(self):
        """Travellers at their fire had a rack beside them"""
        for words in ("a camp of travellers", "a camp, a forest", "an army camp"):
            self.assertIsNone(interiors.CAPTORS.search(words), words)
        for words in ("a goblin camp", "a camp of bandits", "an orcish camp"):
            self.assertIsNotNone(interiors.CAPTORS.search(words), words)

    def test_a_building_keeps_the_room_that_makes_it_one(self):
        """"A castle, a library" was a library and nothing else"""
        cloister, castle = "a chapel, a library, a refectory", "a large grand hall, a library"
        self.assertEqual(insides.with_its_own("a monastery, a library, a cellar", cloister), "a monastery, a chapel, a library, a cellar")
        self.assertEqual(insides.with_its_own("a castle and a library", castle), "a castle, a large grand hall, a library")
        for words in ("a monastery", "a monastery, a chapel, a cellar", "a library, a cellar", "a monastery with a library"):
            self.assertEqual(insides.with_its_own(words, cloister), words)
        self.assertEqual(insides.whole("Monastery", "tic01", "a monastery, a library, a cellar"), "a monastery, a chapel, a library, a cellar")  # behind the door of a church, too
        self.assertEqual(insides.whole("Monastery", "tin01", "a monastery, a library"), "a monastery, a library")  # another kind of house has rooms of its own

    def test_mountains_may_have_snow_on_them(self):
        """"Snowy mountains" were a forest with one ledge in it"""
        for words in ("snowy mountains", "the misty hills", "high mountains", "mountains all around it"):
            self.assertTrue(rooms.MOUNTAINS.fullmatch(words), words)
        self.assertFalse(rooms.MOUNTAINS.fullmatch("a mountain of gold"))


if __name__ == "__main__":
    unittest.main()
