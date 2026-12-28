"""Tests of what a library can do besides, if the user likes it: a small card asks once in a talk, a switch on the page is always there, also after a no, and of several pictures the user takes one.
With an offer that is made up here, for the engine knows none of the libraries"""
import json
import os
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402  it finds the game first
from PIL import Image  # noqa: E402

import aurora_mcp  # noqa: E402
import held  # noqa: E402
import offers  # noqa: E402
import settings  # noqa: E402
import shelf  # noqa: E402

LIGHT = "lamp help"


def offer(**more):
    return shelf.Offer(**{"setting": LIGHT, "title": "Lamp help", "about": "Lamps come along by themselves.", "fits": lambda tool, given: f"A lamp could stand beside {given['what']}." if tool == "make_thing" else "",
                          "yes": "Yes, some light", "then": lambda tool, given: f"Now make a lamp for {given['what']}." if given else "Make lamps from now on."} | more)


class Offers(base.WithToolset):
    def setUp(self):
        super().setUp()
        self.asked, self.told = [], []
        for what in (mock.patch.object(settings, "FILE", self.dir / "settings.txt"), mock.patch.dict(settings.KNOWN, {LIGHT: ({"ask": "asks once", "on": "lamps", "off": "none"}, "Lamps")}),
                     mock.patch.object(shelf, "OFFERS", [offer()]), mock.patch.dict(offers.asked, clear=True), mock.patch.object(aurora_mcp.page, "question", None),
                     mock.patch.object(aurora_mcp.page, "ask", self.card), mock.patch.object(aurora_mcp.page, "switch", lambda: self.told.append(offers.switches()[0]["on"])),
                     mock.patch.object(aurora_mcp, "fast_until", 0), mock.patch.object(aurora_mcp, "on_the_page", [])):
            self.enterContext(what)
        self.addCleanup(aurora_mcp.hold.over)

    def card(self, question, how=""):
        aurora_mcp.page.question = question
        self.asked.append(question)
        return ""

    def test_a_choice_that_is_empty_stands_in_the_file_once(self):
        """Each change put the empty ones, "my name:", at the end of the file once more, and it grew with every click"""
        for choice in ("on", "off", "on"):
            settings.put(LIGHT, choice)
        with (self.dir / "settings.txt").open("a", encoding="utf-8") as file:
            file.write("\nhouse rule: no elves\n")  # words of their own stay
        settings.put("my name", "Anna")
        settings.put("my name", "")
        lines = [line for line in (self.dir / "settings.txt").read_text("utf-8").splitlines() if line and not line.startswith("#")]
        names = [line.partition(":")[0] for line in lines]
        self.assertEqual((len(names), lines.count("my name: "), lines[-1]), (len(set(names)), 1, "house rule: no elves"))

    def test_it_asks_once_and_only_where_it_helps(self):
        self.assertIsNone(offers.card("save_module", {}))
        card = offers.card("make_thing", {"what": "a table"})
        self.assertEqual((card["id"], card["title"], card["text"], card["beside"], [key for key, *_ in card["answers"]]), ("offer lamp help", "Lamp help?", "A lamp could stand beside a table.", True, ["on", "later", "off"]))
        self.assertIn("The switch Lamp help on this page turns it on whenever you like.", card["answers"][1][2])  # whoever says no hears how to turn it on again
        self.assertIn("The switch Lamp help on this page turns it on whenever you like.", card["answers"][2][2])
        self.assertIsNone(offers.card("make_thing", {"what": "a chair"}))  # not a second time in this talk
        for choice in ("on", "off"):
            offers.asked.clear()
            settings.put(LIGHT, choice)
            self.assertIsNone(offers.card("make_thing", {"what": "a table"}), choice)

    def test_a_library_whose_things_get_better_with_it_offers_it_too(self):
        """Faces with a painter: the switch is the one of the library with the pictures, and what is said is about the face"""
        helped = (LIGHT, lambda tool, given: "Light on this face." if tool == "make_person" else "", lambda tool, given: f"Show {given['who']} in the light.")
        with mock.patch.object(shelf, "HELPED", [("something else", lambda tool, given: "never", None), helped]):
            for tool, given, text, then in (("make_person", {"who": "Marta"}, "Light on this face.", "Show Marta in the light."), ("make_thing", {"what": "a table"}, "A lamp could stand beside a table.", "Now make a lamp for a table.")):
                offers.asked.clear()
                settings.put(LIGHT, "ask")
                self.assertEqual(offers.card(tool, given)["text"], text)
                self.assertEqual(offers.answered(LIGHT, "on"), then)
            offers.asked.clear()
            self.assertEqual(offers.answered(LIGHT, "on"), "Make lamps from now on.")  # with the switch, and nothing was asked

    def test_what_they_press_is_kept_and_their_agent_hears_it(self):
        for answer, kept, told in (("later", "ask", ""), ("on", "on", "Now make a lamp for a table."), ("off", "off", "Lamp help: off. Go on without it, and don't ask for it again.")):
            with self.subTest(answer):
                offers.asked.clear()
                settings.FILE.unlink(missing_ok=True)
                self.assertIn("OFFERED: Lamp help? A lamp could stand beside a table. Ask them once", aurora_mcp.offered("make_thing", {"what": "a table"}))
                aurora_mcp.pressed_there("offer lamp help", answer, "")
                self.assertEqual((settings.of(LIGHT), self.asked[-1], [line.removeprefix("On the preview page: ") for line in aurora_mcp.on_the_page]), (kept, None, [told] if told else []))
                aurora_mcp.on_the_page.clear()
                self.assertEqual(aurora_mcp.offered("make_thing", {"what": "a chair"}), "")
        self.assertEqual(self.told, [False, True, False])  # each open page shows the switch as it stands now
        aurora_mcp.pressed_there("offer lamp help", "maybe", "")
        aurora_mcp.pressed_there("offer of somebody else", "on", "")
        self.assertEqual((settings.of(LIGHT), aurora_mcp.on_the_page), ("off", []))

    def test_the_switch_works_without_any_card(self):
        self.assertEqual(offers.switches(), [{"name": LIGHT, "title": "Lamp help", "on": False, "about": "Lamps come along by themselves."}])
        settings.put(LIGHT, "off")  # they had said: don't ask again
        self.assertEqual(offers.answered(LIGHT, "on"), "Make lamps from now on.")
        self.assertEqual((settings.of(LIGHT), offers.switches()[0]["on"]), ("on", True))
        self.assertIsNone(offers.card("make_thing", {"what": "a table"}))

    def test_who_is_in_a_hurry_or_only_plans_is_not_asked(self):
        with mock.patch.object(aurora_mcp, "fast_until", time.time() + 99):
            self.assertEqual(aurora_mcp.offered("make_thing", {"what": "a table"}), "")
        with mock.patch.object(aurora_mcp, "dry", {}):
            self.assertEqual(aurora_mcp.offered("make_thing", {"what": "a table"}), "")
        self.assertEqual((self.asked, offers.asked), ([], {}))
        with mock.patch.object(type(aurora_mcp.page), "watched", True):
            self.assertIn("The page asks the user, and you hear what they say there. Don't wait for it.", aurora_mcp.offered("make_thing", {"what": "a table"}))

    def test_a_fault_of_a_library_takes_nothing_with_it(self):
        """The card comes at the end of an answer. An offer that stumbles there would have thrown away what was just made"""
        with mock.patch.object(shelf, "OFFERS", [offer(fits=lambda tool, given: 1 / 0)]):
            self.assertEqual(aurora_mcp.offered("make_thing", {"what": "a table"}), "")


