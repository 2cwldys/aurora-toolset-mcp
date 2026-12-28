"""The preview page in the user's own browser. A small Node.js server without any packages shows it, only on this computer, and it ends with this process. The first
scene opens the default browser; after that the open page changes by itself."""
import contextlib
import ctypes
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from PIL import Image

import colortext
import findindex
import flags
import outside
import stage
import turns

HERE = Path(__file__).resolve().parent
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NEEDED = 18  # the oldest Node that will do
COMING = 25  # seconds that a browser without a window gets to come to the page. One that hasn't by then mostly never will, though it runs
OPENING = 20  # seconds that a browser may take to open the page
OLD, MOST = 14 * 86400, 600 * 2**20  # what the folder keeps: seconds, bytes
FRESH = 3600  # seconds: what is so new may belong to a scene that is only just being written
SMALLS = 3000  # small pictures of what a module has, see switcher.py
STAYING, IDLE = 3, 120  # so many browsers without a window, of all agents together, may wait for their next picture, and so many seconds. To start one takes three seconds
FOLDERS = 4 + STAYING  # so many can be there at once, for each needs a folder of its own: four can draw while others wait
ROOM = 4 * 2**30  # bytes of memory that have to be free for it, for such a browser has 600 MB
LOOKS = 2  # so often it looks whether it is still wanted, in seconds
HEARS = 5  # seconds in which one that waited has to say that it has heard of the next picture
BUSY = {1: "nobody is logged in", 2: "something fills the whole screen", 3: "a game is running", 4: "a presentation is running"}


def server(folder):
    """What to start: Node.js, or without it, and through Wine, the same page through our own Python"""
    path = shutil.which("node")
    try:
        number = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL).stdout.strip() if path else ""
        if number and int(number.lstrip("v").split(".")[0]) >= NEEDED:
            return [path, str(HERE.parent / "previewer" / "server.mjs"), str(folder)]
    except (OSError, ValueError, subprocess.SubprocessError):
        pass  # one that does not work
    return [sys.executable, str(HERE / "pageserver.py"), str(folder)]


def in_the_way():
    """Why no browser window may open now, or "". A window that is open already and waits for the page is in nobody's way"""
    if sys.platform != "win32" or os.environ.get("AURORA_OPENS"):
        return ""
    state = ctypes.c_int(0)
    try:
        return BUSY.get(state.value, "") if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 else ""
    except (AttributeError, OSError):
        return ""


class Memory(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("used", ctypes.c_uint32), *((name, ctypes.c_uint64) for name in ("all", "free", "all_paged", "free_paged", "all_virtual", "free_virtual", "more"))]


def roomy():
    """Whether so much memory is free that a browser may wait in it, also beside a game"""
    now = Memory(length=ctypes.sizeof(Memory))
    try:
        return bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(now))) and now.free >= ROOM
    except (AttributeError, OSError):  # not Windows
        return False


def seen_in(folder):
    """{name: when it was written and how large it is} of the files in a folder. Windows tells that along with the names, so none of them is opened"""
    out = {}
    with contextlib.suppress(FileNotFoundError), os.scandir(folder) as there:
        for one in there:
            with contextlib.suppress(FileNotFoundError):  # another server tidies, too
                out |= {one.name: one.stat()} if one.is_file() else {}
    return out


