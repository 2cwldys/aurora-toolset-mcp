"""Tests the window: what the page is told and what it may do, with a pretend agent. No window opens."""
import ast
import asyncio
import base64
import contextlib
import hashlib
import http.client
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ["AURORA_WINDOW"] = "address"
os.environ.setdefault("AURORA_VOICE_INPUT", "later")  # or each page would ask whether Hex shall be fetched
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "local_agent"), str(HERE.parent / "aurora_mcp")]
import agent
import browser
import dictation
import settings
import window
from screen import Screen
from talks import Talks
from terminal import Terminal

sys.path.append(str(HERE.parent / "tools"))
import pretend_hex

NODE = shutil.which("node")


class Tests(unittest.TestCase):
    def setUp(self):
        self.it = window.Window()
        self.addCleanup(self.it.server.server_close)
        self.addCleanup(self.it.server.shutdown)
        self.addCleanup(setattr, self.it, "closed", True)
        threading.Thread(target=self.it.server.serve_forever, daemon=True).start()

    def ask(self, way, data=None, **headers):
        """-> (the code, the headers, the text) of one request"""
        line = http.client.HTTPConnection("127.0.0.1", self.it.server.server_address[1], timeout=60)
        with contextlib.closing(line):
            line.request("GET" if data is None else "POST", way, data, {"Origin": self.it.server.home, **{name.replace("_", "-"): value for name, value in headers.items()}} if data is not None else headers)
            answer = line.getresponse()
            return answer.status, dict(answer.getheaders()), answer.read()

    def says(self, what, **more):
        return self.ask(f"/{self.it.server.word}/{what}", json.dumps(more))[0]

    def story(self):
        return [{key: value for key, value in one.items() if key != "n"} for one in self.it.story.lines]

    def test_only_this_window_gets_in(self):
        word = self.it.server.word
        self.assertEqual(self.ask(f"/{word}/")[0], 200)
        for way in ("/", "/page/window.js", "/wrong/", f"/{word}/page/../window.py", f"/{word}/page/window.py", f"/{word}/page/%2e%2e/window.py", f"/{word}/pictures/1.jpg", f"/{word}/said"):
            self.assertEqual(self.ask(way)[0], 404, way)
        self.assertEqual(self.ask(f"/{word}/", Host="evil.example")[0], 404)  # a name of somebody else that leads to this computer
        for headers in ({"Origin": "http://evil.example"}, {"Origin": "null"}, {"Origin": "http://127.0.0.1:1"}):
            self.assertEqual(self.ask(f"/{word}/said", '{"words": "delete all"}', **headers)[0], 403, headers)
        for data in ("{broken", '["a list"]'):
            self.assertEqual(self.ask(f"/{word}/said", data)[0], 400)
        self.assertEqual((self.it.lines, self.story()), ([], []))
        self.says("said", words="a" * 99999)
        self.assertEqual(len(self.it.said()[0]), window.TEXT)

    def test_the_page_runs_nothing_but_its_own_script(self):
        _, headers, page = self.ask(f"/{self.it.server.word}/")
        rules = dict(rule.split(" ", 1) for rule in headers["Content-Security-Policy"].split("; "))
        nonce = re.search(r"'nonce-([\w-]+)'", rules["script-src"])[1]
        self.assertIn(f'nonce="{nonce}"'.encode(), page)
        self.assertEqual((rules["default-src"], rules["frame-ancestors"], rules["frame-src"], headers["X-Frame-Options"]), ("'none'", "'none'", "http://127.0.0.1:*", "DENY"))
        self.assertNotIn(b"{nonce}", page)
        script = (HERE / "page" / "window.js").read_text("utf-8")
        for way in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):  # words of a model or of a module are never read as HTML
            self.assertNotIn(way, script)
        self.assertNotRegex((HERE / "page" / "index.html").read_text("utf-8") + (HERE / "page" / "look.css").read_text("utf-8"), r"(?:src|href)=\"https?:|url\(https?:|@import")  # nothing comes from the internet

    def test_a_page_that_is_loaded_anew_hears_all_of_it_again(self):
        it = self.it
        it.hello("qwen3.5:9b")
        it.hears("a hall")
        it.step("Opens the module hall")
        it.did(True, "It is open.")
        first = it.story.page()
        it.answer("Here it is.")
        second = it.story.page()
        heard = lambda page: [page.get_nowait() for _ in range(page.qsize())]
        one, two = heard(first), heard(second)
        self.assertEqual([x for x in one if "n" in x], [x for x in two if "n" in x])
        self.assertEqual([x["n"] for x in two if "n" in x], [1, 2, 3, 4])
        self.assertIn({"now": "model", "name": "qwen3.5:9b"}, two)
        it.story.gone(first)
        it.note("Only for the second")
        self.assertEqual((first.qsize(), second.qsize()), (0, 1))
        it.now("model", name="qwen3.5:9b")
        self.assertEqual(second.qsize(), 1)  # nothing new, so nobody is told

    def test_the_news_arrive_at_an_open_page(self):
        line = http.client.HTTPConnection("127.0.0.1", self.it.server.server_address[1], timeout=60)
        self.addCleanup(line.close)
        line.request("GET", f"/{self.it.server.word}/news")
        answer = line.getresponse()
        self.assertEqual(answer.getheader("Content-Type"), "text/event-stream")
        threading.Timer(0.2, self.it.answer, ["A king <b>and</b> a queen"]).start()
        while b"queen" not in (row := answer.fp.readline()):
            pass
        self.assertEqual(json.loads(row.decode().removeprefix("data: ")), {"n": 1, "is": "answer", "text": "A king <b>and</b> a queen"})

    def test_what_is_said_on_the_page_reaches_the_agent(self):
        self.assertEqual(self.says("typing"), 200)
        self.assertTrue(self.it.typing())
        self.assertEqual(self.says("said", words="  a mill\r\nby the river "), 200)
        self.assertFalse(self.it.typing())
        self.assertEqual((self.says("said", words="  "), self.says("said", words="/fast")), (200, 200))
        self.assertEqual(self.it.said(), ["a mill\nby the river", "/fast"])
        self.assertEqual(self.story(), [{"is": "you", "text": "a mill\nby the river"}])  # a command isn't part of the talk
        self.says("typing")
        self.says("typing", on=False)
        self.assertFalse(self.it.typing())
        stopped = []
        self.it.on_escape = lambda: stopped.append(1)
        self.assertEqual((self.says("stop"), stopped, self.says("nothing")), (200, [1], 404))

    def test_a_question_has_its_answers_as_buttons(self):
        it = self.it
        it.asks(agent.SHALL_I, agent.MAKE_IT, "or what shall be different")
        self.assertEqual(self.story()[-1], {"is": "asks", "text": agent.SHALL_I, "choices": [["yes", "Yes, make it"], ["no", "Not like this"]], "else": "Or what shall be different"})
        self.says("said", words="yes")
        self.assertEqual(asyncio.run(it.next()), "yes")
        self.assertEqual(self.story()[1:], [{"is": "answered", "text": "yes"}])  # not as a line of its own
        it.asks("May I?")
        it.heard("On the preview page: Yes, make it", "On the preview page: Yes, make it: make_it(5)")
        self.assertEqual(asyncio.run(it.next()), "On the preview page: Yes, make it: make_it(5)")
        self.assertEqual(self.story()[-1], {"is": "answered", "text": "On the preview page: Yes, make it"})
        it.asks("May I?")
        it.trouble("Stopped.")
        self.assertEqual(self.story()[-2:], [{"is": "answered", "text": ""}, {"is": "trouble", "text": "Stopped."}])  # nobody waits for that answer any more
        it.asks("May I?")
        self.says("said", words="/fast")
        self.assertEqual(asyncio.run(it.next()), "/fast")
        self.assertTrue(it.asked)

    def test_pictures_and_long_answers_stay_small(self):
        it = self.it
        for number in range(window.PICTURES + 3):
            it.picture(base64.b64encode(b"\xff\xd8" + bytes([number])).decode(), "The heart of the scene")
        self.assertEqual(len(it.pictures), window.PICTURES)
        last = self.story()[-1]
        self.assertEqual(last["about"], "The heart of the scene")
        code, headers, data = self.ask(f"/{it.server.word}/{last['src']}")
        self.assertEqual((code, headers["Content-Type"], data), (200, "image/jpeg", b"\xff\xd8" + bytes([window.PICTURES + 2])))
        it.step("Looks")
        it.did(False, "x" * 99999)
        self.assertEqual((len(self.story()[-1]["text"]), self.story()[-1]["fine"]), (window.TEXT, False))
        for number in range(window.LINES + 5):
            it.note(str(number))
        self.assertEqual((len(it.story.lines), it.story.lines[-1]["text"]), (window.LINES, str(window.LINES + 4)))

    def test_an_earlier_talk_and_a_new_one(self):
        it, folder = self.it, Path(self.enterContext(tempfile.TemporaryDirectory()))
        talks = Talks(folder)
        talks.save([{"role": "user", "content": "a harbor\nat night"}])
        it.rests(talks)
        self.assertEqual(it.story.states["past"]["all"], [])  # the talk that goes on now is no earlier one
        name = talks.path.stem
        talks.new()
        it.rests(talks)
        self.assertEqual(it.story.states["past"]["all"], [[name, "a harbor at night", "just now"]])
        it.hears("a hall")
        it.fresh(words="A new talk.")
        self.assertEqual(self.story(), [{"is": "new"}])  # the page shows its welcome, and no line in its place
        it.fresh([("you", "a harbor"), ("step", "Opens it"), ("did", "Open."), ("answer", "Done.")])
        self.assertEqual(self.story(), [{"is": "new"}, {"is": "you", "text": "a harbor"}, {"is": "step", "text": "Opens it"}, {"is": "did", "text": "Open.", "fine": True}, {"is": "answer", "text": "Done."}])

    def test_the_modules_and_the_world_stand_at_the_left(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (home / "modules").mkdir()
        for age, name in enumerate(("harbor_agent.mod", "harbor.mod", "zz_trial_agent.mod", "old.mod", "notes.txt")):
            (home / "modules" / name).write_bytes(b"")
            os.utime(home / "modules" / name, (time.time() - age * 7200,) * 2)
        self.enterContext(mock.patch.object(window.find_game, "user_folder", lambda: home))
        self.enterContext(mock.patch.dict(os.environ, {window.allowed.TRIAL: ""}))
        self.assertEqual(window.modules(), [["harbor", "just now"], ["zz_trial", "4 hours ago"], ["old", "6 hours ago"]])
        self.assertEqual(window.modules(1), [["harbor", "just now"]])
        with mock.patch.dict(os.environ, {window.allowed.TRIAL: "zz_ aurora_demo"}):
            self.assertEqual(window.modules(), [["zz_trial", "4 hours ago"]])
        self.enterContext(mock.patch.object(window.allowed, "WORKSPACE", home))
        self.it.world()
        self.assertNotIn("world", self.it.story.states)  # nothing is open yet
        self.it.now("module", name="harbor")
        self.assertEqual(self.it.story.states["world"]["lines"], [])
        window.worlds.change("harbor", "a cold northern kingdom, guards wear black")
        window.worlds.change("harbor", "always foggy", "pier")
        self.it.world()  # as the watch does it: the agent keeps what the user says, and the user may write into the file
        self.assertEqual(self.it.story.states["world"]["lines"], [["kind", "a cold northern kingdom", ""], ["people", "guards wear black", ""], ["light", "always foggy", "pier"]])

    def test_who_closes_the_window_ends_the_work(self):
        it, left = self.it, []
        it.on_leave = lambda: left.append(list(it.lines))
        it.program = mock.Mock(poll=lambda: 0)
        with mock.patch.object(window.graphics, "memory", lambda: (10.61, 15.99)):
            it.watch()
        self.assertEqual((left, it.lines), ([[]], ["/quit"]))  # first it stops, and then it leaves
        self.assertEqual(it.story.states["memory"], {"now": "memory", "used": 10.6, "all": 16.0})

    def test_the_preview_comes_into_the_window(self):
        it, there = self.it, Path(self.enterContext(tempfile.TemporaryDirectory())) / "opens.txt"
        shown = lambda: it.story.states.get("preview")
        with mock.patch.dict(os.environ, {"AURORA_OPENS": str(there)}), mock.patch.object(window.graphics, "memory", lambda: None):
            there.write_text("https://evil.example/", "utf-8")
            threading.Thread(target=it.watch, daemon=True).start()
            time.sleep(0.7)
            self.assertIsNone(shown())
            there.write_text("http://127.0.0.1:5000/secret/", "utf-8")
            until = time.monotonic() + 60  # the watch looks twice a second, but not on a computer that is busy
            while not shown() and time.monotonic() < until:
                time.sleep(0.05)
            it.closed = True
        self.assertEqual(shown(), {"now": "preview", "address": "http://127.0.0.1:5000/secret/"})

    def test_it_comes_back_at_the_same_port(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with mock.patch.object(window, "OWN", folder), mock.patch.dict(os.environ), mock.patch.object(window.settings, "of", lambda name: "address"):
            first = window.begun(folder / "port.txt")
            port = first.server.server_address[1]
            second = window.begun(folder / "port.txt")  # while the first is still open
            first.server.server_close()
            second.server.server_close()
            self.assertNotEqual(second.server.server_address[1], port)
            third = window.begun(folder / "port.txt")
            third.server.server_close()
            self.assertEqual(third.server.server_address[1], second.server.server_address[1])
            self.assertNotEqual(third.server.word, second.server.word)
            self.assertEqual((os.environ["PREVIEW_FRAME"], os.environ["AURORA_PREVIEW"]), (third.server.home, "browser"))
            self.assertTrue(os.environ["AURORA_OPENS"].startswith(str(folder)))

    def choosing(self, *said, missing=()):
        """runs() with a pretend model. said: what the user answers, one after the other. missing: models that have to be downloaded first -> what happened"""
        it, did, there = self.it, [], set()
        said = list(said)

        @contextlib.contextmanager
        def ready(name=None, host=None):
            name = name or "qwen3.5:9b"
            if name in missing and name not in there:
                raise agent.NotThere(f"The model {name} isn't installed.")
            yield SimpleNamespace(name=name)

        async def talk(model, screen):
            did.append(("talk", model.name))
            if not said:
                return None
            return said.pop(0)
        real = it.asks
        self.enterContext(mock.patch.object(it, "asks", lambda *given: (real(*given), it.hears(said.pop(0)))))
        self.enterContext(mock.patch.object(agent, "ready", ready))
        self.enterContext(mock.patch.object(agent, "talk", talk))
        self.enterContext(mock.patch.object(agent, "graphics_memory", lambda: 16.0))
        self.enterContext(mock.patch.object(window.engine, "cards", lambda: [("A card", 16.0)]))
        self.enterContext(mock.patch.object(window.engine, "to_download", lambda: 1.8))
        self.enterContext(mock.patch.object(agent, "install", lambda name: (did.append(("gets", name)), window.engine.bar(name, 3.3e9, 6.6e9), there.add(name))))
        window.runs(it)
        return did

    def test_the_first_start_asks_once_and_downloads(self):
        self.assertEqual(self.choosing("qwen3.5:4b", missing=("qwen3.5:9b", "qwen3.5:4b")), [("gets", "qwen3.5:4b"), ("talk", "qwen3.5:4b")])
        asked = next(one for one in self.story() if one["is"] == "asks")
        self.assertEqual((asked["text"], asked["choices"][0], asked["choices"][-1]), ("A card with 16 GB: qwen3.5:9b suits you.", ["qwen3.5:9b", "qwen3.5:9b"], ["no", "None of them"]))
        self.assertIn("- **qwen3.5:9b** is the middle one, for graphics cards with 12 GB or more: the usual choice. 6.6 GB to download", [one.get("text") for one in self.story()])
        self.assertIn("Ollama, the program that runs it, comes along once: 1.8 GB.", [one.get("text") for one in self.story()])
        self.assertIsNone(window.engine.told)

    def test_no_model_is_an_answer_too(self):
        self.assertEqual(self.choosing("no", missing=("qwen3.5:9b",)), [])
        self.it.lines = ["/fast", "/new", "qwen3.5:4b"]  # buttons of the page that do nothing yet
        self.assertEqual(self.it.wait(), "qwen3.5:4b")

    def test_a_download_can_be_stopped(self):
        self.it.loads = lambda *_, real=self.it.loads: (self.it.on_escape(), real(*_))
        self.assertEqual(self.choosing("qwen3.5:9b", "no", missing=("qwen3.5:9b",)), [("gets", "qwen3.5:9b")])
        self.assertIn("Stopped. What is there already is kept", str(self.story()))
        self.assertEqual(sum(one["is"] == "asks" for one in self.story()), 2)  # and it asks again

    def test_another_model_is_chosen_in_the_window(self):
        self.assertEqual(self.choosing("/model", "llama4:8b"), [("talk", "qwen3.5:9b"), ("gets", "llama4:8b"), ("talk", "llama4:8b")])
        asked = next(one for one in self.story() if one["is"] == "asks")
        self.assertIn(["qwen3.5:9b", "qwen3.5:9b (now)"], asked["choices"])

    def test_who_stays_with_their_model_goes_on(self):
        self.assertEqual(self.choosing("/model", "qwen3.5:9b"), [("talk", "qwen3.5:9b")] * 2)

    def test_how_far_a_download_is(self):
        page = self.it.story.page()
        self.it.loads("qwen3.5:9b", 3.3e9, 6.6e9)
        self.it.loads("qwen3.5:9b", 0, 0, "verifying")
        told = [one for one in (page.get_nowait() for _ in range(page.qsize())) if one.get("now") == "doing"]
        self.assertEqual([(one["text"], one["share"]) for one in told], [("Downloads qwen3.5:9b: 3.3 of 6.6 GB", 0.5), ("qwen3.5:9b: verifying", 0)])
        self.assertEqual(told[0]["since"], told[1]["since"])

    def test_how_far_a_long_step_is(self):
        page, it = self.it.story.page(), self.it
        it.step("Makes preview 7")
        it.status("Makes preview 7")
        it.far("two guards at the gate", 3, 12)
        it.far("Levels of the king")
        it.did(True, "It is made.")
        it.status()
        told = [{key: value for key, value in one.items() if key != "now"} for one in (page.get_nowait() for _ in range(page.qsize())) if one.get("now") == "far"]
        self.assertEqual(told, [{"text": "two guards at the gate", "done": 3, "total": 12}, {"text": "Levels of the king", "done": 0, "total": 0}, {"text": "", "done": 0, "total": 0}])

    def electron(self):
        """A folder to get Electron into, and a made-up archive with a program that is none -> (the folder, the started programs)"""
        home, packed = Path(self.enterContext(tempfile.TemporaryDirectory())) / "electron", io.BytesIO()
        with zipfile.ZipFile(packed, "w") as archive:
            archive.writestr("electron.exe", "no program")

        class Site(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(packed.getvalue())
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        started = []
        for what in (mock.patch.object(window, "ELECTRON", home), mock.patch.object(window, "SITE", f"http://127.0.0.1:{site.server_port}/"), mock.patch.object(window.sys, "platform", "win32"),
                     mock.patch.object(window, "ARCHIVE", {"e.zip": (len(packed.getvalue()), hashlib.sha256(packed.getvalue()).hexdigest())}), mock.patch.dict(os.environ, {"AURORA_WINDOW": "", "ELECTRON_RUN_AS_NODE": "1"}),
                     mock.patch.object(window, "tied", lambda program: None), mock.patch.object(window.subprocess, "Popen", lambda call, **how: started.append((call, how)) or mock.Mock(poll=lambda: None))):
            self.enterContext(what)
        return home, started

    def test_a_click_makes_it_a_program_of_its_own(self):
        home, started = self.electron()
        before = self.it.program = mock.Mock(poll=lambda: None)
        page = self.it.story.page()
        self.assertEqual(self.says("program"), 200)
        for _ in range(3000):  # a minute: beside other work four seconds were not enough
            if before.terminate.called:
                break
            time.sleep(0.02)
        before.terminate.assert_called_once()  # the window that it was in
        [(call, how)] = started
        self.assertEqual(call, [home / "program" / "electron.exe", HERE / "shell"])
        self.assertEqual(how["env"]["AURORA_PAGE"], self.it.url)
        self.assertNotIn("ELECTRON_RUN_AS_NODE", how["env"])  # else it would be no window at all
        self.assertNotIn(self.it.server.word, " ".join(map(str, call)))  # what a program is started with, others can read
        told = [one for one in (page.get_nowait() for _ in range(page.qsize())) if one.get("now") == "program"]
        self.assertEqual([one.get("text") for one in told], [None, "Gets Electron: 100%", "Unpacks Electron", None])
        self.assertEqual((window.offered(), sorted(path.name for path in home.iterdir())), ("", ["program"]))

    def test_without_electron_it_stays_as_it_is(self):
        home, started = self.electron()
        with mock.patch.object(window, "ARCHIVE", {"e.zip": (9, "0" * 64)}):
            self.it.becomes()
        self.assertIn("damaged", self.it.story.states["program"]["trouble"])
        self.assertEqual((self.it.story.states["program"]["offer"], started), ("159 MB, once", []))
        self.it.halted.set()
        with self.assertRaises(window.Halted):
            self.it.becomes(self.it.halted)
        self.assertEqual((self.it.story.states["program"], self.it.fetching.locked()), ({"now": "program", "offer": "159 MB, once"}, False))
        with mock.patch.dict(os.environ, {"AURORA_WINDOW": "browser"}):
            self.assertEqual(window.offered(), "")

    @unittest.skipUnless("--electron" in sys.argv, "test_window.py --electron PATH tries the frame itself. It is not shown for that")
    def test_the_frame_shows_this_computer_only(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        around = {name: value for name, value in os.environ.items() if not name.upper().startswith(("ELECTRON_", "NODE_"))}
        self.it.asks("A question?")
        program, *picture = sys.argv[sys.argv.index("--electron") + 1:]
        subprocess.run([os.path.abspath(program), HERE / "test_shell.cjs", folder / "answer.json", *picture], timeout=60, check=False,
                       env={**around, "AURORA_PAGE": self.it.url, "AURORA_KEEPS": str(folder / "keeps")}, stdin=subprocess.DEVNULL)
        found = json.loads((folder / "answer.json").read_text("utf-8"))
        self.assertNotIn("fault", found)
        self.assertEqual({name: found[name] for name in ("address", "visible", "inside", "opened", "asks", "hears", "stays", "windows", "internet")},
                         {"address": True, "visible": False, "inside": "undefined,undefined,undefined,undefined", "opened": "null", "asks": "denied", "hears": ["heard", "NotAllowedError", "NotAllowedError"], "stays": True, "windows": 1, "internet": "ERR_BLOCKED_BY_CLIENT"})
        self.assertFalse([frame for frame in found["frames"] if "localhost" in frame], found["frames"])
        self.assertIn("page/icon.svg", found["frames"])  # and what is of this computer is shown: the preview is such a frame
        right, wide, over = found["bar"]
        self.assertTrue(over and wide - right > 100, found["bar"])  # there the buttons of the window stand
        self.assertIn(["flashFrame", True], found["calls"])  # a question waits
        self.assertEqual(json.loads((folder / "keeps" / "place.json").read_text("utf-8"))["large"], False)

    def test_its_microphone_is_that_of_the_preview_page(self):
        """The same files, and what is said goes to the same place. The words come back into the box, and the agent hears nothing before they are sent"""
        word = self.it.server.word
        for name in ("speak.js", "speak.css"):
            code, _, text = self.ask(f"/{word}/page/{name}")
            self.assertEqual((code, text), (200, (HERE.parent / "previewer" / "page" / name).read_bytes()))
        there = Path(self.enterContext(tempfile.TemporaryDirectory())) / "answers.json"
        with mock.patch.dict(os.environ, AURORA_HEX=pretend_hex.command(there, says="A tavern by the river."), AURORA_VOICE_INPUT="ask"), mock.patch.object(dictation, "chosen", lambda choice: {"choice": choice}):
            speak = lambda way="", data=None, **headers: json.loads(self.ask(f"/{word}/speak{way}", data, **headers)[2])
            self.assertEqual({key: speak()[key] for key in ("here", "choice")}, {"here": True, "choice": "ask"})
            self.assertEqual(speak(data=b"\x1aE\xdf\xa3 a recording", Content_Type="audio/webm;codecs=opus"), {"text": "A tavern by the river."})
            self.assertEqual(speak("/off", b""), {"choice": "off"})
            self.assertEqual(self.ask(f"/{word}/speak", b"x", Origin="http://evil.example")[0], 403)
        self.assertEqual((self.it.lines, self.story()), ([], []))

    def test_somebody_speaks_instead_of_typing(self):
        """In a real browser with a microphone that is made up, see aurora_mcp/page_speak.mjs, while the agent works: Esc forgets what was said, and stops nobody"""
        program = browser.on_windows()
        if not NODE or not program or subprocess.run([NODE, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.assertFalse(os.environ.get("AURORA_NEEDS_BROWSER"), "needs Node.js 22 and a browser")
            self.skipTest("needs Node.js 22 and a browser")
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="speaks_", ignore_cleanup_errors=True))).resolve()
        hexed, stopped, heard, over = dictation.EAR.it, [], [], threading.Event()
        for where, name, what in ((settings, "FILE", folder / "settings.txt"), (hexed, "home", folder / "hex"), (hexed, "unfit", lambda: ""), (dictation, "begins", lambda: dictation.keeps(words="Hex is being fetched: 10 of 35 MB") or ""),
                                  (hexed, "uninstaller", lambda: ["unins000.exe"]), (hexed, "gathers", lambda: "742 MB"), (dictation, "leaves", lambda word: dictation.keeps(words=f"The uninstaller of Hex is open: {word}", leaves=True)),
                                  (hexed, "program", lambda: pretend_hex.words(folder / "answers.json") if (folder / "answers.json").is_file() else None), (self.it, "on_escape", lambda: stopped.append(1))):
            self.enterContext(mock.patch.object(where, name, what))
        self.enterContext(mock.patch.dict(os.environ, AURORA_HEX="made up", AURORA_VOICE_INPUT=""))  # so it is started like any other program also where Linux is behind Wine

        def listens():  # what the agent does while it works
            while not over.wait(0.05):
                for line in self.it.said():
                    heard.append(line)
                    asyncio.run(agent.about_speaking(self.it, line))
        self.it.hello("qwen3.5:9b")
        self.it.hears("a small inn by the river with four tables")
        self.it.said()
        self.it.step("Makes the common room of the inn")
        self.it.status("Makes the common room of the inn")
        self.it.note("Is that a fault of the tools? /mend lets me look for it. The report lies in C:/tmp/report, 3/4 done.")
        there = threading.Thread(target=listens, daemon=True)
        there.start()
        got = subprocess.run([NODE, HERE.parent / "aurora_mcp" / "page_speak.mjs", program, folder, os.environ.get("AURORA_CARD_PICTURES", ""), self.it.url, "window", folder], capture_output=True, text=True, encoding="utf-8",
                             env=os.environ | {"AURORA_MADE_UP_MICROPHONE": "1"}, creationflags=browser.NO_WINDOW, timeout=900 if os.environ.get("CI") else 300)
        over.set()
        there.join()
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        saw = json.loads(got.stdout)
        self.assertEqual(saw.pop("command"), [["/mend"], "/mend ", "words"])  # a path is no command
        pretend_hex.holds(self, saw)
        self.assertIn("Write /speak on to have it back.", saw["no"]["notice"])
        self.assertEqual((heard, stopped, settings.of("voice input")), (["/speak on"], [], "on"))  # nothing that was said was sent

    @unittest.skipUnless(NODE, "Node.js is not here")
    def test_its_frame_gives_the_microphone_to_pages_of_this_computer_and_nothing_else(self):
        """Without Electron: a few lines stand for it, and are asked what they were told to answer"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "electron").mkdir()
        (folder / "electron" / "index.js").write_text("""
            const told = {}, nothing = () => {}, all = new Proxy({ webRequest: { onBeforeRequest: nothing }, on: nothing }, { get: (its, name) => its[name] ?? ((what) => { told[name] = what; }) });
            class BrowserWindow { constructor() { this.webContents = { on: nothing }; } once() {} on() {} loadURL() { const { setPermissionRequestHandler: asks, setPermissionCheckHandler: checks } = told, here = 'http://127.0.0.1:8123/', out = [];
              for (const [what, from, kinds] of [['media', here, ['audio']], ['media', here, ['video']], ['media', here, ['audio', 'video']], ['media', here, []], ['media', 'https://evil.example/', ['audio']],
                ['media', 'http://127.0.0.1.evil.example/', ['audio']], ['geolocation', here, []], ['notifications', here, undefined]]) {
                asks(null, what, (yes) => out.push([yes, checks(null, what, from, { mediaType: (kinds ?? [])[0] })]), { requestingUrl: from, mediaTypes: kinds }); }
              console.log(JSON.stringify(out)); } }
            module.exports = { BrowserWindow, app: { setPath: nothing, setAppUserModelId: nothing, enableSandbox: nothing, on: nothing, quit: nothing, whenReady: async () => {} }, Menu: { setApplicationMenu: nothing },
              session: { defaultSession: all }, screen: { getPrimaryDisplay: () => ({ workAreaSize: { width: 1, height: 1 } }) } };""", "utf-8")
        got = subprocess.run([NODE, HERE / "shell" / "main.cjs"], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                             env=os.environ | {"NODE_PATH": str(folder), "AURORA_PAGE": "http://127.0.0.1:8123/word/", "AURORA_KEEPS": str(folder)})
        self.assertEqual(json.loads(got.stdout or "null"), [[True, True], [False, False], [False, True], [False, False], [False, False], [False, False], [False, False], [False, False]], got.stderr[-900:])

    def test_each_screen_can_do_what_the_agent_asks_of_it(self):
        """The agent speaks to whatever screen it has: a method that one of them lacks would only be missed when somebody comes to it"""
        used = {node.attr for node in ast.walk(ast.parse((HERE.parent / "local_agent" / "agent.py").read_text("utf-8"))) if isinstance(node, ast.Attribute)
                and (isinstance(node.value, ast.Name) and node.value.id == "screen" or isinstance(node.value, ast.Attribute) and node.value.attr == "screen")}
        self.assertGreater(len(used), 15)
        for screen in (self.it, Terminal(keys=lambda: None, out=mock.Mock())):
            self.assertEqual([name for name in sorted(used) if not hasattr(screen, name)], [], type(screen).__name__)
        self.assertEqual([name for name in vars(Screen) if not name.startswith("_") and not hasattr(window.Window, name)], [])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "Tests.test_the_frame_shows_this_computer_only"] if "--electron" in sys.argv else None)
