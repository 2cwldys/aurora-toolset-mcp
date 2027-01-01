"""Tests of smoke over the roofs: which words ask for it, where a chimney is in a model, and what stands in the area after it"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import shelf
import tilesense

shelf.load()
import chimneys  # noqa: E402


def box(picture, x, y, z, wide, deep, tall):
    """The four sides and the top of a box, as faces_of gives them"""
    a, b, c, d = ((x + i * wide / 2, y + k * deep / 2) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
    sides = [((*p, z), (*q, z), (*q, z + tall), (*p, z + tall)) for p, q in ((a, b), (b, c), (c, d), (d, a))] + [tuple((*p, z + tall) for p in (a, b, c, d))]
    return [(picture, [one[i] for i in three]) for one in sides for three in ((0, 1, 2), (0, 2, 3))]


HOUSE = [*box("ttr01_wall03", 0, 0, 0, 7, 5, 4), *box("ttr01_roof01", 0, 0, 4, 7, 1, 2)]


class Smoke(unittest.TestCase):
    def found(self, faces):
        chimneys.tops_of.cache_clear()
        self.addCleanup(chimneys.tops_of.cache_clear)
        with mock.patch.object(tilesense, "faces_of", lambda model, haks=(): faces):
            return chimneys.tops_of("house")

    def test_words_for_it(self):
        for said in ("smoke rises from the chimneys", "thick smoke curls up from the roofs of the houses", "smoking chimneys", "smoke over the rooftops", "the chimneys smoke", "smoke from the chimneys", "gray smoke that drifts over the roofs"):
            self.assertTrue(chimneys.SMOKES.fullmatch(said), said)
        for said in ("smoke", "a chimney", "two guests smoke", "smoke from the campfire", "the roofs of the houses"):
            self.assertFalse(chimneys.SMOKES.fullmatch(said), said)

    def test_it_is_one_demand(self):
        """The chimneys were fireplaces that stood in the snow, and "rises" was heard by nobody"""
        [one] = chimneys.hears("A winter village. An old man chops wood, and smoke rises from the chimneys.")
        self.assertEqual((one.words, one.kind, one.how), ("smoke rises from the chimneys", "thing", 'furnish(area="AREA", what="smoke from the chimneys")'))
        self.assertEqual([one.words for one in demands.heard("A village. Smoke rises from the chimneys.") if one.kind != "area"], ["Smoke rises from the chimneys"])

    def test_a_chimney_is_what_stands_above_the_roof(self):
        self.assertEqual(self.found([*HOUSE, *box("ttr01_brick03", 2, 0, 0, 0.8, 0.8, 7.5)]), ([(2, 0, 7.5)], True))
        two = [*HOUSE, *box("ttr01_brick03", 2, 0, 3, 0.8, 0.8, 4.5), *box("tcn01_stone18", -2, 0, 3, 0.8, 0.8, 4)]
        self.assertEqual(self.found(two), ([(2, 0, 7.5), (-2, 0, 7)], True))
        self.assertEqual(self.found([*HOUSE, *box("ttr01_wood02", 2, 0, 0, 0.3, 0.3, 7.5)])[1], False)  # a pole is none

    def test_without_one_it_comes_from_the_ridge(self):
        self.assertEqual(self.found(HOUSE), ([(0, 0, 5.9)], False))
        self.assertEqual(self.found(box("ttr01_stone06", 0, 0, 0, 2, 2, 1.5)), ([], False))  # a rock has no roof

    def plan(self, turn=0, standing=({"name": "House 1", "covers": [(1, 0)]},), there=()):
        placed = []
        return placed, SimpleNamespace(tileset=lambda area: SimpleNamespace(models={5: "house"}, haks=()), standing=lambda area: list(standing), on_ground=lambda area, x, y: 2.0, shown=lambda area: "Hamlet", place=lambda area, things: placed.extend(things),
                                       drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"hamlet.are": b""}, fields=lambda file, what: list(there)))), [(1, 0, 5, turn, 2.0), (0, 0, 5, 0, 0.0)]

    def smoked(self, **more):
        placed, plan, tiles = self.plan(**more)
        with mock.patch.object(tilesense, "tiles_of", lambda *_: (tiles, 2, 1)), mock.patch.object(chimneys, "tops_of", lambda *_: ([(2, 1, 7.5)], True)):
            return chimneys.smoking(plan, "hamlet", "smoke from the chimneys"), placed

    def test_each_house_gets_its_column(self):
        told, placed = self.smoked()
        self.assertEqual({(one["what"], one["x"], one["y"]) for one in placed}, {(chimneys.PLUME, 17, 6)})
        self.assertEqual([one["z"] for one in placed], [round(7.5 + up, 2) for up in chimneys.COLUMN])  # above the ground of its tile, which is as high as the tile itself
        self.assertEqual(told, ["OK, saved: smoke rises from the roofs of Hamlet: House 1 at 17, 6, 9.5 m up"])
        self.assertEqual({(one["x"], one["y"]) for one in self.smoked(turn=1)[1]}, {(14, 7)})  # a house that was turned takes its chimney along

    def test_who_has_no_hearth_has_no_smoke(self):
        tower = {"name": "Watch Tower", "covers": [(0, 0)]}
        self.assertEqual({one["x"] for one in self.smoked(standing=({"name": "House 1", "covers": [(1, 0)]}, tower))[1]}, {17})
        self.assertEqual({one["x"] for one in self.smoked(standing=(tower,))[1]}, {7})  # but if nothing else stands there, it is meant
        self.assertEqual({(one["x"], one["y"]) for one in self.smoked(standing=())[1]}, {(17, 6), (7, 6)})  # the houses of a city are its ground

    def test_a_town_has_smoke_everywhere(self):
        row = [("a house", float(x), 0.0, 8.0, True) for x in range(100)]
        some = [x for _, x, *_ in chimneys.spread(row)]
        self.assertEqual((len(some), min(some), max(some)), (chimneys.MOST, 0, 99))
        self.assertGreaterEqual(min(abs(a - b) for a in some for b in some if a != b), 5)

    def test_twice_is_once(self):
        told, placed = self.smoked(there=({"X": 17.0, "Y": 6.0, "TemplateResRef": chimneys.PLUME},))
        self.assertEqual((told, placed), (["Smoke rises from all houses of Hamlet already"], []))


if __name__ == "__main__":
    unittest.main()
