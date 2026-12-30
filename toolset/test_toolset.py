"""Tests of the toolset of our own, from outside: who gets in, what goes on to the engine and what comes back, how it starts, and where Node.js comes from. The engine is a pretend one of a few lines, for
what the real one says is tested in aurora_mcp/test_panels.py. No window opens, and nothing comes from the internet."""
import contextlib
import hashlib
import http.client
import http.server
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tools")]
import extras  # it knows where the others lie
import outside
import pretend_hex
import start

NODE = shutil.which("node")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENGINE = '''
import json, os, sys
def say(**what): print(json.dumps({"jsonrpc": "2.0", **what}), flush=True)
def hears(): return json.loads(sys.stdin.readline() or "null")
heard = []
while one := hears():
    way, its = one.get("method"), one.get("params") or {}
    if way == "initialize": say(id=one["id"], result={"protocolVersion": its["protocolVersion"], "capabilities": {}, "serverInfo": {"name": "pretend", "version": "1"}})
    elif way == "resources/read" and (falls := os.path.join(os.path.dirname(os.path.abspath(__file__)), "falls")) and os.path.exists(falls):
        if not os.path.getsize(falls): os.remove(falls)  # only this once
        sys.exit(5)
    elif way == "resources/read": say(id=one["id"], result={"contents": [{"uri": its["uri"], "text": json.dumps({"read": its["uri"]})}]})
    elif way == "tools/call":
        name, answer = its["name"], None
        heard.append(name)
        if name == "open_module" and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bad")): sys.exit(4)
        if name == "fall": print("a table is missing", file=sys.stderr, flush=True); sys.exit(3)
        if name == "ask":
            say(id="q", method="elicitation/create", params={"message": "Shall it?", "requestedSchema": {"type": "object", "properties": {"word": {"type": "string", "enum": ["Yes", "Never"]}}}})
            answer = hears()["result"]
        meta = {name: value for name, value in its["_meta"].items() if name != "progressToken"}
        say(id=one["id"], result={"isError": name == "wrong", "content": [{"type": "text", "text": json.dumps({"tool": name, "given": its["arguments"], "meta": meta, "answer": answer, "heard": heard,
            "env": {name: os.environ.get(name) for name in ("AURORA_EDITOR", "AURORA_PREVIEW", "AURORA_HAND")}})}]})
'''


class Running(unittest.TestCase):
    """The toolset with a pretend engine and without a window, for the tests here and in test_home.py"""
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="toolset_", ignore_cleanup_errors=True))).resolve()
        (self.folder / "engine.py").write_text(ENGINE, "utf-8")

    @contextlib.contextmanager
    def running(self, **env):
        self.data = self.folder / "data"
        (self.data / "stage" / "scenes").mkdir(parents=True, exist_ok=True)
        (self.data / "stage" / "scenes" / "one.json").write_text('{"id": "one"}')
        (self.data / "secret.json").write_text("{}")
        self.process = subprocess.Popen([NODE, str(HERE / "main.mjs")], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, creationflags=NO_WINDOW, env=os.environ | {
            "TOOLSET_WINDOW": "address", "TOOLSET_DATA": str(self.data), "TOOLSET_ENGINE": json.dumps([sys.executable, "-X", "utf8", str(self.folder / "engine.py")]), **env})
        try:
            address = json.loads(self.process.stdout.readline())["ready"]
            self.port, self.word = int(address.split(":")[2].split("/")[0]), address.rstrip("/").rsplit("/", 1)[1]
            yield address
        finally:
            self.process.terminate()
            self.process.wait(60)
            self.process.stdout.close()

    def ask(self, path, body=None, **headers):
        """-> (the code, what comes back, its headers). The path as it is written, for a browser tidies up what is not nice"""
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)) as line:
            line.putrequest("GET" if body is None else "POST", path, skip_host="Host" in headers)
            for name, value in (({"Origin": f"http://127.0.0.1:{self.port}"} if body is not None else {}) | headers).items():
                line.putheader(name, value)
            if body is not None:
                line.putheader("Content-Length", str(len(body)))
            line.endheaders(body)
            got = line.getresponse()
            return got.status, got.read(), dict(got.getheaders())

    def call(self, tool, **more):
        said = json.loads(self.ask(f"/{self.word}/call", json.dumps({"tool": tool, **more}).encode())[1])
        return said if "trouble" in said else {**said, **json.loads(said["text"])}

    def news(self, until):
        """What the page hears, until something of this kind comes"""
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        self.addCleanup(line.close)
        line.request("GET", f"/{self.word}/news")
        got = line.getresponse()
        found = []

        def hears():
            with contextlib.suppress(OSError, ValueError, AttributeError):
                while not any(until in one for one in found):
                    if (row := got.readline()).startswith(b"data: "):
                        found.append(json.loads(row[6:]))
        thread = threading.Thread(target=hears, daemon=True)
        thread.start()
        return found, thread


