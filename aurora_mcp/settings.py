"""What the user likes, kept for all talks in settings.txt beside README.md: a line for each, such as "preview: address". They change it whenever they want, or tell the agent."""
import re
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "settings.txt"
# {name: ({choice: what it means}, what it is about)}. The first choice is the usual one
KNOWN = {
    "preview": ({"browser": "the page opens by itself in your browser", "address": "it doesn't open, the agent only tells its address", "off": "no page, only small pictures in the chat"},
                "What the agent shows before it makes something"),
    "sounds": ({"game": "the game's own first, then those the agent makes, and from the internet if you ask", "made": "those the agent makes first", "online": "free ones from the internet first",
                "offline": "never from the internet"}, "Where the agent looks for sounds"),
    "freesound key": (None, "Only if you want more than ten searches a day: your own free key from https://freesound.org/apiv2/apply"),
}


def said():
    """{name: choice} that stands in the file. What nobody knows is left out"""
    try:
        text = FILE.read_text("utf-8-sig")
    except OSError:
        return {}
    lines = [re.match(r"\s*([\w ]+?)\s*[:=]\s*([\w ]+?)\s*(?:#.*)?$", line) for line in text.splitlines()]
    out = {}
    for name, choice in ((line[1].lower(), line[2]) for line in lines if line):
        if name in KNOWN and (KNOWN[name][0] is None or choice.lower() in KNOWN[name][0]):
            out[name] = choice if KNOWN[name][0] is None else choice.lower()
    return out


def of(name):
    return said().get(name) or next(iter(KNOWN[name][0] or [""]))


def put(name, choice):
    """Writes it into the file, with all choices beside it"""
    name, choice = name.strip().lower(), choice.strip()
    if name not in KNOWN:
        raise ValueError(f"There is no setting {name!r}. There are: {', '.join(KNOWN)}")
    choices = KNOWN[name][0]
    if choices is None and not re.fullmatch(r"\w{0,80}", choice):
        raise ValueError(f"{name} has only letters and digits")
    if choices and (choice := choice.lower()) not in choices:
        raise ValueError(f"{name} is one of " + "; ".join(f"{one} ({means})" for one, means in choices.items()))
    now, text = {**said(), name: choice}, "# What you like. Change it here, or tell the agent.\n"
    for key, (some, about) in KNOWN.items():
        text += f"\n# {about}" + (": " + "; ".join(f"{one} = {means}" for one, means in some.items()) if some else "") + f"\n{key}: {now.get(key) or next(iter(some or ['']))}\n"
    FILE.write_text(text, "utf-8")
    return f"{name}: {choice}, {choices[choice]}" if choices else f"{name} is set"
