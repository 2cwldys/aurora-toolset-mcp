"""Understands 2da tables and haks: what a column means and points to, a row in words, what is broken, what belongs together, and tables of several haks made one."""
import difflib
import functools
import re
import struct
import time
from collections import Counter, defaultdict
from pathlib import Path

import claims
import content
import hakbox
from hakfile import Hak
import meanings
import palette
import walk
from gamepictures import ICONS, odd_sides
from hakbox import Table, spans, table_name
from module_check import load_gff
from tilebook import base, shipped
from gamemodels import meshes

MODELS, PICTURES, SOUNDS, SCRIPTS = ("mdl",), ("tga", "dds", "plt"), ("wav", "bmu"), ("ncs", "nss")
KINDS = {"mdl": "model", "tga": "picture", "dds": "picture", "plt": "picture", "wav": "sound", "ncs": "script", "nss": "script", "2da": "table", "uti": "item", "utc": "creature", "utd": "door",
         "utp": "placeable", "utm": "shop", "ssf": "voice", "set": "tileset", "ids": "tileset", "mtr": "material", "shd": "shader"}
SAME = {"picture": PICTURES, "sound": SOUNDS, "script": SCRIPTS, "tileset": ("set",)}
NUMBER = re.compile(r"-?\d+(\.\d+)?|0x[0-9a-fA-F]+")
OWN_TEXT = 0x1000000  # numbers from here on are texts of the module's own .tlk


class Shelf:
    """The files of some haks, the first one first, and below them the game's. module: names of the files in the module, which a table may speak of, too.
    for_others: only what other players have as well, so nothing from this user's own folders"""
    def __init__(self, haks=(), module=(), for_others=False):
        self.haks, self.game, self.tables, self.archives = [h.lower().removesuffix(".hak") for h in haks], shipped() if for_others else base(), {}, {}
        for hak in self.haks:
            if (path := hakbox.hak_path(hak)).is_file():
                self.archives[hak] = Hak(path)
        self.names = {hak: {n.lower(): n for n in archive.filenames} for hak, archive in self.archives.items()}
        self.endings = defaultdict(set)
        for names in (self.game, *self.names.values(), module):
            for name in names:
                stem, _, ending = name.lower().rpartition(".")
                self.endings[stem].add(ending)

    def holders(self, name):
        return [hak for hak in self.haks if name in self.names.get(hak, ())]

    def get(self, name):
        if holders := self.holders(name):
            return self.archives[holders[0]][self.names[holders[0]][name]]
        return self.game[name] if name in self.game else None

    def table(self, name):
        name = table_name(name)
        if name not in self.tables:
            try:
                data = self.get(name)
                self.tables[name] = Table(data) if data else None
            except ValueError:
                self.tables[name] = None
        return self.tables[name]

    @functools.cache
    def original(self, name):
        """The game's own version of a table, or None"""
        try:
            return Table(self.game[name]) if name in self.game else None
        except ValueError:
            return None


# ---- what a column is ------------------------------------------------------------
class Column:
    """kind: text (a number of the game's texts), file, row (of another table), table, choice, number or name; ending: the usual file; to: the other table"""
    def __init__(self, shelf, table, name, index):
        plain, header = name.removesuffix(".2da"), table.columns[index]
        self.name, (_, known) = header, meanings.columns_of(plain)
        self.means, to = known.get(header.lower(), ("", None))
        self.to, _, back = (to or "").partition("-")
        self.back = int(back or 0)  # some count from 1
        own = shelf.original(table_name(name))
        cells = [r[index] for r in table.rows if index < len(r) and r[index] is not None]
        if own:  # what is usual says the game's own table, not one that may be broken
            at = next((n for n, c in enumerate(own.columns) if c.lower() == header.lower()), None)
            cells = at is not None and [r[at] for r in own.rows if r[at] is not None] or cells
        self.values = Counter(cells)
        words = [v for v in self.values if not NUMBER.fullmatch(v)]
        self.kind, self.ending, self.share = "name", None, 0
        if self.to:
            self.kind = "row"
        elif words and len(words) * 2 >= len(self.values):
            found = Counter(KINDS[e] for v in words for e in {min(k) for k in [shelf.endings.get(v.lower(), set()) & set(KINDS)] if k})
            kind, hits = found.most_common(1)[0] if found else ("", 0)
            if hits >= 0.6 * len(words):
                self.kind, self.ending, self.share = "table" if kind == "table" else "file", kind, hits / len(words)
            elif len(self.values) <= 12:
                self.kind = "choice"
        elif self.values and all(NUMBER.fullmatch(v) for v in self.values):
            whole = [int(v) for v in self.values if v.isdigit()]
            large = [v for v in whole if v >= 100]
            named = re.search(r"(?i)str_?ref|name|desc|plural|lower|text|^feat$|statref|biography|^short$|altmessage", header)
            if named and whole and len(large) * 2 >= len(whole) and sum(bool(palette.text_of(v)) for v in large[:40]) >= 0.5 * len(large[:40]):
                self.kind = "text"
            else:
                self.kind = "choice" if len(self.values) <= 8 else "number"

    def usual(self):
        if self.kind in ("choice", "row") and len(self.values) <= 14:
            return "values " + ", ".join(f"{v} ({n}x)" for v, n in self.values.most_common(14))
        if self.kind == "number":
            numbers = sorted(float(v) if "x" not in v.lower() else int(v, 16) for v in self.values.elements())
            return f"{numbers[0]:g} to {numbers[-1]:g}, usually {numbers[len(numbers) // 2]:g}" if numbers else ""
        return f"for example {', '.join(v for v, _ in self.values.most_common(3))}" if self.values else "never used"

    def what(self):
        kind = {"text": "text in the game, by number", "file": f"name of a {self.ending}", "table": "name of another table", "row": f"row of {self.to}.2da", "choice": "", "number": "", "name": ""}[self.kind]
        return ", ".join(w for w in (self.means, kind) if w)


