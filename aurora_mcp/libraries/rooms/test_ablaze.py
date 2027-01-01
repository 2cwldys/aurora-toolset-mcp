"""Tests of what burns and what bubbles: which words ask for it, where on a thing and on a roof the flames are, and whether a wish has them"""
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import furniture
import shelf
import tilesense

shelf.load()
import ablaze  # noqa: E402


def box(x, y, z, wide, deep, tall, picture="wood"):
    """The top and the four sides of a box, as faces_of gives them"""
    a, b, c, d = ((x + i * wide / 2, y + k * deep / 2) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
    sides = [((*p, z), (*q, z), (*q, z + tall), (*p, z + tall)) for p, q in ((a, b), (b, c), (c, d), (d, a))] + [tuple((*p, z + tall) for p in (a, b, c, d))]
    return [(picture, [one[i] for i in three]) for one in sides for three in ((0, 1, 2), (0, 2, 3))]


class Burning(unittest.TestCase):
    def calls(self, wish):
        return [(one.words, one.how.split('what="')[1].split('"')[0]) for one in ablaze.hears(wish)]

    def test_words_for_it(self):
        """"Burns" was heard by nobody, and the burning house was a house"""
        for wish, heard in (("Two wagons burn on the road.", [("burn", "fire on 2 wagons")]), ("A burning house in a village.", [("burning", "fire on one house")]), ("The village is in flames.", [("is in flames", "fire on the houses")]),
                            ("A harbor. A ship is on fire.", [("is on fire", "fire on one ship")]), ("Burning wagons block the road.", [("Burning", "fire on the wagons")]),
                            ("A cauldron bubbles over the fire in a cave.", [("bubbles over the fire", "bubbles in one cauldron over a fire")]), ("The cook stirs a boiling pot.", [("boiling", "bubbles in one pot")])):
            self.assertEqual(self.calls(wish), heard, wish)
        for wish in ("Four candles burn blue.", "A fire burns in the hearth.", "A lantern burns in the window.", "The house burned down long ago.", "A burning torch.", "A house burns down."):
            self.assertEqual(self.calls(wish), [], wish)

    def test_what_burns_is_heard_as_before(self):
        ways = {one.words: one.how.split("\n")[0] for one in demands.heard("A camp with two burning wagons.")}
        self.assertEqual(ways["two burning wagons"], 'furnish(area="AREA", what="two wagons")')  # and no hole where "burning" stood
        self.assertIn("burning", ways)

    def test_flames_are_on_the_bed_of_a_wagon_and_not_on_its_shaft(self):
        """One of three burned beside it in the grass: the shaft is a part of its box"""
        wagon = [*box(0, 0, 0.6, 1.6, 2.4, 0.5), *box(0, 2.6, 0.2, 0.1, 2.6, 0.1)]
        found = ablaze.on_thing((0.0, 1.35, 1.6, 5.1, 1.1, 0.0), wagon)
        flames = [spot for spot in found if spot[3] in ablaze.FLAMES]
        self.assertGreaterEqual(len(flames), 2)
        self.assertTrue(all(abs(y) <= 1.2 and abs(x) <= 0.8 for x, y, *_ in flames), flames)
        self.assertEqual({code for *_, code in flames}, {"plc_flamelarge"})
        self.assertTrue([spot for spot in found if spot[3] == ablaze.chimneys.PLUME])
        self.assertEqual({code for *_, code in ablaze.on_thing((0, 0, 0.5, 0.5, 0.8, 0.0), box(0, 0, 0, 0.5, 0.5, 0.7))}, {"plc_flamesmall"})  # a stool has one small one and no smoke

    def plan(self, faces, there=()):
        placed = []
        its = SimpleNamespace(models={5: "house"}, haks=())
        plan = SimpleNamespace(tileset=lambda area: its, standing=lambda area: [{"name": "House 1", "covers": [(1, 0)]}, {"name": "Turf House", "covers": [(0, 0)]}, {"name": "Well", "covers": [(2, 0)]}], on_ground=lambda area, x, y: 2.0,
                               shown=lambda area: "Hamlet", haks=lambda: (), place=lambda area, things: placed.extend(things), drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"hamlet.are": b"", "hamlet.git": b""}, kept={})))
        self.enterContext(mock.patch.object(tilesense, "tiles_of", lambda *_: ([(1, 0, 5, 1, 2.0), (0, 0, 5, 0, 0.0), (2, 0, 5, 0, 0.0)], 3, 1)))
        self.enterContext(mock.patch.object(tilesense, "faces_of", lambda model, haks=(): faces))
        self.enterContext(mock.patch.object(demands, "opened", lambda data: {"Placeable List": list(there)}))
        return plan, placed

    def test_every_house_of_a_village_burns_on_its_roof(self):
        """Two of four did: a Turf House is called by no word for a house"""
        plan, placed = self.plan(box(2, 0, 0, 6, 4, 5))
        with mock.patch.object(demands, "meant", lambda *_: [("hamlet", {"X": 15.0, "Y": 5.0, "Z": 0.0, "Building": True, "Covers": [(1, 0)]})]):
            said, = ablaze.lit(plan, "hamlet", "fire on the houses")
        self.assertIn("2 of 2 burn now", said)
        flames = [one for one in placed if one["what"] == "plc_flamelarge"]
        self.assertEqual({int(one["x"] // 10) for one in flames}, {0, 1})  # and not the well
        self.assertTrue(all(abs(one["x"] - 15) < 2 and abs(one["y"] - 7) < 3 for one in flames if one["x"] > 10), flames)  # it is turned by a quarter
        self.assertEqual({one["z"] for one in flames if one["x"] > 10}, {4.85})

    def test_one_house_is_one(self):
        plan, placed = self.plan(box(0, 0, 0, 6, 4, 1.5))  # as low as a turf house
        with mock.patch.object(demands, "meant", lambda *_: [("hamlet", {"X": x, "Y": 5.0, "Z": 0.0, "Building": True, "Covers": [(int(x // 10), 0)]}) for x in (15.0, 5.0)]):
            self.assertIn("1 of 2 burns now", ablaze.lit(plan, "hamlet", "fire on one house")[0])
        self.assertEqual({int(one["x"] // 10) for one in placed}, {1})

    def test_who_is_not_there_does_not_burn(self):
        plan, placed = self.plan([])
        with mock.patch.object(demands, "meant", lambda *_: []):
            with self.assertRaisesRegex(ValueError, "No wagons in Hamlet, so nothing burns there. Make it first"):
                ablaze.lit(plan, "hamlet", "fire on the wagons")
        self.assertIsNone(ablaze.lit(plan, "hamlet", "two wagons"))
        self.assertEqual(placed, [])

    def test_the_fire_is_under_the_pot_and_not_in_it(self):
        piece = furniture.Piece("x0_cauldron", (-0.8, -0.8, 0.0, 0.8, 0.8, 0.9), ())
        pot = {"X": 10.0, "Y": 5.0, "Z": 1.0, "Bearing": 0.0, "TemplateResRef": "x0_cauldron", "Appearance": 1}
        plan, placed = self.plan([*box(0, 0, 0.3, 0.5, 0.5, 0.25), *box(0, 0, 0, 1.6, 1.6, 0.1)])
        with mock.patch.object(demands, "meant", lambda *_: [("hamlet", pot)]), mock.patch.object(furniture.Store, "standing", lambda self, entry: (piece, "")), mock.patch.object(ablaze.walk, "model_of", lambda entry, haks=(): "pot"):
            ablaze.lit(plan, "hamlet", "bubbles in one cauldron over a fire")
        bubbles, *flames = placed
        self.assertIn(bubbles["what"], ablaze.BUBBLES)
        self.assertEqual((bubbles["x"], bubbles["y"], bubbles["z"]), (10.0, 5.0, -0.42))  # the liquid is 0.58 m above its foot, and the ground here at 2
        self.assertEqual({one["what"] for one in flames}, {"plc_flamesmall"})
        self.assertTrue(all(0.3 < math.dist((one["x"], one["y"]), (10, 5)) < 0.6 and one["z"] == -1.0 for one in flames), flames)

    def test_in_the_kitchen_it_is_the_pot_of_the_kitchen(self):
        """"in the kitchen" went to what places furniture, and nothing ever bubbled"""
        plan, _ = self.plan([])
        plan.room_meant = lambda area: lambda said: ([2], 0) if "kitchen" in said else None
        plan.as_told = lambda area: [{(0, 0)}, {(1, 0)}, {(2, 0)}]
        hall, kitchen = {"X": 5.0, "Y": 5.0, "Z": 0.0}, {"X": 25.0, "Y": 5.0, "Z": 0.0}
        self.assertEqual(ablaze.in_room(plan, "inn", [hall, kitchen], "the kitchen"), [kitchen])
        self.assertEqual(ablaze.in_room(plan, "inn", [hall, kitchen], "the attic"), [hall, kitchen])

    def test_whether_it_burns(self):
        one, = ablaze.hears("A wagon burns.")
        wagon = ("camp", {"X": 10.0, "Y": 10.0, "Z": 0.0})
        for at, state in ((11.0, demands.THERE), (20.0, demands.MISSING)):
            files = {"camp.git": b""}
            with mock.patch.object(demands, "opened", lambda data: {"Placeable List": [{"TemplateResRef": "plc_flamelarge", "X": at, "Y": 10.0, "Z": 0.5}]}), mock.patch.object(demands, "meant", lambda *_: [wagon]):
                self.assertEqual(ablaze.checks(one, files, ["camp"])[0], state)
        self.assertIsNone(ablaze.checks(demands.Demand("a wagon", "thing", how='furnish(area="AREA", what="a wagon")'), {}, []))


if __name__ == "__main__":
    unittest.main()
