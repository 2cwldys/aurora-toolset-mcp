"""Tests of easel.py, which paints a model as a picture without a browser. With flat pieces of cloth that a test can count, and without the game"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from PIL import Image  # noqa: E402

import easel  # noqa: E402
import glb  # noqa: E402
import modelbox  # noqa: E402
import modeltext  # noqa: E402
import stage  # noqa: E402

AHEAD = glb.angle(180, 0)  # who looks at somebody from the front: they face north, so their right hand is at the left of the picture


def cloth(name, parent, at, picture, side=1.0, more="", kind="trimesh"):
    """An upright square that looks north, with its lower edge at that spot"""
    half = side / 2
    return (f"node {kind} {name}\n  parent {parent}\n  position {at[0]} {at[1]} {at[2]}\n  orientation 0 0 0 0\n  bitmap {picture}\n  render 1\n{more}  verts 4\n    {half} 0 0\n    {-half} 0 0\n    {-half} 0 {side}\n    {half} 0 {side}\n"
            "  tverts 4\n    0 0 0\n    1 0 0\n    1 1 0\n    0 1 0\n  faces 2\n    0 1 2 1 0 1 2 0\n    0 2 3 1 0 2 3 0\n")


def model(*nodes):
    return modeltext.from_text("\n".join(["newmodel m", "setsupermodel m NULL", "classification CHARACTER", "setanimationscale 1", "beginmodelgeom m", "node dummy m", "  parent NULL", "endnode", *(f"{node}endnode" for node in nodes),
                                          "endmodelgeom m", "donemodel m", ""]))


def flag(upper, lower):
    page = Image.new("RGB", (64, 64), upper)
    page.paste(lower, (0, 32, 64, 64))
    return modelbox.tga(page)


class Easel(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
        self.pictures = stage.Pictures(Path(folder), {"flag.tga": flag("red", "blue"), "green.tga": flag("lime", "lime")})

    def painted(self, one, frame=(-1, 1, 0, 2), pose=None, **more):
        page = easel.painted(easel.surfaces(one, self.pictures, pose=pose), (40, 40), AHEAD, frame, **more)
        return lambda x, y: page.getpixel((round(20 + x * 20), round(40 - y * 20)))

    def test_a_picture_stands_upright_and_what_is_not_there_is_clear(self):
        at = self.painted(model(cloth("flag", "m", (0, 0, 0), "flag")))
        (red, _, blue, whole), (low_red, _, low_blue, _) = at(0, 0.8), at(0, 0.2)
        self.assertTrue(whole == 255 and red > 150 > 60 > blue and low_blue > 150 > 60 > low_red, (at(0, 0.8), at(0, 0.2)))
        self.assertEqual([at(x, y)[3] for x, y in ((0, 1.5), (-0.8, 0.5), (0.8, 0.5))], [0, 0, 0])

    def test_nobody_is_seen_from_behind_and_the_nearer_one_hides_the_other(self):
        behind = easel.painted(easel.surfaces(model(cloth("flag", "m", (0, 0, 0), "flag")), self.pictures), (40, 40), glb.angle(0, 0), (-1, 1, 0, 2))
        self.assertEqual(behind.getextrema()[3], (0, 0))
        for order in ((0.2, -0.2), (-0.2, 0.2)):  # north is nearer, whatever is drawn first
            near, far = (cloth(name, "m", (0, y, 0), picture) for name, picture, y in zip(("a", "b"), ("green", "flag") if order[0] > 0 else ("flag", "green"), order))
            self.assertGreater(self.painted(model(near, far))(0, 0.8)[1], 150)

    def test_what_lies_behind_something_is_darker(self):
        both = model(cloth("wall", "m", (0, -0.03, 0), "green", 2), cloth("hand", "m", (0, 0, 0.5), "flag", 0.5))
        plain, deep = self.painted(both), self.painted(both, deep=0.9)
        self.assertLess(deep(0.29, 0.75)[1], plain(0.29, 0.75)[1])  # right beside the hand
        self.assertEqual((deep(0.9, 1.9), deep(0, 0.75)), (plain(0.9, 1.9), plain(0, 0.75)))  # far from it, and the hand itself

    def test_a_movement_says_how_they_stand(self):
        arm = "node dummy arm\n  parent m\n  position 0 0 1\n  orientation 0 0 0 0\n"
        one = model(arm, cloth("flag", "arm", (0, 0, 0), "flag"))
        spots = lambda pose: easel.box(easel.surfaces(one, self.pictures, pose=pose)[0].spots, AHEAD)
        self.assertEqual([round(v, 3) for v in spots(None)], [-0.5, 0.5, 1, 2])
        lifted = {"arm": {"place": [(0, 0.25, 0, 1), (1, 9, 9, 9)], "turn": [(0, 0, 1, 0, 0)], "size": [(0, 0.5)]}}  # moved, on its head and half as large, at the first moment of it
        self.assertEqual([round(v, 3) for v in spots(lifted)], [-0.5, 0, 0.5, 1])
        self.assertEqual(easel.surfaces(one, self.pictures)[0].stood, (0, 0, 1))

    def test_a_skin_follows_its_bones_and_tells_which(self):
        bones = "".join(f"node dummy {name}\n  parent m\n  position {x} 0 0\n  orientation 0 0 0 0\nendnode\n" for name, x in (("head_g", 0.5), ("hip", -0.5)))
        soft = cloth("robe", "m", (0, 0, 0), "flag", more="  weights 4\n    head_g 1\n    hip 1\n    hip 1\n    head_g 0.5 hip 0.5\n", kind="skin")
        one = model(bones + soft)
        robe = lambda pose=None: easel.surfaces(one, self.pictures, pose=pose)[0]
        higher = robe({"head_g": {"place": [(0, 0.5, 0, 0.4)]}})
        self.assertEqual([round(b[2] - a[2], 3) for a, b in zip(robe().spots, higher.spots)], [0.4, 0, 0, 0.2])
        self.assertEqual(higher.bones[:3], ("head_g", "hip", "hip"))
        self.assertIn(len(easel.spots_on([higher], "head")), (1, 2))  # what a frame around the head is made for
        self.assertEqual(easel.spots_on([higher], "tail"), [])


if __name__ == "__main__":
    unittest.main()
