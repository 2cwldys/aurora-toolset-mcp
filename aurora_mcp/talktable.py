"""The talk table of a module (.tlk) as a table with one column: each row is a text, and tables, people and things name it by its number. So a window and an agent read and change it like any other table.
A text that is used can't be emptied, for its number would mean nothing then. If the module uses the talk table of somebody else, such as the CEP's, that file stays as it is: the first change makes a
copy of it with a name of our own, in which all numbers mean what they did. Engine."""
import functools
import re
import struct

import creatures
import everywhere
import hakbox
import owntext
import reading
from filelist import named
from hakbox import erf
from module_check import load_gff
from nwn import gff

NAME, COLUMN = "talk table", "Text"
CALLED = re.compile(r"\s*(?:the\s+)?(?:(?:own|custom)\s+)?(?:talk[ _]?table|tlk)\s*", re.I)
NUMBER = re.compile(rb"(?<![\w.])(\d{8})(?![\w.])")
MOST = 60  # places that are named for one text
LONG = 160  # letters of a text in a list


def meant(table):
    return bool(CALLED.fullmatch(str(table)))


def ours(number):
    """Whether a number means a text of the module's own file, and none of the game's"""
    return owntext.FIRST <= number < 2 * owntext.FIRST


@functools.lru_cache(maxsize=60)
def _numbers(path, _):
    """{number: [(table, row, column)]} of all texts that the tables of a hak name"""
    out = {}
    with open(path, "rb") as file:
        held = erf.Reader(file)
        for name in held.filenames:
            data = held[name] if name.lower().endswith(".2da") else b""
            if not any(ours(int(one)) for one in NUMBER.findall(data)):  # quicker than to read each table
                continue
            try:
                table = hakbox.Table(data)
            except ValueError:
                continue
            for n, row in enumerate(table.rows):
                for at, cell in enumerate(row):
                    if cell and cell.isdigit() and ours(int(cell)):
                        out.setdefault(int(cell), []).append((name.lower()[:-4], n, table.columns[at]))
    return out


def _in_tables(number, haks):
    out, seen = [], set()
    for hak in haks:
        path = hakbox.hak_path(hak)
        if not path.is_file():
            continue
        for table, row, column in _numbers(str(path), path.stat().st_mtime_ns).get(number, ()):
            if table not in seen:
                out.append((table, row, column))
        seen |= {name.lower()[:-4] for name in hakbox.files_of(path, missing=()) if name.lower().endswith(".2da")}  # the same table of a hak below it doesn't count
    return out


def _said(node, number, way=()):
    """The ways to all texts below this node that have the number"""
    if isinstance(node, gff.CExoLocString):
        if int(node.strref) == number:
            yield way
    elif isinstance(node, dict | list):
        for at, value in node.items() if isinstance(node, dict) else enumerate(node):
            yield from _said(value, number, (*way, at))


def used(n, files, haks):
    """[[key of who shows this text, what it is called, how, the file]]"""
    number = owntext.FIRST + n
    out = [[f"table:{table}", f"{table}, row {row}", column, f"{table}.2da"] for table, row, column in _in_tables(number, haks)]
    bare, said = struct.pack("<I", number), re.compile(rf"\b(?:{number}|0x0*{number:x})\b".encode(), re.I)
    for name in sorted(files):
        data, end = files[name], name.rpartition(".")[2]
        if end == "nss":
            out += [[f"script:{name}", name, f"line {data.count(b'\n', 0, hit.start()) + 1}", name] for hit in [said.search(data)] if hit]
        elif bare in data and end in everywhere.TREES:
            root, lines = load_gff(data)[0], everywhere.lines_of(name, data)
            for way in _said(root, number):
                key, how = everywhere.place_of(name, way, lines)
                title = (creatures.called(root[way[0]][way[1]]) or reading.titled(root[way[0]][way[1]])) if key.startswith("thing:") else "The module" if key == "module" else named(name if end != "git" else f"{name[:-4]}.are", files)
                out.append([key, title, how, name])
    return out


