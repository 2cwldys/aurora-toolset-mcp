"""Own rules from sentences: what is meant by each line, and all of it together: the files of the hak, the texts, and the scripts. Spells are in spellbook.py, races in ancestry.py, classes and
feats in callings.py."""
import functools
import re
from typing import NamedTuple

import ancestry
import callings
import owntext
import palette
import rulebench
import spellbook
import spellfx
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


CHECKS = {"spell": spellbook.check, "race": ancestry.check, "class": functools.partial(callings.check, "class"), "feat": functools.partial(callings.check, "feat")}


def kind_of(line, haks=()):
    """"race", "class", "feat", "spell" or "", if the words are about something else"""
    if ancestry.is_race(line):
        return "race"
    return "feat" if callings.is_feat(line) else "class" if callings.is_class(line) and not re.search(r"\bspell of\b", line.lower()) else "spell" if spellbook.is_spell(line, haks) else ""


def there_as(name, tables):
    """What an own thing of this name is already, if it is no spell"""
    for kind, table, column, first in (("race", "racialtypes", "Name", 30), ("class", "classes", "Name", 43), ("feat", "feat", "FEAT", 1116)):
        rows_ = tables(table)
        if any(str(row[rows_.column(column)]).isdigit() and palette.text_of(int(row[rows_.column(column)])).lower() == name.lower() for row in rows_.rows[first:]):
            return kind
    return ""


def lines_of(what):
    return [line for line in (part.strip(" -*•\t") for part in re.split(r"\n+", str(what))) if line]


def sound_for(words):
    try:
        import soundbook  # of the library sounds, which comes onto the shelf later. Without it a spell keeps the sounds of the game's
    except ImportError:
        return ""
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
    before, creatures = palette.own, rows("creature", own, haks)
    palette.own = lambda n: str(talk.texts[n - owntext.FIRST]) if owntext.FIRST <= n < owntext.FIRST + len(talk.texts) else before(n) if before else ""  # one line can speak of what another one makes
    try:
        for line in lines:
            what_kind, person = kind_of(line, haks) or "spell", ""
            if name and what_kind == "spell" and (same := there_as(name, tables)):
                raise ValueError(f"{name} is a {same}, and those are made anew when they change: say all of it again with the change, such as \"a {same}: ...\". The row and the names stay the same. Nothing was made.")
            mine = own | {f"{n}.nss": text.encode("cp1252", "replace") for n, text in scripts.items()}
            if what_kind == "spell":
                one = spellbook.made(line, name, tables, talk, find, haks, creatures, sound_for, mine)
            else:
                bench = rulebench.Bench(tables, talk, find, haks, creatures, sound_for, mine, spellfx.Effects(tables, find), {}, {})
                one, person = {"race": ancestry.the_race, "class": callings.the_class, "feat": callings.the_feat}[what_kind](bench, line, name)
            files |= one.files
            scripts |= one.scripts
            out.append(one)
            looks.append(person)
    finally:
        palette.own = before
    more, fields = rulebench.event_scripts(info or {}) if rulebench.PASSIVE in scripts else ({}, {})
    return Ruled(out, looks, files, scripts | more, talk, fields)
