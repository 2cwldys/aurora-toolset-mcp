"""Tests of the library skies: what a sentence says about a sky, what is painted where, that one sees it from within, and skies over areas. In whole wishes a picture is only a mark of what it would show,
so it is the same on every computer and takes no time"""
import json
import math
import re
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aloft  # noqa: E402
import aurora_mcp  # noqa: E402
import brush  # noqa: E402
import demands  # noqa: E402
import dome  # noqa: E402
import heaven  # noqa: E402
import modeltext  # noqa: E402
import moods  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import skies  # noqa: E402
import test_smallgame  # noqa: E402
import trips  # noqa: E402
import viewpoint  # noqa: E402
from module_check import load_gff  # noqa: E402
from PIL import Image, ImageStat  # noqa: E402

GAMES = ("(None)", "Grass_Clear", "Grass_Storm", "Desert_Clear", "Winter_Clear", "Icy", "Black")  # the rows that the game has
OURS = 8  # where a sky of ours goes: row 7 is reserved by others, see claims.txt


def by_mark(sky, time, size=0):
    """In place of the painter: a color that is a mark of all that the picture would show"""
    rounded = lambda part: [rounded(one) for one in part] if isinstance(part, (tuple, list)) else round(part, 1) if isinstance(part, float) else part
    mark = zlib.crc32(repr((time, rounded(sky._replace(seed="")))).encode())
    return Image.new("RGB", (16, 16), (mark & 255, mark >> 8 & 255, mark >> 16 & 255)), brush.colored(sky, time)


def world():
    """The small game with a meadow and with skies of its own"""
    grass = {(x, y) for x in range(10) for y in range(10)}
    row = lambda n, name: f"{name} **** 1 " + " ".join([f"sky{part}_001" for part in ("da", "", "d", "n")] if n else ["****"] * 4)
    files = {"tmead.set": "\n".join(("[GENERAL]", "Name=TMEAD", "Interior=0", "Default=Grass", "Border=Grass", "Floor=Grass", "UnlocalizedName=Meadow", "HasHeightTransition=0", "[GRASS]", "Grass=0", "[TERRAIN TYPES]", "Count=1", "[TERRAIN0]", "Name=Grass",
                                     "[CROSSER TYPES]", "Count=0", "[PRIMARY RULES]", "Count=0", "[TILES]", "Count=1", "[GROUPS]", "Count=0", "[TILE0]", "Model=tmead_0", "Doors=0",
                                     *(f"{corner}=Grass\n{corner}Height=0" for corner in test_smallgame.CORNERS), *(f"{side}=" for side in test_smallgame.SIDES))).encode(),
             "tmead_0.mdl": test_smallgame.model("tmead_0", test_smallgame.mesh("grass", test_smallgame.squares(grass, 0), "keep_floor")), "tmead_0.wok": test_smallgame.walked("tmead_0", grass, set()),
             "skyboxes.2da": test_smallgame.table("LABEL STRING_REF CYCLICAL DAWN DAY DUSK NIGHT", *(row(n, name) for n, name in enumerate(GAMES))),
             **{f"sky{part}_001.mdl": test_smallgame.model(f"sky{part}_001", test_smallgame.mesh("cap", test_smallgame.square((-9, -9, 5), (-9, 9, 5), (9, 9, 5), (9, -9, 5)), "keep_water")) for part in ("da", "", "d", "n")}}
    return test_smallgame.world().with_files(files)._replace(instead=((brush, "painted", by_mark),))


def sky_of(text, time=""):
    """The one sky of a sentence, or that of a time"""
    it = heaven.understood(text)
    return it.faces[time or it.always or "day"]


