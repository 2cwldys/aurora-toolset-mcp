"""Where the agent may go. Always: the toolset's own windows, this project with its submodules, tools and workspace, the user's Neverwinter Nights folder, and the
game's folder for reading. Any other folder, and the internet, only after the user said yes. The question goes to the user and past the model, and permissions.txt keeps
the answer: git ignores that file, the user may change it, and the agent has no tool for it."""
import glob
import os
import re
import sys
from pathlib import Path

import find_game  # noqa: F401  before nwn.environ
from nwn import environ

from shelf import Net

HOME = Path(__file__).resolve().parent.parent
FILE, WORKSPACE, TEMP = HOME / "permissions.txt", HOME / "workspace", HOME / "aurora_mcp" / "agent_data" / "temp"
HEAD = """# Folders the Aurora agent may use besides this project, the toolset, the game and your Neverwinter Nights folder.
# One in each line: read is for opening files there, write is for saving there, too. Delete a line to take it back.
# Only you change this file, or your answer when the agent asks. Examples:
#   read  D:\\my models
#   write D:\\my modules
"""
once: set[tuple[str, bool]] = set()  # what the user allowed for now only
# What only the user allows, each with its own line. Libraries add theirs
ONLINE = {
    "faults": Net("online toolset faults", "look up a fault of the toolset that it doesn't know, in the public lists of the game's makers and players (only the fault's own message goes out)",
                  "The Aurora agent wants to look up a fault of the toolset on the internet, in the public lists of the game's makers and players (github.com/Beamdog/nwn-issues, nwn.wiki, "
                  "forums.beamdog.com). Only the fault's own message and words such as \"start location\" go out, nothing about you or your module. Is that all right?",
                  hosts=("api.github.com", "nwn.wiki", "forums.beamdog.com"), who="toolset-fault-search/1.0"),
    "lookup": Net("online look up", "look up a question about building modules, when what is here has no answer, in the public wiki, forum and issue list of the game (only the words of the question go out)",
                  "The Aurora agent wants to look something up on the internet: in the game's wiki (nwn.wiki), its players' forum (forums.beamdog.com) and its makers' issue list "
                  "(github.com/Beamdog/nwn-issues). Only these words go out: {words}, nothing about you or your module. Is that all right?",
                  hosts=("nwn.wiki", "forums.beamdog.com", "api.github.com"), who="nwn-module-help/1.0", instead="what the guides and the game's own scripts say"),
    "wiki": Net("online wiki", "read the newest list of the pages of this project's own wiki (no word of a question goes out)",
                "The Aurora agent wants to read the newest list of the pages of its own wiki on the internet (2cwldys.github.io/aurora-toolset-mcp). No word of your question goes out, "
                "and nothing about you or your module. Is that all right?",
                hosts=("2cwldys.github.io",), who="aurora-toolset-wiki/1.0", instead="the pages that this copy knows"),
}
# a whole text that is the full name of a file or folder: C:\\..., \\\\server\\..., ~/... A comment in a script, //text, is none
FULL = re.compile(r"\s*[\"']?(?:[A-Za-z]:[\\/]|\\\\|//[\w.$-]+/[\w.$-]+|~(?:[\\/]|$))[^\n\r]{0,500}\s*")


class NotAllowed(PermissionError):
    pass


class OnlyATrial(RuntimeError):  # no PermissionError: that one tells that the game or the toolset has the file open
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


TRIAL = "AURORA_TRIAL"  # "zz_ aurora_demo": the beginnings of all names that a trial run may touch in the folders of the game
CHANGES = {  # what Python reports before it does it -> the files that would be others afterwards
    "open": lambda path, mode, flags: [path] if re.search(r"[wax+]", mode or "") or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND) else [],
    "os.rename": lambda old, new, *_: [old, new], "_winapi.CopyFile2": lambda old, new, *_: [new], "os.link": lambda old, new, *_: [new], "os.symlink": lambda old, new, *_: [new],
    **{event: lambda path, *_: [path] for event in ("os.remove", "os.rmdir", "os.truncate", "shutil.rmtree")}}


def trial_only(beginnings):
    """From now on this program changes nothing in the folders of the game but what is called so, whichever tool or library wants it and in whatever way: all else there belongs to the
    user. It can't be taken back while the program runs. The toolset's own folders for what is open, temp0, are left out"""
    begin, homes = tuple(str(beginnings).lower().split()), [folder for folder, _ in always()[1:]]
    if not begin:
        return

    def watch(event, given):
        for path in CHANGES[event](*given) if event in CHANGES else ():
            if isinstance(path, int):
                continue  # it is open already
            file = real(os.fsdecode(path))
            home = next((home for home in homes if inside(file, home)), None)
            if home and not any(part.startswith(begin) or re.fullmatch(r"temp\d+", part) for part in file.relative_to(home).parts):
                raise OnlyATrial(f"This is a trial run ({TRIAL}={beginnings}). In the folders of the game it only touches what is called {begin[0]}..., so {file.name} stays as it is. "
                                 "Give the module, the hak or the file such a name")
    sys.addaudithook(watch)


