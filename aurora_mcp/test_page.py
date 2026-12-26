"""A real browser without a window draws the real page of the previews, with things of a made-up game, so it works on any computer and on GitHub. All else about the page is tested in test_preview.py,
where nothing is drawn. The workflow previewer.yml sets AURORA_NEEDS_BROWSER: there a missing browser is a fault, and nothing is skipped."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from PIL import Image, ImageStat

import aurora_mcp
import browser
import paper
import test_smallgame

SURE = bool(os.environ.get("AURORA_NEEDS_BROWSER"))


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


if __name__ == "__main__":
    unittest.main()
