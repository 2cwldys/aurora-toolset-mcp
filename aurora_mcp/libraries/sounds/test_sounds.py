"""Tests of the sounds: reading and writing them, those made here, the search on the internet with made-up answers, the user's yes before it, sounds from a sentence, and the list on the
page. Without the game, a toolset, a window or the internet"""
import array
import asyncio
import contextlib
import functools
import io
import json
import math
import re
import struct as raw_bytes
import sys
import tempfile
import types
import unittest
import urllib.error
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402  first: it keeps the tests away from the user's own files
from nwn import gff

import allowed
import ambience
import aurora_mcp
import browser
import freesounds
import gamesounds
import hakbox
import jobs
import modelbox
import noises
import online
import scenes
import settings
import shelf
import soundbook
import switcher
import voicebook
import voices
import wavebox
from module_check import load_gff

RATE = 22050


def tone(hz=440.0, long=0.5, loud=0.5, rate=RATE):
    return array.array("h", (int(32767 * loud * math.sin(2 * math.pi * hz * n / rate)) for n in range(int(long * rate))))


def file_of(samples, rate=RATE, channels=1, bits=16, code=1):
    """A .wav as programs write it, with an unknown piece in front of the sound"""
    if bits == 16:
        body = samples.tobytes()
    elif bits == 8:
        body = bytes((v >> 8) + 128 for v in samples)
    elif bits == 24:
        body = b"".join((v * 256).to_bytes(3, "little", signed=True) for v in samples)
    else:
        body = raw_bytes.pack(f"<{len(samples)}f", *(v / 32768 for v in samples))
    each = channels * bits // 8
    head = raw_bytes.pack("<HHIIHH", code, channels, rate, rate * each, each, bits)
    rest = b"WAVE" + b"fmt " + raw_bytes.pack("<I", 16) + head + b"LIST" + raw_bytes.pack("<I", 4) + b"INFO" + b"data" + raw_bytes.pack("<I", len(body)) + body
    return b"RIFF" + raw_bytes.pack("<I", len(rest)) + rest