@unittest.skipUnless(NODE, "Node.js is not here")
class Page(Running):
    def test_only_who_knows_the_address_gets_in(self):
        with self.running():
            code, page, headers = self.ask(f"/{self.word}/")
            self.assertGreater(len(self.word), 20)
            self.assertEqual((code, b"{nonce}" in page, headers["X-Frame-Options"], headers["Referrer-Policy"], headers["X-Content-Type-Options"]), (200, False, "SAMEORIGIN", "no-referrer", "nosniff"))
            self.assertRegex(headers["Content-Security-Policy"], r"^default-src 'none'; script-src 'self' 'nonce-.*frame-ancestors 'self'$")
            for path in ("page/desk.js", "view/world.js", "three/three.module.js", "scenes/one.json", "read/module", "read/settings/thing%3Ahall%2Fplaceable%2F0"):
                self.assertEqual(self.ask(f"/{self.word}/{path}")[0], 200, path)
            for path in ("/", "/wrong/", f"/{self.word}x/", "/page/desk.js", *(f"/{self.word}/{rest}" for rest in ("page/../main.mjs", "page/%2e%2e/main.mjs", "page/..%2fmain.mjs", "page/..%5cmain.mjs", "scenes/..%2f..%2fsecret.json",
                         "page/nothing.js", "other/x.js", "read/", "read/all", "read/module/x", "read/secret/x", "call", "answer"))):
                self.assertEqual(self.ask(path)[0], 404, path)
            self.assertEqual(self.ask(f"/{self.word}/", Host="evil.example")[0], 404)  # another page that points its name here
            for origin in ("http://evil.example", "null", ""):
                self.assertEqual(self.ask(f"/{self.word}/call", b'{"tool": "x"}', Origin=origin)[0], 403, origin)
            self.assertEqual(self.ask(f"/{self.word}/call", b"x" * (1 << 20) + b"x")[:1], (200,))
            self.assertIn("too large", json.loads(self.ask(f"/{self.word}/call", b"x" * ((1 << 20) + 1))[1])["trouble"])

    def test_files_for_a_hak_lie_in_a_folder_of_their_own_until_they_are_in_it(self):
        with self.running():
            put = lambda path, body=b"x", **headers: self.ask(f"/{self.word}/put/{path}", body, **headers)
            code, said, _ = put("abcdef1234/MyLamp.2DA", b"\x00\xff" * 700_000)  # larger than anything else that a page may send
            folder = Path(json.loads(said)["folder"])
            self.assertEqual((code, folder), (200, self.data / "brought" / "abcdef1234"))
            self.assertEqual({one.name: one.stat().st_size for one in folder.iterdir()}, {"mylamp.2da": 1_400_000})
            for path in ("abcdef1234/..%2f..%2fsecret.json", "abcdef1234/a_name_that_is_too_long.tga", "abcdef1234/x", "abcdef1234/", "..%2f..%2fdata/x.tga", "short/x.tga", "ABCDEF1234/x.tga", "abcdef1234/a%20b.tga", "abcdef1234/x.tga%00.exe"):
                self.assertIn("no name for a file of the game", json.loads(put(path)[1])["trouble"], path)
            self.assertEqual(put("abcdef1234/x.tga", Origin="http://evil.example")[0], 403)
            self.assertEqual([one.name for one in folder.iterdir()], ["mylamp.2da"])
            self.call("place")
            self.assertTrue(folder.exists())
            self.call("make_hak", given={"hak": "mine", "files": [str(folder)]})
            self.assertFalse((self.data / "brought").exists())

    def test_what_a_person_does_is_said_so_to_an_engine_of_its_own(self):
        with self.running():
            got = self.call("set_properties", given={"what": "hall > placeable/0"}, hand="Chest, Name: Old")
            self.assertEqual((got["tool"], got["given"], got["meta"], got["wrong"]), ("set_properties", {"what": "hall > placeable/0"}, {"hand": "Chest, Name: Old"}, False))
            self.assertEqual(got["env"], {"AURORA_EDITOR": "files", "AURORA_PREVIEW": "address", "AURORA_HAND": "1"})
            self.assertTrue(self.call("wrong")["wrong"])
            self.assertEqual(json.loads(self.ask(f"/{self.word}/read/settings/thing%3Ahall%2Fplaceable%2F0")[1]), {"read": "aurora://settings/thing%3Ahall%2Fplaceable%2F0"})

    def test_an_engine_that_fell_comes_back_with_the_same_module(self):
        with self.running():
            found, thread = self.news("ended")
            self.assertEqual(self.call("open_module", given={"module": "yard"})["heard"], ["open_module"])
            self.assertEqual(json.loads(self.ask(f"/{self.word}/read/modules")[1]), {"read": "aurora://modules", "last": "yard", "opened": "yard"})
            self.assertRegex(self.call("fall")["trouble"], r"^The engine has ended \(3\)\. a table is missing$")
            thread.join(30)
            self.assertIn("The engine has ended (3).", found[-1]["ended"])
            self.assertEqual(json.loads((self.data / "toolset.json").read_text("utf-8")), {"last": "yard"})
            self.assertEqual(self.call("place")["heard"], ["open_module", "place"])  # a new one, and it has the module before anything is done in it
            self.assertEqual(self.call("place")["heard"], ["open_module", "place", "place"])
            self.call("fall")
            self.assertEqual(json.loads(self.ask(f"/{self.word}/read/module")[1]), {"read": "aurora://module"})  # it is enough that the page looks: it does so by itself every few seconds
            self.assertEqual(self.call("place")["heard"], ["open_module", "place"])

    def test_who_only_wants_to_know_something_is_not_told_that_the_engine_fell(self):
        with self.running():
            look = lambda: json.loads(self.ask(f"/{self.word}/read/module")[1])
            self.call("open_module", given={"module": "yard"})
            (self.folder / "falls").touch()
            self.assertEqual(look(), {"read": "aurora://module"})
            self.assertEqual(self.call("place")["heard"], ["open_module", "place"])  # the next one has the module, too
            (self.folder / "falls").write_text("each time", "utf-8")
            self.assertIn("has ended (5)", look()["trouble"])  # it falls over just that question, so it isn't asked again and again

    def test_a_module_over_which_the_engine_falls_is_not_opened_again_and_again(self):
        with self.running():
            self.call("open_module", given={"module": "yard"})
            (self.folder / "bad").touch()
            self.call("fall")
            self.assertIn("has ended (4)", self.call("place")["trouble"])
            self.assertEqual(self.call("place")["heard"], ["place"])

    def test_a_question_goes_to_the_page_and_its_answer_back(self):
        with self.running():
            for answer, told in (("Never", {"action": "accept", "content": {"word": "Never"}}), (None, {"action": "cancel"})):
                found, _ = self.news("answered")
                said = []
                thread = threading.Thread(target=lambda said=said: said.append(self.call("ask")))
                thread.start()
                until = time.monotonic() + 60
                while not any("ask" in one for one in found) and time.monotonic() < until:
                    time.sleep(0.05)
                question = next(one["ask"] for one in found if "ask" in one)
                self.assertEqual((question["words"], question["answers"]), ("Shall it?", ["Yes", "Never"]))
                self.ask(f"/{self.word}/answer", json.dumps({"number": question["number"], "answer": answer}).encode())
                thread.join(60)
                self.assertEqual(said[0]["answer"], told)

    def test_one_can_speak_while_the_engine_is_at_work(self):
        """The engine does one thing after the other, and here it waits for an answer. What is said doesn't go through it"""
        voice = b"\x1aE\xdf\xa3 a recording"
        pretend_hex.command(self.folder / "answers.json", says="Und ein Brunnen davor, gr\u00fcn.")
        with self.running(**pretend_hex.servers(self.folder)):
            found, hears = self.news("ask")
            works = threading.Thread(target=self.call, args=("ask",), daemon=True)
            works.start()
            hears.join(60)
            speak = lambda way="", body=None, **headers: json.loads(self.ask(f"/{self.word}/speak{way}", body, **headers)[1])
            self.assertEqual({key: speak()[key] for key in ("choice", "here")}, {"choice": "ask", "here": True})
            self.assertEqual(speak(body=voice, **{"Content-Type": "audio/webm;codecs=opus"}), {"text": "Und ein Brunnen davor, gr\u00fcn."})
            self.assertIn("no recording", speak(body=b"<p>", **{"Content-Type": "text/html"})["trouble"])
            self.assertTrue(works.is_alive())  # all of that while it still works
            self.assertEqual((speak("/off", b"")["choice"], speak()["choice"]), ("off", "off"))
            self.assertEqual(self.ask(f"/{self.word}/speak", voice, Origin="http://evil.example", **{"Content-Type": "audio/webm"})[0], 403)
            self.ask(f"/{self.word}/answer", json.dumps({"number": next(one["ask"]["number"] for one in found if "ask" in one), "answer": "Yes"}).encode())
            works.join(60)
            self.assertFalse(works.is_alive())

    def test_a_preview_that_is_slow_to_answer_stays_and_one_that_ended_goes(self):
        """On a slow computer the page of a preview didn't answer for three seconds, and the window took it away while somebody looked at it"""
        with socket.create_server(("127.0.0.1", 0)) as busy, self.running(TOOLSET_LOOKS="0.5"):  # it hears, and never answers
            found, hears = self.news("nothing")
            url = f"http://127.0.0.1:{busy.getsockname()[1]}/a_word_of_its_own/"
            for _ in range(100):  # until the page is there
                if json.loads(self.ask(f"/{self.word}/show", json.dumps({"url": url}).encode())[1])["shown"]:
                    break
                time.sleep(0.1)
            time.sleep(4.5)
            self.assertEqual([one["shown"] for one in found if "shown" in one], [url])
            busy.close()
            for _ in range(200):
                if found[-1].get("shown") == "":
                    break
                time.sleep(0.1)
            self.assertEqual([one["shown"] for one in found if "shown" in one], [url, ""])

    def test_without_a_page_it_ends_by_itself(self):
        with self.running(TOOLSET_FIRST="0.5"):
            self.assertEqual(self.process.wait(60), 0)

    def test_a_slow_browser_still_finds_it(self):
        """On a busy computer the browser took more than half a minute to start, and the toolset had ended by then. Only once somebody was there, and went, it ends that soon"""
        with self.running(TOOLSET_ALONE="0.3"):
            time.sleep(2)
            self.assertIsNone(self.process.poll(), "it waits for its first page")
            line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
            line.request("GET", f"/{self.word}/news")
            line.getresponse().close()
            line.close()
            self.assertEqual(self.process.wait(60), 0)

    def test_each_file_can_be_read(self):
        for path in [*HERE.glob("*.mjs"), *(HERE / "page").glob("*.js")]:
            with self.subTest(path.name):
                got = subprocess.run([NODE, "--check", str(path)], capture_output=True, text=True, creationflags=NO_WINDOW)
                self.assertEqual(got.returncode, 0, got.stderr)

    def undeclared(self, *folders):
        got = subprocess.run([NODE, str(HERE / "undeclared.mjs"), *map(str, folders)], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120, creationflags=NO_WINDOW)
        self.assertEqual(got.returncode, 0, got.stderr[-1500:])
        return json.loads(got.stdout)

    def test_no_page_uses_what_it_did_not_import(self):
        """The pages of the wiki didn't open any more, for one word was moved to a file of its own and not imported there. "node --check" is silent about that"""
        found = self.undeclared(HERE.parent / "previewer" / "page", HERE / "page")
        self.assertEqual(found["wrong"], [])
        self.assertGreater(min(found["files"], found["names"]), 60)

    def test_what_is_not_imported_is_found_in_each_place(self):
        with tempfile.TemporaryDirectory(prefix="page_") as folder:
            Path(folder, "gives.js").write_text("export const copied = 1, later = 2;\nexport function shown() {}\nexport class Door {}\nconst own = 3;\nexport { own as given };\n", "utf-8")
            for text, wrong in (("import { copied } from './gives.js';\ncopied();", []), ("import { shown as copied } from './gives.js';\ncopied();", []), ("const way = { does: copied };", ["copied"]),
                                ("copied();\nshown();", ["copied", "shown"]), ("const { a: later } = b;\nlater();", []), ("const { later: a } = b;\na(later);", ["later"]), ("const f = (copied, { later = 1 }) => copied + later;", []),
                                ("// copied\nconst one = 'copied', two = `copied ${three.copied}`;", []), ("const two = `it ${copied(1)}`;", ["copied"]), ("class A {\n  later = 1;\n  shown(one) { return this.later; } }", []),
                                ("const a = 1, copied = [2, 3],\n  later = 4;\nf(copied, later);", []), ("const open = /['\"`]copied/.test(a) ? new Door() : given;", ["Door", "given"]), ("for (const copied of all) f(copied);", [])):
                Path(folder, "uses.js").write_text(text + "\n", "utf-8")
                with self.subTest(text):
                    self.assertEqual(sorted(self.undeclared(folder)["wrong"]), [f"{Path(folder, 'uses.js')}: {name}" for name in wrong])

    def test_each_script_belongs_to_one_test(self):
        """Two had one name, "with_together", and the newer one stood in the older one's file. Its test had nothing to run any more, and that was only seen by running all of them"""
        run = re.findall(r"\"(with_\w+\.mjs)\"", (HERE / "test_by_hand.py").read_text("utf-8"))
        self.assertEqual((sorted(name for name in {*run} if run.count(name) > 1), {path.name for path in HERE.glob("with_*.mjs")} ^ {*run}), ([], set()))

    def test_a_tab_is_waited_for_before_it_is_clicked(self):
        """Right after a click in the tree the page of what was chosen before still stands there. On a quick computer a test looked for its tab too soon, and a push had to wait for it"""
        hasty = []
        for path in HERE.glob("with_*.mjs"):
            text = path.read_text("utf-8")
            for found in re.finditer(r"\.tabs button'\)\]\.find\(\(\w+\) => \w+\.innerText === '([^']+)'\)\.click\(\)", text):
                if found[1] != "${tab}" and f"=== '{found[1]}')\")" not in text[max(0, found.start() - 200):found.start()]:  # with_together.mjs goes through those that are there
                    hasty.append(f"{path.name}: {found[1]}")
        self.assertEqual(hasty, [], "atHand() has tab(name) for it")

    def test_the_picture_is_looked_at_while_it_is_drawn(self):
        """Without a graphics card the view rests between two pictures, and whoever looked in between got an empty one: a push had to wait for it"""
        self.assertEqual([path.name for path in HERE.glob("with_*.mjs") if re.search(r"drawImage\((?:\$\('view'\)|at)\b", path.read_text("utf-8"))], [], "atHand() has looked(wide, high, words) for it")

    def test_each_part_that_the_page_looks_for_is_there(self):
        """A button without its place in the page stops all of it"""
        page = (HERE / "page" / "index.html").read_text("utf-8")
        asked = {name for path in (HERE / "page").glob("*.js") for name in re.findall(r"\$\('([\w-]+)'\)", path.read_text("utf-8"))}
        self.assertEqual({name for name in asked if f'id="{name}"' not in page}, set())
        self.assertGreater(len(asked), 20)

    @unittest.skipUnless(NODE, "needs Node.js")
    def test_a_look_that_is_gone_is_asked_for_once_more(self):
        """The engine makes the next look while the page still fetches the one before. A page that got "not here" read it as a picture, and drew nothing from then on"""
        text = (HERE / "page" / "small.js").read_text("utf-8")
        own = re.search(r"(?ms)^const sceneOf = .*?^\};", text)[0]
        asks = f"""const asks = (...more) => fetch(...more);
            {own}
            const tries = async (...there) => {{
              const [asked, names] = [[], ['one', 'two', 'three']];
              globalThis.read = async (what, key) => {{ asked.push(key); return {{ scene: names[asked.length - 1] }}; }};
              globalThis.fetch = async (what) => {{ const ok = there.includes(what); return {{ ok, json: async () => {{ if (!ok) throw new SyntaxError('no JSON'); return what; }} }}; }};
              return [await sceneOf('slid:x').catch((err) => `${{err.name}}: ${{err.message}}`), asked.length];
            }};
            console.log(JSON.stringify([await tries('scenes/one.json'), await tries('scenes/two.json'), await tries('scenes/three.json')]));"""
        got = subprocess.run([NODE, "--input-type=module", "-e", asks], capture_output=True, text=True, creationflags=NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [["scenes/one.json", 1], ["scenes/two.json", 2], ["Error: What it looks like was not to be found. Try it once more.", 2]]))

    @unittest.skipUnless(NODE, "needs Node.js")
    def test_what_only_reads_is_asked_again_when_a_line_breaks(self):
        """A computer of GitHub had no room for one more line (ERR_NO_BUFFER_SPACE, 2026-12-29). The model of a floor was asked for once, and the hall never came"""
        text = (HERE.parent / "previewer/page/oncemore.js").read_text("utf-8").replace("export ", "")
        asks = f"""{text}
            console.info = () => {{}};
            const tries = async (breaks, err) => {{ let asked = 0; return [await oncemore(async () => {{ if (asked++ < breaks) throw err; return 'there'; }}, [1, 1, 1]).catch((what) => what.message), asked]; }};
            const [broke, says_no] = [new TypeError('Failed to fetch'), new Error('404')];
            console.log(JSON.stringify([await tries(0, broke), await tries(1, broke), await tries(3, broke), await tries(9, broke), await tries(9, says_no)]));"""
        got = subprocess.run([NODE, "--input-type=module", "-e", asks], capture_output=True, text=True, creationflags=NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [["there", 1], ["there", 2], ["there", 4], ["Failed to fetch", 4], ["404", 1]]))

    def test_the_window_is_a_browser_without_its_bars(self):
        asks = f"""import {{ command, show }} from {json.dumps((HERE / 'window.mjs').as_uri())};
            const at = 'http://127.0.0.1:1/x/', edge = 'C:\\\\P\\\\Microsoft\\\\Edge\\\\Application\\\\msedge.exe';
            const on = (platform, env, there) => command(at, 'own', {{ platform, env, there }}).slice(0, 3);
            console.log(JSON.stringify([on('win32', {{ ProgramFiles: 'C:\\\\P' }}, (one) => one === edge), on('win32', {{}}, () => false), on('linux', {{ PATH: '/usr/bin' }}, () => false), show(at, 'own', {{ TOOLSET_WINDOW: 'address' }})]));"""
        got = subprocess.run([NODE, "--input-type=module", "-e", asks], capture_output=True, text=True, creationflags=NO_WINDOW)
        at = "http://127.0.0.1:1/x/"
        self.assertEqual(json.loads(got.stdout or "null"), [["C:\\P\\Microsoft\\Edge\\Application\\msedge.exe", f"--app={at}", "--user-data-dir=own"], ["explorer.exe", at], ["xdg-open", at], False], got.stderr)
    def test_it_opens_large_and_later_as_somebody_left_it(self):
        with tempfile.TemporaryDirectory(prefix="window_") as folder:
            asks = f"""import {{ command, keep }} from {json.dumps((HERE / 'window.mjs').as_uri())};
                import {{ writeFileSync }} from 'node:fs';
                const folder = {json.dumps(folder)}, out = [], says = () => out.push(command('x', folder, {{ platform: 'win32', env: {{ ProgramFiles: 'C:' }}, there: () => true }}).filter((one) => /size|maximized/.test(one)));
                says();
                for (const what of [{{ wide: 1300.4, high: 800, large: false }}, {{ wide: 2560, high: 1400, large: true }}, {{ wide: 1100, high: 700, large: false }}, {{ wide: 'a', high: 5 }}]) {{ keep(folder, what); says(); }}
                writeFileSync(folder + '/window.json', 'no json');
                says();
                console.log(JSON.stringify(out));"""
            got = subprocess.run([NODE, "--input-type=module", "-e", asks], capture_output=True, text=True, creationflags=NO_WINDOW)
        first = ["--window-size=1480,940", "--start-maximized"]
        self.assertEqual(json.loads(got.stdout or "null"), [first, ["--window-size=1300,800"], ["--window-size=1300,800", "--start-maximized"], ["--window-size=1100,700"], first, first], got.stderr)


