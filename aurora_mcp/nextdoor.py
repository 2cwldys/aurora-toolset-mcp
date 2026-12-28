"""Two servers of this folder at work on one module: the one behind the window of our own toolset (toolset/), and that of an agent. Each has the copy open for itself, and saves after each step.

    with alone(module): ...         nobody else of us reads or writes the file meanwhile
    leave(data, module, before, now, words)     beside each save: what was done, and to which state of the file it belongs
    left(data, module, since, now)              what was done from one state to the other, or None if somebody wrote in between who left no word: the Aurora toolset, Moonglow
    Window(folder)                  that window, if it is open: it shows what an agent shows, by the same page as in a browser, and says which module it has

So whoever comes second reads the module anew before their next step, and one row of undo holds what both have done, see byfiles.py. Engine."""
import contextlib
import http.client
import json
import os
import random
import re
import socket
import time
from pathlib import Path

import stage
import turns

KEPT = 60    # words for each module
WAIT = 30    # seconds for the lock. It is only held while the file is read or written
SOON = 0.8   # seconds for an answer of the window of our toolset, if this server is that of an agent: it may have fallen, and another program has its address
SURE = 30    # for the server that this window has started itself: it is there, and only the computer is slow
QUIET = 3    # so often it may be too slow, and is asked again nevertheless
ADDRESS = re.compile(r"http://(127\.0\.0\.1:(\d{1,5}))(/[\w-]{10,60}/)", re.A)
GONE_WITH_IT = getattr(os, "O_TEMPORARY", 0)  # Windows removes the file as soon as nobody has it open, also if a program falls


@contextlib.contextmanager
def alone(module):
    """The lock lies beside the module. Windows lets go of it if the program that holds it falls"""
    path, until = Path(f"{module}.lock"), time.monotonic() + WAIT
    while True:
        file = None
        try:
            file = os.fdopen(os.open(path, os.O_CREAT | os.O_RDWR | GONE_WITH_IT), "r+b")
            turns.lock(file)
            if GONE_WITH_IT or os.fstat(file.fileno()).st_ino == path.stat().st_ino:
                break
            raise OSError("somebody took it away with their last step")
        except OSError as err:
            if file:
                file.close()
            if time.monotonic() > until:
                raise RuntimeError(f"another program of ours has held {path.name} for {WAIT} seconds ({err})") from err
            time.sleep(random.uniform(0.002, 0.02))
    try:
        yield
    finally:
        if not GONE_WITH_IT:
            path.unlink(missing_ok=True)
        file.close()


# ---- a word beside each save -----------------------------------------------------------------
def words_of(data, module):
    return Path(data) / "written" / f"{Path(module).stem.lower()}.json"


def state_of(path):
    """Another one as soon as somebody has written the file, None if there is none. While a new file takes the place of the old one, Windows says for a moment that there is none, too: so it is asked again"""
    for wait in 0, 0.005, 0.01, 0.02:
        time.sleep(wait)
        with contextlib.suppress(OSError):
            return (about := path.stat()).st_mtime_ns, about.st_size
    return None


def told(path, module):
    """[[the state of the file before, and after, the words]], the newest last. Somebody else may be writing them anew just now, and until they are done nobody may read them"""
    try:
        said = json.loads(stage.patient(lambda: path.read_text("utf-8")))
        return said["steps"] if said["module"] == str(module).lower() else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def leave(data, module, before, now, words):
    """Said before the file takes its place, so nobody finds it without its words. If it never does, they fit no file, and nobody hears them"""
    path = words_of(data, module)
    with contextlib.suppress(OSError):  # then the other one asks the user, as after any program that we don't know
        path.parent.mkdir(parents=True, exist_ok=True)
        stage.keep(path, json.dumps({"module": str(module).lower(), "steps": [*told(path, module), [before, now, words]][-KEPT:]}, ensure_ascii=False), same=False)


def left(data, module, since, now):
    """[words], the oldest first. A state is the time and the size of the file, so an old word never speaks for what somebody else has written"""
    came, at, out = {tuple(after or ()): (tuple(before or ()), words) for before, after, words in told(words_of(data, module), module)}, tuple(now or ()), []
    since = tuple(since or ())
    while at != since:
        if at not in came or len(out) > KEPT:
            return None
        at, words = came[at]
        out.insert(0, words)
    return [*dict.fromkeys(out)]  # a step that saves twice is said once


# ---- the window ------------------------------------------------------------------------------
def nobody(port):
    """Whether nobody is at this port of our own computer. Windows lets a caller wait for a second before it says so, but whoever gets the port for themselves knows it at once. It is given back, and nothing listens there meanwhile"""
    if not (alone_there := getattr(socket, "SO_EXCLUSIVEADDRUSE", None)):
        return False  # elsewhere a caller hears it at once
    with socket.socket() as place:
        try:
            place.setsockopt(socket.SOL_SOCKET, alone_there, 1)
            place.bind(("127.0.0.1", port))
        except (OSError, OverflowError):
            return False
    return True


class Window:
    """folder() -> the folder for what is known on this computer"""
    def __init__(self, folder):
        self.folder, self.gone, self.quiet = folder, "", 0

    @property
    def file(self):
        return Path(self.folder()) / "toolset_open.json"

    def asked(self, what, **given):
        """Its answer, or {} if it isn't there. One that fell has left its address behind, and is asked only once. One that is slow once is there nevertheless: what somebody said is never lost for that"""
        try:
            address = json.loads(self.file.read_text("utf-8"))["address"]
        except (OSError, ValueError, KeyError, TypeError):
            return {}
        if address == self.gone or not (found := ADDRESS.fullmatch(address)):
            return {}
        if nobody(int(found[2])):
            self.gone = address
            return {}
        line = http.client.HTTPConnection("127.0.0.1", int(found[2]), timeout=SURE if os.environ.get("AURORA_HAND") == "1" else SOON)
        try:
            line.request("POST", f"{found[3]}{what}", json.dumps(given).encode(), {"Content-Type": "application/json", "Origin": f"http://{found[1]}"})
            answer = json.loads(line.getresponse().read())
            self.quiet = 0
            return answer | {"home": f"http://{found[1]}"} if isinstance(answer, dict) else {}
        except (OSError, ValueError, http.client.HTTPException) as err:
            self.quiet += 1
            if not isinstance(err, TimeoutError) or self.quiet >= QUIET:
                self.gone = address
            return {}
        finally:
            line.close()

    def has(self, module):
        """Whether it works on this module, or on the copy of it"""
        name = lambda path: Path(path).stem.lower().removesuffix("_agent")
        return self.file.exists() and bool(there := self.asked("there").get("module")) and name(there) == name(module)

    def shows(self, url, may):
        """An agent's preview page, there instead of in a browser. may(home): lets that window show it in a frame -> whether it does"""
        if not self.file.exists() or not (home := self.asked("there").get("home")):
            return False
        may(home)
        return self.asked("show", url=url, own=os.environ.get("AURORA_HAND") == "1").get("shown") is True  # own: that window has asked for it itself, without an agent
