"""Tests of the library music: what kind of tune words mean, that what is written can be sung and played, the file that the game wants, and tunes in areas. Of each tune only a mark of its notes is kept in the
module here, so it is the same on every computer, and nothing has to write an .mp3"""
import array
import cmath
import math
import re
import sys
import unittest
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import composer  # noqa: E402
import demands  # noqa: E402
import hoped  # noqa: E402
import instruments  # noqa: E402
import musical  # noqa: E402
import paper  # noqa: E402
import playing  # noqa: E402
import sheet  # noqa: E402
import shelving  # noqa: E402
import styles  # noqa: E402
import test_smallgame  # noqa: E402
import tracks  # noqa: E402
import trips  # noqa: E402
import wavebox  # noqa: E402
from module_check import load_gff  # noqa: E402
from PIL import Image  # noqa: E402

FRAME = b"\xff\xfb\x90\x00" + bytes(413)  # a fortieth of a second with 128 kbit


def by_mark(tune):
    """In place of the sound: a mark of its notes, and as long as the tune"""
    mark = zlib.crc32(repr([(part, [(round(note.start, 1), note.kind, note.pitch, note.loud) for note in notes]) for part, notes in tune.notes.items()]).encode())
    lane = array.array("h", [mark >> 17, mark & 32767, *[0] * int(tune.seconds)])
    return lane, lane


def by_frames(rate, lanes):
    """In place of the writer for .mp3: a frame for each second, the first with the mark"""
    return FRAME[:4] + lanes[0][:2].tobytes() + FRAME[8:] + FRAME * max(3, len(lanes[0]) - 3)


def hertz_of(values, rate=44100):
    """Of one plain tone: how often it goes up through the middle"""
    ups = [n + values[n] / (values[n] - values[n + 1]) for n in range(len(values) - 1) if values[n] < 0 <= values[n + 1]]
    return (len(ups) - 1) * rate / (ups[-1] - ups[0])


def world():
    """The small game, where a tune is only its notes"""
    return test_smallgame.world()._replace(instead=((composer, "played", by_mark), (tracks, "mp3", by_frames)))


