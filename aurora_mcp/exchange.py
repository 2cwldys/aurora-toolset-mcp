"""What two people who work on the same module hand to each other: a pack with everything that belongs to a part of it or to all of it, and what came before it, so that whoever takes it in knows who
changed what. A pack is a .zip with plain files in it. Here is what belongs to what, what was there before, which numbers and names were taken twice, and the plan of what taking it in changes. It writes
packs and its own memory, never the module: that does the caller, after a yes. Engine."""
import contextlib
import hashlib
import io
import json
import re
import time
import zipfile
import zlib
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from nwn import gff, tlk

import content
import copies
import filenames
import footprint
import hakbox
import meanings
import merging
import owntext
import parcel
import release
import rulebook
import takeover
import whole
from merging import MINE, THEIRS
from module_check import ENTRY_POINT, load_gff, packed, read_module

FORMAT, ENDING, PAGE = 1, ".zip", "what is in it.html"
HAK, WORDS, GONE = "hak/", "words.json", "gone"  # keys: "guard.utc" of the module, "hak/x.mdl" and "hak/placeables.2da" of its own haks, and the texts of its own .tlk
LEFT = ("itp", "gic", "ndb")  # the toolset makes them anew
ALONE = ("module.ifo", "repute.fac", "module.jrl")  # there is one of each, so two of them are never two things
USUAL = 5  # factions that every module has
MOST = 500_000_000  # bytes of a pack when it is unpacked: more than that is no module
OLDER = 3  # so many earlier versions of each file go along
KINDS = {"utp": "placeables", "utd": "genericdoors"}  # where a blueprint keeps its look in the field Appearance


class State(NamedTuple):
    """A module with its own haks, as it is now"""
    items: dict    # {key: bytes}, see HAK. A table holds only the rows of our own: {"columns": [...], "rows": {number: {column: cell}}}
    project: str   # the number that the toolset gave this module when it was begun: a copy of it has the same
    title: str
    haks: list     # all of them
    others: list   # those of them that somebody else made
    where: dict    # {file of a hak: the hak of ours that it lies in}


class Pack(NamedTuple):
    about: dict
    items: dict    # {key: bytes}
    before: dict   # {mark: bytes}


class Taken(NamedTuple):
    """What it would be like after taking a pack in"""
    items: dict    # {key: bytes} of ours that are different then
    gone: list     # keys of ours that go
    clashes: list  # [(key, merging.Clash)]
    news: list     # [(key, "new"|"changed"|"gone"|"both", [merging news of theirs])]
    said: list     # what the user has to know
    loose: list    # scripts that have to be compiled anew
    names: dict    # {key of ours: its new one}
    marks: dict    # {key: [marks]} that count afterwards
    things: dict   # {mark: {number: which thing it is}}, see History
    places: dict   # {tag: [which place it is, its first tag]}, see places_in
    was: dict      # {key: its name before both had something of that name}


def kind_of(key):
    return key.rpartition(".")[2]


def stem_of(key):
    return key.rpartition(".")[0]


MARKS = {}  # {(how it is read, the sum of its bytes): its mark}: the same file is asked for again and again, and reading a large module takes seconds


def mark_of(key, data):
    """The same for two versions that are the same for whoever plays"""
    one = "" if key.startswith(HAK) or key == WORDS else kind_of(key), hashlib.sha1(data).digest()
    if one not in MARKS:
        MARKS[one] = marked(key, data)
    return MARKS[one]


def marked(key, data):
    if key.startswith(HAK) or key == WORDS or kind_of(key) == "ncs":
        return merging.mark(data)
    if key.endswith(".nss"):
        return merging.mark(" ".join(footprint.bare(data).split()))
    if key.endswith(".jui"):
        return merging.mark(json.dumps(json.loads(data), sort_keys=True))
    return merging.mark({name: value for name, value in load_gff(data)[0].items() if name not in footprint.FIELDS})


# ---- what is there now -------------------------------------------------------------------------------------------------------------------
def of_module(files):
    """The files of a module without those that the toolset makes anew. The remarks of the builder on the things of an area lie in a file of their own, the first remark for the first thing: here each stands in
    its thing. whole.things takes them apart again"""
    files = {name.lower(): data for name, data in files.items()}
    out = {name: data for name, data in files.items() if kind_of(name) not in LEFT}
    for name, data in out.items():
        if name.endswith(".git") and b"PaletteID" in data:  # whoever stands in an area needs no place in the palette. The toolset leaves it out, others don't
            fields, kind = load_gff(data)
            for part in whole.LISTS:
                for one in fields.get(part, ()):
                    one.pop("PaletteID", None)
            out[name] = packed(fields, kind)
    for name, data in files.items():
        if name.endswith(".gic") and (git := name[:-4] + ".git") in out:
            (fields, kind), notes, hit = load_gff(out[git]), load_gff(data)[0], False
            for part in whole.LISTS:
                for one, note in zip(fields.get(part, ()), notes.get(part, ())):
                    if text := str(note.get("Comment") or ""):
                        one["Comment"], hit = gff.CExoString(text), True
            out[git] = packed(fields, kind) if hit else out[git]
    return out


def gathered(files, haks=(), talk=""):
    """A State. files: {name: bytes} of the module, haks: its haks, talk: the name of its .tlk"""
    items = of_module(files)
    info = load_gff(items["module.ifo"])[0]
    haks = [hak.lower().removesuffix(".hak") for hak in haks]
    own = [hak for hak in haks if hakbox.hak_path(hak).is_file() and hakbox.ours(hakbox.hak_path(hak))]
    below, where = rulebook.Shelf([hak for hak in haks if hak not in own]), {}
    for hak in own:
        for name, data in hakbox.contents(hakbox.hak_path(hak)).items():
            if name in where or name == hakbox.CREDITS:
                continue  # the first hak that has it counts
            where[name] = hak
            with contextlib.suppress(ValueError):
                data = rows_of(hakbox.Table(data), below.table(name[:-4])) if name.endswith(".2da") else data
            items[HAK + name] = data
    if talk and owntext.is_there(talk) and owntext.is_ours(talk):
        texts = [*map(str, owntext.read(talk))]
        items[WORDS] = packed_json({str(owntext.FIRST + n): text for n, text in enumerate(texts) if text and n > texts.index(owntext.MARK)})  # before that stand those of somebody else's .tlk
    return State(items, bytes(info.get("Mod_ID") or b"").hex(), rulebook.palette.spoken(info.get("Mod_Name")) or "the module", haks, [hak for hak in haks if hak not in own], where)


def packed_json(what):
    return plain(what).encode("utf-8")


def plain(what):
    return json.dumps(what, ensure_ascii=False, sort_keys=True)


def rows_of(table, below):
    """The rows of a table that are our own"""
    say = lambda one, n: {name.lower(): cell for name, cell in zip(one.columns, one.rows[n]) if cell not in (None, "")} if one and n < len(one.rows) else {}
    rows = {str(n): row for n in range(len(table.rows)) if (row := say(table, n)) != say(below, n)}
    return packed_json({"columns": table.columns if below is None else [name for name in table.columns if name.lower() not in map(str.lower, below.columns)], "rows": rows})


