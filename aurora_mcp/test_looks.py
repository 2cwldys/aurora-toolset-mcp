"""How the first picture of a preview is measured (looks.py), with made-up pictures: no browser draws here. Real ones are drawn for the kept results that hold such numbers: kept.py check --drawn."""
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

import browser
import looks

GOOD = looks.Look(seen=3, people=10, tall=36, blocked=7, bright=82, black=0, corner=34, wide=100, high=81)


def picture(box=(192, 96, 767, 623), color=(150, 130, 110), top=(60, 64, 72), foot=(90, 94, 102), size=(960, 720)):
    """Something before the backdrop of the page, which is another color above than below"""
    out = Image.new("RGB", size)
    draw = ImageDraw.Draw(out)
    for y in range(size[1]):
        draw.line((0, y, size[0], y), tuple(round(a + (b - a) * y / size[1]) for a, b in zip(top, foot)))
    if box:
        draw.rectangle(box, color)
    return out


class Measured(unittest.TestCase):
    def test_what_fills_the_picture_and_how_bright_it_is(self):
        look = looks.read(picture())
        self.assertEqual((look.wide, look.high, look.black), (60, 73, 0))  # 576 of 960 dots, and 528 of 720
        self.assertTrue(110 < look.bright < 125, look)
        self.assertTrue(60 <= look.corner <= 66, look)
        self.assertEqual(looks.read(picture(box=None))[-2:], (0, 0))  # nothing but the backdrop

    def test_what_only_the_page_knows_it_tells_itself(self):
        look = looks.read(picture(), {"people": [3, 10], "tall": 0.364, "blocked": 0.07})
        self.assertEqual(look[:4], (3, 10, 36, 7))
        self.assertEqual(looks.read(picture(), None)[:4], (0, 0, 0, 0))  # a door has no people

    def test_the_dark_is_seen(self):
        look = looks.read(picture(color=(9, 8, 7), top=(12, 12, 14), foot=(12, 12, 14)))
        self.assertEqual((look.black, look.corner), (100, 12))
        half = looks.read(picture(box=(0, 0, 479, 719), color=(4, 4, 4)))
        self.assertTrue(45 <= half.black <= 55, half)


class Limits(unittest.TestCase):
    """What nobody wants to look at is told in words. Each of these pictures was seen once"""
    def test_a_good_picture_has_no_fault(self):
        self.assertEqual(looks.faults(GOOD, area=True, inside=True), [])
        self.assertEqual(looks.faults(GOOD._replace(seen=4, people=4, bright=78, wide=76, high=80)), [])
        self.assertEqual(looks.faults(GOOD._replace(seen=0, people=0, tall=0)), [])  # a table has no people, and lacks none

    def test_each_fault_is_told(self):
        for change, inside, words in (({"bright": 40}, True, "it is too dark to see much: its middle has 40 of 255, and 67 is the least"), ({"black": 40}, True, "40 % of it is nearly black"),
                                      ({"corner": 0}, True, "behind the room there is nothing but black"), ({"blocked": 40}, True, "a wall is right before the eye and takes 40 % of it"),
                                      ({"wide": 30, "high": 41}, False, "small in the middle of nothing: it takes 41 %"), ({"seen": 2}, True, "only 2 of 10 people are seen"),
                                      ({"seen": 0, "people": 1, "tall": 0}, True, "only 0 of 1 people are seen"), ({"tall": 6}, True, "its people are too small to be recognized: the tallest takes 6 %")):
            with self.subTest(change):
                fault, = looks.faults(GOOD._replace(**change), area=True, inside=inside)
                self.assertIn(words, fault)
        self.assertEqual(looks.faults(GOOD._replace(bright=67), area=True, inside=True), [])  # "67 of 255, and 67 is the least" is no fault
        self.assertEqual(looks.faults(GOOD._replace(bright=60)), [])  # one thing before the backdrop may be darker than a whole area

    def test_the_page_lends_as_much_light_as_is_asked_for_here(self):
        said = (browser.HERE.parent / "previewer" / "page" / "album.js").read_text("utf-8")
        self.assertEqual({kind: int(day) for kind, day in re.findall(r"(area|thing): \{ day: (\d+)", re.search(r"const LIGHT = (.+)", said)[1])}, looks.GOALS)


class Kept(unittest.TestCase):
    def test_the_numbers_go_into_a_line_and_back(self):
        line = looks.told(GOOD)
        self.assertEqual(line, "people 3 of 10, the tallest 36 %, blocked 7 %, bright 82, black 0 %, darkest corner 34, fills 100 x 81 %")
        self.assertEqual(looks.kept(line), GOOD)
        with self.assertRaisesRegex(ValueError, "These are no numbers of a picture: 'people three of 10'"):
            looks.kept("people three of 10")

    def test_what_another_browser_does_is_no_difference(self):
        self.assertEqual(looks.apart(GOOD, GOOD._replace(bright=89, black=3, wide=96, corner=40)), [])
        self.assertEqual(looks.apart(GOOD, GOOD._replace(seen=2, bright=60)), ["how many people are seen: 3 was kept, 2 is it now", "how bright its middle is, of 255: 82 was kept, 60 is it now"])


class Taken(unittest.TestCase):
    """The page and the phone are stand-ins"""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.did, before = [], browser.in_the_way
        picture().save(Path(folder.name) / "view.png")
        about = {"hall": {"title": "Throne\nRoom", "tiles": [1], "inside": True}, "bell": {"title": "Bell", "sounds": [1]}, "book": {"title": "Book", "read": [1]}, "dog": {"title": "Dog"}}

        def take(scene, photo, seconds):
            self.did.append((scene, photo, browser.in_the_way()))
            if scene == "dog":
                raise RuntimeError("No browser could draw it")
            return {"photo": "view.png", "looks": {"people": [0, 6], "tall": 0, "blocked": 0.5}}
        self.server = SimpleNamespace(page=SimpleNamespace(about=about.get, close=lambda: self.did.append("page closed")), phone=SimpleNamespace(folder=Path(folder.name), take=take, stop=lambda: self.did.append("browser ended")))
        self.addCleanup(lambda: self.assertIs(browser.in_the_way, before))

    def test_each_preview_is_drawn_once_by_the_processor(self):
        """A graphics card draws a little differently than the next one, and the user may need theirs"""
        (title, seen), = looks.taken(self.server, ["hall", "bell", "book", "hall"]).items()
        self.assertEqual((title, seen.look[:4], seen.picture.size), ("Throne Room", (0, 6, 0, 50), (960, 720)))
        self.assertEqual([fault.split(":")[0].split(" and ")[0] for fault in seen.faults], ["a wall is right before the eye", "only 0 of 6 people are seen"])
        self.assertEqual(self.did, [("hall", "view", browser.BUSY[3]), "browser ended", "page closed"])

    def test_no_browser_stays_behind(self):
        with self.assertRaisesRegex(RuntimeError, "No browser could draw it"):
            looks.taken(self.server, ["dog"])
        self.assertEqual(self.did[1:], ["browser ended", "page closed"])


if __name__ == "__main__":
    unittest.main()
