"""All files of a module as two people have them, and as both had them once: what the other one's bring, what comes together by itself, and what is a question. An area counts as one thing, though it is three files.
What two files become is merging.py's. Pure: nothing here reads or writes a file. Engine."""
from typing import NamedTuple

from nwn import gff

import exchange
import merging
import parcel
import whole
from merging import MINE, THEIRS, Clash
from module_check import load_gff, packed

ENDINGS = ("are", "git", "gic")
APART = {*parcel.PARTS, *ENDINGS, "ifo", "jrl", "fac", "nss"}  # the kinds of files that can be taken apart
CALLED = {"module.ifo": "the settings of the module", "module.jrl": "the journal", "repute.fac": "the factions"}
LEFT = "gone on one side, changed on the other"


class Both(NamedTuple):
    new: dict     # {name: bytes} for our module: theirs, or what became of both
    gone: list    # names that they have taken away
    joined: list  # those of new that are neither ours nor theirs, for both changes are in them
    equal: list   # names that both had changed in the same way
    stays: list   # names that are ours and stay so, although theirs is another
    asks: list    # [(name, Clash)]


def alike(name, one, other):
    if one is other or one == other:
        return True
    if one is None or other is None or name.rpartition(".")[2] not in APART | {"itp"}:
        return False
    try:
        if name.endswith(".nss"):
            return merging.same(name, one, other)
        return merging.alike(load_gff(one)[0], load_gff(other)[0])  # with the maker's comments, which merging.same leaves out: somebody wrote them
    except (KeyError, ValueError, TypeError, IndexError, AttributeError):
        return False


def group_of(name):
    stem, _, kind = name.rpartition(".")
    return f"{stem}.are" if kind in ENDINGS else name


def noted(git, gic):
    """What stands in an area, each with its note from the .gic: there it has only a place in a list, and in a list of two people that place is another"""
    fields, kind = load_gff(git)
    notes = load_gff(gic)[0] if gic else {}
    for part in whole.LISTS:
        for one, note in zip(fields.get(part, ()), notes.get(part, ())):
            if text := str(note.get("Comment") or ""):
                one["Comment"] = gff.CExoString(text)
    return packed(fields, kind)


def unnoted(git, notes, was):
    """The other way -> the two files. notes, was: the .gic that we had, and the .git to which it belonged"""
    fields, kind = load_gff(git)
    said = {part: [str(one.pop("Comment", "")) for one in fields.get(part, ())] for part in whole.LISTS}
    git = packed(fields, kind)
    if not notes:
        return git, None
    its, magic = load_gff(whole.in_step(notes, was, git))
    for part, texts in said.items():
        for one, text in zip(its.get(part, ()), texts):
            if text or "Comment" in one:
                one["Comment"] = gff.CExoString(text)
    return git, packed(its, magic)


def one_of(name, was, mine, theirs, choose):
    """Both have changed this file -> what becomes of it"""
    try:
        if name.rpartition(".")[2] not in APART:
            raise ValueError("not to be taken apart")
        out = merging.merged(name, was, mine, theirs, choose).data
        if name == "repute.fac":
            there = [one.struct_id for one in load_gff(out)[0]["FactionList"] if str(one.get("FactionName", ""))]
            if len(there) != len({*there}):
                raise ValueError("both have added a faction, and gave it the same number")
            out = exchange.in_place(out)
        return out
    except (KeyError, ValueError, TypeError, IndexError, AttributeError):
        return theirs if choose(Clash("", "all of it", "yours", "theirs")) == THEIRS else mine


