"""A Blender of our own, without a window: starts it when a step needs one, speaks with it through rust-blender-mcp, and ends it afterwards.

    with blender.at_work("sculpts a chest") as own:
        said = own.python("bpy.ops.mesh.primitive_cube_add(); len(D.objects)")
        own.call("file", action="export", path=str(target))

It waits in the line as a big task and keeps to limits.ini. Between two steps it stays open and does nothing, so only the first one waits for its start. It ends after a few minutes without work,
with this program however that ends, and as soon as a game runs. A Blender that the user has open is never asked, changed or closed: each call names the number of our own."""
import atexit
import base64
import ctypes
import json
import os
import queue
import re
import shutil
import struct
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import outside
import progress
import turns

TRIES = 3  # to start it: the bridge sometimes looks for its line to Blender a moment too early
OLDEST = 4, 2  # the first Blender that the bridge can work in
IDLE = 120  # seconds without work after which it ends. It starts within two
START = 120
HELLO = 60  # for its bridge to answer at all. While a virus scanner takes most of the processor, 20 weren't enough
MISSING = "Nothing was changed. Simple things need no Blender: make_thing makes them from a sentence."
HOW = {"Blender": "Blender isn't installed on this computer. Ask the user to install it from blender.org, or to set BLENDER_PATH to its blender.exe, and then try again. ",
       "bridge": "The bridge to Blender, rust-blender-mcp, isn't installed on this computer. Ask the user to run these two once, and then try again: npm install -g @el4cteo/rust-blender-mcp   and   "
                 "rust-blender-mcp install. "}
OLD = "The Blender on this computer is {}, and 4.2 is the oldest that this can work with. Ask the user to install a newer one from blender.org: both can stay side by side. "
OWN = ("BMCP_CONNECT", "BMCP_TOKEN", "BMCP_TCP_LISTEN", "BMCP_READ_ONLY", "BMCP_SKETCHFAB_TOKEN", "BMCP_POLYPIZZA_KEY")  # what the user has set for their own Blender doesn't count for ours
one = None  # the Blender that is open now
door = threading.RLock()


class Stopped(ValueError):
    """It ended in the middle of a step"""


# ---- where they are ------------------------------------------------------------------------------------------------------------
def number_of(path):
    """(5, 3) of "Blender 5.3/blender.exe", or () if its folder doesn't say it"""
    return tuple(int(n) for n in re.findall(r"\d+", Path(path).parent.name)[:2])


def newest(folders):
    """The Blender with the highest number in some folders, "Blender 5.3/blender.exe", or None"""
    return max((exe for folder in folders if folder.is_dir() for exe in folder.glob("[Bb]lender*/blender.exe")), key=number_of, default=None)


def program(env=os.environ):
    """The user's blender.exe, or None"""
    if (named := env.get("BLENDER_PATH", "").strip('" ')) and Path(named).is_file():
        return Path(named)
    homes = [Path(env[name]) for name in ("ProgramFiles", "ProgramW6432") if env.get(name)]
    if env.get("LOCALAPPDATA"):
        own = Path(env["LOCALAPPDATA"], "Programs")
        homes += [own, *(own.glob("[Bb]lender*") if own.is_dir() else ())]
    found = newest([folder for home in homes for folder in (home, home / "Blender Foundation")])
    others = [Path(env[name], "Steam", "steamapps", "common", "Blender", "blender.exe") for name in ("ProgramFiles(x86)", "ProgramFiles") if env.get(name)]
    return found or next((path for path in others if path.is_file()), None) or shutil.which("blender.exe", path=env.get("PATH"))


def bridge(env=os.environ):
    """The user's rust-blender-mcp.exe, or None"""
    places = [Path(env[name], *rest) for name, rest in (("LOCALAPPDATA", ("rust-blender-mcp", "bin")), ("USERPROFILE", (".cargo", "bin"))) if env.get(name)]
    if env.get("APPDATA"):
        places += [path.parent for path in Path(env["APPDATA"], "npm", "node_modules", "@el4cteo").glob("**/rust-blender-mcp.exe")]
    return next((path / "rust-blender-mcp.exe" for path in places if (path / "rust-blender-mcp.exe").is_file()), None) or shutil.which("rust-blender-mcp.exe", path=env.get("PATH"))


