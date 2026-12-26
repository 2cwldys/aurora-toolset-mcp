"""Tests of pictures before models: from the user's words to the words for the painter, what a picture shows in words and numbers, and how the user takes one. A pretend painter draws them with a few
strokes, so nothing is downloaded, and the graphics card has nothing to do"""
import os
import re
import shutil
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image, ImageDraw  # noqa: E402

import aurora_mcp  # noqa: E402
import glimpse  # noqa: E402
import painting  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402
import wording  # noqa: E402

WISH = "a dwarven war hammer with glowing blue runes"


def hammer(turn=0, size=(320, 320)):
    """A brown haft with an iron head on it, on a plain ground"""
    picture = Image.new("RGB", size, "#d2d2d2")
    pen, (wide, high) = ImageDraw.Draw(picture), size
    pen.rectangle((wide * 0.47, high * 0.1, wide * 0.53, high * 0.92), fill="#6b4423")
    pen.rectangle((wide * 0.28, high * 0.12, wide * 0.72, high * 0.34), fill="#3c4048")
    return picture.rotate(turn) if turn else picture


class Painter:
    """What local_agent/pictures.py would do"""
    GB = 1024 ** 3

    def __init__(self, folder, here=True, card="large"):
        self.HOME, self.here, self.card, self.painted, self.fetches, self.fails, self.news = folder, here, card, [], [], "", []
        self.engine = types.SimpleNamespace(room=lambda *_: None)

    def installed(self):
        return self.here

    def advised(self):
        return self.card

    which = advised

    def to_download(self, size):
        return 7_200_000_000

    def install(self, size, tells):
        self.fetches.append(size)
        for name, whole in (("program", 33_000_000), ("model", 7_167_000_000)):
            tells(name, whole, whole)
        if self.fails:
            raise ValueError(self.fails)
        self.here = True

    def is_due(self):
        return bool(self.news)

    def renew(self, say):
        return self.news.pop()

    def paint(self, words, into, many=3, like=(), shape="square"):
        self.painted.append((words, many, [Path(one).name for one in like], shape))
        into.mkdir(parents=True, exist_ok=True)
        for n in range(many):
            hammer(n * 90).save(into / f"{n + 1}.png")
        return [into / f"{n + 1}.png" for n in range(many)]


class Words(unittest.TestCase):
    def test_what_it_is_says_how_it_is_shown(self):
        for words, kind in ((WISH, "weapon"), ("a tavern sign with a silver raven", "flat"), ("a dragon helmet", "helmet"), ("a shield with a dragon on it", "shield"), ("a red robe with a gold hem", "armor"),
                            ("a fire breathing dragon", "creature"), ("an old innkeeper with a beard", "person"), ("the throne room of a dwarven king", "room"), ("a watchtower at the river", "building"), ("an old windmill", "building"), ("a gatehouse", "building"),
                            ("a village in the snow", "land"), ("a chest", "thing"), ("something odd", "thing")):
            self.assertEqual(wording.kind_of(words).name, kind, words)

    def test_the_users_own_words_stand_first_and_unchanged(self):
        said = wording.asked_for(f" {WISH}. ")
        self.assertTrue(said.startswith("A dwarven war hammer with glowing blue runes. Shown is the whole weapon"), said)
        for part in ("Broad, low and heavy", "Plain light gray background", "no text", "early 2000s"):  # how dwarves forge, and what a modeler needs
            self.assertIn(part, said)
        said = wording.asked_for("a gate", place="Drow Interior", different="with a skull above it.", like=True)
        self.assertLess(said.index("A gate."), said.index("with a skull above it."))
        self.assertIn("It has the build and the proportions of the thing on the given picture", said)
        self.assertIn("It belongs into this place: deep under the earth, black rock, glowing mushrooms.", said)
        self.assertIn("The place: deep snow, icicles, a cold low sun.", wording.asked_for("a mountain valley", place="a snowy pass"))
        self.assertIn("The place: a quiet orchard.", wording.asked_for("a mountain valley", place="a quiet orchard"))
        self.assertIn("No people", wording.asked_for("the throne room of a dwarven king"))

    def test_nobody_is_painted_naked(self):
        for words in ("a naked elf", "a topless mermaid", "erotic mural"):
            self.assertIn("No pictures of naked people", wording.refused(words), words)
        for words in (WISH, "a breastplate of steel", "a chest", "Sussex, a village"):
            self.assertEqual(wording.refused(words), "", words)

    def test_the_helmet_hides_the_face(self):
        self.assertIn("a closed helmet that covers the whole face", wording.asked_for("a paladin's helmet with wings"))

    def test_every_word_of_the_tables_works(self):
        for table in (wording.PEOPLES, wording.PLACES):
            for pattern in table:
                re.compile(pattern)
        self.assertEqual(len({kind.name for kind in wording.KINDS}), len(wording.KINDS))
        self.assertEqual({kind.shape for kind in wording.KINDS}, {"square", "wide", "tall"})


