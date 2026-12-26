"""Tests of the user's word: a stop that holds until they have said how it goes on, the last step taken back, and "yes: button", with which only their own click makes anything"""
import asyncio
import contextlib
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402  it finds the game first
from mcp import Client  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp_types import ElicitResult  # noqa: E402

import aurora_mcp  # noqa: E402
import held  # noqa: E402
import inbox  # noqa: E402
import panic  # noqa: E402
import paper  # noqa: E402
import settings  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402

# Every tool of the engine that may change something and isn't shown first by itself: with "yes: button" each asks for a click. Who adds a tool sorts it: here, into held.FREE, or into STEPS
BY_HAND = {"click", "drag", "type_text", "press_key", "choose_menu", "choose_popup", "choose_item", "choose_file", "choose_cell", "choose_tab", "set_parameters", "pick_color", "set_field", "press_button",
           "click_world", "write_script", "compile_script", "install_custom_content", "merge_2da", "make_hak", "show_in_game", "make_release", "repair_model"}
THEMSELVES = {"make_it", "do_steps", "store", "run_skill"}  # they say it of each call


def words_of(answer):
    return "\n".join(one for one in answer if isinstance(one, str))


class Words(unittest.TestCase):
    def test_what_somebody_wants_after_a_stop(self):
        for words, choice in {"go on": "on", "ok, continue please": "on", "Yes, carry on.": "on", "": "on", "just keep going": "on",
                              "take that back": "back", "No! Put it back to how it was": "back", "undo the cellar": "back", "please take the last step back, and make it smaller": "back",
                              "don't take it back, only make it smaller": "other", "no need to undo it": "other", "no barrels please": "other", "go on, but without the barrels": "other",
                              "make the back room larger": "other", "put a chest in the back": "other", "put the bar at the back wall": "other", "give the guard a sword on his back": "other",
                              "put back the old roof": "back", "take the crate back to the harbor": "other", "give the ring back to Marta": "other", "Take it back to the way it was!": "back",
                              "bring that back to how it was before": "back"}.items():
            with self.subTest(words):
                self.assertEqual(held.meant(words), (choice, words))

    def test_nobody_answers_before_they_have_read(self):
        clock = [100.0]
        with mock.patch.object(held.time, "monotonic", lambda: clock[0]), mock.patch.dict(held.SOON, stop=6.0, yes=4.0):
            one = held.Hurry("stop")
            clock[0] += 1.5
            self.assertIn("That came 1.5 seconds after you heard of the stop.", one.says())
            clock[0] += 7  # who made words up once has to wait longer
            self.assertIn("That came 7.0 seconds after", one.says())
            clock[0] += 31
            self.assertEqual(one.says(), "")
            one = held.Hurry("yes")
            for _ in range(held.TRIES):
                self.assertIn("after it was shown", one.says())
            clock[0] += 9999
            self.assertIn("Only the user's own click counts here now", one.says())

    def test_the_first_word_counts_and_everybody_hears_of_the_stop(self):
        stop, heard = held.Stop(), []
        stop.hears += [lambda it: heard.append((it.on, it.word)), lambda it: 1 / 0]  # a page that is gone undoes nothing
        self.assertFalse(stop.answered("on"))
        stop.begin("new area Inn")
        stop.begin("another")
        self.assertIn("in the middle of new area Inn. place was not done", stop.refusal("place"))
        self.assertTrue(stop.answered("other", "no  barrels"))
        self.assertFalse(stop.answered("on"))
        self.assertEqual(stop.over(), ("other", "no barrels"))
        self.assertEqual(heard, [(True, None), (True, ("other", "no barrels")), (False, None)])

    def test_no_test_is_heard(self):
        """They press this key dozens of times, and each time Windows played its tone for whoever sat at the computer"""
        with mock.patch.object(panic.ctypes, "windll", mock.Mock(user32=mock.Mock(MessageBeep=mock.Mock(side_effect=AssertionError("a tone")))), create=True):
            panic.PanicKey().stop_now()

    def test_one_key_for_the_whole_program(self):
        heard, before = [], [*panic.WATCHED]

        class AtOnce(threading.Thread):
            def start(self):
                heard.append(self._target.__name__)
        with mock.patch.object(panic.threading, "Thread", AtOnce), mock.patch.object(panic, "WATCHED", []), \
                mock.patch.object(panic, "HEARS", [lambda: 1 / 0, lambda: heard.append("pressed")]), mock.patch.object(panic, "tone", lambda: heard.append("a tone")):
            key = panic.watched()
            self.assertEqual((panic.watched() is key, heard), (True, ["_poll"]))  # it only looks before a toolset is open: other programs may use this key, too
            for _ in range(2):  # a second window is no second key
                self.assertIs(key.start(), key)
            self.assertEqual((panic.WATCHED, heard), ([key], ["_poll", "_hotkey"]))
            key.stop_now()
            key.stop_now()
            self.assertEqual(heard, ["_poll", "_hotkey", "a tone", "pressed"])
        self.assertEqual(panic.WATCHED, before)


