"""Who may work now: a few big tasks and a few small ones at the same time on this computer, however many sessions and agents there are.

How many, and how much of the processor each may use, is in limits.ini in the project's folder. The line is the same for everything that works in this project,
also in its other git worktrees. A place is held by a lock on a file, so a program that crashed or was closed keeps nobody waiting."""
import configparser
import ctypes
import os
import re
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

import progress

try:
    import msvcrt

    def lock(file):
        """OSError if somebody else has it"""
        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
except ImportError:  # the checks can also run with the Python of Linux
    import fcntl

    def lock(file):
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)

HOME = Path(__file__).resolve().parent.parent
BIG, SMALL, MODEL, CARD = "big tasks", "small tasks", "local model", "graphics card"  # CARD: what needs most of its memory for a while, such as a model that speaks
WITHIN = "AURORA_TURN"  # set for programs that were started within a turn: they are part of it
LIMITED = "AURORA_PERCENT"  # how much of the whole processor it and all that it starts may use together, since Windows itself only tells the innermost limit
LATER, NO_WINDOW = 0x4000, getattr(subprocess, "CREATE_NO_WINDOW", 0)  # LATER: what the user does comes first
mine = threading.local()
GAMES = re.compile(r"\\(?:steamapps\\common|epic games|gog games|gog galaxy\\games|xboxgames|riot games)\\")
NO_GAME = re.compile(r"\\(?:neverwinter nights|wallpaper_engine|steamworks shared|blender|launcher|epic online services)\\")  # they lie there, too: the toolset, and what runs all day
WINDOWS_ERRS = re.compile(r"\\appdata\\|\\(?:microsoft vs code|discord|windows)\\")  # Windows takes an editor or a chat for a game, too, and those run all day
NO_PLAY = re.compile(r"\\(?:microsoft vs code|discord|google\\chrome|chromium|microsoft\\edge|mozilla firefox|brave-browser|vivaldi|opera[^\\]*|videolan|mpc-hc[^\\]*|obs-studio|microsoft office)\\|^[a-z]:\\windows\\")  # what fills the screen, too, and is no game: a film, a page, an editor
filled = set()  # programs that filled the whole screen since this one runs. Whoever looks into a chat for a moment still plays
seen_game = [-1e9, ""]  # when it was asked, and the answer


class Limits(NamedTuple):
    at_once: int
    percent: int  # of the whole processor, for each. 0: no limit


PUSH = "check before a push"  # one big task that somebody waits for. Beside a game it is as slow as all others
VOICE = "voice input"  # what somebody says is written down. They sit there and wait for it, so it stands in no line with the others
USUAL = {BIG: Limits(2, 25), SMALL: Limits(3, 5), MODEL: Limits(1, 50), CARD: Limits(1, 25), PUSH: Limits(1, 50), VOICE: Limits(2, 50)}


def main_folder(home=HOME):
    """The project's folder. For a git worktree the one that it belongs to: they share one line"""
    try:
        found = re.match(r"gitdir: (.+?)[/\\]\.git[/\\]worktrees[/\\]", (home / ".git").read_text("utf-8"))
    except OSError:  # a folder, as usual, or there is no git
        found = None
    return Path(found[1]) if found else home


def ini_now():
    ini, main = configparser.ConfigParser(inline_comment_prefixes=(";", "#"), interpolation=None), main_folder()
    for file in dict.fromkeys([HOME / "limits.ini", main / "limits.ini", main / "limits.local.ini"]):
        try:
            ini.read(file, "utf-8-sig")
        except (configparser.Error, UnicodeDecodeError) as err:
            print(f"{file.name} can't be read, so it doesn't count: {str(err).splitlines()[0]}", file=sys.stderr)
    return ini


def limits(kind):
    """What limits.ini says now. A number that makes no sense counts as the usual one"""
    ini, usual = ini_now(), USUAL[kind]

    def number(name, usual, low, high):
        found = re.fullmatch(r"(\d{1,6})\s*%?", ini.get(kind, name, fallback="").strip())
        return max(low, min(high, int(found[1]))) if found else usual
    return Limits(number("at once", usual.at_once, 1, 64), number("processor percent", usual.percent, 0, 100))


