"""A level for each room, from the one where people come in to the last: "harder from chamber to chamber, level 3 to 8". Outside it goes by how far one walks. Library "levels"."""
import math
import re
from typing import NamedTuple

import hoard
import roomsense
import yardstick
from module_check import with_variables

BIT = "bit by bit"  # all ways to say it become this one, before the engine puts numbers in the place of "the last chamber"
SPAN = 3  # so many levels lie between the first and the last room if nobody said it
BANDS = 6  # into so many parts at most an area without rooms is cut
KEPT = "AU_LEVEL_ROOMS"  # a variable on the area: "3:5 6:8", for a later wish without a level
ROOM = roomsense.ANY
MORE = r"(?:harder|tougher|stronger|deadlier|nastier|worse(?! (?:loot|treasures?|gear|things)\b)|better|richer|more (?:difficult|dangerous|challenging|valuable))"
LESS = r"(?:easier|weaker|poorer|less (?:difficult|dangerous|challenging|valuable))"
HOW = rf"(?P<how>{MORE}|{LESS})"
STEP = r"(?:bit by bit|step by step|little by little|gradually|steadily)"
WHO = r"(?:one|you|they|we|people|players?|the (?:party|players?|heroes)) (?:go(?:es)?|gets?|comes?|walks?)"
DEEPER = rf"the (?:deeper|further|farther)(?: (?:in|down|on))?(?: {WHO}(?: (?:in|down|on|inside))?)?"
SAID = [re.compile(words, re.I) for words in (
    rf"\b(?:{HOW} (?:and (?:{MORE}|{LESS}) )?)?(?:from (?:one |each )?{ROOM} to (?:the next(?: one| {ROOM})?|another|{ROOM})|{ROOM} (?:by|after) {ROOM})\b",
    rf"\b(?:each|every) (?:new |next )?(?:{ROOM}|one)(?: (?!than\b)[\w']+){{0,3}}? {HOW} than (?:the )?(?:one|last|previous|{ROOM})(?: one| {ROOM})?(?: before(?: it| that)?)?\b",
    rf"\b{HOW} (?:with|in|after|by) (?:each|every) (?:new |next )?{ROOM}\b",
    rf"\b{DEEPER},? the {HOW}(?: (?:it|they|the \w+) (?:gets?|is|are|becomes?))?\b",
    rf"\b{HOW} (?:{DEEPER}|(?:to|towards?) the (?:very )?(?:end|back|last(?: one| {ROOM})?|deepest(?: one| {ROOM})?)|as {WHO} (?:on|deeper|in|further|farther|down))\b",
    rf"\b{STEP} {HOW}\b", rf"\b{HOW} {STEP}\b", rf"\b{STEP}\b")]
CLIMBS = re.compile(r"\b(?:rising|rises?|increas(?:es?|ing)|climb(?:s|ing)?|growing|grows?|going up|goes up)\b", re.I)  # only with two levels: "a rising floor"
ENDS = re.compile(r"\bfrom (?:a )?(?:level|lvl) \d+\s+(?:at|in|by|near)\s[^,.;]*?\bto (?:a )?(?:level|lvl) \d+", re.I)  # "from level 3 at the entrance to level 8 in the last chamber"
FIRST = re.compile(rf"\b(?:entrance|entry|start|beginning|front|first(?: one| {ROOM})?)\b", re.I)
LAST = re.compile(rf"\b(?:end|back|bottom|deepest(?: one| {ROOM})?|last(?: one| {ROOM})?)\b", re.I)
UP_TO = re.compile(r"\b(?:up to|until|end(?:s|ing)? (?:at|with|in)|at most|to)\s*$", re.I)
FROM = re.compile(r"\b(?:from|start(?:s|ing)? (?:at|with|from)|begin(?:s|ning)? (?:at|with|from)|at least)\s*$", re.I)
LEAD = re.compile(r"(?:\b(?:start(?:s|ing)?|begin(?:s|ning)?|end(?:s|ing)?|going|up|from|with|at|to|for|in|by|near|and|then|is|are|shall be|should be|a|the)\s+)*\0[\s\0]*", re.I)