class Before(unittest.TestCase):
    """How the module was before the last step"""
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mod, self.it = self.folder / "mill_agent.mod", held.Before(lambda: self.folder / "backups")
        self.says("empty", 1)

    def says(self, text, moment):
        self.mod.write_text(text)
        os.utime(self.mod, (1000 + moment, 1000 + moment))

    def step(self, what, text="", moment=0, number=0):
        self.it.begins(self.mod, what, number)
        if text:
            self.says(text, moment)
        self.it.ended(self.mod)

    def test_only_a_step_that_changed_something_is_the_last_one(self):
        self.assertIsNone(self.it.there(self.mod))
        self.step("preview 7", "an inn", 2, 7)
        self.step("a cellar that is only shown")
        self.it.ended(self.mod)
        self.assertEqual((self.it.there(self.mod)[2:4], self.it.file(self.mod).read_text()), (("preview 7", 7), "empty"))
        self.step("a well", "an inn, a well", 3)
        self.assertEqual((self.it.there(self.mod).what, self.it.file(self.mod).read_text()), ("a well", "an inn"))
        self.it.taken()
        self.assertIsNone(self.it.there(self.mod))

    def test_it_may_be_saved_later_and_not_by_somebody_else(self):
        self.step("a barrel")  # it stands in the toolset, and isn't saved yet
        self.says("a barrel", 2)
        self.it.ended(self.mod)  # save_module
        self.assertEqual(self.it.there(self.mod).what, "a barrel")
        self.says("a barrel, and what the user made themself", 3)
        self.assertIsNone(self.it.there(self.mod))
        self.step("a well", "all of it, a well", 4)
        self.assertEqual(self.it.file(self.mod).read_text(), "a barrel, and what the user made themself")

    def test_another_module_has_no_step_before(self):
        self.step("a barrel", "a barrel", 2)
        other = self.folder / "other.mod"
        other.write_text("x")
        self.assertIsNone(self.it.there(other))
        self.it.begins(other, "a well")
        self.assertIsNone(self.it.there(self.mod))
        self.assertIsNone(self.it.there(None))


class Sorted(unittest.TestCase):
    def test_each_tool_is_known_as_harmless_as_shown_first_or_as_one_that_asks(self):
        """A new tool that nobody sorted would need a click for a mere look, or nobody would know that it changes something"""
        library = {one.do.__name__: one for one in (tool for its in shelf.SHELF.values() for tool in its.tools)}
        engine = {tool.name for tool in aurora_mcp.mcp._tool_manager.list_tools()} - set(library) - held.STILL
        free = held.FREE | aurora_mcp.LOOKS
        self.assertEqual(engine - free - held.EACH - THEMSELVES - BY_HAND, {name for name in engine if aurora_mcp.may_be_step(name)} - free)
        self.assertEqual((BY_HAND | THEMSELVES | held.EACH | held.FREE) - engine - held.STILL, set())
        self.assertEqual({name for name in BY_HAND | THEMSELVES if aurora_mcp.may_be_step(name) or name in free}, set())
        asks = {name for name, one in library.items() if not (one.looks is True or one.beside or aurora_mcp.may_be_step(name))}
        self.assertEqual(asks, {"nwnx_server", "find_sounds", "find_textures", "sharpen_textures"} & set(library))