class Words(unittest.TestCase):
    def setUp(self):
        for where, what, new in ((composer, "played", by_mark), (tracks, "mp3", by_frames)):
            self.enterContext(mock.patch.object(where, what, new))

    def test_what_kind_of_tune_is_meant(self):
        style = lambda words: styles.understood(words).style
        for words, lead, drums in (("a merry tavern dance with a fiddle and a drum", "fiddle", True), ("a quiet lute", "lute", None), ("harp music", "harp", False), ("a flute alone", "flute", False)):
            its = style(words)
            self.assertEqual(its.lead, lead, words)
            if drums is not None:
                self.assertEqual(bool(its.drums), drums, words)
        self.assertGreater(style("a fast tavern dance").beats, style("a slow tavern dance").beats)
        self.assertNotEqual(style("a sad tavern song").mode, style("a merry tavern song").mode)
        for words, mode in (("a slow waltz", "major"), ("a waltz in the haunted manor", style("a haunted manor").mode), ("a waltz for the king", style("a king").mode)):  # it goes like a waltz, and sounds like the place
            self.assertEqual((style(words).meter, style(words).beat, style(words).mode), ("3/4", "waltz", mode), words)
        self.assertEqual((style("a court dance").called, style("the king's dance").called), (style("a king").called,) * 2)  # a tavern dances otherwise
        self.assertEqual(style("a village dance").called, style("a tavern").called)
        self.assertEqual((style("a dwarven song with war drums").called, style("a dwarven song with war drums").drums), (style("a dwarven hall").called, "war"))  # they are drums, and no war
        self.assertEqual((style("war drums").called, style("a war").called, styles.understood("war drums").when), (style("a battle").called,) * 2 + (("battle",),))
        self.assertTrue(all(composer.CALLED.get(row.drums, row.drums) not in ("dum", "tek", "ka", "war", "tabor") for _, row in styles.STYLES))  # the user reads who plays
        self.assertEqual(styles.understood("a song about zeppelins").unused, ["zeppelins"])
        self.assertFalse(styles.understood("something").known)
        for words, seconds in (("two minutes long", 120), ("a dance of 40 seconds", 40), ("a dance", None)):
            self.assertEqual(styles.understood(words).seconds, seconds, words)

    def test_the_place_helps_where_the_words_say_no_kind(self):
        kind = lambda *words: styles.understood(*words).style.called
        self.assertEqual(kind("slow organ music", "Deep Crypt"), kind("a crypt"))
        self.assertEqual(kind("a merry dance", "Deep Crypt"), kind("a merry dance"))
        self.assertEqual(kind("a harp", "Room 7"), kind("a harp"))
        orders = playing.read("battle: horns and drums")
        self.assertIn("battle music", playing.played(orders[0])[0].about)
        self.assertEqual(playing.read("battle: horns and drums")[0].when, ("battle",))

    def test_lines_and_what_changes_a_tune(self):
        has = {"day": "a merry dance", "night": "a merry dance", "battle": None}
        for what, playing_now, wanted in (
                ("a merry dance", {}, [("a merry dance", 1, ("day", "night"))]),
                ("by day: a merry dance\nby night: a quiet lute", {}, [("a merry dance", 1, ("day",)), ("a quiet lute", 1, ("night",))]),
                ("a merry dance\nby night: a quiet lute", {}, [("a merry dance", 1, ("day",)), ("a quiet lute", 1, ("night",))]),
                ("battle: war drums; at night: a harp", {}, [("war drums", 1, ("battle",)), ("a harp", 1, ("night",))]),
                ("slower", has, [("a merry dance, slower", 1, ("day", "night"))]), ("another one", has, [("a merry dance", 2, ("day", "night"))]), ("tune 7", has, [("a merry dance", 7, ("day", "night"))]),
                ("a bit slower, with a flute", has, [("a merry dance, a bit slower, with a flute", 1, ("day", "night"))]), ("by night: slower", has, [("a merry dance, slower", 1, ("night",))]),
                ("another merry dance", {}, [("merry dance", 2, ("day", "night"))])):
            self.assertEqual([order[:3] for order in playing.read(what, playing_now)], wanted, what)
        self.assertEqual([order.pause for what in ("a harp, without a pause", "a harp, with a pause of 2 minutes", "a harp") for order in playing.read(what)], [0, 120, None])
        for what, name, when in ((r'by night: "C:\my music\Old_Inn.mp3"', r"C:\my music\Old_Inn.mp3", ("night",)), ("play inn.mp3 by night", "inn.mp3", ("night",)), ("tunes/inn.mp3", r"tunes\inn.mp3", ("day", "night")),
                                 ('"The Old Inn.wav" in a fight', "The Old Inn.wav", ("battle",))):
            order, = playing.read(what)
            self.assertEqual((str(order.file), order.when), (name, when), what)
        self.assertEqual(order.words, "The Old Inn")
        for what in ("", " ;\n", "by night: ", "by night", "the same"):
            with self.assertRaisesRegex(ValueError, "Say what kind of music"):
                playing.read(what)

    def test_several_times_in_one_sentence(self):
        """Nobody writes a line for each. A time belongs to the words behind it or before it, and what names no time gets what is left"""
        d, n, f, every = ("day",), ("night",), ("battle",), ("day", "night")
        for what, wanted in (
                ("by day a merry dance, by night a quiet lute, and war drums in a fight", [("a merry dance", d), ("a quiet lute", n), ("war drums", f)]),
                ("a merry dance with a fiddle and a drum by day, and a lute by night", [("a merry dance with a fiddle and a drum", d), ("a lute", n)]),
                ("a dance with a fiddle, a flute, and a drum by day, and by night, a lute", [("a dance with a fiddle, a flute, and a drum", d), ("a lute", n)]),
                ("by day and by night a merry dance, in a fight war drums", [("a merry dance", every), ("war drums", f)]), ("a hymn day and night, battle music with horns and drums", [("a hymn", every), ("battle music with horns and drums", f)]),
                ("day: a merry dance, night: a quiet lute, battle: war drums", [("a merry dance", d), ("a quiet lute", n), ("war drums", f)]),
                ("a merry dance, and by night a lute", [("a merry dance", d), ("a lute", n)]), ("a merry dance with a fiddle, a lute by night", [("a merry dance with a fiddle", d), ("a lute", n)]),
                ("slow and sad by day, merry by night", [("slow and sad", d), ("merry", n)]), ("a fiddle and a lute by night", [("a fiddle and a lute", n)]), ("a merry dance, by day, a lute, by night", [("a merry dance", d), ("a lute", n)]),
                ("a sad, slow lute, and a harp", [("a sad, slow lute, and a harp", every)]), ("a song for the night watch", [("a song for the night watch", every)]), ("music by night", [("music by night", n)]),
                ("a harp by night and when they fight", [("a harp", n), ("a harp", f)]), ("by day a dance, by night the same, but slower", [("a dance", d), ("a dance, slower", n)]),
                ("a harp by night, and in a fight the same", [("a harp", n), ("a harp", f)]), ("the game's own, a tavern, by day, a harp by night", [("the game's own, a tavern", d), ("a harp", n)])):
            self.assertEqual([(order.words, order.when) for order in playing.read(what)], wanted, what)
        self.assertEqual([order[:3] for order in playing.read("slower by night", {"day": "a dance", "night": "a harp, tune 2"})], [("a harp, slower", 2, n)])
        self.assertEqual([order.pause for order in playing.read("a harp by night, without a pause")], [0])
        for what in (r'by night "C:\my music\Day and Night.mp3", by day C:/by night/A, B.mp3', r'"C:\my music\Day and Night.mp3" by night, C:/by night/A, B.mp3 by day'):
            self.assertEqual([(order.file.name, order.when) for order in playing.read(what)], [("Day and Night.mp3", n), ("A, B.mp3", d)], what)

    def test_nights_are_quieter(self):
        """A lute in a tavern is a dance by day. By night only what sounds lively by itself is one"""
        kind = lambda *words: styles.understood(*words).style.called
        dance, quiet, dark = kind("a dance"), kind("a lullaby"), kind("a crypt")
        for words, place, wanted in (("a lute", "Old Inn", dance), ("a lute", "Old Inn by night", quiet), ("a merry lute", "Old Inn by night", dance), ("a dance", "Old Inn by night", dance), ("a lute", "Deep Crypt by night", dark),
                                     ("a lute", " by night", quiet)):
            self.assertEqual(kind(words, place), wanted, (words, place))

    def test_only_an_own_one_has_to_be_made(self):
        """All other words choose one of the game's, as before"""
        for words, own in (("with merry lute music", True), ("music of its own", True), ("a new song", True), ("tavern music", False), ("no music", False), ("with a fiddle on the wall", False), ("quiet music by night", False), ("played by a fiddle and a drum", True), ("played by children", False),
                           ("a quiet lute of its own", True), ("a waltz of its own", True), ("a waltz", False),
                           ("a quiet harp by night", True), ("by night: a harp", True), ("a quiet harp", False), ("a bard with a lute by night", False), ("by night a bard", False), ("by day a court dance with a harpsichord", True), ("a merry dance by day", True),
                           ("the villagers dance by night", False), ("inn.mp3 by night", True), ("tavern music by day", False), ("and war drums in a fight", True)):
            self.assertEqual(musical.is_own(words), own, words)

    def test_a_wish_that_asks_for_it(self):
        for wish, heard in (("A tavern with merry music of its own, played by a fiddle and a drum, and an innkeeper", ["merry music of its own, played by a fiddle and a drum"]), ("A tavern where a bard plays merry lute music", []),
                            ("A tavern with a music box", []), ("A crypt with organ music by night", ["organ music by night"]), ("A ballroom with a waltz of its own and six dancers", ["a waltz of its own"]),
                            ("A tavern with merry lute music by day and a quiet harp by night, and a cat", ["merry lute music by day and a quiet harp by night"]), ("A tavern with fiddle music by day, by night the guards sleep", ["fiddle music by day"]),
                            ("An inn with its own music: by day a merry dance, by night a lute, and war drums in a fight. A cat", ["its own music: by day a merry dance, by night a lute, and war drums in a fight"])):
            found = hoped.hears(wish)
            self.assertEqual([one.words for one in found], heard, wish)
            for one in found:
                self.assertTrue(one.how.startswith("make_music("), one.how)
        self.assertNotIn("thing", {one.kind for one in demands.heard("A tavern with merry lute music by day and a quiet harp by night")})  # nobody has to build a harp
        self.assertEqual([(order.words, order.when) for order in playing.read(heard[0])], [("a merry dance", ("day",)), ("a lute", ("night",)), ("war drums", ("battle",))])
        self.assertEqual(playing.read("by night sad harp music plays")[0].words, "sad harp music")