def label(table, number):
    """What people call a row"""
    if table is None or not 0 <= number < len(table.rows):
        return None
    row = table.rows[number]
    if hakbox.unused(row):
        return None
    at = next((n for n, c in enumerate(table.columns) if c.lower() in ("label", "lable", "featlabel", "skilllabel", "scriptingname")), 0)
    name = row[at] or next((c for c in row if c), None)
    if name and name.isdigit():
        name = text(int(name)) or name
    return name


def text(number, custom=None):
    if number >= OWN_TEXT:
        return (custom or {}).get(number - OWN_TEXT) or palette.text_of(number) or f"text {number - OWN_TEXT} of the module's own .tlk"
    return palette.text_of(number)


def told(shelf, column, value, short=90):
    """-> (what a cell says in words, what is wrong with it or None)"""
    if value is None:
        return "", None
    if column.kind == "text" and value.isdigit():
        words = text(int(value))
        return (f'"{words[:short]}{"..." if len(words) > short else ""}"', None) if words else ("", None if value in column.values or value == "0" else f"there is no text {value}")
    if column.kind == "row" and re.fullmatch(r"-?\d+", value):
        number = int(value) - column.back
        if number < 0:
            return "none", None
        other = shelf.table(column.to)
        if column.to == "feat" and number >= 65536:  # a choice of a feat
            number %= 65536
        name = label(other, number)
        if other is None or name:
            return (f"{column.to} {number}" + (f" {name}" if name else ""), None)
        return "", None if value in column.values else f"{column.to}.2da has no row {number}" if number >= len(other.rows) else f"row {number} of {column.to}.2da is empty"
    if column.kind in ("file", "table") and not NUMBER.fullmatch(value):
        endings = {"table": ("2da",)}.get(column.ending) or SAME.get(column.ending) or [e for e, k in KINDS.items() if k == column.ending]
        if set(endings) & shelf.endings.get(value.lower(), set()):
            return "", None
        return "", f"there is no {column.ending} {value}" if column.share > 0.9 and value not in column.values else None
    return "", None


def chosen(means, value):
    """Of a list such as "S 8 m, M 20 m" only what this value says; "added up" is taken apart"""
    head, _, rest = means.partition("added up: ")
    if rest and not head and NUMBER.fullmatch(value):
        number, bits = int(value, 0) if "." not in value else 0, []
        for part in rest.split(", "):
            if bit := re.match(r"(0x[0-9a-fA-F]+|\d+) (.+)", part):
                bits += [bit[2]] if number & int(bit[1], 0) else []
        return ", ".join(bits) or "none"
    parts = [m.groups() for p in means.split(", ") if (m := re.match(r"(?:.*: )?(-?\w+)(?: and \w+)?:? (.+)", p))]
    if yes := re.match(r"1: (.+)", means):
        return yes[1] if value == "1" else f"no: {yes[1]}" if value == "0" else means
    if len(parts) > 1 and (hit := [w for v, w in parts if v.lower() == value.lower()]):
        return hit[0]
    return means


def columns(shelf, name):
    table = shelf.table(name)
    return [Column(shelf, table, table_name(name), n) for n in range(len(table.columns))]


