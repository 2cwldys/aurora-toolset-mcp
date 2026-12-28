"""Taking something over from another module, with all that belongs to it: whose it is, what comes along, what gets another name because its own is taken, and what stays behind.
Only plans it, as {file: bytes}: nothing here writes, and the other module is only read. The one way for all of that, see store.take and store.unpacked. Engine."""
import re
from collections import Counter
from typing import NamedTuple

from nwn import gff

import filenames
import footprint
import hakbox
import merging
import palette
import parcel
import release
import rulebook
import tilebook
import whole
from creatures import text as in_words
from filenames import code_of
from module_check import ENTRY_POINT, load_gff, packed

RIGHTS = re.compile(r"[^.!?\n]*\b(?:licen[sc]e\w*|copyright\w*|permission\w*|credits?|all rights|public domain|creative commons|free to use|do not (?:use|copy|edit)|may (?:not )?(?:be )?(?:use|copy|copied|edit)\w*)\b[^.!?\n]*[.!?]?", re.I)
FACTION, NOBODY = ("FactionID", "Faction"), 0xFFFFFFFF
GROUPS = {1: "the hostile ones", 2: "the commoners", 3: "the merchants", 4: "the defenders"}
HOSTILE = 10  # and less: this is how the game reads what a group thinks of somebody
TURNS = re.compile(r"\b(AdjustReputation|ChangeToStandardFaction|SetStandardFactionReputation|ChangeFaction)\s*\(")
MADE = re.compile(r"^[a-z]\w*\s+(\w+)\s*\([^;{}]*\)\s*\{", re.M)  # where a function of a script begins
FEW = 6
LETTERS = "23456789abcdefghijklmnopqrstuvwxyz01"


class Plan(NamedTuple):
    files: dict     # {name: bytes}, as they go into the module
    renamed: dict   # {the name of a file without its ending: the new one}
    there: list     # files that the module has already, just the same
    loose: list     # scripts that must be compiled again
    said: list      # what the user has to know
    areas: list = []  # file names of the areas among them, the one that was named first in front


def few(rows, most=FEW):
    rows = list(dict.fromkeys(rows))
    return ", ".join(rows[:most]) + (f" and {len(rows) - most} more" if len(rows) > most else "")


def things(fields):
    """Everything with a tag in an area or a blueprint"""
    for value in fields.values():
        for one in value if isinstance(value, list) else [value]:
            if isinstance(one, dict):
                yield from ([one] if "Tag" in one else [])
                yield from things(one)


# ---- names -------------------------------------------------------------------------------------------------------------------
def alike(mine, theirs, name):
    """Whether a file of the module is the same as one that would come: the toolset fills in fields that were missing, and a comment is no difference"""
    if mine == theirs or name.endswith(".gic"):
        return True
    if name.endswith(".ncs"):
        return False
    if name.endswith(".nss"):
        return footprint.bare(mine).split() == footprint.bare(theirs).split()
    if name.endswith(".jui"):
        return merging.same(name, mine, theirs)
    try:
        wanted, there = (packed(gff.Struct(fields.struct_id, **{key: value for key, value in fields.items() if key not in footprint.FIELDS}), kind) for fields, kind in map(load_gff, (theirs, mine)))
        return not [one for one in whole.differences(wanted, there, 10**6) if not one.endswith(": not wanted")]
    except Exception:  # a broken one is not the same
        return False


def free(stem, taken, fits=lambda new: False, first=0):
    """Another name, just as long: so it also fits into a compiled script. fits(new): whether one that is taken holds the very same. first: with which tail to begin"""
    first %= len(LETTERS)
    for tail in (*LETTERS[first:], *LETTERS[:first], *(a + b for a in "_" + LETTERS for b in LETTERS)):
        if len(tail) <= len(stem) - (len(stem) > 1) and ((new := stem[:-len(tail)] + tail) not in taken or fits(new)):
            return new
    raise ValueError(f"No free name was found for {stem}. Nothing was taken.")


def calls_in(code):
    """{place of a text in a script: what the call that it stands in does with it}, such as "script" or "tag". code: without its comments"""
    out, consts = {}, {}
    for hit in re.finditer(r'#include\s+(")', code):
        out[hit.start(1)] = "include"
    for hit in filenames.CALLED.finditer(code):
        number, _, kind = filenames.CALLS[hit[1]]
        if not (spot := filenames.argument(code, hit.end(), number)) or not (said := code[slice(*spot)].strip()):
            continue
        if said[0] == '"':
            out[code.index(said, spot[0])] = kind
        elif re.fullmatch(r"\w+", said):
            consts.setdefault(said, set()).add(kind)
    return out, consts


