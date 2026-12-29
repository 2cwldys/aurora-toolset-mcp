"""What somebody who casts has prepared for a day, or knows by heart, as the tab Spells of the Creature Editor has it: {"Spells": "Fireball 2, Empowered Magic Missile, no Haste"}.

How many there may be of a level say the tables of the class and what a clever head brings, see Book.room of reckoning.py. As a rule all places are taken, for the levels fill them with what the game
recommends: a new one takes the place of another, and the answer says of which. What a class can't cast, or more than there are places, is refused with the reason. Engine."""
import difflib
import re
from collections import Counter
from typing import NamedTuple

from nwn import gff
from nwn.gff import Byte, Word

import levels
from levels import number_in
from palette import text_of

BITS = {"quicken": 8, "empower": 1, "extend": 2, "maximize": 4, "silent": 16, "still": 32}  # as the file has them, by their names in metamagic.2da
SAID = {"quicken": "Quickened", "empower": "Empowered", "extend": "Extended", "maximize": "Maximized", "silent": "Silent", "still": "Still"}
MORE = r"quickened|empowered|extended|maximi[sz]ed|silent|still"
MOST = 9  # no level is higher
TIMES = {"once": 1, "twice": 2}
ELSE = 'What none of their classes casts, or more of it, they can do as a special ability: {"Special Abilities": "%s 2"}'


class Caster(NamedTuple):
    """A class of somebody that casts"""
    entry: gff.Struct
    n: int
    name: str
    level: int
    prepares: bool  # else they know it by heart
    column: str  # of spells.2da
    room: dict  # {level: how many places}

    def lists(self):
        """{level: the spells there}"""
        return {high: self.entry.get(self.at(high), ()) for high in range(MOST + 1)}

    def at(self, high):
        return f"{'Memorized' if self.prepares else 'Known'}List{high}"


class More(NamedTuple):
    """A metamagic: "Empowered Fireball" """
    said: str
    bit: int
    higher: int  # by so many levels
    feat: int


def casters(fields, book):
    out = []
    for entry in fields.get("ClassList", ()):
        n, level = int(entry["Class"]), int(entry["ClassLevel"])
        about = book.rules.about(n)
        if level <= 0 or not about.get("SpellTableColumn"):
            continue
        one = Caster(entry, n, book.rules.name(n), level, about.get("MemorizesSpells") == "1", about["SpellTableColumn"], {high: many for high, many in book.room(entry, fields).items() if many > 0})
        if one.room or any(one.lists().values()):  # some of the game's own have spells that their wits are too slow for
            out.append(one)
    return out


def mores(book):
    """{its bit: a More}"""
    rows = [(str(row.get("Label")).lower(), row) for row in book.rows("metamagic")]
    return {BITS[name]: More(SAID[name], BITS[name], number_in(row, "LevelAdjustment"), number_in(row, "FeatRequired", -1)) for name, row in rows if name in BITS}


def named(book, number):
    row = book.row("spells", number)
    return (text_of(int(row["Name"])) if str(row.get("Name")).isdigit() else "") or str(row.get("Label"))


def castable(book, column):
    """{name in small letters: its row} of all that a class can cast at some level"""
    out = {}
    for number, row in enumerate(book.rows("spells")):
        if number_in(row, column, -1) >= 0 and str(row.get("Name")).isdigit():  # what has no name is left over in the table
            out.setdefault(named(book, number).lower(), number)
    return out


def allowed(row):
    """The metamagics that a spell can have, as bits"""
    return int(str(row.get("MetaMagic") or "0"), 16)


# ---- what is there -------------------------------------------------------------------------------------------
def called(book, one, extra):
    """ "Empowered Fireball" """
    more = extra.get(int(one.get("SpellMetaMagic", 0)))
    return f"{more.said} {named(book, int(one['Spell']))}" if more else named(book, int(one["Spell"]))


def now(fields, book):
    """[[how one says it, how it is shown, how often]] of all that is prepared or known"""
    those, extra, out = casters(fields, book), mores(book), []
    for its in those:
        of_whom = f" as {its.name}" if len(those) > 1 else ""
        for high, spells in its.lists().items():
            for name, many in sorted(Counter(called(book, one, extra) for one in spells).items()):
                out.append([f"{name}{of_whom}", f"{name}, level {high}{of_whom}" + (f", {many} a day" if its.prepares else ""), many])
    return out


def places(fields, book):
    """Lines: how many places there are, and how many of them are taken"""
    out = []
    for its in casters(fields, book):
        lists = its.lists()
        out.append(f"{its.name}, level {its.level}: no places for spells" if not its.room else f"{its.name}, level {its.level}, {'prepares for a day' if its.prepares else 'knows'}: " + ", ".join(f"{len(lists[high])} of {many} of level {high}" for high, many in its.room.items()))
    return out