# ---- a whole table, and one row -----------------------------------------------------
def pointed_at_by(shelf, name):
    """[(table, column)] whose numbers are rows of this table"""
    plain, out = name.removesuffix(".2da"), []
    here = lambda words: ">" in words and words.rpartition(">")[2].partition("-")[0] == plain
    for table, cells in meanings.COLUMNS.items():
        out += [(table, c) for c, words in cells.items() if here(words)]
    for pattern, _, cells in meanings.FAMILIES:
        for column, words in cells.items():
            if here(words):
                out += [(n[:-4], column) for n in sorted(shelf.game) if n.endswith(".2da") and re.fullmatch(pattern, n[:-4])]
    return out


def found_row(table, wanted):
    """A number, or what somebody calls it"""
    if re.fullmatch(r"\d+", str(wanted)):
        if int(wanted) >= len(table.rows):
            raise ValueError(f"There is no row {wanted}: the table has rows 0 to {len(table.rows) - 1}")
        return int(wanted)
    plain = lambda v: re.sub(r"[^a-z0-9]+", "", str(v).lower())
    names = {}
    for n in range(len(table.rows)):
        for cell in (label(table, n), *[c for c in table.rows[n][:4] if c]):
            names.setdefault(plain(text(int(cell)) if cell and cell.isdigit() and int(cell) > 100 else cell or ""), n)
    key = plain(wanted)
    if key in names:
        return names[key]
    near = [n for n in names if key and key in n] or difflib.get_close_matches(key, names, 8, 0.6)
    if len(near) == 1:
        return names[near[0]]
    raise ValueError(f"No row is called {wanted!r}." + (f" Similar: {', '.join(f'{names[n]} {label(table, names[n])}' for n in near[:12])}" if near else ""))


def about_table(shelf, name):
    """What it is for, what each column means, and where there is room"""
    name, table = table_name(name), shelf.table(name)
    if table is None:
        near = difflib.get_close_matches(name, [n for n in shelf.game if n.endswith(".2da")], 8, 0.6)
        raise ValueError(f"There is no {name} in the module's haks or the game." + (f" Similar: {', '.join(near)}" if near else ""))
    holders, about = shelf.holders(name), meanings.columns_of(name[:-4])[0]
    out = [f"{name}, from {f'the hak {holders[0]}' if holders else 'the base game'}: {len(table.rows)} rows. {about + '.' if about else ''}".strip()]
    if len(holders) > 1:
        out.append(f"CONFLICT: {', '.join(holders)} all have it, and only {holders[0]}'s counts. merge_2da makes one of them.")
    out += [f"Note: {note}" for note in table.notes]
    for column in columns(shelf, name):
        out.append(f"- {column.name}: " + "; ".join(w for w in (column.what(), column.usual()) if w))
    if users := pointed_at_by(shelf, name):
        by = defaultdict(list)
        for other, column in users:
            by[other].append(column)
        out.append("Its rows are used by: " + "; ".join(f"{t} ({', '.join(c[:4])}{' ...' if len(c) > 4 else ''})" for t, c in list(by.items())[:12])
                   + (f"; and {len(by) - 12} more tables" if len(by) > 12 else "") + ".")
    if free := hakbox.room(table):
        out.append(f"Free for your own rows: {spans(free)}. change_2da with \"row\": \"new\" takes the first one.")
    else:
        out.append("New rows go to the end.")
    if others := claims.told(name):
        out.append(f"Reserved by other makers of content, and \"new\" keeps clear of them if it can: {others}.")
    return "\n".join(out)


