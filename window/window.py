"""The window of the local agent: the same talk as in the terminal, with the living preview beside it. window.cmd opens it.

A small server inside this program shows the page in window/page, to this computer only: at a port of its own, with a secret in the address. What happens in the talk goes to
the page as numbered lines, so a page that is loaded anew shows the same talk again. The agent itself knows nothing of all this: to it the window is a screen like the terminal.

It opens as a program of its own if Electron is there (window/electron, 159 MB, which it gets after a click), else in a browser: in Edge or Chrome without their bars.

    AURORA_WINDOW=browser      in a browser, whatever is there
    AURORA_WINDOW=address      opens nothing and only tells the address
"""
import argparse
import asyncio
import base64
import contextlib
import ctypes
import http.server
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "local_agent"), str(ROOT / "aurora_mcp")]
import agent
import allowed
import browser
import engine
import find_game
import ownscripts
import pageserver
import settings
import worlds
from screen import YES_NO, Screen
from talks import ago

HERE = Path(__file__).resolve().parent
OWN = ROOT / "aurora_mcp" / "agent_data" / "window"
FILES = {path.name: path for path in (*(HERE / "page").iterdir(), *(ROOT / "previewer" / "page" / name for name in ("speak.js", "speak.css"))) if path.suffix in pageserver.KINDS}  # the microphone is that of the preview page
ELECTRON, SITE = HERE / "electron", "https://github.com/electron/electron/releases/download/v45.8.2/"
ARCHIVE = {"electron-v45.8.2-win32-x64.zip": (158598101, "995589212d0daceb6e37e828dcc565765c343aba9bf2b7acbc4f912c8b1be3b3")}  # as in SHASUMS256.txt beside it
LINES, PICTURES, TEXT = 2000, 60, 6000  # what is kept for a page that is loaded anew: lines, pictures, and characters of one answer of a tool or of one wish
PREVIEW = re.compile(r"http://127\.0\.0\.1:\d+/[\w-]+/\S*")
ALONE = 20  # seconds without any page, after which nobody is there any more
IDEAS = [
    ["A king's hall", "I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior.",
     "M4 20V9l4 2 4-6 4 6 4-2v11zM4 16h16"],
    ["A village", "Make a small village by a river, with a mill, a tavern you can walk into, and people who greet you.", "M3 20v-8l5-4 5 4v8zM13 20v-6l4-3 4 3v6zM7 20v-4h2v4"],
    ["A place to explore", "Make a cave with a sleeping dragon at its end, treasure behind it, and goblins who guard the way.", "M3 20c1-9 4-14 9-14s8 5 9 14M9 20c0-5 1-8 3-8s3 3 3 8"],
    ["Somebody to meet", "Make an old elven wizard with white hair and a purple robe, who gives the player a small quest.", "M12 4a4 4 0 110 8 4 4 0 010-8zM5 20c0-4 3-6 7-6s7 2 7 6"],
]


class Story:
    """What happened, as numbered lines, and how things are at the moment. Every open page hears all of it"""
    def __init__(self):
        self.lines, self.states, self.pages, self.number, self.lock = [], {}, set(), 0, threading.RLock()

    def tell(self, one):
        for page in self.pages:
            page.put(one)

    def add(self, what, **more):
        with self.lock:
            self.number += 1
            one = {"n": self.number, "is": what, **more}
            self.lines = [one] if what == "new" else [*self.lines, one][-LINES:]
            self.tell(one)

    def now(self, what, **how):
        with self.lock:
            if self.states.get(what) != (one := {"now": what, **how}):
                self.states[what] = one
                self.tell(one)

    def page(self):
        """A queue for a page that has just been opened, with everything it has to know"""
        mine = queue.Queue()
        with self.lock:
            for one in (*self.states.values(), *self.lines):
                mine.put(one)
            self.pages.add(mine)
        return mine

    def gone(self, page):
        with self.lock:
            self.pages.discard(page)


class Server(pageserver.Page):
    """As careful as that of the preview, with other pages"""
    def __init__(self, window, port=0, word=""):
        http.server.ThreadingHTTPServer.__init__(self, ("127.0.0.1", port), Handler)
        self.window, self.word = window, word or secrets.token_urlsafe(18)
        self.home = f"http://127.0.0.1:{self.server_address[1]}"
        self.url = f"{self.home}/{self.word}/"


