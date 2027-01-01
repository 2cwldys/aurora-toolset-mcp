"""Tests of pictures before models: from the user's words to the words for the painter, what a picture shows in words and numbers, and how the user takes one. A pretend painter draws them with a few
strokes, so nothing is downloaded, and the graphics card has nothing to do"""
import os
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image, ImageDraw  # noqa: E402

import aurora_mcp  # noqa: E402
import glimpse  # noqa: E402
import painting  # noqa: E402
import paper  # noqa: E402
import pictured  # noqa: E402
import settings  # noqa: E402
import shelf  # noqa: E402
import surfaces  # noqa: E402
import test_smallgame  # noqa: E402
import wording  # noqa: E402
from test_surfaces import stones  # noqa: E402

WISH = "a dwarven war hammer with glowing blue runes"


def hammer(turn=0, size=(320, 320)):
    """A brown haft with an iron head on it, on a plain ground"""
    picture = Image.new("RGB", size, "#d2d2d2")
    pen, (wide, high) = ImageDraw.Draw(picture), size
    pen.rectangle((wide * 0.47, high * 0.1, wide * 0.53, high * 0.92), fill="#6b4423")
    pen.rectangle((wide * 0.28, high * 0.12, wide * 0.72, high * 0.34), fill="#3c4048")
    return picture.rotate(turn) if turn else picture


def stony(folder, number):
    folder.mkdir(parents=True, exist_ok=True)
    stones(512, seed=number + 1).save(folder / f"{number + 1}.png")
    return folder / f"{number + 1}.png"


class Painter:
    """What tools/extra_pictures.py would do"""
    title = "The painter"

    def __init__(self, here=True, card=True):
        self.here, self.card, self.painted, self.fetches = here, card, [], 0

    def installed(self):
        return self.here

    def unfit(self):
        return "" if self.card else "This needs a graphics card with at least 4 GB of memory of its own."

    def to_download(self):
        return 7_200_000_000

    def costs(self):
        return "7.2 GB from github.com and huggingface.co"

    def install(self, tells):
        self.fetches += 1
        tells("model", 7_200_000_000, 7_200_000_000)
        self.here = True

    def is_due(self):
        return False

    def paint(self, words, into, many=3, like=(), shape="square", repeats=False):
        self.painted.append((words, many, [Path(one).name for one in like], shape))
        into.mkdir(parents=True, exist_ok=True)
        for n in range(many):
            hammer(n * 90).save(into / f"{n + 1}.png")
        return [into / f"{n + 1}.png" for n in range(many)]


def world():
    """The small game on a computer that has the painter, and whose owner wants image help: for the kept result"""
    wants = SimpleNamespace(of=lambda name: "on" if name == painting.SETTING else settings.of(name))
    return test_smallgame.world()._replace(instead=((painting.PAINTER, "extra", Painter()), (painting.PAINTER, "download", None), (painting, "settings", wants)))


class Words(unittest.TestCase):
    def test_what_it_is_says_how_it_is_shown(self):
        for words, kind in ((WISH, "weapon"), ("a tavern sign with a silver raven", "flat"), ("a dragon helmet", "helmet"), ("a shield with a dragon on it", "shield"), ("a red robe with a gold hem", "armor"),
                            ("a fire breathing dragon", "creature"), ("an old innkeeper with a beard", "person"), ("the throne room of a dwarven king", "room"), ("a watchtower at the river", "front"), ("an old windmill", "front"), ("a stone bridge", "building"), ("a gatehouse", "building"),
                            ("a village in the snow", "land"), ("a chest", "thing"), ("something odd", "thing"), ("a floor of wet cobbles", "surface"), ("mossy bricks, as the surface of a wall", "surface"),
                            ("a rough stone texture", "surface"), ("walls of rough sandstone", "surface"), ("a wall of old bricks with ivy", "surface"), ("grass with clover", "surface"), ("snow", "surface"),
                            ("a statue covered with moss", "thing"), ("a wall of stone with a gate", "building"), ("a castle wall", "building"), ("a snow golem", "creature"), ("a hall with a marble floor", "room"), ("a golem of lava", "creature"), ("a floor lamp", "thing")):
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

    def test_what_it_is_made_of_counts_more_than_the_picture_to_go_by(self):
        """A chest of black iron that went by the game's chest stayed as wooden as that"""
        for what, stuff in (("a chest of black iron with a skull on its lid", "black iron"), ("a throne of blue ice", "blue ice"), ("an old iron chest", "old iron"), ("a birch wood table", "birch wood"),
                            ("a wolf with glowing green eyes and moss on its back", ""), ("a chest", ""), ("a dragon who guards gold", "")):
            with self.subTest(what=what):
                self.assertEqual(wording.stuff_of(what), stuff)
                self.assertEqual("nothing is left of the old material" in wording.asked_for(what, like=True), bool(stuff))
                self.assertNotIn("old material", wording.asked_for(what))

    def test_a_surface_is_asked_for_flat_and_without_an_end(self):
        """A floor was painted as a room with a floor before: walls around it, light from one side, and stones that get smaller toward the back"""
        said = wording.asked_for("a floor of wet cobbles", different="with moss in the joints")
        self.assertTrue(said.startswith("A floor of wet cobbles. with moss in the joints. Shown is one bare surface and nothing else"), said)
        for part in ("from edge to edge", "Seamless game texture seen straight from above", "no perspective", "no shadows", "5 x 5 meters", "No people"):
            self.assertIn(part, said)
        for part in ("sturdy simple shapes", "Plain light gray"):
            self.assertNotIn(part, said)
        self.assertEqual([wording.on_ground(what) for what in ("a floor of wet cobbles", "the surface of a wall: mossy bricks", "lava", "thatch")], [True, False, True, False])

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