class OnPaper(unittest.TestCase):
    def test_on_paper_nobody_is_asked(self):
        """What a wish comes to is compared with what it came to before. That mustn't depend on the programs of this computer, or on what its owner said once"""
        import paper
        import test_smallgame
        with mock.patch.object(shelf, "OFFERS", [offer(fits=lambda tool, given: "A lamp could stand there.")]), mock.patch.dict(offers.asked, clear=True), paper.opened(test_smallgame.world(), looks_first=True) as module:
            said = module.call("make_thing", what="an oak table", name="Long Table")
            self.assertEqual((offers.asked, "OFFERED" in str(said)), ({}, False), said)
            self.assertIn("SHOWN", str(said))


class Choices(base.WithToolset):
    """Of several pictures the user takes one"""
    def setUp(self):
        super().setUp()
        self.scenes, self.shown = [], []
        for what in (mock.patch.object(settings, "FILE", self.dir / "settings.txt"), mock.patch.object(aurora_mcp, "fast_until", 0), mock.patch.object(aurora_mcp, "on_the_page", []), mock.patch.dict(aurora_mcp.choices, clear=True),
                     mock.patch.object(aurora_mcp.page, "show", self.show), mock.patch.object(type(aurora_mcp.page), "is_open", True), mock.patch.object(held, "WAITS", 0.3), mock.patch.dict(os.environ)):
            self.enterContext(what)
        os.environ.pop("AURORA_PREVIEW", None)  # the whole check sets it, so that no browser opens
        self.presses, self.writes = None, ""
        self.rows = [(Image.new("RGB", (64, 64), color), words) for color, words in (("red", "Round"), ("blue", "Square"))]

    def show(self, scene, how="browser", picture=True):
        self.shown.append((scene, how, picture))
        if self.presses:
            threading.Timer(0.05, aurora_mcp.pressed_there, (next(reversed(aurora_mcp.choices)), self.presses, self.writes)).start()
        return None, ""

    def choose(self, **more):
        return aurora_mcp.choose("A lamp", self.rows, "make_lamp(take={})", **more)

    def test_the_one_they_take_comes_back(self):
        for self.presses in ("2", "more"):
            with mock.patch.object(held, "WAITS", 60):
                self.assertEqual(self.choose(more="Others", said="Which one?"), (self.presses, ""))
        scene = json.loads((aurora_mcp.DATA / "stage" / "scenes" / f"{self.shown[-1][0]}.json").read_text("utf-8"))
        self.assertEqual((scene["title"], scene["state"], scene["said"], scene["choose"]), ("A lamp", "choose", "Which one?", next(reversed(aurora_mcp.choices))))
        self.assertEqual([(part.get("by"), part.get("text"), part["take"]) for part in scene["read"]], [("1", "Round", ["1", "Take this one"]), ("2", "Square", ["2", "Take this one"]), (None, None, ["more", "Others"])])
        self.assertEqual((aurora_mcp.on_the_page, aurora_mcp.clicks, aurora_mcp.waits_for), ([], {}, set()))
        self.assertEqual({(how, picture) for _, how, picture in self.shown}, {("browser", False)})

    def test_who_takes_their_time_is_heard_later(self):
        self.assertEqual(self.choose(), ("", ""))
        ask = next(reversed(aurora_mcp.choices))
        aurora_mcp.pressed_there(ask, "2", "")
        aurora_mcp.pressed_there(ask, "more", "")
        self.assertEqual(aurora_mcp.on_the_page, ["On the preview page the user takes number 2 of 'A lamp': make_lamp(take=2)", "On the preview page the user wants others of 'A lamp': make the same call once more."])
        self.assertEqual(aurora_mcp.clicks, {})

    def test_the_one_they_pick_can_be_changed_by_their_words(self):
        """What they write goes along with the button, whether the tool still waits or not"""
        with mock.patch.object(held, "WAITS", 60):
            for self.presses, self.writes, comes in (("2", " a bigger head ", "2: a bigger head"), ("more", "a curved blade", "more: a curved blade"), ("2", "", "2")):
                self.assertEqual(self.choose(more="Others", changes="different"), (comes, ""))
        parts = json.loads((aurora_mcp.DATA / "stage" / "scenes" / f"{self.shown[-1][0]}.json").read_text("utf-8"))["read"]
        self.assertEqual([part.get("change") for part in parts], ["Change this one", "Change this one", None])
        self.presses = None
        self.assertEqual(self.choose(changes="different"), ("", ""))
        ask = next(reversed(aurora_mcp.choices))
        self.assertEqual(aurora_mcp.to_choose(), {"title": "A lamp", "then": "make_lamp(take={})", "of": 2, "changes": "different"})
        for answer, words in (("2", 'the "eye" in red'), ("more", "rounder ones"), ("1", "")):
            aurora_mcp.pressed_there(ask, answer, words)
        self.assertEqual(aurora_mcp.on_the_page, ["On the preview page the user wants number 2 of 'A lamp' changed: make_lamp(take=2, different=\"the \\\"eye\\\" in red\")",
                                                  "On the preview page the user wants others of 'A lamp': make the same call once more, with different=\"rounder ones\".", "On the preview page the user takes number 1 of 'A lamp': make_lamp(take=1)"])

    def test_their_program_knows_what_they_may_choose_from(self):
        """So the local agent's program takes "the second picture" by itself: its model looked for a painting, and built a room to hang it up in"""
        lamps = {"title": "A lamp", "then": "make_lamp(take={})", "of": 2}
        self.assertEqual(aurora_mcp.to_choose(), {})
        self.choose()
        self.assertEqual(aurora_mcp.to_choose(), lamps)
        self.presses = "2"
        with mock.patch.object(held, "WAITS", 60):
            self.choose()
        self.assertEqual(aurora_mcp.to_choose(), {})  # they pressed a button
        self.presses = ""
        settings.put("preview", "off")
        self.choose()
        self.assertEqual(aurora_mcp.to_choose(), lamps)  # nothing opens, and the pictures are in the chat
        for name, stays in (("guide", True), ("look_up", True), ("make_lamp", False), ("furnish", False)):  # it went on without: "the second one" is a door then
            with self.subTest(name):
                self.choose()
                aurora_mcp.went_on(name)
                self.assertEqual(aurora_mcp.to_choose(), lamps if stays else {})

    def test_nobody_waits_where_nobody_can_see_it(self):
        settings.put("preview", "off")
        self.assertEqual(self.choose(), ("", ""))
        settings.put("preview", "browser")
        with mock.patch.object(aurora_mcp, "fast_until", time.time() + 99):
            self.assertEqual(self.choose(), ("", ""))
        self.assertEqual(self.shown, [])
        with mock.patch.object(held, "WAITS", 60), mock.patch.object(type(aurora_mcp.page), "is_open", False):
            began = time.monotonic()
            self.assertEqual(self.choose(), ("", ""))
            self.assertLess(time.monotonic() - began, 30)

    def test_a_stop_ends_the_waiting(self):
        self.addCleanup(aurora_mcp.hold.over)
        threading.Timer(0.1, aurora_mcp.hold.begin).start()
        with mock.patch.object(held, "WAITS", 120):
            began = time.monotonic()
            self.assertEqual(self.choose(), ("", ""))
            self.assertLess(time.monotonic() - began, 60)


if __name__ == "__main__":
    os.environ.setdefault("AURORA_STUDY", "none")
    unittest.main()