class Words(unittest.TestCase):
    def test_what_hangs_there_and_when(self):
        it = heaven.understood("a red evening sky with two moons")
        self.assertEqual((it.always, [*it.faces], it.unused, it.known, it.timed), ("dusk", ["dusk"], [], True, True))
        self.assertEqual(([body.kind for body in it.faces["dusk"].bodies], it.faces["dusk"].color), (["moon", "moon"], heaven.COLORS["red"]))
        for text, always in (("a castle under a full moon", "night"), ("two moons over the sea", ""), ("the milky way", "night"), ("an eclipse", "day"), ("a comet", "night"), ("a stormy sky", ""), ("a red sunset", "dusk"), ("a pink dawn", "dawn"),
                             ("two moons with day and night", "")):
            self.assertEqual(heaven.understood(text).always, always, text)
        for text, kinds in (("three small moons", ["moon"] * 3), ("a huge blue planet with rings and a small moon", ["planet", "moon"]), ("a red sun", ["sun"]), ("two suns", ["sun"] * 2), ("a comet", ["comet"]), ("a solar eclipse", ["eclipse"]), ("the sun", []), ("no moons", [])):
            self.assertEqual([body.kind for body in sky_of(text).bodies], kinds, text)
        self.assertTrue(next(body for body in sky_of("a huge blue planet with rings and a small moon").bodies if body.kind == "planet").ring)

    def test_words_belong_to_the_next_thing(self):
        two = sky_of("two moons, one red and one blue").bodies
        self.assertEqual([body.color for body in two], [heaven.COLORS["red"], heaven.COLORS["blue"]])
        self.assertEqual({body.color for body in sky_of("two moons, both red").bodies}, {heaven.COLORS["red"]})
        mixed = sky_of("a green sky with torn black clouds and a yellow moon")
        self.assertEqual((mixed.color, mixed.cloud_color, mixed.clouds, mixed.bodies[0].color), (heaven.COLORS["green"], heaven.COLORS["black"], "broken", heaven.COLORS["yellow"]))
        self.assertEqual((sky_of("a dark forest under a clear night sky").light, sky_of("a dark night sky").light < 1), (1.0, True))  # the forest is dark, not the sky
        self.assertEqual({*heaven.understood("a red sky with purple elephants").unused}, {"purple", "elephants"})
        self.assertFalse(heaven.understood("xyzzy").known)

    def test_each_time_of_the_day_has_its_own(self):
        it = heaven.understood("by day blue with small clouds, by night full of stars with northern lights")
        self.assertEqual((it.always, it.faces["day"].clouds, it.faces["dawn"], bool(it.faces["night"].curtains), bool(it.faces["day"].curtains)), ("", "small", it.faces["day"], True, False))
        self.assertEqual(heaven.finest(it), "night")
        self.assertEqual(len(it.told), 2)
        rain = heaven.understood("a rainbow and two suns")
        self.assertEqual([(face.rainbow, len(face.bodies)) for face in rain.faces.values()], [(True, 2)] * 3 + [(False, 0)])  # by night there is neither

    def test_a_change_leaves_all_else(self):
        first = "a red evening sky with two moons"
        after = lambda change: sky_of(f"{first}; {change}")
        plain, more = sky_of(first), after("with three moons")
        self.assertEqual(more.bodies[:2], plain.bodies)  # they hang where they hung
        self.assertEqual((len(more.bodies), more.color, more.seed), (3, plain.color, plain.seed))
        self.assertEqual([len(after(change).bodies) for change in ("without the moons", "one more moon", "with a planet", "with one moon")], [0, 3, 3, 1])
        self.assertEqual([body.wide for body in after("the moons bigger").bodies], [body.wide * 1.4 for body in plain.bodies])
        for change, name, color in (("the clouds black", "cloud_color", "black"), ("the clouds darker", "cloud_color", "black"), ("the stars green", "star_color", "green"), ("the clouds are gold", "cloud_color", "gold")):
            self.assertEqual((getattr(after(change), name), after(change).color, after(change).light, after(change).clouds), (heaven.COLORS[color], plain.color, plain.light, plain.clouds), change)  # it was the sky that became black
        self.assertEqual([after(change).clouds for change in ("with clouds", "with black clouds", "without clouds")], ["broken", "broken", ""])
        self.assertEqual((sky_of("a night sky with clouds, red and gold").cloud_color, sky_of("a clear evening, the sea black").land_color), (None, heaven.COLORS["black"]))
        both = sky_of("clouds black as the night on a red evening")
        self.assertEqual((both.color, both.cloud_color, sky_of("clouds over a red moon").cloud_color), (heaven.COLORS["red"], heaven.COLORS["black"], None))
        self.assertLess(after("darker").light, 1)
        self.assertGreater(after("redder").strong, plain.strong)
        self.assertEqual(heaven.understood(f"{first}; by night").always, "night")
        both = heaven.understood(f"{first}; by night with northern lights")
        self.assertEqual((both.always, bool(both.faces["night"].curtains), both.faces["dusk"].curtains, len(both.faces["night"].bodies)), ("", True, (), 2))

    def test_a_castle_stands_beside_the_moon(self):
        sky = sky_of("a castle under a full moon")
        self.assertEqual(sky.land, "castle")
        self.assertGreater(abs(sky.heart - sky.bodies[0].there[0]), 9)
        west = sky_of("a castle in the west under a full moon")
        self.assertAlmostEqual(west.bodies[0].there[0], 270, delta=1)
        self.assertGreater(sky_of("a castle on the horizon under a full moon").bodies[0].there[1], 9)  # the castle is on the horizon, not the moon

    def test_the_land_of_an_area_is_around_it(self):
        for name, tileset, land in (("Old Harbor", "City", "sea"), ("Millbrook", "Rural", "hills"), ("Pass", "Rural Winter", "snowy mountains"), ("Market", "City Exterior", "town"), ("Ruin", "Desert", "desert"), ("Clearing", "Forest", "forest")):
            self.assertEqual(skies.around(name, tileset), land, name)
        self.assertTrue(heaven.understood("two moons", "snowy mountains").faces["day"].snowy)
        self.assertEqual(heaven.understood("two moons over the sea", "desert").faces["day"].land, "sea")  # what is said counts more

    def test_what_nobody_would_see_is_told(self):
        self.assertEqual(heaven.understood("a moon in the zenith").high, ["the moon"])
        self.assertEqual(heaven.understood("two moons").high, [])