def renamed_script(code, new, consts):
    """The text of a script with the new names -> (text, {old name: whether a call uses it as a file}, [(line, name) that may mean the file as well]). consts: {name of a text: {how calls use it}}"""
    plain, spots, sure, unsure = filenames.bare(code), [], {}, []
    places = calls_in(plain)[0]
    given = {hit.start(3) - 1: hit[2] for hit in filenames.TEXT.finditer(plain)}
    for hit in re.finditer(r'"([^"\n]*)"', plain):
        name = hit[1].lower()
        if name not in new:
            continue
        kinds = {places[hit.start()]} if hit.start() in places else consts.get(given.get(hit.start()), set())
        if kinds == {"include"}:  # that name is in no compiled script
            spots.append((hit.start(1), name))
            continue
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
            for name, kinds in calls_in(filenames.bare(code))[1].items():
                self.consts.setdefault(name, set()).update(kinds)

    def parts(self, stem, seen=None):
        """A script, and all files that it includes"""
        seen = set() if seen is None else seen
        if f"{stem}.nss" in self.codes and stem not in seen:
            seen.add(stem)
            for one in re.findall(r'#include\s+"([^"]+)"', filenames.bare(self.codes[f"{stem}.nss"])):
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
            elif kind == "jui":
                data = filenames.window_renamed(data, new)
            elif kind != "gic":
                fields, magic = load_gff(data)
                if filenames.renamed(fields, new):
                    data = packed(fields, magic)
            if data is not None:
                out[f"{new.get(stem, stem)}.{kind}"] = data
        return out

    def compiled(self, stem, data, new, uses):
        """A compiled script with the new names, None if it has to be compiled anew"""
        there = {text: spots for text, spots in parcel.strings_in(data).items() if text.lower() in new}
        if {name for name, how in uses.get(stem, {}).items() if True in how} - {text.lower() for text in there}:
            return None  # it was compiled from another text than this
        if not there:
            return data
        if f"{stem}.nss" not in self.codes:
            raise ValueError(f"The script {stem} is there only compiled, and it names {', '.join(there)}, which this module has already, with other content. It can't be changed to another name. Nothing was taken.")
        for text, spots in there.items():
            how = set().union(*(uses.get(one, {}).get(text.lower(), set()) for one in self.parts(stem)))
            if how == {False}:
                continue  # it means a tag or the like
            if how != {True}:
                return None
            for at in spots:
                data = data[:at] + new[text.lower()].encode("latin1") + data[at + len(text):]
        return data


def settled(some, there, module, again=()):
    """Finds names for all of it that don't take the place of anything else -> ({file: bytes}, {old name: new one}, [files that are there already just so], [what to look at]). again: file names without
    their ending that get another name in any case"""
    names = Names(some)
    stems, taken = {name.rpartition(".")[0] for name in some}, {name.rpartition(".")[0] for name in (*there, *some, *tilebook.base())}
    before = {one[1]: name.rpartition(".")[0] for name, data in there.items() if (one := footprint.origin(data)) and one[0] == footprint.said(module)}  # what came from there an earlier time keeps its name
    new = {old: now for old, now in before.items() if old in stems and now != old and len(now) == len(old) and old not in again}
    known = {*new}
    for stem in again:
        new[stem] = free(stem, taken)
        taken.add(new[stem])
    while True:
        out = names.all(new)
        back = {one: old for old, one in new.items()}
        clash = {back.get(stem, stem) for name, data in out.items() for stem in [name.rpartition(".")[0]] if name in there and not alike(there[name], data, name)
                 and not (name.endswith(".ncs") and f"{stem}.nss" in out and f"{stem}.nss" in there)}  # its text says whether it is the same
        clash |= {name[:-4] for name in some if name[-4:] == ".ncs" and (now := f"{new.get(name[:-4], name[:-4])}.ncs") not in out and now in there and not alike(there.get(f"{now[:-4]}.nss", b""), out[f"{now[:-4]}.nss"], ".nss")}
        if not clash:
            return {name: data for name, data in out.items() if name not in there}, new, sorted(name for name in out if name in there), names.told
        for stem in sorted(clash - known or clash):  # those that others speak of first: with the right names in them, what came earlier may be the same after all

            def fits(now, stem=stem):
                return stem not in known and any(name.rpartition(".")[0] == now for name in there) and all(
                    name in there and alike(there[name], data, name) for name, data in names.all({**new, stem: now}).items() if name.rpartition(".")[0] == now)
            new[stem] = free(stem, taken, fits)
            known.discard(stem)
            taken.add(new[stem])


