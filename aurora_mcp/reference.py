"""Searches the original game's scripts and tables, those of its campaigns, and Finaldeath's utility scripts, if their submodules are there. The game's own scripts and tables are read from the installed
game, if they aren't. Only reads.

The game's files belong to its makers and are only for looking things up. Nothing here copies them into a module.
"""
import bisect
import contextlib
import hashlib
import itertools
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from shelf import Hook, Place

HOME = Path(__file__).resolve().parent.parent / "submodules"
# Libraries add theirs
PLACES = {
    "game": Place("NWNEEGameData", "nwscript/game", ".nss", "its standard scripts"),
    "campaigns": Place("NWNEEGameData", "nwscript/module", ".nss", "the scripts of all official modules"),
    "tables": Place("NWNEEGameData", "2da", ".2da", 'rows of the .2da tables, or a whole one by its name, such as "armor.2da"'),
    "utility": Place("nwscript_utility_scripts", ".", ".nss", "Finaldeath's helper functions (MIT license)"),
    "formats": Place("neverwinter.nim", "neverwinter", ".nim", 'how files of the game are built: "gff.nim"'),
}


ALSO = Hook("reference.ALSO")  # what libraries add to what look_up found: also(text, where, haks, said, data) -> said
MEANT = Hook("reference.MEANT")  # who knows which script is meant when no file has the name: meant(name, haks, data) -> (its name, a line about it), ("", why there is none) or None


_listed = {}  # {place: (its folder, {folder in it: its time}, its files)}


def listed(where):
    """-> (folder, [(name below it, size, time)] of its files), without opening one. ValueError says how to get them"""
    repository, inside, kind = PLACES[where][:3]
    folder, times, found, left = HOME / repository / inside, {}, [], [""]
    before = _listed.get(where)
    if before and before[0] == folder and all(changed(folder / below) == time for below, time in before[1].items()):  # a file that comes, goes or is replaced shows in the time of its folder
        return folder, before[2]
    while left:
        below = left.pop()
        times[below] = changed(folder / below)
        with contextlib.suppress(OSError), os.scandir(folder / below) as there:
            for one in there:
                if one.is_dir(follow_symlinks=False):
                    left.append(f"{below}{one.name}/")
                elif one.name.lower().endswith(kind):
                    found.append((below + one.name, (now := one.stat()).st_size, now.st_mtime_ns))
    if not found:
        raise ValueError(f"The {repository} files aren't here. They are optional: in the project's folder, the user can run "
                         f"'git submodule update --init --depth 1 submodules/{repository}'. read_script reads the game's own scripts without them.")
    _listed[where] = folder, times, sorted(found, key=lambda one: one[0].lower().split("/"))
    return folder, _listed[where][2]


def changed(folder):
    with contextlib.suppress(OSError):
        return os.stat(folder).st_mtime_ns


def plain(data):
    return data.decode("cp1252", "replace").replace("\r\n", "\n")


def read(path):
    return plain(path.read_bytes())


def short(name):
    """A script is called without its ending"""
    return name[:-4] if name.lower().endswith(".nss") else name


MANY, SMALL, LARGE = 500, 10_000, 10_000_000  # so many files of so few bytes on average are read as one text; one of more bytes than the last stays in memory only while it is searched
_joined = {}  # {place: (its files, what they go by, all of them in one, or None)}
keep = lambda name, goes_by, make: make()  # noqa: E731  # what is made once and lies on disk for the next program. The server puts catalog.Catalog.kept here


def joined(where, folder, found):
    """The text of all files in one, with a zero between two of them, or None. To open the four thousand scripts of the game for one word takes a second, and a virus scanner looks at each of them"""
    if not isinstance(folder, Path) or len(found) < MANY or sum(size for _, size, _ in found) > SMALL * len(found):
        return None
    if where not in _joined or _joined[where][0] is not found:
        _joined[where] = found, hashlib.blake2b(repr(found).encode("utf-8", "surrogatepass"), digest_size=16).hexdigest(), None

    def make():
        with ThreadPoolExecutor(8) as pool:
            return b"\0".join(pool.map(lambda one: (folder / one[0]).read_bytes(), found))
    text = _joined[where][2] or keep(f"all scripts of {where}", _joined[where][1], make)
    if len(text) != sum(size + 1 for _, size, _ in found) - 1:  # one of them became another one while it was read
        return None
    _joined[where] = *_joined[where][:2], text if len(text) < LARGE else None
    return text


