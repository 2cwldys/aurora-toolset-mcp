"""Taking something over from another module, with all that belongs to it: whose it is, what comes along, what gets another name because its own is taken, and what stays behind.
Only plans it: nothing here writes. Engine."""
import re
from collections import Counter
from typing import NamedTuple

from nwn import gff

import filenames
import footprint
import palette
import parcel
from creatures import text as in_words
from filenames import code_of
from module_check import ENTRY_POINT, load_gff, packed
from parcel import CODE, PARTS

RIGHTS = re.compile(r"[^.!?\n]*\b(?:licen[sc]e\w*|copyright\w*|permission\w*|credits?|all rights|public domain|creative commons|free to use|do not (?:use|copy|edit)|may (?:not )?(?:be )?(?:use|copy|copied|edit)\w*)\b[^.!?\n]*[.!?]?", re.I)
FACTION, NOBODY = ("FactionID", "Faction"), 0xFFFFFFFF
GROUPS = {1: "the hostile ones", 2: "the commoners", 3: "the merchants", 4: "the defenders"}
HOSTILE = 10  # and less: this is how the game reads what a group thinks of somebody
TURNS = re.compile(r"\b(AdjustReputation|ChangeToStandardFaction|SetStandardFactionReputation|ChangeFaction)\s*\(")
MADE = re.compile(r"^[a-z]\w*\s+(\w+)\s*\([^;{}]*\)\s*\{", re.M)  # where a function of a script begins
FEW = 6


class Plan(NamedTuple):
    files: dict     # {name: bytes}, as they go into the module
    renamed: dict   # {the name of a file without its ending: the new one}
    there: list     # files that the module has already, just the same
    loose: list     # scripts that must be compiled again
    said: list      # what the user has to know


def few(rows, most=FEW):
    rows = list(dict.fromkeys(rows))
    return ", ".join(rows[:most]) + (f" and {len(rows) - most} more" if len(rows) > most else "")


def free(stem, taken):
    return next(new for n in range(2, 99999) if (new := f"{stem[:15 - len(str(n))]}_{n}") not in taken)


def things(fields):
    """Everything with a tag in an area or a blueprint"""
    for value in fields.values():
        for one in value if isinstance(value, list) else [value]:
            if isinstance(one, dict):
                yield from ([one] if "Tag" in one else [])
                yield from things(one)


def planned(names, files, own, said_by_tlk=lambda n: "", game=lambda name: None):
    """names: of areas, people, things or scripts in files, all files of the other module. own: those of ours. said_by_tlk(number) -> a text of the other module's .tlk.
    game(name) -> what the game itself has under that name: another version of it would count for everybody in this module, so it gets a name of its own"""
    some = parcel.chosen(names, files)
    games = {name: data for name in some if name not in own and (data := game(name)) is not None}
    own = games | own
    kind = lambda name: name.rpartition(".")[2]
    stem = lambda name: name.rpartition(".")[0]
    known = filenames.constants(code_of(data) for name, data in files.items() if name.endswith(".nss"))
    fields, ties, all_said = {}, {}, []
    for name, data in some.items():
        if kind(name) == "nss":
            ties[name] = filenames.ties_of(code_of(data), known)
        elif kind(name) != "ncs":
            fields[name], ties[name] = load_gff(data), []

            def speaks(key, value, name=name):
                if isinstance(value, gff.ResRef) and str(value) and (role := filenames.role(key)):
                    ties[name].append((0, key, role, str(value), ""))
                return value
            filenames.changed(fields[name][0], speaks)
    speaks_of = {name: {one.lower() for _, _, what, one, _ in rows if what in ("script", "blueprint", "conversation")} for name, rows in ties.items()}

    # what is there under the same name, but isn't the same
    def differs(name):
        return name in own and not (kind(name) == "ncs" and f"{stem(name)}.nss" in some) and not footprint.same(own[name], some[name])
    taken = {stem(name) for name in some if differs(name)}
    while more := {stem(name) for name in some if name in own and stem(name) not in taken and speaks_of.get(name, set()) & taken}:
        taken |= more  # the same file, but it speaks of one that is another here
    there = sorted(name for name in some if name in own and stem(name) not in taken)
    used, renamed = {stem(name) for name in (*own, *files)}, {}
    for one in sorted(taken):
        renamed[one] = free(one, used)
        used.add(renamed[one])

    if changed := [one for one in renamed if any(stem(name) == one for name in games)]:
        all_said.append(f"The other module has its own version of {few(changed)}, which the game has, too. Here it is called {few([renamed[one] for one in changed])}, and only what comes along uses it: "
                        "under the game's name everybody in this module would get it")

    # the files with their new names
    stale, out, theirs, ours = set(), {}, factions(files), factions(own)
    for name, data in some.items():
        if name in there:
            continue
        new = f"{renamed.get(stem(name), stem(name))}.{kind(name)}"
        if kind(name) == "nss" and speaks_of[name] & renamed.keys():
            data = filenames.rewritten(code_of(data), known, renamed).replace("\n", "\r\n").encode("cp1252", "replace")
            stale.add(stem(name))
        elif name in fields:
            whole, what = fields[name]
            data = adopted(whole, what, data, renamed, theirs, ours, said_by_tlk, all_said)
        out[new] = data
    includes = {stem(name): {one.lower() for _, how, _, one, _ in ties[name] if how == "includes"} for name in ties if name.endswith(".nss")}
    while more := {one for one, others in includes.items() if one not in stale and others & stale}:
        stale |= more
    new_stale = {renamed.get(one, one) for one in stale}
    out = {name: data for name, data in out.items() if not (kind(name) == "ncs" and stem(name) in new_stale)}
    loose = sorted(stem(name) for name, data in out.items() if name.endswith(".nss") and f"{stem(name)}.ncs" not in out and ENTRY_POINT.search(filenames.bare(code_of(data))))
    still = [f"{one} in {name}" for name, data in out.items() if name.endswith(".nss") for one in dict.fromkeys(re.findall(r'"([^"\n]+)"', filenames.bare(code_of(data)))) if one.lower() in renamed]
    if still:
        all_said.append(f"Old names that are still in a script, for nobody can tell whether they mean what has another name now, so look: {few(still)}")
    lost = [one for one in all_said if isinstance(one, Side)]
    if lost:
        all_said = [*(one for one in all_said if isinstance(one, str)), f"Factions: {'; '.join(joined(lost))}. Whether they fight may change, so look at it"]
    return Plan(dict(sorted(out.items())), renamed, there, loose, [*dict.fromkeys(all_said), *left_behind(some, files, own, ties, fields)])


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