# ---- what belongs to its module -----------------------------------------------------------------------------------------------
class Side(NamedTuple):
    """Somebody or something that changes its group"""
    was: str
    now: str
    person: bool
    placed: bool


def factions(files):
    """[(name, the number of the one that it comes from, what it thinks of the player: 0 to 100, or None)] of a module"""
    if "repute.fac" not in files:
        return []
    whole = load_gff(files["repute.fac"])[0]
    thinks = {int(one["FactionID2"]): int(one["FactionRep"]) for one in whole.get("RepList") or () if int(one.get("FactionID1", NOBODY)) == 0}
    return [(str(one.get("FactionName")), int(one.get("FactionParentID", NOBODY)), thinks.get(n)) for n, one in enumerate(whole.get("FactionList") or ())]


def standard(number, theirs):
    """Which of the game's own factions one of a module is here: 1 hostile, 2 commoner, 3 merchant, 4 defender. Who fights the player there does so here, whatever its group was made from, and who leaves him alone there never begins to"""
    thinks = theirs[number][2] if number < len(theirs) else None
    if thinks is not None and thinks <= HOSTILE:
        return 1
    calm = number > 4 and thinks is not None
    for _ in range(20):
        if number <= 4 or number >= len(theirs):
            break
        number = theirs[number][1]
    return number if 2 <= number <= 4 or number == 1 and not calm else 2


def turning(some, files, tags):
    """The scripts that set people against the player, or against each other -> (those that come along, those that stay behind and look for somebody who comes along)"""
    plain = {name: filenames.bare(code_of(data)) for name, data in files.items() if name.endswith(".nss")}
    does, begins = {}, {}
    for name, code in plain.items():
        starts = [*MADE.finditer(code)]
        does[name] = {m[1]: code[m.end():after] for m, after in zip(starts, [*(m.start() for m in starts[1:]), len(code)])}
        begins[name] = [m[2].lower() + ".nss" for m in filenames.INCLUDE.finditer(code)]
    def turner(name, function="main", seen=()):  # also through the functions of what it includes
        near, todo = {}, [name]
        for one in todo:
            near = does.get(one, {}) | near
            todo += [more for more in begins.get(one, ()) if more not in todo]
        body, seen = near.get(function, ""), {*seen, function}
        return bool(TURNS.search(body)) or any(turner(name, one, seen) for one in set(re.findall(r"\b(\w+)\s*\(", body)) & near.keys() - seen)
    known = filenames.constants(plain.values())
    begun = [name for name in plain if ENTRY_POINT.search(plain[name]) and turner(name)]
    return [name for name in begun if name in some], [name for name in begun if name not in some and any(what == "tag" and one.lower() in tags for _, _, what, one, _ in filenames.ties_of(code_of(files[name]), known))]


def joined(sides):
    """How many went into which group. Who stands in an area counts there, and not once more as a blueprint"""
    rows, placed = {}, {(one.was, one.now) for one in sides if one.placed}
    for one in sides:
        if one.placed or (one.was, one.now) not in placed:
            rows.setdefault((one.was, one.now), Counter())[one.person] += 1
    many = lambda n, one, more: [f"{n} {one if n == 1 else more}"] if n else []
    return [f"{' and '.join(many(n[True], 'person', 'people') + many(n[False], 'thing', 'things'))} of {was} {'join' if sum(n.values()) > 1 else 'joins'} {now}" for (was, now), n in rows.items()]


