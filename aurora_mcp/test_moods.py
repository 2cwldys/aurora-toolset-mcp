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

    def test_noon_heat_and_nightfall(self):
        self.assertEqual((moods.mood("noon, very hot", True).unknown, moods.mood("it is getting dark", True).told), ([], ["light as in Scheme3"]))  # the third is that of a sunset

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

    def test_a_late_afternoon_is_low_warm_light(self):
        """mood="late afternoon" gave "always day" and nothing else, though everybody sees a low sun before them"""
        lit = lambda words: [one for one in moods.mood(words, True, {}).told if one.startswith("light as in")]
        for words in ("late afternoon", "late in the afternoon", "a late afternoon in autumn", "low sun", "late sunlight"):
            self.assertEqual(lit(words), lit("sunset"), words)
        self.assertNotEqual(lit("a hot afternoon"), lit("sunset"))
        self.assertTrue(lit("sunset"))

    def test_weather_leaves_the_time_of_day_alone(self):
        """{"Mood": "rain"} for a village where it is always night made day and night again"""
        for words in ("rain", "light snow", "stormy", "foggy", "cold", "strong wind"):
            for now in ({"DayNightCycle": 0, "IsNight": 1}, {"DayNightCycle": 0, "IsNight": 0}, {"DayNightCycle": 1, "IsNight": 0}):
                self.assertEqual({**now, **self.fields(words, **now)} | now, {**now, **self.fields(words, **now)}, (words, now))
        for words, time in (("a rainy day", (1, 0)), ("rainy night", (0, 1)), ("sunset", (1, 0)), ("rain, by day", (0, 0))):  # these say one
            told = {"DayNightCycle": 0, "IsNight": 1} | self.fields(words, DayNightCycle=0, IsNight=1)
            self.assertEqual((told["DayNightCycle"], told["IsNight"]), time, words)

    def test_day_is_a_mood_as_well(self):
        """new_area(mood="day") was refused with "No mood is known", and with it the whole area"""
        for words in ("day", "by day", "daylight", "in broad daylight", "daytime", "during the day", "at noon", "a hot afternoon", "it is day", "birds, day"):
            self.assertEqual(self.fields(words).get("DayNightCycle"), 0, words)
            self.assertEqual(self.fields(words, DayNightCycle=0, IsNight=1).get("IsNight"), 0, words)
        for words in ("sunny", "a sunny day", "a nice day", "a rainy day", "a clear morning", "day and night"):  # weather, and night comes as well
            self.assertEqual(moods.mood(words, True, {"DayNightCycle": 0, "IsNight": 1}).fields | {"SkyBox": 0}, moods.mood(words, True, {"DayNightCycle": 0, "IsNight": 1}).fields | {"DayNightCycle": 1, "IsNight": 0, "SkyBox": 0}, words)
        self.assertEqual((moods.mood("day", True, {"DayNightCycle": 0, "IsNight": 0}).fields, moods.mood("night", True, {"DayNightCycle": 0, "IsNight": 1, "MoonDiffuseColor": 255}).fields), ({}, {}))  # it is so already
        self.assertEqual([moods.mood(words, False, {}).scheme for words in ("day", "a bright morning", "at night", "evening", "a cozy evening", "night, torches")], [12, 12, 14, 14, 13, 21])  # inside there is no sky
        self.assertEqual([moods.known(words) for words in ("a day", "today", "Thursday", "daylight")], [True, False, False, True])
        for words in ("blurb", "today"):
            self.assertRaisesRegex(ValueError, "No mood is known", moods.mood, words, True, {"DayNightCycle": 1})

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
            M.call("new_area", name="Noon", tileset="tmead", width=3, height=2, mood="day")
            fields = lambda name: load_gff(M.files()[f"{name}.are"])[0]
            self.assertEqual([int(fields(name).get("SkyBox", 0)) for name in ("green", "bare", "hall", "noon")], [1, 0, 0, 1])
            self.assertEqual([(int(fields(name)["DayNightCycle"]), int(fields(name)["IsNight"])) for name in ("green", "noon")], [(1, 0), (0, 0)])


if __name__ == "__main__":
    unittest.main()