def about_row(shelf, name, wanted):
    """Every cell in words, what is broken, and what uses this row"""
    name = table_name(name)
    if shelf.table(name) is None:
        return about_table(shelf, name)
    table = shelf.table(name)
    number = found_row(table, wanted)
    row, wrong, out = table.rows[number], [], []
    origin = shelf.holders(name)
    out.append(f"{name} row {number}, {label(table, number) or 'empty'} (from {f'the hak {origin[0]}' if origin else 'the base game'})")
    for column, value in zip(columns(shelf, name), row):
        if value is None:
            continue
        said, problem = told(shelf, column, value, 300)
        if problem:
            wrong.append(f"{column.name}: {problem}")
        if column.kind == "file" and not problem:
            said = said or f"a {column.ending}"
        out.append(f"- {column.name} = {value}" + "".join(f"; {w}" for w in (said, chosen(column.means, value)) if w))
    if empty := [c for c, v in zip(table.columns, row) if v is None]:
        out.append(f"Empty: {', '.join(empty)}")
    if origin and (before := shelf.original(name)):
        if number < len(before.rows):
            changed = [f"{c} {before.rows[number][before.column(c)] or '****'} -> {v or '****'}" for c, v in zip(table.columns, row)
                       if c in before.columns and before.rows[number][before.column(c)] != v]
            out.append(f"Changed from the game's: {', '.join(changed)}" if changed else "The same as the game's.")
        else:
            out.append("The game itself has no such row.")
    users = []
    for other, column in pointed_at_by(shelf, name):
        there = shelf.table(other)
        if there is None or column.lower() not in [c.lower() for c in there.columns]:
            continue
        at, counted = there.column(column), 1 if meanings.COLUMNS.get(other, {}).get(column, "").endswith("-1") else 0
        users += [f"{other} {n} {label(there, n) or ''}".strip() + f" ({column})" for n, r in enumerate(there.rows) if r[at] and r[at].isdigit() and (
            int(r[at]) - counted == number or name == "feat.2da" and int(r[at]) >= 65536 and int(r[at]) % 65536 == number)]
    if users:
        out.append(f"Used by {len(users)} rows of other tables: {'; '.join(users[:15])}{' ...' if len(users) > 15 else ''}")
    out += [f"BROKEN: {w}" for w in wrong]
    return "\n".join(out)


def broken(shelf, name, rows=None, most=12):
    """What rows of a table point to that isn't there. rows: only these, else those that differ from the game's"""
    table, out = shelf.table(name), []
    if table is None:
        return [f"{table_name(name)} can't be read"]
    if rows is None:
        own = shelf.original(table_name(name))
        rows = [n for n, r in enumerate(table.rows) if own is None or n >= len(own.rows) or r != own.rows[n]]
    kinds = columns(shelf, name) if rows else []
    for n in rows:
        for column, value in zip(kinds, table.rows[n]):
            if problem := told(shelf, column, value)[1]:
                out.append(f"row {n} {label(table, n) or ''}".strip() + f", {column.name}: {problem}")
    return out[:most] + ([f"and {len(out) - most} more"] if len(out) > most else [])


def beside_the_game(shelf, name):
    """What a table of a hak lost or holds in an odd place, beside the game's own -> ([what is broken], [what is only worth knowing])"""
    table, first, wrong, notes = shelf.table(name), shelf.original(table_name(name)), [], []
    if table is None or first is None:
        return wrong, notes
    empty = hakbox.unused
    called = lambda one, rows: ", ".join(filter(None, (label(one, n) for n in rows[:3]))) + " and others" * (len(rows) > 3)
    if cut := [n for n in range(len(table.rows), len(first.rows)) if not empty(first.rows[n])]:
        wrong.append(f"{name} ends at row {len(table.rows) - 1}, and the game's own at {len(first.rows) - 1}. {len(cut)} rows are gone with that ({called(first, cut)}), and what uses them is broken. "
                     f'merge_2da(["{name.removesuffix(".2da")}"], "my_merged") puts them in again')
    if gone := [n for n, (own, old) in enumerate(zip(table.rows, first.rows)) if empty(own) and not empty(old)]:
        notes.append(f"{name}: nothing stands in row {hakbox.spans(gone)}, where the game has {called(first, gone)}. If nobody wanted that, what uses them is broken")
    if lacks := [column for column in first.columns if column.lower() not in {own.lower() for own in table.columns}]:
        notes.append(f"{name} was made for an older game, it has no column {', '.join(lacks[:6])}{' and others' * (len(lacks) > 6)}")
    new = [n for n, row in enumerate(table.rows) if not empty(row) and (n >= len(first.rows) or empty(first.rows[n]))]
    if (at := next((n for n, column in enumerate(table.columns) if column.lower() in ("label", "lable")), None)) is not None and new:
        rows = defaultdict(list)
        for n, row in enumerate(table.rows):
            if row[at]:
                rows[row[at].lower()].append(n)
        if double := [them for them in rows.values() if len(them) > 1 and not set(new).isdisjoint(them)]:
            notes.append(f"{name}: " + "; ".join(f"rows {hakbox.spans(them)} are all called {table.rows[them[0]][at]}" for them in double[:4]) + f"{' and others' * (len(double) > 4)}. In a list nobody can tell them apart")
    if (free := hakbox.room(first)) and (early := [n for n in new if n < free[0]]):
        notes.append(f"{name}: row {hakbox.spans(early)} ({called(table, early)}) stands where the next update of the game may put something of its own. It keeps {free[0]} to {free[-1]} free for what users make")
    return wrong, notes