class Held(base.WithToolset):
    """The server, with a toolset that is only played"""
    def setUp(self):
        super().setUp()
        self.addCleanup(aurora_mcp.hold.over)
        self.enterContext(mock.patch.object(settings, "FILE", self.dir / "settings.txt"))
        self.enterContext(mock.patch.object(aurora_mcp.page, "ask", lambda question, how="": self.asked.append(question) or ""))
        self.asked = []

    def press(self):
        self.desk.panic.stop_now()

    def says(self, name, said="", answers=None, **args):
        """A client whose program knows what the user says (said), or shows them questions: answers(message, choices) -> ElicitResult"""
        async def user(_, asked):
            return answers(asked.message, asked.requested_schema["properties"]["answer"]["enum"])

        async def go():
            async with Client(aurora_mcp.mcp, elicitation_callback=user if answers else None) as client:
                return await client.call_tool(name, args, **({"meta": {"said": said}} if said else {}))
        result = asyncio.run(go())
        return result.is_error, "\n".join(one.text for one in result.content if one.type == "text")

    def test_no_tool_goes_around_it(self):
        self.press()
        for tool in aurora_mcp.mcp._tool_manager.list_tools():
            if tool.name not in held.STILL:
                with self.subTest(tool.name), self.assertRaisesRegex(ToolError, "STOPPED: the user stopped you"):
                    tool.fn()
        self.assertFalse(self.call("guide", topic="start")[0])  # what only reads may go on
        self.assertEqual(self.desk.did, [])

    def test_it_holds_without_any_module_and_while_nothing_is_at_work(self):
        aurora_mcp.session = None
        self.call("look_up", question="lamps")
        self.press()
        self.assertIn("STOPPED", self.call("list_tilesets")[1])
        self.assertIn("The user says: go on.", self.call("resume", user_said="go on")[1])
        self.assertNotIn("STOPPED", self.call("list_tilesets")[1])

    def test_an_agent_that_rests_is_not_meant(self):
        """Somebody has three sessions open and stops the one that works. The others would refuse everything an hour later, and nobody would know why"""
        aurora_mcp.session, aurora_mcp.at_work = None, time.monotonic() - aurora_mcp.MEANT - 1
        self.enterContext(mock.patch.object(panic, "WATCHED", [self.desk.panic]))
        self.press()
        self.assertEqual((aurora_mcp.hold.on, self.desk.panic.pressed.is_set()), (False, False))
        self.assertNotIn("STOPPED", self.call("list_tilesets")[1])
        self.press()
        self.assertTrue(aurora_mcp.hold.on)

    def test_the_key_works_before_a_toolset_is_open(self):
        watched = []
        with mock.patch.object(aurora_mcp.panic, "watched", lambda: watched.append(1)), mock.patch.object(aurora_mcp.pictures_of, "tidy", lambda folder: None), mock.patch.object(aurora_mcp.allowed, "started", lambda: None):
            for system in ("nt", "posix"):
                with mock.patch.object(aurora_mcp.os, "name", system):
                    aurora_mcp.begins()
        self.assertEqual(watched, [1])  # through Wine there is no key to watch

    def test_words_that_come_too_soon_are_not_theirs(self):
        self.press()
        with mock.patch.dict(held.SOON, stop=6.0), mock.patch.object(held.time, "monotonic", lambda: clock[0]):
            clock = [50.0]
            aurora_mcp.hold.hurry = held.Hurry("stop")
            self.call("save_module")
            clock[0] += 2
            error, text, _ = self.call("resume", user_said="go on")
            self.assertTrue(error)
            self.assertRegex(text, r"^Error executing tool resume: That came 2\.0 seconds after you heard of the stop\..* Everything stays stopped: .* End your turn now\.")
            self.assertNotIn("Then call resume", text)  # it would only do that again and again
            clock[0] += 60
            self.assertEqual(self.call("resume", user_said="No, without the barrels!")[:2],
                             (False, "The user wants something else. Their words: 'No, without the barrels!'. That comes first: do it, and keep what is right."))
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_their_program_their_page_and_tell_know_it_from_them(self):
        """None of these is written by a model, so it counts at once"""
        with mock.patch.dict(held.SOON, stop=9999.0):
            for how, way in {"typed into a local agent": lambda: self.says("resume", said="go on"),
                             "a question of their program": lambda: self.says("resume", answers=lambda *_: ElicitResult(action="accept", content={"answer": "Go on", "words": "but slowly"})),
                             "a button of the page": lambda: (aurora_mcp.pressed_there("stop", "on", ""), self.says("resume"))[1],
                             "the line on the page": lambda: (aurora_mcp.on_page("go on", False, "x-1"), self.says("resume"))[1],
                             "tell.cmd": lambda: (inbox.leave("go on", aurora_mcp.DATA / "inbox"), self.says("resume"))[1]}.items():
                with self.subTest(how):
                    self.press()
                    self.assertIn("STOPPED", self.call("press_key", keys="f7")[1])
                    error, text = way()
                    self.assertEqual((error, text.startswith("The user says: go on.")), (False, True), text)
                    self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_what_they_type_after_esc_takes_the_step_back_as_well(self):
        """Esc in a local agent's window stops only that program, and its user says the same as after the key"""
        with mock.patch.object(aurora_mcp, "stepped_back", lambda: "The user has taken the last step back, and it is done."):
            self.assertEqual(self.says("resume", said="take that back, it is ugly"), (False, "The user has taken the last step back, and it is done. Their words: 'take that back, it is ugly'. Don't do it once more in the same "
                                                                                      "way. If they haven't said what was wrong with it, ask them in one sentence."))
            self.assertEqual(self.says("resume", said="take the crate back to the harbor")[1], "Ready.")
            self.assertEqual(self.call("resume", user_said="take that back")[1], "Ready.")  # an agent that only says so has open_module for it

    def test_a_local_agent_hears_the_button_while_it_does_nothing(self):
        folder = self.dir / "said"
        with mock.patch.object(aurora_mcp, "PAGE_SAID", folder):
            for answer, words, line in (("on", "", "Go on"), ("back", "", "Take the last step back"), ("back", "too dark", "too dark")):
                self.press()
                aurora_mcp.pressed_there("stop", answer, words)
                self.assertEqual(inbox.take(folder), [line])
                aurora_mcp.pressed_there("stop", "on", "")  # a second page still showed it
                self.assertEqual((inbox.take(folder), aurora_mcp.hold.word.choice), ([], answer))
                aurora_mcp.hold.over()
                aurora_mcp.let_go()

    def test_who_closes_the_question_has_not_answered(self):
        self.press()
        asked = []
        for action in ("decline", "cancel"):
            error, text = self.says("resume", answers=lambda message, choices: asked.append((message, choices)) or ElicitResult(action=action))
            self.assertEqual((error, "Everything stays stopped" in text), (True, True))
        self.assertEqual(asked[0][1], ["Go on", "Take the last step back", "Something else"])
        self.assertIn("You stopped everything", asked[0][0])
        self.assertIn("STOPPED", self.call("press_key", keys="f7")[1])

    def test_the_question_waits_on_the_page_and_knows_what_was_at_work(self):
        real = self.desk.click
        self.desk.click = lambda *args: (real(*args), self.press())
        self.call("click", x=300, y=200)
        first, last = (next(one for one in some if one) for some in (self.asked, self.asked[::-1]))
        self.assertEqual((first["id"], first["title"], first["answers"]), ("stop", "Stopped", [["on", "Go on"], ["other", "Something else"]]))  # nothing was changed that could be taken back
        self.assertIn("in the middle of: click", last["text"])
        self.call("resume", user_said="go on")
        self.assertIsNone(self.asked[-1])

    def test_with_the_button_only_a_click_counts(self):
        settings.put("yes", "button")
        self.press()
        with mock.patch.object(held, "WAITS", 0.3):
            error, text, _ = self.call("resume", user_said="go on, they said")
            self.assertEqual((error, "Only the user's own click counts here" in text, "call resume again" in text), (True, True, True))
        threading.Timer(0.3, aurora_mcp.pressed_there, ("stop", "on", "")).start()
        self.assertEqual(self.call("resume")[:2], (False, "The user says: go on. Go on where you were stopped."))

    def test_work_by_hand_asks_once_for_a_wish(self):
        settings.put("yes", "button")
        answers = []

        def user(message, choices):
            answers.append(message)
            return ElicitResult(action="accept", content={"answer": "Yes" if len(answers) > 1 else "No"})
        self.assertIn("The user said no.", self.says("click", x=300, y=200, answers=user)[1])
        self.assertEqual(self.desk.did, [])
        self.assertFalse(self.says("click", x=300, y=200, answers=user)[0])
        self.assertFalse(self.says("press_key", keys="f7", answers=user)[0])
        self.assertEqual(len(answers), 2)
        self.assertIn("it can't show you first: click left, 300, 200. May it work like that, for this wish?", answers[0].replace("click 300, 200, left", "click left, 300, 200"))
        self.call("resume")  # a new message is a new wish
        with mock.patch.object(held, "WAITS", 0.3):
            text = self.call("click", x=300, y=200)[1]
        self.assertIn("NOTHING WAS DONE. The user has to press a button for this", text)
        self.assertEqual(len(self.desk.did), 2)

    def test_their_own_module_and_what_is_not_saved_get_a_click_each_time(self):
        settings.put("yes", "button")
        with mock.patch.object(held, "WAITS", 0.2), mock.patch.object(aurora_mcp, "by_hand", time.time() + 99):
            for name, given in (("update_original", {"module": "t", "user_said": "tested"}), ("open_module", {"module": "t", "back_to": "last"}), ("close_toolset", {"keep_changes": False})):
                self.assertIn("NOTHING WAS DONE", self.call(name, **given)[1], name)
        for name, given in (("open_module", {"module": "t"}), ("close_toolset", {"keep_changes": True}), ("fast_mode", {"on": True})):
            self.assertEqual(aurora_mcp.click_for(name, given), "", name)


