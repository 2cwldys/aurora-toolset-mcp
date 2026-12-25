"""What somebody wants of the level of an area, read from a sentence, and the answer to it. The tool grade begins here. Library "levels"."""
import re
from typing import NamedTuple

import filenames
import fights
import hoard
import roomsense
import snares
import ways
import whereto
import yardstick
from module_check import load_gff, packed

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
# "level 5 and 3 traps" is no level 3
A_LEVEL = re.compile(r"\b(?:level|lvl|lv)s?\.?\s*(\d+)(?:\s*(?:to|-|or|and)\s*(?:(?:level|lvl|lv)s?\.?\s*)?(\d+)(?!\d|\s+(?!(?:for|and|but|or|with|in|on|at|party|parties|characters?|players?|people|adventurers?|heroes)\b)[a-z]))?|"
                     r"\b(\d+)(?:st|nd|rd|th)[ -]?level", re.I)
A_PARTY = re.compile(r"\b(?:party|group|team) of (\w+)|\b(\w+) (?:players|adventurers|characters|heroes|people)\b", re.I)
ALONE = re.compile(r"\b(?:alone|solo|single player|one player|a (?:lone )?(?:player|character|hero|rogue|fighter|wizard))\b", re.I)
ASKS = re.compile(r"\bhow (?:hard|difficult|strong|dangerous|easy)\b|\b(?:which|what) level\b|\b(?:does|do|is|are)\b[^.]*\?|^\s*(?:check|measure|look)\b", re.I)


CHANGES = re.compile(r"\b(?:make|fit|grade|scale|adjust|adapt|set|suit\w*|give|put|fill|add|place|better|best|again|more|less|poor\w*|rich\w*|harder|easier|refill\w*|need|want|change|balance|remove)\b", re.I)
PARTS = {"loot": re.compile(r"\b(?:loot|treasures?|refill\w*|fill\w*|finds|gold|items?|things|chests?|containers?|barrels?|crates?|the best (?:one|loot|things?))\b", re.I),
         "traps": re.compile(r"\btrap(?:s|ped)?\b", re.I),
         "fights": re.compile(r"\b(?:encounters?|monsters?|enem(?:y|ies)|foes?|fights?|creatures?)\b", re.I)}
AGAIN = re.compile(r"\b(?:again|refill\w*|respawn\w*|new loot|back)\b[^.,;]*?\b(\d+|half an|an?|one|two|three|four|five|six|ten|every)\s+(second|minute|hour)s?\b|\bevery (\w+ )?(second|minute|hour)s?\b", re.I)


SPARE = re.compile(r"\b(?:leave|keep)\s+([^.;]+?)\s+(?:alone|untouched|as (?:it|they) (?:is|are|was|were))\b|\b(?:don'?t|do not|never)\s+(?:touch|change)\s+([^.;]+?)(?=\s+but\b|[.;]|$|(?:,|\s+and)\s+(?:make|fit|grade|put|fill|set|add)\b)", re.I)
EXCEPT = re.compile(rf"(?:\s*,)?\s*\b(?:but\s+not|except(?:\s+for)?|apart\s+from|other\s+than|excluding|without|not|all\s+but|everything\s+but)\s+(?:(?:in|inside|for|those|the\s+(?:ones?|chests?|loot|traps?|monsters?))\s+)*"
                    rf"(?P<said>{roomsense.NUMBERS.pattern})", re.I)
WHOLE = re.compile(r"\b(?:make|fit|grade|scale|adjust|adapt|suit|balance|get)\s+(?:all of\s+)?(?:this|it|everything|the (?:whole )?(?:area|place|level|dungeon|cave|mine|keep|castle))\b|\b(?:this|it|everything)\b[^,;.]*\b(?:fits?|suits?)\b|"
                   rf"(?:^|[,;.]|\b(?:and|but)\b)\s*(?:this|it|everything|all(?: of it)?|the rest|(?:the\s+)?{roomsense.NUMBERS.pattern})\s+(?:is\s+)?for\b", re.I)  # "room 3 for level 8, and two traps there"
