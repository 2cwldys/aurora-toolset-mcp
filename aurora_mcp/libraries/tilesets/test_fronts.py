"""Tests of fronts.py: a sentence about a new tileset that names pictures of houses. The fronts are drawn here, and neither the tile maker nor the painter is started"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from test_harness import HOME  # noqa: E402  (first: it keeps the tests away from the user's own files)

import shelf  # noqa: E402

shelf.load()

import allowed  # noqa: E402
import fronts  # noqa: E402
import gamepictures  # noqa: E402
import glb  # noqa: E402
import landwords  # noqa: E402
import painting  # noqa: E402
import wording  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pictures"))
from test_housed import LONG, POINTED, front  # noqa: E402
from test_landwords import drawn, quickly  # noqa: E402


def world():
    """The small game with the pictures for tilesets, and a picture of an inn with a chimney that its owner has put into the folder workspace: for the kept result"""
    import test_landwords
    small, out = test_landwords.world(), io.BytesIO()
    front(LONG, stones=[(400, 110, 430, 200)]).save(out, "PNG")
    return small._replace(beside={**small.beside, "workspace/old inn.png": out.getvalue()})


class Fronts(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=HOME)))
        for what in (mock.patch.object(gamepictures, "opened", drawn), mock.patch.object(landwords, "planted", quickly), mock.patch.object(allowed, "WORKSPACE", self.folder),
                     mock.patch.object(painting, "home", lambda: self.folder)):
            self.enterContext(what)
        front(LONG).save(self.folder / "my old inn.png")
        front(POINTED).save(self.folder / "hut.png")

    def design(self, text):
        design, files, told, left = landwords.design_of(text, self.folder / "room", self.folder / "sets")
        return {one["name"]: one for one in design["features"]}, files, told, left

    def test_a_house_like_a_picture(self):
        its, files, told, left = self.design("a snowy village with a cottage like my old inn.png and a witch's hut after the picture hut.png, and stone houses with slate roofs")
        self.assertEqual(left, [])
        self.assertLessEqual({"Cottage", "Witchs Hut", "House"}, its.keys())
        for name in ("Cottage", "Witchs Hut"):
            self.assertEqual(its[name]["doors"], [{"part": 0, "side": "S"}])  # the door of the game hangs there, and who goes through it is in the house
            self.assertEqual(its[name]["size"], [1, 1])
            self.assertTrue(glb.read(files[its[name]["parts"][0]["file"]]))
        self.assertTrue(any(line.startswith("Cottage, 1 x 1 tiles, after my old inn.png") for line in told), told)

    def test_all_else_is_understood_as_before(self):
        one = landwords.words_of("a snowy village with a cottage like my old inn.png, a road of mud and cliffs")
        other = landwords.words_of("a snowy village with a cottage, a road of mud and cliffs")
        self.assertEqual((one.name, one.said, one.roads, one.heights, one.land.words), (other.name, other.said, other.roads, other.heights, other.land.words))

    def test_two_of_the_same_name_are_two(self):
        its, *_ = self.design("a village with a cottage like my old inn.png and a cottage like hut.png")
        self.assertLessEqual({"Cottage", "Cottage 2"}, its.keys())

    def test_a_picture_for_a_wall_is_no_house(self):
        for text in ("a town with walls like hut.png", "a town with cottages with walls like hut.png", "a town with a road like hut.png"):
            self.assertEqual(fronts.marked(text), (text, []))

    def test_no_such_picture(self):
        with self.assertRaisesRegex(ValueError, "no picture 'nothere.png'"):
            landwords.words_of("a village with a cottage like nothere.png")

    def test_a_picture_that_shows_no_front_is_told(self):
        from PIL import Image, ImageDraw
        page = Image.new("RGB", (600, 600), "#dcdcdc")
        pen = ImageDraw.Draw(page)
        pen.polygon([(100, 430), (100, 250), (300, 130), (520, 240), (520, 410), (300, 540)], "#a08060")
        page.save(self.folder / "corner.png")
        its, _, _, left = self.design("a village with a cottage like corner.png")
        self.assertTrue(any("straight from the front" in line for line in left), left)
        self.assertIn("Cottage", its)  # it gets one made of words instead

    def test_the_picture_that_they_took_from_image_help(self):
        file = self.folder / "my old inn.png"
        (self.folder / "taken.json").write_text(json.dumps({"what": "a crooked inn", "file": str(file), "used": False}), "utf-8")
        with mock.patch.object(allowed, "opened", lambda path, write=False: Path(path)):
            _, _, told, _ = self.design("a village with a cottage and an inn")
            self.assertEqual([line.split(",")[0] for line in told if "after my old inn.png" in line], ["Inn"])
            _, _, told, _ = self.design("a village with a cottage and an inn")
        self.assertFalse([line for line in told if "after my old inn.png" in line])  # one picture, one house

    def test_houses_are_painted_from_the_front(self):
        for words, kind in (("a crooked inn", "front"), ("a dwarven smithy with a flat roof", "front"), ("a lighthouse", "front"), ("a stone bridge", "building"), ("a castle on a hill", "building"), ("a tavern sign", "flat"),
                            ("a tower shield", "shield"), ("a fishing village", "land")):
            self.assertEqual(wording.kind_of(words).name, kind, words)
        self.assertIn("no side wall", wording.asked_for("a crooked inn"))


if __name__ == "__main__":
    unittest.main()
