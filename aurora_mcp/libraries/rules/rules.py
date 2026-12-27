"""Own rules from sentences: what is meant by each line, and all of it together: the files of the hak, the texts, and the scripts. Spells are in spellbook.py, races in ancestry.py, classes and
feats in callings.py."""
import functools
import re
from typing import NamedTuple

import ancestry
import callings
import ownskills
import owntext
import palette
import rulebench
import shelf
import soundbook
import spellbook
import spellfx
import terrain
import tilebook
from palette import rows
from terrain import found_file


class Ruled(NamedTuple):
    made: list  # of spellbook.Made
    people: list  # who shows it best, a sentence for each or ""
    files: dict  # {file: bytes} for the hak
    scripts: dict  # {name: text} for the module
    talk: owntext.Talk
    fields: dict  # {field of module.ifo: script}, for what works all the time


class Asked(NamedTuple):
    """What a library hangs up in ASKED that knows another kind of rule, such as the numbers in the game's own tables"""
    means: object  # means(line, haks, sure) -> whether a line is for it. sure: the words could be a new spell, too, or something for another tool, so only if nothing of them is left over
    made: object  # made(what, hak) -> what to say. While something is only tried nothing is written, as with every tool
    sees: object  # sees(what, hak) -> (scene, title, [lines]) for the page
    asks: object = lambda what: False  # asks(what) -> whether that makes nothing and only wants to know something. It then hears of what is only shown so far, too


class Kind(NamedTuple):
    """What a library hangs up in KINDS that makes another kind of rule, line by line on the same bench as a feat: with its rows, texts and scripts in one go"""
    name: str     # as in OTHERS, which says by which words it is known
    make: object  # make(rulebench.Bench, line, name) -> (spellbook.Made, a sentence for somebody who shows it best or "")
    check: object  # check(row, tables, find, own) -> [what in it points to nothing]
    table: tuple  # (its table, the column with the number of its name, the first row that isn't the game's)


KINDS = shelf.Hook("rules.KINDS", ("make",), within="make_rule")
ASKED = shelf.Hook("rules.ASKED", ("made",), within="make_rule")
CHECKS = {"spell": spellbook.check, "race": ancestry.check, "class": functools.partial(callings.check, "class"), "feat": functools.partial(callings.check, "feat"), "skill": ownskills.check}
MAKES = {"race": ancestry.the_race, "class": callings.the_class, "feat": callings.the_feat, "skill": ownskills.the_skill}
THINGS = r"(?:weapon|armou?r|item|sword|blade|axe|bow|shield|helmet|cloak|ring|staff|thing)s?"
BEGINS = r"^\s*(?:[^:,]{1,40}:\s*|[^:,]{1,40},\s*(?=an?\s))?(?:(?:make|add|invent|create|give)\s+(?:me\s+)?)?"  # "Sailing: ", "Sailing, a ...", "make me ..."
OTHERS = {  # what is called so is no spell, whatever else is said of it
    "skill": re.compile(BEGINS + r"(?:(?:(?:an?|the|my|our|new|own|custom|another|special)\s+)+(?:(?!with\b|of\b|who\b)[\w'-]+\s+)?)?skill\b(?!\s+(?:points?|focus|checks?|rolls?|ranks?|challenges?|feats?|bonus|trainers?|teachers?|books?)\b)", re.I),
    "property": re.compile(BEGINS + rf"(?:(?:an?|the|my|our|new|own|custom|another|special|magic(?:al)?)\s+)*(?:(?:{THINGS}|magic(?:al)?|custom)\s+(?:propert(?:y|ies)|enchantments?)\b(?!\s+values?\b)"
                           rf"|property(?=\s+(?:called|named|that|which)\b|\s+(?:for|on|of)\s+(?:(?:all|any|my|every|melee|ranged|magic)\s+)*{THINGS}\b))", re.I)}


def maker(kind):
    """Who makes a kind of rule, or None"""
    return MAKES.get(kind) or next((one.make for one in KINDS if one.name == kind), None)


def checker(kind):
    return CHECKS.get(kind) or next(one.check for one in KINDS if one.name == kind)


def kind_of(line, haks=()):
    """"race", "class", "feat", "skill", "property", "spell" or "", if the words are about something else"""
    if ancestry.is_race(line):
        return "race"
    if other := next((kind for kind, words in OTHERS.items() if words.match(line)), ""):
        return other
    return "feat" if callings.is_feat(line) else "class" if callings.is_class(line) and not re.search(r"\bspell of\b", line.lower()) else "spell" if spellbook.is_spell(line, haks) else ""


def asked(line, haks=(), sure=True):
    """The library that knows another kind of rule and is meant by this line, or None"""
    return next((one for one in ASKED if one.means(line, tuple(haks), sure)), None)


