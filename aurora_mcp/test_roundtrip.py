"""Tests of the judge of the true test (roundtrip.py). Is it strict? In a module that was made on paper one thing is changed somewhere, some hundred times, and each time just that has to be found, at its
place. Does it know what is what? Each kind of difference has a tiny module here in which nothing else is different. And a rule lets pass what it names, and nothing beside it. Neither the game nor a
toolset is needed."""
import contextlib
import functools
import io
import json
import random
import re
import struct
import sys
import tempfile
import time
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import NamedTuple
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import nwn
from nwn import erf, gff
from nwn.res import extension_to_restype
from nwn.types import Gender, GenderedLanguage, Language

import byfiles
import newmodule
import paper
import roundtrip
import whole
import shelf
import test_smallgame
from module_check import packed

NONE = 0xFFFFFFFF
WHOLE = {gff.Byte: (0, 2**8 - 1), gff.Char: (-2**7, 2**7 - 1), gff.Word: (0, 2**16 - 1), gff.Short: (-2**15, 2**15 - 1), gff.Dword: (0, 2**32 - 1), gff.Int: (-2**31, 2**31 - 1),
         gff.Dword64: (0, 2**64 - 1), gff.Int64: (-2**63, 2**63 - 1)}  # each type of whole numbers, from where to where they go
TEXTS = gff.CExoString, gff.ResRef


def file(kind, number=NONE, /, **fields):
    return packed(gff.Struct(number, **fields), kind.encode().ljust(4))


def tongue(language=Language.ENGLISH, gender=Gender.MALE):
    return GenderedLanguage(language, gender)


def spoken(words=None, number=NONE, **others):
    """A text in several languages: spoken("Hall", GERMAN="Halle")"""
    return gff.CExoLocString(number, ({tongue(): words} if words is not None else {}) | {tongue(Language[name]): one for name, one in others.items()})


def by_hand(files, said=(), number=NONE, day=300, counted=True, behind=b"", front=True, longer=0):
    """An archive as the Aurora toolset wrote the modules of the game: first what it says of the module, then the list, then the files, each of which has its number. said: [(language, text)]. The rest is what may be
    otherwise in the archive of somebody else. files: {name: bytes}"""
    words, inside = b"".join(struct.pack("<2I", language, len(text)) + text for language, text in said), b"".join(files.values())
    rows, places, at, start = b"", b"", 160 + (len(words) + 32 * len(files)) * front, 160 + len(inside) * (not front)
    for n, (name, data) in enumerate(files.items()):
        stem, _, ending = name.rpartition(".")
        rows += (stem.encode("latin1") + b"\0" * bool(behind) + behind).ljust(16, b"\0") + struct.pack("<IHH", n * counted, extension_to_restype(ending), 0)
        places += struct.pack("<2I", at, len(data))
        at += len(data)
    parts = words + rows + places, inside
    return b"MOD V1.0" + struct.pack("<9I", len(said), len(words) + longer, len(files), start, start + len(words), start + len(words + rows), 126, day, number) + bytes(116) + b"".join(parts if front else parts[::-1])


@functools.cache
def guard_room():
    """The files of a small module that was made on paper, with an area and two people in it"""
    shelf.load()
    with paper.opened(test_smallgame.world()) as module:
        module.call("new_area", name="Guard Room", tileset="tkeep", width=4, height=4, rooms="a guard room")
        module.call("make_person", who="Captain Vex: a woman in plate armor who stands guard and says \"Halt!\"\na merchant in a blue robe who sells swords", area="Guard Room")
        return module.files()


def found(was, now, toolset="", rules=()):
    """[(file, path, kind, before, after)] of all that is told"""
    return [(one.file, one.path + (one.part and f" ({one.part})"), one.kind, one.before, one.after) for one in roundtrip.compared(was, now, toolset, rules).findings]


# ---- one change somewhere --------------------------------------------------------------------------------------------------------
class Place(NamedTuple):
    path: str
    holder: object  # the struct or the list in which it lies
    key: object     # its name or its number there
    value: object


def places(value, path="", holder=None, key=None):
    """All that is in a file"""
    yield Place(path, holder, key, value)
    for name, one in value.items() if isinstance(value, gff.Struct) else enumerate(value) if isinstance(value, gff.List) else ():
        yield from places(one, f"{path}[{name}]" if isinstance(value, gff.List) else f"{path}/{name}" if path else name, value, name)


def every_type():
    """A file that has each type of a field, also those that no file of a module has, beside each other and deeper down"""
    fields = {"Small": gff.Byte(200), "Sign": gff.Char(-7), "Number": gff.Word(40000), "Less": gff.Short(-300), "Large": gff.Dword(NONE), "Usual": gff.Int(-70000), "Huge": gff.Dword64(2**63 + 5), "Low": gff.Int64(-2**40),
              "Part": gff.Float(0.1), "Finer": gff.Double(0.1), "Words": gff.CExoString("K\u00e4se\r\nund Brot"), "Name": gff.ResRef("nw_it_gold"), "Bytes": gff.VOID(bytes(range(40))),
              "Spoken": gff.CExoLocString(77, {tongue(): "Cheese", tongue(Language.GERMAN): "K\u00e4se", tongue(Language.GERMAN, Gender.FEMALE): "Die K\u00e4se"})}
    deeper = [gff.Struct(n, **fields | {"Number": gff.Word(n), "Below": gff.List([gff.Struct(m, One=gff.Int(m), Two=gff.Float(m / 3)) for m in range(n + 1)])}) for n in range(5)]
    return gff.Struct(NONE, **fields, Inside=gff.Struct(3, **fields), Nothing=gff.List([]), Several=gff.List(deeper), Feats=gff.List([gff.Struct(1, Feat=gff.Word(n)) for n in (3, 28, 7, 7, 12)]))


def another(rng, value):
    """A value of the same type that is another one: as near as can be, or anything"""
    kind = type(value)
    if kind in WHOLE:
        return kind(rng.choice([one for one in (value + 1, value - 1, rng.randint(*WHOLE[kind]), 0) if WHOLE[kind][0] <= one <= WHOLE[kind][1] and one != value]))
    if kind in (gff.Float, gff.Double):
        bits, form = ("<I", "<f") if kind is gff.Float else ("<Q", "<d")
        return kind(rng.choice([struct.unpack(form, struct.pack(bits, struct.unpack(bits, struct.pack(form, value))[0] ^ 1))[0], -value if value else 1.5, value + 10]))
    if kind is gff.VOID:
        at = rng.randrange(len(value) + 1)
        return gff.VOID(value[:at] + bytes([value[at] ^ 1 << rng.randrange(8)] if at < len(value) else [7]) + value[at + 1:])
    at = rng.randrange(len(value) + 1)
    letters = str(value)
    return kind(rng.choice([one for one in (letters[:at] + "q" + letters[at + 1:], letters[:at] + letters[at + 1:], letters + "z", letters.swapcase()) if one != letters and (kind is gff.CExoString or len(one) <= 16)] or ["q"]))


def exactly(one):
    """An entry of a list with its number and all types: equal only if nothing at all is different"""
    return packed(gff.Struct(0, One=gff.List([one])), b"GFF ")


def others(value):
    """The other types that can hold the very same value"""
    if type(value) in WHOLE:
        return [kind for kind, (low, high) in WHOLE.items() if kind is not type(value) and low <= value <= high]
    return [gff.Double] if type(value) is gff.Float else [kind for kind in TEXTS if kind is not type(value) and len(value) <= 16] if type(value) in TEXTS else []


class Changed(NamedTuple):
    """What has to be told"""
    paths: set  # of two equal entries beside each other nobody can say which of them is gone
    kind: str
    part: str = ""
    before: object = None
    after: object = None


def change_text(rng, place):
    """One thing of a text in several languages"""
    entries, words = place.value.entries, dict(place.value.entries)
    what = rng.choice(["text number", "language new", *["language", "language gone"] * bool(entries)])
    which = rng.choice([*entries]) if entries else None
    if what == "text number":
        place.holder[place.key] = gff.CExoLocString(place.value.strref ^ 5, words)
        return Changed({place.path}, what)
    if what == "language new":
        which = rng.choice([one for one in (tongue(a, b) for a in Language for b in Gender) if one not in entries])
        words[which] = "Something else"
    elif what == "language":
        words[which] = str(another(rng, gff.CExoString(words[which])))
    else:
        del words[which]
    place.holder[place.key] = gff.CExoLocString(place.value.strref, words)
    return Changed({place.path}, what, which.lang.name.title() + ", female" * (which.gender == Gender.FEMALE), entries.get(which), words.get(which))