def there():
    """-> (blender.exe, the bridge). ValueError in plain words if one is missing"""
    if outside.here():
        raise ValueError("On Linux this server can't work with Blender yet. " + MISSING)
    found = {"Blender": program(), "bridge": bridge()}
    if lost := [HOW[name] for name, path in found.items() if not path]:
        raise ValueError("".join(lost) + MISSING)
    if (number := number_of(found["Blender"])) and number < OLDEST:
        raise ValueError(OLD.format(".".join(map(str, number))) + MISSING)
    return found["Blender"], found["bridge"]


def not_now():
    """Why no Blender may work now, or "" """
    game = turns.game()
    return f"A game runs ({game}), and nothing heavy works beside it. Nothing was changed. Try again when the user has closed it." if game else ""


def bound(process):
    """Ties a program and all that it starts to this one: they end together, however this one ends. -> what to close to end them, or None"""
    if not hasattr(ctypes, "WinDLL"):
        return None
    api, handle = ctypes.WinDLL("kernel32"), ctypes.c_void_p
    api.CreateJobObjectW.restype, api.CreateJobObjectW.argtypes, api.CloseHandle.argtypes = handle, [handle, ctypes.c_wchar_p], [handle]
    api.SetInformationJobObject.argtypes, api.AssignProcessToJobObject.argtypes = [handle, ctypes.c_int, handle, ctypes.c_uint32], [handle, handle]
    job, rules = api.CreateJobObjectW(None, None), ctypes.create_string_buffer(144 if ctypes.sizeof(handle) == 8 else 112)
    struct.pack_into("<I", rules, 16, 0x2000)  # end all of them with the last handle
    if api.SetInformationJobObject(job, 9, rules, len(rules)) and api.AssignProcessToJobObject(job, int(process._handle)):
        return lambda: api.CloseHandle(job)
    api.CloseHandle(job)
    return None


