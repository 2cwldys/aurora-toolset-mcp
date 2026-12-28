"""The moment when something is broken: what comes first, and what mends it. checkup.py and gameplay.py find the faults, here they are put into an order and get their remedy.

    case = Case(module, backups)    only reads, also a file that no program can open
    case.faults                     [Fault], the worst first: what stops the game or the toolset, what players run into, what only looks odd
    case.told()                     the same in words, with where, what mends it, and what going back to an earlier save would lose
    case.second()                   what Moonglow says to the same file, if the user has fetched it
    mended(case, "2, 3" or "all")   does it -> (what to say, whether anything was written)

A file that is cut off or has a damaged part can't be looked into any further. So it is put together first, in memory alone: what is whole in it stays, and the rest comes from the latest save that has it. All
other faults are looked for in that one, and the first answer has them all.

"all" does only what is safe: it can't take away anything that isn't lost already. What has to be decided is mended by its number alone. Everything is done to a second file, which is looked at again, and takes the
place of the first only if nothing in it is worse than before. The module that is given is the agent's copy: nobody hands the user's own one in here to be mended. Engine."""
import functools
import io
import math
import os
import re
import struct
import tempfile
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff

import byfiles
import checkup
import colortext
import copies
import hakbox
import modfile
import newmodule
import palette
import panels
import release
import stage
import terrain
import tilebook
import walk
import whatswrong
import whole
from jobs import ENDINGS
from module_check import load_gff, packed

STOPS, PLAYERS, ODD = range(3)
HEADS = ("WHAT STOPS IT FROM OPENING", "WHAT PLAYERS WOULD RUN INTO", "WHAT ONLY LOOKS ODD")
offered = set()  # whoever could be fetched is offered once in a talk
MOST = 25  # so many of each are told
LIKE = 5   # and so many that differ only in their names
NO_FILE = re.compile(r'[<>:"/\\|?*]|^$')  # no file can be called so. With a space it can, as dozens in the game's own modules
KINDS = {said: ending for ending, said in release.SAID.items()}  # "creature": "utc"
PLACE = {"X", "Y", "Z", "XPosition", "YPosition", "ZPosition", "XOrientation", "YOrientation", "Bearing", "ObjectId"}  # what a thing has where it stands, and its blueprint has not


class Fault(NamedTuple):
    words: str            # what is wrong
    grade: int            # STOPS, PLAYERS or ODD
    key: str = ""         # where, see whatswrong.whereabouts
    how: str = ""         # the name of what mends it here, "" if nothing here can
    about: tuple = ()     # what that needs to know
    says: str = ""        # what it does. Without how: what mends it, a tool with its values
    safe: bool = False    # it takes nothing away that isn't lost already, so "all" does it, too
    rule: str = ""        # the pattern of its rule: what is alike has the same


class Save(NamedTuple):
    """An earlier save that is whole"""
    when: float
    path: Path
    back: bool  # open_module(back_to=...) finds it

    @property
    def files(self):
        return read(self.path, self.path.stat().st_mtime_ns)

    @property
    def said(self):
        return f"the user's own module, saved {copies.spoken(self.when)}" if not self.back and not self.path.stem.endswith("_last") else f"the save of {copies.spoken(self.when)}"


@functools.lru_cache(maxsize=6)
def read(path, _stamp):
    return modfile.read(path.read_bytes()).files


def readable(name, data):
    """Whether a file of a module is whole, and what its name says"""
    ending = name.rpartition(".")[2]
    if ending not in checkup.GFFS:
        return True
    if data[:8] not in (f"{ending.upper():4}V3.2".encode(), f"{ending.upper():4}V3.3".encode()):
        return False
    try:
        load_gff(data)
    except Exception:  # whatever a reader stumbles over
        return False
    return True


def gathered(data):
    """What is whole in the file of a module, however broken that is -> (its modfile.Pack, {name: what is wrong with it} of all others that it lists, whether two have the same name)"""
    try:
        (kind, *_, number), words, rows = modfile.listed(io.BytesIO(data))
    except (ValueError, struct.error):
        return modfile.Pack(), {}, False
    files, spelled, others, lost, twice = {}, {}, [], {}, False
    for name, form, begins, size in rows:
        part, its = data[begins:begins + size], modfile.called(name, form)
        if its is None:
            others += [(name, form, part)] if len(part) == size else []
        elif len(part) < size:
            lost[its] = "is cut off"
        elif not readable(its, part):
            lost[its] = "is damaged" if part[:4].strip().lower() == its.rpartition(".")[2].encode() else f"isn't what its ending says, it begins with {part[:8]!r}"
        else:
            twice = twice or its in files
            files[its] = part
            if name != name.lower():
                spelled[its] = name
    return modfile.Pack({its: part for its, part in files.items() if its not in lost}, kind, words, number, spelled, tuple(others)), lost, twice


def what_is_left(data):
    """What can still be read of a broken .git or the like -> (its fields, [the names of those that can't be]). The reader goes from the first struct to all others, so it is given one field after the other,
    and of a broken list one entry after the other"""
    try:
        structs, _, fields, many, labels, _, _, _, numbers = struct.unpack_from("<9I", data, 8)
        kind, at, count = struct.unpack_from("<3I", data, structs)
        order = [at] if count == 1 else struct.unpack_from(f"<{count}I", data, numbers + at) if count < 200 else ()
    except struct.error:
        return gff.Struct(whole.NOBODY), ["all of it"]

    def alone(row):
        """The file as if this row stood at its beginning"""
        return gff.read(io.BytesIO(data[:structs] + row + data[structs + 12:]))[0]
    out, lost = gff.Struct(kind), []
    for n in order:
        name = "one of its fields"
        try:
            form, label, value = struct.unpack_from("<3I", data, fields + 12 * n)
            name = data[labels + 16 * label:labels + 16 * label + 16].split(b"\0")[0].decode("ascii")
            out.update(alone(struct.pack("<3I", kind, n, 1)))
        except Exception:  # whatever a reader stumbles over
            lost.append(name)
            if n >= many or name not in whole.LISTS:
                continue
            rows = []
            try:
                begins = struct.unpack_from("<12I", data, 8)[10] + value
                those = struct.unpack_from(f"<{min(struct.unpack_from('<I', data, begins)[0], 4000)}I", data, begins + 4)
            except struct.error:
                continue
            for one in those:
                try:
                    rows.append(alone(data[structs + 12 * one:structs + 12 * one + 12]))
                except Exception:  # this one is lost, the next may be whole
                    continue
            if rows := [row for row in rows if row.get("TemplateResRef") or row.get("ResRef") or row.get("Tag")]:
                out[name] = gff.List(rows)
    return out, lost


def as_blueprint(entry, code, find):
    """The blueprint that a creature or a placeable must have had, from one that stands somewhere. What it wears and carries is a copy there, and only a name in here"""
    out = gff.Struct(whole.NOBODY, **{name: value for name, value in entry.items() if name not in PLACE})
    out["TemplateResRef"], out["PaletteID"] = gff.ResRef(code), out.get("PaletteID", gff.Byte(0))
    for name, field in (("Equip_ItemList", "EquippedRes"), ("ItemList", "InventoryRes")):
        if name in out:
            out[name] = gff.List([gff.Struct(one.struct_id, **{field: one["TemplateResRef"]}, **{key: one[key] for key in ("Repos_PosX", "Repos_Posy", "Dropable") if key in one})
                                  for one in out[name] if find(f"{str(one.get('TemplateResRef', '')).lower()}.uti")])
    return out