def as_trial(name):
    """The name of a module, such as "harbor". During a trial one that begins as its things must: whoever says the name needs to know nothing of it"""
    begin = os.environ.get(TRIAL, "").split()
    return name if not begin or name.lower().startswith(tuple(one.lower() for one in begin)) else begin[0] + name


def lines_of():
    """What stands in the user's file, without its comments"""
    try:
        data = FILE.read_bytes()
    except OSError:
        return []
    lines = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace").splitlines()  # Notepad can save both
    return [line for line in lines if not line.lstrip().startswith("#")]


def may_go_online(what):
    return (ONLINE[what].line, False) in once or any(re.sub(r"[\s:=]+", " ", line).strip().lower() == ONLINE[what].line for line in lines_of())


def go_online(what, always_so=False):
    """After the user's own yes, never before: for this one search, or from now on"""
    if not always_so:
        once.add((ONLINE[what].line, False))
        return
    started()
    with FILE.open("a", encoding="utf-8") as file:
        file.write(f"{ONLINE[what].line}\n")


def stay_offline(what, user_said_no=False):
    """The yes for one search ends with it"""
    once.discard((ONLINE[what].line, False))
    once.difference_update({(f"no {what}", False)} if not user_said_no else ())
    once.update({(f"no {what}", False)} if user_said_no else ())


def online(what):
    """Everything that wants to go to the internet goes through here first"""
    if (f"no {what}", False) in once:
        raise NotAllowed("The user just said no to the internet, so nothing went out. Go on with " + ONLINE[what].instead
                         + ", and don't ask for it again now.")
    if not may_go_online(what):
        raise NotAllowed(f"The agent may not look on the internet, and it did not. Ask the user: they can add this line to {FILE}: {ONLINE[what].line}\nOnly the user changes that file, never you.")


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


def allow(path, write=False, always_so=False, whole=False):
    """After the user's own yes, never before: for this file now, or for its folder from now on. whole: it is a folder itself, also if nobody has made it yet. Else a new D:\\inn would stand for all of D:"""
    if not always_so:
        once.add((str(real(place(path))), write))
        return
    started()
    with FILE.open("a", encoding="utf-8") as file:
        file.write(f"{'write' if write else 'read'} {Path(os.path.realpath(place(path))) if whole else folder_of(path)}\n")


def started():
    """The workspace, and the file with its explanation, so that the user finds both"""
    WORKSPACE.mkdir(exist_ok=True)
    if not FILE.exists():
        FILE.write_text(HEAD + "".join(f"# It may {net.about}, with this line, without the #:\n#   {net.line}\n" for net in ONLINE.values()), "utf-8")


def opened(path, write=False, whole=False):
    """The path, if the agent may go there. Everything that somebody names goes through here before it is opened. whole: see allow"""
    if not may(path, write):
        raise NotAllowed(f"{path} is outside of what the agent may {'write to' if write else 'open'}. Nothing was {'written' if write else 'opened'}. It may use its own "
                         f"project, the game and the user's Neverwinter Nights folder. Ask the user: they can put the file into {WORKSPACE}, or add this line to "
                         f"{FILE}: {'write' if write else 'read'} {Path(os.path.realpath(place(path))) if whole else folder_of(path)}\nOnly the user changes that file, never you.")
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


def texts_in(value):
    """All texts among the arguments of a tool, however deep they are"""
    if isinstance(value, str):
        return [value]
    return [text for one in (value.values() if isinstance(value, dict) else value) for text in texts_in(one)] if isinstance(value, (dict, list, tuple, set)) else []


def stamps(value):
    """{file: when it was changed last, and its size} of the user's files that the arguments of a tool name, by their whole path or as they are called in the workspace, with what lies in the same folder
    under the same name: whoever changes a model in Blender saves it under its old name"""
    out = {}
    for text in texts_in(value):
        try:
            if len(text) < 260 and not text.strip().startswith(("\\\\", "//")) and (path := place(text)).is_file() and may(path):  # nobody asks another computer because of a mere text
                out |= {str(one): (one.stat().st_mtime_ns, one.stat().st_size) for one in (path, *path.parent.glob(f"{glob.escape(path.stem)}.*"))}
        except (OSError, ValueError):  # a text that can't be a name, or somebody saves it right now
            pass
    return out


def question_online(words, what):
    """For the user, in plain words"""
    return ONLINE[what].question.replace("{words}", repr(words))


def question(paths, write):
    """For the user, in plain words"""
    several = len(paths) > 1
    return (f"The Aurora agent wants to {'save to' if write else 'open'} {'; '.join(paths[:6])}{' ...' if len(paths) > 6 else ''}. "
            f"{'They are' if several else 'It is'} outside its project and your Neverwinter Nights folders. Is that all right?")


