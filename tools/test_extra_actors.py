"""Tests of the lively voices: a pretend model writes the sounds. Nothing is downloaded or heard, and no graphics card is needed"""
import importlib
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import actors
import engine
import extra_actors
import extra_pictures
import turns
from test_extra_voices import sound

DWARF = {"how": "a dwarf", "said": "Halt!", "seed": 3, "codes": ""}


class Actors(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.it = extra_actors.Actors()
        self.it.home = self.home
        self.asked, self.fails = [], ""
        self.enterContext(mock.patch.dict("os.environ"))
        extra_actors.os.environ.pop("AURORA_GPU_GB", None)
        self.enterContext(mock.patch.object(engine, "cards", lambda: [("NVIDIA GeForce RTX 5060 Ti", 15.9)]))
        self.enterContext(mock.patch.object(turns, "game", lambda: ""))
        self.enterContext(mock.patch.object(turns, "run", self.run_))
        self.rested = self.enterContext(mock.patch.multiple(extra_pictures, models_there=lambda: [("qwen3.5:9b", 7.0)], language_model_rests=mock.DEFAULT))["language_model_rests"]
        self.enterContext(mock.patch.object(extra_pictures.graphics, "memory", lambda: None))
        self.enterContext(mock.patch.object(turns, "main_folder", lambda: self.home))
        for one in self.it.pieces():
            (self.home / one.into).mkdir(parents=True, exist_ok=True)
            if not one.packed:
                with open(self.home / one.into / one.name, "wb") as file:
                    file.truncate(one.size) if one.size < 1e6 else None
        self.enterContext(mock.patch.object(self.it, "missing", lambda size="": []))

    def run_(self, command, who, timeout=0, folder=None, kind="", patience=0):
        """What actors.py would do"""
        self.asked.append((asked := json.loads(Path(command[-2]).read_text("utf-8"))) | {"kind": kind})
        if not self.fails:
            for one in asked["lines"]:
                Path(one["file"]).write_bytes(sound())
            if any(not one["codes"] for one in asked["voices"].values()):
                Path(command[-2]).with_name("voices.json").write_text(json.dumps({name: one | {"codes": one["codes"] or f"codes of {name}"} for name, one in asked["voices"].items()}), "utf-8")
        return subprocess.CompletedProcess(command, int(bool(self.fails)), "", self.fails)

    def test_whoever_has_spoken_goes_on_in_the_same_voice(self):
        sounds, voices = self.it.speak({"a": DWARF}, [{"text": "Aye.", "voice": "a", "how": "a dwarf"}])
        self.assertEqual((len(sounds), voices["a"]), (1, DWARF | {"codes": "codes of a"}))
        _, again = self.it.speak(voices, [{"text": "No.", "voice": "a", "how": "a dwarf"}])
        self.assertEqual((again, self.asked[1]["voices"]), (voices, voices))  # nothing new was made of them
        self.assertEqual(({one["kind"] for one in self.asked}, self.rested.call_count), ({turns.CARD}, 2))  # in the line for the card, and the local model has left it

    def test_a_computer_without_such_a_card_takes_the_smaller_ones(self):
        for cards, fits in (([], False), ([("AMD Radeon RX 7900", 24)], False), ([("NVIDIA GeForce GTX 1650", 4)], False), ([("NVIDIA GeForce RTX 2060", 6)], True)):
            with self.subTest(cards=cards), mock.patch.object(engine, "cards", lambda cards=cards: cards):
                self.assertEqual(not self.it.unfit(), fits)
        extra_actors.os.environ["AURORA_GPU_GB"] = "16"
        self.assertIn("Windows only", self.it.unfit())
        small, said = extras.named("voices"), []
        self.it.home = self.home / "nothing"
        with mock.patch.object(extras, "named", {"actors": self.it, "voices": small}.get), mock.patch.object(small, "installed", lambda: False), mock.patch("builtins.input", lambda _: "no"), mock.patch("builtins.print", lambda *words: said.append(" ".join(map(str, words)))):
            self.assertEqual(extras.main(["actors"]), 1)
        self.assertIn("the smaller ones", said[0])
        self.assertIn("Kokoro", said[1])

    def test_not_beside_a_game_and_a_fault_is_told(self):
        self.fails = "Traceback\nRuntimeError: the driver is too old"
        with self.assertRaisesRegex(extras.Problem, "the driver is too old"):
            self.it.speak({"a": DWARF}, [])
        with mock.patch.object(turns, "game", lambda: "Neverwinter Nights"), self.assertRaisesRegex(extras.Problem, "Neverwinter Nights is running"):
            self.it.speak({"a": DWARF}, [])
        self.assertEqual(len(self.asked), 1)

    def test_what_nobody_reads_stays_packed(self):
        import zipfile
        with zipfile.ZipFile(archive := self.home / "a.whl", "w") as packed:
            for name in ("torch/include/a_long_name.h", "torch/lib/c10.lib", "torch/lib/c10.dll", "torch/testing/__init__.py", "networkx/tests/test_a.py", "networkx/a.py"):
                packed.writestr(name, "x")
        extras.unpacked([archive], self.home / "out", self.it.leaves)
        self.assertEqual(sorted(path.relative_to(self.home / "out").as_posix() for path in (self.home / "out").rglob("*") if path.is_file()), ["networkx/a.py", "torch/lib/c10.dll", "torch/testing/__init__.py"])


class Speaking(unittest.TestCase):
    """actors.py, without its model"""
    def test_a_line_that_broke_off_or_found_no_end_is_heard_as_wrong(self):
        long = "The road to the old mill is not safe after dark."
        self.assertEqual([actors.sounds_right(*one) for one in ((long, 3.2, 0.5), (long, 0.4, 0.5), (long, 40, 0.5), (long, 3.2, 0.001), ("Aye.", 0.7, 0.5), ("Aye.", 9, 0.5))], [True, False, False, False, True, False])

    def test_such_a_line_is_tried_again_with_another_seed(self):
        class Sound(list):
            def __abs__(self): return self
            def max(self, initial=0): return 0.5
        stage, seeds = actors.Stage.__new__(actors.Stage), []
        stage.at_once = 2
        stage.says = lambda some, seed: seeds.append((len(some), seed)) or [("codes", Sound([0] * (100 if text == "broken" and seed < 1000 else 24000))) for text, _, _ in some]
        done = stage.all([("whole", "", None), ("broken", "", None), ("other", "", None)], [5, 6, 7])
        self.assertEqual([len(sound) for _, sound in done], [24000] * 3)
        self.assertEqual(seeds, [(2, 5), (1, 6), (1, 1006)])
        stage.says = lambda some, seed: [("codes", Sound([0] * 10)) for _ in some]
        with self.assertRaisesRegex(SystemExit, "nothing good came of: 'whole'"):
            stage.all([("whole", "", None)], [5])

    def test_what_the_package_never_uses_need_not_be_there(self):
        """librosa and others would be 300 MB more. Only its own files get an empty one, everybody else hears that it isn't there"""
        finder = actors.LeftOut()
        self.enterContext(mock.patch.object(sys, "meta_path", [finder, *sys.meta_path]))
        self.enterContext(mock.patch.dict(sys.modules))
        with self.assertRaises(ImportError):
            importlib.import_module("librosa")
        space = types.SimpleNamespace()
        exec(compile("from librosa.filters import mel\nimport sox\nit = mel, sox", "C:/program/qwen_tts/core/a.py", "exec"), space.__dict__)
        self.assertTrue(all(space.it))


if __name__ == "__main__":
    unittest.main()