class Orders(unittest.TestCase):
    HAD = "a red evening sky with two moons"

    def test_what_goes_on_from_the_sky_that_is_there(self):
        for what, words, number in (("another one", self.HAD, 2), ("with three moons", f"{self.HAD}; with three moons", 1), ("the same but darker", f"{self.HAD}; darker", 1), ("another one, with a castle", f"{self.HAD}; with a castle", 2),
                                    ("a blue sky", "a blue sky", 1), ("by day blue, by night red", "by day blue, by night red", 1), ("by night with stars", f"{self.HAD}; by night with stars", 1), ("another moon", f"{self.HAD}; another moon", 1)):
            self.assertEqual(skies.read(what, self.HAD)[:2], (words, number), what)
        self.assertEqual(skies.read("darker", f"{self.HAD}, sky 3")[:2], (f"{self.HAD}; darker", 3))
        self.assertEqual(skies.numbered(skies.titled(skies.Order(self.HAD, 3))), (self.HAD, 3))
        with self.assertRaisesRegex(ValueError, "Which sky.*Nothing was changed"):
            skies.read("another one")

    def test_what_is_only_shown_goes_on_in_one_sentence(self):
        for had, what, both in ((self.HAD, "darker", f"{self.HAD}; darker"), ("another one", "darker", "another one; darker"), (f"{self.HAD}, sky 2", "with a comet", f"{self.HAD}; with a comet, sky 2"), (self.HAD, "a green sky", "a green sky"), (self.HAD, "only the sky", f"{self.HAD}; only the sky")):
            self.assertEqual(skies.onward({"what": had, "area": "x"}, {"what": what, "area": "x"}), {"what": both, "area": "x"})
        self.assertEqual(skies.read("another one; another one; darker", self.HAD)[:2], (f"{self.HAD}; darker", 3))

    def test_the_games_own_and_none(self):
        self.assertEqual([skies.read(what, self.HAD, land).row for what, land in (("the game's own", "hills"), ("the game's own", "desert"), ("the game's own", "snowy mountains"), ("back to the game's own sky, a storm", "hills"), ("no sky", "hills"))], [1, 3, 4, 2, 0])
        for words, stays in (("a green sky, only the sky", ("light", "mist", "weather")), ("a green sky, keep the light", ("light",)), ("a green sky but leave its fog and the weather as they are", ("mist", "weather")), ("a green sky with light clouds", ())):
            self.assertEqual((skies.read(words).stays, skies.read(words).words[:11]), (stays, "a green sky"), words)
        self.assertEqual(skies.read("a green sky, but keep the light").words, "a green sky")