def adopted(files, theirs, mine, texts, said):
    """The files as they are right in our module: the texts of its .tlk in themselves, factions by their names, and no doors that lead to what stays behind -> ({file: bytes}, [(door, area, tag that it led to)])"""
    groups, ours, out, cut, tags, leads = factions(theirs), factions(mine), dict(files), [], set(), set()
    read = {name: load_gff(data) for name, data in files.items() if name.rpartition(".")[2] not in (*parcel.CODE, "gic")}
    for name, (fields, _) in read.items():
        tags |= {str(one["Tag"]).lower() for one in things(fields)} if name.endswith(".git") else set()
    for name, (fields, kind) in read.items():
        touched = False

        def change(key, value, placed=name.endswith(".git")):
            nonlocal touched
            new = value
            if isinstance(value, gff.CExoLocString) and 0x1000000 <= value.strref < NOBODY and not value.entries:
                text = texts(value.strref)
                said.append("" if text else "Some texts stand in its .tlk, which isn't here: they will be empty")
                new = in_words(text) if text else value
            elif key in FACTION and isinstance(value, int) and 1 < value < NOBODY:
                was = groups[value][0] if value < len(groups) else f"number {value}"
                same = next((n for n, (one, *_) in enumerate(ours) if n > 4 < value and one.lower() == was.lower()), None)
                if (to := standard(value, groups) if same is None else same) != value or value > 4:
                    new = type(value)(to)
                    calm = to == 2 and same is None and value > 4 and standard(value, [(one, up, None) for one, up, _ in groups]) == 1
                    said.append(Side(was, GROUPS[to] + ", for that group was made from the hostile ones and left the player alone there" * calm if same is None else f"{ours[same][0]}, which is here too", key == "FactionID", placed))
            touched |= new is not value
            return new
        filenames.changed(fields, change)
        if name.endswith(".are") and not getattr(fields.get("Name"), "entries", None) and (called := palette.spoken(fields.get("Name"))):
            fields["Name"], touched = whole.words(called), True  # as a text and no number of the game's: by that it is found in the toolset and by the tools
        for one in things(fields) if name.endswith(".git") else ():
            if to := str(one.get("LinkedTo") or ""):
                leads.add(to.lower())
                if to.lower() not in tags:
                    cut.append((str(one["Tag"]) or "a door", name[:-4], to))
                    one["LinkedTo"], touched = type(one["LinkedTo"])(""), True
                    if "LinkedToFlags" in one:
                        one["LinkedToFlags"] = type(one["LinkedToFlags"])(0)
        if touched:
            out[name] = packed(fields, kind)
    if leads & tags:
        doubled = {str(one["Tag"]) for name, data in mine.items() if name.endswith(".git") for one in things(load_gff(data)[0]) if str(one["Tag"]).lower() in leads & tags}
        said += [f"LOOK, doors lead to the tags {few(sorted(doubled))}, and this module has such tags already. Give one of each pair another tag, or they may lead to the wrong place"] if doubled else []
    return out, cut


def area_called(files, area):
    """An area as people see it"""
    return f"{area}.are" in files and parcel.title(files[f"{area}.are"]) or area


def left_behind(some, files, own, cut):
    """What it speaks of and doesn't bring: doors into other areas, things looked for by their tag, variables that others set, quests, names that a script only puts together. cut: see adopted"""
    said, areas, speaks = [], {}, parcel.Named(files)
    ties = {name: speaks.ties(name) for name in some if name.endswith(".nss")}
    fields = {name: load_gff(data)[0] for name, data in some.items() if name.rpartition(".")[2] not in (*parcel.CODE, "gic")}
    tags = {str(one["Tag"]).lower() for whole_ in fields.values() for one in things(whole_)}
    main = {name for name in ties if ENTRY_POINT.search(filenames.bare(code_of(some[name])))}  # what others include is full of things that this one never calls
    looked = {one.lower(): f"{one} ({name}, line {line})" for name in main for line, _, what, one, _ in ties[name] if what == "tag" and one.lower() not in tags and not one.endswith("...")}
    if cut or looked:
        for name, data in files.items():
            if name.endswith(".git") and name not in some:
                title = area_called(files, name[:-4])
                for one in things(load_gff(data)[0]):
                    areas.setdefault(str(one["Tag"]).lower(), title)
    if cut:
        rows = [f"{door} in {area_called(files, area)} led to {to}" + (f" in {areas[to.lower()]}" if to.lower() in areas else "") for door, area, to in cut]
        said.append(f"Open ends, for what lies behind these doors stays there: {few(rows)}. link_areas gives them another way, or take that area in the same call")
    if looked:
        said.append(f"Scripts look for things that don't come along: {few([f'{one}, in {areas[to]}' if to in areas else one for to, one in looked.items()])}")
    does = lambda how, rows: {one.lower(): one for _, did, what, one, _ in rows if what == "variable" and did in how}
    sets, reads = {}, {}
    for name, rows in ties.items():
        sets |= does(("sets", "writes", "begins with"), rows)
        reads |= {one: name for one in does(("reads",), rows)} if name in main else {}
    sets |= {str(one.get("Name")).lower(): 1 for whole_ in fields.values() for thing in (whole_, *things(whole_)) for one in thing.get("VarTable") or ()}
    if never := {one for one in reads if one not in sets and not one.startswith("nw_journal_entry")}:
        by = {}
        for name in files:
            if name.endswith(".nss") and name not in some:
                for one in does(("sets",), speaks.ties(name)).keys() & never:
                    by.setdefault(one, name)
        if by:
            said.append(f"Variables that scripts read here and others set, which stay behind: {few([f'{one} ({name})' for one, name in by.items()])}")
    quests = {one for name in main for _, _, what, one, _ in ties[name] if what == "quest"} | {str(one["Quest"]) for name, whole_ in fields.items() if name.endswith(".dlg") for one in each(whole_) if one.get("Quest")}
    if quests:
        titles = {str(one.get("Tag")): palette.spoken(one.get("Name")) for one in load_gff(files["module.jrl"])[0].get("Categories", [])} if "module.jrl" in files else {}
        said.append(f"Quests that must be written into the journal of this module: {few([one + (f' ({titles[one]})' if titles.get(one) else '') for one in sorted(quests)])}")
    if any(key in FACTION for whole_ in fields.values() for one in (whole_, *things(whole_)) for key in one):
        come, stay = turning(some, files, tags)
        if come:
            said.append(f"Scripts that change who fights whom, and come along: {few(come)}")
        if stay:
            said.append(f"Scripts that change who fights whom, speak of somebody here and stay behind: {few(stay)}")
    if built := [f"{one} ({name}, line {line})" for name, rows in ties.items() for line, _, what, one, _ in rows if what in ("script", "blueprint", "conversation") and one.endswith("...")]:
        said.append(f"Names that a script only puts together, so look whether they are there: {few(built)}")
    if hidden := [name for name in some if name.endswith(".ncs") and f"{name[:-4]}.nss" not in some]:
        said.append(f"Scripts without their text, so nobody can see all that they need: {few(hidden)}")
    return said