def packed(samples, rate=RATE, block=512):
    """The same as IMA ADPCM, which most sounds of the game are"""
    steps, each, out, index = wavebox.STEPS, (block - 4) * 2 + 1, b"", 0
    for at in range(0, len(samples) - each + 1, each):
        some = samples[at:at + each]
        now, nibbles = some[0], []
        out += raw_bytes.pack("<hBB", now, index, 0)
        for wanted in some[1:]:
            step, diff = steps[index], wanted - now
            code = 8 if diff < 0 else 0
            diff, moved = abs(diff), step >> 3
            for bit, part in ((4, step), (2, step >> 1), (1, step >> 2)):
                if diff >= part:
                    code, diff, moved = code | bit, diff - part, moved + part
            now = max(-32768, min(32767, now - moved if code & 8 else now + moved))
            index = max(0, min(88, index + (-1, -1, -1, -1, 2, 4, 6, 8)[code & 7]))
            nibbles.append(code)
        out += bytes(a | b << 4 for a, b in zip(nibbles[::2], nibbles[1::2]))
    head = raw_bytes.pack("<HHIIHHHH", 17, 1, rate, rate * block // each, block, 4, 2, each)
    rest = b"WAVE" + b"fmt " + raw_bytes.pack("<I", len(head)) + head + b"data" + raw_bytes.pack("<I", len(out)) + out
    return b"RIFF" + raw_bytes.pack("<I", len(rest)) + rest


class Files(unittest.TestCase):
    """What is read and what is written"""
    def test_every_kind_of_wav(self):
        samples = tone()
        for bits, code in ((16, 1), (8, 1), (24, 1), (32, 3)):
            sound = wavebox.read(file_of(samples, bits=bits, code=code))
            self.assertEqual((sound.rate, len(sound.samples)), (RATE, len(samples)), bits)
            self.assertLess(max(abs(a - b) for a, b in zip(sound.samples, samples)), 260 if bits == 8 else 3, bits)
        both = array.array("h", (v for one in samples for v in (one, 0)))  # left and right become one
        self.assertAlmostEqual(max(wavebox.read(file_of(both, channels=2)).samples), max(samples) / 2, delta=3)
        got = wavebox.read(packed(samples))
        self.assertGreater(len(got.samples), len(samples) * 0.9)
        self.assertLess(sum(abs(a - b) for a, b in zip(got.samples, samples)) / len(got.samples), 400)
        self.assertEqual(wavebox.read(wavebox.written(got)).samples, got.samples)
        with wave.open(io.BytesIO(wavebox.written(got))) as file:
            self.assertEqual((file.getnchannels(), file.getsampwidth(), file.getframerate()), (1, 2, RATE))
        for wrong in (b"", b"RIFF", b"no sound at all, only words" * 9, file_of(samples)[:30]):
            with self.assertRaises(ValueError):
                wavebox.read(wrong)

    def test_it_hears_what_a_sound_is_like(self):
        rest = array.array("h", [0] * RATE)
        twice = wavebox.Sound(RATE, tone(long=0.4) + rest + tone(300, 0.3))
        (a, b), (c, d) = wavebox.takes(twice)
        for got, wanted in ((a, 0), (b, 0.44), (c, 1.39), (d, 1.7)):
            self.assertAlmostEqual(got, wanted, delta=0.03)
        self.assertRegex(wavebox.about(twice), r"^1\.7 s, 2 times with silence between, .*a tone of \d+ Hz")
        self.assertAlmostEqual(wavebox.seconds(wavebox.part(twice, c, d)), d - c, delta=0.01)
        self.assertRegex(wavebox.about(wavebox.Sound(RATE, tone(441, 3.0))), "goes on evenly, a tone of 44[01] Hz")
        self.assertEqual(wavebox.about(wavebox.Sound(RATE, rest)), "silence")
        shape = wavebox.shape(twice)
        self.assertEqual((len(shape), max(shape), shape[45]), (90, 1.0, 0))

    def test_a_sound_is_made_to_fit(self):
        rest = array.array("h", [0] * RATE)
        quiet = wavebox.Sound(RATE, rest + tone(loud=0.02, long=2.0) + rest)
        one = wavebox.fitted(quiet)
        self.assertAlmostEqual(wavebox.seconds(one), 2.05, delta=0.05)  # without the silence at both ends
        self.assertGreater(max(one.samples), 5 * max(quiet.samples))
        self.assertAlmostEqual(max(wavebox.fitted(quiet, loud=None).samples), max(quiet.samples), delta=2)
        self.assertAlmostEqual(wavebox.seconds(wavebox.fitted(quiet, most=0.5)), 0.5, delta=0.01)
        loop = wavebox.fitted(wavebox.Sound(RATE, tone(97, 2.013)), loop=True, loud=None).samples
        within = max(abs(a - b) for a, b in zip(loop, loop[1:]))
        self.assertLessEqual(abs(loop[0] - loop[-1]), within * 1.5)  # no step where it begins again

    def test_noises_are_their_own(self):
        for name, (_, words, _) in noises.KINDS.items():
            one = noises.made(name, "a")
            self.assertEqual(one, noises.made(name, "a"), name)
            self.assertNotEqual(one, noises.made(name, "b"), name)
            self.assertGreater(max(map(abs, one)), 0.5, name)
            self.assertLessEqual(max(map(abs, one)), 1.0, name)
            self.assertTrue(noises.RATE * 0.03 < len(one) < noises.RATE * 12 and words, name)
        self.assertGreater(len(noises.made("bell", "a", 2.0)), len(noises.made("bell", "a", 1.0)))  # a larger one is deeper and slower
        self.assertEqual(wavebox.read(soundbook.own("knock")).rate, noises.RATE)


def hit(name="Old door", number=1, license="cc0", **more):
    return {"id": str(number), "title": name, "creator": f"maker{number}", "license": license, "license_version": "1.0" if license == "cc0" else "4.0", "source": "freesound", "duration": 1500,
            "foreign_landing_url": f"https://freesound.org/people/maker{number}/sounds/{number}", "url": f"https://cdn.freesound.org/previews/{number}.mp3", **more}


class Web:
    """An internet that only gives what it is told to, and remembers what was asked"""
    def __init__(self, rows=(), sound=None, code=0, headers=None):
        self.rows, self.sound, self.code, self.headers, self.asked = rows, sound or file_of(tone(long=0.6)), code, headers or {}, []

    def __call__(self, *handlers):
        return types.SimpleNamespace(open=self.open)

    def open(self, request, timeout=0):
        self.asked.append(request)
        if self.code:
            raise urllib.error.HTTPError(request.full_url, self.code, "no", {}, None)
        data = self.sound if "previews" in request.full_url else json.dumps({"results": list(self.rows)} if "openverse" in request.full_url else {}).encode()
        return contextlib.nullcontext(types.SimpleNamespace(read=lambda most: data[:most], headers=self.headers))

    def searches(self):
        return [r.full_url for r in self.asked if "openverse" in r.full_url]

    def fetched(self):
        return [r.full_url for r in self.asked if "previews" in r.full_url]


class Sounds(unittest.TestCase):
    """With a shelf of its own, and a game that has a few sounds"""
    GAME = {head: (title, dict.fromkeys(soundbook.words_of(words), 1.0), names) for head, title, words, names in (
        ("as_an_crow", "Crow Caws", "crow caws", ["as_an_crow1", "as_an_crow2"]), ("al_na_waterfall", "Waterfall", "waterfall water", ["al_na_waterfall1"]), ("as_cv_bell", "Bell", "bell", ["as_cv_bell1"]),
        ("as_an_wolfhowl", "Wolf Howls", "wolf howls", ["as_an_wolfhowl1", "as_an_wolfhowl2"]), ("as_hr_ghost", "Ghosts", "ghosts whisper", ["as_hr_ghost1"]))}

    def setUp(self):
        names = {name for *_, names in self.GAME.values() for name in names}
        for patch in (mock.patch.object(soundbook, "of_the_game", lambda: self.GAME), mock.patch.object(gamesounds, "lying", dict), mock.patch.object(soundbook, "vocabulary", soundbook.vocabulary.__wrapped__),
                      mock.patch.object(gamesounds, "data_of", lambda name, haks=(): file_of(tone(long=2.0)) if str(name).lower().removesuffix(".wav") in names else None),
                      mock.patch.object(soundbook, "shelf", soundbook.Shelf(tempfile.mkdtemp())), mock.patch.object(settings, "FILE", Path(tempfile.mkdtemp()) / "settings.txt"),
                      mock.patch.dict(freesounds.left, clear=True)):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(allowed.once.clear)
        self.addCleanup(allowed.FILE.unlink, missing_ok=True)

    def web(self, *rows, **how):
        web = Web(rows, **how)
        patch = mock.patch.object(online.urllib.request, "build_opener", web)
        patch.start()
        self.addCleanup(patch.stop)
        return web

    # ---- the internet ----------------------------------------------------------------------------
    def test_nothing_goes_out_without_a_yes(self):
        web = self.web(hit())
        with self.assertRaisesRegex(PermissionError, "Only the user changes that file"):
            online.fetch("https://api.openverse.org/v1/audio/", what="sounds")
        rows, said = soundbook.find("creaking door", "online")
        self.assertEqual((rows, web.asked), ([], []))
        self.assertIn("may not look on the internet", said[0])

    def test_only_the_words_go_out_and_only_to_these_places(self):
        web = self.web(hit(), hit("Creaking door", 2, "by"), hit("Not for sale", 3, "by-nc"), headers={"x-ratelimit-available-anon_search": "7"})
        allowed.go_online("sounds")
        rows = soundbook.shelf.search("Creaking door!")
        self.assertEqual([(row["number"], row["name"], row["license"]) for row in rows], [(1, "Creaking door", "CC BY 4.0"), (2, "Old door", "CC0")])
        self.assertEqual(freesounds.left, {"Openverse": 7})
        for request in web.asked:
            self.assertRegex(request.full_url, r"^https://(api\.openverse\.org|cdn\.freesound\.org|commons\.wikimedia\.org)/")
            self.assertEqual({k.lower(): v for k, v in request.header_items()}, {"user-agent": "free-sound-search/1.0", "accept": "*/*"})
        self.assertIn("q=creaking+door&", web.searches()[0])
        self.assertEqual(len(web.fetched()), 2)  # what may not be sold is not even fetched
        for url in ("http://freesound.org/x", "https://freesound.org.example.com/x", "https://example.com/x", "https://a:b@freesound.org/x", "https://freesound.org:8080/x", "file:///C:/x", "ftp://freesound.org/x"):
            with self.assertRaisesRegex(ValueError, "doesn't go to"):
                online.fetch(url, what="sounds")
        with self.assertRaisesRegex(ValueError, "doesn't go to"):  # nor when it is sent there
            online.Stay("sounds").redirect_request(None, None, 302, "", {}, "https://example.com/x")

    def test_a_search_is_only_asked_once(self):
        web = self.web(hit(), hit("Creaking door", 2))
        allowed.go_online("sounds")
        first = soundbook.shelf.search("creaking door")
        self.assertEqual([row["number"] for row in soundbook.shelf.search("Creaking, door")], [row["number"] for row in first])
        self.assertEqual(len(web.searches()), 1)
        again = soundbook.shelf.search("old door")  # finds the same two, which keep their numbers and aren't fetched again
        self.assertEqual((sorted(row["number"] for row in again), len(web.fetched())), ([1, 2], 2))
        self.assertEqual(len(soundbook.shelf.search("old door")), 2)
        self.assertEqual(len(web.searches()), 2)

    def test_places_that_say_no(self):
        self.web(code=429)
        allowed.go_online("sounds")
        rows, said = soundbook.find("creaking door", "online")
        self.assertEqual(rows, [])
        self.assertRegex(said[0], "Openverse has had enough searches for today")
        with mock.patch.object(freesounds, "asked", mock.Mock(side_effect=OSError("no net"))), self.assertRaisesRegex(ConnectionError, "can't be reached"):
            freesounds.search("door")
        with mock.patch.object(freesounds, "asked", mock.Mock(side_effect=KeyError("results"))), self.assertRaisesRegex(ConnectionError, "no answer right now"):
            freesounds.search("door")

    def test_answers_of_the_other_places(self):
        pages = {"query": {"pages": {"1": {"index": 2, "title": "File:Bell ring.ogg", "videoinfo": [{"url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Bell_ring.ogg", "duration": 2.5, "descriptionurl": "https://commons.wikimedia.org/wiki/File:Bell_ring.ogg",
                 "extmetadata": {"LicenseShortName": {"value": "CC0"}, "Artist": {"value": "<a href='x'>Ann &amp; Co</a>"}}}]}, "2": {"index": 1, "title": "File:Song.ogg", "videoinfo": [{"url": "https://upload.wikimedia.org/x.ogg", "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}}}}
        with mock.patch.object(freesounds, "asked", lambda place, **words: pages):
            [one] = freesounds.commons("bell")
        self.assertEqual((one["name"], one["free"], one["url"]), ("Bell ring", True, "https://upload.wikimedia.org/wikipedia/commons/transcoded/a/ab/Bell_ring.ogg/Bell_ring.ogg.mp3"))
        row = {"name": "Bell.wav", "username": "ann", "url": "https://freesound.org/s/1", "duration": 1, "avg_rating": 4.5, "previews": {"preview-hq-mp3": "https://cdn.freesound.org/1.mp3"}}
        with mock.patch.object(freesounds, "asked", mock.Mock(return_value={"results": [{**row, "license": "http://creativecommons.org/publicdomain/zero/1.0/"}, {**row, "license": "https://creativecommons.org/licenses/by/4.0/"}]})) as asked:
            self.assertEqual([(one["name"], one["license"], one["free"]) for one in freesounds.freesound("bell", "KEY")], [("Bell", "CC0", True), ("Bell", "CC BY 4.0", False)])
        self.assertEqual(asked.call_args.kwargs["token"], "KEY")

    # ---- what is meant -------------------------------------------------------------------------------
    def test_a_sound_by_its_number_name_or_file(self):
        two = file_of(tone(long=0.4) + array.array("h", [0] * RATE) + tone(300, 0.6))
        self.web(hit("Two doors", 1, "by"), sound=two)
        allowed.go_online("sounds")
        [row] = soundbook.shelf.search("doors")
        self.assertEqual(len(row["takes"]), 2)
        long = lambda one: round(wavebox.seconds(wavebox.read(one.data)), 1)
        whole, first, second = (gamesounds.taken(what) for what in (1, "1.1", "Sound 1.2"))
        self.assertEqual((long(whole), long(first), long(second)), (2.0, 0.4, 0.6))
        self.assertEqual(second.credit, "'Two doors' by maker1 | CC BY 4.0 | https://freesound.org/people/maker1/sounds/1 | one channel, cut to length")
        self.assertTrue(soundbook.shelf.get(1)["used"])
        for wrong, why in (("1.3", "has 2 parts"), ("7", "find_sounds gives the numbers"), ("meow", "nothing that is made here")):
            with self.assertRaisesRegex(ValueError, why):
                gamesounds.taken(wrong)
        self.assertEqual(gamesounds.taken("AS_AN_Crow1.wav")[:2], (None, "as_an_crow1"))  # the game has it already
        self.assertTrue(gamesounds.taken("growl").data and gamesounds.taken("knock").data)
        (base.HOME / "own.wav").write_bytes(file_of(tone(long=0.7)))
        self.assertEqual(long(gamesounds.taken(str(base.HOME / "own.wav"))), 0.7)

    def test_what_nobody_used_goes_away(self):
        self.web(hit(), hit("Creaking door", 2))
        allowed.go_online("sounds")
        soundbook.shelf.search("door")
        gamesounds.taken("2")
        soundbook.shelf.keep([{**row, "time": 0} for row in soundbook.shelf.all()])
        soundbook.shelf.tidy()
        self.assertEqual([row["number"] for row in soundbook.shelf.all()], [2])
        self.assertEqual([path.name for path in Path(soundbook.shelf.folder).glob("*.wav")], ["2.wav"])

    def test_the_users_own_files_are_left_alone(self):
        project = Path(aurora_mcp.__file__).resolve().parent
        self.assertEqual(soundbook.Shelf().folder, base.HOME / "data" / "sounds")
        for path in (shelf.bench.data, allowed.FILE, settings.FILE, soundbook.shelf.folder, aurora_mcp.DATA, aurora_mcp.page.folder, aurora_mcp.recipes.path):
            self.assertNotIn(project.parent, Path(path).resolve().parents, path)

    def test_words_find_sounds(self):
        self.assertEqual([soundbook.stem(word) for word in ("creaking", "creaks", "creaky", "creak", "cries", "bubbles", "bell")], ["creak"] * 4 + ["cry", "bubbl", "bel"])
        self.assertIn("wood", soundbook.taken_apart("as_dr_woodlgop1"))
        self.assertIn("opens", soundbook.taken_apart("as_dr_woodlgop1"))
        self.assertEqual(soundbook.in_the_game("cawing crows"), [("Crow Caws", ["as_an_crow1", "as_an_crow2"], True)])
        self.assertEqual(soundbook.in_the_game("zither"), [])
        self.assertEqual(soundbook.made_here("a campfire"), [("crackle", True)])
        settings_say = lambda text: settings.FILE.write_text(text, "utf-8")
        names = lambda rows: [row["take"] for row in rows]
        self.assertEqual(names(soundbook.find("bell")[0])[:2], ["as_cv_bell1", "bell"])
        settings_say("sounds: made")
        self.assertEqual(names(soundbook.find("bell")[0])[-1], "as_cv_bell1")
        settings_say("sounds: offline")
        with self.assertRaisesRegex(ValueError, "wants no sounds from the internet"):
            soundbook.find("bell", "online")
        for wanted, where, asks in (("game", "", False), ("made", "", False), ("online", "", True), ("online", "game", False), ("game", "online", True), ("offline", "online", False), ("offline", "", False)):
            settings_say(f"sounds: {wanted}")
            self.assertEqual(soundbook.goes_online("bell", where), asks, (wanted, where))

    def test_a_voice_is_found_by_who_speaks(self):
        """find_sounds("voices of a gruff dwarf"): who it is counts before how they are, and nobody is asked about the internet for it"""
        names = {1: ("Human, Male, Guard, Gruff", "vs_a"), 2: ("Dwarf, Male, Older, Grouch", "vs_b"), 3: ("Dwarf, Female, Typical", "vs_c"), 4: ("Dragon, Old", "vs_d"), 5: ("Dwarf, Male, Mute", "vs_mute")}
        sets = {code: {1: (f"{code}_bat", 0), 11: (f"{code}_at1", 0), 12: (f"{code}_at2", 0), 34: (f"{code}_hel", 0)} for _, code in names.values()}
        sound, heard = file_of(tone()), []

        def data_of(name, haks=()):
            heard.append(name)
            return None if "mute" in name else sound
        with mock.patch.object(voicebook, "named", lambda haks=(): names), mock.patch.object(gamesounds, "set_of", lambda code, haks=(): sets[code]), mock.patch.object(gamesounds, "data_of", data_of):
            found = lambda text: [row["name"] for row in voicebook.find(text, ("none",))[0]]
            self.assertEqual(found("voices of a gruff dwarf"), ["Dwarf, Male, Older, Grouch", "Dwarf, Female, Typical", "Human, Male, Guard, Gruff"])  # the one without a sound is left out
            self.assertEqual((found("an old dragon's voice"), found("a dwarven woman"), found("some man")), (["Dragon, Old"], ["Dwarf, Female, Typical"], ["Human, Male, Guard, Gruff", "Dwarf, Male, Older, Grouch"]))
            self.assertEqual(voicebook.find("voices of the crowd", ("none",))[0], [])
            self.assertIn("Dragon, Old; Dwarf, Female, Typical", voicebook.find("voices of the crowd", ("none",))[1][0])
            row = voicebook.find("gruff", ("none",))[0][0]
            self.assertEqual((row["take"], row["from"], row["like"], row["says"]), ("Human, Male, Guard, Gruff", "voice 1", "battlecry, attack, hello", {"battlecry": ["vs_a_bat"], "attack": ["vs_a_at1", "vs_a_at2"], "hello": ["vs_a_hel"]}))
            self.assertEqual(heard[-1], "vs_a_hel")  # the greeting is what stands for it
            for text, where, meant in (("voices of a dwarf", "", True), ("a gruff voice", "", True), ("voices", "", True), ("dwarf", "voices", True), ("voices in a crowd", "", False), ("voices of the dead", "", False),
                                       ("a gruff voice", "game", False)):
                self.assertEqual(voicebook.meant(text, where), meant, (text, where))
            settings.FILE.write_text("sounds: online", "utf-8")
            questions, text = self.asked(["No"], words="voices of a gruff dwarf")
            self.assertEqual(questions, [])
            self.assertRegex(text, r"(?m)^Dwarf, Male, Older, Grouch \| fits partly: Dwarf, Male, Older, Grouch \| voice 2 \| battlecry, attack, hello$")
            self.assertIn('{"Sound Set": "..."}', text)
        with mock.patch.object(voicebook, "named", lambda haks=(): {n: ("Dwarf, Male", "vs_b") for n in range(20)}), mock.patch.object(gamesounds, "set_of", lambda code, haks=(): sets[code]), \
                mock.patch.object(gamesounds, "data_of", data_of):
            rows, said = voicebook.find("dwarf", ("none",))
        self.assertEqual((len(rows), rows[0]["take"], rows[3]["take"]), (voicebook.MOST, "0", "3"))  # several are called the same: only the number tells them apart
        self.assertIn("20 voices fit, these are 12 of them", said[0])

    def test_who_made_it_goes_along_with_the_hak(self):
        self.web(hit("Slam", 1, "by"), hit("Creak", 2))
        allowed.go_online("sounds")
        rows = {row["name"]: row["number"] for row in soundbook.shelf.search("creak slam")}
        files, said = gamesounds.sound_set("my_ape", {"attack": [rows["Slam"], "growl"], "death": f"{rows['Creak']}"}, {40: ("old", 7)})
        self.assertEqual(sorted(files), ["credits.txt", "my_ape.ssf", "my_ape_atk1.wav", "my_ape_atk2.wav", "my_ape_ded1.wav"])
        self.assertEqual(gamesounds.read_set(files["my_ape.ssf"])[40][0], "old")
        self.assertIn("a growl made here", " ".join(said))
        path = base.HOME / "hak" / "zz_credits.hak"
        self.addCleanup(path.unlink, missing_ok=True)
        hakbox.write("zz_credits", files)
        hakbox.write("zz_credits", {"other.wav": soundbook.own("bell"), **gamesounds.credited(["other.wav | 'Bell' by ann | CC0 | https://freesound.org/s/9 | one channel, cut to length"])})
        hakbox.write("zz_credits", {"my_ape_ded1.wav": soundbook.own("knock")})  # it is another sound now, so nobody has to be named for it
        text = hakbox.contents(path)["credits.txt"].decode()
        self.assertRegex(text, r"my_ape_atk1\.wav \| 'Slam' by maker1 \| CC BY 4\.0 \| https://freesound\.org/people/maker1/sounds/1")
        self.assertIn("other.wav | 'Bell' by ann", text)
        self.assertNotIn("my_ape_ded1.wav", text)

    # ---- the user's yes ----------------------------------------------------------------------------------
    def asked(self, answers, **given):
        """find_sounds as a client calls it -> (the questions, its answer)"""
        from mcp_types import ElicitResult

        async def ask():
            questions = []

            async def user(_, params):
                questions.append(params.message)
                said = answers.pop(0)
                return ElicitResult(action=said) if said in ("decline", "cancel") else ElicitResult(action="accept", content={"answer": said})
            async with base.Client(aurora_mcp.mcp, elicitation_callback=user if answers is not None else None) as client:
                return questions, (await client.call_tool("find_sounds", given)).content[0].text
        with mock.patch.object(aurora_mcp.page, "show", lambda *_, **__: (None, "")), mock.patch.object(aurora_mcp, "module_haks", list):
            return asyncio.run(ask())

    def test_only_the_user_lets_it_go_online(self):
        web = self.web(hit(), hit("Creaking door", 2))
        self.assertEqual(self.asked([], words="crows")[0], [])  # the game's own need no question
        questions, text = self.asked(["No"], words="creaking door", where="online")
        self.assertRegex(questions[0], "Only these words go out: 'creaking door', nothing about you")
        self.assertIn("just said no to the internet", text)
        self.assertIn("just said no to the internet", self.asked(["decline"], words="creaking door", where="online")[1])
        self.assertIn("may not look on the internet", self.asked(None, words="creaking door", where="online")[1])  # a client that can't show the question
        self.assertEqual(web.asked, [])
        questions, text = self.asked(["Only now"], words="creaking door", where="online")
        self.assertEqual(len(questions), 1)
        self.assertRegex(text, r"(?m)^1 \| Creaking door \| by maker2, CC0, Freesound \| 0\.\d s")
        self.assertFalse(allowed.FILE.exists())
        self.assertEqual(self.asked([], words="creaking door", where="online")[0], [])  # found before: nothing goes out
        self.assertEqual(len(self.asked(["Always"], words="old door", where="online")[0]), 1)  # only now was for one search
        self.assertIn(allowed.ONLINE["sounds"].line, allowed.FILE.read_text("utf-8"))
        self.assertEqual(self.asked([], words="iron door", where="online")[0], [])

    # ---- sentences -----------------------------------------------------------------------------------------
    def test_a_sentence_about_a_sound(self):
        for line, goes, every, when, far, everywhere, loud, unused in (
                ("crows now and then by day, everywhere", ambience.NOW, (), (1, 0), 0, True, 0, ()), ("a waterfall, loud, heard 30 m far", "", (), (), 30, False, 127, ()),
                ("ghosts whisper at night, quietly, every 20 to 40 seconds", ambience.NOW, (20, 40), (2, 0), 0, False, 75, ()), ("a bell for scripts", ambience.ONCE, (), (), 0, False, 0, ()),
                ("crows at dawn", "", (), (0, 0b1100000), 0, False, 0, ()), ("a bell from 22 to 2 o'clock every 2 minutes", ambience.NOW, (102, 138), (0, 1 << 22 | 1 << 23 | 3), 0, False, 0, ()),
                ("the wolf howls on and on, audible from 8 meters", ambience.ON, (), (), 8, False, 0, ()), ("a zither with a bell once in a while", ambience.NOW, (), (), 0, False, 0, ("zither",))):
            wish = ambience.understood(line)
            got = wish.goes, tuple(map(round, wish.every)), wish.when, wish.far, wish.everywhere, wish.loud, wish.unused
            self.assertEqual(got, (goes, every, when, far, everywhere, loud, unused), line)
        self.assertEqual((ambience.understood("crows by day").title, ambience.understood("crows", "Old Crows").title), ("Crows", "Old Crows"))

    def made(self, line, sounds=(), own=None, spot="", title=""):
        """-> (the fields of the blueprint, the files for the hak, what is said)"""
        sound = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("x"), Tag=gff.CExoString("X"), Comment=gff.CExoString(""), LocName=said("x"), Sounds=gff.List([]), **{key: gff.Byte(0) for key in ("Active", "Continuous", "Looping", "Positional", "RandomPosition", "Random", "Priority", "Times", "Volume", "VolumeVrtn", "PaletteID")},
                           **{key: gff.Dword(0) for key in ("Interval", "IntervalVrtn", "Hours")}, **{key: gff.Float(1.5) for key in ("Elevation", "MaxDistance", "MinDistance", "RandomRangeX", "RandomRangeY", "PitchVariation")})
        like = written(sound, b"UTS ")
        with mock.patch.object(modelbox, "original_blueprint", lambda file: like), mock.patch.object(modelbox, "taken", lambda hak, haks: set()):
            files, blueprints, [one] = ambience.built([ambience.understood(line, title)], sounds, own, (), "my_things", [spot])
        [(name, data)] = blueprints.items()
        self.assertEqual(name, f"{one.code}.uts")
        return load_gff(data)[0], files, ambience.line_of(one), blueprints

    def test_a_blueprint_as_the_game_has_them(self):
        fields, files, said, first = self.made("crows now and then by day, everywhere")
        self.assertEqual([str(one["Sound"]) for one in fields["Sounds"]], ["as_an_crow1", "as_an_crow2"])
        self.assertEqual({key: int(fields[key]) for key in ("Active", "Continuous", "Looping", "Random", "Positional", "Times", "Interval", "IntervalVrtn", "Priority", "Volume", "PaletteID")},
                         {"Active": 1, "Continuous": 1, "Looping": 0, "Random": 1, "Positional": 0, "Times": 1, "Interval": 25000, "IntervalVrtn": 5000, "Priority": 19, "Volume": 127, "PaletteID": 6})
        self.assertEqual((files, str(fields["Tag"]), str(fields["Comment"])), ({}, "CROWS", "crows now and then by day, everywhere"))
        self.assertIn("every 20 to 30 s, each time another one; by day; heard everywhere", said)
        fields, files, said, _ = self.made("a waterfall, heard 30 m far")
        self.assertEqual([int(fields[key]) for key in ("Looping", "Continuous", "Interval", "Positional", "Priority", "MaxDistance", "MinDistance", "PaletteID")], [1, 0, 0, 1, 3, 30, 3, 7])
        fields, files, said, _ = self.made("the wolf howls on and on")  # the game has it only as one that ends
        self.assertEqual((sorted(files), [str(one["Sound"]) for one in fields["Sounds"]]), (["wolf_howls.wav"], ["wolf_howls"]))
        fields, files, said, _ = self.made("a knock, every 3 to 5 seconds", ["knock"], spot="around")
        self.assertEqual((len(files), len({*files.values()}), int(fields["RandomPosition"]), float(fields["RandomRangeX"])), (3, 3, 1, 10.0))
        fields, files, said, _ = self.made("a bell for scripts")
        self.assertEqual((int(fields["Active"]), int(fields["Continuous"]), int(fields["Looping"])), (0, 0, 0))
        self.assertIn('PlaySound("as_cv_bell1")', said)
        self.assertEqual(int(self.made("crows", spot="area")[0]["Positional"]), 0)  # only an area is said: heard in all of it
        with self.assertRaisesRegex(ValueError, "where='online'"):
            self.made("a zither")
        self.assertIn("NOT USED: ghosts.", self.made("a bell with ghosts")[2])  # such words are known, but not to this sound
        self.assertNotIn("NOT USED", self.made("a huge knock")[2])
        # the same name again: what is not said stays
        fields, files, said, _ = self.made("quieter, at night, heard 8 m far", own=first, title="Crows")
        self.assertEqual([str(one["Sound"]) for one in fields["Sounds"]], ["as_an_crow1", "as_an_crow2"])
        self.assertEqual([int(fields[key]) for key in ("Times", "Volume", "MaxDistance", "Interval", "Positional")], [2, 75, 8, 25000, 1])
        self.assertTrue(said.startswith("Changed 'Crows', sound crows"))

    def test_only_a_sound_with_one_channel_comes_from_a_spot(self):
        """An old crypt whispered with one of the game's that has two, and Moonglow said that nobody hears it there"""
        wide = file_of(array.array("h", (value for one in tone(long=0.5) for value in (one, one // 2))), channels=2)
        self.assertEqual([wavebox.channels(data) for data in (wide, file_of(tone()), packed(tone()), b"ID3\3\0\0\0\0\0\2..\xff\xfb\x90\x44", b"BMU V1.0\xff\xfb\x90\xc4", b"RIFF", b"")], [2, 1, 1, 2, 1, 0, 0])
        with mock.patch.object(gamesounds, "data_of", lambda name, haks=(): wide):
            fields, files, said, first = self.made("ghosts whisper, heard 10 m far")
            self.assertEqual(([str(one["Sound"]) for one in fields["Sounds"]], [*files], int(fields["Positional"])), (["whisper"], ["whisper.wav"], 1))
            self.assertEqual((wavebox.channels(files["whisper.wav"]), round(wavebox.seconds(wavebox.read(files["whisper.wav"])), 1)), (1, 0.5))
            self.assertIn("as_hr_ghost1 has two channels, and only a sound with one comes from a spot, so a copy with one is played", said)
            fields, files, said, own = self.made("crows, everywhere")
            self.assertEqual((files, "channels" in said), ({}, False), "Everywhere it may have two")
            fields, files, said, _ = self.made("heard 8 m far", own=own, title="Crows")
            self.assertEqual([[str(one["Sound"]) for one in fields["Sounds"]], sorted(files)], [["crows_1", "crows_2"], ["crows_1.wav", "crows_2.wav"]], "And if it gets a spot later, it is looked at again")
            with mock.patch.object(wavebox, "read", side_effect=wavebox.NoSound("Windows can't read it")):
                fields, files, said, _ = self.made("ghosts whisper, heard 10 m far")
                self.assertEqual((files, int(fields["Positional"])), ({}, 0))
                self.assertRegex(said, "heard everywhere in the area; .*not from its spot, for .*Windows can't read it")

    def test_a_list_of_sounds_is_several_sounds(self):
        """A model wished for seagulls, waves and a horn in one sentence, and a beggar called out for all three"""
        there = {"seagulls": "gull", "waves": "surf", "horn": "horn", "bell": "bell", "door": "door", "creaking": "creak", "glasses": "clink"}
        with mock.patch.object(soundbook, "chosen", lambda words, loop=None: ([one for word, one in there.items() if word in words.split()], False, [])), mock.patch.object(
                soundbook, "sorted_out", lambda text, fillers=(): (re.findall(r"[a-z]+", text), [])):
            for said, parts in (("seagulls calling far away, gentle waves on the shore, a distant horn", 3), ("clinking glasses, a bell", 2), ("a bell, quietly, every 20 to 40 seconds", 1), ("a door, creaking", 1),
                                ("a door, creaking in the wind", 1), ("a bell, a zither", 1), ("a bell and a horn", 1)):
                self.assertEqual(len(ambience.several(said)), parts, said)
            self.assertEqual(ambience.several("seagulls, a zither, waves"), ["seagulls, a zither", "waves"])
            # where it comes from is none: the example of make_sound itself, "a waterfall, heard 30 m far, next to the mill", made a turning mill as well
            for said, parts in (("waves, heard 30 m far, next to the door", ["waves, heard 30 m far, next to the door"]), ("a bell, in the tower, a horn, at the old door", ["a bell, in the tower", "a horn, at the old door"]),
                                ("from the tower a bell, in the yard a horn", ["from the tower a bell", "in the yard a horn"]), ("a bell, at the door seagulls calling", ["a bell", "at the door seagulls calling"]),
                                ("near the door, a bell, behind the building, a horn", ["near the door, a bell", "behind the building, a horn"]), ("a bell, a horn, near the door", ["a bell", "a horn, near the door"])):
                self.assertEqual(ambience.several(said), parts, said)

    def test_of_several_sounds_the_one_that_is_there(self):
        """Small models put a whole evening into one call"""
        with mock.patch.object(soundbook, "chosen", lambda words, loop=None: (["creak"], False, []) if words.startswith("creaking") and "wind" not in words else ([], None, [])):
            fields, _, line, _ = self.made("creaking floorboards and wind howling through cracks in the walls")
            self.assertTrue(fields["Sounds"])
            self.assertRegex(line, "NOT USED: .*wind howling")
            with self.assertRaisesRegex(ValueError, "What shall be heard"):
                self.made("a zither and a harp")

    def test_a_sound_is_right_at_its_thing(self):
        work, chest = jobs.Jobs.__new__(jobs.Jobs), (20.0, 30.0, 0, (-0.5, -0.5, 0.5, 0.5))
        work.notes, work.ground = [], lambda area: types.SimpleNamespace(width=4, height=5, things=[], people=[])
        work.meant = lambda area, name, x, y, ground: chest
        where = aurora_mcp.whereto.Where
        self.assertEqual(work.spots_for([(where("mill", next_to="Chest"), 1, 0, False), (where("mill"), 1, 0, False), (where("mill", 3, 4), 1, 0, False), (None, 1, 0, False)]),
                         [[(20.0, 30.0, None)], [(20.0, 25.0, None)], [(3, 4, None)], []])

    def test_what_a_creature_or_a_chest_sounds_like(self):
        self.assertEqual(gamesounds.wanted_in("attack: 14, growl; dies: 15; like: wolf", "creature"), {"attack": ["14", "growl"], "death": ["15"], "like": ["wolf"]})
        self.assertEqual(gamesounds.wanted_in("chest_wood", "placeable"), {"like": ["chest_wood"]})
        self.assertEqual(gamesounds.wanted_in(r"open: C:\my\a.wav", "placeable"), {"open": [r"C:\my\a.wav"]})
        for text, kind, why in (("sneeze: 3", "creature", "no sound 'sneeze'"), ("", "creature", "say when and what"), ("open: 3", "door", "A door gets no sounds")):
            with self.assertRaisesRegex(ValueError, why):
                gamesounds.wanted_in(text, kind)
        tables = {"soundset": hakbox.Table(b"2DA V2.0\n\n LABEL RESREF STRREF GENDER TYPE\n0 none **** **** 0 0\n1 Wolf c_wolf **** 0 4\n"),
                  "placeables": hakbox.Table(b"2DA V2.0\n\n Label StrRef ModelName SoundAppType\n0 Chest 5 plc_chest 1\n"),
                  "placeableobjsnds": hakbox.Table(b"2DA V2.0\n\n Label Opened Closed Destroyed Used Locked ArmorType\n0 none **** **** **** **** **** wood\n1 chest a b c **** d wood\n")}
        name = said("Big Goblin")
        with mock.patch.object(gamesounds, "set_of", lambda name, haks=(): {18: ("c_wolf_dead", 5)} if name == "c_wolf" else {}):
            files, fields, told = gamesounds.given_to("creature", "goblin_guard_two", {"FirstName": name, "SoundSetFile": 1}, {"attack": ["growl"]}, tables.get)
        code = gamesounds.short_of("goblin_guard_two")
        self.assertNotEqual(code, gamesounds.short_of("goblin_guard_one"))
        self.assertEqual(sorted(files), [f"{code}.ssf", f"{code}_atk1.wav", "soundset.2da"])
        self.assertEqual((fields, gamesounds.read_set(files[f"{code}.ssf"])[18][0]), ({"SoundSetFile": 2}, "c_wolf_dead"))
        files, fields, told = gamesounds.given_to("placeable", "my_chest", {"LocName": name, "Appearance": 0, "Static": 1}, {"open": ["creak"], "like": ["chest"]}, tables.get)
        self.assertEqual((sorted(files), fields), (["my_chest_o.wav", "placeableobjsnds.2da", "placeables.2da"], {"Appearance": 1}))
        row = dict(zip(tables["placeables"].columns, tables["placeables"].rows[1]))
        self.assertEqual((row["ModelName"], row["StrRef"], row["SoundAppType"]), ("plc_chest", None, "2"))
        self.assertIn("only scenery", told)
        again = gamesounds.given_to("placeable", "my_chest", {"LocName": name, "Appearance": 1, "Static": 0, "Useable": 1}, {"close": ["slam"]}, tables.get)
        self.assertEqual((again[1], len(tables["placeables"].rows)), ({"Appearance": 1}, 2))  # its row is changed, there is no second one
        self.assertNotIn("only scenery", again[2])

    def test_sounds_of_a_monster(self):
        entries = {1: ("a_bat1", 0xFFFFFFFF), 18: ("a_ded", 5)}
        self.assertEqual({k: v for k, v in gamesounds.read_set(gamesounds.write_set(entries)).items() if v[0]}, entries)
        files, said = gamesounds.sound_set("my_ape", {"attack": ["growl", "hiss"], "death": "moan"}, entries)
        made = gamesounds.read_set(files["my_ape.ssf"])
        self.assertEqual([made[n][0] for n in (1, 11, 12, 13, 18)], ["a_bat1", "my_ape_atk1", "my_ape_atk2", "my_ape_atk1", "my_ape_ded1"])
        with wave.open(io.BytesIO(files["my_ape_atk1.wav"])) as file:
            self.assertEqual((file.getnchannels(), file.getsampwidth()), (1, 2))
        self.assertNotEqual(voices.made("growl", 1), voices.made("growl", 2))
        stereo = io.BytesIO()
        with wave.open(stereo, "wb") as file:
            file.setnchannels(2)
            file.setsampwidth(1)
            file.setframerate(8000)
            file.writeframes(bytes([128, 255, 128, 0] * 2000))
        (base.HOME / "two.wav").write_bytes(stereo.getvalue())
        with wave.open(io.BytesIO(gamesounds.from_file(base.HOME / "two.wav"))) as file:
            self.assertEqual((file.getnchannels(), file.getsampwidth(), file.getframerate(), file.getnframes()), (1, 2, 8000, 4000))
        with self.assertRaisesRegex(ValueError, "no file and nothing that is made here"):
            gamesounds.sound_set("my_ape", {"attack": "meow"})

    # ---- on the page -------------------------------------------------------------------------------------
    def test_the_page_plays_them(self):
        folder = Path(tempfile.mkdtemp())
        self.web(hit())
        allowed.go_online("sounds")
        rows, _ = soundbook.find("old door", "online")
        on = scenes.Stage(folder)
        scene = json.loads((folder / "scenes" / f"{on.listen('old door', [*rows, *soundbook.find('crows', 'game')[0]])}.json").read_text("utf-8"))
        self.assertEqual((scene["title"], scene["state"], [one["take"] for one in scene["sounds"]]), ("old door", "sounds", ["1", "as_an_crow1"]))
        for one in scene["sounds"]:
            self.assertRegex(one["file"], r"^sounds/\w+\.wav$")
            self.assertEqual((folder / one["file"]).read_bytes()[:4], b"RIFF")
            self.assertEqual(len(one["wave"]), 90)
            self.assertNotIn("data", one)
        self.assertTrue(on.sound(b"ID3 and an mp3").endswith(".mp3"))
        self.assertEqual(wavebox.read((folder / on.sound(packed(tone()))).read_bytes()).rate, RATE)  # a browser doesn't know that kind, so it is unpacked
        self.assertIsNone(on.sound(b"RIFF1234WAVE and nothing else"))
        old = folder / "sounds" / "left_over.wav"
        old.write_bytes(b"x")
        base.os.utime(old, (0, 0))
        browser.tidy(folder)
        self.assertFalse(old.exists())
        self.assertTrue(all((folder / one["file"]).is_file() for one in scene["sounds"]))

    def test_the_page_lists_the_sounds_of_the_module(self):
        kind = next(one for one in switcher.SHOWS if one.name == "sound")
        entry = lambda name: gff.Struct(0, Sound=gff.ResRef(name))
        crows = written(gff.Struct(0xFFFFFFFF, LocName=said("Crows"), Tag=gff.CExoString("Crows"), Continuous=gff.Byte(0), Sounds=gff.List([entry("as_an_crow1"), entry("as_an_crow2"), entry("nowhere")])), b"UTS ")
        silent = written(gff.Struct(0xFFFFFFFF, LocName=said("Silent"), Tag=gff.CExoString("Silent"), Continuous=gff.Byte(1), Sounds=gff.List([entry("nowhere")])), b"UTS ")
        files = {"crows.uts": crows, "silent.uts": silent, "guard.utc": b"no sound"}
        rows = kind.rows(files, (), {}.get)
        self.assertEqual([(row.code, row.title, row.said) for row in rows], [("crows.uts", "Crows", "Now and then, 3 sounds"), ("silent.uts", "Silent", "On and on, 1 sound")])
        self.assertFalse(kind.drawable)
        folder = Path(tempfile.mkdtemp())
        on = scenes.Stage(folder, own=files)
        scene = json.loads((folder / "scenes" / f"{kind.drawn(on, 'crows.uts', 'Crows', state='saved')}.json").read_text("utf-8"))
        self.assertEqual([one["name"] for one in scene["sounds"]], ["Crows 1", "Crows 2"])
        with self.assertRaisesRegex(ValueError, "none of its files"):
            kind.drawn(on, "silent.uts", "Silent")

    def test_only_what_is_own_or_free_goes_to_the_phone(self):
        kind = next(one for one in switcher.SHOWS if one.name == "sound")
        tone = lambda n: wavebox.written(wavebox.Sound(22050, array.array("h", (round(9000 * math.sin(k / (9 + n))) for k in range(22050)))))
        credit = lambda name, license: f"{name}.wav | 'Door' by Ann | {license} | https://example.org | one channel, cut to length"
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(soundbook.shelf, "own", folder / "sounds"))
        self.enterContext(mock.patch.object(hakbox, "hak_path", lambda name: folder / f"{name}.hak"))
        files = {f"door_{n}.wav": tone(n) for n in range(1, 7)} | gamesounds.credited([credit("door_1", "CC0"), credit("door_2", "CC BY 4.0"), credit("door_3", "CC BY-NC 4.0")])
        hakbox.write("mine", files)
        soundbook.remember(files["door_4.wav"], "Made here")
        soundbook.remember(files["door_5.wav"], "Your own file")  # nobody knows what the sixth is: it may be one of the game that goes on and on
        entry = lambda name: gff.Struct(0, Sound=gff.ResRef(name))
        doors = written(gff.Struct(0xFFFFFFFF, LocName=said("Doors"), Tag=gff.CExoString("Doors"), Sounds=gff.List([*(entry(f"door_{n}") for n in range(1, 7)), entry("as_an_crow1")])), b"UTS ")
        on = types.SimpleNamespace(haks=("mine", "lost"), fields=lambda code: load_gff(doors)[0])
        self.assertEqual([(name, by) for name, _, by in kind.clips(on, "doors.uts", "Doors")],
                         [("Doors 1", "'Door' by Ann, CC0, https://example.org"), ("Doors 2", "'Door' by Ann, CC BY 4.0, https://example.org"), ("Doors 3", "Made here"), ("Doors 4", "Your own file")])
        with mock.patch.object(hakbox, "ours", lambda path: False):  # what somebody else put into theirs, nobody here knows
            self.assertEqual(kind.clips(on, "doors.uts", "Doors"), [])
        soundbook.shelf.folder.joinpath("own.json").unlink()
        with mock.patch.object(gamesounds, "of_the_game", lambda path: True):
            self.made("a bell and nothing else", ["bell"])
        self.assertEqual({*soundbook.origins().values()}, {"Made here"})

    def test_the_list_waits_for_no_picture(self):
        page = browser.Browser(Path(tempfile.mkdtemp()), mock.Mock(), opens=mock.Mock())
        page.start, page.tell, page.pages, page.url, page.drawn = mock.Mock(), mock.Mock(), 1, "http://127.0.0.1:1/x", mock.Mock()
        self.assertEqual(page.show("bells-1", picture=False), (None, ""))
        page.tell.assert_called_once_with(show="bells-1")
        page.drawn.assert_not_called()


class InTheWords(unittest.TestCase):
    """A sound in the words for a tool of the engine"""
    def test_a_sound_that_the_engine_cannot_use_is_made_here(self):
        import paper
        import test_smallgame
        kinds = {gff.Byte: "Active Continuous Looping Random Positional RandomPosition Times Volume PaletteID Priority", gff.Dword: "Interval IntervalVrtn Hours",
                 gff.Float: "PitchVariation RandomRangeX RandomRangeY MaxDistance MinDistance", gff.CExoString: "Tag Comment"}
        like = {field: kind("" if kind is gff.CExoString else 0) for kind, fields in kinds.items() for field in fields.split()}
        game = test_smallgame.with_castles().with_files({"visualeffects.2da": b"2DA V2.0\n\n  Label SoundImpact SoundDuration SoundCessastion\n0 X **** **** ****\n",
                       "animalcriesday.uts": written(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("animalcriesday"), LocName=said("a"), Sounds=gff.List([]), **like), b"UTS ")})
        soundbook.of_the_game.cache_clear()
        soundbook.vocabulary.cache_clear()
        self.addCleanup(soundbook.of_the_game.cache_clear)
        self.addCleanup(soundbook.vocabulary.cache_clear)
        with paper.opened(game, looks_first=True) as module:
            text = module.call("new_area", name="Castle Hall", rooms="a great hall, a cold wind now and then")[0]
            self.assertIn("Library sounds took 'a cold wind now and then', with make_sound:", text)
            text = module.call("place", area="Castle Hall", things=[{"what": "a dripping sound", "x": 15, "y": 15}])[0]
            self.assertIn("Library sounds took 'a dripping sound', with make_sound:", text)
            self.assertEqual([[tool, *values.values()] for tool, values in aurora_mcp.wish.steps][1:], [["make_sound", "a cold wind now and then", "Castle Hall"], ["make_sound", "a dripping sound", "Castle Hall", 15.0, 15.0]])
            module.yes()
            self.assertEqual(len([one for one in module.files() if one.endswith(".uts")]), 2)

    def test_only_what_is_clearly_a_sound_is_taken(self):
        take = next(tool.takes for tool in shelf.SHELF["sounds"].tools if tool.takes)
        with mock.patch.object(soundbook, "vocabulary", lambda: {*map(soundbook.stem, ("wind", "wolf", "bell", "guard"))}):
            for words, taken in (("wind now and then", True), ("a bell every 20 seconds", True), ("the sound of a wolf", True), ("a wolf", False), ("a guard at the door", False), ("a merchant comes by now and then", False)):
                with self.subTest(words):
                    self.assertEqual(bool(take([words], {"area": "Hall"})), taken)


def said(text):
    return gff.CExoLocString(0xFFFFFFFF, {base.GenderedLanguage.from_id(0): text})


def written(fields, magic):
    out = io.BytesIO()
    gff.write(out, fields, base.FileMagic(magic))
    return out.getvalue()


if __name__ == "__main__":
    unittest.main()
