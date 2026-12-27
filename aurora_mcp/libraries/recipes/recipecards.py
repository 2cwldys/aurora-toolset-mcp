"""Our recipes for changes of the game's tables, small text files in recipebook/: read and checked. Each says what people call a change, whose rows it is about, which cells get what, how that reads in plain words, and
what somebody has to know who makes it. The form stands in recipebook/README.md: whoever knows the tables can add one without a line of code. Knows nothing of the game that is installed"""
import functools
import re
from pathlib import Path
from typing import NamedTuple

import thingnames

BOOK = Path(__file__).with_name("recipebook")
BROKEN = {}  # name of a file -> what is wrong with it
FIELDS = ("say", "not", "weak", "unit", "of", "else", "table", "rows", "takes", "set", "also", "new", "told", "show", "called", "step", "bounds", "rising", "first", "none", "file", "players", "sure", "sources", "example")
PARTS = ("Know", "See", "Answer", "Then")
TYPES = ("number", "times", "die", "dice", "size", "one of", "yes", "everybody", "like", "level", "nothing", "name", *(kind for kind in thingnames.kinds()))
SURE = ("as in the game's own tables", "tried in the game", "only read")
SLOTS = ("n", "count", "die", "wide", "high", "levels", "low", "last", "above", "like", "name", "file", "text", "circle", "books", "another", "game", "has", "feats", "plus", "along")
SPECIAL = ("nothing", "unlimited", "everybody", "nobody", "any", "unsaid")  # what a number can be, too. unsaid: nobody said how much


class Worth(NamedTuple):
    """What a cell gets: slot "n", by "*" or "/" and with 10 or a COLUMN; or a constant, which stands in slot with fixed"""
    slot: str
    by: str = ""
    factor: str = ""
    fixed: bool = False
    filled: bool = False  # only where the row has something there already


class Also(NamedTuple):
    table: str
    rows: tuple
    sets: tuple


class Card(NamedTuple):
    file: str
    title: str
    fields: dict
    parts: dict
    say: tuple      # patterns, the longest first
    never: tuple    # patterns that say it is something else
    weak: tuple
    unit: tuple     # words behind a number that tell enough
    of: tuple       # kinds of things that the sentence names
    table: str      # "baseitems", or "SkillsTable" with source "class"
    source: str
    rows: tuple     # ((COLUMN, "skill"), ...) or (("all", ""),)
    takes: str
    low: float | None
    high: float | None
    names: dict     # {"slow": "SLOW"}
    sets: tuple     # ((COLUMN, Worth), ...)
    also: tuple
    new: tuple
    told: tuple     # (("0", "weighs nothing"), (None, "{n} pounds"))
    step: tuple     # (0.25, True): a share of what is there

    @property
    def answers(self):
        return "Answer" in self.parts

    @property
    def bare(self):
        """The name of the thing alone tells what is meant: "attacks of opportunity: 2" """
        return self.field("say") == "*"

    @property
    def signed(self):
        """"+2" is the value itself, and no two more than now"""
        return " signed" in self.field("takes")

    def lines(self, part):
        return [line[2:].strip() for line in self.parts.get(part, "").splitlines() if line.startswith("- ")] or ([" ".join(self.parts[part].split())] if self.parts.get(part, "").strip() else [])

    def field(self, name):
        return self.fields.get(name, "")


def phrase(said):
    """The pattern of "can (be|get) used", "weigh*", "cast ... armor", "level # spell": * any ending, ... up to four words between, # a number"""
    words = []
    for word in said.strip().split():
        words.append(r"((?:[\w'’%+-]+ ){0,4}?)" if word == "..." else re.escape(word).replace(r"\*", r"[\w'’-]*").replace(r"\(", "(?:").replace(r"\)", ")").replace(r"\|", "|").replace(r"\?", "?").replace(r"\#", r"\d+") + " ")
    return re.compile(rf"(?<![\w-]){''.join(words).rstrip()}(?![\w-])")


def pieces(hit):
    """[(start, end)] of what a pattern found, without the words between"""
    out, at = [], hit.start()
    for n in range(1, len(hit.groups()) + 1):
        out.append((at, max(at, hit.start(n) - 1)))
        at = hit.end(n)
    return [(start, end) for start, end in [*out, (at, hit.end())] if end > start]


def commas(text):
    """Cut at commas that stand in no brackets"""
    out, depth = [""], 0
    for letter in text:
        depth += (letter == "(") - (letter == ")")
        if letter == "," and not depth:
            out.append("")
        else:
            out[-1] += letter
    return [one.strip() for one in out if one.strip()]


def worth(text):
    """"n * 10 if filled" -> Worth"""
    filled = text.endswith(" if filled")
    text = text.removesuffix(" if filled").strip()
    if hit := re.fullmatch(r"([a-z]+) ([*/]) ([\w.%-]+)", text):
        return Worth(hit[1], hit[2], hit[3], filled=filled)
    slot = re.split(r"[. ]", text)[0]
    return Worth(text, filled=filled, fixed=slot not in SLOTS and slot not in thingnames.kinds())


def cells(text):
    """"Stacking = n, ILRStackSize = n if filled" -> ((COLUMN, Worth), ...). "A B C = n": the parts of one value"""
    out = []
    for part in commas(text):
        columns, _, means = part.partition("=")
        out.append((columns.strip(), worth(means.strip())))
    return tuple(out)