def holding(wanted, where, folder, found):
    """[(name, a text, the same in small letters, where the file begins in it, where it ends)] of the files that hold these bytes, in capital letters or not"""
    def one_by_one(one):
        data = raw(folder, one[0])
        return (one[0], data, low, 0, len(data)) if wanted in (low := data.lower()) else None
    if (text := joined(where, folder, found)) is None:
        with ThreadPoolExecutor(8 if isinstance(folder, Path) else 1) as pool:  # the game is one file that is open already, and only one may read it at a time
            return [one for one in pool.map(one_by_one, found) if one]
    low, begins, out, at = text.lower(), [*itertools.accumulate((size + 1 for _, size, _ in found), initial=0)], [], 0
    while (at := low.find(wanted, at)) >= 0:
        n = bisect.bisect_right(begins, at) - 1
        at = begins[n + 1] - 1  # the zero behind it
        out.append((found[n][0], text, low, begins[n], at))
    return out


def lines_with(wanted, text, low, begin, end):
    """[(the number of a line, the line)] of those between begin and end that hold these bytes"""
    out, number, at = [], 1, begin
    while (hit := low.find(wanted, at, end)) >= 0:
        number += low.count(b"\n", at, hit)
        at = last if (last := low.find(b"\n", hit, end)) >= 0 else end
        out.append((number, text[max(begin, low.rfind(b"\n", begin, hit) + 1):at].decode("cp1252", "replace")))
    return out


def lying(where):
    """-> (the folder, or the installed game itself for whoever doesn't have the optional files, its files as listed says them)"""
    try:
        return listed(where)
    except ValueError:
        import tilebook  # only here: it needs the package nwn, and whoever only reads what lies here, such as GitHub's look at the docs, has a Python without it
        there = tilebook.shipped() if where in ("game", "tables") else {}
        if not (found := [(name, 0, 0) for name in sorted(there) if name.lower().endswith(PLACES[where].kind)]):
            raise
        return there, found


def raw(folder, name):
    return (folder / name).read_bytes() if isinstance(folder, Path) else folder[name]


def search(text, where="game", most=60):
    """Lines that contain the text, as 'script:line  text'. Tables: whole rows below their column names, or a whole table by its file name."""
    wanted = text.strip().lower()
    if len(wanted) < 3:
        raise ValueError("Search for at least 3 characters")
    folder, found = lying(where)
    if where in ("tables", "formats") and wanted.endswith(PLACES[where].kind):
        tables = [name for name, *_ in found if name.lower().rsplit("/", 1)[-1] == wanted]
        if not tables:
            raise ValueError(f"There is no {'table' if where == 'tables' else 'file'} {text}")
        return [f"{name}\n{plain(raw(folder, name)).rstrip()}" for name in tables]
    wanted, per_file = wanted.encode("cp1252", "replace"), []
    for name, whole, low, begin, end in holding(wanted, where, folder, found) if b"\n" not in wanted else ():
        rows = lines_with(wanted, whole, low, begin, end)
        if where == "tables":
            columns = next((line for line in whole[begin:end].decode("cp1252", "replace").replace("\r\n", "\n").split("\n")[1:] if line.strip() and not line.upper().startswith("DEFAULT")), "")
            rows = [f"{name}  {' '.join(columns.split())}", *(f"    {' '.join(line.split())}" for _, line in rows if line.rstrip("\r") != columns)]
        per_file.append((name, rows))
    # The files with the most matches would hide the others: a few lines from each first
    few = max(3, most // max(1, len(per_file)))
    told = lambda name, row: row if isinstance(row, str) else f"{short(name)}:{row[0]}  {row[1].strip()[:200]}"
    out = [line for name, rows in per_file for line in [told(name, row) for row in rows[:few]] + ([f"    ... {len(rows) - few} more in this one"] if len(rows) > few else [])]
    if len(out) > most:
        out = out[:most] + [f"... and more: {len(per_file)} files contain it. Search for something longer."]
    return out


def script(name):
    """A campaign's or utility script by its name, or by its path as search gives it. -> (text, where it is from), or None"""
    wanted, matches = name.lower().removesuffix(".nss").strip("/"), []
    for where in ("utility", "campaigns", "nwnx"):
        with contextlib.suppress(ValueError):
            folder, found = listed(where)
            matches += [(short(one), folder / one, where) for one, *_ in found if (there := short(one).lower()) == wanted or "/" not in wanted and there.rsplit("/", 1)[-1] == wanted]
    texts = {read(path) for _, path, _ in matches}
    if len(texts) > 1:
        raise ValueError(f"Several scripts are called {name}: " + ", ".join(one for one, *_ in matches[:20]) + ". Give one of these.")
    if not matches:
        return None
    one, path, where = matches[0]
    return read(path), (f"Finaldeath's utility scripts, {one} (MIT license, (c) 2020 Finaldeath: keep that notice in a copy)"
                        if where == "utility" else f"NWNX:EE, {one} (GPLv3, https://github.com/nwnxee/unified)" if where == "nwnx" else f"the original campaigns, {one}")
