"""Tests of light, weather and the time of day in a wish. The areas are made up, neither the game nor the toolset is needed"""
import io
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import moods
import shelf

shelf.load()
import air  # noqa: E402  the shelf knows where it stands
from demands import THERE, WRONG  # noqa: E402

CLEAR = dict(DayNightCycle=1, SunAmbientColor=(50, 50, 100), SunDiffuseColor=(255, 255, 255))
SUNSET = CLEAR | dict(SunDiffuseColor=(180, 120, 75))
NIGHT = dict(DayNightCycle=0, IsNight=1, MoonAmbientColor=(24, 28, 48), MoonDiffuseColor=(90, 95, 170))
HOUSE = dict(DayNightCycle=0, IsNight=1, Flags=1, MoonAmbientColor=(45, 45, 45), MoonDiffuseColor=(135, 138, 98), MoonFogAmount=9)


def area(lamps=(), **fields):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    for name, value in fields.items():
        root[name] = gff.Dword(moods.packed(value) if isinstance(value, tuple) else value)
    root["Tile_List"] = gff.List([gff.Struct(1, Tile_MainLight1=gff.Byte(light)) for light in lamps])
    gff.write(out, root, b"ARE ")
    return {"land.are": out.getvalue()}


class Air(unittest.TestCase):
    def heard(self, wish):
        return [one.words for one in demands.heard(wish) if one.kind == "mood" and air.kind_of(one.words)]

    def states(self, wish, files):
        with mock.patch.object(demands, "CHECKS", [air.checks]):
            return [one.state for one in demands.checked([one for one in demands.heard(wish) if one.kind == "mood"], files, ("land",))]

    def test_noon_heat_and_nightfall(self):
        """The tool that sets the mood knew all of these words, but nobody asked it: they were left over in the list of what was wished for"""
        for wish, words in (("A desert camp. It is noon and very hot, with wind over the dunes.", ["It is noon", "very hot", "wind over the dunes"]), ("An orc camp, and it is getting dark.", ["it is getting dark"]),
                            ("A village green. Snow lies everywhere.", ["Snow lies everywhere"]), ("A desert at noon. The heat is terrible.", ["at noon", "The heat"])):
            self.assertEqual(self.heard(wish), words, wish)
        noon, hot = dict(DayNightCycle=0, IsNight=0), CLEAR | dict(SunDiffuseColor=(180, 160, 111), DayNightCycle=0, IsNight=0)
        self.assertEqual(self.states("A yard at noon.", area(**noon)), [THERE])
        self.assertEqual(self.states("A yard at noon.", area(**CLEAR)), [WRONG])  # day and night take turns
        self.assertEqual(self.states("A yard at noon.", area(**NIGHT)), [WRONG])
        self.assertEqual(self.states("A yard. It is very hot.", area(**hot)), [THERE])
        self.assertEqual(self.states("A yard. It is very hot.", area(**hot, ChanceSnow=100)), [WRONG])
        self.assertEqual(self.states("A yard. It is getting dark.", area(**SUNSET)), [THERE])
        self.assertEqual((moods.mood("noon, very hot", True).unknown, moods.mood("it is getting dark", True).told), ([], ["light as in ExteriorSunset"]))

    def test_what_else_is_hot(self):
        for wish in ("A tavern. The soup is hot.", "A forge. The iron glows red hot, and the smith works in the heat of the forge.", "A battlefield. In the heat of the battle a knight fell.", "A market. A baker sells bread, fresh and hot.",
                     "A tavern. A cook works until midday.", "A tavern. A cook works at noon and sleeps at night.", "A dark elf who cuts purses at night."):
            self.assertEqual(self.heard(wish), [], wish)

    def test_the_words_for_it(self):
        for wish, words in (("a harbor in the rain", ["in the rain"]), ("a village on a stormy night", ["stormy", "night"]), ("Fog on the ground", ["Fog on the ground"]), ("a cave with thick green mist", ["thick green mist"]),
                            ("a dark cave", ["dark"]), ("a tavern lit by candles", ["lit by candles"])):
            self.assertEqual(self.heard(wish), words, wish)

    def test_what_is_no_weather(self):
        for wish in ("a dark elf with a dark red cloak", "a night elf", "a guard in light armor", "A smith works by day and drinks in the inn at night", "a brown beard"):
            self.assertEqual(self.heard(wish), [], wish)

    def test_one_call_brings_all_of_it(self):
        hows = {one.how for one in demands.heard("a harbor in the rain at night") if one.kind == "mood"}
        self.assertEqual(hows, {'shape_terrain(area="AREA", steps=[{"do": "mood", "what": "in the rain, at night"}])'})

    def test_weather(self):
        self.assertEqual(self.states("in the rain", area(**CLEAR)), [WRONG])
        self.assertEqual(self.states("in the rain", area(**CLEAR, ChanceRain=100)), [THERE])
        self.assertEqual(self.states("a storm", area(**CLEAR, ChanceRain=100)), [WRONG])
        self.assertEqual(self.states("a storm", area(**CLEAR, ChanceRain=100, ChanceLightning=50)), [THERE])
        self.assertEqual(self.states("in the rain", area(**HOUSE, ChanceRain=100)), [WRONG])

    def test_fog_and_its_color(self):
        self.assertEqual(self.states("green mist", area(**CLEAR, SunFogAmount=14, SunFogColor=(60, 120, 64))), [THERE])
        self.assertEqual(self.states("green mist", area(**CLEAR, SunFogAmount=14, SunFogColor=(120, 120, 120))), [WRONG])
        self.assertEqual(self.states("fog", area(**HOUSE)), [WRONG])  # the black one of every house

    def test_the_time_of_day(self):
        self.assertEqual(self.states("a village at night", area(**NIGHT)), [THERE])
        self.assertEqual(self.states("a village at night", area(**CLEAR)), [WRONG])
        self.assertEqual(self.states("a harbor in the morning", area(**SUNSET)), [THERE])
        self.assertEqual(self.states("a harbor in the morning", area(**CLEAR)), [WRONG])
        self.assertEqual(self.states("a tavern at night", area(**HOUSE)), [demands.OPEN])  # the file says so of every house

    def test_light(self):
        self.assertEqual(self.states("a dark cave", area(**HOUSE)), [WRONG])
        self.assertEqual(self.states("a dark cave", area(**HOUSE | dict(MoonAmbientColor=(5, 5, 5), MoonDiffuseColor=(20, 20, 20)))), [THERE])
        self.assertEqual(self.states("blue light", area(**HOUSE)), [WRONG])
        self.assertEqual(self.states("blue light", area(lamps=[18, 0, 0], **HOUSE)), [THERE])
        self.assertEqual(self.states("torchlight", area(lamps=[30, 0, 0], **HOUSE | dict(MoonDiffuseColor=(20, 20, 20)))), [THERE])

    def test_darker_the_deeper_one_goes(self):
        """From one area to the next as one comes to them, or in the only one from its door on"""
        wish = "A mine. It gets darker the deeper one goes"
        self.assertEqual([(one.words, one.kind) for one in demands.heard(wish) if one.kind == "mood"], [("It gets darker the deeper one goes", "mood")])
        self.assertEqual([one.words for one in demands.heard("the deeper, the darker") if one.kind == "mood"], ["the deeper, the darker"])
        def level(light, tag, to, lamps=()):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString(tag), LinkedTo=gff.CExoString(to), X=gff.Float(0), Y=gff.Float(5))])
            gff.write(out, root, b"GIT ")
            return area(lamps, **HOUSE | dict(MoonDiffuseColor=(light, light, light), Width=len(lamps) or 1))["land.are"], out.getvalue()
        def state(*levels):
            start = io.BytesIO()
            gff.write(start, gff.Struct(0xFFFFFFFF, Mod_Entry_Area=gff.ResRef("land"), Mod_Entry_X=gff.Float(0), Mod_Entry_Y=gff.Float(5)), b"IFO ")
            files = {"module.ifo": start.getvalue(), **{f"{name}.{kind}": data for name, both in levels for kind, data in zip(("are", "git"), both)}}
            return [air.checks(one, files, tuple(name for name, _ in levels))[0] for one in demands.heard(wish) if one.kind == "mood"]
        self.assertEqual(state(("land", level(135, "up", "down")), ("below", level(20, "down", "up"))), [THERE])
        self.assertEqual(state(("land", level(135, "up", "down")), ("below", level(135, "down", "up"))), [WRONG])
        self.assertEqual(state(("land", level(20, "up", "down")), ("below", level(135, "down", "up"))), [WRONG])
        self.assertEqual(state(("land", level(135, "up", "out", [3, 3, 1, 0]))), [THERE])
        self.assertEqual(state(("land", level(135, "up", "out", [3, 0, 0, 3]))), [WRONG])

    def test_darker_in_the_second_of_two_levels(self):
        """The wish belongs to the lower level, so only that one was looked at: "as bright at the end as at the entrance" """
        def level(name, light, tag, to):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString(tag), LinkedTo=gff.CExoString(to), X=gff.Float(0), Y=gff.Float(5))])
            gff.write(out, root, b"GIT ")
            are = demands.opened(area((), **HOUSE | dict(MoonDiffuseColor=(light, light, light), Width=1))["land.are"])
            are["Name"] = creatures.text(name)
            made = io.BytesIO()
            gff.write(made, are, b"ARE ")
            return made.getvalue(), out.getvalue()
        start = io.BytesIO()
        gff.write(start, gff.Struct(0xFFFFFFFF, Mod_Entry_Area=gff.ResRef("above"), Mod_Entry_X=gff.Float(0), Mod_Entry_Y=gff.Float(5)), b"IFO ")
        one = next(one for one in demands.heard("A mine on two levels. Above: the entrance. Below: tunnels. It gets darker the deeper one goes") if one.kind == "mood")
        names = re.findall(r'area="([^"]+)"', one.how)
        self.assertEqual(len(names), 2, one.how)
        for light, state in ((20, THERE), (135, WRONG)):
            both = {"above": level(names[0], 135, "up", "down"), "below": level(names[1], light, "down", "up")}
            files = {"module.ifo": start.getvalue(), **{f"{name}.{kind}": data for name, two in both.items() for kind, data in zip(("are", "git"), two)}}
            self.assertEqual(air.checks(one, files, ("below",))[0], state)

    def test_wind_is_heard_too(self):
        """It moved the grass, and nobody heard it"""
        hows = {one.words: one.how for one in air.hears("A coast in rain, thunder and wind")}
        self.assertTrue(hows["wind"].endswith(', then make_sound(area="AREA", what="wind, everywhere")'))
        self.assertNotIn("make_sound", hows["thunder"])


if __name__ == "__main__":
    unittest.main()