# ---- haks -------------------------------------------------------------------------------
def bones_from(data):
    """The model whose movements it takes over"""
    if data[:4] == b"\0\0\0\0":
        return data[180:244].split(b"\0")[0].decode("latin1").lower()
    found = re.search(rb"(?mi)^\s*setsupermodel\s+\S+\s+(\S+)", data)
    return found[1].decode("latin1").lower() if found else "null"


def of_model(data):
    """-> (pictures it shows, the model it takes its movements from, how many faces are drawn)"""
    drawn = meshes(data)
    return {p for p, _ in drawn} - {"", "null"}, bones_from(data).replace("null", ""), len(drawn)


MANY = 10_000  # faces of a model, see https://nwn.wiki/x/Q4NGAg


def of_set(data, has=lambda model: True, doors=None):
    """What is wrong in the .set file of a tileset. The toolset doesn't forgive any of it: it stumbles as soon as the tile is laid, or the area opened"""
    parts, out = [], []
    for line in data.decode("latin1").splitlines():
        line = line.split(";")[0].strip()
        if head := re.fullmatch(r"\[\s*(.+?)\s*\]", line):
            parts.append((head[1].lower(), {}))
        elif parts and "=" in line:
            key, _, value = line.partition("=")
            parts[-1][1][key.strip().lower()] = value.strip()
    whole, number = dict(parts), lambda text, usual=None: int(text) if re.fullmatch(r"-?\d+", text or "") else usual
    some = lambda numbers: ", ".join(map(str, sorted(numbers)[:8])) + " ..." * (len(numbers) > 8)
    for one in ("tile", "group"):
        many, there = number(whole.get(f"{one}s", {}).get("count")), Counter(int(hit[1]) for name, _ in parts if (hit := re.fullmatch(one + r"(\d+)", name)))
        if many is None:
            out.append(f"[{one.upper()}S] has no Count")
            continue
        if more := {n for n in there if n >= many}:
            out.append(f"[{one.upper()}S] Count={many}, but there {'are' if len(more) > 1 else 'is'} {one} {some(more)}, too")
        if gone := set(range(many)) - set(there):
            out.append(f"{one} {some(gone)} {'are' if len(gone) > 1 else 'is'} missing, for [{one.upper()}S] Count={many}")
        if twice := {n for n, times in there.items() if times > 1}:
            out.append(f"{one} {some(twice)} {'are' if len(twice) > 1 else 'is'} there twice")
    many = number(whole.get("tiles", {}).get("count"), 0)
    for name, keys in whole.items():
        if re.fullmatch(r"tile\d+", name):
            if not keys.get("model"):
                out.append(f"{name} names no Model")
            elif not has(keys["model"].lower()):
                out.append(f"{name}: there is no model {keys['model']}")
        elif hit := re.fullmatch(r"(tile\d+)door\d+", name):
            if doors is not None and (kind := number(keys.get("type"), 0)) and not doors(kind):
                out.append(f"{hit[1]}: doortypes.2da has no row {kind} for its door")
        elif re.fullmatch(r"group\d+", name):
            laid, room = [number(value) for key, value in keys.items() if re.fullmatch(r"tile\d+", key)], number(keys.get("rows"), 0) * number(keys.get("columns"), 0)
            title = f"{name} ({keys.get('name', '')})"
            if len(laid) != room or not room:
                out.append(f"{title}: {len(laid)} tiles for {keys.get('rows')} x {keys.get('columns')}")
            if bad := {n for n in laid if n is None or not -1 <= n < many}:
                out.append(f"{title}: there is no tile {', '.join(map(str, bad))}")
            if number(keys.get("tile0")) == -1:
                out.append(f"{title}: its first tile can't be left open (-1)")
    general = whole.get("general", {})
    if number(general.get("hasheighttransition"), 0) and not re.search(r"[1-9]", general.get("transition", "")):
        out.append("[GENERAL] has HasHeightTransition=1, but Transition=0: no feature can be placed then")
    return out


def of_walk_map(text):
    """How many meters the walk map of a tile reaches beyond its 10 x 10 m"""
    return max((abs(part) - 5 for corners, _ in walk.triangles(text) for spot in corners for part in spot[:2]), default=0)


def of_material(data):
    """The pictures an .mtr file names"""
    return [hit[1].decode("latin1").lower() for hit in re.finditer(rb"(?mi)^\s*texture\d+\s+(\S+)", data) if hit[1].lower() != b"null"]


ROW_OF = {"utp": ("placeables", "Appearance"), "utc": ("appearance", "Appearance_Type"), "uti": ("baseitems", "BaseItem")}