class Case:
    def __init__(self, module, backups, own=None, game=True, steps=()):
        """own: the user's own module, which is only read. steps: [(when, words)] of what was made in this one. game: see checkup.wrong"""
        self.module, self.backups, self.own, self.game, self.steps = Path(module), Path(backups), own, game, steps
        self.data = self.module.read_bytes()
        self.pack, self.lost, twice = gathered(self.data)
        self.files, self.faults, self.first = dict(self.pack.files), [], {}  # files: as they are once all of the first faults are mended. first: {number of the fault: (the names that go, {name: bytes})}
        self.saves = self.earlier()
        self.of_the_file(twice)
        self.whole = not self.first  # nothing keeps anybody from reading it
        self.of_the_rest()
        self.faults.sort(key=lambda one: one.grade)

    # ---- what there is to take from -----------------------------------------------------------
    def earlier(self):
        """The saves of this module that are whole, the latest first, and the user's own one"""
        last = copies.last_whole(self.module, self.backups)
        some = [Save(when, file, True) for when, file in copies.kept_of(self.module, self.backups)] + [Save(file.stat().st_mtime, file, False) for file in (last, self.own) if file and Path(file).is_file()]
        return sorted((one for one in some if not copies.flaws(one.path)), key=lambda one: (-one.when, one.path == self.own))

    def before(self, name, fits=lambda data: True):
        """(the latest save that has this file whole, the file), or None"""
        return next(((one, data) for one in self.saves if (data := one.files.get(name)) and readable(name, data) and fits(data)), None)

    # ---- what keeps everybody from reading it ----------------------------------------------------
    def at_first(self, words, says, gone=(), files=(), safe=True):
        """One of the faults that come first"""
        for name in gone:
            self.files.pop(name, None)
        self.files |= dict(files)
        fault = Fault(words, STOPS, "", "first", (words,), says, safe)
        self.first[words] = (tuple(gone), dict(files))
        self.faults.append(fault)

    def of_the_file(self, twice):
        lost = self.lost
        if not self.files and not lost:  # not even its list of contents can be read
            words = f"nothing in {self.module.name} can be read: {'; '.join(sorted(copies.flaws(self.module))) or 'it holds nothing'}"
            if self.saves:
                self.at_first(words, f"{self.saves[0].said} takes its place. What was made since then is lost", files=self.saves[0].files)
            else:
                self.faults.append(Fault(words, STOPS, says="Nothing here has an earlier save of it. Ask the user for a copy of theirs: a backup, or the file as they once gave it to somebody"))
            return
        whole_areas = {name[:-4] for name in (*self.files, *lost) if name[-4:] in (".are", ".git")}
        missing = {f"{area}.{part}": "is missing" for area in whole_areas for part in ("are", "git") if f"{area}.{part}" not in self.files and f"{area}.{part}" not in lost}
        missing |= {} if "module.ifo" in self.files or "module.ifo" in lost else {"module.ifo": "is missing, without which nothing can be opened"}
        parts, cut, gone = {**lost, **missing}, [name for name, why in lost.items() if why == "is cut off"], set()
        for name in sorted(parts, key=lambda one: (not one.endswith(".are"), one)):  # an area that has to go takes its other files along
            if name in gone:
                continue
            says, files, safe = self.remedy(name)
            gone |= {name for name in says[1]}
            words = f"{name} {parts[name]}" + (f": the end of {self.module.name} is missing, and {len(cut)} of its {len(self.files) + len(lost)} files with it" if name in cut[:1] else "")
            self.at_first(words, says[0], (name, *says[1]), files, safe)
        for name in [name for name in self.files if NO_FILE.search(name.rpartition(".")[0])]:
            new = f"{NO_FILE.sub('_', name.rpartition('.')[0]) or 'nameless'}.{name.rpartition('.')[2]}"
            self.at_first(f"{name}: no file can be called so, and the toolset needs a file for each", f"it is called {new}. Whatever names it has to be changed, too", (name,), {new: self.files[name]}, safe=False)
        if twice:
            self.at_first(f"{self.module.name} has two files with the same name", "the one that counts stays, which is the last", ())

    def remedy(self, name):
        """What is put in the place of a file that can't be read -> ((what that does, (the names of others that go with it)), {name: bytes}, whether it is safe)"""
        area, ending = name[:-4], name[-3:]
        had = self.before(name)
        if ending == "git":
            data = self.broken(name)
            left, lost = what_is_left(data) if data else (gff.Struct(whole.NOBODY), ["all of it"])
            many = sum(len(left.get(kind, ())) for kind in whole.LISTS)
            if had:
                old, came = load_gff(had[1])[0], []
                for kind in whole.LISTS:
                    if kind in lost and len(old.get(kind, ())) or not many and kind in old:
                        left[kind] = old[kind]
                        came.append(kind)
                left.setdefault("AreaProperties", old.get("AreaProperties", gff.Struct(100)))
                if many:
                    return (f"what can be read of it stays, and these lists come from {had[0].said}: {', '.join(came) or 'none'}", ()), {name: whole.things(whole.written(left, b'GIT '))[0]}, True
                return (f"it comes from {had[0].said}. What was changed in it since then is lost", ()), {name: had[1]}, True
            says = f"the {many} things in it that can be read stay. These lists can't be, or only in part: {', '.join(lost)}" if many else f"{area} is empty then. What stood in it is lost, and nothing here has an earlier save of it"
            return (says, ()), {name: whole.things(whole.written(left, b"GIT "))[0]}, True
        if had:
            return (f"it comes from {had[0].said}. What was changed in it since then is lost", ()), {name: had[1]}, True
        if ending == "are":
            return (f"{area} goes out of the module, with what stands in it, for nothing here has an earlier save of its ground. Or ask the user for a copy of theirs", (f"{area}.git", f"{area}.gic")), {}, False
        if name in ("module.ifo", "repute.fac"):
            new = newmodule.files(newmodule.title(self.module.stem.removesuffix("_agent")))[name]
            return (f"it gets a new one. What stood in it is lost: {'its name, its haks and what its scripts do at each event' if ending == 'ifo' else 'all factions of its own'}", ()), {name: new}, ending == "fac"
        if ending in ("gic", "itp", "ncs"):
            return ("it is made anew from the rest", ()), {}, True
        return ("it goes out of the module, for nothing here has an earlier save of it", ()), {}, False

    def broken(self, name):
        """The bytes of a file that can't be read, as far as they are there"""
        return next((self.data[at:at + size] for one, form, at, size in modfile.listed(io.BytesIO(self.data))[2] if modfile.called(one, form) == name), b"")

    # ---- what can be read, and is wrong ----------------------------------------------------------
    def written(self, path, files=None):
        """The module with these files"""
        modfile.write(path, self.files if files is None else files, self.pack)
        return path

    def of_the_rest(self):
        if "module.ifo" not in self.files:
            return
        with tempfile.TemporaryDirectory() as folder:
            path = self.written(Path(folder) / self.module.name) if self.first else self.module
            found = whatswrong.own(path, self.files, game=self.game)
        remedies = Remedies(self)
        for (words, key), times in Counter((words, key) for words, key, _ in found if "no file can be called so" not in words).items():  # two empty chests are two faults, and each of them is there once
            self.faults += [one._replace(words=f"{one.words}, {times} times") if times > 1 else one for one in remedies.of(words, key)]

    # ---- in words ----------------------------------------------------------------------------------
    def where(self, one):
        """ ", at 25, 31" of a thing. All else says it itself"""
        if not one.key.startswith("thing:"):
            return ""
        area, kind, n = one.key[6:].split("/")
        spot = next(((x, y) for what, number, _, _, _, x, y, *_ in panels.standing(self.files[f"{area}.git"]) if what == kind and number == int(n)), None)
        return f" (it stands at {spot[0]:.4g}, {spot[1]:.4g} in {area})" if spot else ""

    @functools.cached_property
    def theirs(self):
        """Which of them the user's own module has, too: those didn't begin here"""
        return {place_of(one) for one in Case(self.own, self.backups, game=self.game).faults} if self.own and self.faults else set()

    def lines(self):
        """The faults, each with its number and what mends it"""
        out = []
        for grade, head in enumerate(HEADS):
            those = [(n, one) for n, one in enumerate(self.faults, 1) if one.grade == grade]
            out += [f"{head}: {len(those) or 'nothing'}{'' if those else ' that a look at its files can find'}"]
            alike = Counter()
            for n, one in those[:MOST * 2]:
                alike[one.rule or n] += 1
                if alike[one.rule or n] > LIKE:
                    continue
                does = f"triage(mend=\"{n}\"){'' if one.safe else ', by its number alone'}: {one.says}" if one.how else one.says
                out += [f"  {n}. {spelled(one.words)}{self.where(one)}{'. The user has it in their own module, too.' if place_of(one) in self.theirs else ''}", *([f"     Mend: {does}"] if does else [])]
            for rule, many in alike.items():
                if many > LIKE and (rest := [(n, one) for n, one in those if one.rule == rule][LIKE:]):
                    out.append(f"  and {len(rest)} more like {next(n for n, one in those if one.rule == rule)}: {listed([n for n, _ in rest])} ({', '.join(one.about[0] if one.about and isinstance(one.about[0], str) else one.words[:40] for _, one in rest[:8])}{' ...' * (len(rest) > 8)})")
            out += [f"  and {len(those) - MOST * 2} more, up to {those[-1][0]}: what is alike is mended together with \"all\", or triage() once more after the first are"] if len(those) > MOST * 2 else []
        return out

    def back(self):
        """What going back as a whole would mean, for the latest saves that aren't as it is now"""
        out = []
        for one in [one for one in self.saves if one.back and one.files != self.pack.files][:2]:
            made = [words for when, words in self.steps if when > one.when]
            out.append(f"  open_module(\"{self.module.stem.removesuffix('_agent')}\", back_to=\"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(one.when))}\"): as it was {copies.spoken(one.when).partition(' (')[2].rstrip(')')}. "
                       f"That takes back {changes(one.files, self.files)}" + (f", so these steps: {'; '.join(made[:6])}{f' and {len(made) - 6} more' if len(made) > 6 else ''}" if made else ""))
        return ["OR ALL OF IT GOES BACK, which also undoes what is fine:", *out] if out else []

    def whose(self, key):
        """A name for what a KEY of panels.py leads to"""
        what, _, its = key.partition(":")
        if what != "thing":
            return its
        area, kind, n = its.split("/")
        return f"the {kind} " + next((name or tag for one, number, name, tag, *_ in panels.standing(self.files[f"{area}.git"]) if one == kind and number == int(n)), n)

    def second(self):
        """What a toolset of other people says to the same file, if the user has fetched it. It only reads, and it knows things that nobody here looks for -> [lines]"""
        try:
            said = whatswrong.second_opinion(self.module, self.files)
        except (RuntimeError, ValueError, LookupError, OSError) as err:
            return [f"MOONGLOW, another toolset, was asked, too. {err}"]
        if said is None:
            return ["MOONGLOW, another toolset, is still reading the same file. The next triage() has its answer: call it in a few minutes, if it matters."]
        if not said["there"]:
            offer = bool(said["costs"]) and "moonglow" not in offered
            offered.add("moonglow")
            return [f"MOONGLOW, another toolset, could give a second opinion, but it isn't here ({said['costs']}). If the user wants one, they start tools\\install_moonglow.cmd. Offer it once."] if offer else []
        found = said["found"]
        hints = sum(one["hint"] for one in found)
        count = " and ".join(f"{n} {word}{'s' * (n != 1)}" for n, word in ((len(found) - hints, "fault"), (hints, "hint")) if n)
        return [f"MOONGLOW, another toolset, has read the same file: {count or 'nothing wrong'}." + (" A hint may be meant so. These have no number: mend them with the tool for that thing." if found else ""),
                *(f"  {'Hint' if one['hint'] else 'Fault'}: {f'{self.whose(one['key'])}: ' if one['key'] else ''}{one['words']}{self.where(SimpleNamespace(**one))}" for one in found[:MOST]),
                *([f"  and {said['many'] - MOST} more"] if said["many"] > MOST else [])]

    def next(self):
        """What the agent does now"""
        safe, alone, others = ([n for n, one in enumerate(self.faults, 1) if test(one)] for test in (lambda one: one.how and one.safe, lambda one: one.how and not one.safe, lambda one: not one.how))
        return [f"NEXT: tell the user in plain words what is broken, and what mending it costs. After their yes: triage(mend=\"all\") mends {listed(safe)}." if safe else "",
                f"By its number alone, for the user has to decide it: {listed(alone)}." if alone else "", f"With the tools that are named, or by the user: {listed(others)}." if others else ""]

    def told(self):
        return "\n".join(filter(None, [*self.lines(), *self.back(), *(self.next() if self.faults else ())]))


