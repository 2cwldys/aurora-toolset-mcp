"""The judge of the true test: a module that was written here is opened in a toolset and saved there, and this says what is different afterwards. It is as strict as can be: each field, its type, every bit of a
number, every letter of a text. What a toolset may change stands in MAY, one line for each, with the reason and with how it is known. Everything else is a finding. It only reads: others run the toolsets.

    runtime\\python.exe aurora_mcp\\roundtrip.py BEFORE.mod AFTER.mod [--toolset aurora|moonglow] [--json] [--most 12]
    runtime\\python.exe aurora_mcp\\roundtrip.py MODULE.mod        a copy of it goes round here, without any toolset: see around()

Exit code: 0 if there is nothing but allowed changes, 1 if there is more, 2 if one of them can't be read. Programs call compared(before, after, toolset) or around(module), and told(result) says it in words.
digests.py tells people what is in a file, and rounds its numbers for that. This one rounds nothing. What is no difference at all stands in NOTHING, with the reason: how a file is laid out is no matter."""
import argparse
import difflib
import functools
import itertools
import json
import math
import re
import shutil
import struct
import sys
import tempfile
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  must come before nwn.environ is used
from nwn.environ import get_codepage
from nwn.res import RESTYPE_MAP

import gfftree
from module_check import LISTS as THINGS
from module_check import packed

# What a toolset may change, under its name in editors.py. (which files, which path in them, which kind of KINDS, why, how it is known, only if). In a path * is any name, [*] any number and ** any way down.
# How it is known: "FILE: words that stand there", or the day of the run in which it was seen. "" if nobody has seen it yet: what such a rule lets pass is told under a heading of its own.
# Only if: a key of ONLY, or how far apart two numbers with decimals may be, such as 0.001. A new rule after a real run is one line here, and needs no other change.
SEEN = "a run on 2026-12-26: the toolset v89.8193.37-17 opened, changed, built and saved a module that was made on files alone"
MAY = {
    "aurora": [
        ("*.are", "*", "field new", "it adds fields that were never written, with a 0", "docs/PITFALLS.md: when the toolset saves an area, it adds fields such as `SunFogAmount` with a 0", "a 0"),
        ("*.are", "Version", "value", "a number that the toolset keeps for itself", 'aurora_mcp/growing.py: if name in ("Version", "ID", "Creator_ID")'),
        ("*.are", "ID", "value", "a number that the toolset keeps for itself", 'aurora_mcp/growing.py: if name in ("Version", "ID", "Creator_ID")'),
        ("*.are", "Creator_ID", "value", "a number that the toolset keeps for itself", 'aurora_mcp/growing.py: if name in ("Version", "ID", "Creator_ID")'),
        ("*.ut?", "*", "field new", "it fills in fields that were missing", "aurora_mcp/takeover.py: the toolset fills in fields that were missing", "nothing in it"),
        ("*.git", "*[*]/*", "field new", "it adds fields to what stands in an area", "aurora_mcp/changes.py: The toolset adds others when it saves, and nobody sees those", "nothing in it"),
        ("*.utc", "x*", "field new", "a part of a body stands there twice, once for numbers beyond 255", "aurora_mcp/digests.py: the newest game writes the parts of a body twice", "the same without x"),
        ("*.uti", "x*", "field new", "a look stands there twice, once for numbers beyond 255", "aurora_mcp/modelbox.py: once the toolset has saved it, a look stands there twice", "the same without x"),
        ("*.git", "**/x*", "field new", "a look stands there twice, once for numbers beyond 255", "aurora_mcp/digests.py: the newest game writes the parts of a body twice", "the same without x"),
        ("*.git", "Creature List[*]/Comment", "field gone", "what its maker wrote about somebody stands in the .gic beside it, and in here only until the area is saved once more", SEEN),
        ("*.git", "StoreList[*]/StoreList", "order", "each page of a shop is known by its number, and the toolset writes them in an order of its own", SEEN),
        ("*.utc", "SkillList[*]", "entry new", "a rank for each skill that came into the game since", SEEN, "a rank of 0"),
        ("*.utc", "Wings", "field gone", "there are more than 255 wings by now, so the number stands in Wings_New", SEEN, "the newer one says it"),
        ("*.utc", "Tail", "field gone", "there are more than 255 tails by now, so the number stands in Tail_New", SEEN, "the newer one says it"),
        ("*.utc", "FeatList", "order", "once its window is closed it lists the feats by the names that it shows for them", SEEN),
        ("*.git", "**/FeatList", "order", "once its window is closed it lists the feats by the names that it shows for them", SEEN),
        ("*.uti", "PropertiesList", "order", "once its window is closed it lists what an item can do by the names that it shows for that", SEEN),
        ("*.git", "**/PropertiesList", "order", "once its window is closed it lists what an item can do by the names that it shows for that", SEEN),
        ("*palcus.itp", "", "file new", "it lists the user's own blueprints itself", "aurora_mcp/aurora_mcp.py: the toolset keeps the lists of its palettes itself"),
        ("*palcus.itp", "**[*]", "entry new", "it lists the user's own blueprints itself", "aurora_mcp/aurora_mcp.py: the toolset keeps the lists of its palettes itself"),
        ("*palcus.itp", "**/LIST", "field new", "a folder of the palette that was empty has something in it", "aurora_mcp/aurora_mcp.py: the toolset keeps the lists of its palettes itself"),
    ],
    "moonglow": [],  # nobody has seen it save one of ours yet
    "any": [],  # whoever saved it
}
FORM = "aurora_mcp/whole.py: field by field as the toolset itself saves it"
OURS = [  # what our own editor brings into the form of today when it writes an area of an older module, beside what the Aurora toolset does then. No value of anybody's gets lost by it
    ("*.git", "**/Wings", "field gone", "there are more than 255 wings by now, so the number stands in Wings_New", FORM, "the newer one says it"),
    ("*.git", "**/Tail", "field gone", "there are more than 255 tails by now, so the number stands in Tail_New", FORM, "the newer one says it"),
    ("*.git", "**/GenericType", "field gone", "there are more than 255 doors by now, so the number stands in GenericType_New", FORM, "the newer one says it"),
    *(("*.git", f"**/{name}_New", "field new", f"there are more than 255 {many} by now, so the number stands here", FORM, "the older one said it") for name, many in (("Wings", "wings"), ("Tail", "tails"), ("GenericType", "doors"))),
    ("*.git", "**/SkillList[*]", "entry new", "a rank for each skill that came into the game since", FORM, "a rank of 0"),
    ("*.git", "*[*]/Comment", "field gone", "what its maker wrote about a thing stands in the .gic beside it", FORM, "it was empty"),
    ("*.gic", "Encounter List[*]/Comment", "field gone", "nobody can write anything about an encounter that stands in an area", FORM, "it was empty"),
    ("*.are", "FogClipDist", "field new", "fields that older toolsets didn't have, as a new area has them", FORM, "as in a new one"),
    *(("*.git", f"**/{name}", "field new", "fields that older toolsets didn't have, as a new thing has them", FORM, "as in a new one") for name in ("Cursed", "ArmorPart_Robe", "IdentifyPrice", "MaxBuyPrice", "StoreGold", "TrapDetectable")),
]
USUAL = {"FogClipDist": 45, "Cursed": 0, "ArmorPart_Robe": 0, "IdentifyPrice": 100, "MaxBuyPrice": -1, "StoreGold": -1, "TrapDetectable": 1}
# What is no difference, for nobody who opens the file can tell: what it is, and why. So it is no finding. Of an archive it is only named, and a file with nothing else in it counts as "written anew".
NOTHING = {
    # of an archive
    "the day on which it was saved": "whoever writes an archive puts the day into it, and nobody asks for it",
    "the order of its files": "each is found by its name",
    "the numbers of its files": "each is found by its name. The Aurora toolset counts them, and the library nwn writes a 0 for each",
    "the order of its parts": "its first bytes say where each lies. The Aurora toolset puts the list of the files before them, and the library nwn puts it behind",
    "what stands behind the name of a file": "a name ends at the first 0. In no module of the game anything stands behind it",
    # of an area, a blueprint and all others of that kind
    "the order of the fields of a struct": "each is found by its name",
    "the order of the languages of a text": "each is found by its number",
    "what stands behind the name of a field": "a name ends at the first 0. In no module of the game anything stands behind it",
    "what stands beside a small number": "a number of one or two bytes has a place for four, and only its own are read",
    "where something lies in it": "whatever leads there says where",
    "what nothing leads to": "nobody ever gets there",
}