def print_of(fields, book):
    """What all that somebody could cast depends on, for the name of a list: "10-3" is a wizard with places up to level 3" """
    return " ".join(f"{its.n}-{max(its.room)}" for its in casters(fields, book) if its.room)


def offered(book, asked):
    """[[how one says it, how it is called, its level]] for a print_of(): first the spells as they are, then those with a metamagic"""
    those = [tuple(map(int, one.split("-"))) for one in asked.split()]
    plain, stronger, extra = [], [], mores(book)
    for n, top in those:
        about, of_whom = book.rules.about(n), f" as {book.rules.name(n)}" if len(those) > 1 else ""
        for number in castable(book, about["SpellTableColumn"]).values():
            row, name = book.row("spells", number), named(book, number)
            if (high := number_in(row, about["SpellTableColumn"])) <= top:
                plain.append((high, name, of_whom))
            if about.get("MemorizesSpells") == "1":
                stronger += [(high + more.higher, f"{more.said} {name}", of_whom) for more in extra.values() if allowed(row) & more.bit and high + more.higher <= top]
    return [[f"{name}{of_whom}", name, f"level {high}{of_whom}"] for some in (plain, stronger) for high, name, of_whom in sorted(some)]


# ---- what shall be there ----------------------------------------------------------------------------------------
class Wish(NamedTuple):
    name: str
    many: int  # 0: not at all
    more: str  # "empower", or nothing
    of: str  # a part of the name of the class, or nothing


def heard(wish, book):
    """(whether nothing else shall stay, [Wish]) of "only Fireball 2, Empowered Haste, no Light" """
    text = " ".join(str(wish).split())
    if re.fullmatch(r"none|nothing|no spells?", text, re.I):
        return True, []
    only = re.match(r"only\s+", text, re.I)
    text = text[only.end():] if only else text
    names = sorted({named(book, number) for number, row in enumerate(book.rows("spells")) if str(row.get("Name")).isdigit()} - {""}, key=lambda one: (len(one), one), reverse=True)
    classes = "|".join(sorted((re.escape(book.rules.name(n)) for n, row in enumerate(book.rows("classes")) if row.get("Label") and row.get("SpellTableColumn")), key=len, reverse=True)) or "(?!)"
    many = r"(?:\s*(?:x|:|=)?\s*(\d+|once\b|twice\b)(?:\s*x\b|\s+times)?(?:\s+a\s+day)?)?"
    pattern = (rf"(?:(no|without)\s+)?(?:({MORE})\s+)?(?<!\w)({'|'.join(map(re.escape, names)) or '(?!)'})(?!\w)(?:\s*\(({MORE})\))?{many}"
               rf"(?:\s+as\s+(?:an?\s+)?({classes})\b)?{many}")
    found, left, proper = [], text, {name.lower(): name for name in names}
    for hit in re.finditer(pattern, text, re.I):
        left = left.replace(hit[0], " ", 1)
        said = (hit[2] or hit[4] or "").lower()
        found.append(Wish(proper[hit[3].lower()], 0 if hit[1] else int(TIMES.get(many := (hit[5] or hit[7] or "1").lower(), many)), next((key for key, word in SAID.items() if said.replace("ised", "ized") == word.lower()), ""), (hit[6] or "").lower()))
    if (left := " ".join(re.sub(r"[,;.]|\band\b", " ", left).split())) or not found:
        near = difflib.get_close_matches((left or text).title(), names, 5)
        raise ValueError(f"No spell is called {left or text!r}. {'Similar: ' + '; '.join(near) + '. ' if near else ''}They have the names of the tab Spells, such as \"Fireball 2, Empowered Magic Missile, no Haste\". "
                         "Nothing was changed.")
    return bool(only), found


def too_slow(its, high, fields, book):
    """A line for who has the places, but not the head for it: the toolset warns about the same"""
    ability = str(book.rules.about(its.n).get("SpellcastingAbil") or "").capitalize()
    name, born = levels.SCORES.get(ability), number_in(book.row("racialtypes", int(fields.get("Race", 6))), f"{ability}Adjust")
    has = int(fields.get(ability, 10)) + born
    return f"LOOK: a {its.name} needs {name} {10 + high} for spells of level {high}, and this one has {has}. {{\"{name}\": {10 + high - born}}} is enough" if name and has < 10 + high else ""


def often(many):
    return "once" if many == 1 else "twice" if many == 2 else f"{many} times"