class Heard(unittest.TestCase):
    """What of a wish asks for painted pictures, and is no painting for a wall"""
    def heard(self, wish, helps="on"):
        with mock.patch.object(settings, "of", lambda name: helps):
            return [(one.words, one.how) for one in pictured.hears(wish)]

    def test_who_wants_to_see_pictures_first_wants_none_on_the_wall(self):
        """A small model was told that "some pictures" were missing, and hung them up"""
        for wish, words, how in (("First paint me how it could look: a dwarven war hammer. Build nothing yet.", "First paint me how it could look", "a dwarven war hammer"),
                                 ("Paint me some pictures of a statue of a dwarf first, then build it beside the well.", "Paint me some pictures of", "a statue of a dwarf"), ("Imagine a throne of bones", "Imagine", "a throne of bones"),
                                 ("An altar. Imagine it in white", "Imagine", "it in white"), ("draw a sketch of the gate", "draw a sketch of", "the gate"), ("Show me first how it could look: a tower, and make it later", "Show me first how it could look", "a tower")):
            self.assertEqual(self.heard(wish), [(words, f'imagine("{how}")')], wish)
            self.assertEqual(self.heard(wish, "off"), [])
        for wish in ("an inn with three pictures on the wall", "make some pictures for the hall of the king", "a painter who paints pictures in the hall", "I imagine that the king is old", "a gallery with painted pictures"):
            self.assertEqual(self.heard(wish), [], wish)

    def test_it_is_met_when_something_was_painted(self):
        with mock.patch.object(settings, "of", lambda name: "on"), mock.patch.object(painting, "ROUNDS", []):
            asked, = pictured.hears("imagine a throne")
            self.assertEqual(pictured.checks(asked, {}, ()), ("missing", "nothing was painted yet"))
            painting.ROUNDS.append("a throne")
            self.assertEqual(pictured.checks(asked, {}, ()), ("there", ""))
            self.assertIsNone(pictured.checks(asked._replace(how="", kind="thing"), {}, ()))