def change(rng, what, place):
    """Changes this one thing, there and then -> what has to be told about it"""
    path, holder, key, value = place
    if what == "value" and isinstance(value, gff.CExoLocString):
        return change_text(rng, place)
    if what == "value":
        holder[key] = another(rng, value)
        kind = {gff.Float: "decimals", gff.Double: "decimals", gff.VOID: "raw bytes"}.get(type(value), "value")
        return Changed({path}, kind, "", *(None, None) if kind == "raw bytes" else (value, holder[key]))
    if what == "type":
        holder[key] = rng.choice(others(value))(value)
        return Changed({path}, "type")
    if what == "field gone":
        del holder[key]
        return Changed({path}, "field gone")
    if what == "field new":
        value["Brand_new"] = rng.choice([gff.Byte(0), gff.Float(1.5), gff.CExoString("new"), gff.List([]), gff.Struct(4, One=gff.Int(1)), spoken("new")])
        return Changed({f"{path}/Brand_new" if path else "Brand_new"}, "field new")
    if what == "struct id":
        was = value.struct_id
        object.__setattr__(value, "_struct_id", was ^ 1 << rng.randrange(32))
        return Changed({path}, "struct id", "", was, value.struct_id)
    many = [*map(exactly, value)]
    n = rng.randrange(len(value))
    if what == "entry gone":
        del value[n]
        return Changed({f"{path}[{m}]" for m in range(len(many)) if many[:m] + many[m + 1:] == many[:n] + many[n + 1:]}, what)
    if what == "entry new":
        value.insert(n, gff.Struct(value[n].struct_id, **value[n]) if rng.random() < 0.3 else gff.Struct(3, Tag=gff.CExoString("SOMEBODY_NEW"), Number=gff.Int(rng.randrange(999))))
        now = [*map(exactly, value)]
        return Changed({f"{path}[{m}]" for m in range(len(now)) if now[:m] + now[m + 1:] == many}, what)
    other = rng.choice([m for m in range(len(value)) if many[m] != many[n]])  # two change places, or one goes elsewhere
    if rng.random() < 0.5:
        value[n], value[other] = value[other], value[n]
    else:
        value.insert(other, value.pop(n))
    return Changed({path} if [*map(exactly, value)] != many else set(), "order")


def possible(place):
    """What can be done to it"""
    path, holder, key, value = place
    if isinstance(value, gff.Struct):
        out = ["struct id", "field new"]
    elif isinstance(value, gff.List):
        out = ["entry gone", "entry new"] * bool(value) + ["order"] * (len({*map(exactly, value)}) > 1)
    else:
        out = ["value"] + ["type"] * bool(others(value))
    return out + ["field gone"] * isinstance(holder, gff.Struct)


class OneChange(unittest.TestCase):
    """How strict the judge is: one thing is changed somewhere, and it says that and nothing else"""
    SORTS = "value", "type", "field gone", "field new", "struct id", "entry gone", "entry new", "order"

    @classmethod
    def setUpClass(cls):
        cls.files = {name: data for name, data in guard_room().items() if data[4:8] == b"V3.2"}
        cls.files["every.gff"] = packed(every_type(), b"GFF ")
        cls.where = defaultdict(list)  # {(what can be done, to which type): [(file, the number of the place in it)]}
        for name, data in cls.files.items():
            for n, place in enumerate(places(gff.read(io.BytesIO(data))[0])):
                for what in possible(place):
                    cls.where[what, type(place.value)].append((name, n))

    def once(self, seed):
        """Makes one change and asks the judge -> (what was done, what has to be told, what is told)"""
        rng = random.Random(seed)
        what = rng.choice(self.SORTS)
        name, n = rng.choice(self.where[rng.choice([key for key in self.where if key[0] == what])])
        fields, kind = gff.read(io.BytesIO(self.files[name]))
        place = next(one for m, one in enumerate(places(fields)) if m == n)
        wanted = change(rng, what, place)
        return f"seed {seed}: {what} of {name} > {place.path}", name, wanted, roundtrip.compared(self.files, {**self.files, name: packed(fields, kind)})

    def check(self, seed):
        what, name, wanted, result = self.once(seed)
        with self.subTest(what):
            self.assertEqual(len(result.findings), bool(wanted.paths), roundtrip.told(result))
            for one in result.findings:
                self.assertEqual((one.file, one.kind, one.part), (name, wanted.kind, wanted.part), roundtrip.told(result))
                self.assertIn(one.path, wanted.paths)
                self.assertFalse(result.fine)
                for told, there in ((one.before, wanted.before), (one.after, wanted.after)):
                    if there is not None:
                        form = {gff.Float: "<f", gff.Double: "<d"}.get(type(there))  # as it is stored: to the last bit
                        self.assertEqual(struct.pack(form, told) if form else told, struct.pack(form, there) if form else there)

    def test_each_single_change_is_found_at_its_place(self):
        for seed in range(600):
            self.check(seed)

    def test_it_is_still_found_when_the_toolset_filled_in_a_field_everywhere(self):
        """As it is after a real save: hardly any entry of a list is the same as before, and still each has to be compared with itself"""
        for seed in range(200):
            rng = random.Random(seed)
            what = rng.choice(self.SORTS)
            name, n = rng.choice(self.where[rng.choice([key for key in self.where if key[0] == what])])
            fields, kind = gff.read(io.BytesIO(self.files[name]))
            place = next(one for m, one in enumerate(places(fields)) if m == n)
            if what in ("entry gone", "entry new", "order") and place.key in roundtrip.BY_PLACE:  # there the place counts: what lies on a square now is compared with what lay on it before
                continue
            wanted = change(rng, what, place)
            for one in [one.value for one in places(fields) if isinstance(one.value, gff.Struct)]:
                one["Filled_in"] = gff.Byte(0)
            result = roundtrip.compared({name: self.files[name]}, {name: packed(fields, kind)}, rules=[("*", "**/Filled_in", "field new", "it does that", "this test"), ("*", "Filled_in", "field new", "it does that", "this test")])
            with self.subTest(f"seed {seed}: {what} of {name} > {place.path}"):
                self.assertEqual([(one.kind, one.part, one.path in wanted.paths) for one in result.left], [(wanted.kind, wanted.part, True)] * bool(wanted.paths), roundtrip.told(result))


# ---- each kind -------------------------------------------------------------------------------------------------------------------
def one(number=NONE, /, **fields):
    return {"one.utc": file("UTC", number, **fields)}


def several(*entries, name="ItemList"):
    """A file with one list. entries: the fields of each"""
    return one(**{name: gff.List([gff.Struct(n if name == "Slots" else 0, **fields) for n, fields in enumerate(entries)])})


def sword(code, x=0.0, **more):
    return {"InventoryRes": gff.ResRef(code), "Repos_PosX": gff.Float(x), **more}


def table(*rows, columns="Label Name", head="2DA V2.0", ends="\n"):
    return {"one.2da": ends.join((head, "", f"  {columns}", *rows, "")).encode()}


