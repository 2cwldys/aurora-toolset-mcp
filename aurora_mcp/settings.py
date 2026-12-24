"""What the user likes, kept for all talks in settings.txt beside README.md: a line for each, such as "preview: address". They change it whenever they want, or tell the agent."""
import re
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "settings.txt"
# {name: ({choice: what it means}, what it is about)}. The first choice is the usual one
KNOWN = {
    "preview": ({"browser": "the page opens by itself in your browser", "address": "it doesn't open, the agent only tells its address", "off": "no page, only small pictures in the chat"},
                "What the agent shows before it makes something"),
}


def said():
    """{name: choice} that stands in the file. What nobody knows is left out"""
    try:
        text = FILE.read_text("utf-8-sig")
    except OSError:
        return {}
    lines = [re.match(r"\s*([\w ]+?)\s*[:=]\s*([\w ]+?)\s*(?:#.*)?$", line) for line in text.splitlines()]
    return {line[1].lower(): line[2].lower() for line in lines if line and line[2].lower() in KNOWN.get(line[1].lower(), ((), ""))[0]}


def of(name):
    return said().get(name) or next(iter(KNOWN[name][0]))


def put(name, choice):
    """Writes it into the file, with all choices beside it"""
    name, choice = name.strip().lower(), choice.strip().lower()
    if name not in KNOWN:
        raise ValueError(f"There is no setting {name!r}. There are: {', '.join(KNOWN)}")
    if choice not in KNOWN[name][0]:
        raise ValueError(f"{name} is one of " + "; ".join(f"{one} ({means})" for one, means in KNOWN[name][0].items()))
    now = {**said(), name: choice}
    FILE.write_text("# What you like. Change it here, or tell the agent.\n" + "".join(
        f"\n# {about}: " + "; ".join(f"{one} = {means}" for one, means in choices.items()) + f"\n{key}: {now.get(key) or next(iter(choices))}\n" for key, (choices, about) in KNOWN.items()), "utf-8")
    return f"{name}: {choice}, {KNOWN[name][0][choice]}"