def check(shelf, hak, seconds=50):
    """What in a hak belongs together, what is missing, what is broken, and what nothing uses"""
    hak, begun = hak.lower().removesuffix(".hak"), time.time()
    if hak not in shelf.archives:
        hakbox.files_of(hakbox.hak_path(hak))  # says what there is
    names, archive = shelf.names[hak], shelf.archives[hak].in_memory()
    size = hakbox.hak_path(hak).stat().st_size
    kinds = Counter(n.rsplit(".", 1)[-1] for n in names)
    out = [f"{hak}.hak: {len(names)} files, {size / 1e6:.1f} MB. " + ", ".join(f"{n} {k}" for k, n in kinds.most_common(12))]
    wrong, used, unread, things = [], set(), 0, []
    # models: their pictures and movements
    lacking = defaultdict(list)
    for name in sorted(n for n in names if n.endswith(".mdl")):
        if time.time() - begun > seconds:
            unread += 1
            continue
        try:
            shown, older, faces = of_model(archive[names[name]])
        except (struct.error, ValueError, IndexError, UnicodeDecodeError) as problem:
            wrong.append(f"{name} can't be read as a model ({problem})")
            continue
        used |= {name[:-4], older, *shown}
        if faces > MANY:
            things.append(f"{name} has {faces} faces. With more than {MANY} the toolset can stumble over it: simplify it, or make two of it")
        for picture in shown:
            if not shelf.endings.get(picture, set()) & {*PICTURES, "mtr"}:
                lacking[f"the picture {picture}"].append(name)
        if older and "mdl" not in shelf.endings.get(older, set()):
            lacking[f"the model {older}, which has its movements"].append(name)
    wrong += [f"{', '.join(models[:4])}{f' and {len(models) - 4} more' if len(models) > 4 else ''}: {what} is missing" for what, models in lacking.items()]
    # tables: rows that point to nothing, and what they use
    rows_with = defaultdict(list)
    for name in sorted(n for n in names if n.endswith(".2da")):
        table = shelf.table(name) if shelf.holders(name)[0] == hak else None
        if table is None:
            if shelf.holders(name)[0] != hak:
                things.append(f"{name} has no effect: {shelf.holders(name)[0]} is higher in the list and has it too. merge_2da joins them")
            else:
                wrong.append(f"{name} can't be read as a table")
            continue
        wrong += [f"{name}, {w}" for w in broken(shelf, name, most=6)]
        lost, odd_rows = beside_the_game(shelf, name)
        wrong += lost
        things += odd_rows
        for number, row in enumerate(table.rows):
            for cell in row:
                if cell and not cell.isdigit():
                    used.add(cell.lower())
                    if f"{cell.lower()}.mdl" in names and not name.endswith("snds.2da"):
                        rows_with[cell.lower()].append(f"{name[:-4]} {number}")
        wrong += [f"{name}: {note}" for note in table.notes]
        if name == "phenotype.2da":
            wrong += [f"{name}, row {n} {label(table, n) or ''}: it has no Name, so the toolset takes this body from everybody it saves. change_2da gives it one, such as {hakbox.NORMAL}" for n in hakbox.nameless(table)]
    # pictures of bodies, and their sides
    odd = {}
    for name in sorted(n for n in names if n.endswith(".dds")):
        if time.time() - begun > seconds:
            break
        if size_ := odd_sides(archive[names[name]]):
            odd[name] = size_
        if (part := re.match(r"(p[mf][a-z])[1-9]\d*(_.+)\.dds$", name)) and f"{name[:-4]}.mdl" in names and "plt" not in shelf.endings[name[:-4]]:
            usual = f"{part[1]}0{part[2]}"
            same = [file for file in (f"{usual}.plt", f"{usual}.dds") if (held := shelf.holders(file))]
            if not same or same[0] in names and archive[names[same[0]]] != archive[names[name]]:
                wrong.append(f"{name}: the toolset takes this picture from {usual}, which {'is another one' if same else 'is not there, so the part is like silver'}. Put a copy in under that name")
    if odd:
        things.append(f"{', '.join(f'{name} ({wide} x {high})' for name, (wide, high) in [*odd.items()][:4])}{f' and {len(odd) - 4} more' if len(odd) > 4 else ''}: the sides of a .dds should be powers "
                      "of two, for its smaller versions halve them. make_hak with this file mends it in a hak of your own")
    # blueprints: do their rows and scripts exist
    for name in sorted(n for n in names if n[-3:] in ROW_OF):
        try:
            fields = load_gff(archive[names[name]])[0]
        except (ValueError, struct.error, KeyError) as problem:
            wrong.append(f"{name} can't be read ({problem})")
            continue
        table, field = ROW_OF[name[-3:]]
        if (there := shelf.table(table)) is not None and field in fields and not label(there, int(fields[field])):
            wrong.append(f"{name}: {table}.2da has no row {int(fields[field])}")
        for key, value in fields.items():
            if key.startswith("On") and value and not shelf.endings.get(str(value).lower(), set()) & {"ncs"}:
                things.append(f"{name}: the script {value} ({key}) isn't in the haks or the game, so the module must have it")
    # tilesets and materials, which the toolset stumbles over
    kinds_of_doors = shelf.table("doortypes")
    for name in sorted(n for n in names if n.endswith(".set") and shelf.holders(n)[0] == hak):
        wrong += [f"{name}, {w}" for w in of_set(archive[names[name]], lambda model: "mdl" in shelf.endings.get(model, ()), lambda kind: not kinds_of_doors or kind < len(kinds_of_doors.rows))]
    for name in sorted(n for n in names if n.endswith(".mtr")):
        for picture in dict.fromkeys(of_material(archive[names[name]])):
            used.add(picture)
            if len(picture) > 16:
                wrong.append(f"{name}: the name {picture} has more than 16 characters. The toolset breaks over that (\"Pure virtual function called\")")
            elif not shelf.endings.get(picture, set()) & {*PICTURES}:
                wrong.append(f"{name}: the picture {picture} is missing")
    if "lightcolor.2da" in names and (own := shelf.table("lightcolor")) and (first := shelf.original("lightcolor.2da")) and len(own.rows) > len(first.rows):
        wrong.append(f"lightcolor.2da has {len(own.rows)} rows, the game's {len(first.rows)}: with more, the toolset stumbles as soon as somebody opens Tile Properties")
    # what belongs together
    tiles = {m.lower() for n in names if n.endswith(".set") for m in re.findall(r"(?mi)^\s*Model\s*=\s*(\S+)", archive[names[n]].decode("latin1"))}
    complete = Counter()
    for stem in sorted({n[:-4] for n in names if n.endswith(".mdl")}):
        if stem in tiles:
            complete["tiles" if f"{stem}.wok" in names else "tiles WITHOUT a walk map"] += 1
            if f"{stem}.wok" in names and (far := of_walk_map(archive[names[f"{stem}.wok"]].decode("latin1"))) > 0.3:
                things.append(f"{stem}.wok reaches {far:.1f} m beyond its tile. The toolset can stumble over that")
        elif stem in rows_with:
            kind = rows_with[stem][0].split()[0]
            complete[{"placeables": "placeables", "appearance": "creatures", "genericdoors": "doors", "doortypes": "doors"}.get(kind, f"models of {kind}.2da")] += 1
            if kind == "placeables" and "pwk" not in shelf.endings[stem]:
                things.append(f"{stem} has no walk map (.pwk), so people walk through it")
            if kind in ("genericdoors", "doortypes") and "dwk" not in shelf.endings[stem]:
                wrong.append(f"{stem} is a door without a walk map (.dwk)")
    if complete:
        out.append("Complete things: " + ", ".join(f"{n} {what}" for what, n in complete.most_common()) + ".")
    if missing := [t for t in tiles if "mdl" not in shelf.endings.get(t, set())]:
        wrong.append(f"tiles without a model: {', '.join(sorted(missing)[:10])}")
    drawn = lambda stem: ICONS.match(stem) or re.match(r"(po_|mi_|p[mf][a-z]\d_|w[a-z]{4}_|helm_|cloak_|gui|fnt)", stem)
    idle = sorted({n[:-4] for n in names if n[-3:] in PICTURES} - used)
    idle = [n for n in idle if not drawn(n) and "mdl" not in shelf.endings[n]] if not unread and "set" not in kinds and "mtr" not in kinds and "txi" not in kinds else []
    if idle:
        things.append(f"{len(idle)} pictures that nothing in this hak uses: {', '.join(idle[:15])}{' ...' if len(idle) > 15 else ''}")
    heavy = sorted(((archive_size(archive, names[n]), n) for n in names), reverse=True)[:3] if size > 5e7 else []
    if heavy:
        things.append("The largest files: " + ", ".join(f"{n} {s / 1e6:.1f} MB" for s, n in heavy))
    out += [f"BROKEN: {w}" for w in wrong[:40]] + ([f"... and {len(wrong) - 40} more broken things"] if len(wrong) > 40 else []) + [f"Note: {t}" for t in things[:20]]
    if unread:
        out.append(f"{unread} models were not looked at, because it took too long.")
    if not wrong:
        out.append("Nothing is broken or missing" + (" in what was looked at." if unread else "."))
    return "\n".join(out)