# ---- one of our own --------------------------------------------------------------------------------------------------------------
class Blender:
    def __init__(self, command, env=None):
        """command: the bridge, which speaks MCP over its input and output"""
        self.asked, self.lines, self.used, self.why, self.pid, self.busy = 0, queue.Queue(), time.monotonic(), "", None, False
        percent = turns.limits(turns.BIG).percent
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, creationflags=turns.beside(percent))
        self.end_all = bound(self.process)
        turns.cap(self.process, percent)
        threading.Thread(target=self.listen, daemon=True).start()
        try:
            self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "aurora", "version": "1"}}, HELLO)
            self.tell("notifications/initialized", {})
            said = self.call("session", START, action="launch", headless=True, factory_startup=True)[0]
            found = re.search(r"pid\D{0,4}(\d+)", said)
            if not found:
                raise ValueError(f"Blender started, but its number is missing in the answer: {said[:200]}")
            self.pid = int(found[1])
        except BaseException:
            self.close()
            raise

    def listen(self):
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def tell(self, method, params, **more):
        try:
            self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params, **more}).encode() + b"\n")
            self.process.stdin.flush()
        except (OSError, ValueError):
            raise self.stopped() from None

    def stopped(self):
        self.close()
        return Stopped(self.why or "Blender ended in the middle of the step. Nothing was changed. Try the same step again: a new one starts by itself.")

    def ask(self, method, params, seconds):
        self.asked += 1
        number, until = self.asked, time.monotonic() + seconds
        self.tell(method, params, id=number)
        while True:
            try:
                line = self.lines.get(timeout=max(0.01, until - time.monotonic()))
            except queue.Empty:
                self.why = f"Blender didn't answer within {seconds} seconds, so it was ended. Nothing was changed. Make the step smaller: fewer pieces, or less round ones."
                raise self.stopped() from None
            if line is None:
                raise self.stopped()
            try:
                answer = json.loads(line)
            except ValueError:
                continue
            if answer.get("id") == number and "method" not in answer:
                if "error" in answer:
                    raise ValueError(f"Blender: {answer['error'].get('message', answer['error'])}")
                return answer["result"]

    def call(self, tool, seconds=120, **given):
        """One tool of the bridge -> (what it says, [its pictures as bytes]). ValueError with its own words if it refuses"""
        if self.pid and tool != "session":
            given["instance"] = self.pid
        self.busy = True
        try:
            result = self.ask("tools/call", {"name": tool, "arguments": given}, seconds)
        finally:
            self.busy, self.used = False, time.monotonic()
        text = "\n".join(one["text"] for one in result.get("content", ()) if one.get("type") == "text")
        if result.get("isError"):
            raise ValueError(text)
        return text, [base64.b64decode(one["data"]) for one in result.get("content", ()) if one.get("type") == "image"]

    def python(self, code, seconds=120, most=60000):
        """Runs Python in it, all or nothing -> what it says with the value of the last line. The bridge's own guard stands in front of it: no files, no other programs"""
        return self.call("exec", seconds + 10, code=code, timeout_s=seconds, max_output=most)[0]

    def alive(self):
        return self.process.poll() is None

    def close(self):
        """Ends it, and the bridge"""
        try:
            self.process.stdin.close()
        except OSError:
            pass
        if self.end_all:
            self.end_all()
            self.end_all = None
        elif self.alive():
            self.process.kill()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            pass
        if self.pid and os.environ.get("LOCALAPPDATA"):  # its entry in the list of the bridge: a later Blender may get the same number, and nobody would answer there
            Path(os.environ["LOCALAPPDATA"], "rust-blender-mcp", "instances", f"{self.pid}.json").unlink(missing_ok=True)


# ---- when it may work ------------------------------------------------------------------------------------------------------------
def watch(own):
    """Ends it when nobody needs it any more, or a game starts"""
    while own.alive():
        time.sleep(3)
        if game := not_now():
            own.why = game
            own.close()
        elif not own.busy and time.monotonic() - own.used > IDLE:
            with door:
                if not own.busy and time.monotonic() - own.used > IDLE:
                    own.close()


def begun():
    program_, bridge_ = there()
    progress.say("Blender starts, without a window")
    env = {name: value for name, value in turns.inside().items() if name not in OWN} | {"BLENDER_PATH": str(program_), "BMCP_EXEC": "guarded", "BMCP_FACTORY_STARTUP": "true"}
    for number in range(1, TRIES + 1):
        try:
            own = Blender([str(bridge_)], env)
            break
        except (ValueError, OSError) as err:
            if why := not_now():
                raise Stopped(why) from None
            if number < TRIES:
                time.sleep(0.5)
                continue
            fault = str(err).splitlines()[0]  # a fault of the installation: the user has to know which program it was
        raise ValueError(f"Blender doesn't start: {fault} It was {program_}, and 4.2 is the oldest that works. Ask the user to start it once by hand, and to run "
                         f"rust-blender-mcp doctor, which looks for the fault. {MISSING}") from None
    threading.Thread(target=watch, args=(own,), daemon=True).start()
    return own


@contextmanager
def at_work(who):
    """Our Blender for one step, in its turn. ValueError in plain words if there is none, or a game runs. Two steps never have it at the same time"""
    global one
    if why := not_now():
        raise ValueError(why)
    there()
    with turns.turn(turns.BIG, who), door:
        if one is None or not one.alive():
            one = begun()
        one.used = time.monotonic()
        yield one
        one.used = time.monotonic()


def end():
    """When a wish is done and nobody needs it soon"""
    global one
    with door:
        if one:
            one.close()
        one = None


atexit.register(end)
