"""Tests of the door for a phone (home.mjs): there is none until somebody opens it, only the home network gets an answer, a code lets one phone in and no second one, and what a phone may not do.
Nothing here listens in a real network: the home of these tests is this computer itself, so no firewall asks anybody."""
import base64
import contextlib
import hashlib
import http.client
import http.server
import json
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import test_toolset
import pretend_camera
from test_toolset import HERE, NODE, NO_WINDOW

HOME = json.dumps([{"name": "Home", "address": "127.0.0.1", "netmask": "255.255.255.248"}])  # 127.0.0.0 to 127.0.0.7 live in it
LAN = "{name: 'Wi-Fi', address: '192.168.1.20', netmask: '255.255.255.0'}"


def by_node(script):
    """What a few lines of JavaScript print, as JSON. home: everything of home.mjs"""
    script = f"import * as home from {json.dumps((HERE / 'home.mjs').as_uri())};\nimport * as code from {json.dumps((HERE / 'page' / 'scancode.js').as_uri())};\n{script}"
    got = subprocess.run([NODE, "--input-type=module", "-"], input=script.encode(), capture_output=True, creationflags=NO_WINDOW, timeout=60)
    if got.returncode:
        raise AssertionError(got.stderr.decode("utf-8", "replace"))
    return json.loads(got.stdout)


