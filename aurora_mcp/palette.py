"""The names in the toolset's palettes, read from the game's files: instant, where reading the screen row by row takes a minute."""
import functools
import re
import struct
import unicodedata
from pathlib import Path

from nwn import environ, gff

import colortext
from module_check import load_gff, plain
from terrain import found_file

FILES = {"creature": "creature", "door": "door", "encounter": "encounter", "item": "item", "merchant": "store",
         "placeable": "placeable", "sound": "sound", "trigger": "trigger", "waypoint": "waypoint"}
SIGNS = " !\"#$%&()*,./:;?@[\\]^_`{|}~¡¦¨¯´¸¿¢£¤¥+<=>±«»×÷§©¬®°¶·"  # as Windows puts them in order, asked with CompareStringW
TWO_IN_ONE = str.maketrans({"ß": "ss", "æ": "ae", "œ": "oe", "þ": "th", "ø": "o", "ð": "d"})  # letters that count as others there


@functools.cache
def talk_table():
    """Where the game's own texts are."""
    root = Path(environ.get_install_directory())
    found = [p for p in (root / "lang" / "en" / "data" / "dialog.tlk", *sorted(root.glob("lang/*/data/dialog.tlk"))) if p.is_file()]
    return found[0] if found else None


own = None  # tells the texts of the module's own .tlk by their numbers, see owntext.py


def text_of(number):
    return "" if number == 0xFFFFFFFF else (own(number) if own else "") if number >= 0x1000000 else game_text(number)


def palette_name(entry):
    """What people see: its name, else its tag"""
    for field in ("FirstName", "LocName", "LocalizedName"):
        if (value := entry.get(field)) is not None:
            own = next(iter(getattr(value, "entries", {}).values()), "") or text_of(int(getattr(value, "strref", -1)))
            if own:
                return str(own)
    return str(entry.get("Tag") or entry.get("TemplateResRef") or "")


@functools.lru_cache(1)
def all_texts(table):
    """The file with the game's texts, about 13 MB: a palette alone asks for three thousand of them, and the file was opened for each"""
    return table.read_bytes()


@functools.cache
def game_text(number):
    try:
        table = talk_table()
    except OSError:  # the game isn't there
        return ""
    if not table or number < 0:
        return ""
    data = all_texts(table)
    count, texts = struct.unpack_from("<II", data, 12)
    if number >= count:
        return ""
    at, size = struct.unpack_from("<II", data, 48 + 40 * number)
    return data[texts + at:texts + at + size].decode(environ.get_codepage(), "replace").strip()


def spoken(value, colors=False):
    """A text of the toolset as somebody reads it, also one that only is a number of the game's own list"""
    if not isinstance(value, gff.CExoLocString):
        return ""
    text = colortext.own_words(value) or (game_text(value.strref) if 0 <= value.strref < 0x1000000 else "")
    return " ".join((colortext.read if colors else colortext.plain)(text).split())


def shown(entry):
    """What a folder or a row of a palette is called"""
    return plain(entry.get("NAME", "")) or text_of(int(entry.get("STRREF", 0xFFFFFFFF)))


def in_order(name):
    """What to sort by, so that names stand as in the toolset, which leaves that to Windows: a sign comes before a digit and that before a letter, an accent counts only between two names that are alike
    without it, and a hyphen or an apostrophe not before that either"""
    name = name.lower()
    plain = unicodedata.normalize("NFD", name.translate(TWO_IN_ONE))
    return [(0, SIGNS.index(one)) if one in SIGNS else (1, ord(one)) for one in plain if one not in "-'" and not unicodedata.combining(one)], name


def folders(kind, files, haks=()):
    """{(folder, folder in it): its number} of a palette: where a blueprint shows"""
    out, name = {}, f"{FILES[kind]}palcus.itp"

    def walk(entries, path):
        for entry in entries:
            if "RESREF" not in entry:
                if "ID" in entry:
                    out[(*path, shown(entry))] = int(entry["ID"])
                walk(entry.get("LIST", []), [*path, shown(entry)])
    walk(load_gff(files.get(name) or found_file(name.replace("cus", "std"), haks)[0])[0].get("MAIN", []), [])
    return out


def rows(kind, files, haks=()):
    """[{path, resref, tab, cr}] of one palette. files: the resources of the module, for its own blueprints."""
    out = []
    for tab, name in (("Standard", f"{FILES[kind]}palstd.itp"), ("Custom", f"{FILES[kind]}palcus.itp")):
        try:
            data = files.get(name) or found_file(name, haks)[0]
        except ValueError:
            continue
        out += [{**row, "path": [*row["path"]], "tab": tab} for row in rows_of(data, own)]
    return out


def called(rows, name):
    """The row with this file name or this name that people see, or None. Do several have it, then the user's own, and after that the plainest: the game has fifteen placeables called "Chest", and the
    first of them is half buried in sand"""
    said = name.strip().lower()
    hits = [row for row in rows if row["resref"].lower() == said] or [row for row in rows if row["path"][-1].lower() == said]

    def far(row):
        code = row["resref"].lower()
        plainly = re.sub(r"^(?:nw_|x\d_)?(?:plc_|it_)?|\d+$", "", code) == re.sub(r"\W", "", said)  # plc_chest1, and not nw_plc_chestburd
        return row["tab"] != "Custom", not plainly, len(code) if plainly else 0
    return min(hits, key=far, default=None)


@functools.lru_cache(maxsize=40)
def rows_of(data, texts):
    """The rows of one palette file. That of the game's items has 2754, and one call looks into it many times. texts: who tells the module's own texts, for they may be others in another module"""
    out = []

    def walk(entries, path):
        for entry in entries:
            name = shown(entry) or str(entry.get("RESREF", ""))
            if "RESREF" in entry:
                out.append({"path": [*path, name], "resref": str(entry["RESREF"]), **({"cr": round(float(entry["CR"]), 2)} if "CR" in entry else {})})
            walk(entry.get("LIST", []), [*path, name])
    walk(load_gff(data)[0].get("MAIN", []), [])
    return out
