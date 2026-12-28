"""Tests of two servers at work on one module (nextdoor.py): the window of our own toolset and an agent. No save of either may be lost, and one row of undo holds what both did. None of them needs the game"""
import contextlib
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import aurora_mcp  # noqa: E402
import books  # noqa: E402
import byfiles  # noqa: E402
import copies  # noqa: E402
import driver  # noqa: E402
import modfile  # noqa: E402
import nextdoor  # noqa: E402
import test_panels  # noqa: E402
from module_check import load_gff, read_module  # noqa: E402
from test_panels import OPEN, by_hand, called, reads  # noqa: E402

QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WORKER = '''
import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import test_panels, find_game, allowed, aurora_mcp, paper, test_smallgame
folder, name = Path(sys.argv[2]), sys.argv[3]
with paper.opened(test_smallgame.world()):
    paper.MAY.append(folder)
    aurora_mcp.session, aurora_mcp.DATA, allowed.may = None, folder / "data", lambda path, write=False: True
    test_panels.OPEN(str(folder / "yard.mod"))
    (folder / f"{name}.ready").touch()
    while not (folder / "go").exists():
        time.sleep(0.01)
    for n in range(20):
        test_panels.called("set_properties", test_panels.by_hand(f"quest {name}{n}"), what=f"journal > {name}{n}", values={"Name": f"Quest {name}{n}"})
    print(len(aurora_mcp.session.past), aurora_mcp.session.saves)
'''


def quests(file):
    return sorted(str(one["Tag"]) for one in load_gff(read_module(file)["module.jrl"])[0]["Categories"])