def archive_size(archive, name):
    try:
        return len(archive[name])
    except (OSError, KeyError):
        return 0


def order(shelf):
    """What several haks have, and which one counts"""
    double = defaultdict(list)
    for hak in shelf.haks:
        for name in shelf.names.get(hak, ()):
            double[name].append(hak)
    pairs = defaultdict(list)
    for name, haks in double.items():
        if len(haks) > 1:
            pairs[tuple(haks)].append(name)
    out = [f"{haks[0]} wins over {', '.join(haks[1:])}: {', '.join(sorted(names, key=lambda n: (not n.endswith('.2da'), n))[:12])}{f' and {len(names) - 12} more' if len(names) > 12 else ''}"
           for haks, names in sorted(pairs.items(), key=lambda p: -len(p[1]))]
    tables = sorted({n for names in pairs.values() for n in names if n.endswith(".2da") and loses(shelf, n, double[n])})
    if tables:
        out.append(f"Tables don't add up, so rows are lost. merge_2da(...) for: {', '.join(tables)}")
    if gone := [h for h in shelf.haks if h not in shelf.archives]:
        out.append(f"BROKEN: these haks aren't installed: {', '.join(gone)}")
    return out


# ---- tables of several haks made one ----------------------------------------------------
def loses(shelf, name, haks):
    """Whether the first of these haks, which counts, lacks what another one changes in this table. After merge_2da it has all of it"""
    try:
        return merged(shelf, name, haks)[0].rows != Table(shelf.archives[haks[0]][shelf.names[haks[0]][name]]).rows
    except ValueError:  # one of them can't be read: check() tells which
        return True


