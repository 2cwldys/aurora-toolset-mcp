"""Looks into haks and 2da tables, and makes and changes haks of our own. A hak made by anyone else is only ever read."""
import difflib
import functools
import os
import re
import shutil
import struct
import time
from collections import Counter
from pathlib import Path

from nwn import environ, erf
from nwn.res import RESTYPE_MAP, extension_to_restype
from nwn.types import FileMagic, GenderedLanguage, Language, Gender

import claims
import colortext
import footprint
import terrain
from hakfile import Hak, readable
from shelf import Hook
from terrain import found_file
from tilebook import base

MARK = "Made with aurora-toolset-mcp"  # in the description of our own haks: only those may be changed
NAME = re.compile(r"[a-z0-9_]{1,16}")
ENDINGS = sorted({*RESTYPE_MAP.values()})  # what the game takes: a folder of the user's holds other things, too, such as Thumbs.db
MINE = "my_things"  # the hak of the user that a tool takes when nobody names one
KEEP, ROOM = 10, 1e9  # older versions of a hak, and how much room they may take
BODIES, NORMAL = 9, "2223"  # so many rows phenotype.2da has in the game, and the text that names the first: "Normal"
after = Hook("hakbox.after")  # called with the path of every hak that was written


# ---- 2da tables ----------------------------------------------------------------
class Table:
    """A 2da table. An empty cell is None. Lines are kept as they are read: some tables in use are a little out of shape."""
    name = None  # its file, if it was found by its name

    def __init__(self, data):
        lines = [line for line in data.decode(colortext.WHOLE).replace("\r", "").split("\n") if line.strip()]
        if not lines or not lines[0].strip().upper().startswith("2DA V2"):
            raise ValueError("That is not a 2da table")
        self.default = lines.pop(1).strip() if len(lines) > 1 and lines[1].upper().lstrip().startswith("DEFAULT:") else None
        if len(lines) < 2:
            raise ValueError("The table has no columns")
        self.columns = lines[1].split()
        self.rows, self.notes, wide = [], [], len(self.columns)
        for number, line in enumerate(lines[2:]):
            cells = [quoted if quoted or not bare else bare for quoted, bare in re.findall(r'"([^"]*)"?|(\S+)', line)] if '"' in line else line.split()  # five times as fast, and appearance.2da has 15000 lines
            if cells[0] != str(number) and len(self.notes) < 5:
                self.notes.append(f"line {number} is labelled {cells[0]!r}: the game counts lines, so this is row {number}")
            cells = [None if c == "****" or not c else c for c in cells[1:]]
            if len(cells) > wide and len(self.notes) < 5:
                self.notes.append(f"row {number} has more cells than there are columns")
            self.rows.append(cells + [None] * (wide - len(cells)) if len(cells) < wide else cells)

    def column(self, name):
        return column_of(tuple(self.columns), name)

    def data(self):
        if len(self.rows) >= 2999:  # no padding, and each row is written once: of the 16000 in placeables.2da a new thing changes one
            lines = [" ".join(["", *self.columns]).rstrip(), *(f"{n} {row_text(*row)}".rstrip() for n, row in enumerate(self.rows))]
        else:
            grid = [["", *self.columns]] + [[str(n), *map(cell_text, row)] for n, row in enumerate(self.rows)]
            across = [max(len(row[i]) for row in grid if i < len(row)) for i in range(max(map(len, grid)))]
            lines = [" ".join(cell.ljust(across[i]) for i, cell in enumerate(row)).rstrip() for row in grid]
        return "\r\n".join(["2DA V2.0", self.default or "", *lines, ""]).encode(colortext.WHOLE)

    def copy(self):
        """One that may be changed"""
        new = object.__new__(Table)
        new.name, new.default, new.columns, new.rows, new.notes = self.name, self.default, [*self.columns], list(map(list.copy, self.rows)), [*self.notes]
        return new

    def row(self, number, columns=None):
        cells = zip(self.columns, self.rows[number])
        return f"{number}: " + (", ".join(f"{c}={v}" for c, v in cells if (v is not None if columns is None else c in columns)) or "(empty)")