SCRIPT = b"void main()\n{\n  int n = 1;\n}\n"
GOLD, CHEESE = gff.CExoString("gold"), "K\u00e4se"
KINDS = [  # (its kind, before, afterwards, the path that is told, what is told to have been there, and what is there now)
    ("file broken", one(HP=gff.Short(5)), {"one.utc": b""}, "", "96 bytes", None),
    ("file broken", one(HP=gff.Short(5)), {"one.utc": one(HP=gff.Short(5))["one.utc"][:-10]}, "", "96 bytes", "86 bytes"),
    ("header", one(HP=gff.Short(5)), {"one.utc": file("UTI", HP=gff.Short(5))}, "(type)", "UTC ", "UTI "),
    ("header", one(HP=gff.Short(5)), {"one.utc": one(HP=gff.Short(5))["one.utc"].replace(b"V3.2", b"V3.3")}, "(version)", "V3.2", "V3.3"),
    ("field gone", one(HP=gff.Short(5), Tag=GOLD), one(HP=gff.Short(5)), "Tag", "gold", None),
    ("field gone", one(HP=gff.Short(5), Inside=gff.Struct(1, A=GOLD)), one(HP=gff.Short(5)), "Inside", "a struct with 1 field", None),
    ("field new", one(HP=gff.Short(5)), one(HP=gff.Short(5), Tag=GOLD), "Tag", None, "gold"),
    ("field new", one(HP=gff.Short(5)), one(HP=gff.Short(5), Feats=gff.List([gff.Struct(1)] * 3)), "Feats", None, "a list of 3"),
    ("type", one(HP=gff.Int(5)), one(HP=gff.Dword(5)), "HP", "Int", "Dword"),
    ("type", one(Name=GOLD), one(Name=gff.ResRef("gold")), "Name", "CExoString", "ResRef"),
    ("type", one(Far=gff.Float(float("nan"))), one(Far=gff.Double(float("nan"))), "Far", "Float", "Double"),
    ("type", one(Far=gff.Float(0.1)), one(Far=gff.Double(gff.read(io.BytesIO(one(Far=gff.Float(0.1))["one.utc"]))[0]["Far"])), "Far", "Float", "Double"),
    ("struct id", one(HP=gff.Int(5)), one(4, HP=gff.Int(5)), "", NONE, 4),
    ("struct id", several(sword("a"), sword("b")), one(ItemList=gff.List([gff.Struct(0, **sword("a")), gff.Struct(7, **sword("b"))])), "ItemList[1]", 0, 7),
    ("value", one(HP=gff.Short(5)), one(HP=gff.Short(-6)), "HP", 5, -6),
    ("value", one(Tag=GOLD), one(Tag=gff.CExoString("GOLD")), "Tag", "gold", "GOLD"),
    ("value", one(Tag=GOLD), one(Tag=gff.CExoString("")), "Tag", "gold", ""),
    ("value", several({"Feat": gff.Word(3)}, {"Feat": gff.Word(5)}, name="FeatList"), several({"Feat": gff.Word(3)}, {"Feat": gff.Word(6)}, name="FeatList"), "FeatList[1]/Feat", 5, 6),
    ("decimals", one(Far=gff.Float(1.5)), one(Far=gff.Float(1.5000001)), "Far", 1.5, 1.5000001),
    ("decimals", one(Far=gff.Float(0.0)), one(Far=gff.Float(-0.0)), "Far", 0.0, -0.0),
    ("decimals", one(Far=gff.Double(0.1)), one(Far=gff.Double(0.1 + 2**-56)), "Far", 0.1, 0.1 + 2**-56),
    ("raw bytes", one(Mod_ID=gff.VOID(b"\1\2\3")), one(Mod_ID=gff.VOID(b"\1\2\4")), "Mod_ID", "3 bytes: 01 02 03", "3 bytes: 01 02 04"),
    ("entry gone", several(sword("a"), sword("b"), sword("c")), several(sword("a"), sword("c")), "ItemList[1]", "b", None),
    ("entry new", several(sword("a"), sword("c")), several(sword("a"), sword("b"), sword("c")), "ItemList[1]", None, "b"),
    ("order", several(sword("a"), sword("b"), sword("c")), several(sword("c"), sword("a"), sword("b")), "ItemList", "[0] [1] [2]", "[2] [0] [1]"),
    ("order", several({"Rank": gff.Byte(4)}, {"Rank": gff.Byte(0)}, name="SkillList"), several({"Rank": gff.Byte(0)}, {"Rank": gff.Byte(4)}, name="SkillList"), "SkillList", "[0] [1]", "[1] [0]"),
    ("text number", one(Name=spoken("Hall", 5)), one(Name=spoken("Hall", 6)), "Name", 5, 6),
    ("text number", one(Name=spoken("Hall")), one(Name=spoken("Hall", 6)), "Name", "none", 6),
    ("text size", one(Name=spoken("Hall")), {"one.utc": one(Name=spoken("Hall"))["one.utc"].replace(struct.pack("<3I", 20, NONE, 1), struct.pack("<3I", 23, NONE, 1))}, "Name", "right", "3 bytes too large"),
    ("language gone", one(Name=spoken("Hall", GERMAN="Halle")), one(Name=spoken("Hall")), "Name (German)", "Halle", None),
    ("language new", one(Name=spoken("Hall")), one(Name=gff.CExoLocString(NONE, {tongue(): "Hall", tongue(gender=Gender.FEMALE): "Lady's hall"})), "Name (English, female)", None, "Lady's hall"),
    ("language", one(Name=spoken("Hall", GERMAN="Halle")), one(Name=spoken("Hall", GERMAN="Saal")), "Name (German)", "Halle", "Saal"),
    ("letters", one(Name=spoken(CHEESE)), one(Name=spoken("K?se")), "Name (English)", CHEESE, "K?se"),
    ("letters", one(Tag=gff.CExoString(CHEESE)), one(Tag=gff.CExoString("Kse")), "Tag", CHEESE, "Kse"),
    ("letters", one(Tag=gff.CExoString(CHEESE)), one(Tag=gff.CExoString("K\u00c3\u00a4se")), "Tag", CHEESE, "K\u00c3\u00a4se"),
    ("line", {"one.nss": SCRIPT}, {"one.nss": SCRIPT.replace(b"1", b"2")}, "line 3", "  int n = 1;", "  int n = 2;"),
    ("line gone", {"one.nss": SCRIPT}, {"one.nss": SCRIPT.replace(b"  int n = 1;\n", b"")}, "line 3", "  int n = 1;", None),
    ("line new", {"one.nss": SCRIPT}, {"one.nss": SCRIPT.replace(b"{\n", b"{\n  // mine\n")}, "line 3", None, "  // mine"),
    ("line ends", {"one.nss": SCRIPT}, {"one.nss": SCRIPT.replace(b"\n", b"\r\n")}, "", "4 LF", "4 CRLF"),
    ("line ends", {"one.nss": SCRIPT}, {"one.nss": SCRIPT[:-1]}, "", "4 LF", "3 LF"),
    ("compiled", {"one.ncs": b"NCS V1.0B\0\0\0\15"}, {"one.ncs": b"NCS V1.0B\0\0\0\17\4\5"}, "", "13 bytes", "15 bytes"),
    ("cell", table("0 a ****", '1 b "x y"'), table("0 a ****", "1 b z"), "row 1/Name", "x y", "z"),
    ("cell", table("0 a ****", '1 b "x y"'), table("0 a ****", '2 b "x y"'), "row 1/(number)", "1", "2"),
    ("row gone", table("0 a b", "1 c d"), table("0 a b"), "row 1", "1 c d", None),
    ("row new", table("0 a b"), table("0 a b", "1 c d"), "row 1", None, "1 c d"),
    ("column gone", table("0 a b"), table("0 a", columns="Label"), "Name", "column 2", None),
    ("column new", table("0 a", columns="Label"), table("0 a b"), "Name", None, "column 2"),
    ("order", table("0 a b"), table("0 b a", columns="Name Label"), "(columns)", "Label Name", "Name Label"),
    ("spaces", table("0 a b", ends="\n"), table("0   a \"b\"", ends="\r\n"), "", "29 bytes", "37 bytes"),
    ("bytes", {"one.tga": b"abc"}, {"one.tga": b"abd"}, "", "3 bytes", "3 bytes"),
    ("file gone", {"one.txt": b"a", "two.txt": b"b"}, {"two.txt": b"b"}, "", "1 byte", None),
    ("file new", {"two.txt": b"b"}, {"one.txt": b"abc", "two.txt": b"b"}, "", None, "3 bytes"),
]


def otherwise(files, was, now):
    """The same file with these bytes instead of those, which stand in it once"""
    [(name, data)] = files.items()
    assert data.count(was) == 1, data.count(was)
    return {name: data.replace(was, now)}


def with_more(files):
    """The same file with some bytes behind its texts that nothing leads to: all that lies behind them moves"""
    [(name, data)] = files.items()
    head = [*struct.unpack_from("<12I", data, 8)]
    end, extra = head[6] + head[7], b"nobody"
    head[7] += len(extra)
    return {name: data[:8] + struct.pack("<12I", *head[:8], head[8] + len(extra), head[9], head[10] + len(extra), head[11]) + data[56:end] + extra + data[end:]}


def moved(files, first=b"UTC V3.2"):
    """The same file with its names in front of its structs and fields"""
    [(name, data)] = files.items()
    head = [*struct.unpack_from("<12I", data, 8)]
    size, long = head[4] - 56, 16 * head[5]
    return {name: first + struct.pack("<12I", 56 + long, head[1], head[2] + long, head[3], 56, *head[5:]) + data[head[4]:head[4] + long] + data[56:56 + size] + data[head[4] + long:]}


TWO, SPEECH = {"a.txt": b"one", "b.txt": b"two"}, one(Name=spoken("Hall", GERMAN="Halle"), HP=gff.Byte(5), Tag=GOLD)
SAYS_NOTHING = {  # an example for all that is no difference: two archives, or two files
    "the day on which it was saved": (by_hand(TWO), by_hand(TWO, day=301)),
    "the order of its files": (by_hand(TWO), by_hand(dict(reversed(TWO.items())))),
    "the numbers of its files": (by_hand(TWO), by_hand(TWO, counted=False)),
    "the order of its parts": (by_hand(TWO), by_hand(TWO, front=False)),
    "what stands behind the name of a file": (by_hand(TWO), by_hand(TWO, behind=b"rest")),
    "the order of the fields of a struct": (SPEECH, one(Tag=GOLD, HP=gff.Byte(5), Name=spoken("Hall", GERMAN="Halle"))),
    "the order of the languages of a text": (SPEECH, one(Name=gff.CExoLocString(NONE, {tongue(Language.GERMAN): "Halle", tongue(): "Hall"}), HP=gff.Byte(5), Tag=GOLD)),
    "what stands behind the name of a field": (SPEECH, otherwise(SPEECH, b"Tag".ljust(16, b"\0"), b"Tag\0rest".ljust(16, b"\0"))),
    "what stands beside a small number": (SPEECH, otherwise(SPEECH, struct.pack("<3I", 0, 1, 5), struct.pack("<3I", 0, 1, 0xABCD05))),
    "where something lies in it": (SPEECH, moved(SPEECH)),
    "what nothing leads to": (SPEECH, with_more(SPEECH)),
}