CLAUSE = re.compile(r"\s*[,;.]\s*(?:(?:and|but)\s+)?|\s+(?:and|but)\s+", re.I)
THERE = re.compile(r"\b(?:in there|there|in (?:that|this) (?:room|chamber|cave|cell|hall))\b(?!\s+(?:is|are|was|were|shall|should|must|will)\b)", re.I)  # "and better loot there"
BOTH = re.compile(rf"^(?:(?!\b(?:this|it|area|everything|everywhere|all|whole)\b)[^,;.])*?\b(?:loot|treasures?|gold|finds)\s+and\s+(?:(?!\band\b)[^,;.])*?\btraps?\s+in\s+(?P<said>{roomsense.NUMBERS.pattern})", re.I)
BY_HAND = re.compile(r"\bby hand\b|\b(?:I|we|he|she|they|somebody)(?:'ve| have| has)? (?:made|placed|put|set|built|did)\b", re.I)


class Wish(NamedTuple):
    level: int   # 0: not said
    party: int
    asks: bool   # only to be told
    parts: frozenset = frozenset()  # what shall be changed
    again: int | None = None  # seconds until a chest fills once more, 0 never. None: not said
    rich: int = 0  # 1 more than usual, -1 less
    spared: tuple = ()  # what shall stay as it is, in their words
    hand: bool | None = None  # whether what was made by hand may be changed. None: not said
    rooms: tuple = ()  # it is only about these. Where traps shall be is said in snares.Order
    but: tuple = ()  # and not about these


def seconds(found):
    many, unit = (found[1], found[2]) if found[2] else ((found[3] or "one").strip(), found[4])
    times = 0.5 if many.lower() == "half an" else number(many) or 1
    return round(times * {"second": 1, "minute": 60, "hour": 3600}[unit.lower()])


def number(word):
    return int(word) if word.isdigit() else NUMBERS.get(word.lower(), 0)


def spared(what):
    """-> (the wish without what shall stay as it is, [the names of that], whether all that was made by hand is meant)"""
    names = [" ".join(re.sub(r"\b(?:the|my|our|that|those|this|these|all|of|both|any|anything|with|its?)\b", " ", part, flags=re.I).split())
             for found in SPARE.finditer(what) for part in re.split(r",| and | or ", found[1] or found[2], flags=re.I)]
    return " ".join(SPARE.sub(" ", what).split()), [name for name in names if name and not BY_HAND.search(name)], any(BY_HAND.search(found[0]) for found in SPARE.finditer(what))


def spoken_of(what):
    """The same sentence, with the room that "there" means: "three traps in room 5 and better loot there" """
    at = 0
    while hit := THERE.search(what, at):
        at = hit.end()
        if before := [*roomsense.NUMBERS.finditer(what[:hit.start()])]:
            what = f"{what[:hit.start()]}in {before[-1][0]}{what[at:]}"
            at = hit.start() + len(before[-1][0]) + 3
    return what


def by_level(what):
    """[the parts of a wish that are for different levels]: "this for level 5, but room 6 for level 8" are two. What names no level belongs to the whole area if that has one of its own, else to what was
    said before"""
    said = [*A_LEVEL.finditer(what)]
    levels = lambda text: tuple(int(n) for hit in A_LEVEL.finditer(text) for n in hit.groups() if n)
    if len({levels(hit[0]) for hit in said}) < 2:
        return [what]
    clauses, at, parts = [], 0, []
    for joint in CLAUSE.finditer(what):
        if not any(hit.start() < joint.end() and joint.start() < hit.end() for hit in said):  # not in "level 3 and 5"
            clauses.append(what[at:joint.start()])
            at = joint.end()
    for clause in [*clauses, what[at:]]:
        its, rooms = levels(clause), snares.its_rooms(clause)
        if not parts or its and parts[-1][0] and parts[-1][0] != its:
            parts.append([its, clause, rooms])  # its rooms are those of its first words: "this for level 5, one trap at the entrance of room 5" stays about all of it
            continue
        goes = parts[-1]
        if not its and goes[0] and not re.search(r"\bits\b", clause, re.I):
            goes = next((one for one in parts if rooms and rooms <= one[2]), None) or next((one for one in parts if not one[2]), goes)
        goes[0], goes[1] = goes[0] or its, f"{goes[1]}, {clause}"
    return [text for _, text, _ in parts]