def cell_text(what):
    return "****" if what in (None, "") else f'"{what}"' if re.search(r"\s", what) else what


@functools.lru_cache(maxsize=60000)
def row_text(*row):
    return " ".join(map(cell_text, row))


@functools.lru_cache(maxsize=2048)
def column_of(columns, name):
    """Which column has this name. A village asks that a quarter of a million times"""
    hits = [n for n, c in enumerate(columns) if c.lower() == name.lower()]
    if not hits:
        near = difflib.get_close_matches(name, columns, 5, 0.5)
        raise ValueError(f"There is no column {name!r}. " + (f"Do you mean {', '.join(near)}? " if near else "") + f"Columns: {', '.join(columns)}")
    return hits[0]


def table_name(name):
    name = name.lower().strip().removesuffix(".2da")
    if not NAME.fullmatch(name):
        raise ValueError(f"{name!r} can't be the name of a table: up to 16 letters, digits and _")
    return f"{name}.2da"


@functools.lru_cache(maxsize=64)
def apart(data):
    """A table is known by what is in its file, so one that was changed is another one. Some have 15000 rows, and for ten new people the same twenty tables are asked for again and again"""
    return Table(data)


@functools.lru_cache(maxsize=64)
def alike(name):
    """The tables of the game with such a name. Many ask for a table that only some modules have, and go on without it"""
    try:
        return difflib.get_close_matches(name, [n for n in base() if n.endswith(".2da")], 8, 0.6)
    except OSError:  # a folder of the game that is gone since then
        return []


SETTLED = 2e8  # nanoseconds: a hak that is younger may be written again within the same tick of the clock, and would look the same
at_hand = {}  # {(name, haks): (what it goes by, see terrain.sign_of, the Table, where it is from)}


def read_table(name, haks=()):
    """-> (Table, where it is from)"""
    name, haks = table_name(name), tuple(haks)
    try:
        sign = terrain.sign_of(name, haks) if found_file is terrain.found_file else None  # a test that gives files of its own changes them without any sign
    except (ValueError, OSError):  # there is none, or no game on this computer: found_file says which
        sign = None
    if sign and (kept := at_hand.get((name, haks))) and kept[0] == sign:  # not even its bytes are asked for again
        table = kept[1].copy()
        table.name = name
        return table, kept[2]
    try:
        data, origin = found_file(name, haks)
    except ValueError:
        near = alike(name)
        raise ValueError(f"There is no {name} in the module's haks or the game." + (f" Similar: {', '.join(near)}" if near else "")) from None
    table = apart(data)
    at_hand.pop((name, haks), None)
    if sign and not (len(sign) == 3 and isinstance(sign[2], int) and time.time_ns() - sign[2] < SETTLED):
        at_hand[name, haks] = sign, table, origin
    while len(at_hand) > 128:
        at_hand.pop(next(iter(at_hand)), None)
    table = table.copy()
    table.name = name
    return table, origin