class EachKind(unittest.TestCase):
    def test_each_kind_is_told_as_itself_and_as_nothing_else(self):
        for kind, was, now, *wanted in KINDS:
            with self.subTest(kind, path=wanted[0]):
                [(file, path, told, before, after)] = found(was, now)
                self.assertEqual((file[:3], told, path, repr(before), repr(after)), ("one", kind, wanted[0], *map(repr, wanted[1:])))  # repr: -0.0 is equal to 0.0
                self.assertEqual(found(was, {**was}), [])

    def test_there_is_a_tiny_module_for_each_kind(self):
        self.assertEqual({kind for kind, *_ in KINDS} | {"file name", "stuck"}, {*roundtrip.KINDS})  # the name of a file has capitals only in an archive: AsProgram. And stuck is what doesn't go round: Around

    def test_two_things_are_two_findings(self):
        self.assertEqual(found(one(HP=gff.Int(5)), one(HP=gff.Dword(6))), [("one.utc", "HP", "type", "Int", "Dword"), ("one.utc", "HP", "value", 5, 6)])
        self.assertEqual([each[2] for each in found(one(HP=gff.Int(-1)), one(HP=gff.Dword(NONE)))], ["type", "value"])  # the same bits, and still another number for whoever reads them
        self.assertEqual([each[2] for each in found(one(Far=gff.Float(0.1)), one(Far=gff.Double(0.1)))], ["type", "decimals"])
        self.assertEqual([each[2] for each in found(one(Far=gff.Float(0.0)), one(Far=gff.Double(-0.0)))], ["type", "decimals"])
        self.assertEqual([each[2:] for each in found(one(Far=gff.Int(0)), one(Far=gff.Float(-0.0)))], [("type", "Int", "Float"), ("value", 0, -0.0)])
        self.assertEqual([each[2] for each in found(one(A=gff.List([gff.Struct(0)])), one(A=GOLD))], ["type", "value"])
        self.assertEqual([each[2] for each in found(one(Name=spoken("Hall", 5, GERMAN="Halle")), one(Name=spoken("Hut", 6, FRENCH="Salle")))], ["text number", "language", "language gone", "language new"])
        script = {"one.nss": SCRIPT.replace(b"1", b"2").replace(b"\n", b"\r\n")}
        self.assertEqual([each[2] for each in found({"one.nss": SCRIPT}, script)], ["line", "line ends"])  # not hidden behind the line that was changed

    def test_numbers_are_told_with_as_few_digits_as_give_the_same_bits_and_how_far_they_are_apart(self):
        numbers = [0.1, 1 / 3, 1e-30, 16777217.0, 3.4028234663852886e38, 123456.79]
        for now in numbers:
            stored = struct.unpack("<f", struct.pack("<f", now))[0]
            [(_, _, _, _, after)] = found(one(Far=gff.Float(7.5)), one(Far=gff.Float(now)))
            self.assertEqual(struct.pack("<f", after), struct.pack("<f", now))
            self.assertLessEqual(len(repr(after)), len(repr(stored)))
        [near] = roundtrip.compared(one(Far=gff.Float(1.0)), one(Far=gff.Float(1.0000001))).findings
        self.assertEqual((near.apart, near.note), (2**-23, "1.19e-07 apart, the smallest step there is"))
        [zero] = roundtrip.compared(one(Far=gff.Float(0.0)), one(Far=gff.Float(-0.0))).findings
        self.assertEqual((zero.apart, zero.note), (0, "only the sign of a zero"))
        [none] = roundtrip.compared(one(Far=gff.Float(1.0)), one(Far=gff.Float(float("nan")))).findings
        self.assertEqual((none.apart, none.after), (None, "not a number"))
        odd = {"one.utc": one(Far=gff.Float(float("nan")))["one.utc"].replace(struct.pack("<f", float("nan")), b"\1\0\xc0\x7f")}
        self.assertEqual([each.note for each in roundtrip.compared(one(Far=gff.Float(float("nan"))), odd).findings], ["other bits: 7fc00000, 7fc00001"])

    def test_what_the_readers_of_everybody_else_do_not_see(self):
        twice = {"one.utc": one(Tag1=GOLD, Tag2=gff.CExoString("rust"))["one.utc"].replace(b"Tag1", b"Tag\0").replace(b"Tag2", b"Tag\0")}
        self.assertEqual(found(one(Tag=GOLD), twice), [("one.utc", "Tag#2", "field new", None, "rust")])
        self.assertEqual(found(twice, twice), [])

        class Korean(int):
            def to_id(self):
                return int(self)
        far = one(Name=gff.CExoLocString(NONE, {tongue(): "Hall", Korean(257): "Hall", Korean(400): "?"}))
        self.assertEqual(found(one(Name=spoken("Hall")), far), [("one.utc", "Name (Korean, female)", "language new", None, "Hall"), ("one.utc", "Name (language 200)", "language new", None, "?")])
        page = one(Name=spoken("Hall"))["one.utc"]
        self.assertEqual(found({"one.utc": page}, {"one.utc": page.replace(b"Hall", b"H\x81ll")}), [("one.utc", "Name (English)", "language", "Hall", "H\\x81ll")])  # a byte that no letter of this language has

    def test_what_is_no_difference_is_none_and_each_of_it_has_an_example(self):
        self.assertEqual([*SAYS_NOTHING], [*roundtrip.NOTHING])
        with tempfile.TemporaryDirectory() as folder:
            for name, (was, now) in SAYS_NOTHING.items():
                with self.subTest(name):
                    self.assertNotEqual(was, now)
                    if isinstance(was, bytes):
                        paths = [Path(folder, f"{n}.mod") for n in range(2)]
                        for path, data in zip(paths, (was, now)):
                            path.write_bytes(data)
                        result = roundtrip.compared(*paths)
                        self.assertEqual((result.findings, result.same, result.nothing, result.data()["nothing"]), ([], 2, (name,), {name: roundtrip.NOTHING[name]}))
                        self.assertIn(f"Another one, and that says nothing: {name}.", roundtrip.told(result))
                    else:
                        result = roundtrip.compared(was, now)
                        self.assertEqual((result.findings, result.same, result.anew, result.nothing), ([], 0, 1, ()))
                        self.assertIn("1 written anew with the same in them", roundtrip.told(result))
                    self.assertEqual(result.verdict, "Nothing was lost or changed.")


