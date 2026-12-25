"""Parts of another module for the one that is open: an area, somebody or a script out of a file in the store, with all that hangs on them. The other file is only read, and nothing is written
here either: what comes along is worked out as {file: bytes}, and the tool shows it first, as all that is new. What both modules call the same but is not the same gets a free name in everything
that comes along. What can't come, such as a door to an area that stays behind, is told. Engine."""
import re
import time
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import footprint
import hakbox
import parcel
import release
import rulebook
import store
import tilebook
import whole
from module_check import load_gff, packed, read_module
from rehearsal import Rehearsal

KINDS = (*parcel.PARTS, *parcel.CODE, "are", "git", "gic")
ELSEWHERE = ("Tileset", "Portrait", "Sound")  # fields that name a file of a hak or the game, never one that comes along
GAMES = {0: "PC", 1: "Hostile", 2: "Commoner", 3: "Merchant", 4: "Defender"}  # the factions of each module
LETTERS = "23456789abcdefghijklmnopqrstuvwxyz01"


class Brought(NamedTuple):
    files: dict  # {file: bytes} for the module
    areas: list  # file names of the areas among them
    compile: list  # scripts that the toolset has to compile
    said: list


# ---- where it comes from --------------------------------------------------------------------------------------------------
def source(what):
    """What somebody asks for: "Chapter1 > Old Mill, Bob", or the number of a piece in the store -> (name of the file it is in, {file: bytes} of that, [names])"""
    with store.opened() as db:
        known = {name.lower(): (n, name) for n, name in db.execute("select id, name from source")} if db else {}
        if number := re.fullmatch(r"\s*\[?(\d+)\]?\s*", what):
            row = db.execute("select source, file, at, name from piece where id = ?", (int(number[1]),)).fetchone() if db else None
            if not row:
                raise ValueError(f"The store has no piece {number[1]}: the numbers change when something is put in again. Nothing was brought.")
            n, names = row[0], [row[1] if not row[2] else row[3]]  # what stands in an area: its blueprint
            name = next(title for one, title in known.values() if one == n)
        else:
            where, _, rest = (part.strip() for part in what.partition(">"))
            if where.lower() not in known or not rest:
                raise ValueError(f"Say what from where: \"Chapter1 > Old Mill\", or a number that look gave. In the store: {', '.join(title for _, title in known.values()) or 'nothing yet'}."
                                 " store(\"add\", \"Chapter1\") puts a module in. Nothing was brought.")
            (n, name), names = known[where.lower()], [rest]
        path, note = store.place_of(db, n)
        if not path:
            raise ValueError(f"{note} Nothing was brought.")
    held = store.Holder(path)
    try:
        if held.single:
            raise ValueError(f"{path.name} holds no areas, people, things or scripts. Nothing was brought.")
        files = {one.lower(): held[one] for one in held.names if one.lower().rpartition(".")[2] in (*KINDS, "ifo", "fac", "jrl")}
    finally:
        held.close()
    if names[0] not in files and " ".join(names[0].lower().split()) not in parcel.titles(files):  # a name may hold a comma itself
        names = [one.strip() for one in re.split(r"[,;]", names[0]) if one.strip()]
    return name, files, names


def haks_of(files):
    if "module.ifo" not in files:
        return []
    info = load_gff(files["module.ifo"])[0]
    return [str(one["Mod_Hak"]).lower() for one in info.get("Mod_HakList", [])] or [one.lower() for one in str(info.get("Mod_Hak", "")).split(";") if one]


# ---- names -------------------------------------------------------------------------------------------------------------------
def alike(mine, theirs, name):
    """Whether a file of the module is the same as one that would come: the toolset fills in fields that were missing, and a comment is no difference"""
    if mine == theirs or name.endswith(".gic"):
        return True
    if name.endswith(".ncs"):
        return False
    if name.endswith(".nss"):
        return footprint.bare(mine).split() == footprint.bare(theirs).split()
    try:
        wanted, there = (packed(gff.Struct(fields.struct_id, **{key: value for key, value in fields.items() if key not in footprint.FIELDS}), kind) for fields, kind in map(load_gff, (theirs, mine)))
        return not [one for one in whole.differences(wanted, there, 10**6) if not one.endswith(": not wanted")]
    except Exception:  # a broken one is not the same
        return False


def free(stem, taken, fits=lambda new: False):
    """Another name, just as long: so it also fits into a compiled script. fits(new): whether one that is taken holds the very same"""
    for tail in (*LETTERS, *(a + b for a in "_" + LETTERS for b in LETTERS)):
        if len(tail) <= len(stem) - (len(stem) > 1) and ((new := stem[:-len(tail)] + tail) not in taken or fits(new)):
            return new
    raise ValueError(f"No free name was found for {stem}. Nothing was brought.")