class Named:
    """What each scene and each model names, so that nobody opens a thousand files to find out what is still needed: that took longer than to draw a preview. It is read once for each state of a file"""
    def __init__(self, folder):
        self.folder, self.path, self.used = folder, folder / "named.json", {}
        try:
            self.known = {name: row for name, row in json.loads(self.path.read_text("utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            self.known = {}

    def of(self, name, about, read):
        """name: scenes/NAME or models/NAME, about: of seen_in, read: gives a list of lists, or None for what may not be kept"""
        mark = [about.st_mtime_ns, about.st_size]
        if (row := self.known.get(name)) and row[0] == mark:
            self.used[name] = row
            return row[1]
        said = read(self.folder / name)
        if said is not None:
            self.used[name] = [mark, said]
        return said

    def scene(self, name, about):
        """-> [pictures of tags, pictures, sounds, models]"""
        rows = []

        def read(path):
            data = path.read_bytes()
            rows[:] = [[one.decode() for one in dict.fromkeys(re.findall(what, data))] for what in (rb'"shot": "([\w-]+)"', rb'(?:pictures/|"card": ")(\w+\.\w+)', rb"sounds/(\w+\.\w+)", rb"models/(\w+)\.glb")]
            return None if rows[0] else rows  # the user may set other tags, and neither its time nor its size has to be another then
        return self.of(f"scenes/{name}", about, read) or rows

    def model(self, name, about):
        """-> the pictures that it needs"""
        return self.of(f"models/{name}", about, lambda path: None if (names := stage.named_in(path)) is None else sorted(names)) or []

    def keep(self):
        if self.used != self.known:
            with contextlib.suppress(OSError):  # then they are read once more
                stage.keep(self.path, json.dumps(self.used), same=False)


def tidy(folder, old=OLD, most=MOST):
    """Takes away the scenes nobody looked at for two weeks, the oldest beyond a limit, and every model and picture that no scene needs any more"""
    there = {name: seen_in(folder / name) for name in ("scenes", "models", "pictures", "shots", "sounds", "things", "albums", "switch")}
    now, size, used, named = time.time(), 0, set(), Named(folder)

    def goes(path, fresh=-1):
        with contextlib.suppress(OSError):  # somebody reads it, or another server was quicker
            if now - path.stat().st_mtime > fresh:  # else somebody has taken it for a new scene just now
                path.unlink()

    def takes(kind, names):
        nonlocal size
        for name in {*names} - used:
            used.add(name)
            size += there[kind][name].st_size if name in there[kind] else 0
    for scene, about in sorted(((name, about) for name, about in there["scenes"].items() if name.endswith(".json")), key=lambda one: -one[1].st_mtime):
        if now - about.st_mtime > old or size > most:
            goes(folder / "scenes" / scene)
            continue
        shots, pictures, sounds, models = named.scene(scene, about)
        used |= {f"{name}.jpg" for name in (scene.removesuffix(".json"), *shots)}
        takes("pictures", pictures)  # a portrait, or something that has only a picture
        takes("sounds", sounds)
        for model in models:
            if (file := f"{model}.glb") in used or file not in there["models"]:
                continue
            used |= {file, f"{model}.json"}
            size += there["models"][file].st_size
            takes("pictures", named.model(file, there["models"][file]))
    for name, _ in sorted(((name, about) for name, about in there["switch"].items() if name.endswith(".jpg")), key=lambda one: -one[1].st_mtime)[SMALLS:]:
        goes(folder / "switch" / name)
    for name, about in there["models"].items():
        if name.endswith(".glb") and name not in used and now - about.st_mtime <= FRESH:
            used |= {*named.model(name, about)}
    named.keep()
    used |= {f"{name.split('.')[0].removesuffix('_m')}.json" for name in used & there["pictures"].keys()}  # what is known of a picture, see stage.Pictures. Without that the picture is made anew
    for kind in ("scenes", "models", "pictures", "shots", "sounds", "things", "albums"):
        for name, about in there[kind].items():
            if name not in used and now - about.st_mtime > FRESH and (kind != "scenes" or name.endswith(".partial")):
                goes(folder / kind / name, FRESH)


def opened(url):
    """Shows a page in the user's own browser. On Linux xdg-open knows which one that is. If AURORA_OPENS names a file, a window waits there for the address and shows the page itself: nothing opens"""
    if path := os.environ.get("AURORA_OPENS"):
        try:
            stage.keep(Path(path), url, same=False)
        except OSError:
            return False
        return True
    if outside.here() and (path := outside.which("xdg-open")):
        outside.begin([path, url])
        return True
    return webbrowser.open(url)


def on_windows():
    """The browser of this computer that can draw without a window, or None"""
    places = [os.path.expandvars(rf"%{root}%\{path}") for path in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe") for root in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
    return next((p for p in places if os.path.isfile(p)), None) or next(filter(None, map(shutil.which, ("chromium", "chromium-browser", "google-chrome", "microsoft-edge"))), None)


def tied(process):
    """It ends with this program, whatever happens to that. Keep what this returns"""
    with contextlib.suppress(Exception):  # not on Windows
        import win32api
        import win32job
        job = win32job.CreateJobObject(None, "")
        limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        limits["BasicLimitInformation"]["LimitFlags"] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
        win32job.AssignProcessToJobObject(job, win32api.OpenProcess(0x0101, False, process.pid))
        return job


def folders(folder):
    """Those for browsers without a window"""
    return [folder / "hidden", *(folder / f"hidden_{n}" for n in range(2, FOLDERS + 1))]


def free(folder):
    """The folder for a browser without a window: the first that no other one has. The browser of another agent may be drawing just now"""
    every = folders(folder)
    for one in every:
        try:
            (one / "lockfile").unlink(missing_ok=True)  # Chrome and Edge keep it open for as long as they run, and so Windows doesn't let it go
            return one
        except OSError:
            continue
    return every[0]


def hidden(url, folder, gently=False):
    """A browser without any window, which draws the page only for the agent's picture. None if there is none that can. gently: the graphics card is needed elsewhere. End it with gone()"""
    path = on_windows()
    linux = None if path or not outside.here() else outside.which(*outside.BROWSERS)
    if not path and not linux:
        return None
    own = free(folder)
    call = [path or linux, "--headless=new", "--mute-audio", "--no-first-run", "--disable-extensions", "--window-size=1280,860",
            f"--user-data-dir={outside.name_of(own) if linux else own}", *(("--use-angle=swiftshader", "--enable-unsafe-swiftshader") if gently else ()), url]
    if linux:
        return outside.Program(call, most=120)
    program = subprocess.Popen(call, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    program.job = tied(program)  # one left behind by a server that broke off would keep its folder for good
    program.stays = bool(program.job) and not gently and own in folders(folder)[:STAYING]  # whether it may wait for the next picture
    return program


def gone(program, seconds=10):
    """Ends a browser without a window, and waits until it is gone: until then it has its folder, and the next one that wants this ends at once"""
    program.kill()
    with contextlib.suppress(subprocess.TimeoutExpired):
        program.wait(seconds)


class Browser:
    """heard: is called with what the user writes on the page, and whether they said yes to what is shown"""
    def __init__(self, folder, heard=lambda words, yes, scene: None, opens=opened, window=None):
        self.folder, self.heard, self.opens, self.window = Path(folder), heard, opens, window  # window: that of our own toolset, see nextdoor.py. If it is open, the page appears in there
        self.server, self.url, self.pages, self.opened, self.scene, self.since = None, "", 0, 0.0, "", float("-inf")  # since: when the page had drawn this scene. Until then the one before it is still seen
        self.said = queue.Queue()  # what the page answers, as long as somebody waits for it
        self.turn = threading.RLock()  # who shows something: a step of the agent, or the thread that follows the building
        self.captured = lambda what: None  # what a hidden page took for the phone
        self.clicked = lambda ask, answer, words: None  # which button of the question ask() the user pressed
        self.question = None  # the one that lies there, see ask()
        self.switches, self.switched = lambda: [], []  # the switches of what the user can turn on, see offers.py, and those that the pages have
        self.wants, self.pictured, self.showing = lambda what: None, lambda scene, path: None, lambda: None  # for the list of all there is: the page asks for something, has drawn a scene, is about to show one
        self.cameras, self.camera_counts = 0, False  # hidden pages that only take pictures, and whether they are somebody who looks: then the user has only the phone
        self.came = False  # whether the browser without a window that draws just now has reached the page
        self.waiting, self.used = None, 0.0  # the one that has drawn a picture and stays for the next, and since when
        self.answered, self.news = set(), ""  # scenes to which the user has said something, and one that the page only told of

    @property
    def runs(self):
        return bool(self.server and self.server.poll() is None)

    @property
    def is_open(self):
        """Also while the browser is still opening it: then it begins with the newest"""
        return self.runs and (self.pages > 0 or time.time() - self.opened < OPENING)

    @property
    def watched(self):
        """Whether a page is open that somebody can see"""
        return self.pages > (self.cameras if self.camera_counts else 0)

    @property
    def on_page(self):
        """The scene that the page shows, or {}"""
        return self.about(self.scene)

    def about(self, scene):
        """A scene as the page reads it, or {}"""
        try:
            return json.loads(flags.file_of(self.folder, scene).read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def start(self):
        if self.server and self.server.poll() is None:
            return
        self.leaves()  # its page belongs to the server that has ended
        self.folder.mkdir(parents=True, exist_ok=True)
        tidy(self.folder)
        self.url, self.pages = "", 0
        findindex.write(Path(self.folder) / "find")  # for the search bar of the page
        self.server = subprocess.Popen(server(self.folder), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW,
                                       env=os.environ | {"AURORA_PYTHON": sys.executable})  # with it the page of Node.js asks dictation.py
        ready = threading.Event()
        threading.Thread(target=self.listen, args=(self.server, ready), daemon=True).start()
        if not ready.wait(15):
            self.close()
            raise RuntimeError("The preview page didn't start")
        self.switched = []
        self.switch()

    def listen(self, server, ready):
        """Hears all that the page says, until it ends. Whatever goes wrong with one click, the next one is heard: a page whose buttons do nothing looks like any other"""
        for line in server.stdout:
            try:
                what = json.loads(line)
            except ValueError:
                continue
            try:
                self.hears(what, ready)
            except Exception as err:
                print(f"The preview page said something that could not be done: {type(err).__name__}: {err}", file=sys.stderr)
                if "said" in what or "answer" in what:
                    with contextlib.suppress(Exception):
                        self.says(f"That could not be kept just now ({err}). Press it once more." if isinstance(err, OSError) else "Something went wrong with that. Tell your agent in the chat.")

    def hears(self, what, ready):
        """One thing that the page says"""
        if "ready" in what:
            self.url = what["ready"]
            ready.set()
        elif "pages" in what:
            self.cameras = what.get("cameras", 0)
            self.pages = what["pages"] + (self.cameras if self.camera_counts else 0)
            return
        elif "came" in what:
            self.came = self.came or what.get("scene", self.scene) == self.scene  # one that came for the picture before this one says nothing about whether it hears of this one
            return
        elif "wants" in what:
            self.wants(what["wants"])
            return
        elif "captured" in what:
            self.captured(what["captured"])
            return
        elif "answer" in what:  # a button of the question that lies over the page
            self.clicked(what.get("ask", ""), what["answer"], what.get("said", ""))
            return
        elif "said" in what:
            self.answered.add(what.get("scene", ""))
            self.heard(what["said"], what.get("yes", False), what.get("scene", ""))
        elif "flags" in what:  # the user has put numbers on things
            flags.changed(self.folder, what.get("scene", ""), flags=flags.clean(what["flags"]))
        elif "picture" in what and what.get("scene") == self.news:  # the user went from the open question to what is built meanwhile
            self.scene, self.news = self.news, ""
        if ("picture" in what or "trouble" in what) and what.get("scene") == self.scene:
            self.since = min(self.since, time.monotonic())
        self.said.put(what)
        if "picture" in what:
            with contextlib.suppress(OSError, ValueError, KeyError):  # nothing depends on a small picture
                self.pictured(what.get("scene", ""), Path(what["picture"]))

    def tell(self, **what):
        self.server.stdin.write(json.dumps(colortext.shown(what)).encode() + b"\n")
        self.server.stdin.flush()

    def show(self, scene, seconds=25, how="browser", picture=True):
        """Shows a scene -> (the page's own picture of it or None, what to say about it). how: "browser" opens it by itself, "address" only tells where it is, "off" only draws the
        picture for the agent, "" shows it only on a page that is open. picture: false if nobody needs one"""
        with self.turn:
            shot, said = self.shown(scene, seconds, how, picture)
            if how == "off" and picture and not shot and not self.pages:  # now and then the unseen browser never comes to the page, and nobody is there to open it
                shot, said = self.shown(scene, seconds, how, picture)
            return shot, said

    def shown(self, scene, seconds, how, picture):
        self.start()
        while not self.said.empty():
            self.said.get_nowait()
        self.since = self.since if self.scene == scene else float("inf")
        self.scene, said, why, unseen = scene, "", "", None
        flat, self.came = self.as_it_is(scene) if picture else None, False
        if self.waiting and (self.pages or self.waiting.poll() is not None):
            self.leaves()
        there = self.waiting if picture and not flat and how else None
        self.tell(show=scene, **({"seen": True} if self.waiting and not there else {}))  # seen: nobody needs a picture of it
        self.showing()

        def begin():
            self.came = False
            return hidden(f"{self.url}?unseen", self.folder, gently=bool(why))
        if self.pages:
            self.in_toolset(how)
        else:
            why, said = self.comes(how)
            if why and there:  # it draws with the graphics card
                self.leaves()
                there = None
            if picture and not flat and (said or how == "off"):
                unseen = there or begin()
            if not unseen and (said or how in ("off", "")):
                return flat, said
        if flat or not picture:
            return flat, said
        shot, trouble = self.drawn(scene, seconds, begin, unseen)
        return shot, " ".join(filter(None, (said, trouble)))

    def in_toolset(self, how):
        """The page comes to the front in the window of our own toolset, if that is open -> whether it is"""
        return bool(how in ("browser", "address") and self.window and self.window.shows(self.url, lambda home: self.tell(frame=home)))

    def comes(self, how):
        """Opens the page for the user, if they like that -> (why it doesn't open, what to tell them about it). how: as for show"""
        if self.in_toolset(how):
            self.opened = time.time()
            return "", ""
        why = in_the_way() if how == "browser" else ""
        if how == "browser" and not why and time.time() - self.opened > OPENING:  # else it is just opening
            self.opened = time.time()
            if not self.opens(self.url):
                why = "no browser is set as the usual one"
        return why, f"The page did not open by itself{f': {why}' if why else ''}. Tell the user its address: {self.url}" if why or how == "address" else ""

    def ask(self, question, how=""):
        """A question with buttons lies over each page until it is answered, see held.py. question: {"id", "title", "text", "answers": [[key, words]], "words": what may be written, or ""}, None takes it
        away. how: as for show, if the page shall open for it -> what to tell the user about the page"""
        with self.turn:
            if question and how in ("browser", "address"):
                self.start()
            self.question = question
            if self.runs:
                self.tell(ask=question)
                if question and self.pages:
                    self.in_toolset(how)
            return self.comes(how)[1] if question and self.runs and not self.pages and how else ""

    def switch(self):
        """The pages get the switches as they stand now, if something has changed"""
        if self.runs and (now := self.switches()) != self.switched:
            self.switched = now
            self.tell(switches=now)

    def as_it_is(self, scene):
        """The file of a scene that is a picture itself, such as a loading screen: nobody has to draw it. Several are put below each other. None for any other"""
        files = [self.folder / part["picture"] for part in self.about(scene).get("read") or () if part.get("picture")]
        if len(files) < 2:
            return files[0] if files else None
        pages = []
        for file in files[:8]:
            with Image.open(file) as page:
                pages.append(page.convert("RGB"))
        whole = Image.new("RGB", (max(page.width for page in pages), sum(page.height + 6 for page in pages) - 6), "#17191f")
        for n, page in enumerate(pages):
            whole.paste(page, (0, sum(one.height + 6 for one in pages[:n])))
        (shots := self.folder / "shots").mkdir(exist_ok=True)
        stage.saved(whole, shots / f"{scene}-all.jpg", "JPEG", quality=88)
        return shots / f"{scene}-all.jpg"

    def leaves(self):
        """The browser that waits for the next picture ends"""
        waiting, self.waiting = self.waiting, None
        if waiting:
            gone(waiting)

    def waits(self, unseen):
        """The browser that has just drawn stays for a while: most of what a preview took was to start one. Its page draws nothing meanwhile, so it stays beside a game, too: in a minute it needs half a second of the processor, and to start one takes three to six"""
        self.used = time.monotonic()
        if self.waiting is unseen:
            return
        self.waiting = unseen
        needless = lambda: self.pages or time.monotonic() - self.used > IDLE or not roomy()

        def watch():
            while self.waiting is unseen:
                time.sleep(LOOKS)
                if needless() and self.turn.acquire(blocking=False):  # else it draws just now
                    try:
                        over = self.waiting is unseen and needless()
                        self.waiting = None if over else self.waiting
                    finally:
                        self.turn.release()
                    if over:
                        gone(unseen)  # nobody waits for that: the next one has another folder
        threading.Thread(target=watch, daemon=True).start()

    def drawn(self, scene, seconds, begin, unseen=None):
        """Waits for the page's picture -> (its file or None, what went wrong). unseen: the browser that nobody sees and that draws it, begin: starts one. This happens here once nobody draws it any
        more: the user closed the page meanwhile, the browser ended at once, as that of another agent took the same folder in the same moment, or it runs and never comes to the page"""
        begun, shot = time.time(), None
        until, seen, more = begun + seconds, 0, 3  # seen: when a page was open last
        try:
            while (now := time.time()) < until:
                seen = now if self.pages else seen
                alone = unseen.poll() is not None if unseen else seen and now - seen > 1  # one that is loaded again is back within a second
                try:
                    what = self.said.get(timeout=min(until - now, 0.2))
                except queue.Empty:
                    stuck = unseen and not alone and more and not self.came and now - begun > (HEARS if unseen is self.waiting else COMING)  # one that came is only slow: it keeps its time
                    if stuck:
                        gone(unseen)
                    if (alone or stuck) and unseen and unseen is self.waiting:
                        self.waiting = None
                    if alone or stuck:
                        unseen, more, begun = more and begin(), more - 1, time.time()
                        if not unseen:
                            break
                    continue
                if what.get("scene") == scene and "picture" in what:
                    shot = Path(what["picture"])
                    return shot, ""
                if what.get("scene") == scene and "trouble" in what:
                    return None, f"The page can't show it: {what['trouble'][:300]}"
        finally:
            if unseen and shot and getattr(unseen, "stays", False) is True:
                self.waits(unseen)
            elif unseen:
                self.waiting = None if unseen is self.waiting else self.waiting
                gone(unseen)
        return None, "The page has not drawn it yet." if self.pages else f"The page is not open. Its address: {self.url}"

    def follow(self, scene):
        """What was just built, on a page that is open. A question that the user has not answered there stays, and the page only says that there is news"""
        with self.turn:
            if not self.is_open:
                return
            if self.scene not in self.answered and self.on_page.get("state") in ("preview", "sounds"):
                self.news = scene
                self.tell(news=scene)
            else:
                self.scene, self.since = scene, self.since if self.scene == scene else float("inf")
                self.tell(show=scene, live=True)

    def says(self, words):
        """A line on a page that is open"""
        if self.is_open:
            self.tell(notice=words)

    def made(self, scene, where="", area=""):
        """The page says that it is no preview any more, and in which file it is, without a new picture for anybody. area: the file name that a new one got"""
        if not flags.changed(self.folder, scene, state="made", where=where, **({"area": area} if area else {})):
            return  # it was tidied away
        if self.pages and self.scene == scene and self.server and self.server.poll() is None:
            self.tell(show=scene)

    def asked(self, one):
        """What the user asked for goes from the row of a preview into its scenes, for the pages read those. The row comes after the picture, so a page that is open hears of it -> [the scenes where it is new]"""
        new = [scene for scene in dict.fromkeys((one["scene"], *one.get("scenes", ()))) if scene and self.about(scene).get("asked", []) != one["asked"] and flags.changed(self.folder, scene, newest=False, asked=one["asked"])]
        for scene in new if self.runs else ():
            self.tell(asked=scene)
        return new

    def unmade(self, scene):
        """It was taken back: a preview again, of which nothing is made"""
        if flags.changed(self.folder, scene, state="preview", where="") and self.pages and self.scene == scene and self.runs:
            self.tell(show=scene)

    def answer(self, seconds, ends=lambda: False):
        """Waits for what the user says on the page -> (words, said yes), or None. ends: nobody waits any longer"""
        until = time.time() + seconds
        while (left := until - time.time()) > 0 and not ends():
            try:
                what = self.said.get(timeout=min(left, 1))
            except queue.Empty:
                if not self.server or self.server.poll() is not None:
                    return None
                continue
            if "said" in what:
                return what["said"], what.get("yes", False)
        return None

    def close(self):
        self.leaves()
        if self.server and self.server.poll() is None:
            try:
                self.server.stdin.close()  # that ends it
                self.server.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                self.server.kill()
        self.server = None


class Recipes:
    """What it takes to make each preview, so that nobody sends it twice. In a file: the user may come back to one tomorrow, and another server of theirs, for another agent, writes into the same one"""
    def __init__(self, path, most=60):
        self.path, self.most, self.now = Path(path), most, 0  # now: the number of a wish that goes on
        self.told = lambda one: None  # is called with a preview whose list of what was asked for is new
        self.turn = threading.RLock()  # a click comes from the thread that listens to the page
        self.name = f"{os.getpid()}-{id(self)}"  # which server this is

    def all(self, sure=False):
        """sure: for whoever writes it afterwards. A list that is there and can't be read is no empty one: all previews of all servers were gone after that"""
        for left in range(300 if sure else 20, -1, -1):
            try:
                return json.loads(self.path.read_text("utf-8"))
            except FileNotFoundError:
                return []
            except (OSError, ValueError) as err:  # another server writes it at this very moment, or somebody looks through all files
                if left:
                    time.sleep(0.01)
                elif sure and isinstance(err, OSError):
                    raise OSError(f"The list of all previews, {self.path.name}, is held by another program. Nothing was changed") from err
                elif sure:  # it was damaged long ago, for each server writes it whole: it is put aside, and a new one begins
                    self.path.replace(self.path.with_suffix(".damaged"))
        return []

    @contextlib.contextmanager
    def alone(self):
        """One after another, whoever it is, also another server -> the file that says so"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.turn, self.path.with_suffix(".lock").open("a+b") as file:
            for _ in range(100):
                try:
                    turns.lock(file)
                    break
                except OSError:
                    time.sleep(0.02)
            yield file

    @contextlib.contextmanager
    def changed(self):
        """The rows, to be changed in place, and written when it ends. One after another: else the last one to write would undo what the others wrote meanwhile"""
        with self.alone():
            rows = self.all(sure=True)
            yield rows
            stage.keep(self.path, json.dumps(rows, ensure_ascii=False), same=False, tries=300)  # a click of the user may hang on it

    def next(self):
        """The number for a new one. While it is being drawn it stands in no row yet, and another server that begins one meanwhile must not get the same: its own would push this one out"""
        if self.now:
            return self.now
        with self.alone():
            top, note = max((one["number"] for one in self.all(sure=True)), default=0), self.path.with_suffix(".numbers")
            try:
                given = {int(number): whose for number, whose in json.loads(note.read_text("utf-8")).items() if int(number) > top}
            except (OSError, ValueError, AttributeError):
                given = {}
            number = next(one for one in range(top + 1, top + len(given) + 2) if given.get(one, self.name) == self.name)
            if given.get(number) != self.name:
                stage.keep(note, json.dumps({**given, number: self.name}), same=False)
        return number

    def add(self, number, scene, title, steps, scenes=(), wish="", asked=(), module=""):
        """steps: [[a tool, what it is called with]]. scenes: all that show it. A wish that has more steps now keeps its number, but a yes was only for what it had then. wish: what the user said,
        if it is known. All that they said to this one stays with it. asked: what they asked for, and what of it is there, see demands.ticks. module: for which one it was shown, "" for any"""
        with self.changed() as rows:
            said = next((one.get("wishes", []) for one in rows if one["number"] == number), []) if number else []
            said = [*dict.fromkeys([*said, *([wish] if wish else [])])] if number else []
            one = {"number": number, "scene": scene, "title": title, "steps": steps, "when": round(time.time()), **({"module": str(module)} if module else {"by": self.name}),
                   **({"scenes": [*scenes]} if scenes else {}), **({"wishes": said} if said else {}), **({"asked": [*asked]} if asked else {})}
            rows[:] = [*(row for row in rows if row["number"] != number), one][-self.most:]
        if one.get("asked"):
            self.told(one)

    def agree(self, number, words="", own=False):
        """The user said yes to this one. own: with a click of their own, or typed where a program saw it. Else an agent says so"""
        self.note(number, yes=words or "yes", **({"own": True} if own else {}))

    def note(self, number, **what):
        """Writes down what became of it: done, so many of its steps are made, or made, all of them"""
        with self.changed() as rows:
            for one in rows:
                if one["number"] == number:
                    one |= what
        if "asked" in what and (one := self.get(number)):
            self.told(one)

    def call_off(self, its=lambda module: True):
        """The user wants something else: a yes to what is not made yet counts no longer -> the numbers of those. its: whether a module is the one that they mean. What belongs to none counts as well: one
        question too many does less harm than something made that they didn't want any more"""
        with self.changed() as rows:
            gone = [one for one in rows if one.get("yes") and not one.get("made") and (not one.get("module") or its(one["module"]))]
            for one in gone:
                one |= {"yes": "", "own": False}
        return [one["number"] for one in gone]

    def get(self, number=0, scene="", module=None):
        """The one with this number or scene, or the last one. None if there is none. module: the last one that was shown for this one, or by this server while none was open"""
        found = [one for one in self.all() if (scene in (one["scene"], *one.get("scenes", ())) if scene else one["number"] == number if number else
                                               module is None or (one["module"] == module if one.get("module") else one.get("by", self.name) == self.name))]
        return found[-1] if found else None
