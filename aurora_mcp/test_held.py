"""Tests of the user's word: a stop that holds until they have said how it goes on, the last step taken back, and "yes: button", with which only their own click makes anything"""
import asyncio
import contextlib
import json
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
import browser  # noqa: E402
import held  # noqa: E402
import inbox  # noqa: E402
import panic  # noqa: E402
import paper  # noqa: E402
import progress  # noqa: E402
import rehearsal  # noqa: E402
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
        for words, choice in {"go on": "on", "ok, continue please": "on", "Yes, carry on.": "on", "": "wait", "just keep going": "on",
                              "take that back": "back", "No! Put it back to how it was": "back", "undo the cellar": "back", "please take the last step back, and make it smaller": "back",
                              "don't take it back, only make it smaller": "other", "no need to undo it": "other", "no barrels please": "other", "go on, but without the barrels": "other",
                              "make the back room larger": "other", "put a chest in the back": "other", "put the bar at the back wall": "other", "give the guard a sword on his back": "other",
                              "put back the old roof": "back", "take the crate back to the harbor": "other", "give the ring back to Marta": "other", "Take it back to the way it was!": "back",
                              "bring that back to how it was before": "back", "I don't like it, take it back": "back", "I want it back to how it was": "back", "can you undo that?": "back",
                              "it is much too dark. Take it back": "back", "undo everything": "back"}.items():
            with self.subTest(words):
                self.assertEqual(held.meant(words), (choice, words))

    def test_a_wish_takes_nothing_back(self):
        """Somebody wished for a quest in which a ring is brought back. The hall that had just been made was gone"""
        for words in ("Add a quest: the innkeeper has lost his ring, and the player shall bring it back.", "The guard wants his helmet, the player can give it back to him for 50 gold.",
                      "Give the innkeeper his ring back in the conversation.", "Make a merchant who takes stolen goods back.", "Write a script that turns the lever back after ten seconds.",
                      "Now a curse that the priest can undo.", "Add a spell trigger that the player has to revert.", "Put the chest in the back room.", "bring him back to life when the player uses the altar",
                      "Put a knight on the horse's back and a saddle on its back", "make the door turn back into a wall after a minute", "nice! and now a cat", "take nothing back, go on",
                      "I take back what I said, go on", "please don't undo anything, just go on", "go back to how it was at 14:30", "go back to how it was half an hour ago", "yes", "No! Forget the cellar",
                      "no, the roof shall be red", "how about a smaller hall?", "can you make it smaller?", "why don't you use the red one?"):
            with self.subTest(words):
                self.assertEqual(held.meant(words), ("other", words))

    def test_no_and_a_question_let_nothing_go_on(self):
        for choice, some in {"wait": ("no", "No!", "wait", "stop", "not yet", "don't go on", "stop! don't go on", "no, stay stopped until I am back", "hold on, I am looking at it", "do nothing, please",
                                      "stop everything, I need the toolset myself", "wait a moment"),
                             "ask": ("what did you do?", "why?", "wait, what did you just change?", "is that the cellar?", "can you tell me what is done?", "Who told you to do that?")}.items():
            for words in some:
                with self.subTest(words):
                    self.assertEqual(held.meant(words), (choice, words))
                    self.assertFalse(held.meant(words).ends)

    def test_go_on_with_a_wish_behind_it_is_that_wish(self):
        """"Go on, not the cellar" counted as "go on", and the cellar was made. "Go on when I say so" went on at once"""
        for choice, some in {"on": ("go on with the rest", "yes, go on from there", "ok go ahead, it's fine", "continue then, thank you", "carry on as planned", "Please go on now!", "looks fine, go on", "sorry, my mistake, go on",
                                    "false alarm, continue", "carry on, it's perfect", "ok, I looked at it, all good. go on"),
                             "other": ("go on, not the cellar", "go on, but smaller", "go on without the barrels", "continue, only in red", "go on with a mill"),
                             "wait": ("go on when I say so", "go on later", "go on, but not now", "continue tomorrow", "proceed only if I say so", "ok, go on in ten minutes", "go on after lunch")}.items():
            for words in some:
                with self.subTest(words):
                    self.assertEqual(held.meant(words), (choice, words))

    def test_what_is_written_in_a_hurry(self):
        """The question mark was left out, or there was nothing else: "?" ended whatever listened, and "pause" was a wish that lets it go on"""
        for choice, some in {"wait": ("...", "!", "-", ".", "pause", "later", "cancel", "enough", "that's enough", "no more", "don't", "hm, wait", "I'm not sure yet", "let me look first", "give me a minute", "give me 5 minutes please",
                                      "hang on", "no undo", "hey, slow down", "I need to think", "no no no", "please stop", "wait wait wait", "please wait", "hold on a moment", "no thanks", "leave it stopped", "brb", "I need a break", "nothing more"),
                             "ask": ("?", "??", "?!", "what did you do", "what happened", "huh?", "huh", "what about the door?", "wait, what did you just do", "why", "how come it is red", "did you delete the inn", "where am I",
                                     "how much is done", "which step was that", "who made that", "why are you doing this", "can you show me what changed?")}.items():
            for words in some:
                with self.subTest(words):
                    self.assertEqual(held.meant(words), (choice, words))
        for words in ("I need a cellar", "give me a red one", "let me have two of them", "what about a bigger hall?", "no undo it", "I want to see a mill there", "not so many barrels", "stop building houses, make a road instead", "why not make it red?",
                      "could you make it red?", "wait, make it red instead", "delete that barrel", "leave the cellar out", "what I want is a mill"):  # these are wishes
            with self.subTest(words):
                self.assertTrue(held.meant(words).ends)

    def test_a_long_line_is_read_at_once(self):
        """One expression for all of "no, no, wait a moment, no" had two ways for each piece of it, and for a line of two thousand letters it would have taken for ever"""
        began = time.monotonic()
        for words in ("wait a moment " * 200 + "x", "no " * 700 + "x", "stop it now " * 200 + "x", "go on please now then " * 100 + "x", "please ok just " * 150 + "x", "take it " * 250 + "back"):
            self.assertEqual(held.meant(words).choice, "other")
        self.assertLess(time.monotonic() - began, 30)

    def test_of_two_words_the_more_careful_one_counts(self):
        word = held.Word
        for old, new, both in ((None, word("on"), word("on")), (None, word("wait", "no"), None), (word("on"), word("back", "take it back"), word("back", "take it back")), (word("on"), word("wait", "no"), None),
                               (word("on"), word("other", "smaller"), word("other", "smaller")), (word("back"), word("on"), word("back")), (word("back"), word("other", "too dark"), word("back", "too dark")),
                               (word("other", "smaller"), word("other", "and red"), word("other", "smaller and red")), (word("back"), word("ask", "why?"), None), (word("on"), word("on"), word("on"))):
            with self.subTest((old, new)):
                self.assertEqual(held.both(old, new), both)

    def test_who_wanted_it_back_may_think_better_of_it(self):
        """They pressed "Take the last step back", and wrote "no, keep it! I was wrong" before anybody had heard the first. It was taken back"""
        word, back = held.Word, held.Word("back", "too dark")
        for words, counts in (("no, keep it! I was wrong", "other"), ("go on, it can stay", "other"), ("go on", "on"), ("wait", None), ("no", None), ("how does it look now?", None), ("and make it smaller", "back")):
            with self.subTest(words):
                self.assertEqual(getattr(held.both(back, held.meant(words)), "choice", None), counts)
        self.assertEqual(held.both(back, word("on")), word("back", "too dark"))  # a mere button is that of a second page, which still showed the question
        for words in ("wait", "how does it look now?"):  # what an agent says that they said takes no button of theirs away
            self.assertEqual(held.both(back, held.meant(words), own=False), back)

    def test_nobody_answers_before_they_have_read(self):
        clock = [100.0]
        with mock.patch.object(held.time, "monotonic", lambda: clock[0]), mock.patch.dict(held.SOON, stop=6.0, yes=4.0):
            one = held.Hurry("stop")
            clock[0] += 1.5
            self.assertIn("That came 1.5 seconds after you heard of the stop.", one.says())
            clock[0] += 7  # who made words up once has to wait longer
            self.assertIn("That came 7.0 seconds after", one.says())
            clock[0] += 19
            self.assertEqual(one.says(), "")
            one = held.Hurry("stop")
            one.says()
            clock[0] += 12  # and then somebody wrote it themself: read in three seconds, written in two, and their agent needs some to pass it on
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
        self.assertFalse(stop.answered("", ""))  # tags of the page, without a word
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
            key.stop_now()  # both ways that watch the key hear of the same press
            self.assertEqual(heard, ["_poll", "_hotkey", "pressed", "a tone"])
            with mock.patch.object(panic, "SAME", -1):  # and once more, later: it still stands still, and the user means it
                key.stop_now()
                self.assertEqual(heard[4:], ["pressed", "a tone"])
                panic.HEARS[:] = [lambda: False]  # nothing had to be stopped here
                key.stop_now()
                self.assertEqual(heard[6:], [])
        self.assertEqual(panic.WATCHED, before)