class Seen(unittest.TestCase):
    """For an agent that sees no pictures"""
    def test_an_outline_in_numbers(self):
        said = glimpse.seen(hammer())
        self.assertRegex(said[0], r"^It is 1\.\d times as high as wide$")
        self.assertRegex(said[1], r"^How wide it is, in parts of a hundred of its widest place: top 100, upper part \d+, middle \d\d?, lower part \d\d?, bottom \d\d?$")
        self.assertEqual(said[2], "Its left and right side are the same")
        self.assertIn("bottom brown", said[3].replace("dark brown", "brown"))

    def test_what_lies_on_its_side_is_read_from_end_to_end(self):
        picture = Image.new("RGB", (480, 320), "#d2d2d2")
        pen = ImageDraw.Draw(picture)
        pen.rectangle((40, 150, 440, 165), fill="#6b4423")
        pen.rectangle((40, 110, 110, 205), fill="#3c4048")
        said = glimpse.seen(picture)
        self.assertRegex(said[0], r"^It is \d\.\d times as wide as high$")
        self.assertRegex(said[1], r"^How thick it is, .*: left end 100, left of the middle \d\d?, middle \d\d?, right of the middle \d\d?, right end \d\d?$")

    def test_a_view_has_no_outline(self):
        picture = Image.new("RGB", (300, 200), "#88aadd")
        ImageDraw.Draw(picture).rectangle((0, 90, 300, 200), fill="#3a6b2a")
        said = glimpse.seen(picture)
        self.assertEqual(len(said), 1)
        self.assertRegex(said[0], r"^Colors: above .*; below .*green")


class Imagined(unittest.TestCase):
    """The tool, in the small game that the tests make up"""
    def setUp(self):
        self.enterContext(mock.patch.multiple(painting, fetching=None, renewing=None))
        self.enterContext(mock.patch.object(painting, "news", []))
        self.module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=True))
        self.enterContext(mock.patch.object(painting.turns, "game", lambda: ""))
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.painter = Painter(self.folder)
        self.enterContext(mock.patch.object(painting, "painter", lambda: self.painter))
        self.takes = []  # what the user presses for each round of pictures
        self.rounds = []
        self.enterContext(mock.patch.object(aurora_mcp, "choose", self.choose))
        self.enterContext(mock.patch.object(shelf.bench, "choose", self.choose))
        self.likes("on")

    @staticmethod
    def likes(choice):
        os.environ["AURORA_IMAGE_HELP"] = choice  # paper.opened puts all of them back

    def choose(self, title, rows, then, more="", said=""):
        self.rounds.append((title, len(rows), then, more))
        return (self.takes.pop(0) if self.takes else ""), ""

    def imagine(self, **given):
        text, *pictures = self.module.call("imagine", **given)
        return text, pictures

    def test_the_user_takes_one_and_the_agent_hears_what_is_on_it(self):
        self.takes = ["2"]
        text, pictures = self.imagine(what=WISH, place="a forge")
        self.assertEqual(self.rounds, [("A dwarven war hammer with glowing blue runes", 3, "imagine(take={})", "Paint others")])
        (words, many, like, shape), = self.painter.painted
        self.assertEqual((many, like, shape, words.startswith("A dwarven war hammer")), (3, [], "wide", True))
        self.assertRegex(text, r"^The user's picture of 'a dwarven war hammer with glowing blue runes': .*a_dwarven_war_hammer_with_glowing_blue_r\.png\n- It is ")
        self.assertIn("Look at it for: head or blade, guard, grip, pommel.", text)
        self.assertIn("first the largest shape with these proportions", text)
        self.assertEqual(len(pictures), 1)
        self.assertTrue(next(painting.home().glob("*.png")).is_file())

    def test_others_until_one_is_right(self):
        self.takes = ["more", "more", "1"]
        self.assertIn("The user's picture of", self.imagine(what=WISH, many=2)[0])
        self.assertEqual((len(self.painter.painted), [many for _, many, *_ in self.painter.painted]), (3, [2, 2, 2]))

    def test_who_has_not_taken_one_yet_can_do_it_later(self):
        text, pictures = self.imagine(what=WISH, many=9)
        self.assertRegex(text, r"^4 pictures of .* are painted\. .*\nThey have not taken one yet\. Ask which one comes closest")
        self.assertEqual(len(pictures), 1)  # all of them on one sheet, with their numbers
        self.assertIn("- It is ", self.imagine(take=3)[0])
        with self.assertRaisesRegex(Exception, "There is no picture 7. The last ones are 1 to 4"):
            self.imagine(take=7)
        self.assertEqual(len(self.painter.painted), 1)

    def test_it_is_off_until_they_turn_it_on(self):
        for choice, words in (("ask", "image help is off until the user turns it on. Ask them once"), ("off", "The user has turned image help off, so nothing was painted.")):
            self.likes(choice)
            text, pictures = self.imagine(what=WISH)
            self.assertIn(words, text)
            self.assertIn('prefer("image help", "on")', text)
            self.assertEqual((pictures, self.painter.painted), ([], []))

    def test_quickly_means_one_and_no_question(self):
        with mock.patch.object(shelf.bench, "hurried", lambda: True):
            self.assertIn("The user's picture of", self.imagine(what=WISH)[0])
        self.assertEqual(([many for _, many, *_ in self.painter.painted], self.rounds), ([1], []))

    def test_it_goes_by_what_is_there_already(self):
        self.imagine(what="a wolf with a coat of black iron", like="Wolf")
        self.assertEqual([like for _, _, like, _ in self.painter.painted], [["like.jpg"]])
        with Image.open(painting.home() / "like.jpg") as seen:
            self.assertTrue(glimpse.outline(seen))  # alone, on a plain ground
        self.module.call("new_area", name="Old Hall", tileset="tkeep", width=3, height=3)
        with self.assertRaisesRegex(Exception, "There is no picture and no model called 'Marzipan'"):
            self.imagine(what="a wolf", like="Marzipan")

    def test_words_that_are_not_painted(self):
        with self.assertRaisesRegex(Exception, "No pictures of naked people"):
            self.imagine(what="a statue", different="naked")
        with self.assertRaisesRegex(Exception, "Say what, in the user's own words"):
            self.imagine(what=" ")
        self.assertEqual(self.painter.painted, [])

    def test_the_card_beside_a_preview(self):
        self.likes("ask")
        self.assertEqual(painting.fits("place", {"things": []}), "")
        self.assertEqual(painting.fits("make_thing", {"what": WISH}), f"Some pictures of “{WISH}” could be painted first, on your own computer. You take the one you like, and your agent builds after it.")
        self.painter.here = False
        self.assertIn("For the first time it fetches the painter: 7.2 GB from github.com and huggingface.co.", painting.fits("sculpt", {"name": "Hammer"}))
        self.painter.card = ""
        self.assertEqual(painting.fits("make_thing", {"what": WISH}), "")  # without such a card one picture takes many minutes
        with mock.patch.object(painting.turns, "game", lambda: "a game"):
            self.painter.here = True
            self.assertEqual(painting.fits("make_thing", {"what": WISH}), "")

    def test_a_yes_on_the_card_is_a_yes_to_what_it_names(self):
        self.painter.here, allowed = False, []
        with mock.patch.object(painting.allowed, "go_online", lambda *given: allowed.append(given)):
            self.assertIn(f"now with {WISH!r}", painting.then("make_thing", {"what": WISH}))
            self.assertEqual(allowed, [("painter", True)])
            painting.then("", {})  # the switch alone names no size, so they are asked for that when it is needed
            self.assertEqual(len(allowed), 1)