class WhoIsWho(unittest.TestCase):
    """Which entries of two lists are the same ones, if both lists have changed"""
    @staticmethod
    def guards(*those):
        """[("ANN", x)], or with more fields"""
        usual = {name: gff.Byte(0) for name in ("Plot", "Lootable", "Disarmable", "IsPC", "NoPermDeath", "Interruptable")} | {"TemplateResRef": gff.ResRef("guard"), "YPosition": gff.Float(2.5)}
        return one(**{"Creature List": gff.List([gff.Struct(4, **{"Tag": gff.CExoString(tag), "XPosition": gff.Float(x), **usual, **(more[0] if more else {})}) for tag, x, *more in those])})

    def test_somebody_is_gone_and_the_next_one_is_not_taken_for_them(self):
        was, now = self.guards(("ANN", 1), ("BOB", 2), ("CID", 3)), self.guards(("BOB", 2, {"HP": gff.Short(4)}), ("CID", 3.5))
        self.assertEqual(found(was, now), [("one.utc", "Creature List[0]", "entry gone", "ANN", None), ("one.utc", "Creature List[1]/HP", "field new", None, 4), ("one.utc", "Creature List[2]/XPosition", "decimals", 3.0, 3.5)])
        self.assertEqual(found(now, was)[-1], ("one.utc", "Creature List[0]", "entry new", None, "ANN"))

    def test_people_are_not_the_same_only_because_most_of_their_fields_are(self):
        wolf = {"TemplateResRef": gff.ResRef("wolf"), "YPosition": gff.Float(7)}
        self.assertEqual([each[2:] for each in found(self.guards(("ANN", 1)), self.guards(("WOLF", 9, wolf)))], [("entry gone", "ANN", None), ("entry new", None, "WOLF")])
        self.assertEqual([each[2:] for each in found(self.guards(("ANN", 1)), self.guards(("BOB", 1)))], [("value", "ANN", "BOB")])

    def test_another_order_is_told_as_that_even_if_they_changed_too(self):
        was, now = self.guards(("ANN", 1), ("BOB", 2), ("CID", 3)), self.guards(("CID", 3), ("ANN", 1, {"HP": gff.Short(4)}), ("BOB", 2, {"HP": gff.Short(4)}))
        self.assertEqual(found(was, now), [("one.utc", "Creature List[0]/HP", "field new", None, 4), ("one.utc", "Creature List[1]/HP", "field new", None, 4), ("one.utc", "Creature List", "order", "[0] [1] [2]", "[2] [0] [1]")])

    def test_of_several_that_are_equal_none_seems_to_have_moved(self):
        chairs = [("CHAIR", 1)] * 4
        self.assertEqual([each[1:3] for each in found(self.guards(("TABLE", 7), *chairs), self.guards(*[(*chair, {"HP": gff.Short(4)}) for chair in chairs]))],
                         [("Creature List[0]", "entry gone"), *((f"Creature List[{n}]/HP", "field new") for n in range(1, 5))])

    def test_what_somebody_wears_is_known_by_its_slot(self):
        wearing = lambda *slots: one(Equip_ItemList=gff.List([gff.Struct(slot, EquippedRes=gff.ResRef(code)) for slot, code in slots]))
        self.assertEqual(found(wearing((1, "helm"), (2, "armor"), (16, "sword")), wearing((1, "helm"), (2, "robe"), (16, "sword"))), [("one.utc", "Equip_ItemList[1]/EquippedRes", "value", "armor", "robe")])

    def test_what_the_place_says_is_compared_place_by_place(self):
        ranks = lambda *some: one(SkillList=gff.List([gff.Struct(0, Rank=gff.Byte(rank)) for rank in some]))
        self.assertEqual(found(ranks(0, 4, 0, 2), ranks(0, 0, 4, 3)), [("one.utc", f"SkillList[{n}]/Rank", "value", was, now) for n, was, now in ((1, 4, 0), (2, 0, 4), (3, 2, 3))])
        self.assertEqual(found(ranks(0, 4, 2), ranks(0, 7, 4, 2)), [("one.utc", "SkillList[1]", "entry new", None, "Rank 7")])
        self.assertIn("SkillList[1] Rank 7 is new (what comes behind it moved, and the place says which skill it is)", roundtrip.told(roundtrip.compared(ranks(0, 4, 2), ranks(0, 7, 4, 2))))
        self.assertNotIn("moved", roundtrip.told(roundtrip.compared(ranks(0, 4, 2), ranks(0, 4, 2, 7))))
        self.assertIn("The place says which skill it is", roundtrip.told(roundtrip.compared(ranks(4, 0), ranks(0, 4))))

    def test_two_thousand_that_all_changed_and_were_mixed_up_are_found_again_in_no_time(self):
        rng = random.Random(1)
        those = [(f"T{n}", n / 7) for n in range(2000)]
        after = [(tag, x + 0.001, {"HP": gff.Short(4)}) for tag, x in those]
        rng.shuffle(after)
        start = time.perf_counter()
        kinds = Counter(each[2] for each in found(self.guards(*those), self.guards(*after)))
        self.assertEqual(kinds, {"field new": 2000, "decimals": 2000, "order": 1})
        self.assertLess(time.perf_counter() - start, 30)  # it takes about one


# ---- what a toolset may change ---------------------------------------------------------------------------------------------------
def thing(name="Creature List", **fields):
    return {"hall.git": file("GIT", **{name: gff.List([gff.Struct(4, Tag=gff.CExoString("ANN"), Appearance_Head=gff.Byte(3), **fields)])})}


def area(**fields):
    return {"hall.are": file("ARE", Version=gff.Dword(1), ID=gff.Int(-1), Creator_ID=gff.Int(-1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(4))]), **fields)}


def listing(*folders):
    """A palette: [codes of the blueprints in it] for each folder, None for one without a list"""
    return {"itempalcus.itp": file("ITP", MAIN=gff.List([gff.Struct(0, ID=gff.Byte(n), **({} if codes is None else {"LIST": gff.List([gff.Struct(0, RESREF=gff.ResRef(code)) for code in codes])})) for n, codes in enumerate(folders)]))}


def head(code, **fields):
    return {f"ann.{code}": file(code.upper(), Appearance_Head=gff.Byte(3), **fields)}


def pages(*numbers):
    return gff.List([gff.Struct(n, ItemList=gff.List([gff.Struct(0, Tag=gff.CExoString(f"WARE_{n}"))])) for n in numbers])


def ranks(*numbers):
    return gff.List([gff.Struct(0, Rank=gff.Byte(n)) for n in numbers])


def feats(*numbers):
    return gff.List([gff.Struct(1, Feat=gff.Word(n)) for n in numbers])


ALLOWED = [  # (a rule of the Aurora toolset by its files, path and kind, before, afterwards, [the same with something that it doesn't name])
    (("*.are", "*", "field new"), area(), area(SunFogAmount=gff.Byte(0)),
     [area(SunFogAmount=gff.Byte(1)), area(Name=gff.CExoString("")), {"hall.are": area()["hall.are"], "hall.git": thing(SunFogAmount=gff.Byte(0))["hall.git"]},
      {"hall.are": file("ARE", Version=gff.Dword(1), ID=gff.Int(-1), Creator_ID=gff.Int(-1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(4), Lit=gff.Byte(0))]))}]),
    (("*.are", "Version", "value"), area(), {"hall.are": area()["hall.are"].replace(struct.pack("<3I", 4, 0, 1), struct.pack("<3I", 4, 0, 2))}, [{"hall.are": file("ARE", ID=gff.Int(-1), Creator_ID=gff.Int(-1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(4))]))}]),
    (("*.are", "ID", "value"), {"hall.are": file("ARE", ID=gff.Int(-1))}, {"hall.are": file("ARE", ID=gff.Int(7))}, [{"hall.are": file("ARE", ID=gff.Dword(NONE))}, {"hall.are": file("ARE")}]),
    (("*.are", "Creator_ID", "value"), {"hall.are": file("ARE", Creator_ID=gff.Int(-1))}, {"hall.are": file("ARE", Creator_ID=gff.Int(7))}, [{"hall.are": file("ARE")}]),
    (("*.ut?", "*", "field new"), head("utp"), head("utp", OnUsed=gff.ResRef(""), HP=gff.Short(0), Goods=gff.List([]), Name=spoken()), [head("utp", OnUsed=gff.ResRef("mine")), head("utp", HP=gff.Short(9)), head("utp", Goods=gff.List([gff.Struct(0)])), head("utp", Name=spoken("Ann"))]),
    (("*.git", "*[*]/*", "field new"), thing(), thing(HP=gff.Short(0)), [thing(HP=gff.Short(9)), {"hall.git": file("GIT", **{"Creature List": gff.List([gff.Struct(4, Tag=gff.CExoString("ANN"), Appearance_Head=gff.Byte(3))]), "More": gff.Byte(0)})}]),
    (("*.utc", "x*", "field new"), head("utc"), head("utc", xAppearance_Head=gff.Word(3)), [head("utc", xAppearance_Head=gff.Word(4)), head("utc", xBodyPart_Neck=gff.Word(3)), head("utc", Head=gff.Word(3)), head("utc", xAppearance_Head=gff.CExoString("3"))]),
    (("*.uti", "x*", "field new"), head("uti"), head("uti", xAppearance_Head=gff.Word(3)), [head("uti", xAppearance_Head=gff.Word(4))]),
    (("*.git", "**/x*", "field new"), thing(), thing(xAppearance_Head=gff.Word(3)), [thing(xAppearance_Head=gff.Word(4))]),
    (("*.uti", "x*", "field new"), head("uti", ArmorPart_LThigh=gff.Byte(4), ArmorPart_LThing=gff.Byte(4)), head("uti", ArmorPart_LThigh=gff.Byte(4), ArmorPart_LThing=gff.Byte(4), xArmorPart_LThig=gff.Word(4)),
     [head("uti", ArmorPart_LThigh=gff.Byte(4), ArmorPart_LThing=gff.Byte(4), xArmorPart_LThig=gff.Word(5)), head("uti", ArmorPart_LThigh=gff.Byte(4), ArmorPart_LThing=gff.Byte(4), xArmorPart_LFoot=gff.Word(4))]),
    (("*.git", "Creature List[*]/Comment", "field gone"), thing(Comment=gff.CExoString("a guard")), thing(), [thing(Comment=gff.CExoString("a thief")), thing("StoreList")]),
    (("*.git", "StoreList[*]/StoreList", "order"), thing("StoreList", StoreList=pages(0, 1, 2)), thing("StoreList", StoreList=pages(0, 2, 1)), [thing("StoreList", StoreList=pages(0, 2)), thing("StoreList", StoreList=pages(0, 2, 3))]),
    (("*.utc", "SkillList[*]", "entry new"), head("utc", SkillList=ranks(3, 1)), head("utc", SkillList=ranks(3, 1, 0, 0)), [head("utc", SkillList=ranks(3, 1, 2)), head("utc", SkillList=ranks(3, 0))]),
    (("*.utc", "Wings", "field gone"), head("utc", Wings=gff.Byte(2), Wings_New=gff.Dword(2)), head("utc", Wings_New=gff.Dword(2)), [head("utc", Wings_New=gff.Dword(3)), head("utc")]),
    (("*.utc", "Tail", "field gone"), head("utc", Tail=gff.Byte(0), Tail_New=gff.Dword(0)), head("utc", Tail_New=gff.Dword(0)), [head("utc", Tail_New=gff.Dword(1)), head("utc")]),
    (("*.utc", "FeatList", "order"), head("utc", FeatList=feats(1, 2, 3)), head("utc", FeatList=feats(2, 1, 3)), [head("utc", FeatList=feats(2, 1)), head("utc", FeatList=feats(1, 2, 4))]),
    (("*.git", "**/FeatList", "order"), thing(FeatList=feats(1, 2, 3)), thing(FeatList=feats(2, 1, 3)), [thing(FeatList=feats(2, 1, 4))]),
    (("*.uti", "PropertiesList", "order"), head("uti", PropertiesList=feats(1, 2, 3)), head("uti", PropertiesList=feats(2, 1, 3)), [head("uti", PropertiesList=feats(2, 1, 4))]),
    (("*.git", "**/PropertiesList", "order"), thing("List", PropertiesList=feats(1, 2, 3)), thing("List", PropertiesList=feats(2, 1, 3)), [thing("List", PropertiesList=feats(2, 1, 4))]),
    (("*palcus.itp", "", "file new"), {"a.txt": b"a"}, {"a.txt": b"a", **listing(["my_sword"])}, [{"a.txt": b"a", "b.txt": b""}, {"a.txt": b"a", "itempalstd.itp": listing(["my_sword"])["itempalcus.itp"]}]),
    (("*palcus.itp", "**[*]", "entry new"), listing(["my_sword"], ["my_axe"]), listing(["my_axe_2", "my_sword"], ["my_axe"], []), [listing(["my_sword"], []), listing(["my_sword"]), listing(["my_sword"], ["my_bow"])]),
    (("*palcus.itp", "**/LIST", "field new"), listing(["my_sword"], None), listing(["my_sword"], ["my_axe"]), [listing(["my_sword"])]),
]


