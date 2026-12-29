"""The same as previewer/server.mjs for a computer without Node.js: python pageserver.py <folder of the scenes> [folder of the page]

It shows the same page, speaks the same lines of JSON on stdin and stdout, and keeps the same rules: only this computer reaches it, at a port of its own, with a
secret in the address, and it ends as soon as stdin closes."""
import contextlib
import http.server
import json
import os
import queue
import re
import secrets
import select
import socket
import sys
import threading
import time
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "previewer"
KINDS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".glb": "model/gltf-binary",
         ".jpg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".png": "image/png", ".svg": "image/svg+xml", ".wav": "audio/wav", ".mp3": "audio/mpeg"}
LASTING = {"models", "pictures", "three", "sounds"}  # their names change with what is in them
MOST = 6 * 2**20
SCENE = re.compile(r"[\w-]{1,60}")
SHEET = re.compile(r"\w{1,20}", re.A)
FRAME = re.compile(r"https?://(127\.0\.0\.1|localhost)(:\d{1,5})?", re.A)  # the address of a window on this computer that may show the page in a frame
NOBODY = "'none'"
speaking = threading.Lock()


def say(**what):
    with speaking:
        sys.stdout.buffer.write(json.dumps(what, ensure_ascii=False).encode() + b"\n")
        sys.stdout.buffer.flush()


def whole(path, data):
    """A picture is there as a whole or not at all. Two pages may draw the same one, and whoever read it while the second one was written got an empty file"""
    part = f"{path}.{threading.get_ident()}.part"
    with open(part, "wb") as file:
        file.write(data)
    end = time.monotonic() + 5
    while time.monotonic() < end:  # the gap between two who read it is short, so it looks often
        with contextlib.suppress(PermissionError):  # Windows, while somebody reads the one that is there
            os.replace(part, path)
            return
        time.sleep(0.002)
    os.remove(part)
    with open(path, "wb") as file:  # somebody has it open for good, and the newest one counts
        file.write(data)


