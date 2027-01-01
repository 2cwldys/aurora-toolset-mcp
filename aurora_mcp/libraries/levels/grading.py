"""What somebody wants of the level of an area, read from a sentence, and the answer to it. The tool grade begins here. Library "levels"."""
import functools
import re
from typing import NamedTuple

import filenames
import fights
import hoard
import newcomers
import rising
import roomsense
import shelf
import snares
import stash
import ways
import whereto
import yardstick
from module_check import load_gff, packed

NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
A_LEVEL, levels_in = yardstick.A_LEVEL, yardstick.levels_in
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


ASKED = shelf.Hook("grading.ASKED", within="grade")  # (means, answer) of libraries that know another question about an area, or about the whole module, whose area is "": means(area, what) -> bool, answer(area, what, files, haks) -> lines
A_QUESTION = re.compile(r"\?|^\W*(?:(?:and|so|ok|okay|now|hey|please|also|but|then)\W+)*(?:is|are|does|do|will|would|can|could|has|have|how|what|which|tell|say|check|compare|measure|calculate|count|look)\b|"
                        r"\b(?:tell me|let me know|I wonder|know (?:if|whether|how|what|which))\b|\b(?:is|are|feels?|looks?|seems?|it's)\s+(?:(?:a (?:bit|little)|way|far|much|rather|somewhat|still)\s+)*too\s+(?:large|big|small|empty|full|crowded)\b", re.I)
AN_ORDER = re.compile(r"(?:^|[,;.:!?]|\b(?:and|but|then|so|please|you|let'?s))\s*(?:(?:please|just|now|also|instead)\s+)*(?:make|put|add|set|turn|raise|lower|fit|fill|give|change|place|remove|double|halve|keep|leave|let|do it)\b", re.I)


def asked(area, what):
    """Who else answers this, or None. An order is never one of their questions, also not in the form of one: "can you make it harder, up to level 8?" """
    if A_QUESTION.search(what) and not AN_ORDER.search(what):
        return next((answer for means, answer in ASKED if means(area, what)), None)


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
    few: tuple = (None, False)  # see hoard.how_many


def seconds(found):
    many, unit = (found[1], found[2]) if found[2] else ((found[3] or "one").strip(), found[4])
    times = 0.5 if many.lower() == "half an" else number(many) or 1
    return round(times * {"second": 1, "minute": 60, "hour": 3600}[unit.lower()])


def number(word):
    return int(word) if word.isdigit() else NUMBERS.get(word.lower(), 0)


def only_looks(what):
    """Whether somebody only wants to be told how hard it is"""
    what = rising.stepwise(what)
    return bool(ASKS.search(what)) if rising.BIT in what else understood(what).asks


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
    if len({levels_in(hit[0]) for hit in said}) < 2:
        return [what]
    clauses, at, parts = [], 0, []
    for joint in CLAUSE.finditer(what):
        if not any(hit.start() < joint.end() and joint.start() < hit.end() for hit in said):  # not in "level 3 and 5"
            clauses.append(what[at:joint.start()])
            at = joint.end()
    for clause in [*clauses, what[at:]]:
        its, rooms = levels_in(clause), snares.its_rooms(clause)
        if not parts or its and parts[-1][0] and parts[-1][0] != its:
            parts.append([its, clause, rooms])  # its rooms are those of its first words: "this for level 5, one trap at the entrance of room 5" stays about all of it
            continue
        goes = parts[-1]
        if not its and goes[0] and not re.search(r"\bits\b", clause, re.I):
            goes = next((one for one in parts if rooms and rooms <= one[2]), None) or next((one for one in parts if not one[2]), goes)
        goes[0], goes[1] = goes[0] or its, f"{goes[1]}, {clause}"
    return [text for _, text, _ in parts]