class Kept(unittest.TestCase):
    """A stop holds on, also if its program ends before the user has answered"""
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "stopped"

    def stop(self, during=""):
        """Of a program that is stopped"""
        one = held.Stop(lambda: self.folder)
        one.begin(during)
        self.addCleanup(one.forget)
        return one

    def ended(self, one):
        """Its program is gone, and could say nothing any more"""
        one.kept.close()

    def next(self):
        one = held.Stop(lambda: self.folder)
        self.addCleanup(one.forget)
        one.look()
        return one

    def files(self):
        return len([*self.folder.glob("*.json")])

    def test_the_next_program_stands_still_too(self):
        first = self.stop("new area Inn")
        self.assertFalse(self.next().on)  # the first one still runs, and gets its own answer
        self.ended(first)
        heard, second = [], held.Stop(lambda: self.folder)
        self.addCleanup(second.forget)
        second.hears.append(lambda it: heard.append(it.during))
        second.look()
        self.assertEqual((second.on, second.during, second.before, second.when, heard[-1], self.files()), (True, "new area Inn", True, first.when, "new area Inn", 1))
        self.assertRegex(second.refusal("place"), r"the user stopped you at \d\d:\d\d, before this program began, in the middle of new area Inn\. place was not done.*Have they written to you since then\?")
        self.ended(second)  # and the one after that
        third = self.next()
        self.assertTrue(third.on)
        third.over()
        self.assertEqual((self.files(), self.next().on), (0, False))

    def of(self, module):
        """A program that begins, with this module open"""
        one = held.Stop(lambda: self.folder, lambda: module)
        self.addCleanup(one.forget)
        return one

    def test_with_two_agents_the_one_that_was_meant_takes_it_over(self):
        """The one at the mill was stopped, and its program ended. The one at the tower heard "STOPPED", and whoever went on with the mill heard nothing"""
        def stopped():
            one = self.of("mill")
            one.begin("new area Loft")
            self.ended(one)
        stopped()
        tower, mill = self.of("tower"), self.of("mill")
        tower.look()
        self.assertEqual((tower.on, self.files()), (False, 1))
        mill.look()
        self.assertEqual((mill.on, mill.module, mill.during, self.files()), (True, "mill", "new area Loft", 1))
        self.assertIn(", before this program began, in mill, in the middle of new area Loft. ", mill.refusal())
        mill.over()
        self.assertEqual(self.files(), 0)
        stopped()  # and one without any module yet: it stands still when it opens that one, and not for another
        new = self.of("")
        new.look("tower")
        self.assertFalse(new.on)
        new.look("mill")
        self.assertTrue(new.on)
        new.over()
        stopped()  # one that does something before it opens any stands still, and the one at the mill hears of it all the same
        first, mill = self.of(""), self.of("mill")
        first.look()
        mill.look()
        self.assertEqual((first.on, mill.on), (True, True))
        first.over()
        mill.over()
        self.assertEqual((self.files(), self.of("mill").look()), (0, None))

    def test_a_stop_is_written_down_before_the_other_one_is_deleted(self):
        """In between it stood nowhere. And a file that another program held for a moment was looked at only once"""
        self.ended(self.stop("new area Inn"))
        second, order = self.of(""), []
        write, unlink = second.write, Path.unlink
        with mock.patch.object(second, "write", lambda: (order.append("written"), write())), mock.patch.object(Path, "unlink", lambda path, **how: (order.append("deleted"), unlink(path, **how))):
            with mock.patch.object(Path, "open", side_effect=PermissionError(13, "Permission denied")), mock.patch.object(held.time, "time", lambda now=time.time() + 90: now):
                second.look()
            self.assertEqual((second.on, second.looked), (False, set()))  # nobody knows what is in it: the next call looks again
            second.look()
        self.assertEqual((second.on, order), (True, ["written", "deleted"]))

    def test_what_was_stopped_later_is_not_its_matter(self):
        second = held.Stop(lambda: self.folder)
        second.began = time.time() - 5
        self.ended(self.stop())
        second.look()
        self.assertEqual((second.on, self.files()), (False, 1))

    def test_one_that_can_not_be_read_counts_and_an_old_one_does_not(self):
        for left in (b"", b"\0" * 40, b'{"during": "a caf\xe9"}', b'{"when": 17'):  # it was cut off while it wrote, or the power went
            with self.subTest(left):
                self.ended(first := self.stop())
                Path(first.kept.name).write_bytes(left)
                second = self.next()
                self.assertTrue(second.on)
                if left != b'{"when": 17':
                    second.over()
        with mock.patch.object(held.time, "time", lambda: 1000.0):
            second.begin(again=True)
        self.ended(second)
        self.assertEqual((self.next().on, self.files()), (False, 0))  # nobody waits for that any more

    def test_whoever_begins_long_after_it_may_tell_what_was_said_at_once(self):
        """In a new talk the user has said what they want before anybody could hear of the stop"""
        self.ended(self.stop())
        second = self.next()
        with mock.patch.dict(held.SOON, stop=9999.0):
            second.refusal("place")
            self.assertIn("seconds after you heard of the stop", second.says("now build me a mill"))
            second.when -= held.AGO + 1
            self.assertEqual((second.says("now build me a mill"), second.word), ("", ("other", "now build me a mill")))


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

    def test_all_that_goes_back_is_named(self):
        """Two steps were saved together, and only the last was named. Both were gone, and so was the chair that the user had placed themself"""
        self.it.begins(self.mod, "a floor", theirs=True)
        self.it.ended(self.mod)
        self.assertTrue(self.it.goes_on(self.mod))
        self.step("a guard")
        self.step("save module", "a floor, a guard", 2)
        self.assertEqual(self.it.there(self.mod).told, "3 steps that were saved together, a floor, a guard, save module, and what you had done yourself in the toolset and not saved")
        self.assertFalse(self.it.goes_on(self.mod))
        for n in range(8):
            self.step(f"lamp {n}")
        self.step("save module", "lamps", 3)
        self.assertEqual(self.it.there(self.mod).told, "9 steps that were saved together, the last of them lamp 4, lamp 5, lamp 6, lamp 7, save module")
        self.step("a well", "a well", 4)
        self.assertEqual(self.it.there(self.mod).told, "a well")

    def test_without_room_for_a_copy_there_is_no_way_back_and_none_is_offered(self):
        """What is kept then is from further back, and would take more away than the last step"""
        self.step("a barrel", "a barrel", 2)
        with mock.patch.object(held.shutil, "copyfile", side_effect=OSError(28, "No space left on device")), self.assertRaises(OSError):
            self.it.begins(self.mod, "a well")
        self.says("a barrel, a well", 3)
        self.it.ended(self.mod)
        self.assertIsNone(self.it.there(self.mod))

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
        self.assertEqual(asks, {"nwnx_server", "lead_server", "find_sounds", "find_textures", "sharpen_textures"} & set(library))