class Rise(NamedTuple):
    rest: str     # the sentence without its levels
    at: dict      # {the place of a room in the row: its level}. Outside 0 is where people come in, and 1 the farthest spot
    told: str     # what the user has to hear, "" mostly
    clause: str   # the words in which it is said that it rises: "better loot bit by bit" is about loot only


class Part(NamedTuple):
    name: str     # "room 3", "rooms 1 and 2", "40 to 80 m from the entrance"
    level: int
    tiles: frozenset
    rooms: tuple  # their numbers, () outside


def stepwise(what):
    """The same sentence, with "bit by bit" for whatever says that it gets harder from room to room. Before the engine reads it, for "each chamber harder than the one before" isn't about all of them"""
    for words in SAID:
        if hit := words.search(what):
            return f"{what[:hit.start()]}{(hit.groupdict().get('how') or '')} {BIT}{what[hit.end():]}"
    if ENDS.search(what) or len(yardstick.levels_in(what)) > 1 and CLIMBS.search(what):
        return f"{CLIMBS.sub(' ', what)}, {BIT}"
    return what


def read(what, order=(), own=0):
    """What a sentence says about levels that rise -> Rise, or None if nothing rises in it. order: the rooms as one comes to them, empty outside. own: the level that the area has so far. One level is
    enough: the other end is so far away that one feels it"""
    if BIT not in what:
        return None
    clause = next(one for one in re.split(r"[,;.]", what) if BIT in one)
    more, less = (re.search(rf"\b{words}\b", clause, re.I) for words in (MORE, LESS))
    falls, end = bool(less and not more), max(1, len(order) - 1)
    hits, at, spots = [*yardstick.A_LEVEL.finditer(what)], {}, []
    for n, hit in enumerate(hits):
        some, span, place = [int(one) for one in hit.groups() if one], hit.span(), None
        if bad := [one for one in some if not 1 <= one <= yardstick.HIGHEST]:
            raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {bad[0]}. Nothing was changed.")
        if len(some) > 1:
            at |= dict(zip((0, end), sorted(some, reverse=falls) if more or less else some))
            spots.append(span)
            continue
        behind = re.split(r"[,;.]", what[hit.end():hits[n + 1].start() if n + 1 < len(hits) else None])[0]
        before = re.split(r"[,;.]", what[hits[n - 1].end() if n else 0:hit.start()])[-1]
        for text, begin in ((behind, hit.end()), (before, hit.start() - len(before))):
            if place is None and (there := roomsense.NUMBERS.search(text) or FIRST.search(text) or LAST.search(text)):
                numbers = roomsense.numbers(there[0])
                if numbers and numbers[0] not in order:
                    raise ValueError(f"There is no room {numbers[0]} to walk to. The rooms, as one comes to them: {', '.join(map(str, order)) or 'none'}. Nothing was changed.")
                place = order.index(numbers[0]) if numbers else 0 if FIRST.fullmatch(there[0]) else end
                span = min(span[0], begin + there.start()), max(span[1], begin + there.end())
        if place is None and len(hits) > 1:
            place = end if n == len(hits) - 1 else 0 if not n else None
        elif place is None and (UP_TO.search(before) or FROM.search(before)):
            place = 0 if FROM.search(before) else end
        if place is not None or len(hits) == 1:
            at["around" if place is None else place] = some[0]
        spots.append(span)
    rest = [*what]
    for a, b in spots:
        rest[a:b] = "\0" * (b - a)
    rest = " ".join(LEAD.sub(" ", "".join(rest)).replace(BIT, " ").split())
    rest = re.sub(r"\s+([,;.])", r"\1", re.sub(r"(?:\s*[,;.]\s*(?:and\s+)?)+(?=[,;.]|$)", "", rest)).strip(" ,;.")
    way = -1 if falls else 1
    if not at or "around" in at:
        if not (level := at.pop("around", own)):
            raise ValueError("Harder from room to room: from which level to which? Ask the user, and say it: \"harder from chamber to chamber, level 3 to 8\". Nothing was changed.")
        at = {0: level - way, end: level + way * (SPAN - 1)}
    elif at.keys() == {end}:
        at[0] = own if own and (at[end] - own) * way > 0 else at[end] - way * SPAN
    elif len(at) == 1:
        [(place, level)] = at.items()
        at |= {end: level + way * SPAN}
    at = {place: min(yardstick.HIGHEST, max(1, level)) for place, level in at.items()}
    told = f"Tell the user: from level {at[min(at)]} to {at[max(at)]}, for only {'one' if hits else 'the level of the area'} was named. Others? \"{'easier' if falls else 'harder'} from room to room, level 3 to 8\"." if len(yardstick.levels_in(what)) < 2 else ""
    return Rise(rest, at, told, clause)