def compared(was, mine, theirs, choose=lambda name, clash: None):
    """was, mine, theirs: {name: bytes}. was: as both had it, empty if nobody knows. choose(name, Clash) -> MINE, THEIRS or None: not decided, and ours stays"""
    out, groups = Both({}, [], [], [], [], []), {}
    for name in dict.fromkeys([*theirs, *was, *mine]):
        groups.setdefault(group_of(name), []).append(name)

    def ask(name):
        def chosen(clash):
            if clash.what == "Mod_ID":  # by it the game knows the module again
                return MINE
            out.asks.append((name, clash))
            return choose(name, clash)
        return chosen
    for head, names in groups.items():
        had, has, their = ({name: files[name] for name in names if name in files} for files in (was, mine, theirs))
        same = lambda one, other: one.keys() == other.keys() and all(alike(name, one[name], other[name]) for name in one)
        if not had and not their or same(their, had):
            continue
        if same(their, has):
            out.equal.extend(their)
        elif not has and not had:
            out.new.update(their)
        elif same(has, had):
            out.new.update({name: data for name, data in their.items() if not alike(name, has.get(name), data)})
            out.gone.extend(has.keys() - their.keys())
        elif not has or not their:
            if ask(head)(Clash("", LEFT, *(("gone", "changed") if their else ("changed", "gone")))) == THEIRS:
                out.new.update(their)
                out.gone.extend(has.keys() - their.keys())
            else:
                out.stays.extend({**has, **their})
        else:
            together(out, had, has, their, ask)
    listed(out, mine)
    return out


def together(out, had, has, their, ask):
    """Both have it, and both have changed something of it"""
    git, gic = (next((name for name in {**has, **their} if name.endswith(kind)), "") for kind in (".git", ".gic"))
    other = lambda one, two: any(not alike(name, one.get(name), two.get(name)) for name in (git, gic) if name)
    if git in has and git in their and other(had, has) and other(had, their) and other(has, their):
        old = noted(had[git], had.get(gic)) if git in had else None
        data, notes = unnoted(one_of(git, old, noted(has[git], has.get(gic)), noted(their[git], their.get(gic)), ask(git)), has.get(gic) or their.get(gic), has[git] if gic in has else their[git])
        settle(out, git, has[git], their[git], data)
        if gic:
            settle(out, gic, has.get(gic), their.get(gic), notes)
        their = {name: data for name, data in their.items() if name not in (git, gic)}
    for name, data in their.items():
        if alike(name, data, had.get(name)):
            continue
        if alike(name, data, has.get(name)):
            out.equal.append(name)
        elif name not in has or alike(name, has[name], had.get(name)):
            out.new[name] = data
        elif name.endswith(".itp"):  # the toolset makes these anew
            out.stays.append(name)
        else:
            settle(out, name, has[name], data, one_of(name, had.get(name), has[name], data, ask(name)))


def settle(out, name, mine, theirs, data):
    if data is None:
        return
    if alike(name, data, theirs):
        out.new[name] = theirs
    elif alike(name, data, mine):
        out.stays.append(name)
    else:
        out.new[name] = data
        out.joined.append(name)


def listed(out, mine):
    """The settings name the areas that there are, whoever has added or taken away one"""
    name = "module.ifo"
    after = {one for one in {**mine, **out.new} if one not in out.gone}
    data = out.new.get(name, mine.get(name))
    if data is None or name in out.gone:
        return
    areas = {one[:-4] for one in after if one.endswith(".are")}
    if {str(one["Area_Name"]).lower() for one in load_gff(data)[0].get("Mod_Area_list", ())} == areas:
        return
    out.new[name] = exchange.with_areas(data, areas)
    out.joined.append(name) if name not in out.joined else None


def called(name, files):
    """What people know it by: "Bright Hall (hall.are)" """
    if name in CALLED:
        return CALLED[name]
    its, kind = group_of(name), name.rpartition(".")[2]
    try:
        title = parcel.title(files[its]) if its in files and (kind in ENDINGS or kind in parcel.PARTS and kind != "dlg") else ""
    except (KeyError, ValueError):
        title = ""
    return f"{title} ({name})" if title else name


def asked(name, clash, files):
    """The question in one line, without both sides"""
    return ", ".join(filter(None, (called(name, files), clash.where, merging.spelled(clash.what))))
