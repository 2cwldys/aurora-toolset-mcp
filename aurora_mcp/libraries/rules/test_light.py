"""Whether the light of a spell is really seen in the preview: the page draws it in a browser without a window, and the pixels are counted. That needs a graphics card or much of the processor,
so it only runs if AURORA_PICTURES is set. The model and its picture are made up"""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and the tests beside this one
import test_spellbook  # noqa: E402  the made-up game
from PIL import Image

import browser
import hakbox
import modelbox
import scenes
import spellfx

HERE = Path(__file__).resolve().parent
FRAMES = (0.3, 0.6)  # seconds after a movement begins
ENOUGH = 60  # pixels of a picture of 640 x 480


def lit(picture, color):
    """How many pixels shine in a color: bright, clear and of its tone. The ground and the letters are neither"""
    want, count = spellfx.full(color), 0
    main = {k for k in range(3) if want[k] > max(want) * 0.8}
    for pixel in Image.open(picture).convert("RGB").get_flattened_data():
        high = max(pixel)
        count += high > 150 and high - min(pixel) > 70 and any(pixel[k] == high for k in main)
    return count


def moments(page, stage, pieces, color):
    """Each moment of a spell alone, in each of the frames -> [(its name, seconds, pixels that shine, the picture)]"""
    out = []
    for n, piece in enumerate(pieces):
        for after in FRAMES:
            scene = stage.together(f"light{n}_{int(after * 100)}", piece.thing["name"], [piece], magic=after)
            shot, trouble = page.show(scene, 40, how="off")
            if not shot:
                raise RuntimeError(trouble or "No browser on this computer can draw without a window")
            out.append((piece.thing["name"], after, lit(shot, color), shot))
    return out


class Light(test_spellbook.Made):
    def slow(self):
        """What stays on the ground: large, flat, and only three clouds in a second"""
        return self.files["vim_test.mdl"].replace(b"birthrate 20", b"birthrate 3\n  lifeexp 2\n  sizestart 0\n  sizeend 6\n  alphastart 1\n  alphaend 0\n  velocity 0\n  render Billboard_to_World_Z\n  blend Normal\n  xgrid 1\n  ygrid 1") \
            .replace(b"anim impact", b"anim duration").replace(b"vim_test", b"vdr_test")

    def test_what_stays_is_seen_after_a_while(self):
        stage = scenes.Stage(self.dir / "stage", files=self.files | {"vdr_test.mdl": self.slow()})
        self.assertEqual(stage.effect("vdr_test", "stays").thing["since"], 2)
        self.assertNotIn("since", stage.effect("vim_test", "lands").thing)

    def test_what_lies_on_the_ground_looks_up(self):
        flat = re.search(r"flat_ > 0\.5\).*?vec3\((-?)corner\.x, 0\.0, (-?)corner\.y\)", (HERE.parents[2] / "previewer" / "page" / "flames.js").read_text("utf-8"))
        x, z = (-1 if sign else 1 for sign in flat.groups())
        self.assertGreater(0 * 0 - x * z, 0)  # y of (x, 0, 0) x (0, 0, z): the side that is drawn looks up, to whoever stands there

    @unittest.skipUnless(os.environ.get("AURORA_PICTURES"), "Set AURORA_PICTURES to draw: that is heavy")
    def test_a_spell_shines_in_its_color(self):
        spot = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        for x in range(32):
            for y in range(32):
                part = max(0, 255 - int(((x - 16) ** 2 + (y - 16) ** 2) ** 0.5 * 16))
                spot.putpixel((x, y), (part, part, part, part))
        self.files["fxpa_test.tga"] = modelbox.tga(spot)
        self.files["vdr_test.mdl"] = self.slow()  # from the one that is not changed yet
        self.assertIn(b"World_Z", self.files["vdr_test.mdl"])
        self.files["vim_test.mdl"] = self.files["vim_test.mdl"].replace(b"  birthrate 20\n", b"  birthrate 40\n  lifeexp 1\n  sizestart 0.6\n  sizeend 0.9\n  alphastart 1\n  alphaend 1\n  velocity 0.3\n  render Normal\n  blend Lighten\n  xgrid 1\n  ygrid 1\n")
        effects = spellfx.Effects(lambda t: hakbox.Table(self.files[f"{t}.2da"]), self.files.get)
        self.enterContext(mock.patch.object(scenes.Stage, "person", lambda stage: None))  # nobody stands beside it for its size: there are no people in the made-up game
        page = browser.Browser(self.dir / "stage")
        self.addCleanup(page.close)
        dark = self.files["vim_test.mdl"].replace(b"birthrate 40", b"birthrate 0")
        for color in ((60, 120, 255), (60, 220, 60)):
            name, stays = effects.model("vim_test", color), effects.model("vdr_test", color)
            stage = scenes.Stage(self.dir / "stage", files=self.files | effects.files)
            for moment, after, pixels, _ in moments(page, stage, [stage.effect(name, "cast"), stage.effect(name, "lands"), stage.effect(stays, "stays")], color):
                self.assertGreater(pixels, ENOUGH, f"{moment} after {after} s is dark")
        stage = scenes.Stage(self.dir / "stage", files=self.files | {"vim_dark.mdl": dark.replace(b"vim_test", b"vim_dark")})
        self.assertLess(moments(page, stage, [stage.effect("vim_dark", "cast")], (60, 120, 255))[0][2], ENOUGH)  # or it would count the ground


if __name__ == "__main__":
    unittest.main()