@contextmanager
def door(folder):
    """One at a time looks at the line and changes it"""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "door").open("a+b") as file:
        for _ in range(3000):
            try:
                lock(file)
                break
            except OSError:
                time.sleep(0.01)
        else:
            raise TimeoutError(f"{folder} stays locked")
        yield


def line(folder):
    """The tickets that somebody holds, the first in line first. Those of programs that are gone are thrown away. Only behind the door"""
    out = []
    for ticket in sorted(folder.glob("*.ticket")):
        try:
            with ticket.open("r+b") as file:
                lock(file)
            ticket.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            out.append(ticket)
    return out


@contextmanager
def turn(kind, who, say=None, patience=3600):
    """Waits until there is a place, first come, first served. -> seconds in line. Within a turn no second one is needed. TimeoutError after so many seconds"""
    if os.environ.get(WITHIN) or getattr(mine, "turn", False):
        yield 0
        return
    folder, began, told = main_folder() / "aurora_mcp" / "agent_data" / "turns" / kind.replace(" ", "_"), time.monotonic(), False
    with door(folder):
        number = max([int(ticket.name[:8]) for ticket in line(folder)], default=0) + 1
        ticket = folder / f"{number:08}_{re.sub(r'[^A-Za-z0-9]+', '-', who).strip('-')[:40]}.ticket"
        held = ticket.open("a+b")
        lock(held)
    try:
        while True:
            with door(folder):
                before = line(folder)
            before = before[:before.index(ticket)]
            if len(before) < limits(kind).at_once:
                break
            names = ", ".join(one.stem[9:] for one in before)
            if time.monotonic() - began > patience:
                raise TimeoutError(f"This computer is busy with other {kind}: {names}. Nothing was started. Try again in a few minutes")
            if not told:
                (say or progress.say)(f"Waiting for a place. In front: {names}")
            told = True
            time.sleep(0.5)
        mine.turn = True
        yield time.monotonic() - began
    finally:
        mine.turn = False
        held.close()
        try:
            ticket.unlink()
        except OSError:  # somebody is just looking at it, and throws it away
            pass


def others(kind):
    """Who has a place of this kind just now, or waits for one -> their names"""
    folder = main_folder() / "aurora_mcp" / "agent_data" / "turns" / kind.replace(" ", "_")
    if not folder.is_dir():
        return []
    with door(folder):
        return [ticket.stem[9:] for ticket in line(folder)]


# ---- a game that runs ----------------------------------------------------------------------------------------------------
class Entry(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("usage", ctypes.c_uint32), ("pid", ctypes.c_uint32), ("heap", ctypes.c_void_p), ("module", ctypes.c_uint32), ("threads", ctypes.c_uint32), ("parent", ctypes.c_uint32),
                ("base", ctypes.c_long), ("flags", ctypes.c_uint32), ("name", ctypes.c_wchar * 260)]