class Rules(unittest.TestCase):
    def test_each_rule_lets_pass_what_it_names_and_no_more(self):
        self.assertLessEqual({names for names, *_ in ALLOWED}, {rule[:3] for rule in roundtrip.MAY["aurora"]})
        for names, was, now, others in ALLOWED:
            with self.subTest(names):
                result = roundtrip.compared(was, now, "aurora")
                self.assertEqual({one.rule and one.rule[:3] for one in result.findings}, {names}, roundtrip.told(result))
                self.assertTrue(result.fine)
                self.assertEqual((len(result.allowed), result.unconfirmed), (len(result.findings), []))
                self.assertIn("ALLOWED", roundtrip.told(result))
                for nobody in ("", "moonglow"):  # it holds for this toolset only
                    self.assertEqual(len(roundtrip.compared(was, now, nobody).left), len(result.findings))
                for other in others:
                    self.assertTrue(roundtrip.compared(was, other, "aurora").left, other.keys())

    def test_what_a_rule_says_of_how_it_is_known_is_true(self):
        """Each names a file and words that stand in it. If somebody finds out that it isn't so, the words go there, and the rule here"""
        seen = 0
        for toolset, rules in roundtrip.MAY.items():
            for rule in (roundtrip.Rule(*one) for one in rules):
                self.assertIn(rule.kind, roundtrip.KINDS)
                self.assertTrue(isinstance(rule.only, float) or rule.only in roundtrip.ONLY)
                self.assertTrue(rule.why)
                place, _, words = rule.seen.partition(": ")
                path = Path(nwn.__file__).parents[1] / place if place.startswith("nwn/") else Path(__file__).resolve().parents[1] / place
                if path.is_file():
                    self.assertIn(words, " ".join(path.read_text("utf-8").split()), f"{toolset}: {rule}")
                    seen += 1
        self.assertGreater(seen, 10)

    def test_what_a_rule_without_a_witness_lets_pass_is_told_apart(self):
        mine = [("*.utc", "CR", "decimals", "it counts it anew")]
        result = roundtrip.compared(one(CR=gff.Float(1), HP=gff.Int(5)), one(CR=gff.Float(2), HP=gff.Int(5)), "aurora", mine)
        self.assertEqual((result.fine, len(result.unconfirmed), result.verdict), (True, 1, "Nothing was lost or changed. 1 more let pass by rules that nobody has confirmed yet."))
        self.assertIn("LET PASS BY RULES THAT NOBODY HAS CONFIRMED YET\n- it counts it anew: CR, 1 time in one.utc. Nobody has seen it yet", roundtrip.told(result))
        self.assertEqual(roundtrip.compared(one(CR=gff.Float(1)), one(CR=gff.Double(1)), "aurora", mine).left[0].kind, "type")

    def test_a_rule_can_say_how_far_two_numbers_may_be_apart(self):
        a_hair = [("*.git", "*[*]/*Orientation", "decimals", "it makes them one long again", "this test", 0.001)]
        for far, fine in ((0.0005, True), (0.002, False)):
            self.assertEqual(roundtrip.compared(thing(XOrientation=gff.Float(0.5)), thing(XOrientation=gff.Float(0.5 + far)), rules=a_hair).fine, fine)
        self.assertFalse(roundtrip.compared(thing(XOrientation=gff.Float(0.5)), thing(XOrientation=gff.Float(float("nan"))), rules=a_hair).fine)
        self.assertFalse(roundtrip.compared(thing(XPosition=gff.Float(0.5)), thing(XPosition=gff.Float(0.5001)), rules=a_hair).fine)

    def test_a_toolset_that_nobody_knows_is_no_reason_to_allow_anything(self):
        with self.assertRaisesRegex(ValueError, "There are: aurora, moonglow"):
            roundtrip.compared({}, {}, "Aurora Toolset")


# ---- what people and programs get ------------------------------------------------------------------------------------------------
class Told(unittest.TestCase):
    def test_the_verdict_comes_first(self):
        self.assertEqual(roundtrip.compared(one(HP=gff.Int(5)), one(HP=gff.Int(5))).verdict, "Nothing was lost or changed.")
        was = one(A=GOLD, B=GOLD, C=GOLD, D=gff.Int(1), Feats=gff.List([gff.Struct(0, Feat=gff.Word(1)), gff.Struct(0, Feat=gff.Word(2))]))
        now = one(D=gff.Int(2), E=gff.Int(1), F=gff.Int(0), Feats=gff.List([gff.Struct(0, Feat=gff.Word(2)), gff.Struct(0, Feat=gff.Word(1))]))
        result = roundtrip.compared(was, now, "aurora")
        self.assertEqual(result.verdict, "3 things are lost, 1 changed, 1 new, 1 list has another order. 1 allowed change.")
        said = roundtrip.told(result)
        self.assertEqual(said.split("\n")[0], result.verdict)
        self.assertEqual([line for line in said.split("\n") if line.isupper()], ["LOST", "CHANGED", "NEW", "IN ANOTHER ORDER", "ALLOWED"])

    def test_a_text_that_is_empty_now_is_lost(self):
        self.assertEqual(roundtrip.compared(one(Tag=GOLD), one(Tag=gff.CExoString(""))).verdict, "1 thing is lost.")

    def test_alike_ones_are_told_together(self):
        those = lambda **fields: {f"{name}.git": file("GIT", **{"Creature List": gff.List([gff.Struct(4, Tag=gff.CExoString(f"G{n}"), XPosition=gff.Float(n), **fields) for n in range(20)])}) for name in ("inn", "mill")}
        result = roundtrip.compared(those(PaletteID=gff.Byte(5), CR=gff.Float(1)), those(CR=gff.Float(1.25), Walk=gff.Int(4), See=gff.Byte(11)))
        self.assertEqual(roundtrip.told(result).split("\n")[3:], [
            "LOST", "- in 40 creatures (inn.git, mill.git): PaletteID is gone, it was 5", "",
            "CHANGED", "- in 40 creatures (inn.git, mill.git): CR is 1.25 now, was 1.0 (0.25 apart)", "",
            "NEW", "- in 40 creatures (inn.git, mill.git): 2 fields are new: Walk 4, See 11"])

    def test_one_alone_is_told_with_its_path_and_whose_it_is(self):
        bag = lambda code: thing(ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("a")), gff.Struct(1, InventoryRes=gff.ResRef(code), Repos_PosX=gff.Word(1))]))
        self.assertIn('- hall.git > Creature List[0] ANN: ItemList[1]/InventoryRes is "c" now, was "b"', roundtrip.told(roundtrip.compared(bag("b"), bag("c"))))

    def test_each_kind_can_be_told(self):
        """In a line of its own, alone and several times"""
        for kind, was, now, path, *_ in KINDS:
            more = [{f"{name}{file[3:]}": data for name in ("one", "two", "three") for file, data in some.items() if file[:3] == "one"} for some in (was, now)]
            for before, after in ((was, now), more):
                with self.subTest(kind, path=path):
                    said = roundtrip.told(roundtrip.compared(before, after)).split("\n")[3:]
                    self.assertEqual(len(said), 2, said)
                    self.assertNotRegex(re.sub('"[^"]*"', "WORDS", said[1]), r"None|\{|\(\)|  |object at|:$")

    def test_there_are_never_more_lines_than_wanted(self):
        fields = {f"F{n}": gff.Int(n) for n in range(30)}
        result = roundtrip.compared(one(**fields), one(**{name: gff.Int(value + 1) for name, value in fields.items()}))
        said = roundtrip.told(result, most=5).split("\n")
        self.assertEqual((len(said), said[-1]), (3 + 1 + 5 + 1, "- and 25 more, in 25 lines: --most 30 tells them, --json each single one"))
        self.assertEqual(len(roundtrip.told(result, most=30).split("\n")), 3 + 1 + 30)

    def test_programs_get_the_same(self):
        was, now = one(A=GOLD, B=gff.Int(1), C=gff.Float(1)), one(B=gff.Int(2), C=gff.Float(float("nan")), D=gff.Int(0))
        result = roundtrip.compared(was, now, "aurora")
        data = json.loads(json.dumps(result.data(), allow_nan=False))
        self.assertEqual((data["verdict"], data["fine"], data["lost"], data["changed"], data["new"], data["order"], data["allowed"], data["unconfirmed"]), (result.verdict, False, 1, 2, 0, 0, 1, 0))
        self.assertEqual([(one["file"], one["path"], one["kind"], one["before"], one["after"], one["heading"], bool(one["rule"])) for one in data["findings"]],
                         [("one.utc", "A", "field gone", "gold", None, "lost", False), ("one.utc", "B", "value", 1, 2, "changed", False), ("one.utc", "C", "decimals", 1.0, "not a number", "changed", False),
                          ("one.utc", "D", "field new", None, 0, "new", True)])