ONLY = {  # (what is stored in the field afterwards, what is stored in the one beside it, see holds(), the Finding) -> whether the rule holds. (None, None) for a field that isn't there
    "": lambda its, other, one: True,
    "a 0": lambda its, other, one: its[0] in SIZES and its[1] == 0,
    "nothing in it": lambda its, other, one: its[1] in (0, b"", (), SILENT),
    "the same without x": lambda its, other, one: its[0] in SIZES and other[0] in SIZES and its[1] == other[1],
    "a rank of 0": lambda its, other, one: str(one.after) == "Rank 0",
    "the newer one says it": lambda its, other, one: other[0] in SIZES and other[1] == one.before,
    "the older one said it": lambda its, other, one: True,  # and if it said something else, that one is told as gone
    "it was empty": lambda its, other, one: one.before == "",
    "as in a new one": lambda its, other, one: one.after == USUAL[one.path.rpartition("/")[2]],
}
STUCK, LOST, CHANGED, NEW, ORDER = "stuck", "lost", "changed", "new", "order"
HEADINGS = {STUCK: "DIDN'T GO ROUND", LOST: "LOST", CHANGED: "CHANGED", NEW: "NEW", ORDER: "IN ANOTHER ORDER"}
KINDS = {  # each kind of difference, and under which heading it is told. The most important ones come first
    "stuck": STUCK,  # only around() has it: our own editor can't do anything with it
    "file broken": LOST, "file gone": LOST, "file new": NEW, "header": CHANGED, "file name": CHANGED,  # header: the type or the version in the first bytes
    "entry gone": LOST, "entry new": NEW, "order": ORDER,  # of a list
    "field gone": LOST, "field new": NEW, "type": CHANGED, "struct id": CHANGED,
    "language gone": LOST, "language new": NEW, "language": CHANGED, "text number": CHANGED, "text size": CHANGED, "letters": LOST,  # letters: a text only lost letters that the code page lacks
    "value": CHANGED, "decimals": CHANGED, "raw bytes": CHANGED,
    "line gone": LOST, "line new": NEW, "line": CHANGED, "compiled": CHANGED,  # of scripts
    "row gone": LOST, "row new": NEW, "column gone": LOST, "column new": NEW, "cell": CHANGED,  # of tables
    "bytes": CHANGED, "line ends": CHANGED, "spaces": CHANGED,
}
ARCHIVE = "(the archive)"  # what stands in the module's own header, beside its files
BY_PLACE = {"Tile_List": "which square it is", "SkillList": "which skill it is"}  # the place says so. What is another one at its place didn't move, it changed
COUNTS = {**BY_PLACE, "Mod_HakList": "which hak wins", "EntryList": "which line others lead to", "ReplyList": "which line others lead to", "FactionList": "which faction creatures belong to",
          "Geometry": "how the outline runs", "LvlStatList": "which level came first"}  # where the order says something, and what
NAMES = ("Tag", "TemplateResRef", "EquippedRes", "InventoryRes", "ResRef", "RESREF", "Area_Name", "Mod_Hak", "Name", "NAME", "LocName", "LocalizedName", "FirstName", "FactionName", "Text", "Category")
KNOWN_BY = {*NAMES, "LastName", "STRREF", "X", "Y", "XPosition", "YPosition", "PointX", "PointY", "Feat", "Class", "Spell", "Index", "ID", "PropertyName", "FactionID1", "FactionID2"}  # what an entry is, and where
TYPES = ("Byte", "Char", "Word", "Short", "Dword", "Int", "Dword64", "Int64", "Float", "Double", "CExoString", "ResRef", "CExoLocString", "VOID", "Struct", "List")  # by their number in a file
FLOAT, DOUBLE, TEXT, RESREF, SPOKEN, RAW, STRUCT, LIST = range(8, 16)
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, FLOAT: 4, DOUBLE: 8}  # bytes of the types that are numbers
MASKS = {kind: 256**size - 1 for kind, size in SIZES.items() if size <= 4}  # these stand in the field itself, and what is beyond them means nothing
SIGNED = {1, 3, 5, 7}
NOBODY = 0xFFFFFFFF  # the number of a text that has none
SILENT = NOBODY, (), 0  # a text in no language: see spoken() in tree()
TONGUES = {0: "English", 1: "French", 2: "German", 3: "Italian", 4: "Spanish", 5: "Polish", 128: "Korean", 129: "Chinese (traditional)", 130: "Chinese (simplified)", 131: "Japanese"}
MOST, LONG, FEW, MANY = 12, 60, 3, 12  # lines under a heading, letters of a text, names in a line, and fields in one
FEW_PAIRS = 2500  # so many entries can be compared with each other. With more, only those that have something rare in common
NUMBER, COUNTED = re.compile(r"\[\d+\]"), re.compile(r"^(line|row) \d+")
PLAIN = re.compile(rb"([\x00-\x3e\x40-\x7f])")  # a letter that every code page has. Not "?", which stands for those that one lacks
CELL = re.compile(rb'"[^"]*"?|[^\s"]+')


class Rule(NamedTuple):
    """One line of MAY"""
    files: str
    path: str
    kind: str
    why: str
    seen: str = ""
    only: object = ""


class Finding(NamedTuple):
    file: str              # "castle.git", in small letters, or ARCHIVE
    path: str              # "Creature List[3]/Equip_ItemList[1]/Tag", with the numbers of before, or those of afterwards for what is new. "" for the file itself
    kind: str              # one of KINDS
    before: object = None  # a number, a text, or Words. None if there was nothing
    after: object = None
    part: str = ""         # of a text: "German, female"
    note: str = ""         # what else there is to say, such as how large the difference is
    named: str = ""        # the tag or the name of what it belongs to
    apart: float | None = None  # how far two numbers with decimals are apart
    rule: Rule | None = None  # the one that allows it

    @property
    def heading(self):
        """A text that is empty now is lost, too"""
        return LOST if self.kind in ("value", "language") and self.before and self.after == "" else KINDS[self.kind]