def calls_in(code):
    """{place of a text in a script: what the call that it stands in does with it}, such as "script" or "tag". code: without its comments"""
    out, consts = {}, {}
    for hit in re.finditer(r'#include\s+(")', code):
        out[hit.start(1)] = "script"
    for hit in store.CALLED.finditer(code):
        number, _, kind = store.CALLS[hit[1]]
        said = store.argument(code, hit.end(), number)
        if not said:
            continue
        if said[0] == '"':
            out[code.index(said, hit.end())] = kind
        elif re.fullmatch(r"\w+", said):
            consts.setdefault(said, set()).add(kind)
    return out, consts


def renamed_script(code, new, consts):
    """The text of a script with the new names -> (text, {old name: whether a call uses it as a file}, [(line, name) that may mean the file as well]). consts: {name of a text: {how calls use it}}"""
    plain, spots, sure, unsure = store.bare(code), [], {}, []
    places = calls_in(plain)[0]
    given = {hit.start(3) - 1: hit[2] for hit in store.TEXT.finditer(plain)}
    for hit in re.finditer(r'"([^"\n]*)"', plain):
        name = hit[1].lower()
        if name not in new:
            continue
        kinds = {places[hit.start()]} if hit.start() in places else consts.get(given.get(hit.start()), set())
        files = {kind in ("script", "blueprint", "conversation") for kind in kinds}
        if True in files:
            spots.append((hit.start(1), name))
        sure.setdefault(name, set()).update(files or {False})
        if not kinds or len(files) > 1:
            unsure.append((code.count("\n", 0, hit.start()) + 1, hit[1]))
    for at, name in reversed(spots):
        code = code[:at] + new[name] + code[at + len(name):]
    return code, sure, unsure


class Names:
    """Gives other names to some files, in all that comes along"""
    def __init__(self, files):
        self.files, self.speaks, self.told = files, parcel.Named(files), []
        self.codes = {name: data.decode("latin1") for name, data in files.items() if name.endswith(".nss")}  # latin1 keeps every byte
        self.consts = {}
        for code in self.codes.values():
            for name, kinds in calls_in(store.bare(code))[1].items():
                self.consts.setdefault(name, set()).update(kinds)

    def parts(self, stem, seen=None):
        """A script, and all files that it includes"""
        seen = set() if seen is None else seen
        if f"{stem}.nss" in self.codes and stem not in seen:
            seen.add(stem)
            for one in re.findall(r'#include\s+"([^"]+)"', store.bare(self.codes[f"{stem}.nss"])):
                self.parts(one.lower(), seen)
        return seen

    def all(self, new):
        """-> {file: bytes} with these names: {old: new}. A script whose compiled form can't be changed comes without it"""
        self.told = []
        if not new:
            return dict(self.files)
        out, scripts, uses = {}, {}, {}
        for name, code in self.codes.items():
            scripts[name], uses[name[:-4]], unsure = renamed_script(code, new, self.consts)
            self.told += [f"{new.get(name[:-4], name[:-4])}, line {line}: \"{one}\"" for line, one in unsure]
        for name, data in self.files.items():
            stem, _, kind = name.rpartition(".")
            if kind == "nss":
                data = scripts[name].encode("latin1")
            elif kind == "ncs":
                data = self.compiled(stem, data, new, uses)
            elif kind != "gic":
                fields, magic = load_gff(data)
                if renamed(fields, new):
                    data = packed(fields, magic)
            if data is not None:
                out[f"{new.get(stem, stem)}.{kind}"] = data
        return out

    def compiled(self, stem, data, new, uses):
        """A compiled script with the new names, None if it has to be compiled anew"""
        there = {text: spots for text, spots in parcel.strings_in(data).items() if text.lower() in new}
        if not there:
            return data
        if f"{stem}.nss" not in self.codes:
            raise ValueError(f"The script {stem} is there only compiled, and it names {', '.join(there)}, which this module has already, with other content. It can't be changed to another name. Nothing was brought.")
        for text, spots in there.items():
            how = set().union(*(uses.get(one, {}).get(text.lower(), set()) for one in self.parts(stem)))
            if how == {False}:
                continue  # it means a tag or the like
            if how != {True}:
                return None
            for at in spots:
                data = data[:at] + new[text.lower()].encode("latin1") + data[at + len(text):]
        return data