class Held(base.WithToolset):
    """The server, with a toolset that is only played"""
    def setUp(self):
        super().setUp()
        self.addCleanup(aurora_mcp.hold.over)
        self.enterContext(mock.patch.object(settings, "FILE", self.dir / "settings.txt"))
        self.enterContext(mock.patch.object(aurora_mcp.page, "ask", lambda question, how="": (self.asked.append(question), self.opens.append(how)) and ""))
        self.enterContext(mock.patch.object(panic, "SAME", -1))  # here the user presses faster than anybody can
        self.asked, self.opens = [], []
        self.meanwhile = aurora_mcp.meanwhile
        self.enterContext(mock.patch.object(aurora_mcp, "meanwhile", lambda do: do()))  # who looks at what was asked finds it at once
        aurora_mcp.unheard.clear()  # what the user said in the test before
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("AURORA_PREVIEW", None)  # whoever runs the tests may have set it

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

    def test_who_has_waited_in_vain_can_not_answer_either(self):
        """The time ran from the moment it heard of the stop, and resume itself waits for a while. "They said go on", said right behind that, counted"""
        self.press()
        with mock.patch.dict(held.SOON, stop=6.0), mock.patch.object(held.time, "monotonic", lambda: clock[0]):
            clock = [50.0]
            aurora_mcp.hold.hurry = held.Hurry("stop")
            self.assertTrue(self.call("resume")[0])
            clock[0] += 30
            self.assertTrue(self.call("resume")[0])
            self.assertIn("That came 0.0 seconds after", self.call("resume", user_said="go on")[1])
            clock[0] += 60
            self.assertFalse(self.call("resume", user_said="go on")[0])

    def test_who_made_up_words_three_times_needs_a_click_and_there_is_a_page_for_it(self):
        self.press()
        with mock.patch.dict(held.SOON, stop=6.0), mock.patch.object(held, "WAITS", 0.2):
            for _ in range(held.TRIES - 1):
                self.assertIn("or write it to you", self.call("resume", user_said="go on")[1])
            self.assertEqual(set(self.opens), {""})  # until then no page opens by itself
            self.assertIn("That came", self.call("resume", user_said="go on")[1])
            inbox.leave("go on", aurora_mcp.DATA / "inbox")  # any program can do that
            text = self.call("resume", user_said="go on")[1]
            self.assertIn("Only the user's own click counts here now.", text)
            self.assertNotIn("or write it to you", text)
            self.assertIn("browser", self.opens)
            aurora_mcp.pressed_there("stop", "on", "")
            self.assertFalse(self.call("resume")[0])

    def test_no_lets_nothing_go_on(self):
        self.press()
        for words, why in (("no", "'no' doesn't say how it goes on."), ("wait", "'wait' doesn't say how it goes on."), ("what did you do?", "'what did you do?': they ask you something. Answer that in words first.")):
            error, text, _ = self.call("resume", user_said=words)
            self.assertEqual((error, why in text, "Everything stays stopped" in text), (True, True, True), text)
            self.assertIn("STOPPED", self.call("press_key", keys="f7")[1])
        aurora_mcp.pressed_there("stop", "other", "what did you do?")  # Enter in the line of the card is the button "Something else"
        self.assertIn("They wrote 'what did you do?': that says nothing about how it goes on. Answer it in words.", self.call("resume")[1])
        self.assertEqual(self.call("resume", user_said="yes")[:2], (False, "The user says 'yes' to what you asked them. Do just that."))

    def test_what_was_said_before_the_stop_is_no_answer_to_it(self):
        for choice in ("chat", "button"):
            with self.subTest(choice), mock.patch.dict(os.environ, AURORA_YES=choice), mock.patch.object(held, "WAITS", 0.2):
                (box := aurora_mcp.DATA / "inbox").mkdir(parents=True, exist_ok=True)
                (box / f"{time.time_ns() - 3000 * 10**9}.txt").write_text("the lamps shall be blue", "utf-8")
                self.press()
                error, text, _ = self.call("resume")
                self.assertEqual((error, "Everything stays stopped" in text, "THE USER SAYS, WHILE YOU WORK: the lamps shall be blue" in text), (True, True, True))  # it is heard, and unlocks nothing
                inbox.leave("go on", box)
                self.assertEqual(self.call("resume")[0], choice == "button")  # tell.cmd is the user's word, and no click
                aurora_mcp.hold.over()

    def test_one_more_press_after_go_on_stops_it_again(self):
        self.press()
        aurora_mcp.pressed_there("stop", "on", "")
        self.press()
        self.assertIsNone(aurora_mcp.hold.word)
        self.assertTrue(self.asked[-1])  # and the card is there again
        aurora_mcp.pressed_there("stop", "on", "")
        with mock.patch.dict(held.SOON, stop=9999.0):  # they write "no, take it back" instead of pressing: whether it comes too soon or not, "go on" counts no longer
            self.assertIn("Everything stays stopped", self.call("resume", user_said="no, take it back!")[1])
        self.assertIn("wants the last step back", self.says("resume", said="no, take it back!")[1])

    def test_a_step_that_can_not_be_taken_back_ends_no_stop(self):
        self.press()
        aurora_mcp.pressed_there("stop", "back", "it is ugly")
        with mock.patch.object(aurora_mcp, "stepped_back", side_effect=RuntimeError("The toolset asks something and doesn't close")):
            self.assertRegex(self.call("resume")[1], r"wants the last step back, and that did not work: RuntimeError: The toolset asks something and doesn't close\nEverything stays stopped\. Call resume once more")
        self.assertIn("STOPPED", self.call("press_key", keys="f7")[1])
        with mock.patch.object(aurora_mcp, "stepped_back", lambda: "Done."):
            self.assertIn("Done. Their words: 'it is ugly'.", self.call("resume")[1])
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_an_answer_that_nobody_got_is_given_once_more(self):
        """The program of an agent gave up waiting while the user was still reading. They pressed the button, and the answer went to nobody"""
        self.press()
        aurora_mcp.pressed_there("stop", "other", "without the barrels")
        first = self.call("resume")[1]
        self.assertEqual(self.call("resume")[1], f"They have said that already, in case you never heard it. {first}")
        self.call("press_key", keys="f7")
        self.assertEqual(self.call("resume")[1], "Ready.")

    def test_an_answer_that_nobody_got_comes_along_with_the_next_tool(self):
        """The program of an agent had given up waiting, and the agent called something else. That ran, and "without the barrels, and make the roof red" was never heard of"""
        words = "without the barrels, and make the roof red"
        for late, told in ((0.1, True), (60, False)):
            with self.subTest(late), mock.patch.object(held, "LATE", late), mock.patch.object(held, "WAITS", 30), mock.patch.dict(os.environ, AURORA_YES="button"):
                self.press()
                threading.Timer(0.4, aurora_mcp.pressed_there, ("stop", "other", words)).start()
                self.assertIn(words, self.call("resume")[1])  # to a client that isn't there any more
                os.environ.pop("AURORA_YES")
                text = self.call("press_key", keys="f7")[1]
                self.assertEqual(f"In case your program had given up waiting for the answer of resume: The user wants something else. Their words: '{words}'." in text, told, text)
                self.assertNotIn("In case your program", self.call("press_key", keys="f7")[1])

    def test_the_tone_does_not_wait_for_the_page(self):
        """While the page drew something large, everything was stopped at once and the tone came seconds later. Whoever pressed the key heard nothing, and pressed again"""
        draws, ready, turn = threading.Event(), threading.Event(), threading.RLock()

        def drawing():
            with turn:
                draws.set()
                ready.wait(60)
        painter = threading.Thread(target=drawing)
        with mock.patch.object(aurora_mcp.page, "turn", turn), mock.patch.object(aurora_mcp, "meanwhile", self.meanwhile):
            painter.start()
            draws.wait(60)
            self.press()
            self.assertEqual((aurora_mcp.hold.on, painter.is_alive(), self.asked), (True, True, []))  # it is back, and the page still draws
            ready.set()
            painter.join(60)
            end = time.monotonic() + 60
            while not self.asked and time.monotonic() < end:
                time.sleep(0.01)
            self.assertEqual(self.asked[-1]["id"], "stop")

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

    def test_what_they_had_not_saved_themselves_is_named(self):
        """They had put a chair there by hand and not saved it. A step of the agent saved both, and the step back would have taken the chair without a word"""
        for star, named in (("", False), ("*", True)):
            with self.subTest(star), mock.patch.object(self.desk, "form", lambda: {"class": "TfrmFrame", "title": f"Aurora - t_agent.mod{star}"}, create=True):
                self.call("press_key", keys="f7")
                self.mod.write_bytes(self.mod.read_bytes() + b"x")
                aurora_mcp.step_before.ended(self.mod)
                self.press()
                self.assertEqual(", and what you had done yourself in the toolset and not saved. Before it" in self.asked[-1]["text"], named, self.asked[-1]["text"])
                self.call("resume", user_said="go on")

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


    def test_a_click_for_work_by_hand_is_for_one_wish_and_not_for_the_whole_evening(self):
        settings.put("yes", "button")
        with mock.patch.object(aurora_mcp, "by_hand", time.monotonic() + 99), mock.patch.object(aurora_mcp, "clicked_for", (time.monotonic(), "a mill")):
            self.assertEqual((aurora_mcp.still_by_hand("a mill"), aurora_mcp.still_by_hand("a tower")), (True, False))
            aurora_mcp.clicked_for = time.monotonic() - held.WORK - 1, "a mill"
            self.assertFalse(aurora_mcp.still_by_hand("a mill"))
            for passed, counts in ((held.UNTOLD[1] - 5, True), (held.UNTOLD[1] + 1, False)):  # a program such as Claude's tells no wish, and another one may have begun meanwhile
                aurora_mcp.clicked_for = time.monotonic() - passed, ""
                self.assertEqual(aurora_mcp.still_by_hand(""), counts)

    def test_where_no_wish_is_told_a_click_for_work_by_hand_is_over_sooner(self):
        """Another wish, a minute later, needed no click"""
        settings.put("yes", "button")
        yes = lambda message, choices: ElicitResult(action="accept", content={"answer": "Yes"})
        for said, pause in (("", held.UNTOLD[0]), ("press f7 for me", held.PAUSE)):
            with self.subTest(said), mock.patch.object(aurora_mcp, "told_along", lambda call: (said, ())), mock.patch.object(aurora_mcp, "said_along", lambda call: ""), mock.patch.object(aurora_mcp, "by_hand", 0.0):
                for _ in range(2):  # the click, and what goes on after it
                    self.assertFalse(self.says("press_key", keys="f7", answers=yes)[0])
                    self.assertAlmostEqual(aurora_mcp.by_hand - time.monotonic(), pause, delta=30)

    def test_the_address_of_an_open_page_is_nobodys_business(self):
        """Whoever has it can press the buttons on it, and the agent got it with each question"""
        with mock.patch.object(type(aurora_mcp.page), "runs", True), mock.patch.object(aurora_mcp.page, "url", "http://127.0.0.1:1/secret/"), mock.patch.object(held, "WAITS", 0.1):
            for pages, told in ((0, True), (1, False)):
                self.press()
                with mock.patch.object(aurora_mcp.page, "pages", pages):
                    self.assertEqual("secret" in self.call("resume")[1], told)

    def test_a_long_plan_ends_when_they_stop_it(self):
        """It went on for up to a minute, although nothing of it was wanted any more"""
        self.enterContext(mock.patch.object(aurora_mcp, "ended_at", float("-inf")))
        parts = []

        def plan():
            for n in range(5):
                parts.append(n)
                if n == 1:
                    self.press()
                progress.say(f"room {n}", n, 5)
        with aurora_mcp.within("new_area"), self.assertRaises(aurora_mcp.Halted):
            plan()
        self.assertEqual(parts, [0, 1])
        with aurora_mcp.within("resume"):
            progress.say("Waits for you")  # who asks how it goes on isn't cut off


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

    def test_a_slip_in_their_own_line_loosens_nothing(self):
        """"yes: buttons" counted as "chat", nobody was told, and the next thing that was kept wrote "yes: chat" over it"""
        for line, odd in (("yes: buttons", True), ("yes: button.", False), ('yes: "button"', False), ("yes: button, only me", True), ("Yes = BUTTON", False), ("yes: click", True)):
            with self.subTest(line):
                settings.FILE.write_text(f"{line}\nmy own: words\npreview: adress\n", "utf-8")
                for _ in range(2):
                    self.assertEqual((held.only_click(), settings.of("preview")), (True, "browser"))
                    told = settings.not_understood()
                    self.assertEqual(("preview: adress" in told, line in told, "yes: button counts until it is put right" in told), (True, odd, odd), told)
                    settings.put("web", "offline")  # whatever is kept later leaves their lines as they are
                self.assertIn("my own: words", text := settings.FILE.read_text("utf-8"))
                self.assertIn(line if odd else "yes: button", text)
        for line, told in (("yes - button", ""), ("yes button  # only me", ""), ("  Yes -> BUTTON", ""), ("yes, only me", "yes: , only me")):  # a colon is soon forgotten
            with self.subTest(line):
                settings.FILE.write_text(f"{line}\njust a word of mine\n", "utf-8")
                self.assertEqual((held.only_click(), told in settings.not_understood(), bool(settings.not_understood())), (True, True, bool(told)))
                settings.put("web", "offline")
                self.assertEqual((held.only_click(), "\njust a word of mine\n" in settings.FILE.read_text("utf-8")), (True, True))
        for line in ("yes: chat", "yes chat", "yesterday it was button", "# yes: button", "yes"):
            settings.FILE.write_text(f"{line}\n", "utf-8")
            self.assertEqual((held.only_click(), settings.not_understood()), (False, ""), line)

    def test_a_file_that_can_not_be_read_loosens_nothing(self):
        """Another program held it for a moment. Then "yes: button" counted no longer, and whatever was kept in that moment wrote "yes: chat" into it"""
        settings.put("yes", "button")
        before = settings.FILE.read_bytes()
        with mock.patch.object(Path, "read_bytes", side_effect=PermissionError(13, "Permission denied")), mock.patch.object(settings.time, "sleep"):
            self.assertTrue(held.only_click())
            self.assertEqual(settings.of("web"), "ask")
            with self.assertRaisesRegex(ValueError, "can't be read just now: Permission denied. Nothing was changed"):
                settings.put("web", "offline")
        with mock.patch.object(Path, "replace", side_effect=PermissionError(13, "Permission denied")), self.assertRaisesRegex(ValueError, "can't be written just now"):
            settings.put("web", "offline")
        self.assertEqual(([file.name for file in settings.FILE.parent.iterdir()], settings.FILE.read_bytes()), ([settings.FILE.name], before))
        for way in ("utf-16", "cp1252"):  # as other editors save it
            settings.FILE.write_bytes("game folder: D:\\Spiele\\F\u00fcr mich\nyes: button\n".encode(way))
            self.assertEqual((settings.of("yes"), settings.of("game folder")), ("button", "D:\\Spiele\\F\u00fcr mich"), way)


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

    @staticmethod
    def tileset():
        return next(iter(one.removesuffix(".set") for one in test_smallgame.world().files if one.endswith(".set")))

    def new_area(self, module, name="Old Hall"):
        return words_of(module.call("new_area", name=name, tileset=self.tileset(), width=3, height=3))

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

    def test_a_step_is_taken_back_at_the_second_try_too(self):
        """Another program held the module's file. The toolset was closed by then, so the second try found no step that it could take back, said so, and ended the stop"""
        with keep() as module:
            self.new_area(module)
            module.yes()
            self.new_area(module, "Cellar")
            module.yes()
            self.assertEqual(len(module.areas()), 2)
            aurora_mcp.hold.begin("save module")
            aurora_mcp.step_ended()
            real, tries = Path.write_bytes, []

            def held_by_another(path, data):
                if path == module.module and not tries:
                    tries.append(aurora_mcp.session)
                    raise PermissionError(13, "Permission denied")
                return real(path, data)

            def closes(keep_changes):
                module.close()
                aurora_mcp.session = None  # as the real one does

            def opens(copy, had=None):
                aurora_mcp.session = module
                module.open()
                return "It is open."
            with mock.patch.object(Path, "write_bytes", held_by_another), mock.patch.object(aurora_mcp, "close_toolset", closes), mock.patch.object(aurora_mcp, "open_again", opens):
                self.assertRegex(refused(module, "resume", user_said="take that back"), r"wants the last step back, and that did not work: PermissionError.*\nEverything stays stopped\. Call resume once more")
                self.assertEqual((aurora_mcp.hold.on, tries), (True, [None]))
                self.assertRegex(words_of(module.call("resume")), r"^The user has taken the last step back, and it is done\. That was: preview 2, Cellar\.")
            self.assertEqual((aurora_mcp.hold.on, len(module.areas())), (False, 1))
            aurora_mcp.step_before.going = held.Step(module.module, (), "preview 1", 1, 0.0)
            aurora_mcp.hold.begin()
            module.call("resume", user_said="no, without the barrels")
            self.assertIsNone(aurora_mcp.step_before.going)  # they don't want it back any more

    def test_a_tool_may_call_another_one_on_the_stage(self):
        """No window is there, so no stop key of a toolset either. Whoever asked for one there ended with the one word "panic", as sculpt did with its place"""
        with keep() as module:
            self.new_area(module)
            module.yes()
            with aurora_mcp.on_stage(rehearsal.Rehearsal(0, module.module, "")):
                self.assertFalse(aurora_mcp.stopped_there())
                aurora_mcp.let_go()
                self.assertIn(self.tileset(), aurora_mcp.tools_done([["list_tilesets", {}]])[1][0][0])
                aurora_mcp.hold.begin()  # the user's own key counts there as well
                with self.assertRaisesRegex(ToolError, "^STOPPED: the user stopped you"):
                    aurora_mcp.tools_done([["place", {"area": "oldhall", "things": [{"what": "Keep Table", "x": 15, "y": 15}]}]])
            self.assertTrue(aurora_mcp.hold.on)
            aurora_mcp.hold.over()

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

    def test_something_else_ends_their_yes_to_the_rest(self):
        """"No! Forget the cellar", they wrote. The agent heard it, and make_it(1) made the cellar: the yes to all of it still stood there"""
        with keep() as module:
            self.new_area(module)
            self.new_area(module, "Cellar")
            real, made = aurora_mcp.made_so, []

            def stops(name, values, where=()):
                made.append(values["name"])
                answer = real(name, values, where)
                if len(made) == 1:
                    aurora_mcp.hold.begin()
                return answer
            with mock.patch.object(aurora_mcp, "made_so", stops), mock.patch.object(aurora_mcp, "at_once", lambda *given: (0, [])):
                self.assertIn("goes on with step 2", refused(module, "make_it", number=1, user_said="yes"))
                self.assertIn("Their yes to preview 1 counts no longer: ask again before you make the rest of it.", words_of(module.call("resume", user_said="No! Forget the cellar")))
                self.assertIn("has not said yes to it", refused(module, "make_it", number=1))
                self.assertIn("SHOWN ONLY", self.new_area(module, "Cellar"))  # by no other way either
                self.assertEqual((made, len(module.areas())), (["Old Hall"], 1))
                aurora_mcp.wish = None
                module.call("make_it", number=1, user_said="well, the cellar after all")
            self.assertEqual((made, len(module.areas())), (["Old Hall", "Cellar"], 2))

    def test_their_no_counts_after_a_new_start_as_well(self):
        """They had said yes, stopped it halfway and started the program anew. "No! Forget the cellar", they wrote, and the cellar was made: no module was open yet, so no yes was found to end"""
        for their, counts in (("on_paper", False), ("mill", True)):  # the module in which they had stopped it
            with self.subTest(their), keep() as module:
                self.new_area(module)
                module.yes()
                self.new_area(module, "Cellar")
                aurora_mcp.recipes.agree(2, "yes")
                aurora_mcp.hold.begin()
                aurora_mcp.hold.module, here, aurora_mcp.session = their, aurora_mcp.session, None
                text = words_of(module.call("resume", user_said="No! Forget the cellar"))
                self.assertEqual("Their yes to preview 2 counts no longer" in text, not counts, text)
                aurora_mcp.session = here
                self.assertEqual(bool(aurora_mcp.recipes.get(2)["yes"]), counts)
                self.assertEqual(len(module.areas()), 1)

    TABLES = [{"what": "Keep Table", "x": 15, "y": 15}, {"what": "Keep Table", "x": 5, "y": 5}, {"what": "Keep Table", "x": 25, "y": 25}]

    @staticmethod
    def tables(module):
        """Where the tables of the old hall stand, in the file of the module"""
        return sorted((round(one["x"]), round(one["y"])) for one in aurora_mcp.objects_in(module.files()["oldhall.git"]) if one["kind"] == "placeable")

    @contextlib.contextmanager
    def cut_off(self, after):
        """The user stops everything after so many things were placed for good. From then on nothing is saved either, as in the toolset"""
        real, saves, placed = paper.Work.place_one, paper.Work.saved, []

        def one(work, area, thing):
            if aurora_mcp.hold.on:
                raise aurora_mcp.Halted("The user stopped you.")
            answer = real(work, area, thing)
            placed.append(thing)
            if len(placed) == after:
                aurora_mcp.hold.begin(aurora_mcp.doing)
            return answer

        def saved(work, *given, **how):
            if aurora_mcp.hold.on:
                raise aurora_mcp.Halted("The user stopped you.")
            return saves(work, *given, **how)
        with mock.patch.object(paper.Work, "place_one", one), mock.patch.object(paper.Work, "saved", saved), mock.patch.object(aurora_mcp, "at_once", lambda *given: (0, [])):
            yield

    def hall(self, module):
        self.new_area(module)
        module.yes()
        aurora_mcp.agreed_until = 0.0

    def go_on(self, module):
        aurora_mcp.hold.answered("on")
        return words_of(module.call("resume"))

    def test_what_a_stopped_step_has_placed_is_told_and_not_placed_twice(self):
        """Two of three tables stood there. "Nothing of it is made", the agent heard, and after "go on" there were five"""
        for after in (2, 3):
            with self.subTest(after), keep(AURORA_YES="button") as module:  # with it, all is shown first
                self.hall(module)
                self.assertIn("SHOWN ONLY", words_of(module.call("place", area="Old Hall", things=self.TABLES)))
                aurora_mcp.recipes.agree(2, own=True)
                with self.cut_off(after=after):
                    self.placed_so_far(module, after)
                self.assertEqual(self.tables(module), [(5, 5), (15, 15), (25, 25)])
                self.assertTrue(aurora_mcp.recipes.get(2)["made"])
                self.assertIsNone(module.half)

    def placed_so_far(self, module, many):
        text = refused(module, "make_it", number=2)
        self.assertNotIn("Nothing of it is made", text)
        self.assertRegex(text, r"Step 1, place .*, was at work, and a part of it is there already\. What it says itself: Placed: .*Then: The user stopped you\.")
        self.assertIn("make_it(2) goes on with step 1, ", text)
        self.assertIn(", and makes nothing of it twice.", text)
        self.assertEqual(len(self.tables(module)), many)
        self.go_on(module)
        module.call("make_it", number=2)

    def test_nothing_is_made_twice_after_a_new_start_either(self):
        """Who knew what of it was there has ended. Then the agent looks first"""
        with keep(AURORA_YES="button") as module:
            self.hall(module)
            module.call("place", area="Old Hall", things=self.TABLES)
            aurora_mcp.recipes.agree(2, own=True)
            with self.cut_off(after=2):
                refused(module, "make_it", number=2)
                aurora_mcp.at_work_then.clear()
                module.half = None
                self.go_on(module)
                self.assertRegex(refused(module, "make_it", number=2), r"^Step 1, place .*, was at work when the user stopped it, and a part of it may be there already\. Nothing was made now\. Look at it with area_map .* That was the last step\.$")
            self.assertEqual(len(self.tables(module)), 2)

    def test_another_tool_that_was_stopped_tells_what_of_it_is_there(self):
        with keep() as module:
            self.new_area(module)
            self.new_area(module, "Cellar")
            real, calls = aurora_mcp.made_so, []

            def stops(name, values, where=()):
                answer = real(name, values, where)
                calls.append(values["name"])
                if len(calls) == 1:  # it is there, and what the tool does after that was cut off
                    aurora_mcp.hold.begin()
                    raise aurora_mcp.Halted("The user stopped you.")
                return answer
            with mock.patch.object(aurora_mcp, "made_so", stops), mock.patch.object(aurora_mcp, "at_once", lambda *given: (0, [])):
                self.assertIn("Step 1, new area Old Hall, was at work, and a part of it is there already.", refused(module, "make_it", number=1, user_said="yes"))
                module.call("resume", user_said="go on")
                text = refused(module, "make_it", number=1)
                self.assertRegex(text, r"^Step 1, new area Old Hall, was at work when the user stopped it, and a part of it is there already: .*oldhall\.are, which is new.*Then make_it\(1\) goes on with step 2, new area Cellar\.$")
                self.assertEqual(calls, ["Old Hall"])
                module.call("make_it", number=1)
            self.assertEqual((calls, len(module.areas())), (["Old Hall", "Cellar"], 2))

    def test_a_stop_during_the_last_step_tells_that_all_of_it_is_made(self):
        """The agent heard only that the user had stopped it. Whoever asks which module is open gets nothing else to hear while everything stands still"""
        with keep() as module:
            self.new_area(module)
            real = aurora_mcp.made_so

            def stops(name, values, where=()):
                answer = real(name, values, where)
                aurora_mcp.hold.begin()
                return answer

            def ends():
                if aurora_mcp.hold.on:  # as in a call of an agent. Before the user stops it, the step asks for the open module
                    raise aurora_mcp.Halted("The user stopped you.")
            with mock.patch.object(aurora_mcp, "made_so", stops), mock.patch.object(aurora_mcp, "at_once", lambda *given: (0, [])), mock.patch.object(aurora_mcp, "ends_here", ends), \
                    mock.patch.object(aurora_mcp, "ended_at", float("-inf")):
                text = words_of(aurora_mcp.make_it.__wrapped__(number=1, user_said="yes") if hasattr(aurora_mcp.make_it, "__wrapped__") else [aurora_mcp.make_it(number=1, user_said="yes")])
            self.assertIn("It is in on_paper.mod", text)
            self.assertTrue(aurora_mcp.recipes.get(1)["made"])

    def script(self):
        """Three tables, a step for each"""
        (folder := aurora_mcp.scripts().folder).mkdir(parents=True, exist_ok=True)
        (folder / "three_tables.json").write_text(json.dumps({"name": "three_tables", "about": "three tables", "steps": [{"tool": "place", "with": {"area": "Old Hall", "things": [one]}} for one in self.TABLES]}), "utf-8")

    def test_a_script_that_was_stopped_goes_on_at_its_step(self):
        """It began anew: the first two tables stood there twice"""
        for after in (1, 2, 3):
            with self.subTest(after), keep() as module:
                self.hall(module)
                self.script()
                self.assertIn("SHOWN ONLY", words_of(module.call("run_skill", name="three_tables")))
                with self.cut_off(after=after):
                    text = refused(module, "make_it", number=2, user_said="yes")
                    self.assertIn(f"STOPPED at step {after} of 3", text)
                    self.assertIn(f"A part of step {after} is there, too, and nothing of it will be made twice.", text)
                    self.assertEqual(len(self.tables(module)), after)
                    module.call("resume", user_said="go on")
                    module.call("make_it", number=2)
                self.assertEqual(self.tables(module), [(5, 5), (15, 15), (25, 25)])
                module.call("run_skill", name="three_tables")
                self.assertEqual(aurora_mcp.goes_on_at({"name": "three_tables"}, 3), 1)  # a new wish for the same begins at its beginning

    def test_something_else_ends_their_yes_to_the_rest_of_a_script(self):
        """"No! No more tables", they wrote. run_skill(start=3) made the third one, for it had begun once"""
        for choice in ("chat", "button"):
            with self.subTest(choice), keep(AURORA_YES=choice) as module, mock.patch.object(held, "WAITS", 0.2):
                self.hall(module)
                self.script()
                module.call("run_skill", name="three_tables")
                aurora_mcp.recipes.agree(2, own=True)
                with self.cut_off(after=2):
                    refused(module, "make_it", number=2)
                    aurora_mcp.hold.answered("other", "No! No more tables")
                    self.assertIn("Their yes to preview 2 and the script three_tables counts no longer", words_of(module.call("resume")))
                    aurora_mcp.agreed_until = 0.0
                    self.assertIn("SHOWN ONLY", words_of(module.call("run_skill", name="three_tables", start=3)))
                self.assertEqual(len(self.tables(module)), 2)

    def test_what_was_stopped_while_it_was_planned_is_not_shown(self):
        """The plan of a large area went on for a second after the key, and then stood on the page with a button"""
        with keep() as module:
            real = aurora_mcp.joined

            def stops(*given, **how):
                answer = real(*given, **how)
                aurora_mcp.hold.begin()
                return answer
            with mock.patch.object(aurora_mcp, "joined", stops), self.assertRaisesRegex(ToolError, "STOPPED"):
                self.new_area(module)
            self.assertEqual((module.scenes, aurora_mcp.recipes.all()), ([], []))

    def test_the_time_to_think_begins_when_it_is_on_the_page(self):
        """It ran from the moment the drawing began. An agent that had waited for a large picture, and then said that they said yes, was believed at once"""
        with keep() as module:
            real, passed, shows = time.monotonic, [0.0], aurora_mcp.page.show

            def slowly(*given, **how):
                passed[0] += 30
                return shows(*given, **how)
            held.SOON.update(yes=4.0)
            with mock.patch.object(held.time, "monotonic", lambda: real() + passed[0]), mock.patch.object(aurora_mcp.page, "show", slowly):
                self.new_area(module)
                self.assertGreaterEqual(passed[0], 30)
                self.assertRegex(refused(module, "make_it", number=1, user_said="yes, make it"), r"^NOTHING WAS MADE YET\. That came \d+\.\d seconds after it was shown\.")
                passed[0] += 60
                module.call("make_it", number=1, user_said="yes, make it")
            self.assertEqual(len(module.areas()), 1)

    def test_who_made_up_a_yes_three_times_needs_their_click_and_a_page_opens_for_it(self):
        """Only their click counted from then on, and nobody had opened a page where they could have clicked"""
        with keep() as module, mock.patch.object(held, "WAITS", 0.2):
            held.SOON.update(yes=4.0)
            self.new_area(module)
            opens = []
            with mock.patch.object(aurora_mcp.page, "show", lambda scene, *given, how="browser", **more: opens.append(how) or (None, "")):
                for _ in range(held.TRIES - 1):
                    self.assertIn("wait for their message, or for their click on Make it on the page.", refused(module, "make_it", number=1, user_said="yes, make it"))
                self.assertEqual(opens, [])
                text = refused(module, "make_it", number=1, user_said="yes, make it")
                self.assertEqual((opens, "wait for their click on Make it on the page" in text, "their message" in text), ([settings.of("preview")], True, False), text)
                aurora_mcp.shown_at[1].since -= 999
                self.assertIn("Only the user's own click counts here now.", refused(module, "make_it", number=1, user_said="yes, make it"))
            self.assertEqual(len(module.areas()), 0)
            aurora_mcp.recipes.agree(1, own=True)
            module.call("make_it", number=1)
            self.assertEqual(len(module.areas()), 1)

    def test_a_click_is_for_one_and_not_for_any_number_of_copies(self):
        """Make it, pressed once for a ring, made forty of them: make_it(2, area=...) goes as often as one likes after that"""
        with keep(AURORA_YES="button") as module, mock.patch.object(held, "WAITS", 0.2):
            self.new_area(module)
            module.yes()
            module.call("make_thing", what="a gold ring", size=[0.3, 0.3], area="Old Hall", x=15, y=15, hak="rings")
            module.yes()
            here = dict(module.files())
            self.assertIn("only that counts as their yes", refused(module, "make_it", number=2, area="Old Hall", x=10, y=10, user_said="yes, one more"))
            self.assertEqual(module.files(), here)
            aurora_mcp.recipes.agree(2, own=True)
            module.call("make_it", number=2, area="Old Hall", x=10, y=10)  # there, and not where it was shown
            self.assertNotEqual(module.files(), here)
            module.call("place", area="Old Hall", things=[{"what": "Keep Table", "x": 15, "y": 25}])
            module.yes()
            here = dict(module.files())
            self.assertIn("its steps say themselves where they belong: place. Do they want the same elsewhere?", refused(module, "make_it", number=3, area="Old Hall", x=5, y=5))  # and nobody is asked for a click
            self.assertEqual(module.files(), here)

    def test_a_yes_is_for_what_they_were_asked_about(self):
        """While the question stood in their program, the agent put the cellar into the same preview, and their yes to the hall made both"""
        yes = mock.Mock(action="accept", data=held.Yes(answer="Yes"))
        with keep(AURORA_YES="button") as module, mock.patch.object(held, "WAITS", 0.2):
            self.new_area(module)
            self.assertEqual(aurora_mcp.click_for("make_it", {"number": 1}), "Shall this be made? Preview 1: Old Hall")
            self.new_area(module, "Cellar")
            aurora_mcp.click_for("make_it", {"number": 1})  # a program is asked in two rounds
            with self.assertRaisesRegex(ToolError, "It has changed while they were asked\\. The user's own click is still missing"):
                aurora_mcp.clicked_first("make_it", {"number": 1}, None, yes)
            self.assertFalse(aurora_mcp.recipes.get(1).get("own"))
            aurora_mcp.click_for("make_it", {"number": 1})
            steps = aurora_mcp.recipes.get(1)["steps"]
            aurora_mcp.recipes.note(1, steps=[[name, {**given, "width": 12, "height": 12}] for name, given in steps])  # just as many, and four times as large
            with self.assertRaisesRegex(ToolError, "It has changed while they were asked"):
                aurora_mcp.clicked_first("make_it", {"number": 1}, None, yes)
            aurora_mcp.click_for("make_it", {"number": 1})
            aurora_mcp.recipes.note(1, steps=steps)  # and their program gave up on that question
            aurora_mcp.click_for("make_it", {"number": 1}, anew=True)
            aurora_mcp.clicked_first("make_it", {"number": 1}, None, yes)
            self.assertTrue(aurora_mcp.recipes.get(1)["own"])
            aurora_mcp.recipes.note(1, own=False)
            aurora_mcp.click_for("make_it", {"number": 1})
            aurora_mcp.clicked_first("make_it", {"number": 1}, None, yes)
            self.assertTrue(aurora_mcp.recipes.get(1)["own"])

    def test_a_preview_without_a_module_belongs_to_the_one_who_showed_it(self):
        """What another agent had shown while no module was open fitted everywhere: make_it() without a number made that one's dragon pit"""
        with keep() as module:
            browser.Recipes(aurora_mcp.recipes.path).add(7, "pit-1", "A dragon pit", [["new_area", {"name": "Pit"}]])
            self.assertIn("There is no preview of something new. Call preview first. (Another program showed preview 7, 'A dragon pit': make_it(7) makes that one, if the user means it.)", refused(module, "make_it", user_said="yes"))
            aurora_mcp.recipes.add(8, "mill-1", "A mill", [["new_area", {"name": "Mill"}]])
            self.assertEqual((aurora_mcp.previewed(0)["title"], aurora_mcp.previewed(7)["title"]), ("A mill", "A dragon pit"))

    def test_a_preview_belongs_to_the_module_it_was_shown_for(self):
        """Two agents, each in its own module, write into one file. "The last one" was that of the other, and a yes to a mill made a hall"""
        with keep() as module:
            self.new_area(module)
            other = str(module.home / "mill_agent.mod")
            aurora_mcp.recipes.add(2, "mill-1", "A mill", [["new_area", {"name": "Mill"}]], module=other)
            self.assertEqual((aurora_mcp.previewed(0)["title"], aurora_mcp.previewed(2)["title"]), ("Old Hall", "A mill"))
            self.assertIn("Preview 2 was shown for mill, and on_paper is open now, so nothing was made.", refused(module, "make_it", number=2, user_said="yes"))
            module.call("make_it", user_said="yes")
            self.assertEqual(len(module.areas()), 1)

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