class Painting(unittest.TestCase):
    """Small pictures, for the painter reckons with shares of their size"""
    def painted(self, text, time="", size=512):
        it = heaven.understood(text)
        time = time or it.always or "day"
        return brush.painted(it.faces[time], time, size)[0], it.faces[time]

    def spot(self, picture, turn, up, wide=6):
        """The mean color of a small spot there"""
        x, y = brush.domes(picture.width).at(dome.way(turn, up))
        return ImageStat.Stat(picture.crop((round(x) - wide, round(y) - wide, round(x) + wide, round(y) + wide))).mean

    def test_a_moon_hangs_where_it_is_said_to_hang(self):
        picture, sky = self.painted("a full moon in a clear night sky")
        there = sky.bodies[0].there
        moon, beside = self.spot(picture, *there, 2), self.spot(picture, there[0] + 25, there[1], 2)
        self.assertGreater(sum(moon), 2 * sum(beside))
        dark = self.painted("a clear night sky; a full moon in the south", size=512)[0]
        self.assertGreater(sum(self.spot(dark, 180, sky.bodies[0].there[1], 3)), sum(self.spot(dark, 0, sky.bodies[0].there[1], 3)))

    def test_colors_and_hours(self):
        red, blue = (ImageStat.Stat(self.painted(f"a {color} sky without clouds by day", size=256)[0]).mean for color in ("red", "blue"))
        self.assertGreater(red[0], red[2] * 1.4)
        self.assertGreater(blue[2], blue[0] * 1.2)
        day, night, dark = (sum(ImageStat.Stat(self.painted(text, size=256)[0]).mean) for text in ("a clear day", "a clear night", "a dark clear day"))
        self.assertGreater(day, 3 * night)
        self.assertGreater(day, dark * 1.15)

    def test_what_is_black_stays_black(self):
        """Torn black clouds in a red sky came out violet: a color that is nearly black has a hue, too, and the sky took it over"""
        for sky, time in (("red evening", "dusk"), ("purple night", "night"), ("blue", "day")):
            black, usual = (brush.colored(sky_of(f"a {sky} sky with torn {word}clouds", time), time).cloud for word in ("black ", ""))
            self.assertTrue(all(max(color) - min(color) < 18 for color in black) and sum(map(sum, black)) < 0.7 * sum(map(sum, usual)), (sky, black, usual))

    def test_what_is_under_the_horizon_has_one_color(self):
        """There the ground of the area begins, and its fog has the same color"""
        picture, _ = self.painted("two moons over a castle", "dusk", 256)
        now = brush.colored(sky_of("two moons over a castle", "dusk"), "dusk")
        corners = [picture.getpixel(at) for at in ((3, 3), (252, 3), (3, 252), (252, 252))]
        self.assertTrue(all(abs(a - b) < 4 for corner in corners for a, b in zip(corner, now.mist)), corners)

    def test_every_land_and_every_weather_can_be_painted(self):
        for land in heaven.LAND:
            word = re.sub(r"\(.*", "", heaven.LAND[land].split("|")[0]).replace("?", "").replace("villages", "village")
            self.assertEqual(self.painted(f"a clear evening with the {word} on the horizon", size=128)[1].land, land, word)
        for clouds in ("a stormy sky with lightning", "a rainy sky", "a snowy sky", "ash in a red sky", "a misty morning", "thin clouds", "an eclipse", "northern lights", "falling stars", "the milky way", "a comet", "a rainbow", "a sickle moon", "a ringed planet"):
            picture = self.painted(clouds, size=128)[0]
            self.assertEqual((picture.size, picture.mode), ((128, 128), "RGB"), clouds)

    def test_the_same_words_give_the_same_sky(self):
        one, two, other = (self.painted(text, size=128)[0].tobytes() for text in ("a cloudy sky", "a cloudy sky", "a cloudy sky over the woods"))
        self.assertEqual(one, two)
        self.assertNotEqual(one, other)
        it = [heaven.understood("two moons", "hills", number).faces["day"].bodies for number in (1, 2)]
        self.assertNotEqual(*it)