def spelled(words):
    """How a sentence begins, but no name of a file"""
    return words if re.match(r"[^:',]{1,16}\.\w{3}\b", words) else words[:1].upper() + words[1:]


def listed(numbers):
    return ", ".join(map(str, numbers[:30])) + (" and more" if len(numbers) > 30 else "")


def changes(then, now):
    """What somebody loses who goes from now back to then, in words"""
    kinds = {"dlg": "conversation", "nss": "script", **{ending: kind for kind, ending in ENDINGS.items()}}
    areas = lambda files: {name[:-4] for name in files if name.endswith(".are")}
    new, gone = sorted(areas(now) - areas(then)), sorted(areas(then) - areas(now))
    other = sorted({name[:-4] for name in now if name[-4:] in (".are", ".git") and now[name] != then.get(name)} - {*new})
    out = [f"the whole area {area}" for area in new[:6]] + [f"changes in {', '.join(other[:6])}{f' and {len(other) - 6} more areas' if len(other) > 6 else ''}"] * bool(other)
    for ending, kind in kinds.items():
        if some := sorted(name[:-4] for name, data in now.items() if name.endswith(f".{ending}") and data != then.get(name)):
            out.append(f"the {kind}{'s' * (len(some) > 1)} {', '.join(some[:4])}{f' and {len(some) - 4} more' if len(some) > 4 else ''}")
    return (", ".join(out) or "only settings") + (f". It brings back {', '.join(gone[:6])}" if gone else "")