@unittest.skipUnless(NODE, "Node.js is not here")
class Lent(unittest.TestCase):
    """outside.mjs: a script lies as a file in an editor of the person's own. Without a window, and no program is started"""
    def plays(self, steps):
        """steps: JavaScript with its = the module {name: code}, at(name) = its file, made() -> a new one that follows it, told = what the page heard"""
        with tempfile.TemporaryDirectory(prefix="lent_", ignore_cleanup_errors=True) as folder:
            got = subprocess.run([NODE, "--input-type=module", "-e", f"""import {{ Outside, opener, starts }} from {json.dumps((HERE / 'outside.mjs').as_uri())};
                import {{ readFileSync, writeFileSync, existsSync, readdirSync }} from 'node:fs';
                const its = {{ greet: 'void main() {{}}\\n' }}, told = [], took = [], opened = [], out = {{}}, wait = (ms) => new Promise((done) => setTimeout(done, ms));
                let falls = 0;
                const made = () => new Outside({json.dumps(folder)}, {{ often: 15, news: (what) => told.push(what), opens: (path) => {{ opened.push(path); return true; }}, code: async (name) => its[name] ?? null,
                  takes: async (name, code) => {{ if (falls-- > 0) throw new Error('fell'); took.push([name, code]); its[name] = code; return 'COMPILED'; }} }});
                const one = made(), at = (name, by = one) => by.path(name), until = async (what) => {{ for (let n = 0; n < 400 && !what(); n += 1) await wait(10); if (!what()) throw new Error('never: ' + what); }};
                await one.begins('The Gilded, Oak & Sons');
                await one.open('greet', its.greet);
                {steps}
                one.stops();
                console.log(JSON.stringify(out));"""], capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW, timeout=60)
            self.assertEqual(got.returncode, 0, got.stderr[-1500:])
            return json.loads(got.stdout)

    def test_each_editor_may_save_in_its_own_way(self):
        """With a mark at the front, in the letters of an old Windows, with the line ends of Windows, or first as an empty file"""
        out = self.plays("""writeFileSync(at('greet'), '\\ufeff// Caf\\u00e9\\r\\nvoid main() {}\\r\\n'); await until(() => took.length === 1);
            writeFileSync(at('greet'), Buffer.from('// Caf\\u00e9 2\\n', 'latin1')); await until(() => took.length === 2);
            writeFileSync(at('greet'), ''); await wait(80); writeFileSync(at('greet'), '// 3\\n'); await until(() => took.length === 3);
            writeFileSync(at('greet'), '// 3\\r\\n\\r\\n'); await wait(80); out.took = took;""")
        self.assertEqual(out["took"], [["greet", "// Caf\u00e9\nvoid main() {}\n"], ["greet", "// Caf\u00e9 2\n"], ["greet", "// 3\n"]])  # and saved without a change it is no step

    def test_what_was_saved_while_the_module_was_closed_comes_in_when_it_opens(self):
        out = self.plays("""one.stops(); writeFileSync(at('greet'), '// late\\n'); its.greet = '// changed here, too\\n';
            const two = made(); await two.begins('The Gilded, Oak & Sons'); await until(() => took.length); await until(() => told.some((what) => what.back));
            out.took = took; out.told = told.find((what) => what.back); out.names = told.filter((what) => what.names).at(-1).names; await two.ends('greet'); out.left = existsSync(at('greet', two)); two.stops();
            const three = made(); await three.begins('Another one'); out.other = three.names;""")
        self.assertEqual((out["took"], out["told"], out["names"]), ([["greet", "// late\n"]], {"back": "greet", "said": "COMPILED", "both": True}, ["greet"]))
        self.assertEqual((out["left"], out["other"]), (False, []))

    def test_an_engine_that_falls_over_it_is_asked_once_more(self):
        out = self.plays("falls = 2; writeFileSync(at('greet'), '// 1\\n'); await until(() => took.length === 1); await wait(60); out.took = took;")
        self.assertEqual(out["took"], [["greet", "// 1\n"]])

    def test_a_script_that_is_gone_from_the_module_is_not_followed_any_more(self):
        out = self.plays("delete its.greet; await one.follows(); out.names = one.names; out.left = existsSync(at('greet')); out.told = told.at(-1);")
        self.assertEqual(out, {"names": [], "left": False, "told": {"names": []}})

    def test_only_a_name_of_the_game_becomes_a_file_and_the_computer_says_what_opens_it(self):
        out = self.plays("""out.wrong = []; for (const name of ['../x', 'a b', 'c:x', '', 'a_name_of_17_lett']) await one.open(name, '').catch((err) => out.wrong.push(err.message.slice(-26)));
            out.opened = opened.map((path) => path.split(/[\\\\/]/).slice(-2)); out.windows = opener('C:\\\\a, b\\\\x.nss', 'win32'); out.linux = opener('/a b/x.nss', 'linux'); out.started = starts('x', { TOOLSET_WINDOW: 'address' });""")
        self.assertEqual(out["wrong"], ["is no script of this module"[-26:]] * 5)
        self.assertRegex("/".join(out["opened"][0]), r"^The Gilded_ Oak _ Sons_[0-9a-f]{8}/greet\.nss$")
        self.assertEqual((out["windows"], out["linux"], out["started"], len(out["opened"])), (["explorer.exe", '"C:\\a, b\\x.nss"'], ["xdg-open", "/a b/x.nss"], False, 1))