class Domes(unittest.TestCase):
    def test_it_is_seen_from_within_and_each_spot_shows_its_part_of_the_picture(self):
        text = dome.model("sky_abc123_n", "two moons, \"over\" the sea", 341.6)
        self.assertEqual(int(viewpoint.BEST.search(text)[1]), 342)
        mesh = modeltext.read(text).nodes[1]
        self.assertEqual(mesh.values["bitmap"], ["sky_abc123_n"])
        verts, tverts, faces = (mesh.tables[name] for name in ("verts", "tverts", "faces"))
        page = brush.domes(256)
        for face in faces:
            a, b, c = (verts[int(n)] for n in face[:3])
            u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
            out = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
            self.assertLess(sum(o * m for o, m in zip(out, a)), 0)  # it looks to whoever stands in its middle
        for (x, y, z), (u, v, _) in zip(verts, tverts):
            if z > -dome.FAR * math.sin(math.radians(dome.BELOW - 0.5)):
                at = page.at([part / dome.FAR for part in (x, y, z)])
                self.assertAlmostEqual(u * 256, at[0], delta=0.6)
                self.assertAlmostEqual((1 - v) * 256, at[1], delta=0.6)

    def test_the_view_all_around(self):
        page = Image.new("RGB", (256, 256))
        x, y = brush.domes(256).at(dome.way(90, 20))
        page.paste((255, 0, 0), (round(x) - 3, round(y) - 3, round(x) + 3, round(y) + 3))
        around = dome.panorama(page, 90, (480, 120), 150)
        red = max((around.getpixel((x, y))[0], x, y) for x in range(0, 480, 4) for y in range(0, 120, 4))
        self.assertAlmostEqual(red[1], 240, delta=16)
        self.assertAlmostEqual(-5 + (120 - red[2]) * 150 / 480, 20, delta=5)