def merged(shelf, name, haks):
    """The game's table with the changes of all these haks. The first hak wins where two change the same. -> (Table, what to say)"""
    name = table_name(name)
    versions = [(hak, Table(shelf.archives[hak][shelf.names[hak][name]])) for hak in haks if name in shelf.names.get(hak, ())]
    short = len(versions) == 1 and name in shelf.game and len(versions[0][1].rows) < len(shelf.original(name).rows)  # made for an older game: together with the one of today it has all rows
    if len(versions) < 2 and not short:
        raise ValueError(f"{name} is in {f'only one of them, {versions[0][0]}' if versions else 'none of them'}: there is nothing to merge")
    whole = Table(shelf.game[name]) if name in shelf.game else Table(versions[-1][1].data())
    first, by, clashes, said = [list(r) for r in whole.rows], {}, defaultdict(list), []
    nothing = hakbox.unused
    for hak, table in reversed(versions):  # the first hak last, so that it wins
        for column in table.columns:
            if column.lower() not in [c.lower() for c in whole.columns]:
                whole.columns.append(column)
                for row in (*whole.rows, *first):
                    row.append(None)
        there, count = [whole.column(c) for c in table.columns], 0
        while len(whole.rows) < len(table.rows):
            whole.rows.append([None] * len(whole.columns))
        for number, row in enumerate(table.rows):
            old = first[number] if number < len(first) else [None] * len(whole.columns)
            new = {at: cell for at, cell in zip(there, row) if cell != old[at]}
            if not new or nothing(row) and nothing(old):
                continue
            count += 1
            if number in by and nothing(old):  # two different things have the same number
                if any(whole.rows[number][at] != cell for at, cell in new.items()):
                    clashes[number].append((by[number], hak))
                    whole.rows[number] = [None] * len(whole.columns)
            elif number in by and any(whole.rows[number][at] not in (old[at], cell) for at, cell in new.items()):
                clashes[number].append((by[number], hak))
            for at, cell in new.items():
                whole.rows[number][at] = cell
            by[number] = hak
        said.append(f"{hak}: {count} rows")
    said = [f"{name} with the changes of " + "; ".join(reversed(said)) + f". {len(whole.rows)} rows."]
    for number, pairs in sorted(clashes.items())[:15]:
        said.append(f"CLASH in row {number}: {pairs[-1][1]} ({label(whole, number)}) wins over {pairs[0][0]}. "
                    + ("Both use the same number for different things: what the other one placed looks wrong. One of them needs new numbers." if number >= len(first) or nothing(first[number]) else ""))
    if len(clashes) > 15:
        said.append(f"... and {len(clashes) - 15} more clashes")
    return whole, said, len(clashes)
