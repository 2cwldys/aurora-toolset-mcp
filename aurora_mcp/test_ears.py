"""Tests of how the page plays an area (previewer/page/earshot.js) when somebody goes on, when answers are late and when files are broken. Without a browser and without a sound, see ears_unheard.mjs"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402

PAGE = HERE.parent / "previewer/page/earshot.js"
CLOSER = "Come closer to hear what lies here and there"


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class WhoeverGoesOn(unittest.TestCase):
    def heard(self, case):
        got = subprocess.run([shutil.which("node"), str(HERE / "ears_unheard.mjs"), str(PAGE), case], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        return json.loads(got.stdout)

    def test_what_isnt_there_any_more_gets_softer_before_it_ends(self):
        old, new = self.heard("leaves")
        self.assertEqual((old["file"], new["file"]), ("A tune", "Another tune"))
        self.assertGreater(old["stops"], 0, "it has a moment in which it gets softer")
        self.assertEqual(old["level"], 0, "cut off at its full loudness it cracks")
        self.assertGreater(new["level"], 0)
        self.assertIsNone(new["stops"])

    def test_the_same_music_goes_on_and_is_as_loud_as_before(self):
        only, = self.heard("stays")
        self.assertEqual((only["file"], only["stops"]), ("A tune", None))
        self.assertGreater(only["level"], 0)

    def test_the_line_tells_of_the_area_that_is_there(self):
        self.assertEqual(self.heard("words"), ["A tune", CLOSER, "Silence", CLOSER, "A tune"])

    def test_the_last_question_counts_and_not_the_last_answer(self):
        self.assertEqual(self.heard("overtaken"), "The new tune")

    def test_it_begins_where_they_are_by_then(self):
        self.assertEqual(self.heard("crossed"), {"line": "The cellar", "heard": ["The cellar"]})

    def test_whoever_ends_it_at_once_hears_nothing(self):
        self.assertEqual(self.heard("ended"), {"on": False, "button": "false", "line": False, "heard": 0})

    def test_a_file_that_didnt_come_is_asked_for_again(self):
        self.assertEqual(self.heard("dropped"), {"asked": 2, "heard": 2}, "the first time the line broke, the second time it came, and then it is kept")

    def test_a_block_without_a_size_is_no_sound(self):
        self.assertEqual(self.heard("endless"), [65, None])


if __name__ == "__main__":
    unittest.main()