def renamed(value, new):
    """Puts the new names into the fields of a file -> whether there were any"""
    hit = False
    for key, one in value.items() if isinstance(value, dict) else enumerate(value):
        if isinstance(one, (dict, list)):
            hit = renamed(one, new) or hit
        elif isinstance(one, gff.ResRef) and key not in ELSEWHERE and str(one).lower() in new:
            value[key], hit = gff.ResRef(new[str(one).lower()]), True
    return hit


def settled(some, there, module):
    """Finds names for all of it that don't take the place of anything else -> ({file: bytes}, {old name: new one}, [files that are there already just so], [what to look at])"""
    names = Names(some)
    stems, taken = {name.rpartition(".")[0] for name in some}, {name.rpartition(".")[0] for name in (*there, *some, *tilebook.base())}
    before = {one[1]: name.rpartition(".")[0] for name, data in there.items() if (one := footprint.origin(data)) and one[0] == footprint.said(module)}  # what came from there an earlier time keeps its name
    new = {old: now for old, now in before.items() if old in stems and now != old and len(now) == len(old)}
    known = {*new}
    while True:
        out = names.all(new)
        back = {one: old for old, one in new.items()}
        clash = {back.get(stem, stem) for name, data in out.items() for stem in [name.rpartition(".")[0]] if name in there and not alike(there[name], data, name)
                 and not (name.endswith(".ncs") and f"{stem}.nss" in out and f"{stem}.nss" in there)}  # its text says whether it is the same
        clash |= {name[:-4] for name in some if name[-4:] == ".ncs" and (now := f"{new.get(name[:-4], name[:-4])}.ncs") not in out and now in there and not alike(there.get(f"{now[:-4]}.nss", b""), out[f"{now[:-4]}.nss"], ".nss")}
        if not clash:
            return {name: data for name, data in out.items() if name not in there}, new, [name for name in out if name in there], names.told
        for stem in sorted(clash - known or clash):  # those that others speak of first: with the right names in them, what came earlier may be the same after all

            def fits(now, stem=stem):
                return stem not in known and any(name.rpartition(".")[0] == now for name in there) and all(
                    name in there and alike(there[name], data, name) for name, data in names.all({**new, stem: now}).items() if name.rpartition(".")[0] == now)
            new[stem] = free(stem, taken, fits)
            known.discard(stem)
            taken.add(new[stem])


# ---- what belongs to its module -----------------------------------------------------------------------------------------------
def each(value):
    """All structs of a file"""
    if isinstance(value, dict):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        if isinstance(one, (dict, list)):
            yield from each(one)


def factions(files):
    return [(str(one["FactionName"]), int(one.get("FactionParentID", 0xFFFFFFFF))) for one in load_gff(files["repute.fac"])[0]["FactionList"]] if "repute.fac" in files else [(name, 0xFFFFFFFF) for name in GAMES.values()]


def sides(theirs, mine):
    """What a faction of the other module is in this one -> how(number) -> (number, name there, name here, whether it is the same)"""
    theirs, mine = factions(theirs), [name.lower() for name, _ in factions(mine)]

    def how(number):
        name = theirs[number][0] if number < len(theirs) else ""
        if name.lower() in mine:
            return mine.index(name.lower()), name, name, True
        seen, up = set(), number
        while up >= len(GAMES) and up < len(theirs) and up not in seen:  # one of their own was made from one that every module has
            seen.add(up)
            up = theirs[up][1]
        up = up if up in GAMES else 2
        return up, name or f"number {number}", GAMES[up], False
    return how