def programs():
    """[(name, path or "")] of all that runs, in lower case. [] where that can't be asked"""
    if not hasattr(ctypes, "WinDLL"):
        return []
    api, handle, out = ctypes.WinDLL("kernel32"), ctypes.c_void_p, []
    api.CreateToolhelp32Snapshot.restype = api.OpenProcess.restype = handle
    api.Process32FirstW.argtypes = api.Process32NextW.argtypes = [handle, ctypes.POINTER(Entry)]
    api.CloseHandle.argtypes, api.OpenProcess.argtypes = [handle], [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    api.QueryFullProcessImageNameW.argtypes = [handle, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    snap, one, text = api.CreateToolhelp32Snapshot(2, 0), Entry(), ctypes.create_unicode_buffer(1024)
    one.size = ctypes.sizeof(Entry)
    more = api.Process32FirstW(snap, ctypes.byref(one))
    while more:
        path, long = "", ctypes.c_uint32(1024)
        if program := api.OpenProcess(0x1000, False, one.pid):  # only to ask for its path
            path = text.value if api.QueryFullProcessImageNameW(program, 0, text, ctypes.byref(long)) else ""
            api.CloseHandle(program)
        out.append((one.name.lower(), path.lower()))
        more = api.Process32NextW(snap, ctypes.byref(one))
    api.CloseHandle(snap)
    return out


def known_to_windows():
    """The programs that Windows has recognized as games, by their paths in lower case: one that somebody builds or got without a shop lies in no folder of a shop. It is only read"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore\Children") as those:
            names, out = [winreg.EnumKey(those, n) for n in range(winreg.QueryInfoKey(those)[0])], set()
            for name in names:
                try:
                    with winreg.OpenKey(those, name) as one:
                        out.add(str(winreg.QueryValueEx(one, "MatchedExeFullPath")[0]).lower())
                except OSError:
                    continue
    except (ImportError, OSError):
        return set()
    return {path for path in out if not NO_GAME.search(path) and not WINDOWS_ERRS.search(path)}


def fill_the_screen():
    """{path in lower case} of the programs of which a window without a frame fills a whole screen, as games do. Only asked where Windows says that something does. It is only read"""
    state, out = ctypes.c_int(), set()
    if not hasattr(ctypes, "WinDLL") or ctypes.WinDLL("shell32").SHQueryUserNotificationState(ctypes.byref(state)) or state.value not in (2, 3):  # busy, or drawing on all of the screen
        return out
    user, api, look, handle, long = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("dwmapi"), ctypes.c_void_p, ctypes.c_long
    each = ctypes.WINFUNCTYPE(ctypes.c_int, handle, handle)
    user.MonitorFromWindow.restype = api.OpenProcess.restype = handle
    user.EnumWindows.argtypes, user.IsWindowVisible.argtypes, user.IsIconic.argtypes = [each, handle], [handle], [handle]
    user.GetWindowLongW.argtypes, user.GetWindowRect.argtypes, user.MonitorFromWindow.argtypes = [handle, ctypes.c_int], [handle, handle], [handle, ctypes.c_uint32]
    user.GetMonitorInfoW.argtypes, user.GetWindowThreadProcessId.argtypes, look.DwmGetWindowAttribute.argtypes = [handle, handle], [handle, handle], [handle, ctypes.c_uint32, handle, ctypes.c_uint32]
    api.OpenProcess.argtypes, api.CloseHandle.argtypes, api.QueryFullProcessImageNameW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32], [handle], [handle, ctypes.c_uint32, ctypes.c_wchar_p, handle]

    def seen(window, _):
        hidden, here, screen, pid = ctypes.c_int(), (long * 4)(), (long * 10)(40), ctypes.c_uint32()  # screen: its size, where it lies, the same without the bar of Windows, what it is
        if not user.IsWindowVisible(window) or user.IsIconic(window) or user.GetWindowLongW(window, -16) & 0xC00000 == 0xC00000 or user.GetWindowLongW(window, -20) & 0x80800A0:  # with a title, or a sheet over all that clicks go through
            return 1
        look.DwmGetWindowAttribute(window, 14, ctypes.byref(hidden), 4)
        user.GetWindowRect(window, here)
        user.GetMonitorInfoW(user.MonitorFromWindow(window, 2), screen)
        if hidden.value or [*here] != screen[1:5]:
            return 1
        user.GetWindowThreadProcessId(window, ctypes.byref(pid))
        if program := api.OpenProcess(0x1000, False, pid.value):  # only to ask for its path
            size, text = ctypes.c_uint32(1024), ctypes.create_unicode_buffer(1024)
            if api.QueryFullProcessImageNameW(program, 0, text, ctypes.byref(size)):
                out.add(text.value.lower())
            api.CloseHandle(program)
        return 1

    user.EnumWindows(each(seen), None)
    return out


def game():
    """The game that runs now, also in a window, or "": Neverwinter Nights, one from a folder where shops put games, one that Windows knows as a game, one that filled the screen, or one that the user named in limits.ini. Programs of this
    tool are none"""
    if time.monotonic() - seen_game[0] > 3:
        named = {name.strip().lower() for name in ini_now().get("games", "also", fallback="").split(",")} - {""}
        filled.update(path for path in fill_the_screen() if not NO_GAME.search(path) and not NO_PLAY.search(path) and not path.startswith(str(HOME).lower()))
        known = known_to_windows() | filled
        seen_game[:] = time.monotonic(), next((name for name, path in programs() if name == "nwmain.exe" or name in named or path in known or GAMES.search(path) and not NO_GAME.search(path)), "")
    return seen_game[1]


def quiet():
    """Whether nobody has a place or waits for one: for what is only done while nothing else is in work"""
    if os.environ.get(WITHIN):
        return True
    for kind in USUAL:
        folder = main_folder() / "aurora_mcp" / "agent_data" / "turns" / kind.replace(" ", "_")
        if folder.is_dir() and any(folder.glob("*.ticket")):
            with door(folder):
                if line(folder):
                    return False
    return True


class Rate(ctypes.Structure):
    _fields_ = [("flags", ctypes.c_uint32), ("rate", ctypes.c_uint32)]


def innermost():
    """The limit of the job that this program is in, in percent, or 0. Windows counts it as a part of the one around that job"""
    api, there = ctypes.WinDLL("kernel32"), Rate()
    api.QueryInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    return there.rate / 100 if api.QueryInformationJobObject(None, 15, ctypes.byref(there), ctypes.sizeof(there), None) and there.flags & 5 == 5 else 0


def limited():
    """How much of the whole processor this program may use already, in percent, or 0"""
    return float(os.environ.get(LIMITED) or (innermost() if hasattr(ctypes, "WinDLL") else 0))


def cap(process, percent):
    """This program and all that it starts from now on together use no more of the processor. None: the one that runs this. A quarter within a quarter would be a sixteenth. So a limit that is as low
    already stays alone, and a lower one is set as the part of it that it is. -> whether there is one: not through Wine"""
    if not percent or percent >= 100 or not hasattr(ctypes, "WinDLL"):
        return False
    if (there := limited()) and percent >= there:
        return True
    api, handle = ctypes.WinDLL("kernel32"), ctypes.c_void_p
    api.CreateJobObjectW.restype = api.GetCurrentProcess.restype = handle
    api.CreateJobObjectW.argtypes, api.CloseHandle.argtypes = [handle, ctypes.c_wchar_p], [handle]
    api.SetInformationJobObject.argtypes, api.AssignProcessToJobObject.argtypes = [handle, ctypes.c_int, handle, ctypes.c_uint32], [handle, handle]
    job = api.CreateJobObjectW(None, None)
    rate = Rate(1 | 4, round(percent * 10_000 / (there or 100)))  # on, and never above it
    good = api.SetInformationJobObject(job, 15, ctypes.byref(rate), ctypes.sizeof(rate)) and api.AssignProcessToJobObject(job, int(process._handle) if process else api.GetCurrentProcess())
    api.CloseHandle(job)  # it lasts as long as a program is in it
    if good and not process:
        os.environ[LIMITED] = f"{percent:g}"  # for all that it starts
    return bool(good)


def beside(percent):
    """How a program is started that shall not be in the user's way: within its limit, or at low priority if it has none. Both together starve it: Windows puts what has a low priority on the small cores
    alone, and waits there for whoever fills them, however idle the large ones are"""
    return NO_WINDOW | (LATER if NO_WINDOW and not percent else 0)


def inside(env=None):
    """The environment for what is started within a turn"""
    return {**(os.environ if env is None else env), WITHIN: "1"}


def run(command, who, timeout=900, folder=None, kind=BIG, patience=600, around=None):
    """Like subprocess.run with its output as text, in its turn and within its limit. Its time only counts from when it begins. waited: its seconds in line. around: what only this program finds in its environment"""
    percent = limits(kind).percent
    with turn(kind, who, patience=patience) as waited:
        progress.say(who)
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                              creationflags=beside(percent), env=inside() | ({LIMITED: f"{min(percent, limited() or percent):g}"} if percent else {}) | (around or {}), cwd=folder) as process:
            cap(process, percent)
            try:
                out, err = process.communicate(timeout=timeout)
            except BaseException:
                process.kill()
                raise
    done = subprocess.CompletedProcess(command, process.returncode, out, err)
    done.waited = waited
    return done


def run_there(command, who, timeout, folder, kind=BIG, patience=600):
    """The same for a program of Linux, when this runs through Wine: it gets its turn. Wine can't limit it"""
    import outside
    with turn(kind, who, patience=patience) as waited:
        done = outside.run(command, timeout, folder)
    done.waited = waited
    return done