def put(fields, wish, book):
    """Changes what somebody can cast -> [what to say of it]. All of it or nothing"""
    those, extra = casters(fields, book), mores(book)
    only, wishes = heard(wish, book)
    whom = ", ".join(f"{book.rules.name(int(one['Class']))} {int(one['ClassLevel'])}" for one in fields.get("ClassList", ()))
    if not those:
        raise ValueError(f"None of their classes casts anything ({whom or 'they have none'}). {ELSE % (wishes[0].name if wishes else 'Fireball')}. Nothing was changed.")
    lists = {k: {high: [] if only else list(spells) for high, spells in its.lists().items()} for k, its in enumerate(those)}
    asked, feats, told = {}, set(), []  # {(whose, level): {(spell, bit): how often}}
    for one in wishes:
        k, number, high, more = found(one, those, lists, extra, book)
        if number is None:
            told.append(f"{one.name} wasn't there")
            continue
        if one.many and more:
            feats.add(more.feat)
        many = min(one.many, 1) if not those[k].prepares else one.many
        asked.setdefault((k, high), {})[number, more.bit if more else 0] = many
    for (k, high), some in asked.items():
        its, key = those[k], lambda one: (int(one["Spell"]), int(one.get("SpellMetaMagic", 0)))
        had, stays = lists[k][high], [one for one in lists[k][high] if key(one) not in some]
        room, wanted = max(its.room.get(high, 0), len(its.lists()[high])), sum(some.values())  # many of the game's own have more than that, and keep it
        if wanted > room:
            raise ValueError(f"{its.name} of level {its.level}: there {'is' if room == 1 else 'are'} {room} {'place' if room == 1 else 'places'} for spells of level {high}, and that would be {wanted}. "
                             f"{ELSE % named(book, next(iter(some))[0])}. Nothing was changed.")
        gone = Counter()
        while len(stays) + wanted > room:
            count = Counter(map(key, stays))
            out = next((n for n in range(len(stays) - 1, -1, -1) if count[key(stays[n])] > 1), len(stays) - 1)  # what is there more than once goes first
            gone[called(book, stays.pop(out), extra)] += 1
        if wanted and (line := too_slow(its, high, fields, book)):
            told.append(line)
        kind = {key(one): one for one in had}
        lists[k][high] = [*stays, *(kind.get(what) or gff.Struct(3, Spell=Word(what[0]), SpellMetaMagic=Byte(what[1]), SpellFlags=Byte(1)) for what, many in some.items() for _ in range(many))]
        if gone:
            told.append(f"All places of level {high} were taken, so {' and '.join(f'{name} ({often(many)})' if its.prepares else name for name, many in gone.items())} went for it")
    for k, its in enumerate(those):
        for high, spells in lists[k].items():
            if spells or its.at(high) in its.entry:
                its.entry[its.at(high)] = gff.List([gff.Struct(one.struct_id, **one) for one in spells])
    has = [int(one["Feat"]) for one in fields.get("FeatList", ())]
    if new := sorted(feat for feat in feats if 0 <= feat < len(book.rows("feat")) and feat not in has):
        fields["FeatList"] = gff.List([*fields.get("FeatList", ()), *(gff.Struct(1, Feat=Word(feat)) for feat in new)])
        told.append(f"It needs the feat {' and '.join(book.rules.feat(feat) for feat in new)}, which they have now")
    return told


def found(one, those, lists, extra, book):
    """(which of the classes, the spell's row, its level there, a More or None) for a wish, or why it can't be. No row: what shall go isn't there"""
    more = next((some for some in extra.values() if one.more and some.said == SAID[one.more]), None)
    if one.more and not more:
        raise ValueError(f"The game has no metamagic {SAID[one.more]!r}. Nothing was changed.")
    title, why, bit = f"{SAID[one.more]} {one.name}" if one.more else one.name, [], more.bit if more else 0
    mine = [(k, its) for k, its in enumerate(those) if not one.of or its.name.lower() == one.of]
    if not mine:
        raise ValueError(f"They have no levels as {one.of.title()}, only as {' and '.join(its.name for its in those)}. Nothing was changed.")
    for k, its in mine:  # what is there may be from their god, and the class can't choose it
        for high, spells in lists[k].items():
            for spell in spells:
                if named(book, int(spell["Spell"])) == one.name and int(spell.get("SpellMetaMagic", 0)) == bit:
                    return k, int(spell["Spell"]), high, more
    if not one.many:
        return mine[0][0], None, 0, more
    for k, its in mine:
        number, top = castable(book, its.column).get(one.name.lower()), max(its.room, default=-1)
        if number is None:
            why.append(f"{title} is no spell for a {its.name}")
        elif more and not its.prepares:
            why.append(f"a {its.name} prepares nothing, and makes a spell stronger while casting it: the feat {book.rules.feat(more.feat)} is all it takes")
        elif more and not allowed(book.row("spells", number)) & bit:
            why.append(f"there is no {title}: the game doesn't let that spell be {more.said.lower()}")
        elif not (high := number_in(book.row("spells", number), its.column) + (more.higher if more else 0)) in its.room:
            why.append(f"{title} takes a place of level {high}, and a {its.name} of level {its.level} has " + (f"places up to level {top}" if top >= 0 else "none at all"))
        else:
            return k, number, high, more
    raise ValueError(f"{'; '.join(why)[:1].upper()}{'; '.join(why)[1:]}. {ELSE % one.name}. Nothing was changed.")