class Whole(unittest.TestCase):
    """Over areas, as a user has it"""
    def setUp(self):
        self.M = self.enterContext(paper.opened(world(), looks_first=True))

    def ask(self, tool, **values):
        return "\n".join(map(str, self.M.call(tool, **values)))

    def are(self, name="green"):
        return load_gff(self.M.files()[f"{name}.are"])[0]

    def scene(self, start="green"):
        """The scene of this area that was written last"""
        return json.loads(max((aurora_mcp.page.folder / "scenes").glob(f"{start}-*.json"), key=lambda path: path.stat().st_mtime_ns).read_text("utf-8"))

    def test_a_sky_is_shown_then_made_and_changed(self):
        self.ask("new_area", name="Green", tileset="tmead", width=4, height=4)
        self.ask("make_it", number=1, user_said="yes")
        text = self.ask("make_sky", what="a red evening sky with two moons", area="Green")
        self.assertIn("SHOWN ONLY", text)
        self.assertIn("there it is always evening", text)
        scene = self.scene()
        self.assertTrue(scene["fixed"] and scene["light"]["day"]["dome"].endswith(".glb"))
        self.assertEqual((scene["facts"][0][0], scene["facts"][0][4], scene["eye"][4]), ("All around", "wide", viewpoint.SKYWARD))
        self.assertEqual(int(self.are()["SkyBox"]), 1)  # nothing was made yet: that of every new area
        text = self.ask("make_sky", what="with three moons", area="Green")
        self.assertIn("1. sky a red evening sky with two moons, with three moons", text)  # still one step, and one sky
        self.ask("make_it", number=2, user_said="yes")
        are = self.are()
        self.assertEqual((int(are["SkyBox"]), int(are["DayNightCycle"]), int(are["IsNight"])), (OURS, 0, 0))
        now = brush.colored(sky_of("a red evening sky with two moons"), "dusk")
        self.assertEqual(int(are["SunDiffuseColor"]), moods.packed(now.light))
        self.assertEqual(int(are["SunFogColor"]), moods.packed(now.mist))
        table = skies.bench.table_for("my_things", "skyboxes")
        self.assertEqual(table.rows[len(GAMES)][table.column("LABEL")], "a red evening sky with two moons; with three moons")
        files = {name for name in aurora_mcp.hakbox.all_names("my_things") if name.startswith("sky_")}
        self.assertEqual(len(files), 2, files)  # one picture and its dome
        self.assertEqual({str(table.rows[len(GAMES)][table.column(time)]) for time in ("DAWN", "DAY", "DUSK", "NIGHT")}, {min(files)[:-4]})

    def test_by_day_and_by_night(self):
        self.ask("new_area", name="Green", tileset="tmead", width=4, height=4)
        text = self.ask("make_sky", what="by day blue with small clouds, by night northern lights", area="Green")
        self.assertIn("northern lights", text)
        scene = self.scene()
        self.assertEqual((scene["begin"], [fact[0] for fact in scene["facts"]]), ("night", ["In the morning", "By day", "In the evening", "By night"]))
        self.assertEqual(len({scene["light"][time]["dome"] for time in ("day", "dusk", "night")}), 3)
        self.ask("make_it", number=1, user_said="yes")
        are = self.are()
        self.assertEqual(int(are["DayNightCycle"]), 1)
        self.assertNotEqual(int(are["SunDiffuseColor"]), int(are["MoonDiffuseColor"]))

    def test_words_for_a_new_area(self):
        """What the game has no sky for goes to the painter, all else stays with the mood"""
        text = self.ask("new_area", name="Green", tileset="tmead", width=4, height=4, mood="two red moons, birds")
        self.assertIn("Library skies took 'two red moons', with make_sky", text)
        self.assertIn("background sound", text)
        self.ask("make_it", number=1, user_said="yes")
        self.assertEqual(int(self.are()["SkyBox"]), OURS)

    def test_the_weather_comes_with_the_sky(self):
        self.ask("new_area", name="Green", tileset="tmead", width=4, height=4)
        self.assertIn("rain 100 %, lightning 50 %", self.ask("make_sky", what="a storm with lightning over the sea", area="Green"))
        self.ask("make_it", number=1, user_said="yes")
        self.assertEqual([int(self.are().get(name, 0)) for name in skies.FALLS], [100, 0, 50, 2])
        self.assertIn("It still rains or snows in Green", self.ask("make_sky", what="two red moons", area="Green"))  # the words say nothing about it
        self.assertNotIn("%", self.ask("make_sky", what="a clear green sky", area="Green"))
        self.ask("make_it", number=2, user_said="yes")
        self.assertEqual([int(self.are().get(name, 0)) for name in skies.FALLS], [0] * 4)

    def test_a_light_that_was_said_stays(self):
        """"A green sky with two moons, dim light" got the light of the sky, and nobody told that the other words were lost"""
        light = lambda: [int(self.are()[name]) for name in ("SunDiffuseColor", "MoonDiffuseColor", "MoonAmbientColor")]
        self.assertIn("with the mist that belongs to it, and there it is always night. The light stays as it was.", self.ask("new_area", name="Green", tileset="tmead", width=4, height=4, mood="a green night sky with two moons, red light, crickets"))
        self.ask("make_it", number=1, user_said="yes")
        said = moods.mood("red light", True).fields
        self.assertEqual((light(), int(self.are()["IsNight"]), int(self.are()["SkyBox"])), ([said[name] for name in ("SunDiffuseColor", "MoonDiffuseColor", "MoonAmbientColor")], 1, OURS))
        self.assertIn("with the light and the mist that belong to it", self.ask("make_sky", what="darker", area="Green"))
        self.ask("make_it", number=2, user_said="yes")
        self.assertNotEqual(light()[1], said["MoonDiffuseColor"])
        self.assertEqual([aloft.lit(words) for words in ("dim light", "crickets, candle light", "warm light", "rain", "lightning", "")], [True, True, False, False, False, False])

    def test_only_the_sky_and_back_again(self):
        self.ask("new_area", name="Green", tileset="tmead", width=4, height=4)
        self.ask("make_it", number=1, user_said="yes")
        before = self.are()
        self.ask("make_sky", what="a green evening sky, only the sky", area="Green")
        self.ask("make_it", number=2, user_said="yes")
        after = self.are()
        self.assertEqual({name for name in {*before, *after} if str(before.get(name, 0)) != str(after.get(name, 0))} - {"Version"}, {"SkyBox"})
        text = self.ask("make_sky", what="the game's own, a storm", area="Green")
        self.assertIn("Grass_Storm of the game", text)
        self.assertIn("No longer over any area here: 'a green evening sky'", text)
        self.ask("make_it", number=3, user_said="yes")
        self.assertEqual(int(self.are()["SkyBox"]), 2)
        self.assertIn("no sky", self.ask("make_sky", what="no sky", area="Green"))

    def test_inside_nobody_sees_it(self):
        self.ask("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty chamber")
        self.ask("new_area", name="Green", tileset="tmead", width=4, height=4)
        with self.assertRaisesRegex(Exception, "Hall: nobody sees a sky in there. Nothing was changed"):
            self.ask("make_sky", what="two moons", area="Hall")
        self.assertIn("Without a sky, for they are inside: Hall", self.ask("make_sky", what="two moons", area="everywhere"))

    def test_without_an_area_it_is_only_painted(self):
        text = self.ask("make_sky", what="a storm over the harbor")
        self.assertIn("No area has it yet", text)
        scene = self.scene("make_sky")
        self.assertTrue(scene["light"]["night"]["dome"] and scene["things"])
        with self.assertRaisesRegex(Exception, "says nothing about a sky.*Nothing was changed"):
            self.ask("make_sky", what="xyzzy")


