"""Tests of moods: which sky, light and weather words give to an area. The tables are made up, neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: F401  (first: it keeps the tests away from the user's own files)

import moods
import paper
import test_kept
import test_smallgame
from module_check import load_gff

SKIES = ("(None)", "Grass_Clear", "Grass_Storm", "Desert_Clear", "Winter_Clear", "Icy", "Black")
BOXES = test_smallgame.table("LABEL STRING_REF CYCLICAL DAWN DAY DUSK NIGHT", *(f"{name} **** 1 a b c d" for name in SKIES))


def scheme(row):
    """Only rain and snow are told apart here, as in the game's own rows"""
    snow, rain = ("100" if row in those else "0" for those in ((9,), (8, 10)))
    return {**dict.fromkeys([f"{sky}_{part}_{c}" for sky in ("LIGHT", "DARK") for part in ("AMB", "DIFF", "FOG") for c in ("RED", "GREEN", "BLUE")] + ["WIND", "LIGHTNING", "LIGHT_FOG", "DARK_FOG", "LIGHT_SHADOWS", "DARK_SHADOWS", "SHADOW_ALPHA"], "0"),
            "DAYNIGHT": "cycle", "SNOW": snow, "RAIN": rain, "LABEL": f"Scheme{row}"}


def table(name, haks=()):
    return {"environment": [scheme(row) for row in range(26)], "skyboxes": [{"LABEL": name} for name in SKIES]}.get(name) or [{"Resource": str(row)} for row in range(120)]


class Skies(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(moods, "table", table))

    def fields(self, words, **now):
        return moods.mood(words, True, {"DayNightCycle": 1, "SkyBox": 1, **now}).fields

    def test_the_sky_goes_with_the_weather(self):
        for words, now, sky in (("overcast and gloomy", 1, 2), ("a thunderstorm", 1, 2), ("a sunny day", 2, 1), ("rain", 3, None), ("snow", 1, 4), ("sunset", 1, None), ("a clear sky", 0, 1), ("overcast", 0, None), ("no sky, dark", 1, 0), ("without a sky", 1, 0)):
            self.assertEqual(self.fields(words, SkyBox=now).get("SkyBox"), sky, words)

    def test_a_sunny_morning_is_no_sunrise(self):
        """A village on "a sunny morning" lay in the red light of a sunset, dark in the preview and in the toolset"""
        for words, scheme, inside in (("a sunny morning", 0, 12), ("a bright and clear morning in spring", 0, 12), ("a lovely summer afternoon", 0, 12), ("morning sun", 0, 12), ("sunshine", 0, 12), ("a sunny day", 0, 12),
                                      ("early morning", 3, None), ("a golden evening", 3, None), ("dawn", 3, None), ("a beautiful sunset", 3, 12), ("dark and gloomy", 2, 14)):
            self.assertEqual(moods.mood(words, True, {}).scheme, scheme, words)
            if inside:
                self.assertEqual(moods.mood(words, False, {}).scheme, inside, words)

    def test_the_color_of_a_sky_is_not_that_of_the_ground(self):
        """"An icy sky" made all the snow blue-green, and "a blue sky" all the grass blue"""
        for words in ("an icy sky", "a blue sky", "a clear blue sky"):
            self.assertNotIn("light", " ".join(one for one in moods.mood(words, True, {"SkyBox": 0}).told if not one.startswith("light as in")), words)
        self.assertIn("blue light", moods.mood("blue light", True, {}).told)
        self.assertIn("aqua light", " ".join(moods.mood("an icy cave", False, {}).told))

    def test_the_ground_says_which_sky_a_new_area_has(self):
        self.assertEqual([moods.sky_over(name) for name in ("Rural", "Rural Winter", "Desert", "City Exterior", "Frozen Wastes")], [1, 4, 3, 1, 4])
        with mock.patch.object(moods, "table", mock.Mock(side_effect=ValueError)):
            self.assertEqual(moods.sky_over("Rural"), 0)  # a game without that table


class NewAreas(unittest.TestCase):
    def test_outside_there_is_a_sky_from_the_start(self):
        """Without one players see black behind the last tile"""
        world = test_smallgame.world().with_files({"tmead.set": test_kept.MEADOW.encode(), "skyboxes.2da": BOXES})
        with paper.opened(world) as M:
            M.call("new_area", name="Green", tileset="tmead", width=3, height=2)
            M.call("new_area", name="Bare", tileset="tmead", width=3, height=2, mood="no sky, dark")
            M.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty chamber")
            self.assertEqual([int(load_gff(M.files()[f"{name}.are"])[0].get("SkyBox", 0)) for name in ("green", "bare", "hall")], [1, 0, 0])


if __name__ == "__main__":
    unittest.main()
