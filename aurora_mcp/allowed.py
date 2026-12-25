"""Where the agent may go. Always: the toolset's own windows, this project with its submodules, tools and workspace, the user's Neverwinter Nights folder, and the
game's folder for reading. Any other folder, and the internet, only after the user said yes. The question goes to the user and past the model, and permissions.txt keeps
the answer: git ignores that file, the user may change it, and the agent has no tool for it."""
import os
import re
from pathlib import Path

import find_game  # noqa: F401  before nwn.environ
from nwn import environ

HOME = Path(__file__).resolve().parent.parent
FILE, WORKSPACE, TEMP = HOME / "permissions.txt", HOME / "workspace", HOME / "aurora_mcp" / "agent_data" / "temp"
HEAD = """# Folders the Aurora agent may use besides this project, the toolset, the game and your Neverwinter Nights folder.
# One in each line: read is for opening files there, write is for saving there, too. Delete a line to take it back.
# Only you change this file, or your answer when the agent asks. Examples:
#   read  D:\\my models
#   write D:\\my modules
# It may look for free sounds on the internet (only the words it looks for go out) with this line, without the #:
#   online free sounds
# and look up a fault of the toolset that it doesn't know, in the public lists of the game's makers and players (only the fault's own message goes out), with this one:
#   online toolset faults
# It may start a server for your module on Linux, which downloads that server and opens a port for players, with this one:
#   start game server
"""
once: set[tuple[str, bool]] = set()  # what the user allowed for now only
ONLINE = {"sounds": "online free sounds", "faults": "online toolset faults", "server": "start game server"}  # the lines that allow the internet, each only for that
# a whole text that is the full name of a file or folder: C:\\..., \\\\server\\..., ~/... A comment in a script, //text, is none
FULL = re.compile(r"\s*[\"']?(?:[A-Za-z]:[\\/]|\\\\|//[\w.$-]+/[\w.$-]+|~(?:[\\/]|$))[^\n\r]{0,500}\s*")


class NotAllowed(PermissionError):
    pass


def real(path):
    """The place itself: without .., links, short names and different ways to write it"""
    text = os.path.realpath(os.path.expanduser(str(path).strip().strip("\"'")))
    if text.startswith("\\\\?\\"):
        text = "\\\\" + text[8:] if text.startswith("\\\\?\\UNC\\") else text[4:]
    return Path(os.path.normcase(text))


def place(text):
    """Where a named file is. A name alone, such as "hut.glb", means the workspace"""
    text = os.path.expanduser(str(text).strip().strip("\"'"))
    return Path(text) if os.path.isabs(text) else WORKSPACE / re.sub(r"^(\.[\\/])?workspace[\\/]", "", text)


def inside(path, folder):
    return path == folder or folder in path.parents


def always():
    """[(folder, may it also be written to)] that need no question"""
    out = [(HOME, True)]
    for name in ("HD0", "MODULES", "HAK", "TLK", "OVERRIDE", "PORTRAITS", "MUSIC", "AMBIENT", "MOVIES", "DEVELOPMENT", "PATCH"):  # nwn.ini may put them anywhere
        try:
            out.append((environ.resolve_alias(getattr(environ.Alias, name)), True))
        except (AttributeError, KeyError, ValueError, OSError):
            pass
    try:
        out.append((environ.get_install_directory(), False))
    except (ValueError, OSError):
        pass
    if exe := os.environ.get("AURORA_TOOLSET"):
        out.append((Path(exe).parent, False))
    return [(real(folder), write) for folder, write in out if folder and len(Path(folder).parts) > 1]  # never a whole drive


def lines_of():
    """What stands in the user's file, without its comments"""
    try:
        data = FILE.read_bytes()
    except OSError:
        return []
    lines = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace").splitlines()  # Notepad can save both
    return [line for line in lines if not line.lstrip().startswith("#")]


def may_go_online(what="sounds"):
    return (ONLINE[what], False) in once or any(re.sub(r"[\s:=]+", " ", line).strip().lower() == ONLINE[what] for line in lines_of())


def go_online(always_so=False, what="sounds"):
    """After the user's own yes, never before: for this one search, or from now on"""
    if not always_so:
        once.add((ONLINE[what], False))
        return
    started()
    with FILE.open("a", encoding="utf-8") as file:
        file.write(f"{ONLINE[what]}\n")