class Wishes(unittest.TestCase):
    def test_what_only_a_painted_sky_can_show(self):
        for words, part in (("a red evening sky with two moons", "a red evening sky with two moons"), ("warm light and a green sky", "a green sky"), ("a clear sky", None), ("a full moon", None), ("a blue sky", None), ("a storm over the harbor", None), ("moonlit", None),
                            ("a blood moon", "a blood moon"), ("a temple of the moon goddess", None), ("a moon elf with a red cloak", None), ("a starry night with a comet", "a starry night with a comet"), ("a castle on the horizon", "a castle on the horizon"),
                            ("an evening sky over the harbor", "an evening sky"), ("a sky at dusk", "a sky at dusk"), ("a harbor at sunset", None), ("a starry night", None)):
            hit = aloft.of(words)
            self.assertEqual(hit and hit[0], part, words)
        self.assertEqual(aloft.heard(["a dark red sky", "with a castle on the horizon"], {"area": "Green"}), {"what": "a dark red sky, a castle on the horizon", "area": "Green"})
        self.assertIsNone(aloft.heard(["warm light"], {"area": "Green"}))
        where = shelf.Where({"area": "Green"})
        where.tool = "place"
        self.assertIsNone(aloft.heard(["a painting of two moons"], where))

    def test_moons_are_no_things_to_be_built(self):
        """Without this a wish would have two moons among what is still missing, whatever hangs in the sky"""
        wish = "a village with a tavern under a red evening sky with two moons and a well"
        found = [one for one in demands.heard(wish) if "moon" in one.words]
        self.assertEqual([(one.words, one.kind) for one in found], [("a red evening sky with two moons", "mood")])
        self.assertIn('make_sky(what="a red evening sky with two moons"', found[0].how)


class Library(unittest.TestCase):
    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("skies"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("skies"), [])


if __name__ == "__main__":
    unittest.main()