def adopted(whole, what, data, renamed, theirs, ours, said_by_tlk, said):
    """The fields of one file as they are right in our module: the new names, the texts of its .tlk in themselves, and factions by their names"""
    touched = [False]
    follow = filenames.named(renamed)

    def change(key, value):
        new = follow(key, value)
        if isinstance(value, gff.CExoLocString) and 0x1000000 <= value.strref < 0xFFFFFFFF and not value.entries:
            text = said_by_tlk(value.strref)
            said.append("" if text else "Some texts stand in its .tlk, which isn't here: they will be empty")
            new = in_words(text) if text else value
        elif key in FACTION and isinstance(value, int) and 1 < value < NOBODY:
            name = theirs[value][0] if value < len(theirs) else str(value)
            same = next((n for n, (one, *_) in enumerate(ours) if n > 4 < value and one.lower() == name.lower()), None)
            if (to := standard(value, theirs) if same is None else same) != value or value > 4:
                new = type(value)(to)
                calm = to == 2 and same is None and value > 4 and standard(value, [(one, up, None) for one, up, _ in theirs]) == 1
                said.append(Side(name, GROUPS[to] + ", for that group was made from the hostile ones and left the player alone there" * calm if same is None else f"{ours[same][0]}, which is here too", key == "FactionID", what.strip() == "GIT"))
        touched[0] |= new is not value
        return new
    filenames.changed(whole, change)
    return packed(whole, what) if touched[0] else data


def area_called(data, name):
    said = load_gff(data)[0].get("Name") if data else None
    return next(iter(getattr(said, "entries", {}).values()), "") or said is not None and 0 <= said.strref < 0x1000000 and palette.game_text(said.strref) or name