def show_table(name, haks=(), contains="", rows=None, columns=None):
    """Rows of the table the game would use now, and which other haks have a version that loses."""
    table, origin = read_table(name, haks)
    if columns:
        columns = [table.columns[table.column(c)] for c in columns]
    holders = [hak for hak in haks if table_name(name) in files_of(hak_path(hak), missing=())]
    out = [f"{table_name(name)} from {origin}: {len(table.rows)} rows, columns {', '.join(table.columns)}"]
    if len(holders) > 1:
        out.append(f"CONFLICT: these haks of the module all have it, and only the first counts: {', '.join(holders)}")
    out += [f"Note: {note}" for note in table.notes]
    if others := claims.told(name):
        out.append(f"Reserved by others, and new rows keep clear of them: {others}")
    picked = range(len(table.rows))
    if rows:
        first, last = (rows + rows[-1:])[:2]
        picked = range(max(0, first), min(len(table.rows), last + 1))
    if contains:
        picked = [n for n in picked if any(contains.lower() in (cell or "").lower() for cell in table.rows[n])]
    if not rows and not contains:
        used = [n for n in picked if any(cell is not None for cell in table.rows[n])]
        out.append(f"{len(table.rows) - len(used)} rows are empty. The first and the last ones:" if len(used) > 12 else "All rows:")
        picked = used if len(used) <= 12 else used[:6] + used[-3:]
    out += [table.row(n, columns) for n in list(picked)[:80]]
    if len(picked) > 80:
        out.append(f"... and {len(picked) - 80} more rows")
    return "\n".join(out if len(out) > 2 or picked else [*out, "No row fits."])


def compare(ours, theirs):
    """What a table changes compared with another version of it, in words"""
    shared = [c for c in ours.columns if c in theirs.columns]
    changed = {}
    for n, (a, b) in enumerate(zip(ours.rows, theirs.rows)):
        if cells := [c for c in shared if a[ours.columns.index(c)] != b[theirs.columns.index(c)]]:
            changed[n] = cells
    words = []
    if extra := [c for c in ours.columns if c not in theirs.columns]:
        words.append(f"new columns {', '.join(extra)}")
    if gone := [c for c in theirs.columns if c not in ours.columns]:
        words.append(f"WITHOUT the columns {', '.join(gone)}")
    if changed:
        words.append(f"{len(changed)} rows changed ({spans(changed)})")
    if more := len(ours.rows) - len(theirs.rows):
        words.append(f"{more} rows added ({len(theirs.rows)} to {len(ours.rows) - 1})" if more > 0 else f"{-more} rows FEWER")
    return ", ".join(words) or "the same"


def spans(numbers):
    """1, 2, 3, 7 -> 1-3, 7"""
    out = []
    for n in sorted(numbers):
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"{a}-{b}" if a != b else str(a) for a, b in out[:15]) + (" ..." if len(out) > 15 else "")


def unused(row):
    """Empty, or only marked as kept free"""
    if (many := len(row) - row.count(None)) > 2:  # most of 16000 rows
        return False
    cells = [c for c in row if c is not None]
    return not many or any(re.fullmatch(r"(?i)((os|bd)_)?(user|reserved|user_reserved)", c) for c in cells)


def room(table, least=50):
    """The rows the game keeps free for makers of content: a long stretch that is empty or says USER. An update of the game never fills them."""
    best, run = [], []
    for number, row in enumerate(table.rows):
        if number and unused(row) and not any("OS_" in c or "BD_" in c for c in row if c):
            run.append(number)
            best = run if len(run) > len(best) else best
        else:
            run = []
    return best if len(best) >= least else []


def new_row(table):
    """The number for a row of our own. Those that others have reserved are left to them if there is another one near"""
    if free := room(table):
        row = claims.clear(table.name, free)
        return free[0] if row is None else row
    row = claims.clear(table.name, range(len(table.rows), len(table.rows) + claims.FAR))
    for _ in range(len(table.rows), len(table.rows) + 1 if row is None else row + 1):
        table.rows.append([None] * len(table.columns))
    return len(table.rows) - 1


def row_number(said, what="row"):
    """"new", None or a number as it stands in a change. A word there is none of ours"""
    if said in ("new", None) or re.fullmatch(r"-?\d+", str(said).strip()):
        return said
    raise ValueError(f"{what} takes the number of a row{'' if what != 'row' else ', or \"new\"'}, not {said!r}. Nothing was changed.")