def fitted(files, theirs, mine):
    """Gives people and things a faction that this module has, and takes doors that lead to what stays behind off -> ({file: bytes}, [what to say])"""
    how, out, others, cut, there = sides(theirs, mine), dict(files), {}, [], set()
    read = {name: load_gff(data) for name, data in files.items() if name[-4:] in (".utc", ".utp", ".utd", ".ute", ".utt", ".git")}
    for name, (fields, _) in read.items():
        there |= {str(one["Tag"]).lower() for one in each(fields) if one.get("Tag")} if name.endswith(".git") else set()
    doubled = {str(one["Tag"]).lower() for name, data in mine.items() if name.endswith(".git") for one in each(load_gff(data)[0]) if one.get("Tag")}
    twice = set()
    for name, (fields, kind) in read.items():
        changed = False
        for one in each(fields):
            for key in ("FactionID", "Faction"):
                if isinstance(one.get(key), int):
                    number, was, now, same = how(int(one[key]))
                    if not same:
                        others[was] = now
                    if number != one[key]:
                        one[key], changed = type(one[key])(number), True
            if name.endswith(".git") and str(one.get("LinkedTo") or ""):
                if str(one["LinkedTo"]).lower() not in there:
                    cut.append(f"{one.get('Tag') or 'a door'} in {called(files, name[:-4])} (it led to {one['LinkedTo']})")
                    one["LinkedTo"], changed = type(one["LinkedTo"])(""), True
                    if "LinkedToFlags" in one:
                        one["LinkedToFlags"] = type(one["LinkedToFlags"])(0)
                elif str(one["LinkedTo"]).lower() in doubled:
                    twice.add(str(one["LinkedTo"]))
        if changed:
            out[name] = packed(fields, kind)
    said = [f"Factions that this module doesn't have: {', '.join(f'{was} became {now}' for was, now in others.items())}."] if others else []
    if cut:
        said.append(f"These lead nowhere now, for what lies behind them stayed there: {some_of(cut)}. link_areas gives them another end, or bring that area in the same call.")
    if twice:
        said.append(f"LOOK: doors lead to the tags {some_of(sorted(twice))}, and this module has such tags already. Give one of each pair another tag, or they may lead to the wrong place.")
    return out, said


def with_name(data):
    """An area whose name is only a number of the game's own texts, as in the game's modules, gets it as a text: by that it is found in the toolset and by the tools"""
    fields, kind = load_gff(data)
    if getattr(fields.get("Name"), "entries", None) or not (name := store.spoken(fields.get("Name"))):
        return data
    fields["Name"] = whole.words(name)
    return packed(fields, kind)


def called(files, area):
    """An area as people see it: its file may get another name"""
    return store.spoken(load_gff(files[f"{area}.are"])[0].get("Name")) or area if f"{area}.are" in files else area


def some_of(rows, most=6):
    rows = list(dict.fromkeys(rows))
    return "; ".join(rows[:most]) + (f"; and {len(rows) - most} more" if len(rows) > most else "")


def left_behind(some, files):
    """What it speaks of and can't come along: things in other areas, entries of the journal, texts of a .tlk -> [what to say]"""
    speaks, tags, quests, elsewhere = parcel.Named(files), {}, set(), {}
    for name, data in some.items():
        if name.endswith(".nss"):
            for _, _, kind, one, _ in speaks.ties(name):
                if kind == "tag":
                    tags.setdefault(one.lower(), (name[:-4], one))
                elif kind == "quest":
                    quests.add(one)
        elif name.endswith(".dlg"):
            quests |= {str(one["Quest"]) for one in each(load_gff(data)[0]) if one.get("Quest")}
    if tags:
        here = set()
        for name, data in files.items():
            if name.endswith(".git"):
                found = {str(one["Tag"]).lower() for one in each(load_gff(data)[0]) if one.get("Tag")} & tags.keys()
                here |= found if name in some else set()
                elsewhere |= {one: called(files, name[:-4]) for one in found if name not in some}
        elsewhere = {one: area for one, area in elsewhere.items() if one not in here}
    said = [f"LOOK, scripts look for things that stayed there: {some_of([f'{tags[one][0]} for {tags[one][1]} in {area}' for one, area in elsewhere.items()])}."] if elsewhere else []
    if quests:
        titles = {str(one.get("Tag")): store.spoken(one.get("Name")) for one in load_gff(files["module.jrl"])[0].get("Categories", [])} if "module.jrl" in files else {}
        said.append(f"The journal doesn't come along. It speaks of the entries {some_of([one + (f' ({titles[one]})' if titles.get(one) else '') for one in sorted(quests)])}: make them in the Journal Editor.")
    texts = sum(len(release.own_texts(data)) for name, data in some.items() if name.rpartition(".")[2] in (*parcel.PARTS, "are", "git"))
    return said + ([f"LOOK: {texts} names or descriptions are numbers of a text file (.tlk) of that module. Without it they are empty: write them anew."] if texts else [])