# ---- what mends what -----------------------------------------------------------------------------
class Rule(NamedTuple):
    pattern: str
    grade: int
    how: str = ""     # what of Remedies says more about it, or the name of what mends it
    says: str = ""    # {0}, {1}: what the pattern found
    safe: bool = True


START = 'set_properties("module", {"Start": "AREA at X, Y"}) says where players begin'
RULES = (  # the first one that fits counts. A sentence of checkup.py or gameplay.py that none of them knows fails test_triage.py
    Rule(r"module\.ifo lists areas that aren't there: (.+)", STOPS, "areas_back"),
    Rule(r"module\.ifo doesn't list (.+), so the game", PLAYERS, "areas", "the module lists it again"),
    Rule(r"module\.ifo lists (.+) more than once", ODD, "areas", "once is enough"),
    Rule(r"it has no area", STOPS, says="new_area(...) makes its first one"),
    Rule(r"players begin (?:in|outside of) |nowhere is said where players begin", STOPS, "begin"),
    Rule(r"haks that aren't installed: (.+)", STOPS, "haks", "{0} is no longer asked for, and what came from there is missing for good. Better: ask the user for the file, it belongs into the game's folder hak. "
         "install_custom_content(...) takes a download", safe=False),
    Rule(r"(\S+) is \d+ x \d+ tiles large, and has ", STOPS, "ground"),
    Rule(r"(\S+) has tiles that its tileset hasn't", STOPS, "ground"),
    Rule(r"the tileset of (\S+): ", STOPS, says="its tileset comes with a hak that isn't here or isn't in the module: list_custom_content() says what is installed, add_haks([...]) adds one"),
    Rule(r"(\S+) has tiles that don't fit to their neighbors", ODD, says='seams in the ground. look and area_map("{0}") show them, shape_terrain("{0}", ...) paints that part anew'),
    Rule(r"(\S+)\.are says that it is ", ODD, "area", "it gets its own name again"),
    Rule(r"two stand on one and the same spot of (\S+): ", ODD, "spots", "one of them takes a step aside"),
    Rule(r"these stand in (\S+) where nobody can walk", PLAYERS, "spots", "they go to the nearest spot where somebody can stand"),
    Rule(r"outside of (\S+): ", PLAYERS, "spots", "it comes in to the nearest spot inside"),
    Rule(r"only a sound with one channel comes from a spot, and these in (\S+) have two: ", PLAYERS, says="the game doesn't play them from there. make_sound(\"heard 15 m far\", name=...) gives such a sound a copy with one "
         "channel, or it is heard everywhere in the area"),
    Rule(r"(\S+)\.gi[ct] (?:is missing|has \d+ notes|counts )", ODD, "area", "the lists of the area are put in order. Nothing in it is lost"),
    Rule(r"what these have in (\S+) is empty or only a name", PLAYERS, "area", "they get what their blueprints have"),
    Rule(r"(door|trigger) '(.*?)' in (\S+) leads to (\w+) '(.*?)', which isn't", PLAYERS, "door"),
    Rule(r"(door|trigger) '(.*?)' in (\S+) has no complete destination", ODD, says='link_areas("{2}", "{1}", to_area=..., to_tag=...) gives it one. If it leads nowhere on purpose, nothing has to be done'),
    Rule(r"(door|trigger) '(.*?)' in (\S+) leads to '(.*?)', but \d+ objects have that tag", PLAYERS, says='set_properties("AREA > {3} at X, Y", {{"Tag": "..."}}) gives all but one another tag, then link_areas'),
    Rule(r"waypoint '(.*?)' in (\S+) stands inside the transition", PLAYERS, says='set_properties("{1} > {0}", {{"X": ..., "Y": ...}}) moves it out of the trigger'),
    Rule(r"one way: (door|trigger) '(.*?)' in (\S+) leads to door '(.*?)'", ODD, says='it may be meant so. link_areas("{2}", "{1}", to_area=..., to_tag="{3}") leads back, too'),
    Rule(r"(.+?) has half a sign for a color in ", ODD, "colors", "a color that never ends gets its end, and what is left of a broken sign goes. No word is lost"),
    Rule(r"(\S+) has fields of another type", PLAYERS, "types", "each gets the type that the game has for it, with the same value"),
    Rule(r"(\S+)\.dlg has no line to begin with", PLAYERS, "talk_begins", "it begins with its first line", safe=False),
    Rule(r"(\S+)\.dlg points to lines that aren't there", PLAYERS, "talk_ends", "it no longer points there. The lines that are there stay"),
    Rule(r"the palette of (\w+?)s (?:doesn't list|lists) ", ODD, "palette", "the palette lists again what there is. No blueprint is changed"),
    Rule(r"repute\.fac has \d+ factions", PLAYERS, "sides"),
    Rule(r"the faction PC is for the players alone", PLAYERS, says='ask the user on which side they shall be. edit_blueprint and set_properties give them one: {"Faction": "Defender"} for a friend, "Hostile" for a foe'),
    Rule(r"(\S+)\.nss isn't compiled", PLAYERS, "script"),
    Rule(r"\d+ rows? of (\w+)\.2da nowhere to be found: (.+)", PLAYERS, says="the table comes with a hak that isn't here, or a row went out of it: read_2da(\"{0}\") shows what it has"),
    Rule(r"\d+ (.+?)s? nowhere to be found: (.+)", PLAYERS, "nowhere"),
    Rule(r"\d+ names or descriptions come from a \.tlk", ODD, says="the user knows which .tlk it had. Module Properties, Custom Content names it"),
    Rule(r".*(?:can't be opened: it is static|needs a key but|is empty, and no script|makes treasure when)", ODD, says="it may be meant so. set_properties changes it, place and make_thing fill it"),
)