def stay_offline(user_said_no=False, what="sounds"):
    """The yes for one search ends with it"""
    once.discard((ONLINE[what], False))
    once.difference_update({(f"no {what}", False)} if not user_said_no else ())
    once.update({(f"no {what}", False)} if user_said_no else ())


def online(what="sounds"):
    """Everything that wants to go to the internet goes through here first"""
    if (f"no {what}", False) in once:
        raise NotAllowed("The user just said no to the internet, so nothing went out. Go on with " + ("sounds of the game or those made here" if what == "sounds" else "what is known here")
                         + ", and don't ask for it again now.")
    if not may_go_online(what):
        raise NotAllowed(f"The agent may not look on the internet, and it did not. Ask the user: they can add this line to {FILE}: {ONLINE[what]}\nOnly the user changes that file, never you.")


def granted():
    """[(folder, may it also be written to)] from the user's file"""
    found = [re.fullmatch(r"\s*(read|write)\s*[:=]?\s+[\"']?(.+?)[\"']?\s*", line, re.I) for line in lines_of()]
    return [(real(m[2]), m[1].lower() == "write") for m in found if m and FULL.fullmatch(m[2])]


def may(path, write=False):
    path = real(place(path))
    if (str(path), True) in once or not write and (str(path), False) in once or path == real(FILE) and not write:
        return True
    if path == real(FILE):
        return False
    return any(inside(path, folder) and (also or not write) for folder, also in [*always(), *granted()])


def folder_of(path):
    """What "always" stands for: the folder of a file, or the folder itself"""
    path = Path(os.path.realpath(place(path)))
    return path if path.is_dir() else path.parent


def allow(path, write=False, always_so=False):
    """After the user's own yes, never before: for this file now, or for its folder from now on"""
    if not always_so:
        once.add((str(real(place(path))), write))
        return
    started()
    with FILE.open("a", encoding="utf-8") as file:
        file.write(f"{'write' if write else 'read'} {folder_of(path)}\n")


def started():
    """The workspace, and the file with its explanation, so that the user finds both"""
    WORKSPACE.mkdir(exist_ok=True)
    if not FILE.exists():
        FILE.write_text(HEAD, "utf-8")


def opened(path, write=False):
    """The path, if the agent may go there. Everything that somebody names goes through here before it is opened"""
    if not may(path, write):
        raise NotAllowed(f"{path} is outside of what the agent may {'write to' if write else 'open'}. Nothing was {'written' if write else 'opened'}. It may use its own "
                         f"project, the game and the user's Neverwinter Nights folder. Ask the user: they can put the file into {WORKSPACE}, or add this line to "
                         f"{FILE}: {'write' if write else 'read'} {folder_of(path)}\nOnly the user changes that file, never you.")
    return place(path)


def file(text):
    """The file that a text names, if it is one and the agent may open it, or None"""
    try:
        there = place(text).is_file()
    except (OSError, ValueError):  # a text that can't be a name
        return None
    return opened(text) if there else None


def named_in(value):
    """All full paths among the arguments of a tool, however deep they are"""
    if isinstance(value, str):
        return [value.strip().strip("\"'")] if FULL.fullmatch(value) else []
    if isinstance(value, dict):
        return [path for one in value.values() for path in named_in(one)]
    return [path for one in value for path in named_in(one)] if isinstance(value, (list, tuple, set)) else []


def question_online(words, what="sounds"):
    """For the user, in plain words"""
    if what == "server":
        return ("The Aurora agent wants to start a server for your module on this computer. The first time that downloads the game's server and NWNX with Docker (about 300 MB), and it opens a port "
                "for players. Is that all right?")
    if what == "faults":
        return ("The Aurora agent wants to look up a fault of the toolset on the internet, in the public lists of the game's makers and players (github.com/Beamdog/nwn-issues, nwn.wiki, "
                "forums.beamdog.com). Only the fault's own message and words such as \"start location\" go out, nothing about you or your module. Is that all right?")
    return (f"The Aurora agent wants to look for free sounds on the internet (openverse.org, freesound.org, wikimedia.org). Only these words go out: {words!r}, nothing about you or "
            "your module. Is that all right?")


def question(paths, write):
    """For the user, in plain words"""
    several = len(paths) > 1
    return (f"The Aurora agent wants to {'save to' if write else 'open'} {'; '.join(paths[:6])}{' ...' if len(paths) > 6 else ''}. "
            f"{'They are' if several else 'It is'} outside its project and your Neverwinter Nights folders. Is that all right?")