def left_behind(some, files, own, ties, fields):
    """What it speaks of and doesn't bring: doors into other areas, things looked for by their tag, variables that others set, quests, names that a script only puts together"""
    said, tags, areas = [], {str(one["Tag"]).lower() for whole, _ in fields.values() for one in things(whole)}, {}
    lost = {}
    for name, (whole, _) in fields.items():
        for one in things(whole):
            if (to := str(one.get("LinkedTo") or "")) and to.lower() not in tags:
                lost.setdefault(to.lower(), []).append(f"{str(one['Tag'])} leads to {to}")
    main = {name for name in ties if not name.endswith(".nss") or ENTRY_POINT.search(filenames.bare(code_of(some[name])))}  # what others include is full of things that this one never calls
    looked = {one.lower(): f"{one} ({name}, line {line})" for name, rows in ties.items() if name in main for line, _, what, one, _ in rows if what == "tag" and one.lower() not in tags and not one.endswith("...")}
    if lost or looked:
        for name, data in files.items():
            if name.endswith(".git") and name not in some:
                title = area_called(files.get(f"{name[:-4]}.are"), name[:-4])
                for one in things(load_gff(data)[0]):
                    areas.setdefault(str(one["Tag"]).lower(), title)
    if lost:
        said.append(f"Open ends, for these doors lead into areas that stay behind: {few([f'{row} in {areas[to]}' if to in areas else row for to, rows in lost.items() for row in rows])}. link_areas gives them another way")
    if looked:
        said.append(f"Scripts look for things that don't come along: {few([f'{one}, in {areas[to]}' if to in areas else one for to, one in looked.items()])}")
    does = lambda how, rows: {one.lower(): one for _, did, what, one, _ in rows if what == "variable" and did in how}
    sets, reads = {}, {}
    for name, rows in ties.items():
        sets |= does(("sets", "writes", "begins with"), rows)
        reads |= does(("reads",), rows) if name in main else {}
    sets |= {str(one.get("Name")).lower(): 1 for whole, _ in fields.values() for thing in (whole, *things(whole)) for one in thing.get("VarTable") or ()}
    if never := {one: name for one, name in reads.items() if one not in sets and not one.startswith("nw_journal_entry")}:
        known, by = {}, {}
        for name, data in files.items():
            if name.endswith(".nss") and name not in some:
                for one in does(("sets",), filenames.ties_of(code_of(data), known)):
                    by.setdefault(one, name)
        if hits := [f"{name} ({by[one]})" for one, name in never.items() if one in by]:
            said.append(f"Variables that scripts read here and others set, which stay behind: {few(hits)}")
    if quests := [one for name, rows in ties.items() if name in main for _, _, what, one, _ in rows if what == "quest"]:
        said.append(f"Quests that must be written into the journal of this module: {few(quests)}")
    if any(key in FACTION for whole, _ in fields.values() for one in (whole, *things(whole)) for key in one):
        come, stay = turning(some, files, tags)
        if come:
            said.append(f"Scripts that change who fights whom, and come along: {few(come)}")
        if stay:
            said.append(f"Scripts that change who fights whom, speak of somebody here and stay behind: {few(stay)}")
    if built := [f"{one} ({name}, line {line})" for name, rows in ties.items() for line, _, what, one, _ in rows if what in ("script", "blueprint", "conversation") and one.endswith("...")]:
        said.append(f"Names that a script only puts together, so look whether they are there: {few(built)}")
    if hidden := [name for name in some if name.endswith(".ncs") and f"{name[:-4]}.nss" not in some]:
        said.append(f"Scripts without their text, so nobody can see what they need: {few(hidden)}")
    return said


def tilesets(files):
    """{the tileset: its area} of the areas among these files"""
    return {str(load_gff(data)[0].get("Tileset") or "").lower(): name[:-4] for name, data in files.items() if name.endswith(".are")}


def whose(name, about, story, made_by_game):
    """What a file says of itself: who made it, and whether others may use it"""
    if made_by_game:
        return f"{name} belongs to the game: it was made by its makers, not by a player."
    text = " ".join(dict.fromkeys(filter(None, (" ".join(about.split()), " ".join(story.split())))))
    rights = " ".join(m[0].strip() for m in RIGHTS.finditer(text))[:400]
    return (f"{name} says of itself: {text[:400]}{' ...' if len(text) > 400 else ''}" if text else f"{name} says nothing of itself, also not who made it.") + (f" About its use: {rights}" if rights else " It doesn't say whether others may use parts of it.")


def report(plan):
    """What would come, in a few lines"""
    out = [f"{len(plan.files)} files: {parcel.told(plan.files)}." if plan.files else "Nothing: this module has all of it already."]
    if plan.renamed:
        out.append(f"Other names, for these are taken here by something else, and all that speaks of them follows: {few([f'{old} -> {new}' for old, new in plan.renamed.items()], 10)}.")
    if plan.there:
        out.append(f"Here already, just the same: {few(plan.there)}.")
    if plan.loose:
        out.append(f"Compiled anew after that: {few(plan.loose)}.")
    return "\n".join([*out, *(f"{one}." for one in plan.said if one)])