def table_with(data, below, there=None):
    """The whole table again. below: the one that it changes, or None"""
    own = json.loads(data)
    table = hakbox.Table(below.data()) if below else hakbox.Table(("2DA V2.0\n\n " + " ".join(own["columns"]) + "\n").encode("cp1252"))
    if below:
        for name in own["columns"]:
            table.columns.append(name)
            for row in table.rows:
                row.append(None)
    for n, cells in sorted((int(n), cells) for n, cells in own["rows"].items()):
        while len(table.rows) <= n:
            table.rows.append([None] * len(table.columns))
        table.rows[n] = [cells.get(name.lower()) for name in table.columns]
    return table.data()


def numbered(keys):
    """Those of them that hold things which others point to by their number: texts, rows of tables, factions. First those that others point to"""
    tables = {key for key in keys if key.startswith(HAK) and key.endswith(".2da")}
    to, out = {key: {f"{HAK}{other}.2da" for other, _ in links_of(key[len(HAK):-4]).values()} for key in tables}, [WORDS] if WORDS in keys else []
    while tables:
        out.append(min(tables, key=lambda key: (len(to[key] & tables - {key}), key)))
        tables.discard(out[-1])
    return [*out, *({"repute.fac"} & {*keys})]


def rows_in(key, data):
    """{number: what stands there}"""
    if key == "repute.fac":
        return {n: name.lower() for n, one in enumerate(load_gff(data)[0].get("FactionList", ())) if (name := str(one.get("FactionName", "")))}  # one without a name only keeps a number free, see in_place
    return {int(n): row for n, row in (json.loads(data) if key == WORDS else json.loads(data)["rows"]).items()} if data is not None else {}


def things_in(key, data, things):
    """{number: which thing it is} where nobody knows it yet: by how it looks, so two people who have made the very same have the same thing. things: {key: that of the tables that it points to}"""
    to, met, out = links_of(key[len(HAK):-4]) if key.endswith(".2da") else {}, Counter(), {}
    points = lambda table, number, cell: str(things.get(table, {}).get(number, cell))
    for n, row in sorted(rows_in(key, data).items()):
        if isinstance(row, dict):  # not the number of what it points to, for that one may change
            row = plain({name: points(f"{HAK}{to[name][0]}.2da", int(cell) - to[name][1], cell) if name in to and cell.lstrip("-").isdigit() else points(WORDS, int(cell), cell) if re.fullmatch(r"\d{8}", cell) else cell for name, cell in row.items()})
        met[row] += 1  # somebody may want the very same twice
        out[n] = merging.mark(f"{row} {met[row]}")[:12]
    return out


def tag_of(one, name="Tag"):
    return str(one.get(name) or "").lower()


WAYS = {}  # {the sum of the bytes of an area: its ways}, as with MARKS


def ways(data):
    """(tag, the tag that it leads to, what it is and where) of the doors and waypoints of an area: a door leads to one of them by its tag"""
    if data is None or b"Door List" not in data and b"WaypointList" not in data:
        return ()
    if (one := hashlib.sha1(data).digest()) not in WAYS:
        WAYS[one] = tuple((tag_of(way), tag_of(way, "LinkedTo"), merging.title(way)) for part in ("Door List", "WaypointList") for way in load_gff(data)[0].get(part, ()))
    return WAYS[one]


def leads_out(items, state):
    """The doors of a pack that lead to a place which isn't in it -> [(area, door, area where it leads to, or "" if nobody has it)]"""
    held = {tag for key, data in items.items() if key.endswith(".git") for tag, _, _ in ways(data)}
    out = [(key, what, to) for key, data in sorted(items.items()) if key.endswith(".git") for _, to, what in ways(data) if to and to not in held]
    there = {tag: key for key, data in sorted(state.items.items(), reverse=True) if out and key.endswith(".git") for tag, _, _ in ways(data)}
    return [(stem_of(key), what, stem_of(there.get(to, ""))) for key, what, to in out]


def born(marks):
    """The first version that anybody knows. It says which thing it is, whatever became of it since"""
    return next((mark for mark in reversed(marks) if mark != GONE), "")


def places_in(items, marks, known, led=()):
    """{tag: [which place it is, the tag that it had at first]} of all that a door leads to. The place may not be there yet, or no door that leads to it: then it is known from whoever has both"""
    there = {key: ways(data) for key, data in sorted(items.items()) if key.endswith(".git")}
    led, held, out = {to for some in there.values() for _, to, _ in some} | {*led}, {tag for some in there.values() for tag, _, _ in some}, {}
    for key, some in there.items():
        for tag, _, what in some:
            if tag and tag in led:
                out.setdefault(tag, [merging.mark(f"{born(marks.get(f'{stem_of(key)}.are', ())) or key} {what}")[:12], tag])
    return out | {tag: row for tag, row in known.items() if tag in led or tag in held}


# ---- what was there before -----------------------------------------------------------------------------------------------------------------
class History:
    """Which versions of each file of a module there were, in a folder: only what went from one to the other, and how it began. {key: [marks, the newest first]}"""
    def __init__(self, folder):
        self.folder, self.file = Path(folder), Path(folder) / "versions.json"
        try:
            known = json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            known = {}
        self.marks, self.first = known.get("marks", {}), {*known.get("first", ())}  # first: the keys that were there at the very beginning
        self.was = known.get("was", {})
        self.given = known.get("given", {})  # {key: mark} as it was handed over last
        self.things = known.get("things", {})  # {mark of a table: {number: which thing it is}}: a row stays the same one when it changes, and when it gets another number
        self.places = known.get("places", {})  # {tag: which place a door with it leads to}, see places_in
        self.fresh = not known

    def taken(self, came, items):
        """A pack was taken in. came: the Taken, items: all of the module afterwards"""
        self.marks, self.was = {**{key: row for key, row in self.marks.items() if key not in came.names}, **came.marks}, came.was
        self.things, self.places = {**self.things, **came.things}, came.places
        for key, data in came.items.items():
            self.keep(mark_of(key, data), data)  # both have it now: from here the next evening counts
        self.note(items)
        self.save()

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        newest = {mark for row in self.marks.values() for mark in row[:20]}
        self.things = {mark: some for mark, some in self.things.items() if mark in newest}  # nobody goes back further than that
        partial = self.file.with_name(self.file.name + ".partial")
        partial.write_text(json.dumps({"marks": self.marks, "first": sorted(self.first), "was": self.was, "given": self.given, "things": self.things, "places": self.places}), "utf-8")
        partial.replace(self.file)

    def keep(self, mark, data):
        path = self.folder / "before" / mark
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(zlib.compress(data))

    def data(self, mark):
        path = self.folder / "before" / mark
        return zlib.decompress(path.read_bytes()) if path.is_file() else None

    def note(self, items):
        """This is how it is now"""
        for key, data in items.items():
            mark, row = mark_of(key, data), self.marks.setdefault(key, [])
            if not row or row[0] != mark:
                row.insert(0, mark)
                self.keep(mark, data)
        for key, row in self.marks.items():
            if key not in items and row[0] != GONE:
                row.insert(0, GONE)
        self.note_things(items)
        self.places = places_in(items, self.marks, self.places)

    def note_things(self, items):
        """Which thing each row is. A row that looks different now is the same one still, if its old look isn't at another number"""
        known = {}
        for key in numbered(items):
            mark, *older = [mark for mark in self.marks[key] if mark != GONE]
            if mark not in self.things:
                new, last = things_in(key, items[key], known), next((mark for mark in older if mark in self.things), None)
                was, before, now = self.things.get(last, {}), rows_in(key, self.data(last)) if last else {}, rows_in(key, items[key])
                went = {plain(before[n]): was[str(n)] for n in before if n not in now and str(n) in was}
                there = {plain(row) for n, row in now.items() if n not in before}
                self.things[mark] = {str(n): went.get(plain(row), new[n]) if n not in before or plain(before[n]) in there and before[n] != row else was.get(str(n), new[n]) for n, row in now.items()}
            known[key] = {int(n): thing for n, thing in self.things[mark].items()}

    def begun(self, module, backups):
        """The first time: how it was in the user's own module and in the backups of it"""
        if not self.fresh:
            return
        module = Path(module)
        original = module.with_name(module.stem.removesuffix("_agent") + ".mod")
        older = [*([original] if original != module and original.is_file() else []), *(path for _, path in reversed(copies.kept_of(module, backups)))]
        for n, path in enumerate(older[:1] + older[1:][-2:]):
            with contextlib.suppress(Exception):  # a broken one tells nothing
                items = of_module(read_module(path))
                self.note({**items})
                self.first |= {*items} if not n else set()
        for row in self.marks.values():  # what a backup lacked was only not made yet, or not seen
            row[:] = [mark for mark in row if mark != GONE]


