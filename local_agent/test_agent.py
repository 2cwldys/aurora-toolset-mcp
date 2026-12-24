"""Tests the local agent with a pretend model and a pretend toolset."""
import asyncio
import hashlib
import io
import json
import re
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent
import engine
from talks import MOST, Talks
from terminal import Terminal, safe, wrapped


def use(name, **args):
    return {"message": {"tool_calls": [{"function": {"name": name, "arguments": args}}]}}


def words(text):
    return {"message": {"content": text}}


class Ollama:
    """Answers each question with the next of the given replies, each a list of pieces."""
    def __init__(self, replies):
        outer = self
        self.asked, self.replies = [], list(replies)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass

            def do_GET(self): self.send({"models": [{"name": "m:1"}]})

            def do_POST(self):
                asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/api/show":
                    return self.send({"capabilities": ["tools", "vision"]})
                outer.asked.append(asked)
                reply = outer.replies.pop(0) if outer.replies else [words("Done.")]
                if isinstance(reply, str):
                    self.send_response(500)
                    self.end_headers()
                    return self.wfile.write(json.dumps({"error": reply}).encode())
                self.send_response(200)
                self.end_headers()
                try:
                    for piece in reply:
                        if isinstance(piece, float):
                            time.sleep(piece)
                            continue
                        self.wfile.write(json.dumps(piece).encode() + b"\n")
                        self.wfile.flush()
                except OSError:
                    pass  # it hung up, as it should when stopped

            def send(self, data):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.host = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Toolset:
    def __init__(self, during=None):
        self.did, self.during = [], during

    async def call_tool(self, name, args):
        self.did.append((name, args))
        if self.during:
            await self.during(name)
        return SimpleNamespace(is_error=name == "bad", content=[SimpleNamespace(type="text", text=f"{name} done"),
                                                                 SimpleNamespace(type="image", data="cGlj")])


TOOLS = [SimpleNamespace(name=n, description=n, input_schema={"type": "object", "properties": {"use_real_mouse": {}, "a": {}}})
         for n in ("look", "bad", "open_module", "close_toolset", "resume", "update_original", "show_in_game")]