class Remedies:
    """Says what mends each fault of a Case. It only looks"""
    def __init__(self, case):
        self.case, self.files = case, case.files
        self.info = load_gff(self.files["module.ifo"])[0]
        self.haks = tuple(str(one["Mod_Hak"]) for one in self.info.get("Mod_HakList", ()))
        self.no_hak = [hak for hak in self.haks if not hakbox.hak_path(hak).is_file()]

    @functools.cached_property
    def asked(self):
        """All that is asked for by something in the module"""
        return release.references(self.files)

    def of(self, words, key):
        """[Fault]: mostly one"""
        for rule in RULES:
            if hit := re.match(rule.pattern, words):
                plain = Fault(words, rule.grade, key, rule.how, hit.groups(), rule.says.format(*hit.groups()) if hit.groups() and "{" in rule.says else rule.says, rule.safe and bool(rule.how), rule.pattern)
                asked = getattr(self, f"for_{rule.how}", None)
                more = asked(plain, *hit.groups()) if asked else plain
                return more if isinstance(more, list) else [more]
        return [Fault(words, PLAYERS, key)]

    def for_areas_back(self, one, _):
        there = {name[:-4] for name in self.files if name.endswith(".are")}
        lost = list(dict.fromkeys(name for row in self.info.get("Mod_Area_list", ()) if (name := str(row["Area_Name"]).lower()) not in there))
        back = {name: had for name in lost if (had := self.case.before(f"{name}.are")) and self.case.before(f"{name}.git")}
        says = [f"{name} comes back as it was in {had[0].said}" for name, had in back.items()] + [f"{name} goes out of the list, for no save here has it" for name in lost if name not in back]
        return one._replace(how="areas", says="; ".join(says[:8]))

    def for_begin(self, one):
        return one._replace(says=f"they begin in {spot[0]} at {spot[1]:.4g}, {spot[2]:.4g}. {START} if it shall be elsewhere", about=spot, safe=True) if (spot := self.a_start()) else one._replace(how="", says=START, safe=False)

    def a_start(self):
        """(area, x, y) where players can begin: in the area where they did, else in the first one that has a floor, near its middle"""
        areas = [str(row["Area_Name"]).lower() for row in self.info.get("Mod_Area_list", ())] + [name[:-4] for name in self.files if name.endswith(".are")]
        for area in dict.fromkeys([str(self.info.get("Mod_Entry_Area", "")).lower(), *areas]):
            if f"{area}.are" in self.files and (paths := self.paths(area)) and (spot := nearest(paths, paths.width * terrain.TILE / 2, paths.height * terrain.TILE / 2)):
                return area, *spot
        return None

    def paths(self, area):
        try:
            return walk.Walk(self.files[f"{area}.are"], tilebook.load(str(load_gff(self.files[f"{area}.are"])[0].get("Tileset", "")), self.haks), self.haks)
        except (ValueError, KeyError, IndexError):
            return None

    def for_ground(self, one, area):
        large = lambda fields: int(fields.get("Width", 0)) * int(fields.get("Height", 0))
        fits = lambda data: large(its := load_gff(data)[0]) == len(its.get("Tile_List", ())) > 0 and data != self.files[f"{area}.are"]
        if had := self.case.before(f"{area}.are", fits):
            return one._replace(how="part", about=(f"{area}.are", had[1]), says=f"its ground comes from {had[0].said}. What stands in it stays, and what was changed in its ground since then is lost", safe=True)
        return one._replace(how="", says=f'no save here has its ground whole. The user may have a copy, or new_area makes one in its place', safe=False)

    def for_door(self, one, kind, tag, area, _, goal):
        back = [(name[:-4], str(door["Tag"])) for name, data in self.files.items() if name.endswith(".git") and tag.encode() in data for door in load_gff(data)[0].get("Door List", ())
                if str(door.get("LinkedTo", "")).lower() == tag.lower() and int(door.get("LinkedToFlags", 0)) == 1]
        if tag and len(back) == 1:  # the door on the other side got another tag, and still leads here
            return one._replace(how="linked", about=(area, kind, tag, back[0][1]), says=f"it leads to the door {back[0][1]} in {back[0][0]}, which leads here", safe=True)
        stood = next(((name[:-4], save) for save in self.case.saves[:3] for name, data in save.files.items() if name.endswith(".git") and goal.encode() in data and any(
            str(other.get("Tag", "")).lower() == goal.lower() for kind in ("Door List", "WaypointList") for other in load_gff(data)[0].get(kind, ()))), None) if goal else None
        return one._replace(how="", safe=False, says=(f"{goal} stood in {stood[0]} in {stood[1].said}. " if stood else "") + f'link_areas("{area}", "{tag}", to_area=..., to_tag=...) leads it to a door that is there')

    def for_sides(self, one):
        named = [(name, int(row.get("FactionID", 0))) for name, data in self.files.items() if name[-4:] in (".utc", ".git") for row in ([load_gff(data)[0]] if name.endswith(".utc") else load_gff(data)[0].get("Creature List", ()))]
        most = max((number for _, number in named), default=0)
        if had := self.case.before("repute.fac", lambda data: len(load_gff(data)[0].get("FactionList", ())) > most):
            return one._replace(how="part", about=("repute.fac", had[1]), says=f"the factions come from {had[0].said}", safe=True)
        return one._replace(says="they become commoners, whom nobody attacks. edit_blueprint and set_properties give them another faction", safe=False)

    def for_palette(self, one, kind):
        """What a palette lists and isn't there may have been lost: it comes back, if anybody knows how it was"""
        back, ending = {}, ENDINGS[kind]
        for code in re.findall(r"[^\s,]+", (re.match(r"the palette of \w+ lists (.+), and there is no such", one.words) or [""] * 2)[1].partition(" and ")[0]):
            if had := self.case.before(f"{code}.{ending}"):
                back[code] = had[1], f"{code} comes back from {had[0].said}"
            elif ending in ("utc", "utp") and (stands := self.standing(code)):
                back[code] = stands[0][::2], f"{code} gets a blueprint again, as the one that stands in {stands[0][0]}"
        return one._replace(about=(kind, {f"{code}.{ending}": what for code, (what, _) in back.items()}), says="; ".join([said for _, said in back.values()] + [one.says.partition(". ")[0] if back else one.says]))  # "no blueprint is changed" beside one that comes back confuses

    def standing(self, code):
        """[(area, its entry, the name of the list)] of the creatures and placeables that have this blueprint"""
        return [(file[:-4], row, field) for file, data in self.files.items() if file.endswith(".git") and code.encode() in data.lower() for field in ("Creature List", "Placeable List")
                for row in load_gff(data)[0].get(field, ()) if str(row.get("TemplateResRef", "")).lower() == code]

    def for_script(self, one, name):
        """Whether it can be compiled, and else what the compiler says"""
        errors = compiled(self.case, name)
        if ("ncs", name) not in self.asked:
            one = one._replace(grade=ODD, words=f"{one.words}, and nothing asks for it")
        if errors is None:
            return one._replace(about=(name,), says="it is compiled", safe=True)
        had = next((save for save in self.case.saves if save.files.get(f"{name}.ncs", b"").startswith(b"NCS V1.0") and f"{name}.nss" in save.files), None)
        fault = one._replace(words=f"{one.words}, for it has a mistake: {errors}" if "Nobody could compile" not in errors else one.words)
        by_hand = f'read_script("{name}") shows it, change_script("{name}", ...) mends the line, compile_script("{name}") tries it' if fault.words != one.words else errors
        if had:
            return fault._replace(how="parts", about=tuple((f"{name}.{part}", had.files[f"{name}.{part}"]) for part in ("nss", "ncs")), safe=False,
                                  says=f"the script comes from {had.said}, where it was compiled. What was changed in it since then is lost. Better: {by_hand}")
        return fault._replace(how="", safe=False, says=by_hand)

    def for_nowhere(self, one, kind, names):
        """What is asked for and isn't there: one fault for each"""
        out, ending = [], KINDS.get(kind, "")
        for name, where in re.findall(r"([^\s;,()]+) \(([^()]*)\)", names):
            key = whatswrong.whereabouts(f"{name}.{ending} {where}", self.files)
            by = self.who_asks(key[5:], ending, name) if key.startswith("area:") else None
            words = f"the {kind} {name} is nowhere to be found, and is asked for in {where}{f', by {by[1]}' if by else ''}"
            fault = one._replace(words=words, how="", about=(name,), says="", safe=False, key=by[0] if by else key)
            stands = self.standing(name)
            if had := self.case.before(f"{name}.{ending}") if ending in checkup.GFFS or ending == "ncs" else None:
                parts = tuple((file, data) for file in (f"{name}.{ending}", *([f"{name}.nss"] if ending == "ncs" else [])) if (data := had[0].files.get(file)) and file not in self.files)
                fault = fault._replace(how="parts", about=parts, says=f"it comes back from {had[0].said}", safe=True)
            elif stands and ending in ("utc", "utp"):
                fault = fault._replace(how="blueprint", about=(f"{name}.{ending}", stands[0][0], stands[0][2]), says=f"it gets a blueprint again, as the one that stands in {stands[0][0]}", safe=True)
            elif self.no_hak:
                fault = fault._replace(says=f"likely it is in a hak that isn't installed: {', '.join(self.no_hak[:6])}")
            else:
                fault = fault._replace(says=ELSE.get(ending, "whatever names it has to name something that is there: find_blueprints and look_up find it"))
            out.append(fault._replace(grade=ODD) if stands and ".nss" not in where and not self.called_for(name) else fault)  # who stands there needs none: the toolset alone misses it
        return out + ([one._replace(words=f"{one.words.partition(' nowhere')[0]} are nowhere to be found, and only the first {len(out)} have a line of their own", how="", says="triage() names the next once those are mended", safe=False)]
                      if one.words.endswith(" ...") else [])

    def who_asks(self, area, ending, name):
        """(KEY, name) of the first thing in the area that asks for this file, or None if it is the area itself"""
        root = load_gff(self.files[f"{area}.git"])[0]
        return next(((f"thing:{area}/{kind}/{n}", title) for kind, n, title, *_ in panels.standing(self.files[f"{area}.git"])
                     if (ending, name) in release.asked_by(root[LIST_OF[kind]][n], LIST_OF[kind])), None)

    def called_for(self, name):
        """Whether an encounter brings this creature: then nobody comes"""
        return any(str(row.get("ResRef", "")).lower() == name for file, data in self.files.items() if file.endswith(".git") for one in load_gff(data)[0].get("Encounter List", ()) for row in one.get("CreatureList", ()))