def understood(what):
    what, left, hands_off = spared(what)
    but = [n for hit in EXCEPT.finditer(what) for n in roomsense.numbers(hit["said"])]
    what = " ".join(EXCEPT.sub(" ", what).split())
    but += [n for name in left if not roomsense.parted(name)[0] for n in roomsense.parted(name)[1]]  # "leave the kitchen as it is"
    left = [name for name in left if roomsense.parted(name)[0]]
    found = A_LEVEL.search(what)
    level = 0
    if found:
        some = [int(one) for one in found.groups() if one]
        level = round(sum(some) / len(some))
        if not 1 <= level <= yardstick.HIGHEST:
            raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {level}. Nothing was changed.")
    rest = " ".join(A_LEVEL.sub(" ", what).split())
    many = next((n for m in A_PARTY.finditer(rest) if (n := number(m[1] or m[2]))), 0)
    traps = snares.read(what) if PARTS["traps"].search(what) else None
    apart = traps.rest if traps else what  # "one on the chest" is about a trap then
    named = frozenset(PARTS) if WHOLE.search(apart) else frozenset(part for part, words in PARTS.items() if words.search(what if part == "traps" else apart))
    asks = bool(ASKS.search(what)) or not (named or CHANGES.search(what))
    again = 0 if re.search(r"\b(?:only once|never again|no refill\w*|not again)\b", what, re.I) else seconds(found) if (found := AGAIN.search(what)) else 1200 if re.search(r"\brefill|\brespawn", what, re.I) else None
    rich = 1 if re.search(r"\b(?:richer|rich|more|plenty|lots)\b(?! than)", what, re.I) else -1 if re.search(r"\b(?:poorer|poor|less|little|meager)\b", what, re.I) else 0
    rooms = roomsense.parted(hoard.BEST.sub(" ", apart))[1]  # which chest is the best one says nothing about the others
    if not rooms and traps:
        rooms = traps.rooms if named == {"traps"} and not traps.orders else tuple(roomsense.numbers(both["said"])) if (both := BOTH.search(what)) else ()  # "better loot and two traps in room 5"
    return Wish(level, min(many, 12) or (1 if ALONE.search(rest) else yardstick.PARTY), asks, named or frozenset(PARTS), again, rich, tuple(left), False if hands_off else True if BY_HAND.search(what) else None,
                rooms, tuple(dict.fromkeys(but)))


def wishes(what, every, title):
    """[(the words, their Wish)] for each level that is named, the one about the whole area first: what the others are about isn't its matter. every: {number of a room: its tiles}"""
    what = snares.in_full(spoken_of(what))
    rest, left, hands_off = spared(what)
    some = [(words, understood(words)) for words in by_level(rest) if words.strip(" ,;.")]
    whole, hand = understood(what), next((one.hand for _, one in some if one.hand is not None), None)
    for _, one in [(what, whole), *some]:
        if lost := [n for n in (*one.rooms, *one.but) if n not in every]:
            raise ValueError(f"{title} has no room {lost[0]}. " + (f"Its rooms have the numbers {', '.join(map(str, sorted(every)))}" if every else "It is no inside with rooms, so say where: \"on the chest\", \"on the way\"") + ". Nothing was changed.")
    out = []
    for words, one in some:
        others = [other for _, other in some if other is not one]
        rooms = () if {*one.rooms} >= every.keys() else one.rooms
        but = {*one.but, *whole.but, *(n for other in others if not one.rooms for n in other.rooms)}
        parts = one.parts - {part for other in others if not one.rooms and not other.rooms and len(one.parts) == len(PARTS) and len(other.parts) < len(PARTS) for part in other.parts}
        out.append((words, one._replace(asks=whole.asks, spared=whole.spared, hand=False if hands_off else hand, rooms=rooms, but=tuple(sorted(but)), parts=parts)))
    return sorted(out, key=lambda row: bool(row[1].rooms))


