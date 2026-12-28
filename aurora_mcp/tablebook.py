"""The tables (.2da) that a module uses and what lies in its haks, for a window: which there are, one of them whole, what a row means, and into which hak a change belongs"""
import re

import hakbox
import meanings
import modelpack
import rulebook
from hakbox import table_name

KINDS = {**rulebook.KINDS, "itp": "palette", "wok": "walk map", "utd": "door", "ute": "encounter", "utt": "trigger", "uts": "sound", "utw": "waypoint", "are": "area", "dlg": "talk", "txi": "about a picture",
         "gui": "window", "jui": "window", "bmu": "music", "ncs": "compiled script"}
MOST = 5000  # files of one hak that are told at once. The search of the window finds what is among them


def listed(haks):
    """[[table, what it is for, whose version counts]], those that a hak changes first"""
    shelf = rulebook.Shelf(haks)
    names = {name for some in (shelf.game, *shelf.names.values()) for name in some if name.endswith(".2da")}
    rows = [[name[:-4], meanings.columns_of(name[:-4])[0], (shelf.holders(name) or [""])[0]] for name in names]
    return sorted(rows, key=lambda row: (not row[2], not row[1], row[0]))


def into(name, haks, module=""):
    """The hak that a change of this table is written into -> (its name, whether the module has it already). The first one that was made here, unless one of somebody else above it has the table, too: then
    the change would never count. A new one goes above all others"""
    name = name if not name or name.endswith(".set") else table_name(name)  # without one: any file
    for hak in haks:
        path = hakbox.hak_path(hak)
        if path.is_file() and hakbox.ours(path):
            return hak, True
        if name in hakbox.files_of(path, missing=()):
            break
    stem = re.sub(r"\W+", "_", module.lower().removesuffix("_agent")).strip("_")[:12] or "my"
    for n in range(1, 100):
        path = hakbox.hak_path(one := f"{stem}_own{n if n > 1 else ''}")
        if not path.is_file() or hakbox.ours(path) and one not in haks:
            return one, False
    raise ValueError("There are a hundred haks with such a name already")


def one(name, haks, module=""):
    """A table whole: {columns: [[name, what it means]], rows: [[cells]], about, of: whose it is, also: the haks whose version loses, changed: {row: [columns that the game has otherwise]}, into, there, haks}"""
    shelf, name = rulebook.Shelf(haks), table_name(name)
    if (table := shelf.table(name)) is None:
        raise ValueError(f"There is no {name} in the module's haks or the game")
    holders, game = shelf.holders(name), shelf.original(name)
    about, means = meanings.columns_of(name[:-4])
    changed = {}
    if holders and game:
        both = [(at, game.columns.index(column)) for at, column in enumerate(table.columns) if column in game.columns]
        for n, row in enumerate(table.rows):
            if n >= len(game.rows):
                if not hakbox.unused(row):
                    changed[n] = []  # all of it is new
            elif cells := [at for at, there in both if row[at] != game.rows[n][there]]:
                changed[n] = cells
    hak, there = into(name, haks, module)
    return {"name": name[:-4], "about": about, "columns": [[column, means.get(column.lower(), ("",))[0]] for column in table.columns], "rows": table.rows, "of": holders[0] if holders else "", "also": holders[1:],
            "changed": changed, "notes": table.notes, "into": hak, "there": there, "haks": [*haks]}


def row(name, number, haks):
    """{"lines": [..]}: each cell of a row in words, what is broken in it, and what uses it"""
    return {"lines": rulebook.about_row(rulebook.Shelf(haks), name, int(number)).split("\n")}


def inside(hak, haks, module=""):
    """{"rows": [[file, what it is, what there is to know of it]], "many", "ours", "there": whether the module has it, "size"} of a hak: which files of the game it stands for, and which ones another hak of the module has as well"""
    path = hakbox.hak_path(hak)
    names = sorted({name.lower() for name in hakbox.files_of(path)})
    game, order = rulebook.base(), [one.lower() for one in haks]
    others = [(one, {*map(str.lower, hakbox.files_of(hakbox.hak_path(one), missing=()))}) for one in order if one != path.stem]
    mine = order.index(path.stem) if path.stem in order else None

    def said(name):
        if both := [one for one, those in others if name in those]:
            first = min(both, key=order.index)
            if mine is not None and order.index(first) < mine:
                return f"doesn't count: {first} is above and has it, too"
            return f"{'counts, and that of' if mine is not None else 'as in'} {', '.join(both)}{' does not' if mine is not None else ''}"
        return "instead of the game's" if name in game else ""
    rows = [[name, KINDS.get(name.rpartition(".")[2], name.rpartition(".")[2]), said(name)] for name in names]
    rows.sort(key=lambda row: (not row[2].startswith(("doesn't", "counts", "as in")), not row[0].endswith(".2da"), row[1], row[0]))
    return {"rows": rows[:MOST], "many": len(rows), "ours": hakbox.ours(path), "text": sum(not modelpack.is_ready(data) for data in hakbox.Hak(path).beginnings(".mdl").values()), "there": mine is not None, "size": round(path.stat().st_size / 1e6, 1), "into": into("", haks, module), "endings": hakbox.ENDINGS}