@unittest.skipUnless(NODE, "Node.js is not here")
class AtHome(test_toolset.Running):
    def running(self, **env):
        return super().running(**{"TOOLSET_HOME": HOME, **env})

    def door(self, **what):
        return json.loads(self.ask(f"/{self.word}/home", json.dumps(what).encode())[1])

    def far(self, path, body=None, come_from="127.0.0.1", **headers):
        """The same as ask(), at the door for phones"""
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.gate, timeout=60, source_address=(come_from, 0))) as line:
            its = {"Host": f"127.0.0.1:{self.gate}", **({"Origin": f"http://127.0.0.1:{self.gate}"} if body is not None else {})} | headers
            line.request("GET" if body is None else "POST", path, body, {name: value for name, value in its.items() if value is not None})
            got = line.getresponse()
            return got.status, got.read(), dict(got.getheaders())

    def opened(self):
        url = self.door(do="open")["url"]
        self.gate, code = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
        return code

    def comes_in(self, code=None, agent="Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X)"):
        """A phone that scans the code -> what it sends with each question from then on"""
        code_, said, headers = self.far(f"/{code or self.opened()}/in", b"", **{"User-Agent": agent})
        self.assertEqual(code_, 200)
        self.its = json.loads(said)["to"].strip("/")
        self.assertRegex(headers["Set-Cookie"], rf"^toolset=[\w-]{{24}}; HttpOnly; SameSite=Strict; Path=/{self.its}/; Max-Age=\d+$")
        self.key = {"Cookie": headers["Set-Cookie"].split(";")[0]}
        return self.key

    def said(self, place, **what):
        code, said, _ = self.far(f"/{self.its}/{place}", json.dumps(what).encode(), **self.key)
        return json.loads(said) if code == 200 else code

    def hears(self, port, path, **headers):
        line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        self.addCleanup(line.close)
        line.request("GET", path, headers={"Host": f"127.0.0.1:{port}", **headers})
        got, found = line.getresponse(), []

        def goes_on():
            with contextlib.suppress(OSError, ValueError, AttributeError):
                while row := got.readline():
                    if row.startswith(b"data: "):
                        found.append(json.loads(row[6:]))
            found.append("the end")
        threading.Thread(target=goes_on, daemon=True).start()
        return found

    def until(self, true, why=""):
        for _ in range(300):
            if true():
                return
            time.sleep(0.05)
        self.fail(why or "it never came")

    def test_there_is_no_door_until_somebody_opens_it_and_a_code_lets_in_one_phone(self):
        with self.running():
            self.assertEqual({name: self.door()[name] for name in ("on", "url", "phones")}, {"on": False, "url": "", "phones": []})
            code = self.opened()
            for _ in range(2):  # a messenger that looks where an address leads to doesn't use it up
                status, page, headers = self.far(f"/{code}/")
                self.assertEqual((status, headers["X-Frame-Options"], headers["Referrer-Policy"], headers["Cache-Control"]), (200, "DENY", "no-referrer", "no-store"))
                self.assertNotIn("Set-Cookie", headers)
            self.assertNotIn(self.word.encode(), page)
            for origin in ("http://evil.example", "null", "", None, f"http://127.0.0.1:{self.port}"):
                self.assertEqual(self.far(f"/{code}/in", b"", Origin=origin)[0], 403, origin)
            key = self.comes_in(code)
            self.assertEqual([one["name"] for one in self.door()["phones"]], ["iPhone"])
            self.assertEqual(self.door()["url"], "")
            for path, body in ((f"/{code}/", None), (f"/{code}/in", b"")):
                self.assertEqual(self.far(path, body)[0], 404, "a second one can't come in with it")
            status, page, headers = self.far(f"/{self.its}/", **key)
            self.assertEqual((status, b'data-far="yes"' in page, headers["X-Frame-Options"]), (200, True, "SAMEORIGIN"))
            self.assertNotIn("127.0.0.1", headers["Content-Security-Policy"])
            self.assertEqual(json.loads(self.far(f"/{self.its}/read/module", **key)[1]), {"read": "aurora://module"})

    def test_whoever_has_no_key_or_another_one_stays_outside(self):
        with self.running():
            key = self.comes_in()
            wrong = {"Cookie": "toolset=" + "x" * 24}
            for headers in ({}, wrong, {"Cookie": "toolset="}, {"Cookie": key["Cookie"][:-1]}, {"Cookie": "other=1"}, {**key, "Host": "evil.example"}, {**key, "Host": f"127.0.0.1:{self.port}"}):
                for path in ("", "page/desk.js", "read/module", "news", "shown/"):
                    self.assertEqual(self.far(f"/{self.its}/{path}", **headers)[0], 404, (headers, path))
                self.assertEqual(self.far(f"/{self.its}/call", b'{"tool": "x"}', **headers)[0], 404, headers)
            self.assertEqual(self.far(f"/{self.its}/", **{"Cookie": f"a=b; {key['Cookie']}; c=d"})[0], 200)
            self.assertEqual(self.far(f"/{self.its}/call", b'{"tool": "x"}', **key, Origin="http://evil.example")[0], 403)
            first, before = self.its, key
            self.comes_in(self.door(do="anew")["url"].rstrip("/").rsplit("/", 1)[1])
            self.assertEqual((self.far(f"/{first}/", **self.key)[0], self.far(f"/{self.its}/", **before)[0]), (404, 404), "the key of one phone opens nothing of another one")
            self.assertEqual(self.far(f"/{self.word}/", **key)[0], 404, "the word of the window counts only at the window")
            self.assertEqual(self.ask(f"/{self.its}/", **self.key)[0], 404, "and the other way round")

    def test_nobody_from_another_network_is_answered(self):
        with self.running():
            code = self.opened()
            with self.assertRaises((http.client.RemoteDisconnected, ConnectionError)):
                self.far(f"/{code}/", come_from="127.0.0.9")
            self.assertEqual(self.far(f"/{code}/", come_from="127.0.0.3")[0], 200)

    def test_a_phone_builds_and_opens_nothing_on_the_computer(self):
        with self.running():
            self.comes_in()
            self.assertEqual(json.loads(self.said("call", tool="place", given={"what": "a well"}, hand="A well")["text"])["given"], {"what": "a well"})
            for place, what in (("home", {"do": "anew"}), ("home", {"do": "shut"}), ("show", {"url": "http://127.0.0.1:1/x/"}), ("written", {"module": "hall"}), ("plays", {}), ("there", {}), ("said", {})):
                self.assertEqual(self.said(place, **what), 403, place)
            self.assertTrue(self.door()["on"])
            for how in ("play", "choose"):
                self.assertIn("Press it there", self.said("call", tool="show_in_game", given={"how": how})["trouble"])
            self.assertNotIn("show_in_game", self.call("x")["heard"], "it never came to the engine")
            self.assertIn("Press it there", self.said("outside", do="open", name="door", code="void main() {}")["trouble"])
            self.assertEqual(self.said("agents", start=True), {"started": False})

    def test_what_one_of_them_does_is_seen_on_the_other_one(self):
        with self.running():
            self.comes_in()
            here, there = self.hears(self.port, f"/{self.word}/news?page=window"), self.hears(self.gate, f"/{self.its}/news?page=phone", **self.key)
            self.until(lambda: any("agents" in one for one in here) and any("agents" in one for one in there))
            self.assertFalse(any("home" in one for one in there), "the way in is for the window alone")
            self.assertTrue(any("home" in one for one in here))
            self.said("call", tool="place", given={}, page="phone")
            self.until(lambda: {"renewed": True} in here)
            self.assertNotIn({"renewed": True}, there, "it did that itself")
            self.call("place", page="window")
            self.until(lambda: {"renewed": True} in there)
            self.call("wrong", page="window")
            self.call("open_module", given={"module": "hall"}, page="window")
            self.until(lambda: {"opened": "hall"} in there)
            self.assertEqual(there.count({"renewed": True}), 1, "what was refused has changed nothing")

    def test_what_an_agent_shows_is_seen_and_answered_on_the_phone(self):
        """Its page is on this computer alone, so the phone asks for it here, and "Make it" goes the same way back"""
        asked = []

        class Shown(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                asked.append(("GET", self.path, self.headers["Host"], self.headers.get("Origin"), self.headers.get("Cookie")))
                self.send_response(200 if self.path.startswith("/a_word_of_its_own/") else 404)
                self.send_header("Content-Type", "text/html")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors http://127.0.0.1:*")
                self.end_headers()
                self.wfile.write(b"a fine well")

            def do_POST(self):
                asked.append(("POST", self.path, self.headers["Host"], self.headers.get("Origin"), self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'"made"')
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Shown) as agent, self.running():
            threading.Thread(target=agent.serve_forever, daemon=True).start()
            self.comes_in()
            self.assertEqual(self.far(f"/{self.its}/shown/", **self.key)[0], 404, "nobody shows anything yet")
            here, there = self.hears(self.port, f"/{self.word}/news"), self.hears(self.gate, f"/{self.its}/news", **self.key)
            url, host = f"http://127.0.0.1:{agent.server_port}/a_word_of_its_own/", f"127.0.0.1:{agent.server_port}"
            self.until(lambda: json.loads(self.ask(f"/{self.word}/show", json.dumps({"url": url}).encode())[1])["shown"])
            self.until(lambda: any(one.get("shown") == "shown/" for one in there))
            self.until(lambda: any(one.get("shown") == url for one in here))
            status, page, headers = self.far(f"/{self.its}/shown/?alone", **self.key)
            self.assertEqual((status, page, headers.get("X-Frame-Options")), (200, b"a fine well", None))
            self.assertEqual(headers["Content-Security-Policy"], "default-src 'self'; frame-ancestors 'self'")
            self.assertEqual(self.said("shown/do", make=True), "made")
            self.assertEqual(asked[-2:], [("GET", "/a_word_of_its_own/?alone", host, None, None), ("POST", "/a_word_of_its_own/do", host, f"http://{host}", b'{"make": true}')])
            self.assertEqual(self.far(f"/{self.its}/shown/do", b"{}", **self.key, Origin="http://evil.example")[0], 403)
            agent.shutdown()

    def test_once_it_is_shut_nobody_is_in_any_more(self):
        with self.running():
            key = self.comes_in()
            there = self.hears(self.gate, f"/{self.its}/news", **key)
            self.until(lambda: there)
            self.assertEqual({name: self.door(do="shut")[name] for name in ("on", "url", "phones")}, {"on": False, "url": "", "phones": []})
            self.until(lambda: there[-1] == "the end")
            with self.assertRaises(ConnectionError):
                self.far(f"/{self.its}/", **key)
            its = self.its
            self.opened()
            self.assertEqual(self.far(f"/{its}/", **key)[0], 404, "the key of before counts no longer")

    def test_it_ends_with_the_window_on_the_computer(self):
        """A phone in a pocket would else keep the door open for days"""
        with self.running(TOOLSET_ALONE="0.3"):
            window = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
            window.request("GET", f"/{self.word}/news")
            listens = window.getresponse()
            self.comes_in()
            there = self.hears(self.gate, f"/{self.its}/news", **self.key)
            self.until(lambda: there)
            self.assertIsNone(self.process.poll())
            listens.close()
            window.close()
            self.assertEqual(self.process.wait(60), 0)

    def test_a_code_grows_old_and_a_door_through_which_nobody_came_shuts_itself(self):
        said = by_node("""
            const finds = async () => [{ name: 'Home', address: '127.0.0.1', netmask: '255.0.0.0' }];
            const door = new home.Home({ handles: () => {}, finds });  // it stays open as long as in real life: on a slow computer the first fetch alone takes longer than any short time
            const { url } = await door.open(), first = (await fetch(url)).status;
            const second = door.anew().url, old = (await fetch(url)).status; await door.shut();
            const brief = new home.Home({ handles: () => {}, finds, lasts: 50 }), was = (await brief.open(), Boolean(brief.server));
            while (brief.state().on) await new Promise((done) => setTimeout(done, 20));  // nobody comes. by_node ends it after a minute
            let clock = 0;
            const slow = new home.Home({ handles: () => {}, finds, clock: () => clock, lasts: 60000 });
            const late = (await slow.open()).url; clock = 60000;
            const after = [(await fetch(late)).status, slow.state().url]; await slow.shut();
            console.log(JSON.stringify([first, old, url !== second, was, brief.state().on, after]));""")
        self.assertEqual(said, [200, 404, True, True, False, [404, ""]])

    def test_a_computer_that_leaves_its_home_shuts_the_door(self):
        said = by_node("""
            let clock = 0, there = ['127.0.0.1'], nets = [{ name: 'Wi-Fi', address: '127.0.0.1', netmask: '255.0.0.0', sure: true }];
            const opened = async (...looks) => {
              const door = new home.Home({ handles: () => {}, finds: async () => { if (!nets.length) throw new Error('public'); return nets; }, interfaces: () => ({ x: there.map((address) => ({ address })) }), clock: () => clock });
              await door.open(); const all = [];
              for (const [later, act] of looks) { clock += later; act?.(); all.push((await door.look()).on); }
              await door.shut(); return all;
            };
            const out = { stays: await opened([20000], [20000], [3600000]) };
            const [home_] = nets;
            out.gone = await opened([20000], [20000, () => { there = ['127.0.0.9']; }]); there = ['127.0.0.1'];
            out.public = await opened([20000], [3600000, () => { nets = []; }]); nets = [home_];
            out.other = await opened([3600000, () => { nets = [{ ...home_, name: 'Another' }]; }]); nets = [home_];
            out.nobody_says = await opened([20000, () => { nets = [{ ...home_, sure: false }]; }], [3600000]);
            console.log(JSON.stringify(out));""")
        self.assertEqual(said, {"stays": [True, True, True], "gone": [True, False], "public": [True, False], "other": [False], "nobody_says": [True, False]})

    def test_only_a_home_network_counts(self):
        said = by_node(f"""
            const at = (address, internal = false) => [{{ family: 'IPv4', address, netmask: '255.255.255.0', internal }}, {{ family: 'IPv6', address: 'fe80::1', netmask: 'ffff::', internal }}];
            const finds = (all, known) => home.networks({{ env: {{}}, interfaces: () => all, asks: async () => known }}).then((got) => got.map(({{ name }}) => name), (err) => err.message);
            const all = {{ Lo: at('127.0.0.1', true), 'Wi-Fi': at('192.168.1.20'), Cable: at('10.20.30.40'), Virtual: at('172.20.0.1'), Outside: at('203.0.113.7') }};
            const lan = {LAN};
            console.log(JSON.stringify([await finds(all, {{ 'Wi-Fi': 1, Cable: 2 }}), await finds(all, null), await finds({{ 'Wi-Fi': all['Wi-Fi'] }}, {{ 'Wi-Fi': 0 }}), await finds({{ Outside: all.Outside }}, null),
              ['192.168.1.99', '::ffff:192.168.1.99', '192.168.2.99', '203.0.113.7', '::1', ''].map((one) => home.neighbor(one, lan)), home.neighbor('203.0.113.9', {{ ...lan, netmask: '0.0.0.0' }}),
              await home.networks({{ env: {{ TOOLSET_HOME: JSON.stringify([{{ name: 'x', address: '192.168.1.20', netmask: '255.255.255.0' }}]) }} }})]));""")
        self.assertEqual(said[:2], [["Wi-Fi", "Cable"], ["Wi-Fi", "Cable", "Virtual"]])
        self.assertIn('Windows calls the network "Wi-Fi" public', said[2])
        self.assertIn("no home network", said[3])
        self.assertEqual(said[4:], [[True, True, False, False, False, False], False, []], "and no test opens a door in a real network")


@unittest.skipUnless(NODE, "Node.js is not here")
class ScanCode(unittest.TestCase):
    def test_a_camera_reads_what_was_written(self):
        texts = ["a", "x" * 14, "y" * 15, "http://192.168.178.20:51234/aB3_-xYz0123456789abcdef/", "z" * 62, "k" * 84, "Köln ✓", "n" * 106]
        for text, rows in zip(texts, by_node(f"console.log(JSON.stringify({json.dumps(texts)}.map((text) => code.squares(text))))")):
            with self.subTest(text[:20]):
                self.assertEqual(pretend_camera.read(rows), text)

    def test_each_mask_is_the_one_of_the_standard(self):
        """Compared once, square by square, with the maker of such codes that comes with npm: these are its pictures"""
        text = "http://192.168.178.20:51234/aB3_-xYz0123456789abcdef/"
        all_ = by_node(f"console.log(JSON.stringify(code.MASKS.map((_, n) => code.squares({json.dumps(text)}, n))))")
        self.assertEqual([pretend_camera.read(rows) for rows in all_], [text] * 8)
        self.assertEqual(base64.b64encode(hashlib.sha256(json.dumps(all_).encode()).digest()).decode()[:20], "FBHHu9j6r4QH9Qo5tNaK")

    def test_what_is_too_long_is_said(self):
        self.assertIn("too long", by_node(f"try {{ code.squares({json.dumps('n' * 107)}); }} catch (err) {{ console.log(JSON.stringify(err.message)); }}"))


if __name__ == "__main__":
    unittest.main()
