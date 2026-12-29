"""Tests of the camera behind somebody who plays (follows() in page/play.js): nothing may stand between it and them, and it may not sway. With the real three.js and without a browser: see eye_alone.mjs"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aurora_mcp"))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402

FAR = 7.5  # meters: the camera at first


class TheEye(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("node"):
            raise unittest.SkipTest("Node.js is not here")
        got = subprocess.run([shutil.which("node"), str(HERE / "eye_alone.mjs"), (HERE / "page").as_uri() + "/", (HERE.parent / "previewer/three/three.core.js").as_uri()], capture_output=True, text=True,
                             encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120, creationflags=browser.NO_WINDOW)
        if got.returncode or got.stderr:
            raise AssertionError(got.stderr or got.returncode)
        cls.said = json.loads(got.stdout)

    def test_nothing_hides_whoever_fights(self):
        """The camera turns to the side when a fight begins, and a beam under the ceiling, a pillar or a lamp came between for up to half a second. A lamp that somebody had put there stayed there"""
        for case in ("beam", "low", "pillar", "lamp"):
            for rate, got in self.said[case].items():
                with self.subTest(case=case, pictures_in_a_second=rate):
                    self.assertEqual(got["hides"], 0)
                    self.assertLess(got["far"], 5, "it has come past what stood there")
                    self.assertLess(got["sways"], 0.15, "and stays there")

    def test_it_comes_closer_and_doesnt_jump(self):
        for case in ("beam", "low", "pillar", "lamp", "passes"):
            with self.subTest(case=case):
                self.assertLess(self.said[case]["60"]["jumps"], 0.6)

    def test_it_doesnt_sway_under_one_beam_after_the_other(self):
        for rate, got in self.said["passes"].items():
            with self.subTest(pictures_in_a_second=rate):
                self.assertEqual((got["hides"], got["sways"]), (0, 0))

    def test_it_stays_with_them_while_an_agent_builds(self):
        """Each change brought a new scene with the lens for a whole area. The camera went off to 20 meters and never came back"""
        self.assertEqual(self.said["built"], {"jumps": 0, "lens": [1.2, 50]})

    def test_it_doesnt_turn_against_a_hand(self):
        """Whoever walks and turns the picture with the mouse meanwhile had the camera against them"""
        self.assertEqual(self.said["turns"]["held"], 0)
        self.assertGreater(self.said["turns"]["free"], 20)
        page = (HERE / "page/play.js").read_text(encoding="utf-8")
        self.assertEqual([page.count(f"this.drags = {it}") for it in ("true", "false")], [1, 1], "and the page says when they do")

    def test_neither_a_counter_nor_people_bring_it_closer(self):
        """One looks over the counter, and people go on again"""
        for case in ("counter", "people"):
            self.assertEqual({got["far"] for got in self.said[case].values()}, {FAR}, case)


if __name__ == "__main__":
    unittest.main()