def in_haks(some, theirs, haks):
    """Whether this module's haks have what it needs -> [what to say]. Without its ground an area can't come"""
    grounds = {str(load_gff(data)[0].get("Tileset", "")).lower() for name, data in some.items() if name.endswith(".are")}
    lacks = [one for one in haks_of(theirs) if one not in [hak.lower() for hak in haks]]
    have, all_ = rulebook.Shelf(haks), rulebook.Shelf(haks_of(theirs))
    there = lambda hak: hak + ("" if hakbox.hak_path(hak).is_file() else " (not installed)")
    for ground in grounds:
        if have.get(f"{ground}.set") is None:
            holds = all_.holders(f"{ground}.set") or lacks
            raise ValueError(f"The area stands on the tileset {ground}, which this module doesn't have. " + (f"It comes with {', '.join(map(there, holds))}: ask the user, then add_haks([...], on_top=True). " if holds else "") + "Nothing was brought.")
    other = {}
    for (table, row), where in release.references(some).items():
        if isinstance(row, int):
            mine, needed = cells(have, table, row), cells(all_, table, row)
            if not mine or needed and any(mine[column] != cell for column, cell in needed.items() if column in mine):
                other.setdefault(table, []).append((row, where))
        elif table == "wav" and all_.holders(f"{row}.wav") and have.get(f"{row}.wav") is None:
            other.setdefault("sounds", []).append((row, where))
    if not other:
        return []
    what = some_of([f"{'row' if table != 'sounds' else 'file'}{'s' * (len(rows) > 1)} {', '.join(str(row) for row, _ in rows[:5])}{' ...' if len(rows) > 5 else ''} of {table} (for {sorted(rows[0][1])[0]})" for table, rows in other.items()])
    return [f"LOOK, some of it is otherwise or missing in this module's haks and may look wrong: {what}." + (f" Its own module has these haks, too: {', '.join(map(there, lacks))}. Only if the user wants them: add_haks." if lacks else "")]


def cells(shelf, table, number):
    """What a row of a table says, {column: text}, or None if nothing stands there"""
    there = shelf.table(table)
    row = dict(zip(map(str.lower, there.columns), there.rows[number])) if there is not None and number < len(there.rows) else {}
    return row if any(cell for name, cell in row.items() if name != "label") else None


# ---- all of it ------------------------------------------------------------------------------------------------------------------
def bring(what, mine, haks=()):
    """what: see source, mine: {file: bytes} of the open module, haks: its haks -> Brought. Raises ValueError if it can't be, and then nothing is changed"""
    return fit(*source(what), mine, haks)


def unpacked(path, mine, haks=()):
    """All that an .erf holds, the same way"""
    held = {name.lower(): data for name, data in read_module(path).items()}
    names = [name for name in held if name not in parcel.BOUND and name.rpartition(".")[2] in KINDS]
    if not names:
        raise ValueError(f"{path.name} holds no areas, people, things or scripts. Nothing was brought.")
    return fit(path.stem, held, names, mine, haks)


def fit(name, theirs, names, mine, haks=()):
    """What is named of the files of another module, as it fits into this one"""
    mine, open_ = {one.lower(): data for one, data in mine.items()}, []
    some = parcel.chosen(names, theirs, open_)
    hints = in_haks(some, theirs, haks)
    stayed = left_behind(some, theirs)
    some = {one: with_name(data) if one.endswith(".are") else data for one, data in some.items()}
    ready, said = fitted(some, theirs, mine)
    new, others, same, unsure = settled(ready, mine, name)
    if not new:
        raise ValueError(f"All of it is in this module already, just as in {name}: {parcel.told(some)}. Nothing was brought.")
    back = {one: old for old, one in others.items()}
    first = [" ".join(one.lower().split()).removesuffix(".are") for one in names]  # the area that was named first is the one to look at
    rank = {one: min((first.index(said) for said in (one[:-4], store.spoken(load_gff(data)[0].get("Name")).lower()) if said in first), default=len(first)) for one, data in ready.items() if one.endswith(".are")}
    new = {one: footprint.from_module(one, data, name, back.get(stem, stem)) for one, data in sorted(new.items(), key=lambda one: rank.get(f"{back.get(one[0].rpartition('.')[0], one[0].rpartition('.')[0])}.are", 0))
           for stem in [one.rpartition(".")[0]]}
    out = [f"From {name}, with all that hangs on it: {len(new)} files. {parcel.told(new)}."]
    if others:
        out.append(f"This module has others of the same name, so these are called: {some_of([f'{old} now {one}' for old, one in others.items()], 12)}.")
    if same:
        out.append(f"Used as they are, for they are the same here: {some_of(sorted({one.rpartition('.')[0] for one in same}), 12)}.")
    if unsure:
        out.append(f"LOOK, a script may mean something by its old name there: {some_of(unsure)}.")
    if note := parcel.unsure(open_).strip():
        out.append(note)
    out.append(f"Whoever made {name} is its author: before the module is given to others, the user asks them, if it is not their own.")
    compile_ = [one[:-4] for one in new if one.endswith(".nss") and not Rehearsal.comes_in(one, {**mine, **new})]
    return Brought(new, [one[:-4] for one in new if one.endswith(".are")], compile_, [*out, *said, *stayed, *hints])