def change_table(table, changes):
    """Changes rows and adds new ones. -> what was done, in words"""
    done = []
    for change in changes:
        cells = {table.column(name): value for name, value in (change.get("set") or {}).items()}
        which, like = row_number(change.get("row", "new")), row_number(change.get("copy_of"), "copy_of")
        if which == "new":
            if like is not None and not 0 <= int(like) < len(table.rows):
                raise ValueError(f"copy_of: there is no row {like}")
            which = new_row(table)
            table.rows[which] = list(table.rows[int(like)]) if like is not None else [None] * len(table.columns)
        elif not 0 <= int(which) < len(table.rows):
            raise ValueError(f"There is no row {which}: the table has rows 0 to {len(table.rows) - 1}. A row is added with \"row\": \"new\"")
        if not cells and like is None:
            raise ValueError(f"Row {which}: set says what to change, such as {{\"{table.columns[0]}\": \"...\"}}")
        before = list(table.rows[int(which)])
        for at, value in cells.items():
            value = None if value is None or str(value).strip() in ("", "****") else colortext.writable(str(value).strip())
            if value and ('"' in value or "\n" in value):
                raise ValueError(f"A cell can't hold quotation marks or line breaks: {value!r}")
            table.rows[int(which)][at] = value
        done.append(f"row {which}: " + ", ".join(f"{table.columns[at]} {before[at] or '****'} -> {table.rows[int(which)][at] or '****'}" for at in cells)
                    + (f" (a copy of row {like})" if like is not None else ""))
    return done


# ---- haks ------------------------------------------------------------------------
CREDITS = "credits.txt"  # goes along in the hak itself, so that nobody can lose it


def credits(lines):
    """The list of what others made in a hak. Each line: the file | what it is, by whom | license | where it is from | what was changed"""
    return ("Made by others in this hak. Leave this list in it: some of them only ask to be named.\r\n\r\n" + "".join(f"{line}\r\n" for line in lines)).encode()


def credited(data):
    """{file: its line} of such a list"""
    return {line.split(" | ")[0]: line for line in (data or b"").decode("utf-8", "replace").splitlines() if " | " in line}


def own_file(haks, name):
    """The bytes of a file in the first of these haks that has it, if that is one that was made here, or None"""
    for hak in haks:
        try:
            path = hak_path(hak)
            if path.is_file() and name.lower() in files_of(path):
                with path.open("rb") as file:
                    return erf.Reader(file)[name.lower()] if ours(path) else None
        except (ValueError, OSError, KeyError):  # not a hak, or being written
            continue
    return None


def hak_folder():
    return Path(environ.resolve_alias(environ.Alias.HAK))


def games_own(name):
    """A hak that comes with the game, for its premium modules"""
    try:
        return Path(environ.get_install_directory()) / "data" / "hk" / f"{name}.hak"
    except OSError:
        return Path(f"{name}.hak")


def own_name(name):
    """The name of the hak that is meant, without its ending. A trial run has its own in place of the user's, for no tool or library can forget to name it here"""
    name = Path(str(name)).name.lower().removesuffix(".hak")
    return os.environ.get("AURORA_TRIAL_HAK") or name if name == MINE else name


def hak_path(name):
    name = own_name(name)
    if not NAME.fullmatch(name):
        raise ValueError(f"{name!r} can't be the name of a hak: up to 16 letters, digits and _")
    mine = hak_folder() / f"{name}.hak"
    return games_own(name) if not mine.is_file() and games_own(name).is_file() else mine


def files_of(path, missing=None):
    if not path.is_file():
        if missing is not None:
            return missing
        there = sorted(p.stem for p in path.parent.glob("*.hak"))
        raise ValueError(f"There is no {path.name} in {path.parent}. There are: {', '.join(there[:60]) or 'none'}")
    return Hak(path).filenames


def ours(path):
    with path.open("rb") as file:
        return any(MARK in text for text in erf.Reader(file).localized_strings.values())


def contents(path):
    with readable(path), path.open("rb") as file:
        archive = erf.Reader(file)
        return {name: archive[name] for name in archive.filenames}