class Started(unittest.TestCase):
    """toolset.cmd: which Node.js it takes, and that none is fetched without a yes"""
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="toolset_", ignore_cleanup_errors=True))).resolve()
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_NODE_HOME": str(self.folder / "node")}))
        self.enterContext(mock.patch.object(outside, "here", lambda: False))  # Windows, wherever this runs

    def says(self, do):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            return do(), said.getvalue()

    def test_the_one_that_is_there_is_taken_if_it_is_new_enough(self):
        ours = self.folder / "node" / "program" / "node-v22" / "node.exe"
        ours.parent.mkdir(parents=True)
        ours.touch()
        versions = {"theirs": "v26.1.0\n", str(ours): "v22.24.0\n"}
        with mock.patch.object(shutil, "which", lambda name: "theirs"), mock.patch.object(subprocess, "run", lambda command, **more: subprocess.CompletedProcess(command, 0, versions[command[0]], "")):
            self.assertEqual(start.node(), "theirs")
            versions["theirs"] = "v18.20.1\n"
            self.assertEqual(start.node(), str(ours))
            versions[str(ours)] = "what?"
            self.assertIsNone(start.node())

    def test_without_a_yes_nothing_is_fetched_and_it_says_so_plainly(self):
        asked = []
        with mock.patch.object(start, "places", lambda: []), mock.patch("builtins.input", lambda words: asked.append(words) or "no"), mock.patch.object(extras.engine, "download", side_effect=AssertionError("fetched")), \
                mock.patch.object(extras.named("node"), "home", self.folder / "node"), mock.patch.object(start, "begun", side_effect=AssertionError("started")):
            code, said = self.says(start.main)
        self.assertEqual((code, len(asked)), (1, 1))
        self.assertRegex(said, r"there is none on this computer\.\s+This downloads Node\.js 22 .* 36 MB in all from nodejs\.org, into .*node\.\s+Nothing was downloaded\.\s+Without it this window doesn't open\. All the rest works")
        self.assertNotIn("once a week", said)  # it doesn't look for a newer one by itself

    def test_on_linux_it_names_the_package_manager_and_asks_nothing(self):
        """What it would fetch is a program for Windows"""
        with mock.patch.object(outside, "here", lambda: True), mock.patch.object(start, "places", lambda: []), mock.patch("builtins.input", side_effect=AssertionError("asked")), \
                mock.patch.object(extras.engine, "download", side_effect=AssertionError("fetched")), mock.patch.object(extras.named("node"), "home", self.folder / "node"):
            code, said = self.says(start.main)
        self.assertEqual(code, 1)
        self.assertIn("On Linux Node.js comes from your package manager.", said)

    def test_after_a_yes_it_comes_from_the_makers_folder_and_is_checked(self):
        """With a pretend one of theirs on this computer"""
        packed, node = io.BytesIO(), extras.named("node")
        with zipfile.ZipFile(packed, "w") as archive:
            archive.writestr("node-v22.24.0-win-x64/node.exe", b"MZ a pretend one" * 200)
        got = []

        class Makers(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                got.append(self.path)
                self.send_response(200)
                self.send_header("Content-Length", str(len(packed.getvalue())))
                self.end_headers()
                self.wfile.write(packed.getvalue())

            def log_message(self, *_):
                pass
        makers = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Makers)
        self.addCleanup(makers.server_close)
        self.addCleanup(makers.shutdown)
        threading.Thread(target=makers.serve_forever, daemon=True).start()
        for checksum, code in (("0" * 64, 1), (hashlib.sha256(packed.getvalue()).hexdigest(), 0)):
            pinned = {**node.pinned, "program": {**node.pinned["program"], "size": len(packed.getvalue()) - 100, "checksum": checksum}}
            with self.subTest(checksum[:6]), mock.patch.object(node, "home", self.folder / "node"), mock.patch.object(node, "pinned", pinned), mock.patch("builtins.input", lambda words: "yes"), \
                    mock.patch.object(sys.modules["extra_node"], "SITE", f"http://127.0.0.1:{makers.server_address[1]}/dist"), mock.patch.object(type(node), "says", lambda one, folder="program": "v22.24.0"):
                self.assertEqual(self.says(lambda: extras.main(["node"]))[0], code)
                self.assertEqual([path.name for path in (self.folder / "node").rglob("node.exe")], ["node.exe"] * (code == 0))
        self.assertEqual(set(got), {"/dist/v22.24.0/node-v22.24.0-win-x64.zip"})

    def test_what_goes_wrong_at_the_start_is_said(self):
        log = self.folder / "toolset.log"
        with mock.patch.object(start, "LOG", log), mock.patch.object(start, "node", lambda: sys.executable), mock.patch.object(start, "ROOT", self.folder):
            code, said = self.says(start.main)  # no main.mjs lies there
        self.assertEqual(code, 1)
        self.assertRegex(said, r"The toolset didn't start\. Node\.js says: .*main\.mjs")


if __name__ == "__main__":
    unittest.main()