class Settings(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(settings, "FILE", Path(self.enterContext(tempfile.TemporaryDirectory())) / "settings.txt"))
        self.enterContext(mock.patch.dict(os.environ))
        for name in ("AURORA_YES", "AURORA_PREVIEW"):
            os.environ.pop(name, None)

    def test_an_agent_may_make_it_stricter_and_never_looser(self):
        self.assertEqual((settings.of("yes"), held.only_click()), ("chat", False))
        settings.put("preview", "off")
        aurora_mcp.prefer("yes", "button")
        self.assertEqual((settings.of("yes"), settings.of("preview")), ("button", "browser"))  # without a page there would be no button
        with self.assertRaisesRegex(ValueError, "Only the user takes that back"):
            aurora_mcp.prefer("yes", "chat")
        with self.assertRaisesRegex(ValueError, "there has to be a page"):
            aurora_mcp.prefer("preview", "off")
        os.environ["AURORA_YES"] = "chat"  # and who starts a program doesn't loosen it by the way either
        self.assertTrue(held.only_click())
        aurora_mcp.prefer("preview", "address")
        self.assertEqual((settings.of("yes"), settings.of("preview")), ("button", "address"))
        settings.FILE.write_text(settings.FILE.read_text("utf-8").replace("yes: button", "yes: chat"), "utf-8")
        os.environ.pop("AURORA_YES")
        self.assertFalse(held.only_click())