class Fetched(Imagined):
    """The painter comes to this computer"""
    def setUp(self):
        super().setUp()
        self.painter.here = False
        self.enterContext(mock.patch.object(painting.allowed, "online", lambda *_: None))

    def test_it_is_fetched_once_and_then_paints(self):
        self.takes = ["1"]
        self.assertTrue(painting.wants_it({"what": WISH}))  # so the user is asked first
        self.assertIn("The user's picture of", self.imagine(what=WISH)[0])
        self.assertEqual((self.painter.fetches, painting.fetching, painting.wants_it({"what": WISH})), (["large"], None, False))

    def test_nobody_waits_long_for_it(self):
        gate, real = [False], self.painter.install

        def slowly(size, tells):
            tells("model", 1_500_000_000, 7_200_000_000)
            while not gate[0]:
                time.sleep(0.01)
            real(size, tells)
        self.painter.install = slowly
        clock = [0.0]
        with mock.patch.object(painting.time, "monotonic", lambda: clock[0]), mock.patch.object(painting.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds)):
            text, _ = self.imagine(what=WISH)
        self.assertRegex(text, r"^The painter is being fetched, \d\.\d of 7\.2 GB so far\. That goes on by itself: tell the user, go on with something else")
        gate[0] = True

    def test_what_went_wrong_is_said_and_tried_again(self):
        self.painter.fails = "huggingface.co does not answer"
        self.assertEqual(self.imagine(what=WISH)[0], "The painter could not be fetched: huggingface.co does not answer")
        self.painter.fails, self.takes = "", ["1"]
        self.assertIn("The user's picture of", self.imagine(what=WISH)[0])
        self.assertEqual(len(self.painter.fetches), 2)

    def test_without_such_a_card_nothing_is_fetched(self):
        self.painter.card = ""
        self.assertIn("This computer has no graphics card with at least 4 GB", self.imagine(what=WISH)[0])
        self.assertEqual((self.painter.fetches, painting.wants_it({"what": WISH})), ([], False))


for name in [name for name in dir(Imagined) if name.startswith("test_")]:
    if name not in vars(Fetched):
        setattr(Fetched, name, None)  # they are tried above, with a painter that is there


class News(unittest.TestCase):
    def test_a_newer_painter_is_told_once(self):
        with mock.patch.object(painting, "news", []) as news:
            self.assertEqual(painting.told_news(), "")
            news += ["The painter is up to date"]
            self.assertEqual(painting.told_news(), "")
            news[:] = ["The painter is now master-1400"]
            self.assertEqual((painting.told_news(), painting.told_news()), ("The painter is now master-1400", ""))


if __name__ == "__main__":
    unittest.main()