LIST_OF = {kind: name for name, kind in panels.LISTS.items()}
ELSE = {"ncs": "make_script or write_script makes one of that name, or set_properties clears the event that asks for it", "utc": "make_person or make_monster makes one, or another takes its place in the encounter or script",
        "uti": "make_item makes one, or edit_blueprint gives them another", "dlg": "write_conversation makes one of that name, or edit_blueprint takes it off them", "utp": "make_placeable or edit_blueprint makes one"}


def compiled(case, name):
    """None if the script can be compiled, else what is wrong with it"""
    work = Bench(case.files)
    work.codes[name] = case.files[f"{name}.nss"].decode("cp1252", "replace")
    _, errors, _ = work.compiled(name, work.codes[name])
    return "; ".join(errors[:3]) or None


def nearest(paths, x, y):
    """The closest spot where somebody can stand, else where nobody knows whether they can"""
    for far in (15, 60):
        if spot := paths.nearest(x, y, far):
            return spot
    return None


class Bench(byfiles.Open):
    """The files of a module, to be mended. What each remedy of the faults does. Nobody has it open, and nothing is written from here"""
    def __init__(self, files):  # only what its parts need that make palettes and compile scripts: there is no file yet
        super(byfiles.Open, self).__init__(files)
        self.desktop, self.skeletons, self.codes = byfiles.Desk("triage"), {}, {}

    def changed(self, name, change):
        """Changes the fields of a file"""
        fields, kind = load_gff(self.check.kept[name])
        change(fields)
        self.check.kept[name] = packed(fields, kind)

    def to_part(self, _, name, data):
        self.check.kept[name] = data

    def to_parts(self, _, *those):
        self.check.kept.update(those)
        self.palettes([name for name, _ in those if name[-3:] in byfiles.KIND_OF])

    def to_areas(self, case, *_):
        """The module lists each area that is there, once. One that got lost comes back from the latest save that has it"""
        rows, there = [], lambda name: f"{name}.are" in self.check.kept
        for row in load_gff(self.check.kept["module.ifo"])[0].get("Mod_Area_list", ()):
            name = str(row["Area_Name"]).lower()
            if not there(name) and (ground := case.before(f"{name}.are")) and (stands := case.before(f"{name}.git")):
                self.check.kept.update({f"{name}.are": ground[1], f"{name}.git": stands[1], **({f"{name}.gic": notes[1]} if (notes := case.before(f"{name}.gic")) else {})})
            rows += [name] if there(name) and name not in rows else []
        rows += sorted({name[:-4] for name in self.check.kept if name.endswith(".are")} - {*rows})
        self.changed("module.ifo", lambda info: info.update(Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef(name)) for name in rows])))

    def to_begin(self, _, area, x, y):
        paths = Remedies.paths(self.asking(), area)
        up = paths.up(x, y) or 0.0
        self.changed("module.ifo", lambda info: info.update(Mod_Entry_Area=gff.ResRef(area), Mod_Entry_X=gff.Float(x), Mod_Entry_Y=gff.Float(y), Mod_Entry_Z=gff.Float(up), Mod_Entry_Dir_X=gff.Float(0.0), Mod_Entry_Dir_Y=gff.Float(1.0)))

    def asking(self):
        """What Remedies.paths needs to know"""
        return type("Asking", (), {"files": self.check.kept, "haks": self.its_haks()})

    def to_haks(self, *_):
        gone = {hak for hak in self.its_haks() if not hakbox.hak_path(hak).is_file()}
        self.changed("module.ifo", lambda info: info.update(Mod_HakList=gff.List([one for one in info["Mod_HakList"] if str(one["Mod_Hak"]) not in gone])))

    def to_area(self, _, area):
        self.check.kept.update(whole.area_files(self.check.kept, area, whole.finder(self.check.kept, self.its_haks()), int(load_gff(self.check.kept[f"{area}.are"])[0].get("Version", 0)) + 1))

    def to_spots(self, _, area):
        """Everything stands inside, and everybody where somebody can stand and nobody else does"""
        paths, taken = Remedies.paths(self.asking(), area), []

        def change(stands):
            ground = load_gff(self.check.kept[f"{area}.are"])[0]
            wide, deep = (int(ground[name]) * terrain.TILE for name in ("Width", "Height"))
            for kind in whole.LISTS:
                for one in stands.get(kind, ()):
                    names = ("XPosition", "YPosition") if "XPosition" in one else ("X", "Y")
                    was = x, y = tuple(float(one.get(name, 0)) for name in names)
                    if not checkup.inside(ground, x, y):
                        x, y = (min(max(value if math.isfinite(value) else 0, 1), most - 1) for value, most in ((x, wide), (y, deep)))
                    if kind == "Creature List" and paths:
                        stuck = paths.stands(x, y) is False and paths.up(x, y, free=True) is None
                        x, y = nearest(paths, x, y) or (x, y) if stuck else (x, y)
                        around = [(x + 1.5 * math.cos(turn * math.pi / 4), y + 1.5 * math.sin(turn * math.pi / 4)) for turn in range(8)]
                        if any(math.dist((x, y), other) < 0.05 for other in taken):
                            x, y = next((spot for spot in around if checkup.inside(ground, *spot) and paths.stands(*spot) is not False and all(math.dist(spot, other) > 1 for other in taken)), (x, y))
                        taken.append((x, y))
                    if (x, y) != was:
                        one.update(zip(names, map(gff.Float, (x, y))))
        self.changed(f"{area}.git", change)

    def to_linked(self, _, area, kind, tag, goal):
        def change(stands):
            for one in stands["Door List" if kind == "door" else "TriggerList"]:
                if str(one.get("Tag", "")) == tag:
                    one["LinkedTo"], one["LinkedToFlags"] = gff.CExoString(goal), gff.Byte(1)
        self.changed(f"{area}.git", change)

    def to_colors(self, _, name):
        def change(fields):
            todo = [fields]
            for one in todo:  # it grows on the way
                for (field, language), right in colortext.halves(one).items():
                    one[field].entries[language] = right
                todo += [part for value in one.values() for part in ([value] if isinstance(value, dict) else value if isinstance(value, list) else ()) if isinstance(part, dict)]
        self.changed(name, change)
        self.palettes([name] if name[-3:] in byfiles.KIND_OF else [])

    def to_types(self, _, name):
        def change(fields):
            for key, value in fields.items():
                if (kind := checkup.TYPES.get(key)) and type(value) is not kind and not isinstance(value, (dict, list, gff.CExoLocString)) and kind not in (gff.List, gff.Struct, gff.CExoLocString, gff.VOID):
                    number = issubclass(kind, (int, float))
                    try:
                        fields[key] = kind(float(value) if issubclass(kind, float) else int(value) if number else str(value))
                    except ValueError:  # a word where a number belongs
                        fields[key] = kind(0)
                for one in [value] if isinstance(value, dict) else value if isinstance(value, list) else ():
                    if isinstance(one, dict):
                        change(one)
        self.changed(name, change)

    def to_talk_begins(self, _, name):
        self.changed(f"{name}.dlg", lambda talk: talk.update(StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))])) if talk.get("EntryList") else None)

    def to_talk_ends(self, _, name):
        def change(talk):
            for rows, links, others in (([talk], "StartingList", "EntryList"), (talk.get("EntryList", ()), "RepliesList", "ReplyList"), (talk.get("ReplyList", ()), "EntriesList", "EntryList")):
                for row in rows:
                    row[links] = gff.List([link for link in row.get(links, ()) if int(link["Index"]) < len(talk.get(others, ()))])
        self.changed(f"{name}.dlg", change)

    def to_palette(self, _, kind, back):
        """Each blueprint of this kind is listed once, and nothing that isn't there"""
        for name, what in back.items():
            self.check.kept[name] = what if isinstance(what, bytes) else self.of_who_stands(name, *what)
        file, its = f"{palette.FILES[kind]}palcus.itp", f".{ENDINGS[kind]}"
        rows = [str(row["RESREF"]).lower() for entries in byfiles.lists_of(load_gff(self.check.kept[file])[0].get("MAIN", gff.List())) for row in entries if "RESREF" in row] if file in self.check.kept else []
        there = [name for name in self.check.kept if name.endswith(its)]
        in_haks = {name[:-4] for name in self.in_haks() if name.endswith(its)}
        self.palettes([*there, *(f"{code}{its}" for code in dict.fromkeys(rows) if f"{code}{its}" not in self.check.kept and (code not in in_haks or rows.count(code) > 1))])

    def to_sides(self, _):
        many = len(load_gff(self.check.kept["repute.fac"])[0].get("FactionList", ())) if "repute.fac" in self.check.kept else 0
        for name in [name for name in self.check.kept if name[-4:] in (".utc", ".git")]:
            fields, kind = load_gff(self.check.kept[name])
            if those := [one for one in ([fields] if name.endswith(".utc") else fields.get("Creature List", ())) if int(one.get("FactionID", 0)) >= many]:
                for one in those:
                    one["FactionID"] = gff.Word(2)
                self.check.kept[name] = packed(fields, kind)

    def to_script(self, _, name):
        self.compiled(name, self.check.kept[f"{name}.nss"].decode("cp1252", "replace"))

    def to_blueprint(self, _, file, area, field):
        self.check.kept[file] = self.of_who_stands(file, area, field)
        self.palettes([file])

    def of_who_stands(self, file, area, field):
        """The blueprint, from the first in this list of the area that has it"""
        entry = next(row for row in load_gff(self.check.kept[f"{area}.git"])[0][field] if str(row.get("TemplateResRef", "")).lower() == file[:-4])
        made = as_blueprint(entry, file[:-4], whole.finder(self.check.kept, self.its_haks()))
        made["PaletteID"] = gff.Byte(self.its_folder(file))
        return whole.written(made, f"{file[-3:].upper()} ".encode())

    def its_folder(self, file):
        """The number of the folder in which a palette lists this blueprint, else of its first one: with any other number nobody finds it there"""
        name = next(f"{palette.FILES[kind]}palcus.itp" for kind in palette.FILES if ENDINGS[kind] == file[-3:])
        tree = load_gff(self.check.kept[name])[0].get("MAIN", gff.List()) if name in self.check.kept else self.folders(name[:-10])
        numbered = [entry for entries in byfiles.lists_of(tree) for entry in entries if "RESREF" not in entry and "ID" in entry]
        return next((int(one["ID"]) for one in numbered if any(str(row.get("RESREF", "")).lower() == file[:-4] for row in one.get("LIST", ()))), min((int(one["ID"]) for one in numbered), default=0))