def all_names(*haks):
    """The names of all files in these haks as the open wish leaves them: those on the disk, and those that it has made so far and only shown. Whoever looks for a free number, or for one of its
    own, asks here: by the disk alone two swords of one wish got the same number, and the second one's look was on both"""
    return {*terrain.over}.union(*(files_of(hak_path(hak), missing=()) for hak in haks))


def all_files(*haks, like=""):
    """{file: bytes} of the same, the first hak wins. like: only those with a name that begins like this pattern"""
    out = {}
    for path in filter(Path.is_file, map(hak_path, reversed(haks))):
        with path.open("rb") as file:
            archive = erf.Reader(file)
            out |= {name: archive[name] for name in archive.filenames if re.match(like, name)}
    return out | {name: data for name, data in terrain.over.items() if re.match(like, name)}


def rid_of(hak, gone, backups):
    """Takes these files out of a hak of ours, those that are still in it on the disk. Whoever makes something asks all_names, and only who takes away has to know what really lies there"""
    path = hak_path(hak)
    if there := [file for file in gone if path.exists() and file in files_of(path, missing=())]:
        write(hak, {}, there, backups)


def look(name, haks=(), contains=""):
    """What is in a hak, what it replaces, and what it fights over with the module's other haks."""
    path = hak_path(name)
    names = files_of(path)
    if contains:
        hits = [n for n in names if contains.lower() in n]
        return f"{len(hits)} files in {path.name} contain {contains!r}: " + ", ".join(hits[:200]) + (" ..." if len(hits) > 200 else "")
    kinds, game = Counter(n.rsplit(".", 1)[-1] for n in names), base()
    out = [f"{path.name}: {len(names)} files, {path.stat().st_size / 1e6:.1f} MB, {'made here, so it can be changed' if ours(path) else 'made by someone else: it is only read'}. "
           + ", ".join(f"{n} {kind}" for kind, n in kinds.most_common())]
    if sets := [n[:-4] for n in names if n.endswith(".set")]:
        out.append(f"Tilesets: {', '.join(sets)}. describe_tileset explains them once the module uses the hak.")
    if CREDITS in names:
        with path.open("rb") as file:
            out.append("Made by others: " + "; ".join(credited(erf.Reader(file)[CREDITS]).values()))
    with path.open("rb") as file:
        archive = erf.Reader(file)
        for table in [n for n in names if n.endswith(".2da")][:60]:
            try:
                out.append(f"{table}: " + (f"compared with the game's, {compare(Table(archive[table]), Table(game[table]))}" if table in game else
                                           f"new, {len(Table(archive[table]).rows)} rows"))
            except ValueError as err:
                out.append(f"{table}: can't be read ({err})")
    if replaced := [n for n in names if n in game and not n.endswith(".2da")]:
        out.append(f"Replaces {len(replaced)} other files of the game: {', '.join(replaced[:40])}{' ...' if len(replaced) > 40 else ''}")
    order = [h.lower() for h in haks]
    for other in order:
        if other != path.stem and (same := sorted(set(names) & set(files_of(hak_path(other), missing=())))):
            first = path.stem in order and order.index(path.stem) < order.index(other)
            out.append(f"In both this and {other}.hak: {', '.join(same[:25])}{' ...' if len(same) > 25 else ''}. "
                       + (f"{path.stem if first else other} comes first in the module, so its version counts." if path.stem in order else "The one higher in the module's list would count."))
    return "\n".join(out)


def nameless(table):
    """The rows of phenotype.2da that somebody added without a name: the toolset takes such a body from everybody it saves"""
    try:
        label, name = table.column("Label"), table.column("Name")
    except ValueError:
        return []
    return [n for n, row in enumerate(table.rows) if n >= BODIES and row[label] and not row[name]]


