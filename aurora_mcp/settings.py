"""What the user likes, kept for all talks in settings.txt beside README.md: a line for each, such as "preview: address". They change it whenever they want, or tell the agent."""
import os
import re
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
    "game folder": (r"[^\n]{0,300}", "Only if your game isn't found by itself: its folder, the one that holds bin and data"),
    "user folder": (r"[^\n]{0,300}", "Only if it isn't found by itself: your folder Neverwinter Nights, the one that holds modules and hak"),
}
BY_HAND = {"game folder", "user folder"}  # where the agent may read and write: only the user says that
HOLDS = {"yes": "button"}  # what an agent may choose for the user, but never take back


def said():
    """{name: choice} that stands in the file. What nobody knows is left out"""
    try:
        text = FILE.read_text("utf-8-sig")
    except OSError:
        return {}
    lines = [re.match(r"\s*([\w ]+?)\s*[:=]\s*(.+?)\s*(?:#.*)?$", line) for line in text.splitlines()]
    out = {}
    for name, choice in ((line[1].lower(), line[2]) for line in lines if line):
        choices = KNOWN.get(name, ((),))[0]
        if isinstance(choices, str) and re.fullmatch(choices, choice):
            out[name] = choice
        elif choice.lower() in choices and not isinstance(choices, str):
            out[name] = choice.lower()
    return out


def of(name):
    """The choice that counts now. For one run something else can be told in the environment: AURORA_PREVIEW=address"""
    choice, choices = os.environ.get(f"AURORA_{name.upper().replace(' ', '_')}", "").lower(), KNOWN[name][0]
    if name in HOLDS and said().get(name) == HOLDS[name]:
        return HOLDS[name]  # and whoever starts the program doesn't loosen it in passing either
    choice = choice if not isinstance(choices, str) and choice in choices else said().get(name) or usual(choices)
    return "browser" if name == "preview" and choice == "off" and of("yes") == "button" else choice  # without a page there would be no button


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
    before = said()
    if name in HOLDS and before.get(name) == HOLDS[name] != choice:
        raise ValueError(f"Only the user takes that back: in {FILE.name}, in the line {name}: {HOLDS[name]}. That is what it is for")
    if (name, choice) == ("preview", "off") and of("yes") == "button":
        raise ValueError("The user wants to say yes with a button, so there has to be a page that has one: browser or address")
    now, text = {**before, name: choice}, "# What you like. Change it here, or tell the agent.\n"
    if (name, choice) == ("yes", "button") and before.get("preview") == "off":
        now["preview"] = "browser"
    for key, (some, about) in KNOWN.items():
        if key not in BY_HAND or now.get(key):
            text += f"\n# {about}" + ("" if isinstance(some, str) else ": " + "; ".join(f"{one} = {means}" for one, means in some.items())) + f"\n{key}: {now.get(key) or usual(some)}\n"
    FILE.write_text(text, "utf-8")
    return f"{name} is set" if isinstance(choices, str) else f"{name}: {choice}, {choices[choice]}"
