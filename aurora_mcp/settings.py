"""What the user likes, kept for all talks in settings.txt beside README.md: a line for each, such as "preview: address". They change it whenever they want, or tell the agent."""
import os
import re
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "settings.txt"
# {name: ({choice: what it means}, what it is about)}. The first choice is the usual one. Libraries add theirs
KNOWN = {
    "preview": ({"browser": "the page opens by itself in your browser", "address": "it doesn't open, the agent only tells its address", "off": "no page and no question whether to make it, only small pictures for the agent"},
                "What the agent shows before it makes something"),
    "yes": ({"chat": "what you answer in the chat counts, as your agent passes it on, and so does the button on the page",
             "button": "only your own click counts, on the page or in the question that your program shows you. Nothing in your module changes without it, also not in fast mode"},
            "What counts as your yes. Only you can take \"button\" back, here in this file"),
    "development": ({"off": "changes of a hak stay in the hak", "on": "they also go into the game's folder development at once, for a game that is running"}, "Seeing changes in the running game"),
    "web": ({"ask": "you are asked when nothing here answers a question", "offline": "it never looks on the web, and doesn't ask"}, "Looking up on the web how something is done"),
    "play": ({"calm": "people live their day, and a fight begins only when you attack", "frozen": "nobody moves and no script runs, as in any toolset, while you walk about and build. The key F does it, too",
              "as in the game": "enemies who see you come at you"}, "How the world behaves while somebody plays in our own toolset"),
    "letters": ({"as the window allows": "the larger the window, the larger they are", "smaller": "more of everything fits into it", "larger": "a little larger than the window would have them",
                 "much larger": "to be read from afar"}, "How large letters, buttons and lists are in our own toolset"),
    "game folder": (r"[^\n]{0,300}", "Only if your game isn't found by itself: its folder, the one that holds bin and data"),
    "user folder": (r"[^\n]{0,300}", "Only if it isn't found by itself: your folder Neverwinter Nights, the one that holds modules and hak"),
}
BY_HAND = {"game folder", "user folder"}  # where the agent may read and write: only the user says that
HOLDS = {"yes": "button"}  # what an agent may choose for the user, but never take back


class Unread(ValueError):
    """The file is there, and can't be read just now"""


def written():
    """What stands in the file, "" if there is none. Another program may hold it for a moment, and an older editor may have saved it in its own way"""
    for left in range(10, -1, -1):
        try:
            data = FILE.read_bytes()
            break
        except FileNotFoundError:
            return ""
        except OSError as err:
            if not left:
                raise Unread(f"{FILE.name} is there, and can't be read just now: {err.strerror or err}. Nothing was changed. Is it open in another program?") from err
            time.sleep(0.05)
    for way in ("utf-16",) if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try:
            return data.decode(way)
        except UnicodeDecodeError:
            continue
    return data.decode("latin1")


LINE = re.compile(r"\s*([\w ]+?)\s*[:=]\s*([^\s#].*?)\s*(?:#.*)?$")


def read(line):
    """(name, choice) of a line of the file, None if it says none. A name that is known needs no colon: "yes - button\""""
    if its := LINE.match(line):
        return its[1].lower(), its[2]
    name = next((name for name in KNOWN if re.match(rf"\s*{name}\b", line, re.I)), "")
    choice = line.strip()[len(name):].partition("#")[0].strip(" \t:=->\u2013\u2014") if name else ""
    return (name, choice) if choice else None


def said(odd=None):
    """{name: choice} that stands in the file. odd: a list that gets each line whose choice nobody knows. Of what an agent may not take back such a line counts as the stricter choice: "yes: buttons" was
    written by somebody who wants to click"""
    out = {}
    for name, choice in filter(None, map(read, written().splitlines())):
        choices = KNOWN.get(name, ((),))[0]
        if isinstance(choices, str):
            if re.fullmatch(choices, choice):
                out[name] = choice
        elif (plain := choice.strip(" .,;\"'").lower()) in choices:
            out[name] = plain
        elif name in KNOWN:
            if name in HOLDS:
                out[name] = HOLDS[name]
            if odd is not None:
                odd.append(f"{name}: {choice}")
    return out


def not_understood():
    """What the agent tells the user about lines of theirs that nobody understands, or \"\""""
    try:
        counts = said(odd := [])
    except Unread:
        return ""
    return " ".join(f"In {FILE.name} stands {line!r}, and there is no such choice: {', '.join(KNOWN[name][0])}. {name}: {counts.get(name) or usual(KNOWN[name][0])} counts until it is put right. Tell the user."
                    for line in odd for name in (line.partition(":")[0],))