@contextlib.contextmanager
def keep(**env):
    """The small made-up game with a hall, where everything new is shown first"""
    with paper.opened(test_smallgame.world(), looks_first=True) as module:
        os.environ.update(env)
        aurora_mcp.looks_first = lambda: not aurora_mcp.free_to_make()
        yield module


def refused(module, tool, /, **given):
    try:
        return f"NOT REFUSED: {words_of(module.call(tool, **given))}"
    except (ToolError, ValueError) as err:
        return str(err)


class OnPaper(unittest.TestCase):
    """Whole wishes, without a toolset"""
    HALL = {"name": "Old Hall", "tileset": "tkeep", "width": 3, "height": 3}

    def new_area(self, module, name="Old Hall"):
        tileset = next(iter(one.removesuffix(".set") for one in test_smallgame.world().files if one.endswith(".set")))
        return words_of(module.call("new_area", name=name, tileset=tileset, width=3, height=3))

    def test_the_last_step_is_taken_back_by_the_server_itself(self):
        with keep() as module:
            self.new_area(module)
            module.yes()
            self.new_area(module, "Cellar")
            module.yes()
            self.assertEqual(len(module.areas()), 2)
            aurora_mcp.hold.begin("save module")
            aurora_mcp.step_ended()
            self.assertIn(["back", "Take the last step back"], module.questions[-1]["answers"])
            self.assertIn("The last step that changed your module: preview 2, Cellar.", module.questions[-1]["text"])
            text = words_of(module.call("resume", user_said="take that back, it is much too dark"))
            self.assertRegex(text, r"^The user has taken the last step back, and it is done\. That was: preview 2, Cellar\. on_paper\.mod is back to how it was at .* Their words: 'take that back, it is much too dark'\.")
            self.assertEqual(len(module.areas()), 1)
            one = aurora_mcp.recipes.get(2)
            self.assertEqual((one["made"], one["yes"]), (False, ""))
            self.assertIn("has not said yes", refused(module, "make_it", number=2))
            module.call("make_it", number=2, user_said="ok, make it after all")
            self.assertEqual(len(module.areas()), 2)
            aurora_mcp.hold.begin()
            aurora_mcp.hold.answered("back")
            module.call("resume")
            aurora_mcp.hold.begin()
            aurora_mcp.hold.answered("back")
            self.assertIn("but none of yours is kept", words_of(module.call("resume")))  # only the last one. How it was at a time goes further back

    def test_a_wish_that_was_stopped_goes_on_where_it_was(self):
        with keep() as module:
            self.new_area(module)
            self.new_area(module, "Cellar")
            real, made = aurora_mcp.made_so, []

            def stops(name, values, where=()):
                made.append(values["name"])
                answer = real(name, values, where)
                if len(made) == 1:
                    aurora_mcp.hold.begin(aurora_mcp.doing)
                return answer
            with mock.patch.object(aurora_mcp, "made_so", stops), mock.patch.object(aurora_mcp, "at_once", lambda *given: (0, [])):
                text = refused(module, "make_it", number=1, user_said="yes")
                self.assertRegex(text, r"Step 1 of 2 is made, in on_paper\.mod.*\nIf the user says to go on: make_it\(1\) goes on with step 2, new area Cellar\.\nSTOPPED: the user stopped you, in the middle of it\.")
                self.assertIn("STOPPED", refused(module, "make_it", number=1, user_said="yes"))
                module.call("resume", user_said="go on")
                module.call("make_it", number=1)
            self.assertEqual((made, len(module.areas())), (["Old Hall", "Cellar"], 2))

    def test_an_agent_that_says_yes_in_the_same_breath(self):
        """It made what it had shown at once, with words that the user never said"""
        with keep() as module:
            held.SOON.update(yes=4.0)
            self.new_area(module)
            text = refused(module, "make_it", number=1, user_said="yes, make it")
            self.assertRegex(text, r"^NOTHING WAS MADE YET\. That came \d\.\d seconds after it was shown\. .* End your turn now")
            self.assertEqual(module.areas(), {} if isinstance(module.areas(), dict) else [])
            aurora_mcp.recipes.agree(1, own=True)  # the button is certain, however quick
            module.call("make_it", number=1)
            self.assertEqual(len(module.areas()), 1)

    def test_with_the_button_nothing_changes_without_a_click(self):
        for name in ("in fast mode too", "and usually"):
            with self.subTest(name), keep(AURORA_YES="button") as module, mock.patch.object(held, "WAITS", 0.2):
                aurora_mcp.fast_until = time.time() + 99 if name == "in fast mode too" else 0
                before = dict(module.files())
                self.assertIn("SHOWN ONLY", self.new_area(module))
                self.assertIn("only that counts as their yes", refused(module, "make_it", number=1, user_said="yes, make it"))
                self.assertEqual(module.files(), before)
                module.yes()
                self.assertEqual(len(module.areas()), 1)
                aurora_mcp.agreed_until = time.time() + 99  # what else belongs to it isn't made on the quiet either
                here = dict(module.files())
                self.assertIn("SHOWN ONLY", words_of(module.call("place", area="Old Hall", things=[{"what": "Keep Table", "x": 15, "y": 15}])))
                self.assertEqual(module.files(), here)
                module.yes()
                self.assertNotEqual(module.files(), here)
                here = dict(module.files())
                self.assertIn("SHOWN ONLY", words_of(module.call("set_properties", what="Old Hall", values={"Comments": "damp"})))
                self.assertIn("NOTHING WAS DONE", refused(module, "write_script", name="my_lamp", code="void main() {}"))
                self.assertEqual(module.files(), here)


if __name__ == "__main__":
    unittest.main()
