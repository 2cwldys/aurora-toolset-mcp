"""The user's own Neverwinter Nights, started with a module, as Test Module does it in the toolset. A window comes up in front of all that they do: so only a button that they pressed starts it, or their yes to an
agent, each time anew. Nothing of the game is changed, and nobody closes it but they themselves."""
import json
import os
import subprocess
import sys
from pathlib import Path

import find_game  # before nwn.environ
import hakbox
import outside
import turns
from nwn import environ

WAYS = {"play": "+TestNewModule", "choose": "+LoadNewModule"}  # the first takes the first one of their characters, the second lets them choose. https://nwn.wiki/x/BYBTC
PROGRAMS = {"windows": ("win32/nwmain.exe",), "linux": ("linux-x86/nwmain-linux", "linux-arm64/nwmain-linux", "win32/nwmain.exe"), "mac": ("macos/nwmain.app/Contents/MacOS/nwmain",)}
APART = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)


def program():
    """The game itself, or None. Which one of this folder fits says the computer"""
    try:
        folder = Path(environ.get_install_directory()) / "bin"
    except OSError:
        return None
    return next((folder / one for one in PROGRAMS["linux" if outside.here() else "mac" if sys.platform == "darwin" else "windows"] if (folder / one).is_file()), None)


def usual():
    """Where the game looks for the user's folder by itself"""
    try:
        return (find_game.documents() if sys.platform == "win32" and not outside.here() else Path.home() / ("Documents" if sys.platform == "darwin" else ".local/share")) / "Neverwinter Nights"
    except OSError:
        return None


def command(name, how, home=None):
    """What is started. name: the module's, without .mod. home: another folder than the user's own for all that the game reads and writes, see gametour.py"""
    if told := os.environ.get("AURORA_GAME"):  # another program, for tests
        first = json.loads(told)
    elif os.environ.get("AURORA_TRIAL") or os.environ.get("AURORA_PREVIEW") == "address":
        raise ValueError("In a trial no game is started.")
    elif not (found := program()):
        raise ValueError(f"The game isn't here: no {PROGRAMS['windows'][0].rpartition('/')[2]} in the folder that is known. setup finds it, or its folder stands in settings.txt.")
    else:
        first = [str(found)]
    home, linux = Path(home or environ.get_user_directory()), outside.here() and not first[0].endswith(".exe")
    apart = [] if (own := usual()) and own.is_dir() and own.resolve() == home.resolve() else ["-userdirectory", outside.name_of(home) if linux else str(home)]
    return [outside.name_of(first[0]) if linux else first[0], *first[1:], WAYS[how], name, *apart]


def about():
    """What the window has to know before somebody presses the button"""
    return {"there": bool(os.environ.get("AURORA_GAME") or program()), "runs": runs()}


def runs():
    """Whether it is open already. A second one would find the module's files in the hands of the first"""
    return not os.environ.get("AURORA_GAME") and any(name.startswith("nwmain") for name, _ in turns.programs())


def missing(haks):
    """Those of its haks without which the game doesn't let anybody in"""
    return [hak for hak in haks if not hakbox.hak_path(hak).is_file()]


def why_not(name, haks):
    """What stands in the way of it, or "" """
    if runs():
        return f"The game is open already. There: New Game > Other Modules > {name}. Whoever is in that module goes back to the main menu first, and then sees it as it is now."
    gone = missing(haks)
    return f"The game would let nobody in, because these haks of {name} aren't there: {', '.join(gone)}. Put them into its folder hak, or take them out of the module." if gone else ""


def starts(name, how):
    """-> what was done, in words"""
    call = command(name, how)
    if outside.here() and sys.platform == "win32" and not call[0].endswith(".exe"):
        outside.begin(call)
    else:
        subprocess.Popen(call, cwd=Path(call[0]).parent if Path(call[0]).is_file() else None, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=APART)
    return f"The game starts with {name}. {'It takes the first one of your characters.' if how == 'play' else 'There you choose a character.'}"