class Tunes(unittest.TestCase):
    def test_the_same_words_are_the_same_tune(self):
        notes = lambda *how: composer.composed(*how)[0].notes
        self.assertEqual(notes("a sad harp", 1, 20), notes("a sad harp", 1, 20))
        self.assertNotEqual(notes("a sad harp", 1, 20), notes("a sad harp", 2, 20))

    def test_every_kind_can_be_played(self):
        """Each has a melody within the reach of who plays it, no note outside the tune, and about the length that was wished"""
        for words in ("a merry tavern dance", "a battle", "a march", "a crypt", "a temple", "a royal feast", "a deep forest", "a lullaby", "a harbor", "a desert market", "a sad funeral", "a cave", "a village fair", "a slow waltz"):
            tune, _ = composer.composed(words, 3, 30)
            self.assertTrue(20 <= tune.seconds <= 45, (words, tune.seconds))
            lead = tune.notes.get("lead") or ()
            self.assertGreater(len(lead), 8, words)
            self.assertLessEqual(max(note.pitch for note in lead) - min(note.pitch for note in lead), 26, words)
            for part, notes in tune.notes.items():
                self.assertTrue(all(0 <= note.start < tune.seconds + 0.01 and note.long > 0 and 1 <= note.loud <= 4 for note in notes), (words, part))
                self.assertTrue(all(24 <= note.pitch <= 100 for note in notes if part != "drums"), (words, part))

    def test_one_hears_it(self):
        tune, _ = composer.composed("a quiet lute", 1, 8)
        left, right = composer.played(tune)
        self.assertEqual(len(left), len(right))
        self.assertGreater(len(left), 8 * composer.RATE)
        self.assertTrue(6000 < max(map(abs, left)) <= 32000)
        self.assertLess(abs(sum(left)) / len(left), 200)  # it swings around the middle, or loudspeakers hum
        self.assertNotEqual(left, right)

    def test_its_notes_are_drawn(self):
        """Gold is the melody, violet at the bottom the drums, from a tune of a few seconds to one of minutes"""
        like = lambda picture, color: sum(all(abs(a - b) < 40 for a, b in zip(one, color)) for one in picture.getdata())
        for words, seconds, drums in (("a slow waltz with a fiddle and a drum", None, True), ("a flute alone", 5, False), ("war drums", 40, True), ("a quiet harp", 300, False)):
            tune, _ = composer.composed(words, 1, seconds)
            picture = sheet.drawn(tune)
            self.assertEqual((picture.size, bool(tune.notes.get("drums"))), (sheet.SIZE, drums), words)
            self.assertGreater(like(picture, sheet.COLORS["lead"]), 400, words)
            self.assertEqual(like(picture.crop((0, sheet.SIZE[1] - sheet.BEAT, *sheet.SIZE)), sheet.COLORS["drums"]) > 100, drums, words)

    def test_who_plays_in_tune(self):
        for kind in ("lute", "flute"):
            sound = wavebox.Sound(instruments.RATE, array.array("h", (int(20000 * max(-1, min(1, v))) for v in instruments.note(kind, 69, 20, 3, 0))))
            much = {hertz: abs(sum(v * cmath.exp(-2j * math.pi * hertz * n / sound.rate) for n, v in enumerate(sound.samples[2000:10000]))) for hertz in (440 / 1.0595, 440 / 1.015, 440, 440 * 1.015, 440 * 1.0595)}
            self.assertEqual(max(much, key=much.get), 440, kind)