def where(wish):
    """", room 3", ", rooms 3 and 5", ", without room 5" or "" """
    some = lambda rooms: f"room{'s' if len(rooms) > 1 else ''} {' and '.join(', '.join(map(str, sorted(rooms))).rsplit(', ', 1))}"
    return (f", {some(wish.rooms)}" if wish.rooms else "") + (f", without {some(wish.but)}" if wish.but else "")


def area_called(name, files):
    """The file of an area by the name that people see, or by its own"""
    areas = {one[:-4]: str(yardstick.store.spoken(load_gff(data)[0].get("Name"))) for one, data in files.items() if one.endswith(".are")}
    wanted = name.lower().strip().removesuffix(".are")
    hits = [code for code, title in areas.items() if wanted in (code.lower(), title.lower())] or [code for code, title in areas.items() if wanted and wanted in title.lower()]
    if not hits:
        raise ValueError(f"{whereto.no_area(name, areas)}. Nothing was changed.")
    if len(hits) != 1:
        raise ValueError(f"Several areas are called {name!r}. There are: {', '.join(f'{title or code} ({code})' for code, title in areas.items())[:600]}. Nothing was changed.")
    return hits[0], areas[hits[0]] or hits[0]


def measured(area, what, files, haks, yard=None, every=None):
    """How hard an area or some of its rooms are -> lines. every: {number of a room: its tiles}"""
    yard, every, lines = yard or yardstick.Yard(haks), every or {}, []
    code, title = area_called(area, files)
    root = load_gff(files[f"{code}.git"])[0]
    for _, wish in wishes(what, every, title):
        part = yardstick.part_of(root, yardstick.within(every, wish.rooms, wish.but)) if wish.rooms or wish.but else root
        level = wish.level or (0 if part is root or yardstick.level_there(part, files, wish.party) else made_for(root) or yardstick.level_there(root, files, wish.party))
        out, wrong = yardstick.report(f"{title}{where(wish)}", part, files, yard, level, wish.party)
        out += [f"Doesn't fit: {'; '.join(wrong[:12])}{f'; and {len(wrong) - 12} more' if len(wrong) > 12 else ''}."] if wrong else [
            "Nothing there is too hard for that level, but what is called weak was made for a lower one." if ": weak for level" in " ".join(out) else "Nothing there is out of line with that level."] if len(out) > 1 else []
        lines += out
    return lines


def made_for(root):
    """The level that an area was made fit for before, or 0"""
    return int(hoard.variable(root, yardstick.OURS) or 0)


def left_alone(wish, root, title, every=None):
    """The wish without the parts that shall stay as they are. What is named and isn't there is an error, for it would be changed without a word"""
    names, parts = [], set()
    things = [one for key in ("Placeable List", "Door List", "TriggerList", "Encounter List", "Creature List") for one in root.get(key) or ()]
    for name in wish.spared:
        some = {part for part, words in PARTS.items() if words.fullmatch(name)}
        if some and (some != {"loot"} or re.fullmatch(r"loot|treasures?", name, re.I)):  # "the traps" are all of them, but "the chests" are no barrels
            parts |= some
        elif any(yardstick.Hands(spared=[name], every=every).named(one) for one in things):
            names.append(name)
        elif some:
            parts |= some
        else:
            raise ValueError(f"Nothing in {title} is called {name!r}, so it can't be left alone. There are: {', '.join(sorted({yardstick.name_of(one) for one in things}))[:500]}. Nothing was changed.")
    return wish._replace(spared=tuple(names), parts=wish.parts - parts)


