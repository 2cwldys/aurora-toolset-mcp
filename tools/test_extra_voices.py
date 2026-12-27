"""Tests of the natural voices: a pretend speaker writes the sounds, and a pretend espeak-ng knows a few words. Nothing is downloaded or heard"""
import io
import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import extra_voices
import kokoro
import turns

SAID = {"near the fire": "nˈi^ə ðə fˈa^ɪ^ə", "there": "ðˈe^ə", "gold": "ɡˈə^ʊld", "a mage": "ɐ mˈe^ɪd^ʒ", "bottle": "bˈɒtə^l", "wait": "wˈe^ɪt"}


def sound(seconds=3.0, rate=24000):
    with wave.open(file := io.BytesIO(), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(b"\1\0" * round(seconds * rate))
    return file.getvalue()


class Text(unittest.TestCase):
    """From words to the sounds that Kokoro knows"""
    def test_every_vowel_arrives_as_it_was_learned(self):
        self.assertEqual(kokoro.written("near the fire, there... gold! wait - a mage: bottle?", SAID.get), "nˈɪə ðə fˈIə, ðˈɛː… ɡˈQld! wˈAt— ə mˈAʤ: bˈɒtᵊl?")
        self.assertEqual(kokoro.learned("bˈʌtn̩"), "bˈʌtᵊn")

    def test_nothing_of_a_long_text_is_lost(self):
        """It can say about 480 sounds in one go. What was longer was cut off once"""
        long = ("abc def " * 30 + ", ") * 5 + "end. And one more."
        for most in (100, 480):
            parts = kokoro.pieces(long, most)
            self.assertLessEqual(max(map(len, parts)), most)
            self.assertEqual("".join("".join(parts).split()), "".join(long.split()))
        self.assertEqual(kokoro.pieces("One. Two! Three? Four", 10), ["One. Two!", "Three?", "Four"])
        self.assertEqual((kokoro.pieces("Halt!"), kokoro.pieces("")), (["Halt!"], []))


class Voices(unittest.TestCase):
    PEOPLE = [f"person {n}" for n in range(200)]

    def test_everybody_has_another_voice_and_keeps_it(self):
        for sex in ("man", "woman"):
            all_ = [extra_voices.mixed(sex, who) for who in self.PEOPLE]
            self.assertEqual(all_, [extra_voices.mixed(sex, who) for who in self.PEOPLE])
            self.assertGreater(len({json.dumps(one, sort_keys=True) for one in all_}), 190)
            for one in all_:
                self.assertAlmostEqual(sum(one.values()), 1, places=2)
                self.assertGreaterEqual(max(one.values()), 0.55)
                self.assertTrue(max(one, key=one.get).startswith("b"), "the larger part is a British voice")

    def test_a_giant_has_a_deep_one_and_a_goblin_a_high_one(self):
        height = lambda born: sum(sum(part * (extra_voices.MEN | extra_voices.BESIDE["man"])[name] for name, part in extra_voices.mixed("man", who, born).items()) for who in self.PEOPLE) / len(self.PEOPLE)
        deep, usual, high = map(height, (0.78, 1.0, 1.24))
        self.assertLess(deep, usual - 8)
        self.assertGreater(high, usual + 8)
        for born, says in ((0.78, self.assertLess), (1.24, self.assertGreater)):
            says(sum(extra_voices.nature(extra_voices.mixed("man", who, born), born) for who in self.PEOPLE) / 200, 1)  # so it is played that much less slowly, or less fast
        self.assertEqual({extra_voices.nature(extra_voices.mixed("woman", who)) for who in self.PEOPLE}, {1.0})

    def test_a_womans_whisper_is_a_real_one(self):
        self.assertEqual(extra_voices.mixed("woman", "Sera", whispers=True)["af_nicole"], 0.6)
        self.assertNotIn("af_nicole", extra_voices.mixed("man", "Rolf", whispers=True))
        self.assertGreater(extra_voices.nature(extra_voices.mixed("woman", "Sera", 1.2, True), 1.2), 0.9)

    def test_each_voice_that_is_used_is_fetched(self):
        fetched = {Path(one["file"]).stem for one in extra_voices.here.pinned["model"]["files"]}
        self.assertLessEqual({*extra_voices.MEN, *extra_voices.WOMEN, *extra_voices.BESIDE["man"], *extra_voices.BESIDE["woman"], *extra_voices.WHISPERS}, fetched)


class Speaking(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="voices_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.voices = extra_voices.Narrator()
        self.home = self.voices.home = Path(folder.name).resolve() / "voices"
        self.asked, self.long, self.fails, self.others = [], 3.0, "", []
        for what in (mock.patch.object(turns, "run", self.spoken), mock.patch.object(turns, "game", lambda: ""), mock.patch.object(turns, "others", lambda kind: self.others)):
            what.start()
            self.addCleanup(what.stop)

    def is_here(self):
        self.voices.pinned = json.loads(json.dumps(self.voices.pinned))
        for one in self.voices.pinned["model"]["files"]:
            one["size"] = 1
        (self.home / "program").mkdir(parents=True)
        for one in self.voices.pieces():
            if not one.packed:
                (self.home / one.into).mkdir(parents=True, exist_ok=True)
                (self.home / one.into / one.name).write_bytes(b"x")

    def spoken(self, command, who, timeout=0, folder=None, kind=""):
        lines = json.loads(Path(command[-2]).read_text("utf-8"))
        self.asked.append((lines, folder.name, kind))
        for one in lines if not self.fails else ():
            Path(one["file"]).write_bytes(sound(self.long, one["rate"]))
        return mock.Mock(returncode=1 if self.fails else 0, stdout="", stderr=self.fails)

    def test_who_is_higher_is_played_faster_and_speaks_slower(self):
        self.is_here()
        said = self.voices.speak([{"text": "Halt!", "voice": {"bm_george": 1.0}, "high": 1.25, "fast": 1.0}, {"text": "Hm.", "voice": {"bm_lewis": 1.0}}])
        (lines, folder, kind), = self.asked
        self.assertEqual([(one["speed"], one["rate"]) for one in lines], [(0.8, 30000), (1.0, 24000)])
        self.assertEqual((folder, kind, [one[:4] for one in said]), ("program", turns.BIG, [b"RIFF", b"RIFF"]))
        self.others = ["a", "b"]  # both big places are taken: nobody waits, it takes a small one
        self.voices.speak([{"text": "Halt!", "voice": {"bm_george": 1.0}}])
        self.assertEqual(self.asked[-1][2], turns.SMALL)

    def test_a_speaker_that_fails_says_why(self):
        with self.assertRaisesRegex(extras.NotThere, r"isn't here yet\. It would be .*379 MB in all from files\.pythonhosted\.org and huggingface\.co"):
            self.voices.speak([{"text": "Halt!", "voice": {}}])
        self.is_here()
        self.fails = "Traceback\nImportError: DLL load failed"
        with self.assertRaisesRegex(extras.Problem, "said nothing: .*DLL load failed"):
            self.voices.works("program")
        self.fails, self.long = "", 0.2
        with self.assertRaisesRegex(extras.Problem, "hardly anything"):
            self.voices.works("program")

    def test_the_newest_programs_are_those_for_this_python(self):
        def asked(url):
            package = url.split("/")[-2]
            one = next(one for one in self.voices.pinned["program"] if one["package"] == package)
            old = one["file"].split("-")[1]
            files = [one["file"].replace(old, "99.1"), one["file"].replace(old, "99.1").replace("win_amd64", "win_arm64").replace("none-any", "none-linux")]
            return {"info": {"version": "99.1"}, "urls": [{"filename": name, "url": f"https://files.pythonhosted.org/packages/aa/bb/cc/{name}", "size": 9, "digests": {"sha256": "ab"}} for name in reversed(files)]}
        with mock.patch.object(extras, "asked", asked):
            version, pieces = self.voices.newest()
        self.assertEqual((version, len(pieces)), ("onnxruntime 99.1, numpy 99.1, espeakng-loader 99.1", len(self.voices.pinned["program"])))
        self.assertTrue(all("99.1" in one.name and "arm64" not in one.name and "linux" not in one.name for one in pieces))
        with mock.patch.object(extras, "asked", lambda url: {"info": {"version": "99.2"}, "urls": []}):  # nothing for this Python yet
            self.assertIsNone(self.voices.newest())


if __name__ == "__main__":
    unittest.main()