def party_in(what):
    """How many players somebody speaks of. Four if they don't say"""
    rest = " ".join(A_LEVEL.sub(" ", what).split())
    return min(next((n for m in A_PARTY.finditer(rest) if (n := number(m[1] or m[2]))), 0), 12) or (1 if ALONE.search(rest) else yardstick.PARTY)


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
    traps = snares.read(what) if PARTS["traps"].search(what) else None
    apart = traps.rest if traps else what  # "one on the chest" is about a trap then
    named = frozenset(PARTS) if WHOLE.search(apart) else frozenset(part for part, words in PARTS.items() if words.search(what if part == "traps" else apart))
    asks = bool(ASKS.search(what)) or not (named or CHANGES.search(what) or stash.ON_THEM.search(what) or stash.HOLDS.search(what))  # "Gorbag has the key of the cage on him" is told, and meant as an order
    again = 0 if re.search(r"\b(?:only once|never again|no refill\w*|not again)\b", what, re.I) else seconds(found) if (found := AGAIN.search(what)) else 1200 if re.search(r"\brefill|\brespawn", what, re.I) else None
    rich = 1 if re.search(r"\b(?:richer|rich|more(?! (?:dangerous|difficult|challenging))|plenty|lots)\b(?! than)", what, re.I) else -1 if re.search(r"\b(?:poorer|poor|less(?! (?:dangerous|difficult|challenging))|little|meager)\b", what, re.I) else 0
    rooms = roomsense.parted(hoard.BEST.sub(" ", apart))[1]  # which chest is the best one says nothing about the others
    if not rooms and traps:
        rooms = traps.rooms if named == {"traps"} and not traps.orders else tuple(roomsense.numbers(both["said"])) if (both := BOTH.search(what)) else ()  # "better loot and two traps in room 5"
    return Wish(level, party_in(what), asks, named or frozenset(PARTS), again, rich, tuple(left), False if hands_off else True if BY_HAND.search(what) else None,
                rooms, tuple(dict.fromkeys(but)), hoard.how_many(apart))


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


def size_of(code, files):
    root = load_gff(files[f"{code}.are"])[0]
    return int(root["Width"]), int(root["Height"])


def measured(area, what, files, haks, yard=None, every=None, order=(), paths=None):
    """How hard an area or some of its rooms are -> lines. every: {number of a room: its tiles}, order: those that count as one comes to them"""
    yard, every, lines = yard or yardstick.Yard(haks), every or {}, []
    code, title = area_called(area, files)
    root = load_gff(files[f"{code}.git"])[0]
    those = wishes(what.replace(rising.BIT, " "), every, title)
    if len(those) == 1 and (rows := by_part(those[0][1], root, code, files, every, order, paths or ways.Ways(None, ways.entrances(root, code, files)), rising.BIT in what)):
        party, quiet = those[0][1].party, []
        for part in rows:
            its = yardstick.part_of(root, rising.within(part))
            if not (level := part.level or yardstick.level_there(its, files, party, yard)):
                quiet.append(part.name)
                continue
            out, wrong = yardstick.report(f"{title}, {part.name}", its, files, yard, level, party)
            lines += out + ([f"Doesn't fit: {'; '.join(wrong[:6])}{f'; and {len(wrong) - 6} more' if len(wrong) > 6 else ''}."] if wrong else [])
        if lines:
            return lines + ([f"Nobody fights the player in {', '.join(quiet)}."] if quiet else []) + hoard.told_empty(root, title, made_for(root))
    for _, wish in those:
        part = yardstick.part_of(root, yardstick.within(every, wish.rooms, wish.but)) if wish.rooms or wish.but else root
        level = wish.level or (0 if part is root or yardstick.level_there(part, files, wish.party, yard) else made_for(root) or yardstick.level_there(root, files, wish.party, yard))
        out, wrong = yardstick.report(f"{title}{where(wish)}", part, files, yard, level, wish.party)
        out += [f"Doesn't fit: {'; '.join(wrong[:12])}{f'; and {len(wrong) - 12} more' if len(wrong) > 12 else ''}."] if wrong else [
            "Nothing there is too hard for that level, but what is called weak was made for a lower one." if "weak for level" in " ".join(out) else "Nothing there is out of line with that level."] if len(out) > 1 else []
        lines += out
    return lines + hoard.told_empty(root, title, those[0][1].level or made_for(root))


