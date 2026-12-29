"""Tests of what is heard in an area: which music, background and sounds a page gets, that the page unpacks a sound of the game to the same numbers as we do, and how loud something is from where"""
import array
import json
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402
import earshot  # noqa: E402
import gamesounds  # noqa: E402
import hearing  # noqa: E402
import scenes  # noqa: E402
import wavebox  # noqa: E402
from module_check import packed  # noqa: E402
from nwn import gff  # noqa: E402

PAGE = Path(__file__).resolve().parents[1] / "previewer/page/earshot.js"
TABLE = lambda *rows: ("2DA V2.0\r\n\r\n Description Resource DisplayName\r\n" + "".join(f"{n} {row}\r\n" for n, row in enumerate(rows))).encode()


def tone(many=400):
    return wavebox.written(wavebox.Sound(8000, array.array("h", (((n % 40) - 20) * 500 for n in range(many)))))


def as_the_game_packs(channels, blocks=3, block=36, seed=7):
    """A .wav in IMA ADPCM, of numbers by chance: each of them is a step up or down"""
    chance = random.Random(seed)
    body = b"".join(b"".join(struct.pack("<hBB", chance.randint(-9000, 9000), chance.randint(0, 88), 0) for _ in range(channels)) + chance.randbytes((block - 4) * channels) for _ in range(blocks))
    head = struct.pack("<HHIIHHHH", 17, channels, 8000, 8000, block * channels, 4, 2, (block - 4) * 2 + 1)
    return b"RIFF" + struct.pack("<I", 36 + len(head) + len(body)) + b"WAVEfmt " + struct.pack("<I", len(head)) + head + b"data" + struct.pack("<I", len(body)) + body


def sound(**more):
    fields = {"Tag": gff.CExoString("BIRDS"), "Sounds": gff.List([gff.Struct(0, Sound=gff.ResRef(one)) for one in more.pop("files", ("tweet", "chirp"))]), "Active": 1, "Positional": 1, "MinDistance": 2.0, "MaxDistance": 20.0,
              "Volume": 127, "Times": 3, "Hours": 0, "Looping": 0, "Continuous": 1, "Random": 1, "RandomPosition": 0, "RandomRangeX": 0.0, "RandomRangeY": 0.0, "Interval": 9000, "IntervalVrtn": 3000,
              "XPosition": 10.0, "YPosition": 12.0, "ZPosition": 0.5}
    return fields | more


