"""What somebody wants of the level of an area, read from a sentence, and the answer to it. The tool grade begins here. Library "levels"."""
import re
from typing import NamedTuple


import yardstick
from module_check import load_gff

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
A_LEVEL = re.compile(r"\b(?:level|lvl|lv)s?\.?\s*(\d+)(?:\s*(?:to|-|or|and)\s*(\d+))?|\b(\d+)(?:st|nd|rd|th)[ -]?level", re.I)
A_PARTY = re.compile(r"\b(?:party|group|team) of (\w+)|\b(\w+) (?:players|adventurers|characters|heroes|people)\b", re.I)
ALONE = re.compile(r"\b(?:alone|solo|single player|one player|a (?:lone )?(?:player|character|hero|rogue|fighter|wizard))\b", re.I)
ASKS = re.compile(r"\bhow (?:hard|difficult|strong|dangerous|easy)\b|\b(?:which|what) level\b|\b(?:does|do|is|are)\b[^.]*\?|^\s*(?:check|measure|look)\b", re.I)


class Wish(NamedTuple):
    level: int   # 0: not said
    party: int
    asks: bool   # only to be told


def number(word):
    return int(word) if word.isdigit() else NUMBERS.get(word.lower(), 0)


def understood(what):
    found = A_LEVEL.search(what)
    level = 0
    if found:
        some = [int(one) for one in found.groups() if one]
        level = round(sum(some) / len(some))
        if not 1 <= level <= yardstick.HIGHEST:
            raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {level}. Nothing was changed.")
    rest = " ".join(A_LEVEL.sub(" ", what).split())
    many = next((n for m in A_PARTY.finditer(rest) if (n := number(m[1] or m[2]))), 0)
    return Wish(level, min(many, 12) or (1 if ALONE.search(rest) else yardstick.PARTY), bool(ASKS.search(what)) or not what.strip())


def area_called(name, files):
    """The file of an area by the name that people see, or by its own"""
    areas = {one[:-4]: str(yardstick.store.spoken(load_gff(data)[0].get("Name"))) for one, data in files.items() if one.endswith(".are")}
    wanted = name.lower().strip().removesuffix(".are")
    hits = [code for code, title in areas.items() if wanted in (code.lower(), title.lower())] or [code for code, title in areas.items() if wanted and wanted in title.lower()]
    if len(hits) != 1:
        raise ValueError(f"{'Several areas are' if hits else 'No area is'} called {name!r}. There are: {', '.join(f'{title or code} ({code})' for code, title in areas.items())[:600]}. Nothing was changed.")
    return hits[0], areas[hits[0]] or hits[0]


def measured(area, what, files, haks, yard=None):
    """How hard an area is -> lines"""
    wish, yard = understood(what), yard or yardstick.Yard(haks)
    code, title = area_called(area, files)
    out, wrong = yardstick.report(title, load_gff(files[f"{code}.git"])[0], files, yard, wish.level, wish.party)
    out += [f"Doesn't fit: {'; '.join(wrong[:12])}{f'; and {len(wrong) - 12} more' if len(wrong) > 12 else ''}."] if wrong else ["Nothing there is out of line with that level."] if len(out) > 1 else []
    return out