CALL = re.compile(r"\b[a-z\d]+(?:_[a-z\d]+)+\b|\w\(")
ASKED = re.compile(r"the (?:script|conversation) \S+ is nowhere")  # by somebody whose window of settings has a field for it


def for_people(case):
    """The same for somebody who clicks, in the window of our own toolset: each fault with its number, where it is and what mends it, in the words that an agent reads. Of what only a tool can do they
    don't read, for nobody there types a call"""
    out, said = [], lambda says: " ".join(some for some in re.split(r"(?<=[.;]) ", says) if not CALL.search(some))
    for n, one in enumerate(case.faults[:3 * MOST], 1):
        words = spelled(one.words)
        out.append({"n": n, "words": words[0].upper() + words[1:], "key": one.key, "hint": one.grade == ODD, "head": HEADS[one.grade].capitalize()})
        if one.how:
            out[-1] |= {"mend": said(one.says) or "it is put right", "safe": one.safe}
        elif tip := "a click leads to what asks for it: choose another one there, or (none)" if ASKED.match(one.words) and one.key.partition(":")[0] in ("module", "area", "thing", "blueprint") else said(one.says):
            out[-1]["tip"] = tip
    return {"who": "own", "title": "This toolset", "there": True, "costs": "", "many": len(case.faults), "found": out, "all": sum(bool(one.how) and one.safe for one in case.faults)}