def mended(add):
    """What goes into a hak, with .dds whose sides are powers of two, and with a name for each body. {file name: bytes}"""
    import gamepictures  # it reads haks itself
    out = dict(add)
    for file, data in add.items():
        if file.lower().endswith(".dds") and gamepictures.odd_sides(data):
            try:
                out[file] = gamepictures.dds(gamepictures.read_picture(data, ".dds"))
            except (OSError, ValueError, struct.error) as problem:
                wide, high = gamepictures.odd_sides(data)
                raise ValueError(f"{file} is {wide} x {high}: the sides of a .dds must be powers of two, such as 256 x 256, and it can't be read to mend that ({problem}). Nothing was changed.") from None
        elif file.lower() == "phenotype.2da" and (rows := nameless(table := Table(data))):
            at = table.column("Name")
            for n in rows:
                table.rows[n][at] = table.rows[0][at] or NORMAL
            out[file] = table.data()
    return out


def write(name, add, remove=(), backups=None, about=""):
    """Make a hak, or change one that was made here. add: {file name: bytes}, see mended. -> (its path, is it new)"""
    path = hak_path(name)
    fresh = not path.exists()
    if not fresh and not ours(path):
        raise ValueError(f"{path.name} was made by someone else, so it stays as it is. Use another name: a small hak of your own above it in the "
                         "module's list wins, and holds only what you change.")
    files, foreign = {} if fresh else contents(path), credited(add.get(CREDITS))
    add = mended(add)
    add = add | footprint.marked({file: data for file, data in add.items() if file.lower() not in foreign})
    for file in add:
        base, _, ending = file.rpartition(".")
        if not NAME.fullmatch(base.lower()):
            raise ValueError(f"{file!r} can't be used in the game: names have up to 16 letters, digits and _")
        try:
            extension_to_restype(ending.lower())
        except (KeyError, ValueError):
            raise ValueError(f"The game doesn't know files that end in .{ending}: {file}") from None
    if unknown := [n for n in remove if n.lower() not in files]:
        raise ValueError(f"{path.name} has no {', '.join(unknown)}")
    named = credited(files.get(CREDITS)) | {n.lower(): "" for n in add} | credited(add.get(CREDITS))  # what is written anew is not the other's any more
    files.update({n.lower(): data for n, data in add.items()})
    for gone in remove:
        files.pop(gone.lower())
    if lines := [line for file, line in sorted(named.items()) if line and file in files]:
        files[CREDITS] = credits(lines)
    else:
        files.pop(CREDITS, None)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not fresh and backups:
        backups.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backups / f"{path.stem}_{time.strftime('%Y%m%d_%H%M%S')}.hak")
        mine = re.compile(re.escape(path.stem) + r"_\d{8}_\d{6}\.hak")
        much = 0
        for number, old in enumerate(sorted((p for p in backups.iterdir() if mine.fullmatch(p.name)), reverse=True)):
            much += old.stat().st_size
            if number and (number >= KEEP or much > ROOM):
                old.unlink(missing_ok=True)
    partial = path.with_name(path.name + ".partial")
    try:
        with partial.open("wb") as handle, erf.Writer(handle, FileMagic(b"HAK ")) as out:
            out.add_localized_string(GenderedLanguage(Language.ENGLISH, Gender.MALE), "\n".join(filter(None, (f"{MARK}. {about}".strip(), footprint.line()))))
            for file, data in sorted(files.items()):
                out.add_file_data(file, data)
        with partial.open("rb") as handle:  # one after the other: a hak can be large
            archive = erf.Reader(handle)
            if sorted(archive.filenames) != sorted(files) or any(archive[file] != data for file, data in files.items()):
                raise RuntimeError(f"{path.name} did not read back as it was written. Nothing was changed.")
        partial.replace(path)
    except PermissionError:
        raise ValueError(f"{path.name} is in use by the toolset or the game. close_toolset, make the change, then open_module again.") from None
    finally:
        partial.unlink(missing_ok=True)
    for call in after:
        call(path)
    return path, fresh