# ---- a part of it --------------------------------------------------------------------------------------------------------------------------
def quests_of(files):
    """The quests that conversations and scripts speak of"""
    speaks, out = parcel.Named(files), set()
    for name, data in files.items():
        if name.endswith(".dlg"):
            out |= {str(one["Quest"]).lower() for one in takeover.each(load_gff(data)[0]) if one.get("Quest")}
        elif name.endswith(".nss"):
            out |= {one.lower() for _, _, kind, one, _ in speaks.ties(name) if kind == "quest"}
    return out


def part(state, names):
    """The items that belong to what is named: areas, people, things, scripts, and what they need of the haks -> {key: bytes}"""
    module = {key: data for key, data in state.items.items() if "/" not in key and key != WORDS}
    out = parcel.chosen(names, module)
    out |= {key: module[key] for key in ("repute.fac",) if key in module}
    if quests := quests_of(out) & {str(one.get("Tag", "")).lower() for one in load_gff(module["module.jrl"])[0].get("Categories", ())} if "module.jrl" in module else set():
        fields, kind = load_gff(module["module.jrl"])
        fields["Categories"] = gff.List([one for one in fields["Categories"] if str(one.get("Tag", "")).lower() in quests])
        out["module.jrl"] = packed(fields, kind)
    assets, stems = {key: data for key, data in state.items.items() if key.startswith(HAK)}, {}
    for key in assets:
        stems.setdefault(stem_of(key)[len(HAK):], []).append(key)
    rows = {key[len(HAK):-4]: json.loads(data)["rows"] for key, data in assets.items() if key.endswith(".2da")}
    asked = {(what, name) for what, name in release.references(out)} | {("", str(one).lower()) for data in out.values() if data[4:8] == b"V3.2" for one in parcel.named_in(load_gff(data)[0])}
    for name, data in out.items():
        if (table := KINDS.get(kind_of(name))) and (number := load_gff(data)[0].get("Appearance", load_gff(data)[0].get("GenericType"))) is not None:
            asked.add((table, int(number)))
    todo, met, needed, words = [*asked], {*asked}, {}, set()

    def also(one):
        if one not in met:
            met.add(one)
            todo.append(one)
    while todo:
        what, name = todo.pop()
        if isinstance(name, int):
            if cells := rows.get(what, {}).get(str(name)):
                needed.setdefault(what, {})[str(name)] = cells
                to = links_of(what)
                for column, cell in cells.items():
                    if column in to and cell.lstrip("-").isdigit():
                        also((to[column][0], int(cell) - to[column][1]))
                    elif re.fullmatch(r"\d{8}", cell):
                        words.add(cell)
                    else:
                        also(("", cell.lower()))
            continue
        for key in stems.get(name, ()):
            if key.endswith(".2da"):
                for number in rows.get(name, ()):  # a table that a row names, such as the feats of a class
                    also((name, int(number)))
                continue
            if key not in out:
                out[key] = assets[key]
                if key.endswith((".mdl", ".txi", ".mtr", ".set")):  # what it speaks of, whatever form it has
                    for one in {hit.decode("ascii").lower() for hit in re.findall(rb"[A-Za-z0-9_]{3,16}", assets[key])} & stems.keys():
                        also(("", one))
    for table, some in needed.items():
        out[f"{HAK}{table}.2da"] = packed_json({"columns": json.loads(assets[f"{HAK}{table}.2da"])["columns"], "rows": some})
    if WORDS in state.items:
        words |= {str(number) for data in out.values() if data[4:8] == b"V3.2" for number in release.own_texts(data)}
        if some := {number: text for number, text in json.loads(state.items[WORDS]).items() if number in words}:
            out[WORDS] = packed_json(some)
    return out


def links_of(table):
    """{column of a table: (the table whose rows it names, from which number it counts)}"""
    out = {}
    for name, (_, to) in meanings.columns_of(table)[1].items():
        if to:
            other, _, back = to.partition("-")
            out[name.lower()] = other, int(back or 0)
    return out


def changed_since(state, history, when, module, backups):
    """The keys that are different now from how it was then. when: seconds, as time.time() -> (keys, the time of the version that it was compared with)"""
    then = next(((at, path) for at, path in copies.kept_of(module, backups) if at <= when), None) or min(copies.kept_of(module, backups), default=None)
    if not then:
        raise ValueError("There is no backup from then, so nobody can tell what is new since. Name what you want to hand over, or all of it")
    before = of_module(read_module(then[1]))
    return [key for key, data in state.items.items() if "/" not in key and key not in (*ALONE, WORDS) and not merging.same(key, before.get(key), data)], then[0]


def not_given(state, history):
    """The keys that are new or different since somebody got them last"""
    return [key for key, data in state.items.items() if "/" not in key and key not in (*ALONE, WORDS) and history.given.get(key) != mark_of(key, data)]


# ---- a pack ---------------------------------------------------------------------------------------------------------------------------------
def write(path, state, history, items, full, by="", to="", what="", page=""):
    """Writes a pack -> its about. items: what goes into it, full: whether that is all there is, page: about it, for people"""
    history.note(state.items)
    rows, before = {}, {}
    for key in [*items, *(key for key, row in history.marks.items() if full and row[0] == GONE)]:
        row = rows[key] = history.marks.get(key, [])
        older = [mark for mark in row[1:] if mark != GONE]
        for mark in dict.fromkeys(older[:OLDER - 1] + older[-1:]):
            if (data := history.data(mark)) is not None:
                before[mark] = data
    used = {key: sorted(map(int, json.loads(data)["rows"])) for key, data in state.items.items() if key.startswith(HAK) and key.endswith(".2da")}
    used |= {WORDS: sorted(map(int, json.loads(state.items[WORDS])))} if WORDS in state.items else {}
    about = {"format": FORMAT, "by": by, "for": to, "what": what, "when": time.strftime("%Y-%m-%d"), "module": state.title, "project": state.project, "whole": full, "haks": state.haks, "others": state.others,
             "where": {name: hak for name, hak in state.where.items() if HAK + name in items}, "marks": rows, "was": {key: old for key, old in history.was.items() if key in items}, "first": sorted({*items} & history.first), "names": sorted(state.items), "used": used,
             "some": [key for key, data in items.items() if data != state.items.get(key)],  # of these only a part is in it, such as three rows of a table
             "things": things_known(history, state, items, before), "places": places_in(items, history.marks, history.places)}
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    try:
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as out:
            out.writestr("about.json", json.dumps(about, ensure_ascii=False))
            if page:
                out.writestr(PAGE, page)
            for key, data in items.items():
                out.writestr(f"now/{key}", data)
            for mark, data in before.items():
                out.writestr(f"before/{mark}", data)
        back = read(partial)
        if back.items != items or back.before != before:
            raise RuntimeError(f"{path.name} did not read back as it was written. Nothing was kept.")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    history.given |= {key: rows[key][0] for key in items}
    history.save()
    return about