def conditions(text):
    return tuple((one.partition("=")[0].strip(), one.partition("=")[2].strip()) for one in re.split(r"\s+and\s+", text) if one.strip())


def read(text, file=""):
    """[Card] of a file: each begins with "# its title" """
    out = []
    for block in re.split(r"(?m)^# ", re.sub(r"(?s)<!--.*?-->", "", text.replace("\r\n", "\n")))[1:]:
        title, *lines = block.split("\n")
        fields, parts, part = {}, {}, None
        for line in lines:
            if line.startswith("## "):
                part = line[3:].strip()
                parts[part] = ""
            elif part:
                parts[part] += line + "\n"
            elif hit := re.match(r"([a-z]+):\s*(.*)", line):
                fields[hit[1]] = f"{fields[hit[1]]}, {hit[2].strip()}" if hit[1] in fields and hit[1] in ("say", "not", "weak", "set", "new") else (
                    f"{fields[hit[1]]} ; {hit[2].strip()}" if hit[1] in fields else hit[2].strip())
        out.append(card(file, title.strip(), fields, {name: said.strip() for name, said in parts.items()}))
    return out


def card(file, title, fields, parts):
    source, _, table = fields.get("table", "").rpartition(".")
    takes, *named = commas(fields.get("takes", "")) or [""]
    kind = next((one for one in sorted(TYPES, key=len, reverse=True) if re.match(rf"{one}\b", takes)), takes) if takes else ""
    limits = re.search(r"(-?[\d.]+) to (-?[\d.]+)", takes)
    names = {}
    for one in ([takes if kind == "yes" else takes[len(kind):].strip()] if "=" in takes else []) + named:
        said, _, means = one.partition("=")
        names |= {word.strip(): means.strip() for word in said.split("|")}
    also = []
    for one in filter(None, map(str.strip, fields.get("also", "").split(";"))):
        head, _, sets = one.partition(":")
        its, _, rows = head.partition(" where ")
        also.append(Also(its.strip(), conditions(rows), cells(sets)))
    told = []
    for one in filter(None, map(str.strip, fields.get("told", "").split("|"))):
        value, equal, words = one.partition(" = ")
        told.append((value.strip(), words.strip()) if equal else (None, one))
    step = re.fullmatch(r"([\d.]+)(%?)", fields.get("step", "25%" if kind == "number" else "1"))
    patterns = lambda name: tuple(sorted(map(phrase, commas(fields.get(name, ""))), key=lambda one: -len(one.pattern)))
    return Card(file, title, fields, parts, patterns("say"), patterns("not"), patterns("weak"), tuple(commas(fields.get("unit", ""))), tuple(commas(fields.get("of", ""))), table, source, conditions(fields.get("rows", "")), kind,
                float(limits[1]) if limits else None, float(limits[2]) if limits else None, names, cells(fields.get("set", "")), tuple(also), cells(fields.get("new", "")), tuple(told),
                (float(step[1]) / (100 if step[2] else 1), bool(step[2])) if step else (1.0, False))


@functools.lru_cache(4)
def _all(stamp):
    out = []
    BROKEN.clear()
    for path in sorted(BOOK.glob("*.md")):
        if path.name != "README.md":
            try:
                out += read(path.read_text("utf-8"), path.stem)
            except (ValueError, re.error) as fault:  # the others go on without it
                BROKEN[path.name] = str(fault)
    return tuple(out)


def all_cards():
    """Every recipe. A file that was just changed counts at once"""
    return _all(max(path.stat().st_mtime_ns for path in BOOK.glob("*")))


def slips(card):
    """What is wrong with a recipe, in plain words: [text]"""
    out = [f"unknown field {name!r}" for name in card.fields if name not in FIELDS] + [f"unknown part {name!r}" for name in card.parts if name not in PARTS]
    if not card.say and not card.unit:
        out.append("say: what do people say for it?")
    if not card.fields.get("example"):
        out.append("example: one sentence that means it")
    if card.answers:
        return out + (["an answer changes no table"] if card.table or card.sets else [])
    if not card.table or not card.sets:
        return out + ["table and set: which cells does it change?"]
    if card.takes not in TYPES:
        out.append(f"takes: {card.fields.get('takes', '')!r} is none of {', '.join(TYPES)}")
    if card.takes in ("number", "times") and (card.low is None or card.high is None):
        out.append("takes: a number needs its bounds, such as number 1 to 100")
    if card.takes in ("one of", "yes", "everybody") and not card.names:
        out.append("takes: which words stand for which value? slow = SLOW, fast = FAST")
    out += [f"of: {kind!r} is no kind of thing in names.txt" for kind in card.of if kind not in thingnames.kinds()]
    if not card.told and card.takes not in ("nothing",):
        out.append("told: how does it read? {n} in one stack")
    if card.fields.get("sure") not in SURE:
        out.append(f"sure: one of {', '.join(SURE)}")
    if not card.parts.get("Know") or not card.parts.get("See"):
        out.append("It needs ## Know (what goes along, what goes wrong) and ## See (how one sees it in the game)")
    if re.search(r"\w\((?:\w+=|[\"'])", card.parts.get("Know", "")):
        out.append("Know: people read that on the page. The call of a tool belongs into ## Then")
    slots = {name.split(".")[0] for _, words in card.told for name in re.findall(r"\{([\w.]+)\}", words or "")}
    out += [f"told: {{{name}}} is nothing this recipe knows" for name in slots if name not in SLOTS and name not in card.of and name.lower() not in map(str.lower, dict(card.sets))]
    return out