class Files(unittest.TestCase):
    def test_an_mp3_that_the_game_takes_stays_as_it_is(self):
        tag = b"ID3\x03\x00\x00\x00\x00\x00\x0a" + bytes(10)
        data, seconds, how = tracks.bmu(tag + FRAME * 40 + b"TAG" + bytes(125))
        self.assertEqual((data, how), (b"BMU V1.0" + FRAME * 40, "kept as it is"))
        self.assertAlmostEqual(seconds, 40 * 417 * 8 / 128000, delta=0.05)
        self.assertEqual(tracks.bmu(data)[0], data)  # one that has the mark already

    def test_one_that_changes_its_speed_is_written_anew(self):
        other = b"\xff\xfb\xb0\x00" + bytes(622)
        self.assertEqual(tracks.frames_of(FRAME * 3 + other * 3)[2], 0)
        with mock.patch.object(wavebox, "lanes_of", lambda data: (44100, (array.array("h", [0] * 44100),))), mock.patch.object(tracks, "mp3", lambda rate, lanes: FRAME * 9):
            self.assertEqual(tracks.bmu(FRAME * 3 + other * 3), (b"BMU V1.0" + FRAME * 9, 1.0, "written anew with 128 kbit a second"))

    def test_what_is_no_music(self):
        self.assertIsNone(tracks.frames_of(b"no music at all" * 40))
        with self.assertRaisesRegex(wavebox.NoSound, "shorter than half a second"):
            tracks.mp3(44100, [array.array("h", [1] * 99)])
        with mock.patch.object(tracks, "LONGEST", 1), self.assertRaisesRegex(wavebox.NoSound, "cut it"):
            tracks.mp3(44100, [array.array("h", [1] * 90000)])

    def test_a_curve_through_the_values(self):
        lane = array.array("h", range(0, 2000, 10))
        for rate in (22050, 32000, 88200):
            out = tracks.at_rate(lane, rate)
            self.assertAlmostEqual(len(out), len(lane) * 44100 / rate, delta=3)
            self.assertTrue(all(b >= a - 1 for a, b in zip(out, out[1:-3])), rate)