def of(name):
    """The choice that counts now. For one run something else can be told in the environment: AURORA_PREVIEW=address"""
    choice, choices = os.environ.get(f"AURORA_{name.upper().replace(' ', '_')}", "").lower(), KNOWN[name][0]
    try:
        there = said()
    except Unread:  # nobody knows what they want: then what an agent may not take back counts as said
        there = {**HOLDS}
    if name in HOLDS and there.get(name) == HOLDS[name]:
        return HOLDS[name]  # and whoever starts the program doesn't loosen it in passing either
    choice = choice if not isinstance(choices, str) and choice in choices else there.get(name) or usual(choices)
    return "browser" if name == "preview" and choice == "off" and of("yes") == "button" else choice  # without a page there would be no button


def listed():
    """All that there is to choose, for a window: {"name", "about", "now", "choices": [[choice, what it means]], "by": why only the user's own hand in the file changes it, or ""}"""
    there, out = said(), []
    for name, (choices, about) in KNOWN.items():
        now = there.get(name) or usual(choices)
        by = f"Only by hand, in {FILE.name} beside the README" if name in BY_HAND else f"Only you take that back, by hand in {FILE.name} beside the README" if HOLDS.get(name) == now else ""
        out.append({"name": name, "about": about.replace("here in this file", f"in {FILE.name}"), "now": now, "choices": [] if isinstance(choices, str) else [*map(list, choices.items())], "by": by})
    return out


def usual(choices):
    return "" if isinstance(choices, str) else next(iter(choices))


def put(name, choice):
    """Writes it into the file, with all choices beside it"""
    name, choice = name.strip().lower(), choice.strip()
    if name not in KNOWN:
        raise ValueError(f"There is no setting {name!r}. There are: {', '.join(KNOWN)}")
    if name in BY_HAND:
        raise ValueError(f"Only the user sets that, by hand in {FILE.name}, in a line such as {name}: D:\\Games\\Neverwinter Nights")
    choices = KNOWN[name][0]
    if isinstance(choices, str):
        if not re.fullmatch(choices, choice):
            raise ValueError(f"{choice!r} can't be the {name}")
    elif (choice := choice.lower()) not in choices:
        raise ValueError(f"{name} is one of " + "; ".join(f"{one} ({means})" for one, means in choices.items()))
    before = said(odd := [])
    if name in HOLDS and before.get(name) == HOLDS[name] != choice:
        raise ValueError(f"Only the user takes that back: in {FILE.name}, in the line {name}: {HOLDS[name]}. That is what it is for")
    if (name, choice) == ("preview", "off") and of("yes") == "button":
        raise ValueError("The user wants to say yes with a button, so there has to be a page that has one: browser or address")
    now, text = {**before, name: choice}, "# What you like. Change it here, or tell the agent.\n"
    if (name, choice) == ("yes", "button") and before.get("preview") == "off":
        now["preview"] = "browser"
    theirs = {line.partition(":")[0]: line for line in odd}
    for key, (some, about) in KNOWN.items():
        if key not in BY_HAND or now.get(key):
            line = theirs[key] if key in theirs and key != name else f"{key}: {now.get(key) or usual(some)}"  # what nobody understands stays as they wrote it, until they put it right
            text += f"\n# {about}" + ("" if isinstance(some, str) else ": " + "; ".join(f"{one} = {means}" for one, means in some.items())) + f"\n{line}\n"
    text += "".join(f"\n{line}\n" for line in written().splitlines() if line.strip() and not line.lstrip().startswith("#") and (read(line) or (line.partition(":")[0].strip().lower(),))[0] not in KNOWN)  # of another version, or words of their own. One without a choice, "my name:", stands above already
    part = FILE.with_name(f"{FILE.name}.{os.getpid()}.partial")
    try:  # whole or not at all: another agent may read it at this very moment
        part.write_text(text, "utf-8")
        part.replace(FILE)
    except OSError as err:
        part.unlink(missing_ok=True)
        raise ValueError(f"{FILE.name} can't be written just now: {err.strerror or err}. Nothing was changed. Is it open in another program?") from err
    return f"{name} is set" if isinstance(choices, str) else f"{name}: {choice}, {choices[choice]}"
