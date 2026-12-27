"""What of a line is said aloud, and how: brackets and gestures aren't read, and tell how it is meant. "[whispers] They are *looks around* everywhere..." is whispered, "They are everywhere..." """
import re
from typing import NamedTuple

import colortext


class Way(NamedTuple):
    """How something is said, each as so many times the usual"""
    loud: float = 1.0
    fast: float = 1.0
    high: float = 1.0
    name: str = ""  # in a word: "whispers"


USUAL = Way()
# words in brackets, in a gesture, or of the user about a line -> the way. The first that fits counts
WAYS = [(r"whisper\w*|under (?:his|her|their) breath|softly|quiet(?:ly)?|secretly", Way(0.4, 0.92, 0.96, "whispers")), (r"mutter\w*|mumbl\w*|murmur\w*", Way(0.55, 1.08, 0.94, "mutters")),
        (r"shout\w*|yell\w*|scream\w*|roar\w*|bellow\w*|loud(?:ly)?|calls? out", Way(1.35, 1.06, 1.12, "shouts")), (r"angr\w+|furious\w*|growl\w*|snarl\w*", Way(1.2, 1.08, 0.94, "angry")),
        (r"laugh\w*|chuckl\w*|giggl\w*|grin\w*|cheer\w*|happ\w+|merr\w+|smil\w*", Way(1.05, 1.07, 1.1, "cheerful")), (r"sad\w*|cr(?:y|ies|ying)|weep\w*|sob\w*|sigh\w*|mourn\w*", Way(0.75, 0.86, 0.93, "sad")),
        (r"tired\w*|yawn\w*|exhaust\w*|weak\w*|cough\w*", Way(0.75, 0.82, 0.95, "tired")), (r"nervous\w*|afraid|scared|trembl\w*|stammer\w*|panick\w*|hurried\w*|hast\w+", Way(0.9, 1.16, 1.08, "afraid")),
        (r"slow(?:ly)?|drawl\w*", Way(1.0, 0.8, 1.0, "slowly"))]
OF_ALL = [(pattern, way) for pattern, way in WAYS if way.name != "slowly"]  # those that can be said of all that somebody says: a slow voice is no way, but its pace (casting.TRAITS)
ASIDE = re.compile(r"<StartAction>.*?</Start>|<StartCheck>.*?</Start>|\[[^\[\]]*\]|\*[^*\n]+\*|\([^()]*\)", re.I | re.S)  # what is done and not said
TOKEN = re.compile(r"</?[A-Za-z][\w/ ]*>")  # <FirstName>, <CUSTOM1001>: the game puts something in there that no file can say
HIGHLIGHT = re.compile(r"</?Start(?:Highlight)?>", re.I)
STYLES = [("whisper", "whispers"), ("shout", "shouts")]  # of colortext.py: what is written in that color is meant like that
EMOTE = re.compile(r"<emote>(.*?)</emote>", re.S)


class Spoken(NamedTuple):
    text: str  # what is read aloud, or ""
    way: Way
    lost: tuple  # what only the game knows: ("<FirstName>",)


def way_of(words, among=WAYS):
    """The way that these words tell, or None"""
    return next((way for pattern, way in among if re.search(rf"\b(?:{pattern})\b", words, re.I)), None)


def bare(line):
    """A line without its colors. <emote>laughs</emote> is a gesture then, as *laughs* is"""
    return HIGHLIGHT.sub("", colortext.colorless(EMOTE.sub(lambda hit: hit[1] if ASIDE.fullmatch(hit[1].strip()) else f"*{hit[1]}*", colortext.read(line))))


def of_itself(line):
    """The way that a line tells in brackets, a gesture or the color of its style, or None"""
    told = colortext.read(line)
    return way_of(" ".join([*ASIDE.findall(bare(line)), *(way for style, way in STYLES if f"<{style}>" in told)]))


def said(line, names=None, way=None):
    """-> Spoken. names: {"Xvim": "Zvim"}: how a name is said. way: the one that the user wants for this line, else what the line itself tells"""
    text = bare(line)
    text = ASIDE.sub(" ", text)
    lost = tuple(dict.fromkeys(TOKEN.findall(text)))
    text = re.sub(r"\s*,?\s*<<gone>>", "", TOKEN.sub("<<gone>>", text)) if lost else text  # "Welcome, <FirstName>!" becomes "Welcome!"
    text = re.sub(r"\s+([,.;:!?])", r"\1", " ".join(text.split())).strip(" ,;:-")
    if not re.search(r"\w", text):
        return Spoken("", USUAL, lost)
    letters = [word for word in re.findall(r"[^\W\d_]{2,}", text)]
    cries = len("".join(letters)) > 3 and all(word.isupper() for word in letters)
    way = way or of_itself(line) or (way_of("shouts") if cries else USUAL)
    text = text.capitalize() if cries else text  # else it is spelled, letter by letter
    for name, sounds in (names or {}).items():
        text = re.sub(rf"\b{re.escape(name)}\b", lambda _: sounds, text, flags=re.I)
    return Spoken(text, way, lost)
