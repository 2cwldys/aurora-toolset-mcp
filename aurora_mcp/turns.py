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
BIG, SMALL, MODEL = "big tasks", "small tasks", "local model"
WITHIN = "AURORA_TURN"  # set for programs that were started within a turn: they are part of it
LATER, NO_WINDOW = 0x4000, getattr(subprocess, "CREATE_NO_WINDOW", 0)  # LATER: what the user does comes first
mine = threading.local()


class Limits(NamedTuple):
    at_once: int
    percent: int  # of the whole processor, for each. 0: no limit


USUAL = {BIG: Limits(2, 25), SMALL: Limits(3, 5), MODEL: Limits(1, 50)}


def main_folder(home=HOME):
    """The project's folder. For a git worktree the one that it belongs to: they share one line"""
    try:
        found = re.match(r"gitdir: (.+?)[/\\]\.git[/\\]worktrees[/\\]", (home / ".git").read_text("utf-8"))
    except OSError:  # a folder, as usual, or there is no git
        found = None
    return Path(found[1]) if found else home


def limits(kind):
    """What limits.ini says now. A number that makes no sense counts as the usual one"""
    ini, usual, main = configparser.ConfigParser(inline_comment_prefixes=(";", "#"), interpolation=None), USUAL[kind], main_folder()
    for file in dict.fromkeys([HOME / "limits.ini", main / "limits.ini", main / "limits.local.ini"]):
        try:
            ini.read(file, "utf-8-sig")
        except (configparser.Error, UnicodeDecodeError) as err:
            print(f"{file.name} can't be read, so it doesn't count: {str(err).splitlines()[0]}", file=sys.stderr)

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
            if say and not told:
                say(f"Waiting for a place. In front: {names}")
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


class Rate(ctypes.Structure):
    _fields_ = [("flags", ctypes.c_uint32), ("rate", ctypes.c_uint32)]


def cap(process, percent):
    """This program and all that it starts from now on together use no more of the processor. None: the one that runs this. -> whether it worked: not through Wine"""
    if not percent or percent >= 100 or not hasattr(ctypes, "WinDLL"):
        return False
    api, handle = ctypes.WinDLL("kernel32"), ctypes.c_void_p
    api.CreateJobObjectW.restype = api.GetCurrentProcess.restype = handle
    api.CreateJobObjectW.argtypes, api.CloseHandle.argtypes = [handle, ctypes.c_wchar_p], [handle]
    api.SetInformationJobObject.argtypes, api.AssignProcessToJobObject.argtypes = [handle, ctypes.c_int, handle, ctypes.c_uint32], [handle, handle]
    job = api.CreateJobObjectW(None, None)
    rate = Rate(1 | 4, percent * 100)  # on, and never above it
    good = api.SetInformationJobObject(job, 15, ctypes.byref(rate), ctypes.sizeof(rate)) and api.AssignProcessToJobObject(job, int(process._handle) if process else api.GetCurrentProcess())
    api.CloseHandle(job)  # it lasts as long as a program is in it
    return bool(good)


def inside(env=None):
    """The environment for what is started within a turn"""
    return {**(os.environ if env is None else env), WITHIN: "1"}


def run(command, who, timeout=900, folder=None, kind=BIG, patience=600):
    """Like subprocess.run with its output as text, in its turn and within its limit. Its time only counts from when it begins. waited: its seconds in line"""
    with turn(kind, who, patience=patience) as waited:
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                              creationflags=NO_WINDOW | (LATER if NO_WINDOW else 0), env=inside(), cwd=folder) as process:
            cap(process, limits(kind).percent)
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