def things_known(history, state, items, before):
    """Which thing each row is in the tables of a pack. A part of a table is a version of its own"""
    out = {mark: history.things[mark] for mark in before if mark in history.things}
    for key in numbered(items):
        there, all_ = rows_in(key, items[key]), history.things.get(mark_of(key, state.items.get(key, items[key])), {})
        out[mark_of(key, items[key])] = {n: thing for n, thing in all_.items() if int(n) in there}
    return out


KEY = re.compile(r"(?:hak/)?[\w-]{1,32}\.\w{2,4}|words\.json")


def about(path):
    """What a pack says about itself, without all that is in it -> {} if it is none, or a broken one"""
    try:
        with zipfile.ZipFile(path) as held:
            said = json.loads(held.read("about.json")) if held.getinfo("about.json").file_size < MOST else {}
        return said if isinstance(said, dict) and said.get("format") == FORMAT and sound(said) else {}
    except (OSError, KeyError, zipfile.BadZipFile, UnicodeDecodeError, json.JSONDecodeError):
        return {}


def read(path):
    """A Pack. It came from somebody else, so nothing in it is believed: only names that can be files of the game, and no more than a module can hold"""
    try:
        with zipfile.ZipFile(path) as held:
            if sum(one.file_size for one in held.infolist()) > MOST:
                raise ValueError(f"{Path(path).name} is too large for a part of a module. Nothing was taken.")
            about = json.loads(held.read("about.json"))
            if not isinstance(about, dict) or about.get("format") != FORMAT:
                raise ValueError(f"{Path(path).name} was made by another version of this tool. Both should have the newest one. Nothing was taken.")
            items = {name[4:]: held.read(name) for name in held.namelist() if name.startswith("now/") and KEY.fullmatch(name[4:])}
            before = {name[7:]: held.read(name) for name in held.namelist() if re.fullmatch(r"before/[0-9a-f]{40}", name)}
    except (KeyError, zipfile.BadZipFile, UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError(f"{Path(path).name} is no pack that this tool made. For an .erf: install_custom_content. Nothing was taken.") from None
    if not sound(about):
        raise ValueError(f"{Path(path).name} is broken: what it says about itself has another form than it should. Ask for it once more. Nothing was taken.")
    return Pack(about, items, before)


def sound(about):
    """Whether each part of it has the form that write gives it"""
    strings = lambda some: isinstance(some, list) and all(isinstance(one, str) for one in some)
    names = lambda some, inside: isinstance(some, dict) and all(isinstance(key, str) and inside(value) for key, value in some.items())
    thing = lambda one: isinstance(one, str) and re.fullmatch(r"[0-9a-f]{12}", one)
    return (all(strings(about.get(name, [])) for name in ("haks", "others", "first", "names", "some")) and names(about.get("marks", {}), strings) and all(names(about.get(name, {}), lambda one: isinstance(one, str)) for name in ("where", "was"))
            and names(about.get("used", {}), lambda some: isinstance(some, list) and all(isinstance(one, int) for one in some)) and names(about.get("things", {}), lambda some: names(some, thing) and all(n.isdigit() for n in some)) and names(about.get("places", {}), lambda one: strings(one) and len(one) == 2 and thing(one[0]))
            and all(isinstance(about.get(name, ""), str) for name in ("by", "for", "what", "when", "module", "project")))


# ---- taking one in ----------------------------------------------------------------------------------------------------------------------------
class Join:
    """Two states become one. Whoever does it, and in whichever order, comes to the same: only so both have the same in the end. choose(key, merging.Clash) -> MINE, THEIRS or None"""
    def __init__(self, state, history, pack, choose=None, game=lambda name: False):
        self.state, self.pack, self.whole, self.game = state, pack, bool(pack.about.get("whole")), game
        self.asks, self.open = choose or (lambda key, clash: None), set()  # open: what has a question that nobody has answered
        self.project = bool(state.project) and state.project == pack.about.get("project")
        self.mine, self.theirs = dict(state.items), dict(pack.items)
        row = lambda key, marks, items: marks.get(key) or ([mark_of(key, items[key])] if key in items else [])
        self.ours = {key: [*row(key, history.marks, self.mine)] for key in {*self.mine, *history.marks}}
        self.others = {key: [*map(str, row(key, pack.about.get("marks", {}), self.theirs))] for key in {*self.theirs, *pack.about.get("marks", {})}}
        self.some = {*pack.about.get("some", ())}
        for key in self.theirs:  # the pack says how it was before. How it is now we see
            if key in self.some:
                del self.others[key][:1]  # the whole of it isn't in here, so nobody who takes this in has it
            if (now := mark_of(key, self.theirs[key])) not in self.others[key][:1]:
                self.others[key].insert(0, now)
        self.held, self.first = history, {*history.first, *pack.about.get("first", ())} if self.project else set()
        self.used, self.bases = pack.about.get("used", {}), {}
        self.things, self.known = {}, {**pack.about.get("things", {}), **history.things}  # {key: {number: which thing it is}} from now on, and {mark: the same} of all versions
        self.was, self.places = dict(history.was), {}
        self.names, self.said, self.clashes, self.news, self.anew = {}, [], [], [], set()

    def before(self, key):
        """The last version that both had, with the numbers of now -> its bytes, or None"""
        if key in self.bases:
            return self.bases[key]
        mine, theirs = self.ours.get(key, []), self.others.get(key, [])
        met = sorted((mine.index(mark) + theirs.index(mark), mark) for mark in {*mine} & {*theirs} - {GONE})
        return next((data for _, mark in met if (data := self.data(key, mark)) is not None), None)

    def data(self, key, mark):
        if key in self.mine and mark == self.ours[key][0]:
            return self.mine[key]
        if key in self.theirs and mark == self.others[key][0]:
            return self.theirs[key]
        data = self.pack.before.get(mark)
        return data if data is not None else self.held.data(mark)

    def met(self, key):
        return bool({*self.ours.get(key, ())} & {*self.others.get(key, ())} - {GONE})

    def choose(self, key, clash):
        whose = self.asks(key, clash)
        self.open |= {key} if whose is None else set()
        return whose

    # ---- names -----------------------------------------------------------------------------------------------------------------------------
    def files(self, side):
        return {key: data for key, data in side.items() if "/" not in key and key != WORDS}

    def renamed(self, side, new):
        """side with other names for some files, in all that speaks of them"""
        files = self.files(side)
        names = takeover.Names(files)
        out = names.all(new)
        self.said += [f"Look at this old name in a script, for nobody can tell what it means: {one}" for one in names.told]
        self.anew |= {f"{new.get(stem_of(key), stem_of(key))}.nss" for key in files if key.endswith(".ncs") and f"{new.get(stem_of(key), stem_of(key))}.ncs" not in out}
        marks = self.ours if side is self.mine else self.others
        moved = {key: f"{new[stem_of(key)]}.{kind_of(key)}" for key in marks if "/" not in key and stem_of(key) in new}
        marks |= {moved[key]: row for key, row in [(key, marks.pop(key)) for key in moved]}  # all at once: two of them may change places
        was, back = self.was if side is self.mine else self.pack.about.get("was", {}), {now: key for key, now in self.names.items()}
        self.was |= {now: was.get(key, key) for key, now in moved.items() if key in files}
        if side is self.mine:
            self.names |= {back.get(key, key): now for key, now in moved.items() if key in files}
        for table, data in side.items():
            if table.startswith(HAK) and table.endswith(".2da") and (hit := next((cell for row in json.loads(data)["rows"].values() for cell in row.values() if str(cell).lower() in new), None)):
                self.said.append(f"LOOK, {table[len(HAK):]} speaks of {hit}, which has the name {new[str(hit).lower()]} now")
        for key in files:
            del side[key]
        side |= out

    def born(self, stem, side):
        """{kind of file: its first version that anybody knows} of what has this name on one side. It is the same for all, whatever became of it since"""
        items, marks = (self.mine, self.ours) if side == 0 else (self.theirs, self.others)
        return {kind_of(key): born(marks.get(key, ())) for key in self.files(items) if stem_of(key) == stem and kind_of(key) not in ("ncs", "git")}

    def same_things(self):
        """What got another name when it was taken in is the same thing still, also if a third person's computer has found yet another name for it. Both sides go on with one of its names, the same one whoever
        asks. An empty area is like every other one, so what stands in it proves nothing"""
        was, sides = (self.was, self.pack.about.get("was", {})), (self.files(self.mine), self.files(self.theirs))
        stems = [{}, {}]  # {name: {kind: all its versions}}
        for side, marks, out in zip(sides, (self.ours, self.others), stems):
            for key in side:
                if kind_of(key) not in ("ncs", "git"):
                    out.setdefault(stem_of(key), {})[kind_of(key)] = {*marks.get(key, ())} - {GONE}
        one = lambda a, b: (kinds := stems[0][a].keys() & stems[1][b].keys()) and all(stems[0][a][kind] & stems[1][b][kind] for kind in kinds)
        home = {stem for stem in stems[0].keys() & stems[1].keys() if one(stem, stem)}
        by = {}
        for stem, kinds in stems[1].items():
            for kind, marks in kinds.items() if stem not in home else ():
                for mark in marks:
                    by.setdefault((kind, mark), set()).add(stem)
        given = [{stem_of(key) for key in some} for some in was]
        pairs = {(a, b) for a, kinds in stems[0].items() if a not in home for kind, marks in kinds.items() for mark in marks for b in by.get((kind, mark), ()) if (a in given[0] or b in given[1]) and one(a, b)}
        pairs = sorted(pairs, key=lambda pair: (sorted(self.born(pair[0], 0).values()), sorted(pair)))
        pairs = [(a, b) for n, (a, b) in enumerate(pairs) if a != b and not any(a == c or b == d for c, d in pairs[:n])]
        blocked = ({*map(stem_of, sides[0])} - {a for a, _ in pairs}) | (({*map(stem_of, sides[1])} | {*self.pack.about.get("names", ())}) - {b for _, b in pairs})
        new = [{}, {}]
        for a, b in pairs:
            names = sorted((a, b), key=lambda name: (name not in given[0] | given[1], name))
            name = next((name for name in names if name not in blocked), "") or self.free(names[0], blocked | {one for pair in pairs for one in pair})
            blocked.add(name)
            for n, old in enumerate((a, b)):
                if old != name:
                    new[n][old] = name
            if a != name:
                self.said.append(f"What you call {a} is {name} from now on, as with the others, and all that speaks of it follows")
        for side, names in zip((self.mine, self.theirs), new):
            if names:
                self.renamed(side, names)

    def one_thing(self, key):
        """Whether both mean the same with this name. If nobody knows an earlier version that both had, it shows in the thing itself: two copies of one area have most of their tiles in common"""
        if self.met(key) or key in self.first or merging.same(key, self.mine[key], self.theirs[key]):
            return True
        if not self.project or key.endswith((".nss", ".dlg", ".git", ".jui")):
            return False
        one, other = (load_gff(side[key])[0] for side in (self.mine, self.theirs))
        if key.endswith(".are"):
            tiles = [[int(tile["Tile_ID"]) for tile in side.get("Tile_List", ())] for side in (one, other)]
            return len(tiles[0]) == len(tiles[1]) > 0 and sum(a == b for a, b in zip(*tiles)) >= 0.7 * len(tiles[0])
        fields = [name for name in {*one, *other} if not (merging.empty(one.get(name, merging.NONE)) and merging.empty(other.get(name, merging.NONE)))]
        return sum(merging.alike(one.get(name, merging.NONE), other.get(name, merging.NONE)) for name in fields) >= 0.9 * len(fields)

    def two_things(self):
        """Both made something new and gave it the same name: one of them gets another one, on both sides the same"""
        stems = {}
        both = self.files(self.mine).keys() & self.files(self.theirs).keys()
        for key in both:
            if key not in ALONE and kind_of(key) != "ncs" and not self.one_thing(key) and not (key.endswith(".git") and f"{stem_of(key)}.are" in both and self.one_thing(f"{stem_of(key)}.are")):
                stems.setdefault(stem_of(key), []).append(key)
        taken = {stem_of(key) for key in (*self.mine, *self.theirs, *self.pack.about.get("names", ()))}
        new = [{}, {}]
        for stem, keys in sorted(stems.items()):
            born = ["".join(sorted(self.born(stem, side).values())) or "".join(mark_of(key, items[key]) for key in keys) for side, items in enumerate((self.mine, self.theirs))]
            loses = 0 if born[0] > born[1] else 1
            new[loses][stem] = self.free(stem, taken, born[loses])
            taken.add(new[loses][stem])
            self.said.append(f"Both of you made something called {stem}. {'Yours' if loses == 0 else 'Theirs'} is {new[loses][stem]} from now on, and all that speaks of it follows")
        for side, names in zip((self.mine, self.theirs), new):
            if names:
                self.renamed(side, names)

    def free(self, stem, taken, thing=""):
        """Another name for this thing. Which one depends on the thing, and not on who came first: else a third person has the same two under each other's names"""
        while self.game(new := takeover.free(stem, taken, first=int(merging.mark(thing)[:8], 16) if thing else 0)):
            taken.add(new)
        return new

    # ---- numbers ----------------------------------------------------------------------------------------------------------------------------
    def numbers(self):
        """Rows of tables, texts and factions that both added under the same number get out of each other's way, and what points to them goes along"""
        keys = numbered({**self.mine, **self.theirs})
        which = [{key: self.things_in(key, side[key]) for key in keys if key in side} for side in (self.mine, self.theirs)]  # before the first number changes, for with it the rows that point there look different
        given, one = self.pack.about.get("things", {}), {}  # one: {thing: the name that both use for it}, where one of them has known it for longer than the other
        for mark in {mark for key in keys for mark in {*self.ours.get(key, ())} & {*self.others.get(key, ())}} & given.keys() & self.held.things.keys():
            for n, thing in self.held.things[mark].items():
                if n in given[mark] and given[mark][n] != thing:
                    one |= dict.fromkeys((thing, given[mark][n]), min(thing, given[mark][n]))
        by = lambda things: {n: one.get(thing, thing) for n, thing in things.items()}
        which = [{key: by(things) for key, things in side.items()} for side in which]
        for key in keys:
            if key not in self.mine or key not in self.theirs:
                self.things[key] = which[key not in self.mine][key]
                continue
            before = self.before(key)
            base, mine, theirs = by(self.things_in(key, before)), which[0][key], which[1][key]
            if key == "repute.fac" and not base:
                base = {n: thing for n, thing in mine.items() if n < USUAL}
            taken = {*base, *mine, *theirs, *self.used.get(key, ()), -1}  # a part of a module doesn't show which other numbers are taken there
            to = merging.apart({thing: n for n, thing in base.items()}, mine, theirs, lambda _: (taken.add(n := max(taken) + 1), n)[1])
            if key == "repute.fac":  # a list, so a number that is free now would be a faction without a name
                to = {thing: n for n, thing in enumerate(sorted(to, key=to.get))}
            self.things[key] = {number: thing for thing, number in to.items()}
            for side, there in ((self.mine, mine), (self.theirs, theirs)):
                new = {n: to[thing] for n, thing in there.items() if to[thing] != n}
                side[key] = moved(key, side[key], new)
                if new:
                    self.follows(key, side, new)
            if before is not None:  # what neither of them has any more would only stand in the way
                self.bases[key] = moved(key, before, {n: to.get(thing) for n, thing in base.items()})

    def things_in(self, key, data):
        known = self.known.get(mark_of(key, data), {}) if data is not None else {}
        return {n: known.get(str(n), thing) for n, thing in things_in(key, data, {}).items()}

    def follows(self, key, side, new):
        """What points to these numbers goes along. new: {old: new}"""
        table = key.removeprefix(HAK).removesuffix(".2da")
        follow(side, "factions" if key == "repute.fac" else table, new)
        if key in (WORDS, "repute.fac"):
            return
        self.said.append(f"Both of you added to {table}. {'Your' if side is self.mine else 'Their'} row{'s' * (len(new) > 1)} {', '.join(f'{old} is {now} now' for old, now in sorted(new.items())[:6])}{' ...' if len(new) > 6 else ''}, and all that points there goes along")
        numbers = re.compile(rf"\b(?:{'|'.join(map(str, new))})\b") if max(new) > 99 else None
        if numbers and (hits := [name for name, data in side.items() if name.endswith(".nss") and numbers.search(filenames.bare(filenames.code_of(data)))]):
            self.said.append(f"LOOK, a script may mean such a number: {takeover.few(sorted(hits))}")

    def tags(self):
        """A door leads to a door or a waypoint by its tag. If both made a new one with the same tag, the way would lead to the first of the two that the game finds"""
        gits = [{key: ways(data) for key, data in side.items() if key.endswith(".git")} for side in (self.mine, self.theirs)]
        all_ = [{one for some in side.values() for tag, to, _ in some for one in (tag, to)} for side in gits]
        led = {to for side in gits for some in side.values() for _, to, _ in some}
        places = [places_in(side, marks, {tag: row for tag, row in known.items() if tag in there}, led) for side, marks, known, there in zip((self.mine, self.theirs), (self.ours, self.others), (self.held.places, self.pack.about.get("places", {})), all_)]
        one = {}  # {place: the name that both use for it}, where both know it from the same area
        for key in gits[0].keys() & gits[1].keys():
            old, met = {tag for tag, _, _ in ways(self.before(key))}, [{(tag, what) for tag, _, what in side[key]} for side in gits]
            for tag in {tag for tag, _ in met[0]} & {tag for tag, _ in met[1]} & places[0].keys() & places[1].keys():
                if (a := places[0][tag][0]) != (b := places[1][tag][0]) and (tag in old or any(one == tag for one, _ in met[0] & met[1])):
                    one |= {a: min(a, b), b: min(a, b)}
        which = [{tag: one.get(place, place) for tag, (place, _) in side.items()} for side in places]
        first, taken = {one.get(place, place): tag for side in places[::-1] for place, tag in side.values()}, all_[0] | all_[1]
        def free(place):  # as with the names of files it depends on the thing, and not on who came first
            taken.add(new := next(name for n in range(900) if (name := f"{first[place][:28]}_{(int(place, 16) + n) % 900 + 100}") not in taken))
            return new
        to = merging.apart(first, *which, free)
        self.places = {tag: [place, first[place]] for place, tag in to.items()}
        for side, git, there in zip((self.mine, self.theirs), gits, which):
            new = {tag: to[place] for tag, place in there.items() if to[place] != tag}
            for key in [key for key, some in git.items() if any(tag in new or to in new for tag, to, _ in some)]:
                fields, kind = load_gff(side[key])
                for way in (way for part in ("Door List", "WaypointList") for way in fields.get(part, ())):
                    way.update({name: gff.CExoString(new[tag]) for name in ("Tag", "LinkedTo") if (tag := tag_of(way, name)) in new})
                side[key] = packed(fields, kind)
            for tag, now in sorted(new.items()):
                self.said.append(f"Both of you made a way to something with the tag {tag}. {'Yours' if side is self.mine else 'Theirs'} is {now} from now on, and the doors follow")
                if hits := [name for name, data in side.items() if name.endswith(".nss") and f'"{tag}"' in filenames.code_of(data).lower()]:
                    self.said.append(f"LOOK, a script names the tag {tag}: {takeover.few(sorted(hits))}")

    # ---- all of it ---------------------------------------------------------------------------------------------------------------------------
    def filled(self, key, base, theirs):
        """A part of a module doesn't say anything about the rest: what it leaves out is as it was"""
        if self.whole or base is None:
            return theirs
        if key == WORDS:
            return packed_json({**json.loads(base), **json.loads(theirs)})
        if key.startswith(HAK) and key.endswith(".2da"):
            was, now = json.loads(base), json.loads(theirs)
            return packed_json({**now, "rows": {**was["rows"], **now["rows"]}})
        if key == "module.jrl":
            (was, _), (now, kind) = load_gff(base), load_gff(theirs)
            tags = {str(one.get("Tag", "")).lower() for one in now.get("Categories", ())}
            now["Categories"] = gff.List([*now.get("Categories", ()), *(one for one in was.get("Categories", ()) if str(one.get("Tag", "")).lower() not in tags)])
            return packed(now, kind)
        return theirs

    def one(self, key):
        """What becomes of one file that both have"""
        mine, theirs, base = self.mine[key], self.theirs[key], self.before(key)
        theirs = self.filled(key, base, theirs)
        if mark_of(key, mine) == mark_of(key, theirs):
            return merging.Same(mine, [], [])
        if base is not None and mark_of(key, base) == mark_of(key, theirs):
            return merging.Same(mine, [], [])
        if base is not None and mark_of(key, base) == mark_of(key, mine):
            news = merging.merged(key, mine, mine, theirs).news if key[-4:] in (".git", ".dlg", ".jrl") else []
            return merging.Same(theirs, [], news)
        choose = lambda clash: self.choose(key, clash)
        if key == WORDS or key.startswith(HAK) and key.endswith(".2da"):
            return tables(key, base, mine, theirs, choose)
        if key.startswith(HAK) or kind_of(key) not in (*release.GFFS, "nss", "jrl", "fac"):
            clash = merging.Clash("", "all of it", f"{len(mine)} bytes", f"{len(theirs)} bytes")
            return merging.Same(theirs if choose(clash) == THEIRS else mine, [clash], [])
        try:
            came = merging.merged(key, base, mine, theirs, choose)
            return came._replace(data=in_place(came.data)) if key == "repute.fac" else came
        except (KeyError, ValueError, TypeError, IndexError):  # out of shape: one of the two, whole
            clash = merging.Clash("", "all of it, for it can't be taken apart", "yours", "theirs")
            return merging.Same(theirs if choose(clash) == THEIRS else mine, [clash], [])

    def taken(self):
        if self.whole and not self.project:
            self.said.append("LOOK, this pack comes from another module than the one that is open, not from a copy of it")
        if not self.project:
            self.theirs.pop("module.ifo", None)
        self.same_things()
        self.two_things()
        self.numbers()
        self.tags()
        out, gone = dict(self.mine), []
        for key in sorted(self.theirs):
            if key.endswith(".ncs"):
                continue
            if key not in self.mine:
                if self.ours.get(key, [""])[0] == GONE and self.others[key][0] in self.ours[key]:
                    continue  # we have taken it away, and they didn't touch it since
                if self.ours.get(key, [""])[0] == GONE and self.met(key):
                    clash = merging.Clash("", "gone on one side, changed on the other", "gone", "changed")
                    self.clashes.append((key, clash))
                    if self.choose(key, clash) == MINE:
                        continue
                out[key] = self.theirs[key]
                self.news.append((key, "new", []))
                continue
            came = self.one(key)
            self.clashes += [(key, clash) for clash in came.clashes]
            if mark_of(key, came.data) != mark_of(key, self.mine[key]):
                out[key] = came.data
                both = mark_of(key, came.data) != mark_of(key, self.filled(key, self.before(key), self.theirs[key]))
                self.news.append((key, "both" if both else "changed", [one for one in came.news if one[0] == THEIRS]))
        for key, row in self.others.items():
            if key not in self.theirs and row[:1] == [GONE] and self.whole and self.project and key in self.mine and key not in ALONE and not key.endswith(".ncs") and self.met(key):
                if self.ours[key][0] in row:
                    gone.append(key)
                    self.news.append((key, "gone", []))
                else:
                    clash = merging.Clash("", "gone on one side, changed on the other", "changed", "gone")
                    self.clashes.append((key, clash))
                    if self.choose(key, clash) == THEIRS:
                        gone.append(key)
        for key in gone:
            out.pop(key, None)
            if key.endswith(".nss"):
                out.pop(key[:-4] + ".ncs", None)
        if "module.ifo" in out:
            out["module.ifo"] = with_areas(out["module.ifo"], [key[:-4] for key in out if key.endswith(".are")])
        loose = self.scripts(out)
        has = self.state.items
        now = {key: data for key, data in out.items() if key not in has or has[key] != data and mark_of(key, has[key]) != mark_of(key, data)}  # the toolset writes the same in other bytes than we do
        gone = sorted({*self.state.items} - {*out})
        marks, things = {}, {mark_of(key, out[key]): {str(n): some[n] for n in rows_in(key, out[key]) if n in some} for key, some in self.things.items() if key in out}
        for key, data in out.items():
            sides = [self.ours.get(key, ()), self.others.get(key, ()) if key not in self.some | self.open else ()]  # theirs doesn't count as known while a question about it is open: so it comes again
            first = min(filter(None, map(born, sides if key not in self.things else ())), default="")  # by it a thing is known again. If one of them has older copies of it, both agree on one of the two
            marks[key] = [mark := mark_of(key, data), *(one for one in dict.fromkeys([*sides[0], *sides[1]]) if one not in (mark, first)), *({first} - {"", mark})]
        return Taken(now, gone, self.clashes, self.news, list(dict.fromkeys(self.said)), loose, self.names, marks, things, self.places, {**{key: old for key, old in self.pack.about.get("was", {}).items() if key in out}, **self.was})

    def scripts(self, out):
        """The compiled form of each script comes from the side whose text it has, with all that it includes. Else it is compiled anew -> those"""
        text = lambda side: {key[:-4]: footprint.bare(data).split() for key, data in side.items() if key.endswith(".nss")}
        now, mine, theirs, loose = text(out), text(self.mine), text(self.theirs), []
        codes = {stem: filenames.bare(filenames.code_of(out[f"{stem}.nss"])) for stem in now}
        parts = {stem: {one.lower() for one in re.findall(r'#include\s+"([^"]+)"', code)} & now.keys() for stem, code in codes.items()}

        def all_of(stem, met):
            for one in {stem} - met:
                met.add(one)
                for part_ in parts[one]:
                    all_of(part_, met)
            return met
        for key, data in self.theirs.items():
            if key.endswith(".ncs") and f"{key[:-4]}.nss" not in out and key not in out and (f"{key[:-4]}.nss" not in self.theirs):
                out[key] = data
        for stem in now:
            if not ENTRY_POINT.search(codes[stem]):
                continue
            needs = all_of(stem, set())
            side = next((held for texts, held in ((mine, self.mine), (theirs, self.theirs)) if f"{stem}.ncs" in held and f"{stem}.nss" not in self.anew and all(texts.get(one) == now[one] for one in needs)), None)
            if side:
                out[f"{stem}.ncs"] = side[f"{stem}.ncs"]
            elif any(mine.get(one) != now[one] for one in needs) or f"{stem}.nss" in self.anew:
                out.pop(f"{stem}.ncs", None)
                loose.append(stem)
        return sorted(loose)


class Written(NamedTuple):
    """What a Taken is as files"""
    files: dict   # {name: bytes} for the module
    gone: list    # names that go out of it
    haks: dict    # {hak: {file: bytes}}
    talk: object  # the owntext.Talk to save, or None
    loose: dict   # {script: its code}, to be compiled


def written(state, came, talk="", pack=None, hak="my_things"):
    """Everything ready to be written, nothing is yet. talk: the .tlk of the module, hak: the one for what has no place yet"""
    after = {key: data for key, data in ({**state.items, **came.items}).items() if key not in came.gone}
    module, haks, texts = {}, {}, None
    for key, data in came.items.items():
        if key == WORDS:
            texts = with_texts(owntext.Talk(talk, hak), json.loads(data))
        elif key.startswith(HAK):
            name = key[len(HAK):]
            theirs = pack.about.get("where", {}).get(name) if pack else None
            into = state.where.get(name) or (theirs if theirs and theirs not in (*pack.about.get("others", ()), *state.others) and may_be_ours(theirs) else hak)
            haks.setdefault(into, {})[name] = table_with(data, rulebook.Shelf(state.others).table(name[:-4])) if name.endswith(".2da") else data
        elif key.endswith((".are", ".git")):
            if key[:-4] + ".are" in after and key[:-4] + ".git" in after:
                module |= whole.area_files(after, key[:-4], whole.finder(after, tuple(state.haks)))
        else:
            module[key] = data
    gone = [key for key in came.gone if "/" not in key and key != WORDS]
    gone += [f"{key[:-4]}.gic" for key in gone if key.endswith(".git")]
    return Written(module, gone, haks, texts, {stem: filenames.code_of(module.pop(f"{stem}.nss", None) or after[f"{stem}.nss"]) for stem in came.loose})


def may_be_ours(hak):
    """Whether a hak of this name can be written: nobody has it, or it was made here"""
    with contextlib.suppress(ValueError, OSError):
        return not hakbox.hak_path(hak).is_file() or hakbox.ours(hakbox.hak_path(hak))
    return False


def with_texts(talk, texts):
    """A Talk in which each of these texts has the number that it was given"""
    own = next((n for n, one in enumerate(talk.texts) if str(one) == owntext.MARK), len(talk.texts))
    for number, words in sorted((int(n) - owntext.FIRST, words) for n, words in texts.items()):
        if number <= own:
            raise ValueError(f"Their text {words[:40]!r} has a number that a .tlk of somebody else has here: both of you should use the same .tlk before you put your work together. Nothing was changed.")
        while len(talk.texts) <= number:
            talk.texts.append(tlk.Entry(""))
        if str(talk.texts[number]) != words:
            talk.texts[number], talk.changed = tlk.Entry(words), True
    return talk


def with_areas(data, areas):
    """The settings of a module with exactly these areas in its list"""
    fields, kind = load_gff(data)
    there = [one for one in fields.get("Mod_Area_list", ()) if str(one["Area_Name"]).lower() in areas]
    known = {str(one["Area_Name"]).lower() for one in there}
    fields["Mod_Area_list"] = gff.List([*there, *(gff.Struct(6, Area_Name=gff.ResRef(area)) for area in sorted({*areas} - known))])
    return packed(fields, kind)


def moved(key, data, new):
    """A table, the texts or the factions with other numbers. new: {old: new, or None: it goes}"""
    if key != "repute.fac":
        held = json.loads(data)
        rows = {str(to): row for n, row in (held if key == WORDS else held["rows"]).items() if (to := new.get(int(n), int(n))) is not None}
        return packed_json(rows if key == WORDS else {**held, "rows": rows})
    fields, kind = load_gff(data)
    fields["FactionList"] = gff.List([gff.Struct(to, **one) for n, one in enumerate(fields["FactionList"]) if (to := new.get(n, n)) is not None])
    number = lambda one, name: gff.Dword(new.get(int(one.get(name, 0xFFFFFFFF)), int(one.get(name, 0xFFFFFFFF))) or 0)
    for one in fields["FactionList"]:
        one["FactionParentID"] = number(one, "FactionParentID")
    for one in fields.get("RepList", ()):
        one["FactionID1"], one["FactionID2"] = number(one, "FactionID1"), number(one, "FactionID2")
    return in_place(packed(fields, kind))


def in_place(data):
    """The factions, each at the place in the list that is its number: there it is looked for. Their struct says it, whatever order they have"""
    fields, kind = load_gff(data)
    there = {one.struct_id: one for one in fields["FactionList"] if str(one.get("FactionName", ""))}
    blank = lambda n: gff.Struct(n, FactionName=gff.CExoString(""), FactionParentID=gff.Dword(0xFFFFFFFF), FactionGlobal=gff.Word(0))
    fields["FactionList"] = gff.List([there.get(n) or blank(n) for n in range(max(there, default=-1) + 1)])
    return packed(fields, kind)


def follow(side, table, new):
    """Everything in side that points to a row of a table, a text or a faction gets its new number. new: {old: new}"""
    def number(value, back=0):
        return type(value)(new[int(value) - back] + back) if int(value) - back in new else value
    for key, data in side.items():
        if key.startswith(HAK) and key.endswith(".2da"):
            held = json.loads(data)
            to = {column for column, (other, _) in links_of(key[len(HAK):-4]).items() if other == table}
            back = {column: at for column, (_, at) in links_of(key[len(HAK):-4]).items()}
            for row in held["rows"].values():
                for column, cell in row.items():
                    if table == WORDS and re.fullmatch(r"\d{8}", cell) or column in to and re.fullmatch(r"\d+", cell):
                        row[column] = str(number(int(cell), back.get(column, 0) if table != WORDS else 0))
            side[key] = packed_json(held)
        elif data[4:8] == b"V3.2":
            fields, kind = load_gff(data)
            if pointed(fields, table, number, KINDS.get(kind_of(key)), ""):
                side[key] = packed(fields, kind)


def pointed(fields, table, number, look, within):
    """Changes the numbers in the fields of a file -> whether there were any. look: the table for the look of a blueprint of this kind"""
    hit = False
    for key, value in fields.items():
        new = value
        if isinstance(value, dict):
            hit |= pointed(value, table, number, look, key)
        elif isinstance(value, list):
            for one in value:
                if isinstance(one, dict):
                    hit |= pointed(one, table, number, None, key)
        elif isinstance(value, gff.CExoLocString):
            if table == WORDS and value.strref >= owntext.FIRST and value.strref != 0xFFFFFFFF:
                new = gff.CExoLocString(gff.Dword(number(int(value.strref))), value.entries)
        elif isinstance(value, int):
            own = release.ROW.get(key) or (key == "Appearance" and ({"Placeable List": "placeables", "Door List": "doortypes"}.get(within) or look)) or (key == "GenericType" and "genericdoors")
            if own == table or table == "factions" and key in takeover.FACTION:
                new = number(value)
        if new is not value and new != value:
            fields[key], hit = new, True
    return hit


def tables(key, base, mine, theirs, choose):
    """Rows of a table, or texts: cell by cell"""
    read = lambda data: {} if data is None else json.loads(data)
    b, m, t = map(read, (base, mine, theirs))
    merge = merging.Merge(choose)
    if key == WORDS:
        out = {n: value for n in sorted({*m, *t}, key=int) if (value := merge.values(b.get(n, merging.NONE), m.get(n, merging.NONE), t.get(n, merging.NONE), f"text {n}", "")) is not merging.NONE}
        return merging.Same(packed_json(out), merge.clashes, merge.news)
    rows, none = {}, merging.NONE
    for n in sorted({*m["rows"], *t["rows"]}, key=int):
        was, one, other = (side.get("rows", {}).get(n) for side in (b, m, t))
        if one is None or other is None:
            stays = other if one is None else one
            if was is None or was != stays:
                rows[n] = stays
            continue
        rows[n] = {name: value for name in sorted({*one, *other}) if (value := merge.values((was or {}).get(name, none), one.get(name, none), other.get(name, none), name, f"row {n}")) is not none}
    return merging.Same(packed_json({"columns": list(dict.fromkeys([*b.get("columns", ()), *sorted({*m["columns"], *t["columns"]})])), "rows": rows}), merge.clashes, merge.news)