def meant(case, which):
    """[the numbers] that are asked for: "all", "2", "2, 3 and 5" """
    words = str(which).strip().lower()
    if not case.faults:
        raise ValueError(f"Nothing is wrong with {case.module.name} that a look at its files can find")
    if words in ("all", "everything", "yes"):
        return [n for n, one in enumerate(case.faults, 1) if one.how and one.safe]
    numbers = [int(one) for one in re.findall(r"\d+", words)]
    if not numbers or (wrong := [n for n in numbers if not 1 <= n <= len(case.faults)]):
        raise ValueError(f"There is no fault {', '.join(map(str, wrong)) if numbers else repr(which)}: they go from 1 to {len(case.faults)}, or \"all\" for all that is safe")
    if by_hand := [n for n in numbers if not case.faults[n - 1].how]:
        raise ValueError(f"{', '.join(map(str, by_hand))} can't be mended from here. {case.faults[by_hand[0] - 1].says}")
    return list(dict.fromkeys(numbers))


def again(told, case, which):
    """The user said yes to faults with these numbers, and the file may have changed since they were told -> the same faults as they are numbered now"""
    numbers, now = [int(one) for one in re.findall(r"\d+", str(which))], {place_of(one): n for n, one in enumerate(case.faults, 1)}
    if not numbers:
        return which
    if wrong := [n for n in numbers if not 1 <= n <= len(told)]:
        raise ValueError(f"There is no fault {listed(wrong)}: they go from 1 to {len(told)}")
    if not (left := [now[place_of(told[n - 1])] for n in numbers if place_of(told[n - 1]) in now]):
        raise ValueError(f"{listed(numbers)} is no longer there: something has mended it since. triage() looks again")
    return ", ".join(map(str, left))


def opens(case, made_here=False):
    """Whether anybody can open it. made_here: it is worked in itself, for the user has no other one"""
    many = sum(one.grade == STOPS for one in case.faults)
    what = ("the agent's copy, in which all work is done" if case.module.stem.endswith("_agent") else "made here, and worked in itself" if made_here else
            "THE USER'S OWN MODULE. It is only read: what is mended goes into a copy, which is made then")
    return (f"{case.module.name}, {what}, saved {copies.spoken(case.module.stat().st_mtime)}. CAN IT BE OPENED? "
            + (f"NO: {many} thing{'s' * (many > 1)} below stop{'s' * (many == 1)} the game or the toolset." if many else "Yes, as far as its files can tell."))


def of_their_own(case, known):
    """Whether the user's own module is as it was. known: see Original.known"""
    if not case.own:
        return ""
    was, now = known.get(str(case.module), {}).get("original"), [case.own.stat().st_mtime_ns, case.own.stat().st_size]
    said = (f"nobody wrote down how it was. It was saved last {copies.spoken(case.own.stat().st_mtime)}" if not was else
            "UNTOUCHED, as it was when the copy was made" if was == now else f"changed since the copy was made, {copies.spoken(case.own.stat().st_mtime)}, by the user or a program of theirs. Nothing here writes to it without their yes to update_original")
    broken = copies.flaws(case.own)
    return f"THE USER'S OWN MODULE {case.own.name}: {said}." + (f" It is broken, too: {'; '.join(sorted(broken)[:3])}. So that didn't begin here." if broken else "")


def mended(case, which):
    """Mends these faults of the module -> (what to say, whether it was written). A backup of how it was is made before"""
    numbers = meant(case, which)
    if not numbers:
        return "Nothing of it can be mended safely. Each fault says what to do about it, and one with a triage(mend=...) of its own is mended by its number.", False
    first = [n for n, one in enumerate(case.faults, 1) if one.how == "first"]
    left = [n for n in first if n not in numbers]
    along = [n for n in left if case.faults[n - 1].safe and any(one not in first for one in numbers)]  # nobody can write into a file that can't be read
    if any(n not in first for n in numbers) and (stays := [n for n in left if n not in along]):
        raise ValueError(f"{listed(stays)} comes first: as long as that isn't mended, nothing else in {case.module.name} can be. Ask the user about it")
    numbers = sorted({*numbers, *along})
    files = dict(case.pack.files)
    for n in numbers:
        if case.faults[n - 1].how == "first":
            gone, new = case.first[case.faults[n - 1].about[0]]
            files = {name: data for name, data in files.items() if name not in gone} | new
    work, trouble = Bench(files), {}
    for n in numbers:
        one = case.faults[n - 1]
        try:
            if one.how != "first":
                getattr(work, f"to_{one.how}")(case, *one.about)
        except (KeyError, ValueError, IndexError, OSError, RuntimeError, struct.error) as err:
            trouble[n] = f"{type(err).__name__}: {err}"
    new = case.module.with_name(f"{case.module.stem}.new.mod")
    try:
        modfile.write(new, work.check.kept, case.pack, surely=True)
        after = Case(new, case.backups, None, case.game)
        known = {place_of(one) for one in case.faults}
        came = {name.rpartition(".")[0] for name in work.check.kept if name not in case.files}  # what is wrong in an area that has come back is better than no area
        if worse := [one for one in after.faults if one.grade < ODD and place_of(one) not in known and not came & {*re.findall(r"[\w-]+", one.words)}]:
            return (f"NOTHING WAS CHANGED: with that, something else would be broken: {'; '.join(one.words for one in worse[:4])}. Mend them one by one, or go back to an earlier save.", False)
        still = {place_of(one) for one in after.faults}
        kept = keep_broken(case) if first else copies.back_up(case.module, case.backups)
        stage.patient(lambda: os.replace(new, case.module))
    finally:
        new.unlink(missing_ok=True)
    if not copies.flaws(case.module):
        copies.keep(case.module, case.backups, time.time())
    done = [n for n in numbers if n not in trouble and place_of(case.faults[n - 1]) not in still]
    out = [f"MENDED: {listed(done) or 'none'}. " + "; ".join(f"{case.faults[n - 1].words} -> {case.faults[n - 1].says}" for n in done[:8])]
    out += [f"NOT MENDED: {n}. {case.faults[n - 1].words}{f' ({trouble[n]})' if n in trouble else ''}" for n in numbers if n not in done]
    after.module = case.module
    out += [f"How it was before is kept as {kept.name}." + ("" if first else ' open_module(..., back_to="last") returns to it.'), "LOOKED AT AGAIN, with new numbers:", *after.lines()]
    return "\n".join(out), True


def keep_broken(case):
    """A broken one is no backup that anybody goes back to, so it lies beside them, as with copies.mend"""
    kept = case.backups / f"{case.module.stem}_broken.mod"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(case.data)
    return kept


def place_of(one):
    """The same for one and the same fault before and after, though the numbers in its words may be others"""
    return re.sub(r"\d+", "#", one.words)