class InAnArea(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.files = {"ambientmusic.2da": TABLE("**** **** ****", "**** mus_inn The_Inn", "**** mus_gone Gone"), "ambientsound.2da": TABLE("**** **** ****", "**** al_rain ****"),
                      **{f"{name}.wav": tone(many) for name, many in (("mus_inn", 900), ("al_rain", 700), ("tweet", 300), ("chirp", 200))}}
        self.on = scenes.Stage(self.folder, [], self.files, {})

    def area(self, *sounds, **more):
        return earshot.of_area(self.on, {"SoundList": sounds, "AreaProperties": more})

    def test_its_music_and_its_background_by_day_and_by_night(self):
        its = self.area(MusicDay=1, MusicNight=2, AmbientSndDay=0, AmbientSndNight=1, AmbientSndDayVol=0, AmbientSndNitVol=127, MusicDelay=90000)
        self.assertEqual((its["day"]["music"][0], its["day"]["around"], its["wait"]), ("The Inn", None, 90))
        self.assertEqual((its["night"]["music"], its["night"]["around"][0], its["night"]["loud"]), (None, "al_rain", 1), "a file that nobody has is silence, and what has no name is called as its file")
        self.assertTrue((self.folder / its["day"]["music"][1]).is_file())

    def test_a_sound_with_its_place_and_its_reach(self):
        one, = self.area(sound())["placed"]
        self.assertEqual({name: one[name] for name in ("name", "at", "when", "loud", "everywhere", "near", "far", "loops", "again", "mixed", "wait", "strays")},
                         {"name": "BIRDS", "at": [10, 12, 0.5], "when": ["day", "night"], "loud": 1, "everywhere": False, "near": 2, "far": 20, "loops": False, "again": True, "mixed": True, "wait": [9, 3], "strays": [0, 0]})
        self.assertEqual(len(one["files"]), 2)

    def test_what_is_never_heard_is_left_out(self):
        self.assertIsNone(self.area())
        self.assertIsNone(self.area(sound(Active=0), sound(files=("nobody_has_it",)), sound(Times=0, Hours=0)))

    def test_hours_belong_to_the_day_or_to_the_night(self):
        for fields, when in (({"Times": 1}, ["day"]), ({"Times": 2}, ["night"]), ({"Times": 0, "Hours": 1 << 12}, ["day"]), ({"Times": 0, "Hours": 1 << 3}, ["night"]), ({"Times": 0, "Hours": 1 << 5 | 1 << 6}, ["day", "night"])):
            self.assertEqual(earshot.times_of(fields), when, fields)

    def test_the_farthest_reach_comes_first_and_there_is_an_end(self):
        those = self.area(*[sound(MaxDistance=float(n + 1)) for n in range(earshot.MOST + 5)], sound(Positional=0))["placed"]
        self.assertEqual((len(those), those[0]["everywhere"], those[1]["far"]), (earshot.MOST, True, earshot.MOST + 5))

    def test_where_it_is_always_night_only_the_night_is_heard(self):
        given = {"SoundList": [sound(Times=1, Tag="LARK"), sound(Times=2, Tag="OWL")], "AreaProperties": {"MusicDay": 1, "AmbientSndNight": 1, "AmbientSndNitVol": 127}}
        for are, heard, birds in (({"DayNightCycle": 0, "IsNight": 1}, ["al_rain", "al_rain"], ["OWL"]), ({"DayNightCycle": 0, "IsNight": 0}, ["The Inn", "The Inn"], ["LARK"]), ({"DayNightCycle": 1}, ["The Inn", "al_rain"], ["LARK", "OWL"])):
            its = earshot.of_area(self.on, given, are)
            self.assertEqual(([(its[time]["music"] or its[time]["around"])[0] for time in ("day", "night")], [one["name"] for one in its["placed"]]), (heard, birds), are)

    def test_who_has_no_ears_reads_it(self):
        its = self.area(sound(), sound(Positional=0, Times=2), MusicDay=1, MusicNight=1, AmbientSndNight=1, AmbientSndNitVol=60)
        self.assertEqual(earshot.told(its), "Heard in it: by day the music The Inn, by night the music The Inn and al_rain in the background. Besides: BIRDS everywhere (by night); BIRDS at 10, 12, up to 20 m. "
                                            'The user hears all of it with "Hear it" below the picture of the area.')
        self.assertIn("the music The Inn, by day and by night. The user", earshot.told(self.area(MusicDay=1, MusicNight=1)))
        self.assertIn("Nothing at all", earshot.told(self.area()))

    def test_the_window_asks_for_it_by_the_name_of_the_area(self):
        self.on.own["hall.git"] = packed(gff.Struct(0xFFFFFFFF, AreaProperties=gff.Struct(100, MusicDay=gff.Int(1)), SoundList=gff.List([])), b"GIT ")
        self.assertEqual(hearing.of("area:hall", self.on)["day"]["music"][0], "The Inn")
        self.on.own["hall.git"] = packed(gff.Struct(0xFFFFFFFF, SoundList=gff.List([])), b"GIT ")
        self.assertEqual(hearing.of("area:hall", self.on), {})

    def test_one_thing_that_is_heard_once(self):
        voice = gamesounds.write_set({34: ("tweet", 0), 42: ("chirp", 0)})
        noises = "2DA V2.0\r\n\r\n Label Opened Closed Destroyed Used Locked\r\n0 wood tweet chirp **** **** mus_inn\r\n1 stone chirp **** **** tweet ****\r\n".encode()
        looks = lambda *rows: ("2DA V2.0\r\n\r\n Label SoundAppType\r\n" + "".join(f"{n} a {row}\r\n" for n, row in enumerate(rows))).encode()
        self.files.update({"soundset.2da": b"2DA V2.0\r\n\r\n Label Resref\r\n0 Hulda zz_hulda\r\n", "zz_hulda.ssf": voice, "placeableobjsnds.2da": noises, "genericdoors.2da": looks("****", 0), "doortypes.2da": looks("****", 1),
                           "placeables.2da": looks(1)})
        those = {"Creature List": [gff.Struct(4, SoundSetFile=gff.Word(0))], "Placeable List": [gff.Struct(9, Appearance=gff.Dword(0))],
                 "Door List": [gff.Struct(8, Appearance=gff.Dword(0), GenericType_New=gff.Dword(1)), gff.Struct(8, Appearance=gff.Dword(1), GenericType_New=gff.Dword(0)), gff.Struct(8, Appearance=gff.Dword(0), GenericType=gff.Byte(0))]}
        self.on.own["hall.git"] = packed(gff.Struct(0xFFFFFFFF, **{name: gff.List(some) for name, some in those.items()}), b"GIT ")
        file = lambda name: self.on.sound(self.files[f"{name}.wav"])
        for key, heard in (("creature/0~34", "tweet"), ("creature/0~42", "chirp"), ("creature/0~7", ""), ("door/0~opens", "tweet"), ("door/0~closes", "chirp"), ("door/0~locked", "mus_inn"), ("door/1~opens", "chirp"), ("door/1~closes", ""),
                           ("door/2~opens", ""), ("door/0~34", ""), ("placeable/0~used", "tweet"), ("placeable/0~opens", "chirp")):
            self.assertEqual([files for _, files in hearing.of(f"thing:hall/{key}", self.on)], [[file(heard)]] if heard else [], key)
        self.assertEqual([what for what, _ in hearing.of("thing:hall/door/0", self.on)], ["Opens", "Closes", "Locked"])
        with self.assertRaisesRegex(ValueError, "nothing to hear"):
            hearing.of("thing:hall/door/9~opens", self.on)

    def test_a_packed_sound_goes_to_the_page_as_it_is(self):
        self.files["tweet.wav"] = data = as_the_game_packs(1)
        one, = self.area(sound(files=("tweet",)))["placed"]
        self.assertEqual((self.folder / one["files"][0]).read_bytes(), data)
        self.assertNotEqual((self.folder / self.on.sound(data)).read_bytes(), data, "for all others it is unpacked here")


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class OnThePage(unittest.TestCase):
    def page(self, asks, *more):
        """asks: what is worked out with the page's own functions"""
        text = PAGE.read_text("utf-8").replace("export ", "")
        got = subprocess.run([shutil.which("node"), "-e", f"{text}\nconst given = JSON.parse(process.argv[1]);\nconsole.log(JSON.stringify({asks}));", json.dumps(more)], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.stderr, "")
        return json.loads(got.stdout)

    def test_it_unpacks_to_the_same_numbers(self):
        for channels in (1, 2):
            with self.subTest(channels=channels):
                data = as_the_game_packs(channels)
                rate, lanes = wavebox.lanes_of(data)
                its = self.page("(({ rate, lanes }) => ({ rate, lanes: lanes.map((lane) => [...lane].map((one) => Math.round(one * 32768))) }))(unpacked(Uint8Array.from(given[0]).buffer))", [*data])
                self.assertEqual((its["rate"], its["lanes"]), (rate, [[*lane] for lane in lanes]))

    def test_any_other_file_is_left_to_the_browser(self):
        self.assertEqual(self.page("given.map((one) => unpacked(Uint8Array.from(one).buffer))", [*tone()], [*b"ID3" + bytes(80)], [*b"RIFF"]), [None, None, None])

    def test_the_nearer_the_louder(self):
        birds = {"loud": 0.8, "everywhere": False, "near": 2, "far": 20}
        got = self.page("given[1].map((away) => loud(given[0], away))", birds, [0, 2, 4, 10, 16, 19, 20, 50])
        self.assertEqual((got[:3], got[-2:]), ([0.8, 0.8, 0.4], [0, 0]))
        self.assertEqual(got, sorted(got, reverse=True))
        self.assertEqual(self.page("loud({ ...given[0], everywhere: true }, 500)", birds), 0.8)

    def test_it_is_heard_from_the_side_on_which_it_lies(self):
        east, west, here, behind = self.page("[[9, 0], [-9, 0], [0.2, 0], [0, -9]].map((way) => side(way, [1, 0]))")
        self.assertEqual((round(east, 2), round(west, 2), here, abs(behind)), (0.8, -0.8, 0, 0))
        self.assertEqual(self.page("['work', 'day', 'dusk', 'night', 'torch'].map(timeOf)"), ["day", "day", "night", "night", "night"])


if __name__ == "__main__":
    unittest.main()