def each(value):
    """All structs of a file"""
    if isinstance(value, dict):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        if isinstance(one, (dict, list)):
            yield from each(one)


def in_haks(some, theirs, haks):
    """Whether this module's haks have what it needs. theirs: the haks of the other module -> [what to say]. Without its ground an area can't come"""
    grounds = {str(load_gff(data)[0].get("Tileset", "")).lower() for name, data in some.items() if name.endswith(".are")}
    lacks = [one for one in theirs if one.lower() not in [hak.lower() for hak in haks]]
    have, all_ = rulebook.Shelf(haks), rulebook.Shelf(theirs)
    there = lambda hak: hak + ("" if hakbox.hak_path(hak).is_file() else " (not installed)")
    for ground in grounds:
        if have.get(f"{ground}.set") is None:
            holds = all_.holders(f"{ground}.set") or lacks
            raise ValueError(f"The area stands on the tileset {ground}, which this module doesn't have. " + (f"It comes with {', '.join(map(there, holds))}: ask the user, then add_haks([...], on_top=True). " if holds else "") + "Nothing was taken.")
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
    what = few([f"{'row' if table != 'sounds' else 'file'}{'s' * (len(rows) > 1)} {', '.join(str(row) for row, _ in rows[:5])}{' ...' if len(rows) > 5 else ''} of {table} (for {sorted(rows[0][1])[0]})" for table, rows in other.items()])
    return [f"LOOK, some of it is otherwise or missing in this module's haks and may look wrong: {what}." + (f" That module has these haks, too: {', '.join(map(there, lacks))}. add_haks helps, if the user wants it and their maker allows it." if lacks else "")]


def cells(shelf, table, number):
    """What a row of a table says, {column: text}, or None if nothing stands there"""
    there = shelf.table(table)
    row = dict(zip(map(str.lower, there.columns), there.rows[number])) if there is not None and number < len(there.rows) else {}
    return row if any(cell for name, cell in row.items() if name != "label") else None