class Tests(unittest.TestCase):
    def make(self, replies, during=None):
        self.ollama = Ollama(replies)
        self.addCleanup(self.ollama.close)
        model = agent.Model("m:1", self.ollama.host)
        model.check()
        self.out, self.tools = io.StringIO(), Toolset(during)
        self.screen = Terminal(out=self.out)
        self.screen.real = False
        self.folder = Path(tempfile.mkdtemp())
        return agent.Agent(model, self.tools, TOOLS, self.screen, Talks(self.folder))

    def test_uses_tools_then_answers(self):
        it = self.make([[words("I look "), words("first.\nThen more."), use("look", use_real_mouse=True, a=1)], [use("look", a=1)], [words("Finished.")]])
        asyncio.run(it.work("build"))
        self.assertEqual(self.tools.did, [("look", {"a": 1})])  # the real mouse is refused
        self.assertIn("I look first.", self.out.getvalue())
        self.assertIn("Finished.", self.out.getvalue())
        offered = self.ollama.asked[0]["tools"]
        self.assertNotIn("resume", [t["function"]["name"] for t in offered])
        self.assertNotIn("use_real_mouse", json.dumps(offered))
        self.assertEqual(self.ollama.asked[-1]["messages"][-1]["images"], ["cGlj"])
        saved = Talks(self.folder).last()
        self.assertEqual(saved[0], "build")
        self.assertNotIn("cGlj", json.dumps(saved[2]))

    def test_a_small_model_gets_the_short_preview(self):
        shape = {"type": "object", "properties": {name: {"type": "string"} for name in ("what", "tool", "values", "wait")}}
        got = agent.for_model(SimpleNamespace(name="preview", description="Look.\nwhat: the sentence.\ntool with values: much more.\nwait: seconds.", input_schema=shape))["function"]
        self.assertEqual((got["description"], list(got["parameters"]["properties"])), ("Look.\nwhat: the sentence.", ["what"]))
        self.assertEqual(len(shape["properties"]), 4)  # everybody else still has it all
        self.assertEqual([agent.in_words(*step) for step in (("preview", {"what": "a black box"}), ("make_it", {"number": 3}))], ["Shows a black box in the browser", "Makes what the preview showed"])

    def test_fast_mode_is_heard_in_plain_words(self):
        for wish, fast in (("Quickly put a well in the village", True), ("use fast mode and build three houses", True), ("full autopilot please", True),
                           ("don't use fast mode", False), ("fast mode off", False), ("build a fast food tavern", False), ("put a quick sand pit there", False)):
            it = self.make([[use("look")], [words("Done.")]])
            asyncio.run(it.work(wish))
            did = [args["on"] for name, args in self.tools.did if name == "fast_mode"]
            self.assertEqual(did, [True, False] if fast else [], wish)  # and normal again after the request
            self.assertEqual("Fast mode for this request" in self.ollama.asked[0]["messages"][-1]["content"], fast)
        it = self.make([[words("Done.")], [words("Done.")]])
        it.fast_next = True  # /fast
        asyncio.run(it.work("a well"))
        asyncio.run(it.work("a tree"))
        self.assertEqual([args["on"] for name, args in self.tools.did if name == "fast_mode"], [True, False])

    def test_model_is_loaded_once_and_stays(self):
        it = self.make([[words("H")], [words("H")], [words("Ok.")], [words("Ok.")]])
        it.model.can_think, it.model.stay = True, -1
        it.model.warm(it.messages, it.tools)
        asyncio.run(it.work("a pond"))
        it.model.think = True
        asyncio.run(it.work("a house"))
        picture, first, second, third = self.ollama.asked
        self.assertTrue(picture["messages"][-1]["images"][0])  # the first picture takes long, so it comes before the user does
        self.assertEqual(first["options"]["num_predict"], 1)
        for part in ("tools", "model", "keep_alive"):  # the same beginning, or it would be read again
            self.assertEqual(first[part], second[part])
        self.assertEqual(first["messages"][0], second["messages"][0])
        self.assertEqual(first["options"]["num_ctx"], second["options"]["num_ctx"])
        self.assertEqual((second["think"], third["think"], second["keep_alive"]), (False, True, -1))
        self.assertEqual(len(it.messages), 5)  # the greeting isn't part of the talk

    def test_user_talks_while_it_works(self):
        async def during(name):
            self.screen._enter("make it larger")
        it = self.make([[use("look")], [words("Ok.")]], during)
        asyncio.run(it.work("a pond"))
        self.assertIn("make it larger", [m["content"] for m in self.ollama.asked[1]["messages"]])

    def test_panic_stops_a_tool_and_a_thought(self):
        async def slow(name):
            it.stop.set()
            await asyncio.sleep(5)
        it = self.make([[use("look")]], slow)
        began = time.time()
        asyncio.run(it.work("a pond"))
        self.assertLess(time.time() - began, 2)
        self.assertIn("Stopped", self.out.getvalue())
        roles = [m["role"] for m in it.messages]
        self.assertEqual(roles[-3:], ["assistant", "tool", "user"])  # the stopped call has its answer
        # Saying something new goes on, and tells the toolset so.
        self.tools.during = None
        asyncio.run(it.work("go on"))
        self.assertIn(("resume", {}), self.tools.did)

        it = self.make([[words("a"), 3.0, words("b")]])
        threading.Timer(0.3, it.stop.set).start()
        began = time.time()

        async def go():
            await it.work("think")
            return time.time() - began
        self.assertLess(asyncio.run(go()), 5)
        self.assertIn("Stopped", self.out.getvalue())

    def answers(self, line):
        """The user types this as soon as they are asked."""
        ask = self.screen.answer
        self.screen.answer = lambda text: (ask(text), "(yes / no)" in text and self.screen._enter(line))

    def test_new_words_come_before_the_rest_of_the_plan(self):
        async def during(name):
            if len(self.tools.did) == 1:
                self.screen._enter("a well too")
                self.screen._enter("and a barn")
        it = self.make([[use("look", a=1), use("look", a=2), use("look", a=3)], [use("look", a=4)], [words("Built.")], [words("All done.")]], during)
        asyncio.run(it.work("a pond"))
        self.assertEqual([a["a"] for _, a in self.tools.did], [1, 4])
        told = [m["content"] for m in self.ollama.asked[1]["messages"]]
        self.assertEqual(told[-3:-1] if told[-1].startswith("(The") else told[-2:], ["a well too", 'and a barn\n(Still not done from before: look {"a": 2} | look {"a": 3}. Do that first, unless my words change it.)'])  # both in one go
        self.assertEqual(sum(t.startswith("NOT DONE YET") for t in told), 2)
        check = self.ollama.asked[3]["messages"][-1]["content"]
        self.assertIn("1. a pond | 2. a well too | 3. and a barn", check)
        self.assertIn('NEVER RAN: look {"a": 2} | look {"a": 3}', check)  # the program knows, whatever the model believes
        self.assertEqual(len(self.ollama.asked), 4)

    def test_only_the_user_opens_other_folders(self):
        it = self.make([])
        asked = SimpleNamespace(message="May it open D:/models?", requested_schema={"properties": {"answer": {"enum": ["Only now", "Always this folder", "No"]}}})
        for typed, action, answer in (("1", "accept", "Only now"), ("2", "accept", "Always this folder"), ("always", "accept", "Always this folder"), ("yes", "accept", "Only now"),
                                      ("no", "accept", "No"), ("what?", "decline", None), ("", "decline", None)):
            self.screen.real, self.screen.lines = True, [typed]
            said = asyncio.run(it.permit(None, asked))
            self.assertEqual((said.action, (said.content or {}).get("answer")), (action, answer), typed)
        self.assertIn("May it open D:/models?", self.out.getvalue())
        self.screen.real, self.screen.lines = False, ["1"]  # wishes from a file are no answer
        self.assertEqual(asyncio.run(it.permit(None, asked)).action, "cancel")
        self.assertEqual(self.screen.lines, ["1"])

    def test_the_end_of_a_file_with_wishes_stops_nothing(self):
        it = self.make([[use("look", a=1)], [words("Built.")], [words("All done.")]])
        self.screen.lines = ["/quit"]  # comes at once, when the wishes come from a file or another program
        asyncio.run(it.work("a pond"))
        self.assertEqual(self.tools.did, [("look", {"a": 1})])
        self.assertEqual(self.screen.lines, ["/quit"])  # after the work it leaves

    def test_a_garbled_call_is_tried_again(self):
        bad = 'invalid arguments in call to tool "look": invalid character'
        it = self.make([bad, [use("look", a=1)], [words("Ok.")]])
        asyncio.run(it.work("a pond"))
        self.assertEqual(self.tools.did, [("look", {"a": 1})])
        self.assertIn("could not be read", self.ollama.asked[1]["messages"][-1]["content"])
        for replies in ([bad] * 5, ["out of memory"]):  # but not for ever, and nothing else is hidden
            it = self.make(replies)
            with self.assertRaises(agent.Problem):
                asyncio.run(it.work("a pond"))

    def test_slow_model_waits_while_the_user_types(self):
        for slow, waits in ((0, True), (99, False)):
            it = self.make([[use("look", a=1)], [words("Ok.")], [words("Ok.")]])
            self.addCleanup(setattr, agent, "SLOW", agent.SLOW)
            agent.SLOW = slow
            self.screen.typed, self.screen.last_key = "wait, not th", time.time()

            async def go():
                job = asyncio.ensure_future(it.work("x"))
                await asyncio.sleep(0.6)
                before = len(self.tools.did)
                self.screen.typed = ""
                self.screen._enter("wait, not that")
                await job
                return before
            self.assertEqual(asyncio.run(go()), 0 if waits else 1)
        self.screen.typed, self.screen.last_key = "half a line", time.time() - 60
        self.assertFalse(self.screen.typing())  # they went away: go on

    def test_closing_is_asked_and_repeating_ends(self):
        it = self.make([[use("close_toolset")], [words("Ok.")]])
        self.answers("no")
        asyncio.run(it.work("x"))
        self.assertEqual(self.tools.did, [])
        it = self.make([[use("look")]] * 9)
        asyncio.run(it.work("x"))
        self.assertEqual(len(self.tools.did), 4)
        self.assertIn("repeating", self.out.getvalue())

    def test_the_users_game_changes_only_after_a_yes(self):
        for how, answer, did in (("now", "no", 0), ("now", "yes", 1), ("every module", "no", 0), ("off", None, 1), ("", None, 1)):
            it = self.make([[use("show_in_game", how=how)], [words("Ok.")]])
            if answer:
                self.answers(answer)
            asyncio.run(it.work("x"))
            self.assertEqual((how, len(self.tools.did)), (how, did))
            self.assertEqual("May I let your game" in self.out.getvalue(), bool(answer), how)

    def test_own_module_is_replaced_only_after_the_users_yes(self):
        go = {"module": "m", "user_said": "yes"}
        for answer, did in (("no", []), ("yes", [go])):
            it = self.make([[use("update_original", **go)], [words("Ok.")]])
            self.answers(answer)
            asyncio.run(it.work("x"))
            self.assertEqual([args for _, args in self.tools.did], did)
            self.assertIn("Did you test", self.out.getvalue())
        it = self.make([[use("update_original", module="m")], [words("Ok.")]])  # only fetches the question
        asyncio.run(it.work("x"))
        self.assertEqual(len(self.tools.did), 1)

    def test_long_talk_becomes_a_summary(self):
        it = self.make([[words("The user wants a pond in area1.")], [words("Going on.")]])
        it.model.room = 6000
        it.new([m for n in range(10) for m in ({"role": "user", "content": f"wish {n} " + "x" * 600},
                                               {"role": "assistant", "content": f"answer {n}"})])
        asyncio.run(it.work("and now?"))
        sent = [m["content"] for m in self.ollama.asked[1]["messages"]]
        self.assertIn("pond in area1", sent[1])
        self.assertEqual(sent[-1], "and now?")
        self.assertLess(sum(map(len, sent)), 7000)
        # Even without a summary what is sent always fits.
        big = [{"role": "system", "content": "s"}, *({"role": "user" if n % 2 else "tool", "content": "y" * 900} for n in range(40))]
        self.assertLess(sum(map(agent.size, agent.trimmed(big, 6000)[1:])), 7000)

    def test_talks_clean_up_after_themselves(self):
        folder = Path(tempfile.mkdtemp())
        (folder / "mine.txt").write_text("not ours")
        for n in range(MOST + 5):
            talks = Talks(folder)
            talks.save([{"role": "user", "content": f"talk {n}"}])
        Talks(folder)
        self.assertEqual(len(list(folder.glob("*.json"))), MOST)
        talks.tidy(now=time.time() + 40 * 86400)
        self.assertEqual([p.name for p in folder.iterdir()], ["mine.txt"])
        (folder / "x.json").write_text("{broken")
        self.assertIsNone(Talks(folder).last())

    def test_missing_ollama_and_model_are_explained(self):
        with self.assertRaisesRegex(agent.Problem, "install_agent"):
            agent.Model("m:1", "http://127.0.0.1:9").check()
        self.make([])
        with self.assertRaisesRegex(agent.Problem, "isn't installed"):
            agent.Model("other", self.ollama.host).check()

    def test_ollama_goes_into_its_own_folder(self):
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, "w") as archive:
            archive.writestr("ollama.exe", "program" * 9999)
        data, asked = packed.getvalue() + b"", []

        class Site(BaseHTTPRequestHandler):
            def log_message(self, *args): pass

            def do_GET(self):
                asked.append(self.headers.get("Range"))
                start = int(asked[-1].split("=")[1][:-1]) if asked[-1] else 0
                self.send_response(206 if start else 200)
                self.send_header("Content-Length", str(len(data) - start))
                self.end_headers()
                self.wfile.write(data[start:len(data) // 2 if not start else None])  # the first time it breaks off halfway
        site = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        home = Path(tempfile.mkdtemp()) / "ollama"
        files = {"o.zip": (len(data), hashlib.sha256(data).hexdigest())}
        address = f"http://127.0.0.1:{site.server_port}/"
        with mock.patch.object(engine, "HOME", home), mock.patch.object(engine, "wanted", lambda: files), \
                mock.patch.object(engine.download, "__defaults__", (address,)), mock.patch.object(engine.sys, "platform", "win32"), \
                mock.patch("sys.stdout", io.StringIO()):
            engine.install()
            self.assertEqual(asked, [None, f"bytes={len(data) // 2}-"])
            self.assertTrue(engine.installed())
            self.assertEqual(sorted(p.name for p in home.iterdir()), ["program"])  # no archive is left behind
            self.assertEqual(engine.to_download(), 0)
            where = engine.environment(5)
            self.assertTrue(all(where[k].startswith(str(home)) for k in ("OLLAMA_MODELS", "USERPROFILE")))
            self.assertTrue(where["OLLAMA_HOST"].startswith("127.0.0.1:"))
            engine.remove()
            self.assertFalse(home.exists())
            files["o.zip"] = (len(data), "0" * 64)
            with self.assertRaisesRegex(engine.Problem, "damaged"):
                engine.install()
            self.assertFalse(engine.installed() or (home / "download" / "o.zip").exists())
            with self.assertRaisesRegex(engine.Problem, "is free"):
                engine.room(10 ** 6)

    def test_sizes(self):
        names = [agent.SIZES[agent.advised(gb)][1] for gb in (None, 7.9, 11.9, 15.9, 23.9)]
        self.assertEqual(names, ["qwen3.5:4b", "qwen3.5:4b", "qwen3.5:9b", "qwen3.5:9b", "qwen3.8:27b"])

    def test_typing_line(self):
        out = io.StringIO()
        screen = Terminal(keys=lambda: None, out=out)
        for key in ["h", "e", "y", "left", "left", "\x08", "H", "end", "!", "\r"]:
            screen.press(key)
        self.assertEqual(screen.said(), ["Hey!"])
        screen.press("up")
        self.assertEqual(screen.typed, "Hey!")
        stopped = []
        screen.on_escape = lambda: stopped.append(1)
        screen.press("\x1b")  # first clears the line
        screen.press("\x1b")
        self.assertEqual((screen.typed, stopped), ("", [1]))
        # Whatever is printed goes above the typing line, which is drawn again after it.
        for letter in "half":
            screen.press(letter)
        screen.status("Thinking")
        out.truncate(0)
        screen.answer("An answer")
        last = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", out.getvalue())
        self.assertLess(last.index("An answer"), last.index("Thinking"))
        self.assertTrue(last.rstrip("\r").endswith("half"))

    def test_text_cannot_steer_the_terminal(self):
        self.assertEqual(safe("a\x1b[2Jb\x07\x9bc\nd"), "abc\nd")
        self.assertTrue(all(len(line) <= 20 for line in wrapped("- word " * 20 + "x" * 50, 20)))


if __name__ == "__main__":
    unittest.main()