def graded(area, what, files, haks, seen_first=False, yard=None, items=None, ground=None, creatures=None, entry=None, every=None):
    """Changes an area so that it fits a level. files: of the module, with ground(code) -> its walk.Walk, entry: see ways.entrances. seen_first: whether the user sees what comes of it before it is made: else what was made
    by hand stays, unless they spoke of it. every: {number of a room: its tiles}, for "in room 5" -> ({file: bytes} that change, {script: code} that they need, lines)"""
    yard, every = yard or yardstick.Yard(haks), every or {}
    code, title = area_called(area, files)
    those = wishes(what, every, title)
    if those[0][1].asks:
        return {}, {}, measured(area, what, files, haks, yard, every)
    root, kind = load_gff(files[f"{code}.git"])
    those = [(words, left_alone(wish, root, title, every)) for words, wish in those]
    hands = yardstick.Hands(seen_first if those[0][1].hand is None else those[0][1].hand, those[0][1].spared, every)
    paths = ways.Ways(ground(code) if ground else None, ways.entrances(root, code, files, entry))
    scripts, changed, out = {}, False, []
    for what, wish in those:
        inside = yardstick.within(every, wish.rooms, wish.but)
        before, own, said = made_for(root), yardstick.level_there(root, files, wish.party), snares.read(what) if "traps" in wish.parts else None
        only_gone = wish.parts == {"traps"} and said.gone and not said.orders  # which needs no level
        if not (level := wish.level or before or own or int(only_gone)):
            raise ValueError(f"Which level? Nobody in {title} fights the player, so it has none of its own. Ask the user, and say it: grade({area!r}, \"{what}, for level 5\"). Nothing was changed.")
        whom = "one player" if wish.party == 1 else f"{wish.party} players"
        out.append(f"{title}{where(wish)}" + ("" if only_gone else f"{',' if wish.rooms or wish.but else ''} for level {level}{'' if wish.level else ', as it was made fit before' if before else f', which is what its own monsters are for: they suit {whom} of level {own}'}") + ":")
        wish = wish._replace(level=level)
        if "loot" in wish.parts:
            rows, new, end = hoard.filled(root, files, yard, wish, what, paths, items if items is not None else hoard.of_the_palette(tuple(haks)), code, hands, every, inside)
            out += yardstick.together(rows) or ["- No container that players can open"]
            if new:
                changed, scripts[hoard.SCRIPT] = True, hoard.CODE.read_text("utf-8")
                worth = hoard.worth(yardstick.part_of(root, inside), files, yard)
                out.append("The lists: " + "; ".join(f"{one} {' '.join(hoard.variable(root, f'AU_LOOT_{one.upper()}{end}').split()[:5])} ..." for one in hoard.LISTS) + f". All containers {'there ' if wish.rooms or wish.but else ''}together: things worth about {worth:,.0f} gold")
        if "traps" in wish.parts:
            walk_ = paths.ground
            rows, new, lacks = snares.set_up(root, yard, level, said, paths, code, hands, snares.blueprints(tuple(haks)) if said.orders and items is None else {}, walk_.up if walk_ else lambda x, y: 0.0,
                                             every, wish.rooms, wish.but)
            out += ["Traps:", *yardstick.together(rows)] if rows else []
            out += lacks
            changed |= new
        if "fights" in wish.parts:
            rows, new = fights.fitted(yardstick.part_of(root, inside), level, wish.party, fights.Kind(files, tuple(haks), yard, creatures), yard, hands)
            out += ["Fights:", *yardstick.together(rows)] if rows else []
            changed |= new
    out += hands.told()
    if not changed:
        return {}, {}, out + ["Nothing had to change."]
    return {f"{code}.git": packed(root, kind)}, {name: text for name, text in scripts.items() if not there(name, text, files)}, out


def there(name, code, files):
    """Whether the module has this script already, compiled"""
    plain = lambda text: "".join(filenames.bare(text).split())
    return f"{name}.ncs" in files and plain(filenames.code_of(files.get(f"{name}.nss", b""))) == plain(code)