class Handler(pageserver.Handler):
    def do_GET(self):
        way, window = self.way(), self.server.window
        if way == [""]:
            return self.front()
        if way == ["news"]:
            return self.news()
        if way == ["speak"]:
            return self.spoken()
        if way and len(way) == 2 and way[0] == "page" and way[1] in FILES:
            return self.answer(200, FILES[way[1]].read_bytes(), pageserver.KINDS[FILES[way[1]].suffix])
        if way and len(way) == 2 and way[0] == "pictures" and (picture := window.pictures.get(way[1])):
            return self.answer(200, picture, "image/png" if picture[:4] == b"\x89PNG" else "image/jpeg")
        self.answer(404)

    def front(self):
        nonce = secrets.token_urlsafe(12)
        rules = (f"default-src 'none'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'self'; frame-src http://127.0.0.1:*; "
                 "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.answer(200, FILES["index.html"].read_text("utf-8").replace("{nonce}", nonce).encode(), pageserver.KINDS[".html"], more=(("X-Frame-Options", "DENY"), ("Content-Security-Policy", rules)))

    def news(self):
        """An open page hears here what happens"""
        story = self.server.window.story
        self.send_response(200)
        for name, value in (("Content-Type", "text/event-stream"), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Connection", "close")):
            self.send_header(name, value)
        self.end_headers()
        mine = story.page()
        try:
            while True:
                try:
                    self.wfile.write(f"data: {json.dumps(mine.get(timeout=5))}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": still here\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            self.close_connection = True
            story.gone(mine)

    def do_POST(self):
        if (data := self.body()) is None:
            return None
        way, window = self.way(), self.server.window
        if way and way[0] == "speak":  # a recording, or a button about it
            return self.spoken(way[1:], None if way[1:] else data)
        try:
            what = json.loads(data or b"{}")
            if way == ["said"]:
                window.hears(str(what.get("words", ""))[:TEXT])
            elif way == ["typing"]:
                window.writes(bool(what.get("on", True)))
            elif way == ["stop"]:
                window.on_escape()
            elif way == ["program"]:
                threading.Thread(target=window.becomes, daemon=True).start()
            else:
                return self.answer(404)
        except (ValueError, AttributeError):
            return self.answer(400, b"not understood")
        self.answer(200, b"ok")


class Halted(Exception):
    """The user stopped a download"""


class Window(Screen):
    beside, chooses, microphone = "", True, True  # the preview is to be seen, right there, and so is the microphone

    def __init__(self, port=0, word=""):
        super().__init__()
        self.story, self.pictures, self.asked, self.words, self.writing, self.began_step = Story(), {}, False, {}, False, 0.0
        self.module = ""  # the open one
        self.halted, self.fetching = threading.Event(), threading.Lock()  # a download that shall not go on, and the one of Electron
        self.server = Server(self, port, word)
        self.url, self.program, self.seen = self.server.url, None, time.time()
        self.story.now("ideas", all=IDEAS)
        self.story.now("program", offer=offered())

    # ---- the talk --------------------------------------------------------------------
    def tells(self, what, **more):
        with self.lock:
            if self.asked:  # what goes on doesn't wait for an answer any more
                self.asked = False
                self.story.add("answered", text="")
            self.story.add(what, **more)

    def answer(self, text):
        self.tells("answer", text=text)

    def more(self, text):
        self.tells("more", text=text)

    def note(self, text):
        if text.strip():
            self.tells("note", text=text.strip())

    def trouble(self, text):
        self.tells("trouble", text=text)

    def step(self, text):
        self.began_step = time.time()
        self.tells("step", text=text)

    def did(self, fine, text):
        if self.part:
            self.far("")
        self.tells("did", fine=fine, took=round(time.time() - self.began_step, 1), text=text[:TEXT])

    def picture(self, data, about):
        with self.lock:
            name = f"{self.story.number + 1}.jpg"
            self.pictures[name] = base64.b64decode(data)
            for old in list(self.pictures)[:-PICTURES]:
                del self.pictures[old]
            self.tells("picture", src=f"pictures/{name}", about=about)

    def asks(self, question, choices=YES_NO, other=""):
        with self.lock:
            self.tells("asks", text=question, choices=[list(one) for one in choices], **{"else": f"{other[:1].upper()}{other[1:]}"})
            self.asked = True

    def status(self, doing=""):
        with self.lock:
            if doing != self.doing:
                self.doing, self.since = doing, time.time()
                if self.part:
                    self.far("")
        self.story.now("doing", text=doing, since=self.since)

    def far(self, words, done=0, total=0):
        super().far(words, done, total)
        self.story.now("far", text=words, done=done, total=total)

    def redraw(self):
        """A page draws itself"""

    # ---- what only the window shows ------------------------------------------------------
    def hello(self, model):
        self.story.now("model", name=model)

    def rests(self, talks):
        """The lists at the left: modules, earlier talks, and the user's own scripts"""
        with contextlib.suppress(OSError):
            self.story.now("modules", all=modules())
            self.story.now("past", all=[[name, " ".join(began.split())[:80], ago] for name, began, ago, _ in talks.all() if talks.folder / f"{name}.json" != talks.path])
            own = ownscripts.Scripts(ROOT / "workspace" / "scripts", OWN.parent / "own_scripts.json").all()
            self.story.now("own", all=[[name, str(one.get("about") or name)[:80]] for name, one in own.items()])

    def fresh(self, told=(), words=""):
        with self.lock:
            self.asked = False
            self.pictures.clear()
            self.story.add("new")
            for what, text in told:
                self.story.add(what, text=text[:TEXT], **({"fine": True} if what == "did" else {}))

    def now(self, what, **how):
        self.story.now(what, **how)
        if what == "module":
            self.module = how.get("name", "")
            self.world()

    def world(self):
        """What is known of the world that the open module belongs to. The agent changes it, and so may the user, in its file"""
        if self.module:
            self.story.now("world", lines=[[line.part, line.text, line.region] for line in worlds.read(self.module).lines])

    # ---- what the user says ----------------------------------------------------------------
    def hears(self, words):
        """A line from the page"""
        if words := words.replace("\r", "").strip():
            self.writing = False
            if not self.asked and not words.startswith("/"):
                self.story.add("you", text=words)
            self.enter(words)

    def heard(self, shown, line):
        if not self.asked:
            self.story.add("you", text=shown)
        self.words[line] = shown
        self.enter(line)

    async def next(self):
        line = await super().next()
        with self.lock:
            if self.asked and not line.startswith("/"):
                self.asked = False
                self.story.add("answered", text=self.words.get(line, line))
            self.words.pop(line, None)
        return line

    def writes(self, on):
        self.writing, self.last_key = on, time.time()

    def typing(self, patience=20):
        return self.writing and time.time() - self.last_key < patience

    # ---- the model it works with ------------------------------------------------------------------
    def wait(self):
        """What is said next, while no agent is there yet that could do anything with a command"""
        while not self.closed:
            if self.lines and (not (said := asyncio.run(self.next())).startswith("/") or said == "/quit"):
                return said
            time.sleep(0.1)
        return "/quit"

    def choice(self, now=""):
        """Which model shall it be? -> its name, or "" if they want none of them. now: the one that is there"""
        memory, best = agent.graphics_memory(), agent.SIZES[agent.advised(agent.graphics_memory())]
        first, card = engine.to_download(), f"{engine.cards()[0][0]} with {memory:.0f} GB" if memory else ""
        self.answer("Which model shall it be?" if now else
                    "A model of your own builds here: on this computer only, without an account and without a limit. It has to be downloaded once, into the folder of this project. Nothing is installed into Windows.")
        self.more("")
        for wants, name, load, _, words in agent.SIZES:
            size, _, about = words.partition(": ")
            self.more(f"- **{name}** is the {size} one, for graphics cards with {wants} GB or more: {about}. {load} GB to download")
        self.more("")
        if first:
            self.more(f"Ollama, the program that runs it, comes along once: {first:.1f} GB.")
        if first and offered():
            self.more("So does Electron, which makes this window a program of its own: 0.2 GB.")
        self.asks(f"{card}: {best[1]} suits you." if card else "No graphics card was found that a model can run on, so it will be slow. The smallest one suits you.",
                  [(size[1], size[1] + (" (now)" if size[1] == now else "")) for size in (best, *(size for size in agent.SIZES if size is not best))] + [("no", "None of them")], "or the name of another model on ollama.com that can use tools")
        said = self.wait().strip()
        return "" if said.lower() in ("no", "none", "/quit", now) or said.startswith("/") or not re.fullmatch(r"[\w./-]+(?::[\w.-]+)?", said) else said

    def loads(self, name, done, total, words=""):
        """How far a download is"""
        if self.halted.is_set():
            raise Halted
        with self.lock:
            self.doing, self.since = f"Downloads {name}", self.since if self.doing == f"Downloads {name}" else time.time()
        self.story.now("doing", text=f"{self.doing}: {done / 1e9:.1f} of {total / 1e9:.1f} GB" if total else f"{name}: {words}", since=self.since, share=round(done / total, 3) if total else 0)

    def fetches(self, name):
        """Gets our own Ollama and this model"""
        self.halted.clear()
        self.on_escape = self.on_leave = self.halted.set
        engine.told = self.loads
        try:
            if engine.to_download() and offered():  # first, for the user is still there and sees the window change
                self.becomes(self.halted)
            agent.install(name)
        finally:
            engine.told = None
            self.status()

    # ---- the program around it -------------------------------------------------------------------
    def start(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        threading.Thread(target=self.watch, daemon=True).start()
        return self

    def watch(self):
        """What nobody tells it: where the preview is, how full the memory of the graphics card is, and whether the window is still open"""
        there, turn = Path(os.environ.get("AURORA_OPENS") or OWN / "nowhere"), 0
        while not self.closed:
            with contextlib.suppress(OSError):
                if PREVIEW.fullmatch(address := there.read_text("utf-8").strip()):
                    self.story.now("preview", address=address)
            if turn % 4 == 0:
                self.world()
            if turn % 10 == 0 and (memory := memory_of_card()):
                self.story.now("memory", used=round(memory[0], 1), all=round(memory[1], 1))
            self.seen = time.time() if self.story.pages else self.seen
            if self.program and self.program.poll() is not None or self.program is None and self.opened and time.time() - self.seen > ALONE:
                self.leave()
                return
            turn += 1
            time.sleep(0.5)

    opened = False  # in a browser that belongs to somebody else: then only the page tells whether it is still open

    def leave(self):
        """The user closed the window: whatever is in work ends, and nothing goes on unseen"""
        self.on_leave()
        self.enter("/quit")

    def becomes(self, halted=None):
        """Gets Electron, and goes over to it. Without it all stays as it was. halted: set as soon as the user stops it"""
        def tells(name, done, total, words=""):
            if self.closed or halted and halted.is_set():
                raise Halted
            self.story.now("program", text=f"Gets Electron: {done / total:.0%}" if total else "Unpacks Electron", share=round(done / total, 3) if total else 1)
        if not self.fetching.acquire(blocking=False):
            return
        try:
            engine.fetched(ELECTRON, ARCHIVE, SITE, "Electron", tells)
            self.story.now("program")
            self.opens()
        except (engine.Problem, OSError) as err:
            self.story.now("program", offer=offered(), trouble=str(err))
        except Halted:
            self.story.now("program", offer=offered())
            if halted:
                raise
        finally:
            self.fetching.release()

    def opens(self):
        """Shows it: as a program of its own, else in a browser that can do without its bars, else in the user's browser. A window that is there already goes over into it"""
        if os.environ.get("AURORA_WINDOW") == "address":
            return
        if program := own_program(self.url) or own_window(self.url):
            before, self.program, self.tie = self.program, program, tied(program)
            if before and before.poll() is None:
                before.terminate()
        else:
            self.opened, self.seen = True, time.time() + 3 * ALONE  # a browser may take a while
            browser.opened(self.url)

    def close(self):
        """The talk is over. The window stays: another one may begin, with another model"""
        self.status()

    def ends(self):
        self.closed = True
        if self.program and self.program.poll() is None:
            self.program.terminate()


def tied(process):
    """The window ends with this program, however that ends"""
    with contextlib.suppress(Exception):
        return engine.tied(process)


def offered():
    """What it would take to make the window a program of its own, or "" where it is one or can't be"""
    return "" if sys.platform != "win32" or os.environ.get("AURORA_WINDOW") == "browser" or (ELECTRON / "program" / "electron.exe").is_file() else "159 MB, once"


def own_program(url):
    """With Electron, if it is there. See shell/main.cjs"""
    program = ELECTRON / "program" / "electron.exe"
    if sys.platform != "win32" or os.environ.get("AURORA_WINDOW") == "browser" or not program.is_file():
        return None
    around = {name: value for name, value in os.environ.items() if not name.upper().startswith(("ELECTRON_", "NODE_"))}  # an editor's console may carry some that change what it does
    return subprocess.Popen([program, HERE / "shell"], env={**around, "AURORA_PAGE": url, "AURORA_KEEPS": str(OWN / "program")}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def own_window(url):
    """Edge or Chrome without their bars, with a folder of their own: so it is a process of ours that ends when the user closes the window"""
    places = [os.path.expandvars(rf"%{root}%\{path}") for path in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")
              for root in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
    path = next(filter(os.path.isfile, places), None) or next(filter(None, map(shutil.which, ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"))), None)
    if not path:
        return None
    return subprocess.Popen([path, f"--app={url}", f"--user-data-dir={OWN / 'browser'}", "--window-size=1480,940", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                             "--disable-sync", "--disable-background-networking", "--disable-component-update", "--disable-features=msEdgeSidebarV2,Translate"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def modules(most=8):
    """[[name, how long ago]] of the user's modules, the newest first. The agent's copy is the module that it belongs to"""
    home, found, trial = find_game.user_folder(), {}, tuple(os.environ.get(allowed.TRIAL, "").lower().split())
    for path in (home / "modules").glob("*.mod") if home else ():
        name = path.stem.removesuffix("_agent")
        if name.lower().startswith(trial or ("",)):
            found[name] = max(found.get(name, 0), path.stat().st_mtime)
    return [[name, ago(when)] for name, when in sorted(found.items(), key=lambda one: -one[1])[:most]]


class Memory(ctypes.Structure):
    _fields_ = [("all", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


def memory_of_card(library=[]):
    """(GB used, GB there) of the largest NVIDIA card, or None. Asked of its driver itself, so nothing has to be started for it"""
    if sys.platform != "win32":
        return None
    try:
        if not library:
            library.append(ctypes.WinDLL(os.path.expandvars(r"%SystemRoot%\System32\nvml.dll")))
            library[0].nvmlInit_v2()
        nvml, number, found = library[0], ctypes.c_uint(0), []
        nvml.nvmlDeviceGetCount_v2(ctypes.byref(number))
        for card in range(number.value):
            handle, memory = ctypes.c_void_p(), Memory()
            if nvml.nvmlDeviceGetHandleByIndex_v2(card, ctypes.byref(handle)) == 0 and nvml.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(memory)) == 0:
                found.append((memory.used / 2**30, memory.all / 2**30))
        return max(found, key=lambda one: one[1], default=None)
    except (OSError, AttributeError):
        return None


def begun(port_file=OWN / "port.txt"):
    """The window at the port it had last time, if that is free: a browser keeps what the user has set, such as the width of the preview, for each port"""
    OWN.mkdir(parents=True, exist_ok=True)
    try:
        window = Window(int(port_file.read_text("ascii")))
    except (OSError, ValueError, OverflowError):
        window = Window()
    port_file.write_text(str(window.server.server_address[1]), "ascii")
    there = OWN / f"opens-{os.getpid()}.txt"
    there.unlink(missing_ok=True)
    os.environ |= {"AURORA_OPENS": str(there), "PREVIEW_FRAME": window.server.home}
    if settings.of("preview") != "off":  # "address" is for those who want no browser to open, and none does here
        os.environ["AURORA_PREVIEW"] = "browser"
    return window


def runs(window, name="", host=""):
    """The talk, from the choice of a model to the end"""
    while True:
        window.status("Starts the model")
        try:
            with agent.ready(name, host) as model:
                name, again = model.name, asyncio.run(agent.talk(model, window))
            if again != "/model":
                return
            if not (other := window.choice(name)):
                continue
        except agent.NotThere:
            if host:  # an Ollama of their own: they know what they do
                raise
            window.status()
            if not (other := window.choice()):
                return
        try:
            window.fetches(other)
            name = other
        except Halted:
            window.note("Stopped. What is there already is kept, so next time it goes on from here.")


def main():
    parser = argparse.ArgumentParser(description="The window of the local agent.")
    parser.add_argument("--model", default=os.environ.get("AURORA_MODEL"))
    parser.add_argument("--host", default=os.environ.get("AURORA_OLLAMA"), help="use the Ollama at this address, not our own")
    parser.add_argument("--program", action="store_true", help="only get Electron, which makes the window a program of its own")
    args = parser.parse_args()
    if args.program:
        engine.fetched(ELECTRON, ARCHIVE, SITE, "Electron")
        return 0
    window = begun().start()
    print(f"  {window.url}", flush=True)
    window.opens()
    try:
        runs(window, args.model, args.host)
    except Exception as err:  # there is no console that could tell it
        if not isinstance(err, agent.Problem):
            (OWN / "fault.txt").write_text(traceback.format_exc(), "utf-8")
        window.status()
        window.trouble(str(err) if isinstance(err, agent.Problem) else f"A fault in this program ended the talk: {type(err).__name__}: {str(err)[:300]}\nAll of it is in {OWN / 'fault.txt'}. It is worth an issue on GitHub.")
        while "/quit" not in window.said():  # it stays open, for somebody has to read that
            time.sleep(0.2)
    finally:
        window.ends()
        Path(os.environ["AURORA_OPENS"]).unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