# ---- all of it ------------------------------------------------------------------------------------------------------------------
def planned(names, files, own, module="another module", texts=lambda n: "", game=lambda name: None, again=False, own_work=False):
    """names: of areas, people, things or scripts in files, all files of the other module. own: those of ours. module: the name of the other one, for the note that each file keeps. texts(number) -> a text
    of its .tlk. game(name) -> what the game itself has under that name: another version of it would count for everybody in this module, so it gets a name of its own. again: what is named comes once
    more, as a second one, though it is there. own_work: whether the other module is the user's own -> Plan"""
    own, called = {name.lower(): data for name, data in own.items()}, parcel.titles(files)
    came = {one: name for name, data in own.items() if (one := footprint.origin(data))}
    had, wanted, main = [], [], {}  # main: {what is named: its files without their ending}
    for name in names:
        hits = {one.rpartition(".")[0]: one for one in sorted(called.get(" ".join(str(name).lower().split()), ()), key=lambda one: one.endswith(".are"))}
        main[name] = [*hits]
        now = {stem: came[key] for stem, one in hits.items() if (key := footprint.origin(files[one]) or (footprint.said(module), stem)) in came}
        if hits and not again and now.keys() == hits.keys():
            one = next(iter(now.values()))
            had.append(f"{one[-4:] != '.nss' and parcel.title(own[one]) or name} is there already, as {', '.join(one.rpartition('.')[0] for one in now.values())}")
        else:
            wanted.append(name)
    once_more = f"{few(had)}. Once more, as a second one? Ask the user, then the same call with keep=true" if had else ""
    if had and not wanted:
        return Plan({}, {}, [], [], [once_more])

    said = [once_more] if had else []
    some = parcel.chosen(wanted, files)
    stayed = lambda: left_behind(some, files, own, cut)
    ready, cut = adopted(some, files, own, texts, said)
    ready |= {name: data for name, data in some.items() if name in own and alike(own[name], data, name)}  # as when a part of this very module comes back
    games = {name: data for name in some if name not in own and (data := game(name)) is not None}
    new, renamed, there, unsure = settled(ready, games | own, module, [stem for name in wanted for stem in main[name]] if again else ())
    back = {one: old for old, one in renamed.items()}
    if changed := sorted({name.rpartition(".")[0] for name in games} & renamed.keys()):
        said.append(f"The other module has its own version of {few(changed)}, which the game has, too. Here it is called {few([renamed[one] for one in changed])}, and only what comes along uses it: "
                    "under the game's name everybody in this module would get it")
    if unsure:
        said.append(f"Old names that are still in a script, for nobody can tell whether they mean what has another name now, so look: {few(unsure)}")
    if sides := [one for one in said if isinstance(one, Side)]:
        said = [*(one for one in said if isinstance(one, str)), f"Factions: {'; '.join(joined(sides))}. Whether they fight may change, so look at it"]
    if not new:
        return Plan({}, {}, there, [], ["Once more, as a second one? Ask the user, then the same call with keep=true"])
    rank = {f"{stem}.are": n for n, stem in reversed([*enumerate(stem for name in wanted for stem in main[name])])}  # the area that was named first is the one to look at
    old_name = lambda name: f"{back.get(stem := name.rpartition('.')[0], stem)}.{name.rpartition('.')[2]}"
    new = {name: footprint.from_module(name, new[name], module, old_name(name).rpartition(".")[0], own_work) for name in sorted(new, key=lambda name: (rank.get(old_name(name), len(rank)), name))}
    loose = [name[:-4] for name in new if name.endswith(".nss") and f"{name[:-4]}.ncs" not in new and ENTRY_POINT.search(filenames.bare(code_of(new[name])))]
    return Plan(new, {old: now for old, now in renamed.items() if any(name.rpartition(".")[0] == now for name in new)}, there, loose, [*filter(None, dict.fromkeys(said)), *stayed()], [name[:-4] for name in new if name.endswith(".are")])


def whose(name, about, story, made_by_game):
    """What a file says of itself: who made it, and whether others may use it"""
    if made_by_game:
        return f"{name} belongs to the game: it was made by its makers, not by a player."
    text = " ".join(dict.fromkeys(filter(None, (" ".join(about.split()), " ".join(story.split())))))
    rights = " ".join(m[0].strip() for m in RIGHTS.finditer(text))[:400]
    return (f"{name} says of itself: {text[:400]}{' ...' if len(text) > 400 else ''}" if text else f"{name} says nothing of itself, also not who made it.") + (f" About its use: {rights}" if rights else " It doesn't say whether others may use parts of it.")


def report(plan):
    """What would come, in a few lines"""
    if not plan.files:
        return "\n".join(["Nothing: this module has all of it already."] * bool(plan.there) + [f"{one}." for one in plan.said])
    out = [f"{len(plan.files)} files: {parcel.told(plan.files)}."]
    if plan.renamed:
        out.append(f"Other names, for these are taken here by something else, and all that speaks of them follows: {few([f'{old} -> {new}' for old, new in plan.renamed.items()], 10)}.")
    if plan.there:
        out.append(f"Here already, just the same: {few(plan.there)}.")
    if plan.loose:
        out.append(f"Compiled anew after that: {few(plan.loose)}.")
    return "\n".join([*out, *(f"{one}." for one in plan.said)])