class AsProgram(unittest.TestCase):
    """Real archives, and what whoever starts it gets"""
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def module(self, name, files, day=None, **said):
        """A .mod with these files. said: its description in several languages"""
        path = self.dir / name
        with path.open("wb") as handle, erf.Writer(handle, b"MOD ", **({"build_date": day} if day else {})) as out:
            for language, words in said.items():
                out.add_localized_string(tongue(Language[language]), words)
            for file, data in files.items():
                out.add_file_data(file, data)
        return path

    def run_it(self, *given):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = roundtrip.main([*map(str, given)])
        return code, out.getvalue(), err.getvalue()

    def test_the_exit_code_says_whether_there_is_more_than_what_is_allowed(self):
        was = self.module("was.mod", {**area(), **thing()})
        for name, files, wanted in (("same", {**thing(), **area()}, 0), ("allowed", {**area(SunFogAmount=gff.Byte(0)), **thing()}, 0), ("more", {**area(SunFogAmount=gff.Byte(3)), **thing()}, 1), ("less", area(), 1)):
            now = self.module(f"{name}.mod", files)
            before = [path.read_bytes() for path in (was, now)]
            code, out, err = self.run_it(was, now, "--toolset", "aurora")
            self.assertEqual((code, err), (wanted, ""), name)
            self.assertEqual(out.startswith("Nothing was lost or changed."), not wanted)
            self.assertEqual([path.read_bytes() for path in (was, now)], before)  # it only reads
            self.assertEqual(json.loads(self.run_it(was, now, "--toolset", "aurora", "--json")[1])["fine"], not wanted)
        self.assertEqual(self.run_it(was, self.dir / "allowed.mod")[0], 1)  # nobody said which toolset

    def test_what_is_no_module_is_said(self):
        was = self.module("was.mod", area())
        (self.dir / "text.mod").write_bytes(b"This is only a text. " * 20)
        for before, after, words in ((self.dir / "nowhere.mod", was, "can't be opened"), (was, self.dir / "nowhere.mod", "can't be opened"), (self.dir / "text.mod", was, "it is no archive of files")):
            code, out, err = self.run_it(before, after)
            self.assertEqual((code, out), (2, ""))
            self.assertIn(words, err)
        for data, words in ((b"", "it has only 0 bytes"), (was.read_bytes()[:-3], "its list of files is cut off"), (b"This is only a text. " * 20, "it is no archive of files")):  # what the toolset left behind: that is no mistake of whoever asks
            (self.dir / "broken.mod").write_bytes(data)
            code, out, _ = self.run_it(was, self.dir / "broken.mod")
            self.assertEqual(code, 1)
            self.assertTrue(out.startswith("1 thing is lost.") and words in out, out)

    def test_the_archive_itself_counts_too(self):
        was = self.module("was.mod", {"Hall.txt": b"a", "b.txt": b"b"}, date(2026, 12, 1), ENGLISH="A hall")
        told = lambda now: [(one.file, one.path, one.kind, one.before, one.after, bool(one.rule)) for one in roundtrip.compared(was, now).findings]
        self.assertEqual(told(self.module("said.mod", {"Hall.txt": b"a", "b.txt": b"b"}, date(2026, 12, 1))), [("(the archive)", "description", "language gone", "A hall", None, False)])
        self.assertEqual(told(self.module("small.mod", {"hall.txt": b"a", "b.txt": b"b"}, date(2026, 12, 1), ENGLISH="A hall")), [("hall.txt", "", "file name", "Hall.txt", "hall.txt", False)])
        self.assertEqual(told(self.module("twice.mod", {"Hall.txt": b"a", "hall.txt": b"c", "b.txt": b"b"}, date(2026, 12, 1), ENGLISH="A hall")), [("hall.txt#2", "", "file new", None, "1 byte", False)])
        strange = self.dir / "strange.mod"
        strange.write_bytes(was.read_bytes().replace(b"MOD V1.0", b"HAK V1.0").replace(b"b".ljust(20, b"\0") + b"\x0a\0", b"b".ljust(20, b"\0") + b"\x34\x12"))
        longer = self.dir / "longer.mod"
        for off, words in ((12, "12 bytes too large"), (-1, "1 byte too small")):
            longer.write_bytes(by_hand({"Hall.txt": b"a", "b.txt": b"b"}, [(0, b"A hall")], 0, longer=off))
            self.assertEqual(told(longer), [("(the archive)", "description", "text size", "right", words, False)])
        self.assertEqual(told(strange), [("(the archive)", "type", "value", "MOD ", "HAK ", False), ("b.txt", "", "file gone", "1 byte", None, False), ("b.type4660", "", "file new", None, "1 byte", False)])