class Page(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # as many may wait at the door. Python lets five wait and sends the sixth away, and on a busy computer a page with many pictures has more
    allow_reuse_address = os.name != "nt"  # on Windows that lets a second program take the very same port, and hear what is meant for this one

    def __init__(self, folder, port=0, word="", page=None, frame=""):
        """word: every address begins with it, and only who was told it gets in. page: its folder, frame: the address that may show it in a frame, else nobody may"""
        super().__init__(("127.0.0.1", port), Handler)
        self.page, self.frame = Path(page or HERE / "page").resolve(), frame if FRAME.fullmatch(frame) else ""
        self.word, self.open, self.cameras, self.shown, self.at_open = word or secrets.token_urlsafe(18), set(), set(), None, threading.Lock()  # cameras: hidden pages that only take pictures
        self.drawn = None  # what a page has drawn since it was to be shown. The first picture counts: an agent reads it while another page draws the same
        self.asked = None  # the question that lies over each page until the user answers it
        self.unseen = set()  # hidden ones that draw what the agent sees. No open pages: their line stays for seconds after their browser was ended
        self.switches = None  # what the user can turn on there
        self.places = {name: os.path.realpath(path) for name, path in (("page", self.page), ("three", HERE / "three"), *((name, Path(folder) / name) for name in ("scenes", "models", "pictures", "sounds", "switch", "shots", "albums", "find")), ("images", HERE.parent / "docs" / "images"))}
        self.url = f"http://127.0.0.1:{self.server_address[1]}/{self.word}/"

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # nor one that insists on it
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def tell(self, what):
        if "frame" in what:  # a window that was opened later may show it, too
            self.frame = what["frame"] if FRAME.fullmatch(str(what["frame"])) else self.frame
            return
        with self.at_open:
            self.shown, self.switches = what.get("show") or self.shown, what.get("switches") or self.switches
            self.drawn = None if what.get("show") else self.drawn
            if "ask" in what and (what["ask"] is None or isinstance(what["ask"], dict)):  # the list names the page that asks in the same word
                self.asked = what["ask"]
            for page in (*self.open, *self.cameras, *self.unseen):
                page.put(what)

    def told(self):
        say(pages=len(self.open), **({"cameras": len(self.cameras)} if self.cameras else {}))

    def handle_error(self, request, client_address):
        pass  # somebody closed the page while it was loading


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def answer(self, code, data=b"not here", kind="text/plain; charset=utf-8", keep="no-store", more=()):
        self.send_response(code)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", keep), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                            ("Cross-Origin-Resource-Policy", "same-origin"), *more):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def way(self):
        """[place, name ...] behind the word, or None for somebody who doesn't know it"""
        parts = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).split("/")
        port = self.server.server_address[1]
        known = secrets.compare_digest((parts[1] if len(parts) > 1 else "").encode(), self.server.word.encode())
        return parts[2:] or [""] if known and self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}") else None

    def do_GET(self):
        way = self.way()
        if way is None:
            return self.answer(404)
        if way == [""]:
            return self.front()
        if way[0] == "news":
            return self.news()
        if way == ["speak"]:
            return self.spoken()
        if way[0] in ("shots", "albums") or way[0] not in self.server.places or any("\0" in part for part in way):
            return self.answer(404)
        root = self.server.places[way[0]]
        path = os.path.realpath(os.path.join(root, *way[1:]))
        if not path.startswith(root + os.sep) or os.path.splitext(path)[1] not in KINDS:
            return self.answer(404)
        try:
            with open(path, "rb") as file:
                data = file.read()
        except OSError:
            return self.answer(404)
        self.answer(200, data, KINDS[os.path.splitext(path)[1]], "max-age=31536000, immutable" if way[0] in LASTING else "no-store")

    def front(self):
        nonce = secrets.token_urlsafe(12)
        rules = (f"default-src 'none'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; media-src 'self'; "
                 f"base-uri 'none'; form-action 'none'; frame-ancestors {self.server.frame or NOBODY}")
        self.answer(200, (self.server.page / "index.html").read_text("utf-8").replace("{nonce}", nonce).encode(), KINDS[".html"], more=(*(() if self.server.frame else (("X-Frame-Options", "DENY"),)), ("Content-Security-Policy", rules)))

    def news(self):
        """An open page hears here what to show"""
        mine, server = queue.Queue(), self.server
        pages = {"camera": server.cameras, "unseen": server.unseen}.get(urllib.parse.urlsplit(self.path).query, server.open)
        with server.at_open:  # before the answer begins: whoever sees the line open may count on it
            pages.add(mine)
            if server.shown:
                mine.put({"show": server.shown})
            if server.switches:
                mine.put({"switches": server.switches})
            if server.asked:
                mine.put({"ask": server.asked})
            server.told()
            if pages is server.unseen:
                say(came=True)  # else nobody could tell a slow browser from one that never comes
        try:
            self.send_response(200)
            for name, value in (("Content-Type", "text/event-stream"), ("Cache-Control", "no-store"), ("Connection", "close")):
                self.send_header(name, value)
            self.end_headers()
            quiet = 0
            while not self.left():
                try:
                    said = f"data: {json.dumps(mine.get(timeout=0.5))}\n\n"
                except queue.Empty:
                    quiet += 1
                    if quiet % 10:
                        continue
                    said = ": still here\n\n"
                self.wfile.write(said.encode())
                self.wfile.flush()
        except OSError:
            pass
        finally:
            self.close_connection = True
            with server.at_open:
                pages.discard(mine)
                server.told()

    def left(self):
        """Whether the page is gone. A write alone tells that only seconds later, and meanwhile a picture would be waited for in vain"""
        return bool(select.select([self.connection], [], [], 0)[0]) and not self.connection.recv(1, socket.MSG_PEEK)

    def body(self):
        """What a page of this server sends, or None: then somebody else asked, and has heard 403"""
        way, port = self.way(), self.server.server_address[1]
        size = int(self.headers.get("Content-Length") or -1) if str(self.headers.get("Content-Length") or "").isdigit() else -1
        if way is None or self.headers.get("Origin") not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}") or not 0 <= size <= MOST:
            self.close_connection = True
            if 0 < size <= 2**16:  # closed with something unread, Windows breaks the line, and the other side may never see the answer
                self.connection.settimeout(2)
                with contextlib.suppress(OSError):
                    self.rfile.read(size)
            self.answer(403, b"no")
            return None
        return self.rfile.read(size)

    def spoken(self, way=(), data=None):
        """For the microphone of a page, see dictation.py. It is only opened when somebody asks for it: it knows the game's folders, and this server is to be there at once"""
        try:
            import dictation
            said = dictation.answer(way, self.headers.get("Content-Type") or "", data)
        except Exception as err:  # the box is still there to type in, and the page says so. Without an answer it would only be a broken line
            said = {"trouble": f"What writes down your words could not be started. Type it, as before. ({type(err).__name__}: {err})"}
        self.answer(200, json.dumps(said, ensure_ascii=False).encode(), KINDS[".json"])

    def do_POST(self):
        if (data := self.body()) is None:
            return None
        way = self.way()
        scene = way[1] if len(way) > 1 and SCENE.fullmatch(way[1]) else ""
        if way[0] == "picture" and scene:
            shots = self.server.places["shots"]
            path = os.path.realpath(os.path.join(shots, f"{scene}.jpg"))
            if not path.startswith(shots + os.sep):
                return self.answer(404)
            with self.server.at_open:
                late, self.server.drawn = self.server.drawn == scene, scene if scene == self.server.shown else self.server.drawn
            if not late:
                os.makedirs(shots, exist_ok=True)
                whole(path, data)
                say(picture=path, scene=scene)
        elif way[0] == "album" and scene and len(way) > 2 and SHEET.fullmatch(way[2]):  # pictures for the phone, until Python takes them
            kind = "webp" if data[:4] == b"RIFF" else "jpg" if data[:2] == b"\xff\xd8" else ""
            albums = self.server.places["albums"]
            path = os.path.realpath(os.path.join(albums, f"{scene}-{way[2]}.{kind}"))
            if not kind or not path.startswith(albums + os.sep):
                return self.answer(400, b"no picture")
            os.makedirs(albums, exist_ok=True)
            whole(path, data)
        elif way[0] == "captured" and scene:
            try:
                say(captured=json.loads(data), scene=scene)
            except ValueError:
                return self.answer(400, b"not understood")
        elif way[0] == "wants":  # the list of all there is, or something of it
            try:
                what = json.loads(data)
            except ValueError:
                return self.answer(400, b"not understood")
            if len(data) > 2**14 or not isinstance(what, dict):
                return self.answer(400, b"not understood")
            say(wants=what)
        elif way[0] == "said":
            try:
                what = json.loads(data)
                more = {key: str(what[key])[:40] for key in ("ask", "answer")} if what.get("answer") else {}
                say(said=str(what.get("words", ""))[:2000], yes=bool(what.get("yes")), scene=scene, **more)
            except (ValueError, AttributeError, KeyError):
                return self.answer(400, b"not understood")
        elif way == ["speak"]:  # a recording, which only becomes text in the box where it was spoken
            return self.spoken(data=data)
        elif way[0] == "speak" and way[1:] in (["leave"], ["leave-all"]):  # Hex itself shall go. No agent has a part in that
            return self.spoken(way[1:])
        elif way[0] == "speak" and way[1:] in (["on"], ["later"], ["off"]):  # a button about it: the server of the agent keeps that, as it does with the switch at the top
            say(said="", yes=False, scene="", ask="offer voice input", answer=way[1])
            return self.answer(200, b"{}", KINDS[".json"])
        elif way[0] == "flags" and scene:
            try:
                flags = json.loads(data)
            except ValueError:
                return self.answer(400, b"not understood")
            say(flags=flags[:40] if isinstance(flags, list) else [], scene=scene)
        elif way[0] == "came":  # a hidden page has heard of the next picture
            say(came=True, scene=scene)
        elif way[0] == "trouble":
            say(trouble=data.decode("utf-8", "replace")[:1500], scene=scene)
        else:
            return self.answer(404)
        self.answer(200, b"ok")


def main():
    page = Page(sys.argv[1] if len(sys.argv) > 1 else "scenes", int(os.environ.get("PREVIEW_PORT") or 0), os.environ.get("PREVIEW_WORD", ""), sys.argv[2] if len(sys.argv) > 2 else None, os.environ.get("PREVIEW_FRAME", ""))
    threading.Thread(target=page.serve_forever, daemon=True).start()
    say(ready=page.url)
    for line in sys.stdin.buffer:
        try:
            page.tell(json.loads(line))
        except (ValueError, AttributeError) as err:
            say(trouble=f"not understood: {err}")


if __name__ == "__main__":
    main()
