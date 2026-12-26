"""A real browser without a window draws the real page of the previews, with things of a made-up game, so it works on any computer and on GitHub. All else about the page is tested in test_preview.py,
where nothing is drawn. The workflow previewer.yml sets AURORA_NEEDS_BROWSER: there a missing browser is a fault, and nothing is skipped."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from PIL import Image, ImageChops, ImageStat

import aurora_mcp
import browser
import paper
import test_smallgame

SURE = bool(os.environ.get("AURORA_NEEDS_BROWSER"))
NODE = shutil.which("node")  # before the pretend toolset puts its own programs before all others


def parts(picture, across=8, down=6):
    """How bright each part of a picture is, and how much there is to see in it -> [(mean, spread)], row by row"""
    wide, high = picture.width / across, picture.height / down
    each = [ImageStat.Stat(picture.crop((int(x * wide), int(y * high), int((x + 1) * wide), int((y + 1) * high))).convert("L")) for y in range(down) for x in range(across)]
    return [(one.mean[0], one.stddev[0]) for one in each]


@unittest.skipUnless(SURE or browser.on_windows(), "no browser here that can draw without a window")
class Drawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = cls.enterClassContext(paper.opened(test_smallgame.world(), looks_first=True))
        module.call("new_area", name="Old Keep", tileset="tkeep", rooms="a hall with a long table, two benches and a throne")
        cls.scene, cls.page = module.scenes[-1], browser.Browser(aurora_mcp.page.folder, opens=lambda url: False)
        cls.addClassCleanup(cls.page.close)

    def test_a_room_is_drawn_and_nothing_goes_wrong(self):
        shot, said = self.page.show(self.scene, 90, how="off")
        self.assertEqual(said, "")
        with Image.open(shot) as drawn:
            seen = parts(drawn.convert("RGB"))
        self.assertGreater(sum(spread > 6 for _, spread in seen), 12, f"hardly anything to see: {[(round(a), round(b)) for a, b in seen]}")
        self.assertGreater(max(mean for mean, _ in seen) - min(mean for mean, _ in seen), 20, "one color everywhere")

    def test_who_is_not_there_yet_is_pale_and_seen_through_what_hides_them(self):
        """Whoever waits in an ambush hides behind rocks, so the picture showed only rocks"""
        about, scenes = self.page.about(self.scene), self.page.folder / "scenes"
        throne = next(thing for thing in about["things"] if "throne" in thing["name"].lower())
        x, y, z = throne["at"]
        about |= {"inside": False, "eye": [x, y, z, 0, 35, 9]}  # always from the same spot
        others = [thing for thing in about["things"] if thing is not throne]

        def drawn(name, *more):
            (scenes / f"{name}.json").write_text(json.dumps(about | {"id": name, "things": [*others, *more]}), "utf-8")
            shot, said = self.page.show(name, 90, how="off")
            self.assertEqual(said, "")
            with Image.open(shot) as page:
                return page.convert("RGB")
        without, real = drawn("keep-91"), drawn("keep-92", throne)
        for name, thing, before in (("keep-93", throne | {"comes": "Ambush 1, at once"}, real), ("keep-94", throne | {"comes": "Ambush 1, at once", "at": [x, y, z - 4]}, without)):  # the second one is below the floor
            seen = drawn(name, thing)
            where = ImageChops.difference(seen, without).convert("L").point(lambda v: 255 if v > 12 else 0)
            many = ImageStat.Stat(where).sum[0] / 255
            self.assertGreater(many, 150, name)
            self.assertLess(many, seen.width * seen.height / 3, name)
            (red, _, blue), (was_red, _, was_blue) = (ImageStat.Stat(page, where).mean for page in (seen, before))
            self.assertGreater(blue - red, was_blue - was_red + 5, name)

    def test_who_was_asked_can_look_first(self):
        """After a stop the card covered what it asks about, also the button to all there is. The user has to see what was made before they say that it stays"""
        program = browser.on_windows()
        if not NODE or not program or subprocess.run([NODE, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.assertFalse(SURE, "needs Node.js 22 and a browser")
            self.skipTest("needs Node.js 22 and a browser")
        came, pressed = threading.Event(), []
        self.page.clicked = lambda *what: (pressed.append(what), came.set())
        self.page.start()
        self.page.tell(show=self.scene)
        self.page.ask({"id": "stop", "title": "Stopped", "text": "You stopped everything.", "answers": [["on", "Go on"], ["back", "Take the last step back"], ["other", "Something else"]], "words": "What shall be different?"})
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            got = subprocess.run([NODE, str(Path(__file__).with_name("page_card.mjs")), program, folder, os.environ.get("AURORA_CARD_PICTURES", ""), self.page.url], capture_output=True, text=True, encoding="utf-8",
                                 creationflags=browser.NO_WINDOW, timeout=300)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        saw = json.loads(got.stdout)
        self.assertEqual((saw["errors"], saw["writes"]), ([], "words"))
        self.assertEqual({name: (saw[name]["all"], saw[name]["look"], saw[name]["words"], saw[name]["yes"]) for name in ("large", "small", "narrow", "again")},
                         {"large": (False, True, "Look first", "hidden"), "small": (True, True, "Decide", "hidden"), "narrow": (True, True, "Decide", "hidden"), "again": (False, True, "Look first", "hidden")})
        self.assertLess(max(saw["small"]["height"], saw["narrow"]["height"]), 70)
        self.assertGreater(saw["large"]["height"], 200)
        self.assertEqual((saw["again"]["kept"], saw["gone"]), ("smaller", {"card": True, "body": "hand"}))  # the list that they opened meanwhile stays open
        self.assertTrue(came.wait(60))
        self.assertEqual(pressed, [("stop", "on", "smaller")])


if __name__ == "__main__":
    unittest.main()