def one(talk, haks, module=""):
    """Whole, as tablebook.one gives a table. talk: the name of the .tlk that the module uses, or "" """
    texts, own = owntext.read(talk), bool(talk) and owntext.is_ours(talk)
    notes = [] if not talk or own else [f"{talk}.tlk is somebody else's and stays as it is. Your first change makes a copy of it for this module, in which all numbers mean the same."]
    if not talk:
        notes = ["This module has no texts of its own yet. The first one makes the file for them."]
    mark = next((n for n, text in enumerate(texts) if str(text) == owntext.MARK), None)
    return {"name": NAME, "about": "Texts that tables and things name by a number, such as the name of an own race", "columns": [[COLUMN, "What players read"]], "rows": [[text or None] for text in map(str, texts)],
            "of": "" if own or not talk else f"{talk}.tlk", "also": [], "changed": {n: [] for n in range(mark + 1, len(texts))} if mark is not None else {}, "notes": notes, "into": talk if own else name_for(talk, module),
            "there": own, "haks": [*haks], "texts": True, "first": owntext.FIRST, "mark": mark}


def name_for(talk, module):
    """What a new file is called: after the module"""
    stem = re.sub(r"\W+", "_", module.lower().removesuffix("_agent")).strip("_")[:12] or "my"
    return stem if stem != talk.lower() else f"{stem}_own"


def row(n, talk, files, haks):
    """{"text", "number", "used", "many"} of one of them"""
    texts = owntext.read(talk)
    if not 0 <= n < len(texts):
        raise ValueError(f"There is no text {n}")
    those = used(n, files, haks)
    return {"text": str(texts[n]), "number": owntext.FIRST + n, "used": those[:MOST], "many": len(those), "lines": []}


def shown(talk, contains="", rows=None):
    """For an agent: the texts with their numbers"""
    texts = [str(one) for one in owntext.read(talk)]
    if not talk or not texts:
        return f"The module has no talk table of its own. change_2da(\"{NAME}\", [{{\"row\": \"new\", \"set\": {{\"{COLUMN}\": \"Frost dwarf\"}}}}], \"my_things\") begins one."
    first, last = (rows + rows[-1:])[:2] if rows else (0, len(texts) - 1)
    those = [n for n in range(max(0, first), min(len(texts), last + 1)) if texts[n] and (not contains or contains.lower() in texts[n].lower())]
    out = [f"{talk}.tlk: {len(texts)} texts{', made here' if owntext.is_ours(talk) else ', made by somebody else'}. A table names one by its number, {owntext.FIRST} + its row"]
    out += [f"row {n}, number {owntext.FIRST + n}: {' '.join(texts[n].split())[:LONG]}" for n in those[:80]]
    return "\n".join([*out, *([f"... and {len(those) - 80} more, say contains or rows"] if len(those) > 80 else [] if those else ["No text fits."])])


def changed(talk, changes, hak, files, haks):
    """-> (the owntext.Talk to save, [what was done]). Nothing is written yet"""
    book, done = owntext.Talk(talk, hak), []
    for change in changes:
        which, cells = change.get("row", "new"), {str(name).lower(): value for name, value in (change.get("set") or {}).items()}
        like = change.get("copy_of")
        if {*cells} - {COLUMN.lower()} or not cells and like is None:
            raise ValueError(f"A text is set as {{\"row\": 12, \"set\": {{\"{COLUMN}\": \"Frost dwarf\"}}}}, or with \"row\": \"new\". Nothing was changed.")
        words = cells.get(COLUMN.lower(), str(book.texts[int(like)]) if like is not None and 0 <= int(like) < len(book.texts) else None)
        words = "" if words is None else str(words)
        if which == "new":
            if not words:
                raise ValueError("A new text needs words. Nothing was changed.")
            number = book.add(words)
            done.append(f"row {number - owntext.FIRST} is new, number {number}: {words[:LONG]}")
            continue
        n = int(which)
        if not 0 <= n < len(book.texts):
            raise ValueError(f"There is no row {n}: the talk table has the rows 0 to {len(book.texts) - 1}. Nothing was changed.")
        if str(book.texts[n]) == owntext.MARK:
            raise ValueError("This row says that the file was made here, and stays. Nothing was changed.")
        if not words and (those := used(n, files, haks)):
            raise ValueError(f"Text {n} is used: {'; '.join(f'{title} ({how})' for _, title, how, _ in those[:4])}. Without it there would be no words. Nothing was changed.")
        before = str(book.texts[n])
        book.add(words, owntext.FIRST + n)
        done.append(f"row {n}, number {owntext.FIRST + n}: {before[:LONG] or 'empty'} -> {words[:LONG] or 'empty'}")
    return book, done
