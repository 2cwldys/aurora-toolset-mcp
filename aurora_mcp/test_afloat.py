"""Tests of what floats on water and of who stands in it. The area is made up: neither the game nor the toolset is needed"""
import math
import re
import types
import unittest

import find_game  # noqa: F401  must come before nwn.environ is used
import jobs


class Lake:
    """Two tiles of grass, and east of them two of water: the first shallow, 0.3 m over its ground, the second too deep to stand in"""
    width, height = 4, 1

    def surface(self, x, y, pools=None):
        over = -0.2 if 20 <= x <= 40 and 0 <= y <= 10 else None
        return over, (None if over is None or x > 30 else -0.5)

    def wet(self, x, y):
        over, ground = self.surface(x, y)
        return over is not None and ground is not None

    def free(self, x, y):
        return 0 <= x <= 30


def work(ground, there=(), new=()):
    return types.SimpleNamespace(ground=lambda area: ground, standing_there=lambda area: [{"x": x, "y": y} for x, y in there], new_ones=[("placeable", spot) for spot in new], on_ground=lambda area, x, y: 0.0 if x < 20 else -0.5 if x <= 30 else -3.0)


class Afloat(unittest.TestCase):
    def test_a_lily_goes_to_the_nearest_water_and_lies_on_it(self):
        x, y, up = jobs.Jobs.afloat(work(Lake()), "pond", 5, 5)
        self.assertTrue(20.8 <= x < 23 and 0.8 <= y <= 9.2, (x, y))  # all of it is on the water
        self.assertAlmostEqual(up, 0.32)
        self.assertEqual(jobs.Jobs.afloat(work(Lake()), "pond", 36.5, 5.5), (36.5, 5.5, 2.82))  # deep water will do, and a spot that was right stays

    def test_two_of_them_are_not_on_each_other(self):
        first = jobs.Jobs.afloat(work(Lake()), "pond", 5, 5)[:2]
        for at in (work(Lake(), there=[first]), work(Lake(), new=[first])):
            self.assertGreaterEqual(math.dist(jobs.Jobs.afloat(at, "pond", 5, 5)[:2], first), 1.7)

    def test_a_boat_lies_on_the_water_and_not_on_its_bed(self):
        """"A red boat in the lake" stood on the grass, "for the water is too deep to stand in", and in a stream on its bed"""
        def told(sentence, *ships, water=Lake):
            at = work(water())
            at.is_outside, at.standing, at.shore = lambda area: True, lambda area: [{"name": "Ship Docked 2", "covers": those} for those in ships], lambda area, name: [(20.0, 5.0)]
            at.called_so = lambda area, name, rows: rows if name == "pier" else []
            at.afloat, at.on_open_water = types.MethodType(jobs.Jobs.afloat, at), types.MethodType(jobs.Jobs.on_open_water, at)
            said, why = jobs.Jobs.on_the_ground(at, "pond", sentence)
            hit = re.fullmatch(r"a red boat at ([\d.]+), ([\d.]+) facing (north|east)", said)
            self.assertTrue(hit and not why, (said, why))
            return float(hit[1]), float(hit[2]), hit[3]
        x, y, _ = told("a red boat in the lake")
        self.assertTrue(22 <= x <= 38 and 2 <= y <= 8, (x, y))
        x, y, _ = told("a red boat lies at the pier", [(2, 0)])
        self.assertTrue(30 <= x <= 38, x)  # where the ship lies is no room for another one
        class Stream(Lake):
            def surface(self, x, y, pools=None):
                return Lake.surface(self, x, y if 3.5 <= y <= 6.5 else -1)
        self.assertEqual(told("a red boat in the stream", water=Stream)[2], "east")  # along it, for it is as narrow as the boat is long

    def test_the_second_boat_floats_as_well(self):
        """Two boats at a pier are a row, and the row went on over the shore"""
        at = work(Lake())
        at.standing, at.afloat = lambda area: [], types.MethodType(jobs.Jobs.afloat, at)
        self.assertIsNone(jobs.Jobs.of_the_boats(at, "pond", "BOAT", 5.0, 5.0))  # on land it lies on the ground
        self.assertEqual(jobs.Jobs.of_the_boats(at, "pond", "BOAT", 23.0, 5.0)[:2], (23.0, 5.0))
        at.new_ones.append(("placeable", (23.0, 5.0), 0.0, [], "BOAT"))
        x, y, _ = jobs.Jobs.of_the_boats(at, "pond", "BOAT", 15.0, 5.0)
        self.assertTrue(x > 21 and math.dist((x, y), (23, 5)) >= 3.5, (x, y))
        self.assertIsNone(jobs.Jobs.of_the_boats(at, "pond", "RED_BOAT", 15.0, 5.0))  # another one was told to lie there

    def test_an_octopus_stands_where_it_is_shallow(self):
        for start in ((5, 5), (38, 5)):
            x, _ = jobs.Jobs.wading(work(Lake()), "pond", *start)
            self.assertTrue(21.3 <= x <= 28.7, x)

    def test_without_water_nobody_is_sent_anywhere(self):
        dry = Lake()
        dry.surface = lambda x, y, pools=None: (None, None)
        self.assertIsNone(jobs.Jobs.afloat(work(dry), "hall", 5, 5))
        self.assertIsNone(jobs.Jobs.wading(work(dry), "hall", 5, 5))

    def test_what_the_palette_does_not_have_is_no_error_yet(self):
        """Whether something floats was asked of the palette, for each thing that was placed: where that could not be read nothing was placed at all, not even a crate"""
        def choice(kind, what):
            if what != "pond_01":
                raise ValueError("No placeable is called that")
            return {"path": ["Custom", "Water Lilies"]}
        palette = types.SimpleNamespace(choice=choice)
        self.assertEqual([jobs.Jobs.known_as(palette, "placeable", what) for what in ("pond_01", "a crate")], ["pond_01 Water Lilies", "a crate"])

    def test_who_that_is(self):
        for name in ("Water Lily", "water_lily2", "Pink Water Lily", "Lotus Flower"):
            self.assertTrue(jobs.FLOATS.search(name), name)
        for name in ("Lily", "Water Barrel", "Well"):
            self.assertFalse(jobs.FLOATS.search(name), name)
        self.assertTrue(jobs.WADES.search("Giant Octopus") and jobs.WADES.search("kraken") and not jobs.WADES.search("Green Frog"))


if __name__ == "__main__":
    unittest.main()