class InAModule(unittest.TestCase):
    """On paper: no toolset and no window"""
    def opened(self, **more):
        module = self.enterContext(paper.opened(world(), **more))
        for name in ("Old Inn", "Deep Crypt"):
            self.said(module, "new_area", name=name, tileset="tkeep", width=4, height=4, rooms="an empty chamber")
        return module

    def said(self, module, tool, **given):
        return "\n".join(str(one) for one in module.call(tool, **given) if isinstance(one, str))

    def plays(self, module, area="oldinn"):
        """What an area has: what its music was made from, or the number of the game's"""
        table, has = aurora_mcp.table_for("my_things", "ambientmusic"), load_gff(module.files()[f"{area}.git"])[0]["AreaProperties"]
        own = playing.own_ones(table)
        return tuple(own.get(int(has[field]), int(has[field])) for field in ("MusicDay", "MusicNight", "MusicBattle"))

    def test_by_day_by_night_and_in_a_fight(self):
        module = self.opened()
        told = self.said(module, "make_music", what="a merry dance with a fiddle\nby night: a quiet lute\nbattle: war drums", area="Old Inn")
        self.assertEqual(self.plays(module), ("a merry dance with a fiddle", "a quiet lute", "war drums"))
        self.assertIn('Old Inn plays "a quiet lute" by night.', told)
        files = module.haks()["my_things"]
        tunes = {name: data for name, data in files.items() if name.endswith(".bmu")}
        self.assertEqual((len(tunes), len(set(tunes.values()))), (3, 3))
        self.assertTrue(all(data.startswith(b"BMU V1.0\xff\xfb") and re.fullmatch(r"mus_[a-z0-9_]{1,12}\.bmu", name) for name, data in tunes.items()), tunes.keys())  # 16 letters, as the game takes them
        self.assertEqual(sum(name.startswith("mus_bat_") for name in tunes), 1)  # the toolset lists music for fights only under such a name

    def test_slower_another_one_and_back(self):
        module = self.opened()
        self.said(module, "make_music", what="a merry dance", area="Old Inn")
        again = self.said(module, "make_music", what="slower", area="Old Inn")
        self.assertEqual(self.plays(module)[:2], ("a merry dance, slower",) * 2)
        self.assertIn("No longer played there: 'a merry dance'. It stays in my_things", again)
        self.said(module, "make_music", what="by night: another one", area="Old Inn")
        self.assertEqual(self.plays(module)[:2], ("a merry dance, slower", "a merry dance, slower, tune 2"))
        self.said(module, "make_music", what="the game's own, a tavern", area="Old Inn")
        self.assertTrue(all(isinstance(row, int) and row < 100 for row in self.plays(module)), self.plays(module))

    def test_a_part_of_the_wish_for_a_new_area(self):
        """In the words for its mood as well, also if they are about nothing else: the engine knows no mood of that name. Both ways: made at once, and shown first"""
        chamber = dict(tileset="tkeep", width=4, height=4, rooms="an empty chamber")
        for looks_first in (False, True):
            with self.subTest(looks_first), paper.opened(world(), looks_first=looks_first) as module:
                told = self.said(module, "new_area", name="Old Inn", mood="candle light, merry music of its own, played by a fiddle and a drum", **chamber)
                self.assertIn("Library music took 'merry music of its own', 'played by a fiddle and a drum', with make_music", told)
                self.assertIn("orange light", told)
                self.assertIn("Library music took 'played by a sad harp'", self.said(module, "new_area", name="Deep Crypt", mood="played by a sad harp", **chamber))
                told = self.said(module, "shape_terrain", area="Deep Crypt", steps=[{"do": "mood", "what": "torchlight and slow organ music"}])
                self.assertTrue(all(one in told for one in ("orange light", "Library music took 'slow organ music'")), told)
                self.said(module, "new_area", name="Cave", **chamber)
                told = self.said(module, "set_properties", what="Cave", values={"Mood": "blue glow, merry flute music by day, a quiet lute by night"})
                self.assertTrue(all(one in told for one in ("blue light", "Library music took 'merry flute music by day', 'a quiet lute by night'")), told)
                self.assertEqual(self.plays(module, "cave")[:2] if not looks_first else ("merry flute music", "a quiet lute"), ("merry flute music", "a quiet lute"))
                self.said(module, "shape_terrain", area="Cave", steps=[{"do": "mood", "what": "by night: sad fiddle music"}])
                if looks_first:
                    module.yes()
                self.assertEqual(self.plays(module)[:2], ("merry music, played by a fiddle and a drum",) * 2)
                self.assertEqual(self.plays(module, "deepcrypt")[:2], ("slow organ music",) * 2)
                self.assertEqual(self.plays(module, "cave")[:2], ("merry flute music", "sad fiddle music"))

    def test_several_areas_and_none(self):
        module = self.opened()
        told = self.said(module, "make_music", what="a sad harp", area="everywhere")
        self.assertEqual((self.plays(module)[0], self.plays(module, "deepcrypt")[0]), ("a sad harp",) * 2)
        self.assertIn("Old Inn", told)
        before = module.files()
        self.assertIn("No area plays it yet", self.said(module, "make_music", what="a slow waltz"))
        self.assertEqual({name: data for name, data in module.files().items() if name.endswith(".git")}, {name: data for name, data in before.items() if name.endswith(".git")})
        self.said(module, "make_music", what="a slow waltz", area="Deep Crypt")
        self.assertEqual(self.plays(module, "deepcrypt")[0], "a slow waltz")
        self.assertEqual(sum(name.endswith(".bmu") for name in module.haks()["my_things"]), 2)  # and it was not made twice

    def test_what_was_heard_without_an_area_is_what_the_area_gets(self):
        """The place says something where the words don't: "organ music" is darker in a crypt. But whoever has listened to a tune already gets that one, also if it is changed then"""
        module = self.opened()
        tunes = lambda: {name for name in module.haks().get("my_things", {}) if name.endswith(".bmu")}
        self.said(module, "make_music", what="slow organ music")
        heard = tunes()
        self.said(module, "make_music", what="slow organ music", area="Deep Crypt")
        self.assertEqual(tunes(), heard)
        self.assertIn("a song of the country", self.said(module, "make_music", what="another one", area="Deep Crypt"))
        self.assertIn("something dark", self.said(module, "make_music", what="slow lute music", area="Deep Crypt"))  # nobody has heard this one yet
        self.assertIn("something dark", self.said(module, "make_music", what="another one", area="Deep Crypt"))

    def test_a_sentence_for_the_whole_day(self):
        module = self.opened()
        self.said(module, "make_music", what="by day a merry dance, a lute by night, and war drums in a fight", area="Old Inn")
        self.assertEqual(self.plays(module), ("a merry dance", "a lute", "war drums"))
        with self.assertRaisesRegex(Exception, "(?s)'a merry dance' and 'a sad harp' would both play by day.*Nothing was changed"):
            module.call("make_music", what="a merry dance\na sad harp", area="Old Inn")
        self.assertEqual(self.plays(module), ("a merry dance", "a lute", "war drums"))
        self.assertIn("a quiet song", self.said(module, "make_music", what="by night: slower", area="Old Inn"))  # it goes on from the one that plays by night

    def test_a_file_of_the_user(self):
        module = self.opened()
        path = allowed.WORKSPACE / "Old_Inn.mp3"  # the folder for what the user gives
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(FRAME * 60)
        told = self.said(module, "make_music", what=f"{path}, by night", area="Old Inn")
        self.assertIn("your file Old_Inn.mp3, 0:02, kept as it is", told)
        self.assertEqual(self.plays(module)[1], "Old Inn")
        self.assertTrue(any(data == b"BMU V1.0" + FRAME * 60 for data in module.haks()["my_things"].values()))
        path.rename(path.with_name("The Old Inn.mp3"))  # a name alone means that folder, and it may have spaces
        self.assertIn("your file The Old Inn.mp3", self.said(module, "make_music", what="play The Old Inn.mp3 in there by day, a harp by night", area="Old Inn"))
        self.assertEqual(self.plays(module)[:2], ("The Old Inn", "a harp"))
        with self.assertRaisesRegex(Exception, r"(?s)There is no file .*workspace.*Inn\.mp3\. Put it into .*Nothing was changed"):
            module.call("make_music", what="Our Inn.mp3", area="Old Inn")

    def test_it_is_heard_first(self):
        """A page with each tune, and nothing in the module before the yes, by itself and as a part of a wish"""
        module = self.opened(looks_first=True)
        module.yes()
        before = module.files()
        self.assertIn("NOTHING WAS MADE YET", self.said(module, "make_music", what="a merry dance\nby night: a harp", area="Old Inn"))
        self.assertEqual((module.files(), module.haks()), (before, {}))
        scene = module.on_page()[-1]
        self.assertEqual((scene["title"], [part["by"] for part in scene["read"]]), ("Music of Old Inn", ["Old Inn, by day", "Old Inn, by night"]))
        self.assertTrue(all((aurora_mcp.page.folder / part["hear"]).read_bytes().startswith(b"\xff\xfb") or (aurora_mcp.page.folder / part["hear"]).is_file() for part in scene["read"]))
        for part in scene["read"]:  # one sees the notes, too
            with Image.open(aurora_mcp.page.folder / part["picture"]) as notes:
                self.assertEqual(notes.size, sheet.SIZE)
        module.yes()
        self.assertEqual(self.plays(module)[:2], ("a merry dance", "a harp"))

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("music"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("music"), [])


if __name__ == "__main__":
    unittest.main()
