"""What the user likes, kept for all talks in settings.txt beside README.md: a line for each, such as "preview: address". They change it whenever they want, or tell the agent."""
import os
import re
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "settings.txt"
# {name: ({choice: what it means}, what it is about)}. The first choice is the usual one
KNOWN = {
    "preview": ({"browser": "the page opens by itself in your browser", "address": "it doesn't open, the agent only tells its address", "off": "no page and no question whether to make it, only small pictures for the agent"},
                "What the agent shows before it makes something"),
    "sounds": ({"game": "the game's own first, then those the agent makes, and from the internet if you ask", "made": "those the agent makes first", "online": "free ones from the internet first",
                "offline": "never from the internet"}, "Where the agent looks for sounds"),
    "development": ({"off": "changes of a hak stay in the hak", "on": "they also go into the game's folder development at once, for a game that is running"}, "Seeing changes in the running game"),
    "freesound key": (r"\w{0,80}", "Only if you want more than ten searches a day: your own free key from https://freesound.org/apiv2/apply"),
    "game folder": (r"[^\n]{0,300}", "Only if your game isn't found by itself: its folder, the one that holds bin and data"),
    "user folder": (r"[^\n]{0,300}", "Only if it isn't found by itself: your folder Neverwinter Nights, the one that holds modules and hak"),
}
BY_HAND = {"game folder", "user folder"}  # where the agent may read and write: only the user says that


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
    return choice if not isinstance(choices, str) and choice in choices else said().get(name) or usual(choices)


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
    now, text = {**said(), name: choice}, "# What you like. Change it here, or tell the agent.\n"
    for key, (some, about) in KNOWN.items():
        if key not in BY_HAND or now.get(key):
            text += f"\n# {about}" + ("" if isinstance(some, str) else ": " + "; ".join(f"{one} = {means}" for one, means in some.items())) + f"\n{key}: {now.get(key) or usual(some)}\n"
    FILE.write_text(text, "utf-8")
    return f"{name} is set" if isinstance(choices, str) else f"{name}: {choice}, {choices[choice]}"
