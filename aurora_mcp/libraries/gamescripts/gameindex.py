"""The index of the game's own scripts: what each does, where it hangs and what it needs. For those that builders use most by hand (gamebook/), for the others read from their code by rules (gamerules.py). It is made once on
the user's own computer, from the game that is installed there, kept as gamescripts.json in the data of the agent, and made anew when the game or this library has changed.

The notes alone are there at once. The whole index is made when a question needs it: when no note answers."""
import functools
import json
import re
import struct
import threading
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from nwn import environ, resman

import gamenotes
import gamerules
import gamesearch
import hakbox
import nssreader
import palette
import tilebook
from shelf import bench

VERSION = 1  # another one makes the index anew
HERE = Path(__file__).parent
KINDS = {"utc": "creature", "utp": "placeable", "utd": "door", "utt": "trigger", "ute": "encounter", "utm": "store", "dlg": "", "are": "", "ifo": ""}  # which files carry scripts, and their palette
RULED, SPELL, STORY = 0.9, 0.8, 0.75  # how much is thought of what no hand has checked, of the script of a spell, and of what was made for one place of the story


class Record(NamedTuple):
    """What is known about a script, or about several that do the same. Without a name: the game has nothing for it"""
    names: tuple = ()     # the best first
    does: str = ""
    where: str = ""       # "thing", "talk", ... "" when nobody knows
    event: str = ""       # "OnUsed"; "if" or "do" in a talk
    fills: dict = {}
    needs: str = ""
    but: str = ""
    next: str = ""
    own: str = ""         # story, henchman or wizard: made for one place, for henchmen, for the plot wizard
    hand: bool = False    # described by hand
    on: tuple = ()        # what the palette has with this script on it: (name, file)
    family: str = ""
    kind: tuple = ()


# ---- the notes ----------------------------------------------------------------------------------------------------------------
@functools.cache
def notes():
    """(records, all that can be found of them), without a look at the game"""
    every = gamenotes.every()
    records = [Record(one.names, one.does, one.where, one.event, one.fills, one.needs, one.but, one.next, one.own, True, (), one.family, one.kind) for one in every]
    return records, gamesearch.known([((one.does, *one.say), one.where, one.event, 1.0) for one in every])


@functools.cache
def by_name():
    """{script: its record} of all scripts with a note. The first note about a script counts"""
    out = {}
    for record in notes()[0]:
        for name in record.names:
            out.setdefault(name, record)
    return out


@functools.cache
def words_of():
    """{family: a note of it}: its code is the words that stand in its scripts"""
    return {one.family: one for one in gamenotes.every()}


# ---- reading the game ---------------------------------------------------------------------------------------------------------
def refs(data):
    """[(field, the name in it)] of all fields that name another file, without reading the rest"""
    if len(data) < 56:
        return []
    fields, count, labels, _, texts = struct.unpack_from("<5I", data, 16)
    out = []
    for n in range(count):
        kind, label, at = struct.unpack_from("<III", data, fields + 12 * n)
        if kind == 11 and (size := data[texts + at]):
            out.append((data[labels + 16 * label:labels + 16 * label + 16].rstrip(b"\0").decode("ascii", "replace"), data[texts + at + 1:texts + at + 1 + size].decode("cp1252", "replace").lower()))
    return out


def carried(files, names):
    """{script: Counter {(where, event): how many blueprints}}, {script: [(what the palette calls it, its file)]}: where the game's makers hung it"""
    called = {}
    for kind in ("placeable", "door", "trigger", "creature", "encounter"):
        if (name := f"{palette.FILES[kind]}palstd.itp") in files:
            called |= {(row["resref"].lower(), kind): row["path"][-1] for row in palette.rows_of(files[name], None)}
    hung, there = {}, {}
    for name in names:
        code, _, end = name.rpartition(".")
        if end not in KINDS:
            continue
        for field, script in refs(files[name]):
            if spot := gamerules.FIELDS.get(f"{end}.{field}"):
                hung.setdefault(script, Counter())[spot] += 1
                if title := called.get((code, KINDS[end])):
                    there.setdefault(script, []).append((title, code))
    return hung, there


def named_in(files, table, column, title):
    """{script: what the table calls it}: which spell or trap a script belongs to"""
    rows = hakbox.Table(files[f"{table}.2da"]) if f"{table}.2da" in files else None
    if not rows or not {column, title} <= {*rows.columns}:
        return {}
    script, label, out = rows.column(column), rows.column(title), {}
    for row in rows.rows:
        if row[script] and row[label]:
            out.setdefault(row[script].lower(), re.sub(r"(?<=[a-z])(?=[A-Z])", " ", row[label]).replace("_", " ").strip())
    return out


class Reading:
    """All scripts of the game, each taken apart once"""
    def __init__(self, files):
        self.files, self.taken = files, {}
        self.names = [name.lower() for name in files]
        self.scripts = {name[:-4] for name in self.names if name.endswith(".nss")}
        self.ready = {name[:-4] for name in self.names if name.endswith(".ncs")}

    def text(self, name):
        return self.files[f"{name}.nss"].decode("cp1252", "replace") if name in self.scripts else ""

    def find(self, name):
        if name not in self.taken:
            self.taken[name] = nssreader.Source(self.text(name)) if name in self.scripts else None
        return self.taken[name]

    def fits(self, name, note):
        """Whether the script here is the one the note is about: its words stand in it or in what it includes. One without its compiled half can't run anywhere"""
        if name not in self.scripts or name not in self.ready:
            return False
        every = [name]
        for one in every:  # it grows meanwhile
            every += [other for other in (self.find(one).includes if one in self.scripts else ()) if other not in every]
        return gamenotes.fits(note, "\n".join(map(self.text, every)))