class Around(unittest.TestCase):
    """A module goes round here, without any toolset: opened as files, each taken apart and packed again, saved, compared"""
    KNOWN = {("(the archive)", "text number"), ("(the archive)", "language gone")}  # what our own editor may write otherwise than the toolset did. Beside these and the capitals in names nothing may be told

    def setUp(self):
        self.home = self.enterContext(paper.opened(test_smallgame.world())).home
        self.file = self.home / "modules" / "guard_room.mod"

    def ours(self, files):
        """A module with these files as our own editor writes it, whatever it writes into the header: that can't be another one afterwards"""
        self.file.write_bytes(by_hand(files))
        session = byfiles.Open(self.file, self.home / "data")
        session.on_disk = {}
        self.assertTrue(session.save()[0])
        return self.file.read_bytes()

    def around(self, data, doing=roundtrip.repacked, **more):
        self.file.write_bytes(data)
        result = roundtrip.around(self.file, doing, **more)
        self.assertEqual((self.file.read_bytes(), [*self.file.parent.glob("guard_room*")]), (data, [self.file]))  # only a copy was opened
        return result

    def test_a_module_of_ours_comes_back_as_it_was(self):
        newmodule.make(self.file)
        self.assertLessEqual({(one.file, one.kind) for one in self.around(self.file.read_bytes()).findings}, self.KNOWN)
        result = self.around(self.ours(guard_room()))
        self.assertEqual((result.findings, result.before, result.after), ([], len(guard_room()), len(guard_room())), roundtrip.told(result))
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(roundtrip.main([str(self.file)]), 0)
        self.assertTrue(said.getvalue().startswith("Nothing was lost or changed.\n"))

    def test_so_does_one_that_the_toolset_wrote(self):
        """With all that such a module has and ours have not: words about it in the archive, capital letters in the names of files, and a file with each type of a field"""
        files = {**{name.replace("module", "Module").replace("repute", "Repute"): data for name, data in guard_room().items()}, "every.gff": packed(every_type(), b"GFF "), "EMPTY.txt": b"", "Song.bmu": bytes(range(256))}
        result = self.around(by_hand(files, [(0, b"A guard room")]))
        self.assertLessEqual({(one.file, one.kind) for one in result.findings if one.kind != "file name"}, self.KNOWN, roundtrip.told(result))
        self.assertEqual((result.after, result.same + result.anew), (len(files), len(files)))

    def test_what_is_done_on_the_way_is_told_and_nothing_else(self):
        def doing(session):
            fields, kind = gff.read(io.BytesIO(session.check.kept["module.ifo"]))
            fields["Mod_DawnHour"] = gff.Byte(9)
            session.check.kept["module.ifo"] = packed(fields, kind)
        result = self.around(self.ours(guard_room()), doing)
        self.assertEqual([(one.file, one.path, one.kind, one.after) for one in result.findings], [("module.ifo", "Mod_DawnHour", "value", 9)])

    def test_an_older_module_gets_the_form_of_today_and_nobody_is_moved(self):
        """Of the modules of the game five were told as "98 things are lost", which was only the older form of the same, and somebody who had always stood in a wall had moved"""
        files = guard_room()
        name = next(one for one in files if one.endswith(".git"))
        root, kind = gff.read(io.BytesIO(files[name]))
        guard = root["Creature List"][0]
        for one in ("Wings_New", "Tail_New", "IsImmortal", "DecayTime"):
            guard.pop(one, None)
        guard |= {"Wings": gff.Byte(3), "Tail": gff.Byte(0)}
        gate = gff.Struct(8, **{one: value for one, value in whole.KINDS["Door List"].items() if value is not None and one != "GenericType_New"}, LocName=whole.words("Gate"), Description=whole.words(), GenericType=gff.Byte(7))
        root["Door List"] = gff.List([gate])
        notes, magic = gff.read(io.BytesIO(files[f"{name[:-4]}.gic"]))
        notes["Door List"] = gff.List([gff.Struct(8, Comment=gff.CExoString(""))])
        root["TriggerList"], root["Encounter List"] = gff.List([gff.Struct(1, Tag=gff.CExoString("ARCH"))]), gff.List([gff.Struct(7, Tag=gff.CExoString("RATS"))])
        notes["TriggerList"], notes["Encounter List"] = gff.List([gff.Struct(1, Comment=gff.CExoString(""))]), gff.List([gff.Struct(7, Comment=gff.CExoString(""))])
        files = {**files, f"{name[:-4]}.gic": packed(notes, magic)}
        old = by_hand({**files, name: packed(root, kind)})
        with mock.patch("walk.Walk.stuck", return_value=True):  # wherever they stand, it is in a wall
            strict, result = self.around(old), self.around(old, today=True)
        self.assertGreater(len(strict.left), 0)
        self.assertEqual([one for one in result.left if one.file[-4:] in (".git", ".gic")], [], roundtrip.told(result))
        self.assertLessEqual({"Creature List[0]/Wings", "Door List[0]/GenericType", "Door List[0]/GenericType_New", "TriggerList[0]/TrapDetectable", "Encounter List[0]/Comment"}, {one.path for one in result.allowed})
        with self.subTest("what is really lost isn't let pass"):
            def loses(session):
                fields, magic = gff.read(io.BytesIO(session.check.kept[name]))
                fields["Creature List"][0]["Wings_New"], fields["Creature List"][0]["Wings"] = gff.Dword(4), gff.Byte(3)
                session.check.kept[name] = packed(fields, magic)
            self.assertFalse(self.around(old, loses, today=True).fine)
        with self.subTest("words about an encounter aren't let pass either"):
            notes["Encounter List"][0]["Comment"] = gff.CExoString("only at night")
            told = self.around(by_hand({**files, name: packed(root, kind), f"{name[:-4]}.gic": packed(notes, magic)}), today=True)
            self.assertEqual([(one.path, one.before) for one in told.left if one.file.endswith(".gic")], [("Encounter List[0]/Comment", "only at night")])

    def test_a_file_that_no_job_could_change_is_told(self):
        """In all modules of the game there is none. These two end after their first words"""
        files = {**guard_room(), "odd.utc": b"UTC V3.2 and no more", "odd.uti": b"UTI V3.2 and no more"}
        result = self.around(self.ours(files))
        self.assertEqual([(one.file, one.kind, one.heading) for one in result.findings], [("odd.utc", "stuck", "stuck"), ("odd.uti", "stuck", "stuck")])
        self.assertEqual((result.fine, result.verdict, result.same + result.anew), (False, "2 things didn't go round.", len(files)))
        self.assertRegex(roundtrip.told(result), r"DIDN'T GO ROUND\n- odd\.utc: it can't be taken apart and packed again: .*\n- odd\.uti: it can't be taken apart")
        self.assertRegex(roundtrip.told(self.around(self.ours({**guard_room(), "odd.utc": files["odd.utc"], "two.utc": files["odd.utc"]}))), r"- in 2 \.utc files \(odd\.utc, two\.utc\): they can't be taken apart")

    def test_a_letter_that_its_language_lacks_goes_round_as_it_is(self):
        """Names in color have such letters, for each of the three that make a color can be any. A file with one could not be packed again before"""
        odd = one(Name=spoken("Hall"))["one.utc"].replace(b"Hall", b"H\x81ll")
        seen = {}
        result = self.around(self.ours({**guard_room(), "odd.utc": odd}), lambda session: seen.update(session.check.kept))
        self.assertEqual((result.findings, result.fine), ([], True))
        self.assertIn(b"H\x81ll", seen["odd.utc"])

    def test_a_module_that_does_not_come_out_at_all_is_told_and_never_ends_in_an_error(self):
        data = by_hand(guard_room())
        for name, words in (("Open.__init__", "opened"), ("os.replace", "saved")):
            with self.subTest(name), mock.patch(f"byfiles.{name}", side_effect=RuntimeError(f"{self.file.name} is locked")):
                result = self.around(data)
                self.assertEqual((len(result.findings), result.verdict), (1, "1 thing didn't go round."))
                self.assertRegex(roundtrip.told(result), rf"- \(the archive\): it can't be {words} as files: .*guard_room\.mod is locked")
        with mock.patch.object(byfiles.Open, "written", lambda one, files, path: path.write_bytes(by_hand({"a.txt": b"a"})) and ""):
            self.assertIn("didn't come out as they are in here", roundtrip.told(self.around(data)))
        with self.assertRaisesRegex(ValueError, "guard_room.mod can't be read: it has only 5 bytes"):
            self.around(b"Hello")

    def test_nobody_is_named_who_did_not_save_it(self):
        with contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit) as end:
            roundtrip.main([str(self.file), "--toolset", "aurora"])
        self.assertEqual(end.exception.code, 2)
        self.assertIn("no AFTER is given", said.getvalue())


class Damaged(unittest.TestCase):
    """A toolset may leave anything behind. That is told, and never ends in an error of the program"""
    def test_a_file_that_is_cut_off_is_told_as_that_wherever_it_ends(self):
        whole = packed(every_type(), b"GFF ")
        for size in range(0, len(whole), 97):
            [one] = roundtrip.compared({"one.gff": whole}, {"one.gff": whole[:size]}).findings
            self.assertEqual((one.kind, one.heading), ("file broken", "lost"))

    def test_any_other_byte_is_told_or_says_nothing(self):
        """Either something is told, or the reader of everybody else finds the very same in it. The name of a field ends at the first 0, and what lies behind that is nobody's"""
        rng, whole, silent = random.Random(5), packed(every_type(), b"GFF "), 0
        names, many = struct.unpack_from("<2I", whole, 24)
        for _ in range(1500):
            at = rng.randrange(len(whole))
            now = whole[:at] + bytes([whole[at] ^ 1 << rng.randrange(8)]) + whole[at + 1:]
            result = roundtrip.compared({"one.gff": whole}, {"one.gff": now})
            if result.fine:
                silent += 1
                now = now[:names] + b"".join(now[n:n + 16].partition(b"\0")[0].ljust(16, b"\0") for n in range(names, names + 16 * many, 16)) + now[names + 16 * many:]
                self.assertEqual(packed(*gff.read(io.BytesIO(now))), whole, at)
        self.assertLess(silent, 400)

    def test_a_struct_that_lies_in_itself_ends_nowhere(self):
        whole = one(Inside=gff.Struct(1, A=GOLD), B=GOLD)["one.utc"]
        ring = whole.replace(struct.pack("<3I", 14, 1, 1), struct.pack("<3I", 14, 1, 0))
        self.assertNotEqual(whole, ring)
        self.assertEqual([(each.kind, each.note) for each in roundtrip.compared({"one.utc": whole}, {"one.utc": ring}).findings], [("file broken", "a struct lies in itself")])

    def test_what_was_broken_before_is_compared_byte_by_byte(self):
        [one] = roundtrip.compared({"one.utc": b"UTC V3.2" + b"\1" * 60}, {"one.utc": b"UTC V3.2" + b"\2" * 60}).findings
        self.assertEqual(one.kind, "bytes")
        self.assertIn("it couldn't be read before either", one.note)


if __name__ == "__main__":
    unittest.main()