def made_for(root):
    """The level that an area was made fit for before, or 0"""
    return int(hoard.variable(root, yardstick.OURS) or 0)


def by_part(wish, root, code, files, every, order, paths, each=False):
    """[rising.Part] if what this wish is about has more than one level from before, else []. each: a part for each room in any case, level 0 if nobody said one"""
    levels, far = rising.known(root)
    if wish.level or not (levels or far or each and len(order) > 1):
        return []
    size = size_of(code, files)
    if far:
        return rising.parts(far, {}, (), paths, size)
    rows = rising.of_rooms({n: levels.get(n, made_for(root)) for n in (order or sorted(every)) if n in every}, every, [(x, y) for x in range(size[0]) for y in range(size[1])],
                           [n for n in every if n in wish.but or wish.rooms and n not in wish.rooms], each)
    return rows if len(rows) > 1 or rows and wish.rooms else []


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


class Work:
    """An area that is made fit for a level: what is the same for all of its parts"""
    def __init__(self, root, code, files, haks, yard, hands, paths, items, creatures, every, guests, what):
        self.root, self.code, self.files, self.haks, self.yard, self.hands, self.paths, self.creatures, self.every = root, code, files, tuple(haks), yard, hands, paths, creatures, every
        self.items, self.given = items if items is not None else hoard.of_the_palette(self.haks), items is None
        self.guests, self.what = guests, what  # who may be changed, and all that the user wants
        self.scripts, self.changed = {}, False

    kind = functools.cached_property(lambda self: fights.Kind(self.files, self.haks, self.yard, self.creatures))
    chief = functools.cached_property(lambda self: hoard.keeper(self.root, self.files, self.yard, self.paths))

    def loot(self, wish, words, inside, whole=None):
        rows, new, end = hoard.filled(self.root, self.files, self.yard, wish, words, self.paths, self.items, self.code, self.hands, self.every, inside, whole, self.chief)
        if new:
            self.changed, self.scripts[hoard.SCRIPT] = True, hoard.CODE.read_text("utf-8")
        return yardstick.together(rows), new, end

    def traps(self, level, said, every, rooms=(), but=(), level_at=None, climbs=0):
        up = self.paths.ground.up if self.paths.ground else lambda x, y: 0.0
        rows, new, lacks = snares.set_up(self.root, self.yard, level, said, self.paths, self.code, self.hands, snares.blueprints(self.haks) if said.orders and self.given else {}, up, every, rooms, but, level_at, climbs)
        self.changed |= new
        return (["Traps:", *yardstick.together(rows)] if rows else []) + lacks

    def fights(self, level, party, inside):
        rows, new = fights.fitted(yardstick.part_of(self.root, inside), level, party, self.kind, self.yard, self.hands)
        self.changed |= new
        return ["Encounters:", *yardstick.together(rows)] if rows else []

    def people(self, level, wish, inside, said):
        """Who stands there and fights the player. said: whether somebody named the level"""
        rows = newcomers.fitted(yardstick.part_of(self.root, inside), self.root, self.code, level, wish.party, self.kind, self.yard, self.hands, self.guests, self.what, wish.hand is True, said)
        self.changed |= bool(self.guests.changes)
        return ["Who fights there:", *yardstick.together(rows)] if rows else []

    def by_parts(self, title, wish, words, parts, said, own, all_of_it, named):
        """Each part of the area for its own level. What else there is of a kind counts for who gets the good loot. all_of_it: also the traps that are there already, beside new ones, named: whether somebody said the level own"""
        out, mine, idle = [f"{title}, by parts: {', '.join(f'{part.name} level {part.level or own}' for part in parts)}."], [rising.within(part) for part in parts], []
        whole = [one for one in self.root.get("Placeable List") or () if yardstick.opened(one) and any(inside(*yardstick.spot(one)) for inside in mine)]
        for part, inside in zip(parts, mine):
            level, rows = part.level or own, []
            if "loot" in wish.parts:
                rows += self.loot(wish._replace(level=level), words, inside, whole)[0]
            if "traps" in wish.parts and (all_of_it or not said.orders and not said.gone):
                rows += self.traps(level, snares.AS_THEY_ARE, {0: part.tiles}, (0,))
            if "fights" in wish.parts:
                rows += self.people(level, wish, inside, bool(part.level) or named) + self.fights(level, wish.party, inside)
            out += [f"{part.name.capitalize()}, for level {level}:", *rows] if rows else []
            idle += [] if rows else [part.name]
        if "traps" in wish.parts and (said.orders or said.gone):
            at = lambda x, y: next((part.level for part, inside in zip(parts, mine) if inside(x, y)), 0) or own
            levels = [part.level or own for part in parts]
            out += self.traps(own, said, self.every, wish.rooms, wish.but, at, 1 if levels[-1] >= levels[0] else -1)
        looked = " and ".join(name for part, name in (("loot", "chests"), ("fights", "fights")) if part in wish.parts)
        return out + ([f"Nothing to change in the {looked} of {' and '.join('; '.join(idle).rsplit('; ', 1))}."] if idle and looked else [])  # the new traps are told above