def made(files):
    """[(sentences for the search, how much they count, Record)] of all scripts that no note is about, {script: [(name, file)]} of what the palette has with one on it, and the scripts that a note is about"""
    game, noted, out = Reading(files), by_name(), {}
    fits = [name for name, record in noted.items() if game.fits(name, words_of()[record.family])]
    hung, there = carried(files, game.names)
    spells, traps = named_in(files, "spells", "ImpactScript", "Label"), named_in(files, "traps", "TrapScript", "Label")
    for name in sorted((game.scripts & game.ready).difference(fits)):
        try:
            walk = gamerules.walked(game.find(name), game.find)
            said = walk and gamerules.told(*walk, [spot for spot, _ in hung.get(name, Counter()).most_common(3)])
        except (RecursionError, ValueError, IndexError, KeyError, TypeError):  # one that can't be read doesn't take the others with it
            continue
        if not said:
            continue
        does, where, event = said.does, said.where, said.event
        if name in spells or gamerules.SPELL.match(name):
            does, where, event = f"the script of {'the spell or ability ' + spells[name] if name in spells else 'a spell'}" + f": {does}" * bool(does), "spell", ""
        elif name.startswith("x0_trap"):
            does = f"a trap that {does}" if does.startswith("casts") else f"a trap: {does}"
        elif name in traps:
            does, where, event = f"the script of the trap {traps[name]}: {does}", "trigger", "OnTrapTriggered"
        if not does:
            continue
        if not where:
            where, event = gamerules.by_name(name)
        own = gamerules.owner(name)
        key = (does, where, event, said.needs, own)
        out.setdefault(key, []).append(name)
    rows = []
    for (does, where, event, needs, own), names in out.items():
        names.sort(key=lambda name: (-sum(hung.get(name, {}).values()), gamerules.NEWER.get(name.partition("_")[0], 1), len(name), name))
        fills = ({"Useable": True} if (where, event) == ("thing", "OnUsed") else {}) | {f"Variable {key}": 1 if kind == "number" else "TEXT" for key, kind in re.findall(r"the variable (\S+) \((number|text)\) on it", needs)}
        on = tuple(there.get(names[0], ()))[:3]
        rows.append(((does,), SPELL if where == "spell" else STORY if own else RULED, Record(tuple(names), does, where, event, fills, needs, own=own, on=on)))
    return rows, {name: there[name][:3] for name in fits if name in there}, fits


# ---- keeping it ---------------------------------------------------------------------------------------------------------------
def stamp(files):
    """What the index was made from: another game or another state of this library makes it anew"""
    if isinstance(files, resman.ResMan):
        try:
            game = [[path.name, path.stat().st_size, path.stat().st_mtime_ns] for path in sorted((Path(environ.get_install_directory()) / "data").glob("*.key"))]
        except OSError:
            game = []
    else:  # a game that was made up for a test
        game = [len(files), sum(len(name) for name in files)]
    ours = [[path.name, path.stat().st_size, path.stat().st_mtime_ns] for path in sorted([*HERE.glob("*.py"), *gamenotes.FOLDER.glob("*.txt")]) if not path.name.startswith("test_")]
    return json.loads(json.dumps([VERSION, game, ours]))


class Whole(NamedTuple):
    records: list          # the notes first, as notes() has them, then those that the rules made
    known: gamesearch.Known
    fits: frozenset        # scripts with a note that is about the script which this computer has
    on: dict               # {script with a note: what the palette has with it}
    named: dict            # {script: its place in records} of all that this computer has


class Shelf:
    """The index in memory, and as a file for the next time"""
    def __init__(self):
        self.path, self.stamp, self.whole, self.turn = None, None, None, threading.Lock()

    def open(self, make=False):
        """-> Whole, or None if it isn't made yet. make: makes it then, once, which takes some seconds"""
        with self.turn:
            files = tilebook.shipped()
            path, now = bench.data / "gamescripts.json", stamp(files) if files else None
            if (path, now) != (self.path, self.stamp):
                self.path, self.stamp, self.whole = path, now, self.kept(path, now)
            if self.whole is None and make and files:
                rows, on, fits = made(files)
                kept = {"stamp": now, "rows": [[list(record) for _, _, record in rows], gamesearch.packed(gamesearch.known([(said, record.where, record.event, trust) for said, trust, record in rows]))], "on": on, "fits": fits}
                self.whole = opened(json.loads(text := json.dumps(kept, separators=(",", ":"))))
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    part = path.with_suffix(".part")
                    part.write_text(text, "utf-8")
                    part.replace(path)  # nobody ever finds half of it
                except OSError:  # it can't be kept, and answers all the same
                    pass
            return self.whole

    @staticmethod
    def kept(path, now):
        try:
            said = json.loads(path.read_text("utf-8"))
            return opened(said) if said["stamp"] == now else None
        except (OSError, ValueError, KeyError, TypeError):
            return None


def opened(kept):
    records, known = notes()
    rows, search = kept["rows"]
    whole = [Record(tuple(names), does, where, event, fills, needs, but, more, own, hand, tuple(map(tuple, on)), family, tuple(kind)) for names, does, where, event, fills, needs, but, more, own, hand, on, family, kind in rows]
    every, fits, named = [*records, *whole], frozenset(kept["fits"]), {}
    for key, one in enumerate(every):
        for name in one.names:
            if not one.hand or name in fits:
                named.setdefault(name, key)
    return Whole(every, gamesearch.from_entries([*known.entries, *gamesearch.unpacked(search, len(records))], [(one.where, one.event) for one in every]), fits, kept["on"], named)


index = Shelf()