class Imagined(unittest.TestCase):
    """The tool, in the small game that the tests make up"""
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=True))
        self.enterContext(mock.patch.object(painting.turns, "game", lambda: ""))
        self.painter = Painter()
        self.enterContext(mock.patch.multiple(painting.PAINTER, extra=self.painter, download=None))
        self.takes = []  # what the user presses for each round of pictures
        self.rounds, self.asked, self.shown = [], [], []
        self.enterContext(mock.patch.object(aurora_mcp, "choose", self.choose))
        self.enterContext(mock.patch.object(shelf.bench, "choose", self.choose))
        self.likes("on")

    @staticmethod
    def likes(choice):
        os.environ["AURORA_IMAGE_HELP"] = choice  # paper.opened puts all of them back

    def choose(self, title, rows, then, more="", said="", changes=""):
        self.shown.append([picture for picture, _ in rows])
        self.rounds.append((title, len(rows), then, more))
        self.asked.append((said, changes, [words for _, words in rows]))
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
        self.assertIn("plain bright green background like a green screen", words)  # so its outline is exact, and no shadow lies under it
        self.assertRegex(text, r"^The user's picture of 'a dwarven war hammer with glowing blue runes': .*a_dwarven_war_hammer_with_glowing_blue_r\.png\n- It is ")
        self.assertIn(f'Now make_thing(["{WISH}"]): it builds this weapon or shield after this very picture by itself', text)
        self.assertEqual(len(pictures), 1)
        self.assertTrue(next(painting.home().glob("*.png")).is_file())

    def test_what_is_no_weapon_the_agent_models_itself(self):
        self.takes = ["1"]
        text, _ = self.imagine(what="the statue of a dwarf with a hammer")
        self.assertIn("Look at it for: ", text)
        self.assertIn("first the largest shape with these proportions", text)
        self.assertIn("Plain light gray background", self.painter.painted[0][0])

    def test_a_surface_is_shown_as_it_will_lie_there(self):
        """The painter's picture ended at its edges. It is joined, shown three times three, and the answer names both ways to lay it"""
        with mock.patch.object(Painter, "paint", lambda painter, words, into, many=3, like=(), shape="square", repeats=False: self.assertTrue(repeats) or [stony(into, n) for n in range(many)]):
            self.takes = ["2"]
            text, _ = self.imagine(what="a floor of wet cobbles")
            self.assertEqual([one.size for one in self.shown[-1]], [(768, 768)] * 3)
            self.assertIn('"textures": {"floor": ', text)
            self.assertIn("change_tileset(base, hak, pictures=", text)
            self.assertNotIn("first the largest shape", text)
            with Image.open(painting.chosen()["file"]) as one:
                self.assertLess(surfaces.seam(one), 0.3)
            self.takes = ["1"]
            self.assertIn('"textures": {"wall": ', self.imagine(what="mossy bricks, as the surface of a wall")[0])

    def test_the_one_they_picked_is_changed_until_they_take_it(self):
        """The owner: "you can just in the input box keep asking to improve the image until that's what we like and it makes it?" Three new pictures were painted from scratch for every word before"""
        self.takes = ["2: the runes glow red", "3: gold rivets", "2"]
        text, pictures = self.imagine(what=WISH)
        self.assertEqual([number for _, number, *_ in self.rounds], [3, 3, 3])
        self.assertEqual([(changes, words) for _, changes, words in self.asked], [("different", ["", "", ""]), ("different", ["As it was", "", ""]), ("different", ["As it was", "", ""])])
        self.assertTrue(self.asked[1][0].startswith("Changed: the runes glow red."))
        for (words, many, like, shape), said in zip(self.painter.painted[1:], ("the runes glow red", "gold rivets"), strict=True):
            self.assertEqual((many, like, shape), (2, ["like.png"], "wide"))  # that very picture goes along
            self.assertTrue(words.startswith(f"Change the given picture: {said}. All else stays exactly as it is"), words)
            self.assertIn("the same solid plain bright green background without any gradient or shadow", words)  # else it was gray, and red light ran into the metal
        self.assertIn(f"The user's picture of {WISH!r}, changed as they wanted it: 'the runes glow red; gold rivets'", text)
        self.assertEqual((painting.chosen()["what"], painting.chosen()["changes"], len(pictures)), (WISH, ["the runes glow red", "gold rivets"], 1))

    def test_a_bigger_head_needs_no_painter(self):
        """A painter keeps every outline that it sees: "a much bigger head" came back with the same head"""
        self.takes = ["1: a bigger head and a longer handle", "3"]
        text, _ = self.imagine(what=WISH)
        self.assertEqual([number for _, number, *_ in self.rounds], [3, 3])  # as it was, bigger, and still bigger
        self.assertEqual(len(self.painter.painted), 1)
        self.assertIn("changed as they wanted it: 'a bigger head and a longer handle'", text)
        self.likes("off")  # and it goes on when they want no painter any more
        self.assertIn("a thinner handle", self.imagine(take=1, different="a thinner handle")[0])
        self.assertIn("so nothing was painted", self.imagine(take=1, different="blue rivets")[0])

    def test_what_became_longer_stays_longer(self):
        """Every picture shows the thing as large as it fits. So a sword with "a much longer blade" was as long as every sword when it was built, and its grip was too short for a hand"""
        self.takes = ["1: a handle twice as long", "2: red runes", "3: make it a bit smaller", "2"]
        self.imagine(what=WISH)
        self.assertEqual([words for *_, words in self.asked[1:]], [["As it was", "1.5 times as long as usual"], ["As it was. 1.5 times as long as usual", *["1.5 times as long as usual"] * 2],
                                                                   ["As it was. 1.5 times as long as usual", "1.3 times as long as usual", "1.2 times as long as usual"]])
        self.assertEqual([round(much, 2) for much in painting.grown_of(painting.chosen()["file"])], [0.87, 1.5])  # all of it smaller, and its handle longer
        self.likes("off")
        self.takes = [""]
        self.imagine(take=1, different="make it bigger")  # no painter is needed for that
        self.assertEqual((len(self.painter.painted), self.asked[-1][2][1]), (2, "1.5 times as long as usual"))

    def test_another_part_is_painted_where_the_old_one_was(self):
        self.takes = ["1: a skull as its head", "2: a golden handle", ""]
        self.imagine(what=WISH)
        self.assertEqual([many for _, many, *_ in self.painter.painted], [3, 2, 1, 1])  # for a golden handle once with the old one in sight, and once without it
        self.assertEqual([words.split(",")[0].split(":")[0] for words, *_ in self.painter.painted[1:]], ["The same dwarven war hammer in the same style", "Change the given picture", "The same dwarven war hammer in the same style"])

    def test_with_words_for_others_all_are_painted_anew(self):
        self.takes = ["more: a round head", "more", "1"]
        text, _ = self.imagine(what=WISH, many=2)
        self.assertEqual([("a round head." in words, many, like) for words, many, like, _ in self.painter.painted], [(False, 2, []), (True, 2, []), (True, 2, [])])
        self.assertNotIn("changed as", text)

    def test_they_say_it_in_the_chat_or_later(self):
        self.imagine(what=WISH)
        text, _ = self.imagine(take=2, different="red runes")
        self.assertIn("as often as they like", text)
        self.assertEqual((self.painter.painted[1][0].split(":")[1].split(".")[0], len(painting.last()["files"])), (" red runes", 3))
        self.assertIn("changed as they wanted it: 'red runes'", self.imagine(take=3)[0])
        with self.assertRaisesRegex(Exception, "There is no picture 7"):
            self.imagine(take=7, different="red runes")
        self.takes = ["1: naked"]
        with self.assertRaisesRegex(Exception, "No pictures of naked people"):
            self.imagine(what=WISH)

    def test_a_picture_of_their_own_is_changed_itself(self):
        """No painter is needed for a bigger head on it, and with one its colors change, too"""
        own = painting.home() / "mine.png"
        own.parent.mkdir(parents=True, exist_ok=True)
        hammer(90).save(own)
        self.imagine(what="a war hammer", like=str(own), different="a bigger head")
        self.assertEqual((self.painter.painted, self.asked[0][2]), ([], ["As it was", "1.1 times as long as usual", "1.2 times as long as usual"]))
        self.imagine(what="a war hammer", like=str(own), different="silver rivets")
        self.assertTrue(self.painter.painted[0][0].startswith("Change the given picture: silver rivets."))
        self.imagine(what="a war hammer", like=str(own))
        self.assertIn("the build and the proportions of the thing on the given picture", self.painter.painted[1][0])  # without words about it, it goes by its build

    def test_others_until_one_is_right(self):
        self.takes = ["more", "more", "1"]
        self.assertIn("The user's picture of", self.imagine(what=WISH, many=2)[0])
        self.assertEqual((len(self.painter.painted), [many for _, many, *_ in self.painter.painted]), (3, [2, 2, 2]))

    def test_who_has_not_taken_one_yet_can_do_it_later(self):
        text, pictures = self.imagine(what=WISH, many=9)
        self.assertRegex(text, r"^4 pictures of .* are there\. .*\nThey have not taken one yet\. Ask which one comes closest")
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
        self.assertEqual([painting.fits("make_thing", {"what": what}) for what in ("a war hammer like hammer.png", "a sword\na shield after 'C:/my pictures/Shield.JPG'")], ["", ""])  # they brought a picture of their own
        self.assertEqual(painting.fits("place", {"things": []}), "")
        self.assertEqual(painting.fits("make_thing", {"what": WISH}), f"Some pictures of “{WISH}” could be painted first, on your own computer. You take the one you like, and your agent builds after it.")
        self.painter.here = False
        self.assertIn("For the first time it fetches the painter: 7.2 GB from github.com and huggingface.co.", painting.fits("sculpt", {"name": "Hammer"}))
        self.painter.card = False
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
        self.assertEqual((self.painter.fetches, painting.wants_it({"what": WISH})), (1, False))

    def test_without_such_a_card_nothing_is_fetched(self):
        self.painter.card = False
        self.assertIn("This needs a graphics card with at least 4 GB of memory of its own. So go on without.", self.imagine(what=WISH)[0])
        self.assertEqual((self.painter.fetches, painting.wants_it({"what": WISH})), (0, False))


for name in [name for name in dir(Imagined) if name.startswith("test_")]:
    if name not in vars(Fetched):
        setattr(Fetched, name, None)  # they are tried above, with a painter that is there


if __name__ == "__main__":
    unittest.main()