def graded(area, what, files, haks, *given, **named):
    """fitted, after what is said of one chest or one trap: "a locked chest holds gold and a letter that ...; the captain has the key" needs no level, and what is put in there stays there"""
    if not (said := stash.Stash(what)):
        return fitted(area, what, files, haks, *given, **named)
    code, title = area_called(area, files)
    root, kind = load_gff(files[f"{code}.git"])
    level = made_for(root) or yardstick.level_there(root, files) or next((int(hit[1]) for hit in re.finditer(r"\blevel (\d+)", what)), 0) or 3
    new, told = said.put(root, code, title, files, haks, level)
    changed, scripts, lines = {f"{code}.git": packed(root, kind)} | new, {name: text for name, text in said.scripts.items() if not there(name, text, files)}, []
    if said.rest:
        more, others, lines = fitted(area, said.rest, {**files, **changed}, haks, *given, **named)
        changed |= more
        scripts |= others
    if said.hardest:
        root, kind = load_gff(changed[f"{code}.git"])
        told += said.after(root, title)
        changed[f"{code}.git"] = packed(root, kind)
    return changed, scripts, [*(lines or [title]), *told]


def fitted(area, what, files, haks, seen_first=False, yard=None, items=None, ground=None, creatures=None, entry=None, every=None, order=(), guests=None):
    """Changes an area so that it fits a level. files: of the module, with ground(code) -> its walk.Walk, entry: see ways.entrances. seen_first: whether the user sees what comes of it before it is made: else what was made
    by hand stays, unless they spoke of it. every: {number of a room: its tiles}, for "in room 5", order: those that count, as one comes to them, guests: the newcomers.Guests. If changes stand in it afterwards, these have to be
    carried out first, and then this is called once more -> ({file: bytes} that change, {script: code} that they need, lines)"""
    yard, every, whole = yard or yardstick.Yard(haks), every or {}, what
    code, title = area_called(area, files)
    root, kind = load_gff(files[f"{code}.git"])
    paths = ways.Ways(ground(code) if ground else None, ways.entrances(root, code, files, entry))
    own = lambda party: made_for(root) or yardstick.level_there(root, files, party, yard)
    rise = None if ASKS.search(what) else rising.read(what, order, own(yardstick.PARTY))
    those = wishes(rise.rest if rise else what, every, title)
    if those[0][1].asks and not rise:
        return {}, {}, measured(area, what, files, haks, yard, every, order, paths)
    those = [(words, left_alone(wish, root, title, every)) for words, wish in those]
    hands = yardstick.Hands(seen_first if those[0][1].hand is None else those[0][1].hand, those[0][1].spared, every)
    work, out, (levels, far) = Work(root, code, files, haks, yard, hands, paths, items, creatures, every, guests or newcomers.Guests(), whole), [], rising.known(root)
    for what, wish in those:
        if rise:
            of = frozenset(PARTS) if not any(words.search(rise.clause) for words in PARTS.values()) else wish.parts  # "harder bit by bit, and two traps in room 5" is about the monsters, too
            wish = wish._replace(parts=of - (frozenset(PARTS) - left_alone(wish._replace(parts=frozenset(PARTS)), root, title, every).parts))
            parts = rising.parts(rise.at, every, [n for n in order if not wish.rooms or n in wish.rooms], paths, size_of(code, files), wish.but)
            levels, far = levels | {n: part.level for part in parts for n in part.rooms}, {} if parts[0].rooms else rise.at
        before, its_own, said = made_for(root), yardstick.level_there(root, files, wish.party, yard), snares.read(what) if "traps" in wish.parts else None
        only_gone = wish.parts == {"traps"} and said.gone and not said.orders  # which needs no level
        if not rise:
            parts = [] if only_gone else by_part(wish, root, code, files, every, order, paths)
        if not (level := wish.level or before or its_own or int(only_gone)) and not (parts and all(part.level for part in parts)):
            raise ValueError(f"Which level? Nobody in {title} fights the player, so it has none of its own. Ask the user, and say it: grade({area!r}, \"{what}, for level 5\"). Nothing was changed.")
        if parts:
            out += [*([rise.told] if rise and rise.told else []), *work.by_parts(title, wish, what, parts, said, level or parts[0].level, bool(rise) and "traps" in of, bool(wish.level or before))]
            continue
        inside, whom = yardstick.within(every, wish.rooms, wish.but), "one player" if wish.party == 1 else f"{wish.party} players"
        out.append(f"{title}{where(wish)}" + ("" if only_gone else f"{',' if wish.rooms or wish.but else ''} for level {level}{'' if wish.level else ', as it was made fit before' if before else f', which is what its own monsters are for: they suit {whom} of level {its_own}'}") + ":")
        if wish.level and (wish.rooms or "loot" in wish.parts):
            levels, far = levels | dict.fromkeys(wish.rooms, level) if wish.rooms else {n: one for n, one in levels.items() if n in wish.but}, far if wish.rooms else {}
        if "loot" in wish.parts:
            rows, new, end = work.loot(wish._replace(level=level), what, inside)
            out += rows or ["- No container that players can open"]
            if new:
                part = yardstick.part_of(root, inside)
                worth, crowd = hoard.worth(part, files, yard), wish.few[0] is None and sum(map(yardstick.opened, part.get("Placeable List") or ())) >= hoard.CROWD
                out.append("The lists: " + "; ".join(f"{one} {' '.join(hoard.variable(root, f'AU_LOOT_{one.upper()}{end}').split()[:5])} ..." for one in hoard.LISTS) + f". All containers {'there ' if wish.rooms or wish.but else ''}together: things worth about {worth:,.0f} gold" + (
                    '. Few places have so many. Would less do? "only in the ten best places"' if crowd else ""))
        if "traps" in wish.parts:
            out += work.traps(level, said, every, wish.rooms, wish.but)
        if "fights" in wish.parts:
            out += work.people(level, wish, inside, bool(wish.level or before)) + work.fights(level, wish.party, inside)
    out += hoard.told_empty(root, title, max(wish.level for _, wish in those) or made_for(root), any(wish.few[0] for _, wish in those)) + hands.told()
    if not (rising.keep(root, far or levels, bool(far)) or work.changed):
        return {}, {}, out + ["Nothing had to change."]
    return {f"{code}.git": packed(root, kind)}, {name: text for name, text in work.scripts.items() if not there(name, text, files)}, out


def there(name, code, files):
    """Whether the module has this script already, compiled"""
    plain = lambda text: "".join(filenames.bare(text).split())
    return f"{name}.ncs" in files and plain(filenames.code_of(files.get(f"{name}.nss", b""))) == plain(code)
