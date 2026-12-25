"""What somebody wants of the level of an area, read from a sentence, and the answer to it. The tool grade begins here. Library "levels"."""
import re
from typing import NamedTuple

import filenames
import fights
import hoard
import snares
import ways
import yardstick
from module_check import load_gff, packed

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
A_LEVEL = re.compile(r"\b(?:level|lvl|lv)s?\.?\s*(\d+)(?:\s*(?:to|-|or|and)\s*(\d+))?|\b(\d+)(?:st|nd|rd|th)[ -]?level", re.I)
A_PARTY = re.compile(r"\b(?:party|group|team) of (\w+)|\b(\w+) (?:players|adventurers|characters|heroes|people)\b", re.I)
ALONE = re.compile(r"\b(?:alone|solo|single player|one player|a (?:lone )?(?:player|character|hero|rogue|fighter|wizard))\b", re.I)
ASKS = re.compile(r"\bhow (?:hard|difficult|strong|dangerous|easy)\b|\b(?:which|what) level\b|\b(?:does|do|is|are)\b[^.]*\?|^\s*(?:check|measure|look)\b", re.I)


CHANGES = re.compile(r"\b(?:make|fit|grade|scale|adjust|adapt|set|suit\w*|give|put|fill|add|place|better|best|again|more|less|poor\w*|rich\w*|harder|easier|refill\w*|need|want|change|balance|remove)\b", re.I)
PARTS = {"loot": re.compile(r"\b(?:loot|treasures?|refill\w*|fill\w*|finds|gold|items?|things|chests?|containers?|barrels?|crates?|the best (?:one|loot|things?))\b", re.I),
         "traps": re.compile(r"\btrap(?:s|ped)?\b", re.I),
         "fights": re.compile(r"\b(?:encounters?|monsters?|enem(?:y|ies)|foes?|fights?|creatures?)\b", re.I)}
AGAIN = re.compile(r"\b(?:again|refill\w*|respawn\w*|new loot|back)\b[^.,;]*?\b(\d+|half an|an?|one|two|three|four|five|six|ten|every)\s+(second|minute|hour)s?\b|\bevery (\w+ )?(second|minute|hour)s?\b", re.I)


class Wish(NamedTuple):
    level: int   # 0: not said
    party: int
    asks: bool   # only to be told
    parts: frozenset = frozenset()  # what shall be changed
    again: int | None = None  # seconds until a chest fills once more, 0 never. None: not said
    rich: int = 0  # 1 more than usual, -1 less


def seconds(found):
    many, unit = (found[1], found[2]) if found[2] else ((found[3] or "one").strip(), found[4])
    times = 0.5 if many.lower() == "half an" else number(many) or 1
    return round(times * {"second": 1, "minute": 60, "hour": 3600}[unit.lower()])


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
    apart = snares.read(what)[3] if PARTS["traps"].search(what) else what  # "one on the chest" is about a trap then
    named = frozenset(part for part, words in PARTS.items() if words.search(what if part == "traps" else apart))
    asks = bool(ASKS.search(what)) or not (named or CHANGES.search(what))
    again = 0 if re.search(r"\b(?:only once|never again|no refill\w*|not again)\b", what, re.I) else seconds(found) if (found := AGAIN.search(what)) else 1200 if re.search(r"\brefill|\brespawn", what, re.I) else None
    rich = 1 if re.search(r"\b(?:richer|rich|more|plenty|lots)\b(?! than)", what, re.I) else -1 if re.search(r"\b(?:poorer|poor|less|little|meager)\b", what, re.I) else 0
    return Wish(level, min(many, 12) or (1 if ALONE.search(rest) else yardstick.PARTY), asks, named or frozenset(PARTS), again, rich)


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
    out += [f"Doesn't fit: {'; '.join(wrong[:12])}{f'; and {len(wrong) - 12} more' if len(wrong) > 12 else ''}."] if wrong else [
        "Nothing there is too hard for that level, but what is called weak was made for a lower one." if ": weak for level" in " ".join(out) else "Nothing there is out of line with that level."] if len(out) > 1 else []
    return out


SEEN = {}  # {(the module, an area): the spots of what somebody made by hand and the user has seen in a table}


def graded(area, what, files, haks, module="", sure=False, yard=None, items=None, ground=None, creatures=None):
    """Changes an area so that it fits a level. files: of the module, with ground(code) -> its walk.Walk
    -> ({file: bytes} that change, {script: code} that they need, lines)"""
    wish, yard = understood(what), yard or yardstick.Yard(haks)
    code, title = area_called(area, files)
    if wish.asks:
        return {}, {}, measured(area, what, files, haks, yard)
    root, kind = load_gff(files[f"{code}.git"])
    own = yardstick.level_there(root, files, wish.party)
    if not (level := wish.level or own):
        raise ValueError(f"Which level? Nobody in {title} fights the player, so it has none of its own. Ask the user, and say it: grade({area!r}, \"{what}, for level 5\"). Nothing was changed.")
    whom = "one player" if wish.party == 1 else f"{wish.party} players"
    out = [f"{title} for level {level}{'' if wish.level else f', which is what its own monsters are for: they suit {whom} of level {own}'}:"]
    wish = wish._replace(level=level)
    paths = ways.Ways(ground(code) if ground else None, ways.entrances(root, code, files))
    seen, scripts, stay, changed = SEEN.get((module, code), set()), {}, [], False
    if "loot" in wish.parts:
        rows, by_hand, new = hoard.filled(root, files, yard, wish, what, paths, items if items is not None else hoard.of_the_palette(tuple(haks)), code, seen if sure else ())
        out += yardstick.together(rows) or ["- No container that players can open"]
        if new:
            changed, scripts[hoard.SCRIPT] = True, hoard.CODE.read_text("utf-8")
            out.append("The lists: " + "; ".join(f"{one} {' '.join(hoard.variable(root, f'AU_LOOT_{one.upper()}').split()[:5])} ..." for one in hoard.LISTS) + f". All containers together: things worth about {hoard.worth(root, files, yard):,.0f} gold")
        stay += by_hand
    if "traps" in wish.parts:
        orders, never, gone, _ = snares.read(what)
        walk_ = paths.ground
        rows, by_hand, new, lacks = snares.set_up(root, yard, level, orders, never, gone, paths, code, seen if sure else (), snares.blueprints(tuple(haks)) if orders and items is None else {},
                                                  walk_.up if walk_ else lambda x, y: 0.0)
        out += ["Traps:", *yardstick.together(rows)] if rows else []
        out += lacks
        changed |= new
        stay += by_hand
    if "fights" in wish.parts:
        rows, by_hand, new = fights.fitted(root, level, wish.party, fights.Kind(files, tuple(haks), yard, creatures), yard, seen if sure else ())
        out += ["Fights:", *yardstick.together(rows)] if rows else []
        changed |= new
        stay += by_hand
    SEEN[module, code] = seen | set(stay)
    if stay:
        out.append(f"{len(stay)} made by hand stay as they are. Show the user this table. If they want those changed, too: the same call with sure=true. Too dear things are then taken out of chests, which get a list, and traps and encounters that don't fit are exchanged")
    if not changed:
        return {}, {}, out + ["Nothing had to change."]
    return {f"{code}.git": packed(root, kind)}, {name: text for name, text in scripts.items() if not there(name, text, files)}, out


def there(name, code, files):
    """Whether the module has this script already, compiled"""
    plain = lambda text: "".join(filenames.bare(text).split())
    return f"{name}.ncs" in files and plain(filenames.code_of(files.get(f"{name}.nss", b""))) == plain(code)