class Together(unittest.TestCase):
    def test_forty_changes_at_the_same_time_are_all_there(self):
        """Two editors in two processes, each with twenty small changes in one and the same file of the module"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        (folder / "data").mkdir()
        (folder / "work.py").write_text(WORKER, "utf-8")
        for name in ("yard.mod", "yard_agent.mod"):
            (folder / name).write_bytes(test_panels.yard())
        both = [subprocess.Popen([sys.executable, "-X", "utf8", str(folder / "work.py"), str(HERE), str(folder), name], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                 creationflags=QUIET, env=os.environ | {"AURORA_HAND": "1", "AURORA_TRIAL": "", "AURORA_EDITOR": "files"}) for name in "AB"]
        for one in both:
            self.addCleanup(one.kill)
        until = time.monotonic() + 90
        while time.monotonic() < until and not all((folder / f"{name}.ready").exists() for name in "AB") and all(one.poll() is None for one in both):
            time.sleep(0.05)
        (folder / "go").touch()
        for one in both:
            out, err = one.communicate(timeout=180)
            self.assertEqual(one.returncode, 0, err[-3000:])
            self.assertEqual(out.split()[1], "20", "each change was saved once")
        self.assertEqual([one for one in quests(folder / "yard_agent.mod") if one != "RATS"], sorted(f"{name}{n}" for name in "AB" for n in range(20)))
        self.assertEqual([path.name for path in folder.glob("yard*")], ["yard.mod", "yard_agent.mod"])  # neither a lock nor half a module stays behind

    def test_a_module_is_opened_while_another_program_writes_the_same_backup(self):
        """Two windows opened one module in the same second. Both wrote the same backup, and the second one was told that the file is in use"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        (module := folder / "yard_agent.mod").write_bytes(b"whole")
        copy, busy = shutil.copy2, [PermissionError(13, "in use")] * 3
        with mock.patch.object(copies.shutil, "copy2", side_effect=lambda *given: (_ for _ in ()).throw(busy.pop()) if busy else copy(*given)), mock.patch.object(copies.time, "sleep"):
            kept = copies.back_up(module, folder / "backups")
        self.assertEqual((kept.read_bytes(), busy, [one.name for one in (folder / "backups").iterdir()]), (b"whole", [], [kept.name]))
        with mock.patch.object(copies.os, "replace", side_effect=PermissionError(13, "in use")), mock.patch.object(copies.time, "sleep"), self.assertRaises(PermissionError):  # it isn't tried for ever
            copies.back_up(module, folder / "backups")
        self.assertEqual([one.suffix for one in (folder / "backups").iterdir()], [".mod"])  # no half of a copy stays behind
        many = [threading.Thread(target=copies.back_up, args=(module, folder / "backups")) for _ in range(12)]
        with mock.patch.object(threading, "excepthook") as wrong:
            for one in many:
                one.start()
            for one in many:
                one.join()
        self.assertEqual(wrong.call_args_list, [])

    def test_who_saved_is_heard_also_while_the_file_and_its_words_are_changed(self):
        """Whoever reads a file in the moment in which another one takes its place is refused, or hears that there is none. One in twenty was then taken for the work of a program that nobody knows, and a step was not saved"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        (module := folder / "yard_agent.mod").write_bytes(b"one")
        before = nextdoor.state_of(module)
        module.write_bytes(b"another")
        nextdoor.leave(folder, module, before, nextdoor.state_of(module), "a new quest")
        read, look = Path.read_text, Path.stat
        for what, wrong, at in (("the words can't be read", PermissionError(13, "in use"), "read_text"), ("the file isn't there", FileNotFoundError(2, "gone"), "stat"), ("the file can't be looked at", PermissionError(13, "in use"), "stat")):
            busy, does = [wrong] * 3, read if at == "read_text" else look
            with self.subTest(what), mock.patch.object(Path, at, autospec=True, side_effect=lambda path, *given, **more: (_ for _ in ()).throw(busy.pop()) if busy and path.parent != folder.parent and path.suffix in (".mod", ".json") else does(path, *given, **more)):
                self.assertEqual((nextdoor.left(folder, module, before, nextdoor.state_of(module)), busy), (["a new quest"], []))
        self.assertIsNone(nextdoor.state_of(folder / "nothing.mod"))

    def test_a_lock_goes_with_the_program_that_held_it(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        holds = subprocess.Popen([sys.executable, "-X", "utf8", "-c", f"import sys; sys.path.insert(0, {str(HERE)!r})\nimport nextdoor, time\nwith nextdoor.alone({str(folder / 'a.mod')!r}):\n    print('mine', flush=True); time.sleep(60)"],
                                 stdout=subprocess.PIPE, creationflags=QUIET)
        self.addCleanup(holds.stdout.close)
        self.assertEqual(holds.stdout.readline().strip(), b"mine")
        with mock.patch.object(nextdoor, "WAIT", 0.3), self.assertRaisesRegex(RuntimeError, "has held a.mod.lock"), nextdoor.alone(folder / "a.mod"):
            pass
        holds.kill()
        holds.wait(60)
        with nextdoor.alone(folder / "a.mod"):
            pass
        self.assertEqual([*folder.iterdir()], [])


class Slow(unittest.TestCase):
    """The window answers late, for the computer has much to do"""
    def setUp(self):
        heard = self.heard = []

        class Answers(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                what = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                time.sleep(what["after"])
                heard.append(what["words"])
                with contextlib.suppress(OSError):  # nobody waits any longer
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"shown": true}')

            def log_message(self, *_):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "toolset_open.json").write_text(json.dumps({"address": f"http://127.0.0.1:{server.server_address[1]}/0123456789abcdef/"}), "utf-8")
        self.window = nextdoor.Window(lambda: folder)

    def say(self, words, after=0.0):
        return bool(self.window.asked("said", words=words, after=after).get("shown"))

    def test_the_window_that_started_this_server_hears_each_word_however_slow_it_is(self):
        """An answer after 0.8 seconds was too late, and from then on the window never heard a word again: somebody wrote what shall be different, and nothing happened"""
        with mock.patch.dict("os.environ", {"AURORA_HAND": "1"}), mock.patch.object(nextdoor, "SOON", 0.05):
            self.assertEqual([self.say("an elf", 0.3), self.say("with a bow")], [True, True])
        self.assertEqual(self.heard, ["an elf", "with a bow"])

    def test_one_that_is_slow_once_is_asked_again_by_an_agent_and_one_that_never_answers_is_not(self):
        with mock.patch.dict("os.environ", {"AURORA_HAND": ""}), mock.patch.object(nextdoor, "SOON", 0.15):
            self.assertEqual([self.say("one", 0.4), self.say("two")], [False, True])
            self.assertEqual([self.say(str(n), 0.4) for n in range(nextdoor.QUIET)], [False] * nextdoor.QUIET)
            self.assertFalse(self.say("late"))
        time.sleep(0.5)
        self.assertNotIn("late", self.heard)


class Window(test_panels.Window):
    """This server is the one behind the window, and other() is that of an agent"""
    def setUp(self):
        super().setUp()
        self.data = Path(aurora_mcp.session.data)

    def other(self):
        return byfiles.Open(self.file, self.data)

    def test_a_step_is_saved_also_if_somebody_reads_the_module_just_then(self):
        """A virus scanner or a backup has it open for a moment, and Windows lets nobody change it meanwhile"""
        real, busy = os.replace, [PermissionError(13, "in use")] * 3
        with mock.patch.object(byfiles.os, "replace", side_effect=lambda old, new: (_ for _ in ()).throw(busy.pop()) if busy and str(new).endswith(".mod") else real(old, new)):
            self.assertEqual((self.write(aurora_mcp.session)[0], busy), (True, []))
        self.assertIn("WELL", quests(self.file))

    def write(self, open, name="WELL", words="a quest about the well"):
        open.doing = 1.0, words
        self.begin(open, name)
        return open.save()

    def begin(self, open, name):
        """Changed, and not saved yet"""
        open.check.kept |= books.changed("journal", name, {"Name": "The well"}, open.check.kept)[0]

    def now(self):
        return reads(aurora_mcp.its_state)

    def test_what_an_agent_has_done_is_here_with_the_next_step_and_undo_takes_it_back(self):
        self.change("thing:hall/placeable/0", {"Name": "Mine"}, "Chest, Name: Mine")
        self.assertTrue(self.write(self.other())[0])
        self.assertEqual((self.now()["elsewhere"], self.now()["others"]), (False, ["a quest about the well"]))
        said = self.change("thing:hall/placeable/0", {"Hardness": 9}, "Chest, Hardness: 9")
        self.assertIn("An agent has changed this module: a quest about the well.", said)
        self.assertEqual(quests(self.file), ["RATS", "WELL"])
        self.assertEqual([one.words for one in aurora_mcp.session.past], ["Chest, Name: Mine", "a quest about the well", "Chest, Hardness: 9"])
        for _ in range(2):
            called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual((quests(self.file), test_panels.creatures.called(self.chests()[0])), (["RATS"], "Mine"))
        called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual(modfile.read(self.file.read_bytes()).files, modfile.read(test_panels.yard()).files)

    def test_a_thing_that_needs_a_hak_is_one_step_and_nobody_asks_who_wrote_the_module(self):
        """The module is closed and opened again for that. All that could be undone before was gone then, the step had no name, and in the other window a stranger seemed to have written the file"""
        theirs = self.other()
        self.change("thing:hall/placeable/0", {"Name": "Mine"}, "Chest, Name: Mine")
        with mock.patch.multiple(aurora_mcp, looks_first=lambda: False, open_module=OPEN, close_toolset=test_panels.CLOSE):  # as in earnest: a module on paper has a short way instead
            called("make_thing", by_hand("the old stone"), what="Old Stone: a mossy stone altar, 1 m wide", area="Hall", x=25, y=35)
        self.assertEqual((self.now()["undo"], self.now()["elsewhere"]), ("the old stone", False))
        self.assertEqual([one.words for one in aurora_mcp.session.past], ["Chest, Name: Mine", "the old stone"])
        self.assertEqual(theirs.others(), ["Chest, Name: Mine", "the old stone"])
        for _ in range(2):
            called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual(modfile.read(self.file.read_bytes()).files, modfile.read(test_panels.yard()).files)

    def test_the_agent_hears_what_the_user_has_done(self):
        theirs = self.other()
        self.change("thing:hall/placeable/0", {"Name": "Mine"}, "Chest, Name: Mine")
        with mock.patch.object(aurora_mcp, "session", theirs), mock.patch.dict("os.environ", {"AURORA_HAND": ""}):
            self.assertRegex(aurora_mcp.read_anew(), r"In their own toolset the user has meanwhile changed this module: Chest, Name: Mine\. ")
            self.assertEqual(aurora_mcp.read_anew(), "")
            self.assertIn("Mine", str(load_gff(theirs.check.kept["hall.git"])[0]["Placeable List"][0]["LocName"]))

    def test_what_nobody_of_us_has_written_is_never_taken_for_ours(self):
        self.write(self.other())
        before = self.sum()
        self.change("thing:hall/placeable/0", {"Hardness": 9})  # it knows that one
        files = modfile.read(self.file.read_bytes()).files
        modfile.write(self.file, files | {"au.nss": b"void main() {}"})  # the Aurora toolset saves
        foreign = self.sum()
        self.assertEqual((self.now()["elsewhere"], self.now()["others"]), (True, []))
        with self.assertRaisesRegex(aurora_mcp.ToolError, "NOT SAVED: another program has changed yard_agent.mod"):
            self.change("thing:hall/placeable/0", {"Hardness": 3})
        self.assertEqual(self.sum(), foreign)
        self.assertNotEqual(before, foreign)
        self.write(self.other(), "LATER")  # an agent opens that and goes on: its own word says nothing about what lay between
        self.assertEqual((self.now()["elsewhere"], self.now()["others"]), (True, []))

    def test_the_aurora_toolset_never_writes_over_what_the_user_did_in_ours(self):
        aurora = driver.Driver(mock.Mock(takes_mouse=False, exe=None), self.file, self.data)
        with mock.patch.object(aurora, "areas", lambda: ["hall"]), mock.patch.object(aurora, "nothing_to_save", side_effect=RuntimeError("it saves")):
            with self.assertRaisesRegex(RuntimeError, "it saves"):  # nobody has touched it
                aurora.save()
            self.change("thing:hall/placeable/0", {"Name": "Mine"}, "Chest, Name: Mine")
            passed, why = aurora.save()
        self.assertFalse(passed)
        self.assertRegex(why, "has changed there: Chest, Name: Mine.*open_module again")

    def test_who_was_slower_does_it_again_on_what_is_there(self):
        theirs, tried = self.other(), []

        def step():
            self.begin(aurora_mcp.session, "MINE")
            if not tried:
                self.write(theirs)
            tried.append(1)
            return "made"
        aurora_mcp.session.doing = 5.0, "mine"
        self.assertEqual(aurora_mcp.in_whole(step), "made")
        self.assertEqual((len(tried), quests(self.file)), (2, ["MINE", "RATS", "WELL"]))
        self.assertEqual([one.words for one in aurora_mcp.session.past], ["a quest about the well", "mine"])

    def test_what_is_half_saved_is_not_done_twice(self):
        theirs = self.other()

        def step():
            self.write(aurora_mcp.session, "FIRST")
            theirs.catch_up()
            self.write(theirs)
            self.begin(aurora_mcp.session, "SECOND")
            return "made"
        with self.assertRaisesRegex(aurora_mcp.ToolError, "Only the first part of this step"):
            aurora_mcp.in_whole(step)
        self.assertEqual(quests(self.file), ["FIRST", "RATS", "WELL"])


class Fallen(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.window = nextdoor.Window(lambda: self.folder)

    def there(self, port):
        self.window.file.write_text(json.dumps({"address": f"http://127.0.0.1:{port}/a-secret-word/"}), "utf-8")

    @unittest.skipUnless(hasattr(socket, "SO_EXCLUSIVEADDRUSE"), "only Windows lets a caller wait at a port where nobody is")
    def test_nobody_waits_for_a_window_that_fell(self):
        """It has left its address behind. Each new engine waited nearly a second for it, in the middle of the first open_module"""
        with socket.socket() as place:
            place.bind(("127.0.0.1", 0))
            port = place.getsockname()[1]
        self.there(port)
        with mock.patch.object(nextdoor.http.client, "HTTPConnection", side_effect=AssertionError("asked")):
            self.assertEqual((self.window.asked("there"), self.window.has("yard.mod"), self.window.shows("http://127.0.0.1:1/x/", self.fail)), ({}, False, False))
        self.assertTrue(self.window.file.exists())  # it is the window's own, and one that opens writes over it
        with socket.socket() as place:  # whoever tried the port has given it back
            place.bind(("127.0.0.1", port))

    def test_a_window_that_is_there_is_still_asked(self):
        said = []

        class Answers(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                said.append(self.path)
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"module": "yard_agent.mod"}')

            def log_message(self, *given):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Answers)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.there(server.server_address[1])
        with mock.patch.object(nextdoor, "SOON", 10):
            self.assertTrue(self.window.has("yard.mod"))
        self.assertFalse(nextdoor.nobody(server.server_address[1]))
        self.assertEqual(said, ["/a-secret-word/there"])


if __name__ == "__main__":
    unittest.main()