def parted(what, name="", haks=()):
    """Whose lines these are -> (those for this library as one text, [(Asked, "its lines")]). name: something made here is changed, so "8d6 and green" belongs to it"""
    own, others = [], {}
    for line in lines_of(what):
        one = asked(line, haks, sure=bool(name or kind_of(line, haks)))
        (others.setdefault(ASKED.index(one), []) if one else own).append(line)
    return "\n".join(own), [(ASKED[n], "\n".join(lines)) for n, lines in others.items()]


def only_asks(given, haks=()):
    """shelf.Tool.looks of make_rule: True if this call only asks something of others, else None, for then it is shown first like anything that is made"""
    what = given.get("what") or ""
    if not any(one.asks(what) for one in ASKED):
        return None
    own, others = parted(what, given.get("name") or "", haks)
    return True if others and not own and all(one.asks(its) for one, its in others) else None


def there_as(name, tables):
    """What an own thing of this name is already, if it is no spell"""
    for kind, table, column, first in (("race", "racialtypes", "Name", 30), ("class", "classes", "Name", 43), ("feat", "feat", "FEAT", 1116), ("skill", "skills", "Name", ownskills.FIRST), *((one.name, *one.table) for one in KINDS)):
        rows_ = tables(table)
        if any(str(row[rows_.column(column)]).isdigit() and palette.text_of(int(row[rows_.column(column)])).lower() == name.lower() for row in rows_.rows[first:]):
            return kind
    return ""


def lines_of(what):
    return [line for line in (part.strip(" -*•\t") for part in re.split(r"\n+", str(what))) if line]


def sound_for(words):
    title, names, good = next(iter(soundbook.in_the_game(words)), ("", [], False))
    return names[0] if good and names else ""


def made(what, name, hak, tables, own, haks=(), tlk="", info=None):
    """-> Ruled. tables: name -> hakbox.Table as the hak will have it. own: the files of the module. info: the fields of module.ifo. Nothing is written"""
    lines = lines_of(what)
    if not lines:
        raise ValueError("What shall it be? Such as \"Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half\". Nothing was made.")
    if name and len(lines) > 1:
        raise ValueError("name goes with one line. For several begin each with its name: \"Ice Burst: ...\". Nothing was made.")
    tables, talk, haks = functools.cache(tables), owntext.Talk(tlk, hak), tuple(haks)
    files, scripts, out, looks, game = {}, {}, [], [], tilebook.base()

    def find(file):
        try:
            return files.get(file.lower()) or own.get(file.lower()) or found_file(file.lower(), haks)[0]
        except ValueError:
            return game.get(file.lower())
    before, creatures, shown = palette.own, rows("creature", own, haks), terrain.over
    palette.own = lambda n: str(talk.texts[n - owntext.FIRST]) if owntext.FIRST <= n < owntext.FIRST + len(talk.texts) else before(n) if before else ""  # one line can speak of what another one makes
    try:
        for line in lines:
            what_kind, person = kind_of(line, haks), ""
            if not what_kind and not name and spellbook.says_nothing(line, haks):
                raise ValueError(f'"{line}": no word of it speaks of a spell, feat, skill, class or race. A new one is said like "Ice Burst: a ball of blue fire, wizard 3", and for anything else look_up finds the tool. Nothing was made.')
            what_kind = what_kind or "spell"
            if what_kind != "spell" and not maker(what_kind):
                raise ValueError(f'"{line}": no library that is open here makes a {what_kind} of one\'s own, and no spell was made instead of it. guide("who") says which library does what. Nothing was made.')
            if name and what_kind == "spell" and (same := there_as(name, tables)):
                raise ValueError(f"{name} is a {same}, and those are made anew when they change: say all of it again with the change, such as \"a {same}: ...\". The row and the names stay the same. Nothing was made.")
            mine = own | {f"{n}.nss": text.encode("cp1252", "replace") for n, text in scripts.items()}
            if what_kind == "spell":
                one = spellbook.made(line, name, tables, talk, find, haks, creatures, sound_for, mine)
            else:
                bench = rulebench.Bench(tables, talk, find, haks, creatures, sound_for, mine, spellfx.Effects(tables, find), {}, {})
                one, person = maker(what_kind)(bench, line, name)
            files |= one.files
            scripts |= ownskills.numbered(one.scripts, haks)
            terrain.over = terrain.over | {file: data for file, data in one.files.items() if file.endswith(".2da")}  # so that a feat may need the skill of the line above it
            out.append(one)
            looks.append(person)
    finally:
        palette.own, terrain.over = before, shown
    more, fields = rulebench.event_scripts(info or {}, scripts)
    return Ruled(out, looks, files, scripts | more, talk, fields)