def spread(at, many):
    """[a level for each of so many rooms in a row]. at: {the place in the row: its level}, what lies between them rises evenly"""
    known, out = sorted(at.items()), []
    for n in range(many):
        low = max((one for one in known if one[0] <= n), default=known[0])
        high = min((one for one in known if one[0] >= n), default=known[-1])
        share = (n - low[0]) / (high[0] - low[0]) if high[0] > low[0] else 0
        out.append(math.floor(low[1] + (high[1] - low[1]) * share + 0.5))
    return out


def parts(at, every, order, ways, size, but=()):
    """[Part] of an area, as one comes to them. at: see read, every: {number of a room: its tiles}, order: the rooms as one comes to them, size: how many tiles the area has to the east and to the north. A
    corridor belongs to the room that is nearest to it. Without two rooms it goes by how far one walks. but: rooms that this isn't about"""
    all_ = [(x, y) for x in range(size[0]) for y in range(size[1])]
    if len(order) > 1:
        return of_rooms(dict(zip(order, spread(at, len(order)))), every, all_, but)
    far = {(x, y): ways.meters((x + 0.5) * yardstick.TILE, (y + 0.5) * yardstick.TILE) for x, y in all_}
    low, high = at[min(at)], at[max(at)]  # of six rooms the last one has number 5, also if only one of them is meant
    many = min(BANDS, abs(high - low) + 1)
    wide = max(max(far.values(), default=0.0), 1.0) / many
    out = []
    for n, level in enumerate(spread({0: low, max(1, many - 1): high}, many)):
        tiles = frozenset(tile for tile, one in far.items() if min(many - 1, int(one / wide)) == n)
        name = f"up to {wide:.0f} m from where people come in" if not n else f"{n * wide:.0f} to {(n + 1) * wide:.0f} m from there" if n < many - 1 else f"farther than {n * wide:.0f} m"
        out += [Part(name, level, tiles, ())] if tiles else []
    return out


def within(part):
    """-> whether(x, y, slack=0) a spot lies in it"""
    return yardstick.within({0: part.tiles}, (0,))


def of_rooms(levels, every, all_, but=(), each=False):
    """[Part] for {number of a room: its level}, rooms of the same level in one of them, or a part for each"""
    near = lambda tile: min(levels, key=lambda n: (min(math.dist(tile, one) for one in every[n]), levels[n]))
    whose = {tile: n for n in levels for tile in every[n]}
    whose |= {tile: near(tile) for tile in all_ if tile not in whose}
    out = []
    those = [n for n in levels if n not in but]
    for level, rooms in [(levels[n], (n,)) for n in those] if each else [(level, tuple(n for n in those if levels[n] == level)) for level in dict.fromkeys(levels[n] for n in those)]:
        out.append(Part(f"room{'s' if len(rooms) > 1 else ''} {' and '.join(', '.join(map(str, rooms)).rsplit(', ', 1))}", level, frozenset(tile for tile, n in whose.items() if n in rooms), rooms))
    return out


def known(root):
    """({number of a room: the level that it was made fit for}, {0: that where people come in, 1: that at the farthest spot} if it goes by how far one walks), both mostly empty"""
    said = hoard.variable(root, KEPT)
    some = {int(n): int(level) for n, level in re.findall(r"(\d+):(\d+)", said)}
    return ({}, some) if said.startswith("far") else (some, {})


def keep(root, levels, far=False):
    """Whether that is news"""
    said = " ".join([*["far"] * far, *(f"{n}:{level}" for n, level in sorted(levels.items()))]) if levels else ""
    if said == hoard.variable(root, KEPT):
        return False
    with_variables(root, {KEPT: said or None})
    return True