class Result(NamedTuple):
    findings: list  # each difference, also the allowed ones
    toolset: str
    before: int     # files
    after: int
    same: int       # of these, byte for byte
    anew: int       # of these, written anew with the same in them
    nothing: tuple = ()  # what is different about the archive and says nothing: names in NOTHING

    @property
    def left(self):
        """What no rule allows"""
        return [one for one in self.findings if not one.rule]

    @property
    def allowed(self):
        return [one for one in self.findings if one.rule and one.rule.seen]

    @property
    def unconfirmed(self):
        """What only rules let pass that nobody has confirmed yet"""
        return [one for one in self.findings if one.rule and not one.rule.seen]

    @property
    def fine(self):
        return not self.left

    @property
    def verdict(self):
        many = Counter(one.heading for one in self.left)
        parts = {STUCK: f"{counted(many[STUCK], 'thing')} didn't go round", LOST: f"{counted(many[LOST], 'thing')} {'is' if many[LOST] == 1 else 'are'} lost", CHANGED: f"{many[CHANGED]:,} changed",
                 NEW: f"{many[NEW]:,} new", ORDER: f"{counted(many[ORDER], 'list')} {'has' if many[ORDER] == 1 else 'have'} another order"}
        out = [", ".join(words for heading, words in parts.items() if many[heading]) or "Nothing was lost or changed"]
        out += [counted(len(self.allowed), "allowed change")] * bool(self.allowed) + [f"{len(self.unconfirmed):,} more let pass by rules that nobody has confirmed yet"] * bool(self.unconfirmed)
        return f"{'. '.join(out)}."

    def data(self):
        """All of it for programs"""
        many = Counter(one.heading for one in self.left)
        return {"verdict": self.verdict, "fine": self.fine, "toolset": self.toolset, **{one: many[one] for one in HEADINGS}, "allowed": len(self.allowed), "unconfirmed": len(self.unconfirmed),
                "files": {"before": self.before, "after": self.after, "same": self.same, "anew": self.anew}, "nothing": {name: NOTHING[name] for name in self.nothing},
                "findings": [{**one._asdict(), "heading": one.heading, "allowed": bool(one.rule), "rule": one.rule and one.rule._asdict()} for one in self.findings]}


class Broken(ValueError):
    """What can't be read, and why"""


class Words(str):
    """What is said of something that is neither a number nor a text"""


class Struct:
    """Its number, and {the name of a field: (its type, its value as it is stored)}. Two that hold the same are one object, in both versions of a file: so nobody has to look into what is equal"""
    __slots__ = "number", "fields"

    def __init__(self, number, fields):
        self.number, self.fields = number, fields


# ---- reading -----------------------------------------------------------------------------------
def again(name, known):
    """Another name for something that is there twice: "Tag#2" """
    return name if name not in known else next(new for n in itertools.count(2) if (new := f"{name}#{n}") not in known)


def tree(data, pool):
    """The struct at the top of a file, out of its bytes. The readers that everybody else here uses are no judges: they take the last of two fields with one name, make a number out of the bits of another one, and
    stop at a language or a letter that they don't know. pool: {(a number, what a struct holds): that Struct} of all that was read so far"""
    if len(data) < 56:
        raise Broken(f"it has only {len(data)} bytes")
    parts = struct.unpack_from("<12I", data, 8)
    parts = [(at, many * size) for at, many, size in zip(parts[::2], parts[1::2], (12, 12, 16, 1, 1, 1))]
    if any(at + size > len(data) for at, size in parts):
        raise Broken("a part of it is missing")
    rows, cells, names, texts, ways, lists = (data[at:at + size] for at, size in parts)
    rows, cells = ([*struct.iter_unpack("<3I", one)] for one in (rows, cells))
    names = [names[at:at + 16].split(b"\0", 1)[0].decode("latin-1") for at in range(0, len(names), 16)]
    ways, lists = (struct.unpack(f"<{len(one) // 4}I", one[:len(one) // 4 * 4]) for one in (ways, lists))
    done = {}

    def piece(at, size):
        if at + size > len(texts):
            raise Broken("a text runs beyond its end")
        return texts[at:at + size]

    def some(numbers, at, many, first=0):
        """at: where it begins, in bytes. first: so many numbers behind that"""
        at, odd = divmod(at, 4)
        if odd or at + first + many > len(numbers):
            raise Broken("a list runs beyond its end" if not odd else "a list begins in the middle of a number")
        return numbers[at + first:at + first + many]

    def spoken(at):
        """(its number in the game's list of texts, ((language and gender, text), ...), how many bytes too many it says that it has). In all modules of the game that is right, and who goes by it gets lost else"""
        (long, number, many), first, out = struct.unpack_from("<3I", texts, at), at + 4, []
        at += 12
        for _ in range(many):
            language, size = struct.unpack_from("<2I", texts, at)
            out.append((language, piece(at + 8, size)))
            at += 8 + size
        return number, tuple(sorted(out)), long - (at - first)

    def read(n):
        if n in done:
            return done[n]
        number, first, many = rows[n]
        fields = {}
        for at in (first,) if many == 1 else some(ways, first, many) if many else ():
            kind, label, raw = cells[at]
            if kind in MASKS:
                value = raw & MASKS[kind]
            elif kind in (TEXT, RAW):
                value = piece(raw + 4, struct.unpack_from("<I", texts, raw)[0])
            elif kind == RESREF:
                value = piece(raw + 1, texts[raw])
            elif kind == LIST:
                value = tuple(map(read, some(lists, raw, lists[raw // 4], 1)))
            elif kind == STRUCT:
                value = read(raw)
            elif kind == SPOKEN:
                value = spoken(raw)
            else:
                value = int.from_bytes(piece(raw, 8), "little") if kind in SIZES else raw  # a type that nobody knows is still another one if its bytes are
            fields[again(names[label], fields)] = kind, value
        key = number, frozenset(fields.items())
        if not (one := pool.get(key)):
            one = pool[key] = Struct(number, fields)
        done[n] = one
        return one

    try:
        return read(0)
    except (IndexError, struct.error):
        raise Broken("it speaks of a part that isn't there") from None
    except RecursionError:
        raise Broken("a struct lies in itself") from None


class Archive(NamedTuple):
    files: dict    # {"castle.git": its bytes}
    head: Struct | None = None  # what is said of the module itself. None if it came as files
    spelled: dict = {}  # {"castle.git": "Castle.git"}: as it is written there
    layout: dict = {}  # {a name in NOTHING: how that is here}


def archive(data, pool):
    """A .mod, .erf or .hak out of its bytes. Two files of the same name both count, and so does one of a kind that nobody knows"""
    if len(data) < 160:
        raise Broken(f"it has only {len(data)} bytes")
    if data[4:8] != b"V1.0":
        raise Broken(f"it begins with {text(data[:8])!r}, so it is no archive of files")
    many, long, entries, words, keys, places, year, day, number = struct.unpack_from("<9I", data, 8)
    if keys + entries * 24 > len(data) or places + entries * 8 > len(data):
        raise Broken("its list of files is cut off")
    said, files, spelled, numbers, behind, starts = [], {}, {}, [], {}, [words, keys, places]
    try:
        for _ in range(many):
            language, size = struct.unpack_from("<2I", data, words)
            said.append((language, data[words + 8:words + 8 + size]))
            words += 8 + size
            if words > len(data):
                raise Broken("its description is cut off")
    except struct.error:
        raise Broken("its description is cut off") from None
    for (name, its_number, kind, unused), (at, size) in zip(struct.iter_unpack("<16sIH2s", data[keys:keys + entries * 24]), struct.iter_unpack("<2I", data[places:places + entries * 8])):
        name, _, rest = name.partition(b"\0")
        name = name.decode("latin-1") + f".{RESTYPE_MAP.get(kind, f'type{kind}')}"
        if at + size > len(data):
            raise Broken(f"{name} is cut off")
        files[mine := again(name.lower(), files)] = data[at:at + size]
        spelled[mine] = name
        numbers.append(its_number)
        if any(rest + unused):
            behind[mine] = rest + unused
        starts[3:] = [min([at, *starts[3:]])]
    head = {"type": (TEXT, data[:4]), "description": (SPOKEN, (number, tuple(sorted(said)), long - (words - starts[0]))), "reserved": (RAW, data[44:160])}
    layout = {"the day on which it was saved": (year, day), "the numbers of its files": "counted" if numbers == [*range(entries)] else {*numbers}, "what stands behind the name of a file": behind,
              "the order of its parts": sorted(range(len(starts)), key=starts.__getitem__)}
    return Archive(files, pool.setdefault((0, frozenset(head.items())), Struct(0, head)), spelled, layout)


def side(source, pool):
    """One of both, as an Archive. source: {file name: bytes}, or the path of a module"""
    if isinstance(source, Mapping):
        files = {}
        for name, data in source.items():
            files[again(name.lower(), files)] = bytes(data)
        return Archive(files)
    try:
        return archive(Path(source).read_bytes(), pool)
    except OSError as err:
        raise ValueError(f"{source} can't be opened: {err.strerror or err}") from None


def says_nothing(old, new):
    """What is different between two archives and no finding: the names of it in NOTHING"""
    orders = [[name for name in one.files if name in other.files] for one, other in ((old, new), (new, old))]
    return ("the order of its files",) * (orders[0] != orders[1]) + tuple(name for name, value in old.layout.items() if value != new.layout.get(name))


# ---- values in words ---------------------------------------------------------------------------
def text(data):
    return data.decode(get_codepage(), "backslashreplace")


def exact(kind, raw):
    return struct.unpack("<f" if kind == FLOAT else "<d", raw.to_bytes(SIZES[kind], "little"))[0]


def decimal(kind, raw):
    """A number with decimals, with as few digits as give the very same bits again"""
    value = exact(kind, raw)
    if not math.isfinite(value):
        return Words("not a number" if value != value else "endless" if value > 0 else "-endless")
    for digits in range(6, 9) if kind == FLOAT else ():
        try:
            if struct.pack("<f", short := float(f"{value:.{digits}g}")) == raw.to_bytes(4, "little"):
                return short
        except OverflowError:  # rounded up, it is more than the largest one
            continue
    return float(f"{value:.9g}") if kind == FLOAT else value


def tongue(language):
    return f"{TONGUES.get(language // 2, f'language {language // 2}')}{', female' * (language % 2)}"


def said(kind, value):
    """A value as people and programs read it: a number, a text or Words"""
    if kind in (FLOAT, DOUBLE):
        return decimal(kind, value)
    if kind in SIZES:
        return value - 256**SIZES[kind] if kind in SIGNED and value >> 8 * SIZES[kind] - 1 else value
    if kind in (TEXT, RESREF):
        return text(value)
    if kind == SPOKEN:
        return Words(", ".join([*(f'"{text(one)}" ({tongue(language)})' for language, one in value[1]), *([f"text {value[0]}"] if value[0] != NOBODY else [])]) or "no text")
    if kind == RAW:
        return Words(f"{sized(value)}: {value[:16].hex(' ')}{' ...' * (len(value) > 16)}" if value else "no bytes")
    if kind == STRUCT:
        return Words(f"a struct with {counted(len(value.fields), 'field')}")
    return Words((f"a list of {len(value)}" if value else "an empty list") if kind == LIST else f"{value:08x}")


def as_much(was, now):
    """Whether two values of different types are the very same number or text. 0.0 and -0.0 are two, and what is no number is at least itself"""
    if was[0] not in SIZES or now[0] not in SIZES:
        return {was[0], now[0]} == {TEXT, RESREF} and was[1] == now[1]
    one, other = (exact(*each) if each[0] in (FLOAT, DOUBLE) else said(*each) for each in (was, now))
    return one == other and math.copysign(1, one) == math.copysign(1, other) or one != one and other != other


def sized(data):
    return Words(counted(len(data), "byte"))


def counted(many, noun):
    """3 creatures, 1 entry of ItemList"""
    first, of, rest = noun.partition(" of ")
    return f"{many:,} {first if many == 1 else f'{first[:-1]}ies' if first.endswith('ry') else f'{first}s'}{of}{rest}"


def called(one):
    """The tag or the name of an entry, or "" """
    for name in NAMES:
        kind, value = one.fields.get(name, (0, 0))
        if value and (words := text(value) if kind in (TEXT, RESREF) else text(value[1][0][1]) if kind == SPOKEN and value[1] else ""):
            return words
    return ""


def about(one):
    """An entry in a few words: its name, or what is in it if that is little"""
    if name := called(one):
        return Words(name)
    if len(one.fields) > 4 or any(kind >= STRUCT for kind, _ in one.fields.values()):
        return said(STRUCT, one)
    return Words(", ".join(f"{name} {short(said(*value))}" for name, value in one.fields.items()) or f"nothing but its struct id, {one.number}")


def short(value):
    """A value within a sentence"""
    words = "".join(one if one.isprintable() else repr(one)[1:-1] for one in value) if isinstance(value, str) else repr(value)
    words = words if len(words) <= LONG else f"{words[:LONG]} ..."
    return f'"{words}"' if isinstance(value, str) and not isinstance(value, Words) else words


# ---- which entries of two lists are the same ones ----------------------------------------------
def ends(one, other):
    """How many are the same at the beginning of two lists, and how many at their end"""
    least = min(len(one), len(other))
    first = next((n for n in range(least) if one[n] != other[n]), least)
    return first, next((n for n in range(least - first) if one[-1 - n] != other[-1 - n]), least - first)


def nearly(one, other):
    """How much two values of the same type have in common if they are different, from 0 to 1: a place that is a hair beside, a text with another letter"""
    (kind, value), (_, its) = one, other
    if kind == FLOAT:
        return 0.9 if abs(exact(kind, value) - exact(kind, its)) < 0.05 else 0
    if kind == SPOKEN and value[1] and its[1]:
        kind, value, its = TEXT, value[1][0][1], its[1][0][1]
    if kind in (TEXT, RESREF):
        return 0.8 if value and its and sum(ends(value, its)) * 2 > max(len(value), len(its)) else 0
    return 0.5 if kind >= STRUCT else 0


def likeness(one, other, by_number=False):
    """-> (how much two entries have in common, from 0 to 1; how much of what says who they are and where, None if nothing does; how many fields are another one now, without those that only came or only went).
    Who they are and where counts as much as all the rest: most fields of two people are the same, and still they are two. by_number: the number of the struct says it, such as the slot of something worn"""
    few, many = (one.fields, other.fields) if len(one.fields) <= len(other.fields) else (other.fields, one.fields)
    known = its_known = rest = its_rest = different = 0
    for name, value in few.items():
        its = many.get(name)
        alike = 1 if its == value else nearly(value, its) if its and its[0] == value[0] else 0
        different += alike != 1
        if name in KNOWN_BY and value[1] not in (b"", SILENT):
            known, its_known = known + 1, its_known + alike
        else:
            rest, its_rest = rest + 1, its_rest + alike
    if by_number:
        known, its_known = known + 1, its_known + (one.number == other.number)
    parts = [some / of for some, of in ((its_known, known), (its_rest, rest)) if of]
    return sum(parts) / len(parts) if parts else 1.0, its_known / known if known else None, different + (one.number != other.number)


def placed(was, now):
    """The same as paired, for lists in which the place says what an entry is: each belongs to the one at its place. Two things are told otherwise. Nothing but whole entries came or went: then the others moved
    up. And only the order is another one: then None"""
    if len(was) == len(now) and Counter(was) == Counter(now):
        return None
    few, many = (was, now) if len(was) < len(now) else (now, was)
    rest = iter(range(len(many)))
    places = [*enumerate(next((n for n in rest if many[n] is one), None) for one in few)] if len(few) < len(many) else []
    if not places or places[-1][1] is None:
        return [(n, n) for n in range(len(few))]
    return places if few is was else [(new, old) for old, new in places]


def paired(was, now, by_place=False):
    """[(its number before, its number afterwards)] of the entries that two lists have in common. First those that are just the same, then the best match first. What is left over is gone or new"""
    if by_place and (places := placed(was, now)) is not None:
        return places
    first, last = ends(was, now)
    pairs = {n: n for n in range(first)} | {len(was) - n: len(now) - n for n in range(1, last + 1)}
    olds, news = range(first, len(was) - last), range(first, len(now) - last)
    if olds and news:
        if by_place:
            pairs |= {n: n for n in olds if was[n] is now[n]}
        else:  # the same ones in the same order
            for old, new, many in difflib.SequenceMatcher(None, was[first:len(was) - last], now[first:len(now) - last], autojunk=False).get_matching_blocks():
                pairs |= {first + old + n: first + new + n for n in range(many)}
        taken, waiting = {*pairs.values()}, defaultdict(deque)
        for n in news:
            if n not in taken:
                waiting[now[n]].append(n)
        for n in olds:  # and those that stand elsewhere
            if n not in pairs and waiting.get(was[n]):
                pairs[n] = waiting[was[n]].popleft()
        taken = {*pairs.values()}
        likely(was, now, pairs, [n for n in olds if n not in pairs], [n for n in news if n not in taken])
    for at, entries in enumerate((was, now)):  # equal ones can stand for each other. So they keep their order, or a list would seem to have another one
        alike = defaultdict(list)
        for pair in pairs.items():
            alike[entries[pair[at]]].append(pair)
        for some in alike.values():
            if len(some) > 1:
                pairs |= zip(sorted(old for old, _ in some), sorted(new for _, new in some))
    return sorted(pairs.items())


def likely(was, now, pairs, olds, news):
    """Adds those to pairs that have changed and are still the same ones"""
    numbers = [[one.number for one in some] for some in (was, now)]
    by_number = max(map(len, numbers)) > 1 and all(len({*some}) == len(some) for some in numbers) and any(some != [*range(len(some))] for some in numbers)  # not if they are only counted
    for n in sorted({*olds} & {*news}):  # at its place, and all that says who it is is the same: nobody else can be meant
        alike, known, _ = likeness(was[n], now[n], by_number)
        if known == 1 or alike == 1:
            pairs[n] = n
    taken = {*pairs.values()}
    olds, news = [n for n in olds if n not in pairs], [n for n in news if n not in taken]
    holders, there, every, found = defaultdict(list), {*news}, len(olds) * len(news) <= FEW_PAIRS, []
    for n in () if every else news:
        for field in now[n].fields.items():
            holders[field].append(n)
    for old in olds:
        near = news
        if not every:
            rare = Counter(n for field in was[old].fields.items() if len(others := holders.get(field, ())) <= 16 for n in others)
            near = {*(n for n, _ in rare.most_common(8)), *(there & {old})}
        for new in near:
            alike, known, different = likeness(was[old], now[new], by_number)
            if alike >= 0.6 or known == 1 or old == new and len(was) == len(now) and (alike >= 0.5 and known != 0 or different == 1):
                found.append((-alike, abs(old - new), old, new))
    for _, _, old, new in sorted(found):
        if old not in pairs and new not in taken:
            pairs[old] = new
            taken.add(new)


def moved(numbers):
    """Which of these numbers have to be taken out so that the others go up: as few as can be -> {their places}"""
    ends_with, at, before = [], [], []  # the smallest number with which a row of 1, 2, 3 ... ends, its place, and for each place the one before it
    for n, number in enumerate(numbers):
        long = bisect_left(ends_with, number)
        before.append(at[long - 1] if long else -1)
        ends_with[long:long + 1], at[long:long + 1] = [number], [n]
    stays, n = set(), at[-1] if at else -1
    while n >= 0:
        stays.add(n)
        n = before[n]
    return {*range(len(numbers))} - stays


# ---- comparing ---------------------------------------------------------------------------------
@functools.cache
def shaped(pattern):
    """The files or the paths that a rule means"""
    parts = {"**": ".*", "[*]": r"\[\d+\]", "*": r"[^/\[\]]*", "?": r"[^/\[\]]"}
    return re.compile("".join(parts.get(one) or re.escape(one) for one in re.split(r"(\*\*|\[\*\]|\*|\?)", pattern))).fullmatch


def lost_letters(was, now):
    """Whether a text only lost letters to a code page: wherever it is another one, letters beyond ASCII stood there, and now there are fewer of them, a "?" for each, or the same ones in another encoding"""
    one, other = PLAIN.split(was), PLAIN.split(now)
    return len(one) == len(other) and one[1::2] == other[1::2] and all(a == b or spoiled(a, b) for a, b in zip(one[::2], other[::2]))


def spoiled(was, now):
    letters = iter(was)
    if was.isascii() or len(now) <= len(was) and all(letter in letters for letter in now.replace(b"?", b"")):
        return not was.isascii()
    for page, other in itertools.permutations(("cp1252", "cp1250", "cp1251", "utf-8"), 2):
        try:
            if "utf-8" in (page, other) and now == was.decode(page).encode(other, "replace"):
                return True
        except UnicodeDecodeError:
            continue
    return False


def first_other(was, now):
    """The number of the first byte that is another one"""
    at = next((at for at in range(0, len(was), 4096) if was[at:at + 4096] != now[at:at + 4096]), 0)
    return at + next((n for n, (one, other) in enumerate(zip(was[at:at + 4096], now[at:at + 4096])) if one != other), min(len(was), len(now)) - at)


def table(data):
    """A .2da: (its first line, the line that says what stands for nothing, its columns, its rows), each cut into its cells. A row begins with its own number"""
    lines = [[one.strip(b'"') for one in CELL.findall(line)] for line in data.splitlines() if line.strip()]
    nothing = lines.pop(1) if len(lines) > 1 and lines[1][0].upper().startswith(b"DEFAULT:") else []
    return lines[0] if lines else [], nothing, lines[1] if len(lines) > 1 else [], lines[2:]


class Look:
    """What is different between two versions of a file"""
    def __init__(self, file, rules, found):
        self.file, self.found, self.rules = file, found, defaultdict(list)
        for rule in rules:
            if shaped(rule.files)(file):
                self.rules[rule.kind].append(rule)

    def tell(self, path, kind, before=None, after=None, beside=None, **more):
        """beside: all fields of the struct as they are afterwards"""
        one = Finding(self.file, path, kind, before, after, **more)
        self.found.append(one._replace(rule=next((rule for rule in self.rules[kind] if shaped(rule.path)(path) and self.holds(rule, one, beside)), None)) if self.rules.get(kind) else one)

    @staticmethod
    def holds(rule, one, beside):
        """Whether what a rule asks for besides is so"""
        if not isinstance(rule.only, str):
            return one.apart is not None and one.apart <= rule.only
        name, beside = one.path.rpartition("/")[2], beside or {}
        other = f"{name}_New" if one.kind == "field gone" else name[1:]
        if other not in beside and len(name) == 16:  # xArmorPart_LThigh has 17 letters, and a name has room for 16
            other = next((each for each in beside if each.startswith(other)), "")
        return ONLY[rule.only](beside.get(name, (None, None)), beside.get(other, (None, None)), one)

    def files(self, was, now):
        """Compares them as what they are"""
        kind = self.file.rpartition(".")[2].partition("#")[0]
        if was and not now:
            self.tell("", "file broken", sized(was), note="it is empty")
        elif was[4:6] == b"V3":
            self.trees(was, now)
        elif kind == "nss":
            self.script(was, now)
        elif kind == "ncs":
            self.tell("", "compiled", sized(was), sized(now), note=f"the first other one is byte {first_other(was, now)}")
        elif kind == "2da" and was[:3].upper() == b"2DA":
            self.cells(was, now)
        else:
            self.raw(was, now)

    def raw(self, was, now, note=""):
        self.tell("", "bytes", sized(was), sized(now), note=note or f"the first other one is byte {first_other(was, now)}")

    # ---- areas, blueprints and all others of that kind -----------------------------------------
    def trees(self, was, now):
        pool = {}
        try:
            old = tree(was, pool)
        except Broken as err:
            self.raw(was, now, f"it couldn't be read before either: {err}")
            return
        try:
            new = tree(now, pool)
        except Broken as err:
            self.tell("", "file broken", sized(was), sized(now), note=str(err))
            return
        for part, one, other in (("(type)", was[:4], now[:4]), ("(version)", was[4:8], now[4:8])):
            if one != other:
                self.tell(part, "header", text(one), text(other))
        self.structs("", old, new)

    def structs(self, path, was, now, named=""):
        if was is now:
            return
        if was.number != now.number:
            self.tell(path, "struct id", was.number, now.number, now.fields, named=named)
        way = f"{path}/" if path else ""
        for name, one in was.fields.items():
            if (other := now.fields.get(name)) is None:
                self.tell(way + name, "field gone", said(*one), None, now.fields, named=named)
            elif one != other:
                self.field(way + name, one, other, named, now.fields)
        for name, other in now.fields.items():
            if name not in was.fields:
                self.tell(way + name, "field new", None, said(*other), now.fields, named=named, note="there is another field with this name" if "#" in name else "")

    def field(self, path, was, now, named, beside):
        (kind, one), (its_kind, other) = was, now
        if kind != its_kind:
            types, same = [Words(TYPES[one] if one < len(TYPES) else f"type {one}") for one in (kind, its_kind)], as_much(was, now)
            self.tell(path, "type", *types, beside, named=named, note=f"{short(said(*was))} in both" if same else "")
            if not same and {kind, its_kind} == {FLOAT, DOUBLE}:
                self.decimals(path, was, now, named, beside)
            elif not same:
                self.tell(path, "value", said(*was), said(*now), beside, named=named)
        elif kind == STRUCT:
            self.structs(path, one, other, named)
        elif kind == LIST:
            self.lists(path, one, other, named)
        elif kind == SPOKEN:
            self.spoken(path, one, other, named, beside)
        elif kind in (FLOAT, DOUBLE):
            self.decimals(path, was, now, named, beside)
        elif kind == RAW:
            at = first_other(one, other)
            self.tell(path, "raw bytes", said(*was), said(*now), beside, named=named, note=f"the first other one is byte {at}")
        else:
            letters = kind in (TEXT, RESREF) and lost_letters(one, other)
            self.tell(path, "letters" if letters else "value", said(*was), said(*now), beside, named=named, note="only capital letters" if kind in (TEXT, RESREF) and one.lower() == other.lower() else "")

    def decimals(self, path, was, now, named, beside):
        one, other = exact(*was), exact(*now)
        far = abs(one - other) if math.isfinite(one) and math.isfinite(other) else None
        words = f"{far:.3g} apart" if far else "only the sign of a zero" if far == 0 else f"other bits: {was[1]:x}, {now[1]:x}"
        words += ", the smallest step there is" if far and was[0] == now[0] and abs(was[1] - now[1]) == 1 else ""
        self.tell(path, "decimals", said(*was), said(*now), beside, named=named, note=words, apart=far)

    def spoken(self, path, was, now, named, beside):
        """A text in several languages"""
        if was[0] != now[0]:
            self.tell(path, "text number", *(Words("none") if one == NOBODY else one for one in (was[0], now[0])), beside, named=named)
        if was[2] != now[2]:
            self.tell(path, "text size", *(Words(f"{counted(abs(off), 'byte')} too {'large' if off > 0 else 'small'}" if off else "right") for off in (was[2], now[2])), beside, named=named)
        olds, news = {}, {}
        for texts, (_, some, _) in ((olds, was), (news, now)):
            for language, words in some:
                texts[again(tongue(language), texts)] = words
        for part, words in olds.items():
            if part not in news:
                self.tell(path, "language gone", text(words), None, beside, named=named, part=part)
            elif news[part] != words:
                self.tell(path, "letters" if lost_letters(words, news[part]) else "language", text(words), text(news[part]), beside, named=named, part=part)
        for part, words in news.items():
            if part not in olds:
                self.tell(path, "language new", None, text(words), beside, named=named, part=part)

    def lists(self, path, was, now, named):
        name = path.rpartition("/")[2]
        partner = dict(paired(was, now, name in BY_PLACE))
        known, behind = {*partner.values()}, max((n for n, new in partner.items() if n != new), default=-1)  # the last one that stands at another place now
        shifts = f"what comes behind it moved, and the place says {COUNTS.get(name)}"
        for n, one in enumerate(was):
            if n not in partner:
                self.tell(f"{path}[{n}]", "entry gone", about(one), named=named, note=shifts if name in COUNTS and n < behind else "")
            elif one is not now[partner[n]]:
                self.structs(f"{path}[{n}]", one, now[partner[n]], named or called(one))
        for n, one in enumerate(now):
            if n not in known:
                self.tell(f"{path}[{n}]", "entry new", None, about(one), named=named, note=shifts if name in COUNTS and n <= behind else "")
        olds, news = [*partner], [*partner.values()]
        if places := sorted(moved(news)):
            some = [f"[{olds[n]}] {about(was[olds[n]])[:LONG]} is [{news[n]}] now" for n in places[:FEW]]
            note = f"{', '.join(some)}{f' and {len(places) - FEW} more' if len(places) > FEW else ''}{f'. The place says {COUNTS[name]}' if name in COUNTS else ''}"
            self.tell(path, "order", *self.window(olds, news), named=named, note=note)

    @staticmethod
    def window(olds, news):
        """The numbers of the entries in the order of before and in that of afterwards, from the first that is another one"""
        after = [old for _, old in sorted(zip(news, olds))]
        first, last = ends(olds, after)
        return [Words(" ".join(f"[{n}]" for n in some[first:len(some) - last][:MOST]) + " ..." * (len(some) - last - first > MOST)) for some in (olds, after)]

    # ---- scripts and tables --------------------------------------------------------------------
    def script(self, was, now):
        """Line by line. The ends of the lines are told once, but also beside lines that are others"""
        olds, news = was.splitlines(True), now.splitlines(True)
        words, its_words = ([line.rstrip(b"\r\n") for line in some] for some in (olds, news))
        first, last = ends(words, its_words)
        both = [(n, n) for n in range(first)] + [(len(olds) - n, len(news) - n) for n in range(1, last + 1)]  # the lines that belong together
        for what, a, b, c, d in difflib.SequenceMatcher(None, words[first:len(words) - last], its_words[first:len(its_words) - last], autojunk=False).get_opcodes():
            pairs = [*zip(range(first + a, first + b), range(first + c, first + d))]
            both += pairs
            if what != "equal":
                for old, new in pairs:
                    self.tell(f"line {old + 1}", "line", text(words[old]), text(its_words[new]))
                for old in range(first + a + len(pairs), first + b):
                    self.tell(f"line {old + 1}", "line gone", text(words[old]))
                for new in range(first + c + len(pairs), first + d):
                    self.tell(f"line {new + 1}", "line new", None, text(its_words[new]))
        if turned := sum(olds[old][len(words[old]):] != news[new][len(its_words[new]):] for old, new in both):
            self.tell("", "line ends", *map(self.line_ends, (was, now)), note=f"in {counted(turned, 'line')}")

    @staticmethod
    def line_ends(data):
        both = data.count(b"\r\n")
        return Words(" and ".join(f"{many} {name}" for name, many in (("CRLF", both), ("LF", data.count(b"\n") - both), ("CR", data.count(b"\r") - both)) if many) or "none")

    def cells(self, was, now):
        """A .2da, cell by cell. The place of a row is its number for the game, so a row is never looked for elsewhere"""
        many = len(self.found)
        (head, nothing, columns, rows), (its_head, its_nothing, its_columns, its_rows) = table(was), table(now)
        for path, kind, one, other in (("(version)", "header", head, its_head), ("DEFAULT", "value", nothing, its_nothing)):
            if one != other:
                self.tell(path, kind, text(b" ".join(one)), text(b" ".join(other)))
        names, its_names = [], []
        for some, out in ((columns, names), (its_columns, its_names)):
            for one in some:
                out.append(again(text(one), out))
        for n, name in enumerate(names):
            if name not in its_names:
                self.tell(name, "column gone", Words(f"column {n + 1}"))
        for n, name in enumerate(its_names):
            if name not in names:
                self.tell(name, "column new", None, Words(f"column {n + 1}"))
        if [one for one in names if one in its_names] != [one for one in its_names if one in names]:
            self.tell("(columns)", "order", Words(" ".join(names)), Words(" ".join(its_names)))
        for n in range(max(len(rows), len(its_rows))):
            old, new = (some[n] if n < len(some) else None for some in (rows, its_rows))
            if old is None or new is None:
                self.tell(f"row {n}", "row new" if old is None else "row gone", None if old is None else Words(text(b" ".join(old))), None if new is None else Words(text(b" ".join(new))))
            elif old != new or names != its_names:
                olds, news = (dict(zip([Words("(number)"), *some, *(f"(cell {n})" for n in range(len(some) + 2, len(row) + 1))], row)) for some, row in ((names, old), (its_names, new)))
                for name in {**olds, **news}:
                    if olds.get(name) != news.get(name) and (name in names) == (name in its_names):
                        self.tell(f"row {n}/{name}", "cell", *(text(some[name]) if name in some else Words("nothing") for some in (olds, news)))
        if len(self.found) == many:
            self.tell("", "spaces", sized(was), sized(now), note="only spaces, quotes or line ends are others")


def compared(before, after, toolset="", rules=()):
    """What is different after a toolset saved a module -> Result. before, after: {file name: bytes}, or the path of a .mod, .erf or .hak. toolset: "aurora" or "moonglow", then its rules in MAY hold, and
    without it only those for any. rules: more of them, in the same form"""
    if toolset not in ("", *(known := [one for one in MAY if one != "any"])):
        raise ValueError(f"Nobody knows the toolset {toolset!r}. There are: {', '.join(known)}")
    rules, found, pool = [Rule(*one) for one in (*MAY.get(toolset, ()), *MAY["any"], *rules)], [], {}
    try:
        old = side(before, pool)
    except Broken as err:
        raise ValueError(f"{before} can't be read: {err}") from None
    whole = Look(ARCHIVE, rules, found)
    try:
        new = side(after, pool)
    except Broken as err:  # the worst that can happen, so it is a finding and no mistake of whoever asks
        whole.tell("", "file broken", note=str(err))
        return Result(found, toolset, len(old.files), 0, 0, 0)
    if old.head and new.head:
        whole.structs("", old.head, new.head)
    same = anew = 0
    for name in sorted({**old.files, **new.files}):
        look, was, now = Look(name, rules, found), old.files.get(name), new.files.get(name)
        if old.spelled.get(name) != new.spelled.get(name) and old.spelled.get(name) and new.spelled.get(name):
            look.tell("", "file name", old.spelled[name], new.spelled[name])
        if was is None or now is None:
            look.tell("", "file new" if was is None else "file gone", None if was is None else sized(was), None if now is None else sized(now), note="there is another file with this name" if "#" in name else "")
        elif was == now:
            same += 1
        else:
            many = len(found)
            with gfftree.at_rest():
                look.files(was, now)
            anew += len(found) == many
    return Result(found, toolset, len(old.files), len(new.files), same, anew, says_nothing(old, new) if old.head and new.head else ())


# ---- once round without a toolset ---------------------------------------------------------------
def repacked(session):
    """Takes each area, blueprint and all else of that kind apart and packs it again, as the jobs do with what they change. session: a byfiles.Open -> [(file, why that isn't possible)]"""
    stuck, files = [], session.check.kept
    for name in [name for name, data in files.items() if data[4:6] == b"V3"]:
        try:
            files[name] = packed(*gfftree.read(files[name]))  # not with load_gff, which takes out the line that says which version made it
        except Exception as err:  # noqa: BLE001  whatever it is: no job could change this file
            stuck.append((name, f"can't be taken apart and packed again: {err or type(err).__name__}"))
    return stuck


def around(module, doing=repacked, today=False):
    """The same module after it went round here, without any toolset -> Result. A copy of it is opened as files alone (byfiles.Open), doing(session) works on what is open, and it is saved. The module itself is
    only read. Our own editor may change nothing, so no rule of a toolset holds. doing: something else to be done there. What it gives back is told as what didn't go round: [(file, why)], or None.
    today: an old module may be brought into the form of today, as the Aurora toolset does it, too. See OURS. And it is saved like
    one that had been saved before, so whoever stood in a wall stays there, as with everybody who works on it"""
    import byfiles  # only here: all jobs come along with it, and whoever compares two files needs none of them
    try:
        many = len(side(module, {}).files)
    except Broken as err:
        raise ValueError(f"{module} can't be read: {err}") from None
    with tempfile.TemporaryDirectory(prefix="roundtrip_") as folder:
        copy = Path(folder, Path(module).name)
        shutil.copyfile(module, copy)
        step = "opened"
        try:
            session = byfiles.Open(copy, Path(folder, "data"))
            step = "changed"
            stuck = doing(session) or []
            step, session.on_disk = "saved", {name: data + b"\0" for name, data in session.on_disk.items()} if today else {}  # else there may be nothing to save, and then it writes nothing
            passed, said_of = session.save()
        except Exception as err:  # noqa: BLE001  whatever it is: that is what somebody would get who works on this module
            passed, said_of = False, f"{type(err).__name__}: {err}"
        if not passed:
            return Result([Finding(ARCHIVE, "", "stuck", note=f"can't be {step} as files: {said_of.replace(str(copy), copy.name)}")], "", many, 0, 0, 0)
        result = compared(module, copy, *(("aurora", OURS) if today else ()))
        return result._replace(findings=[*(Finding(name, "", "stuck", note=why) for name, why in stuck), *result.findings])


# ---- telling -----------------------------------------------------------------------------------
class Spot(NamedTuple):
    """Where a finding is"""
    noun: str     # of which kind the thing is that it belongs to: "creature", "entry of Mod_Area_list", ".utc file"
    thing: tuple  # which one: ("castle.git", "Creature List[3]")
    way: str      # from there to the finding: "Equip_ItemList[*]/Tag"


def spot(one):
    """What belongs to one entry of a list is told of that, everything else of its file"""
    first, _, rest = one.path.partition("/")
    ending = one.file.rpartition(".")[2]
    if first.endswith("]") and (rest or one.kind == "struct id"):
        name = first.partition("[")[0]
        return Spot(THINGS.get(name, f"entry of {name}") if ending == "git" else f"entry of {name}", (one.file, first), NUMBER.sub("[*]", rest))
    return Spot("archive" if one.file == ARCHIVE else f".{ending} file", (one.file,), COUNTED.sub(r"\1 *", NUMBER.sub("[*]", one.path)))


def listed(names, most=FEW):
    """a, b, c and 4 more"""
    names = [*dict.fromkeys(names)]
    return f"{', '.join(names[:most])}{f' and {len(names) - most:,} more' if len(names) > most else ''}"


def what(ones, way):
    """What happened there, to all of these or to the first of them as an example"""
    one = ones[0]
    alike = len({(repr(each.before), repr(each.after)) for each in ones}) == 1  # repr, for -0.0 is equal to 0.0
    before, after = short(one.before), short(one.after)
    far = f" by {max(each.apart or 0 for each in ones):.3g} at most" if one.kind == "decimals" else ""
    turned = f"is {after} now, was {before}" if alike else f"changed{far}, such as from {before} to {after}"
    way, note, such = f"{way}{one.part and f' ({one.part})'}", f" ({one.note})" if one.note and alike else "", "" if alike else "such as "
    now = f"{such}{after} now, was {before}{note}"
    if " *" in way:  # lines of a script, rows of a table: each has its number, and nobody wants to read them all
        way, such, turned = way.replace(" *", ""), f"such as {one.path}: ", f"changed, such as {one.path} from {before} to {after}"
        way = f"{counted(len(ones), way.partition('/')[0])}{f' in the column {column}' if (column := way.partition('/')[2]) else ''}"
        return f"{way} {'are gone, ' + such + before if one.kind.endswith(' gone') else 'are new, ' + such + after if one.kind.endswith(' new') else turned}"
    if one.kind.startswith("column"):
        way = f"the column {way}"
    if one.path == "(columns)":
        return f"its columns have another order: {now}"
    if one.kind.endswith(" gone"):
        return f"{way} is gone, it was {such}{before}"
    if one.kind.endswith(" new"):
        return f"{way} is new: {such}{after}{note}"
    return {"stuck": f"{'it' if len(ones) == 1 else 'they'} {one.note}", "file broken": f"{'it can' if len(ones) == 1 else 'none can'}{"'t" * (len(ones) == 1)} be read any more: {one.note}",
            "header": f"the {way.strip('()')} in its header {turned}", "file name": f"its name {turned}", "type": f"the type of {way} {turned}{note}", "struct id": f"the struct id{way and f' of {way}'} {turned}",
            "text number": f"the text number of {way} {turned}", "text size": f"the size that is given for {way} {turned}", "letters": f"{way} lost letters: it {turned}", "spaces": one.note,
            "order": f"{way or 'it'} has another order: {such}{one.note}", "compiled": f"the compiler gave something else: {now}", "bytes": f"other bytes: {now}",
            "line ends": f"other line ends: {now}"}.get(one.kind, f"{way} {turned}{note}")


def line(groups):
    """One line for all that happened in the same way. groups: [[findings at the same way down]], more than one only of fields that came or went in the very same things"""
    ones = [one for some in groups for one in some]
    one, (noun, thing, way), many = ones[0], spot(ones[0]), len(ones)
    things, files = {spot(each).thing for each in ones}, [*dict.fromkeys(each.file for each in ones)]
    gone = "is" if many == 1 else "are"
    if one.kind in ("file gone", "file new"):
        return f"{one.file} is {one.kind[5:]} ({one.note or one.before or one.after})" if many == 1 else f"{counted(many, noun)} are {one.kind[5:]}: {listed(files)}"
    if one.kind in ("entry gone", "entry new"):
        name = NUMBER.sub("[*]", one.path.rpartition("[")[0])
        who = [f"{'' if len(files) == 1 else f'{each.file} '}{each.path[len(name):] if '[*]' not in name else each.path} {short(each.before or each.after)}" for each in ones]
        noun = THINGS.get(name) if one.file.endswith(".git") and name in THINGS else f"entry of {name}"
        note = f" ({one.note})" if one.note else ""
        return f"{one.file} > {one.path} {short(one.before or one.after)} is {one.kind[6:]}{note}" if many == 1 else f"{f'{one.file}: ' * (len(files) == 1)}{counted(many, noun)} are {one.kind[6:]}: {listed(who)}{note}"
    where = f"in {counted(len(things), noun)} ({listed(files)})" if len(things) > 1 else " ".join(filter(None, (" > ".join(thing), short(Words(one.named)))))
    if len(groups) > 1:
        said_of = [f"{spot(some[0]).way} {short(some[0].before if one.after is None else some[0].after)}{' or others' * (len({(repr(each.before), repr(each.after)) for each in some}) > 1)}" for some in groups]
        return f"{where}: {counted(len(groups), 'field')} {gone} {one.kind[6:]}: {listed(said_of, MANY)}"
    way = way if many > 1 else one.path.partition("/")[2] if len(thing) > 1 else one.path
    return f"{where}: {what(ones, way)}{f' ({many:,} times)' if many > len(things) and ' *' not in way else ''}"


def lines(ones, most):
    """[a line for those that are alike], the most important kinds first, and of one kind what happened most often"""
    groups, rows, ranks = defaultdict(list), defaultdict(list), [*KINDS]
    for one in ones:
        noun, _, way = spot(one)
        groups[one.kind, noun, way, one.part].append(one)
    for key, some in groups.items():
        rows[(key[0], frozenset(spot(one).thing for one in some)) if key[0] in ("field gone", "field new") else key].append(some)
    rows = sorted(rows.items(), key=lambda row: (ranks.index(row[0][0]), -sum(map(len, row[1]))))
    left = rows[most:]
    more = f"- and {sum(len(some) for _, groups in left for some in groups):,} more, in {counted(len(left), 'line')}: --most {len(rows)} tells them, --json each single one"
    return [f"- {line(some)}" for _, some in rows[:most]] + [more] * bool(left)


def by_rule(ones, most):
    """[a line for each rule, with what it let pass]"""
    groups = defaultdict(list)
    for one in ones:
        groups[one.rule].append(one)
    rows = sorted(groups.items(), key=lambda row: -len(row[1]))
    return [f"- {rule.why}: {listed((spot(one).way or one.file for one in some), MANY)}, {counted(len(some), 'time')} in {listed(one.file for one in some)}. {f'Known from {rule.seen}' if rule.seen else 'Nobody has seen it yet'}"
            for rule, some in rows[:most]] + [f"- and what {counted(len(rows) - most, 'other rule')} let pass"] * (len(rows) > most)


def told(result, most=MOST):
    """The verdict, and then what is lost, changed, new and in another order, alike ones together. most: lines under each heading"""
    out = [result.verdict, f"{counted(result.before, 'file')} before, {result.after:,} afterwards: {result.same:,} the same byte for byte{f', {result.anew:,} written anew with the same in them' * (result.anew > 0)}. "
                           + (f"What {result.toolset} may change is allowed." if result.toolset else "No toolset was named, so nothing is allowed that one may change.")
                           + (f" Another one, and that says nothing: {', '.join(result.nothing)}." if result.nothing else "")]
    for heading, words in HEADINGS.items():
        if some := [one for one in result.left if one.heading == heading]:
            out += ["", words, *lines(some, most)]
    for some, words in ((result.allowed, "ALLOWED"), (result.unconfirmed, "LET PASS BY RULES THAT NOBODY HAS CONFIRMED YET")):
        if some:
            out += ["", words, *by_rule(some, most)]
    return "\n".join(out)


def main(given=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path, help="the module as it was written here")
    parser.add_argument("after", type=Path, nargs="?", help="the same module after the toolset saved it. Without it a copy of BEFORE goes round here")
    parser.add_argument("--toolset", choices=[one for one in MAY if one != "any"], default="", help="which one saved it: what it may change is allowed")
    parser.add_argument("--json", action="store_true", help="each single difference, for programs")
    parser.add_argument("--most", type=int, default=MOST, help="lines under each heading")
    args = parser.parse_args(given)
    if args.toolset and not args.after:
        parser.error("--toolset says who saved AFTER, and no AFTER is given")
    try:
        result = compared(args.before, args.after, args.toolset) if args.after else around(args.before)
    except ValueError as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(result.data(), indent=1, ensure_ascii=False) if args.json else told(result, args.most))
    return 0 if result.fine else 1


if __name__ == "__main__":
    sys.exit(main())
