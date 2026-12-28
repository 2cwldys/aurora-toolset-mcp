"""Sets of one's own: a laid table, a camp, a guard with their brazier, kept once and placed again in any area of any module with one step. All that belongs to them comes along: what people wear and
say, own blueprints and scripts.

A set is an .erf in workspace/sets with an area of one tile in it, in which its things stand around 0, 0. So all that is known about taking over an area of another module counts for it, see takeover.py.
Nothing in a module is changed here: put() gives the files that would come, as a takeover.Plan. Engine."""
import math
import re

from nwn import gff

import allowed
import fixed
import palette
import parcel
import store
import takeover
import tilebook
import whole
from module_check import LISTS, load_gff, packed, read_module
from walk import Walk

AREA = "au_set"  # its file name in there
LEFT = ("door",)  # a door hangs in the doorway of its house, and is nothing without it
AT = (("XPosition", "YPosition", "ZPosition"), ("X", "Y", "Z"))
NAME = re.compile(r"[^\w' -]+")


def folder():
    return allowed.WORKSPACE / "sets"


def file_of(name):
    return re.sub(r"\W+", "_", str(name).strip().lower()).strip("_")[:32]


def listed():
    """[[its file name, its name, what is in it, how many things]], by name"""
    out = []
    for path in sorted(folder().glob("*.erf")) if folder().is_dir() else ():
        try:
            are, things = opened(path.stem)[1:]
        except (ValueError, OSError, KeyError):
            continue  # a file that somebody else has laid there
        many = {}
        for name, kind in LISTS.items():
            if things.get(name):
                many[kind] = len(things[name])
        out.append([path.stem, palette.spoken(are.get("Name")) or path.stem, ", ".join(f"{n} {kind}{'s' * (n > 1)}" for kind, n in many.items()), sum(many.values())])
    return sorted(out, key=lambda row: palette.in_order(row[1]))


def opened(name):
    """-> ({file: bytes}, the fields of its area, its things)"""
    path = folder() / f"{file_of(name)}.erf"
    if not path.is_file():
        there = ", ".join(row[1] for row in listed()[:12])
        raise ValueError(f"There is no set {name!r}. {f'There is: {there}' if there else 'None was kept yet'}. Nothing was changed.")
    files = {one.lower(): data for one, data in read_module(path).items()}
    if f"{AREA}.git" not in files:
        raise ValueError(f"{path.name} is no set that was kept here. Nothing was changed.")
    return files, *(load_gff(files[f"{AREA}.{ending}"])[0] for ending in ("are", "git"))


def spot(entry):
    names = next(names for names in AT if names[0] in entry)
    return names, [float(entry.get(name, 0)) for name in names]


def turned(entry, by, middle, to):
    """The entry of an area turned by so many degrees counterclockwise around the point middle, which comes to the point to. Both are (x, y, z)"""
    way, (names, at) = math.radians(by), spot(entry)
    about = lambda x, y: (x * math.cos(way) - y * math.sin(way), x * math.sin(way) + y * math.cos(way))
    place = lambda x, y: [side + base for side, base in zip(about(x - middle[0], y - middle[1]), to)]
    new = gff.Struct(entry.struct_id, **entry)
    for name, value in zip(names, [*place(*at[:2]), at[2] - middle[2] + to[2]]):
        new[name] = gff.Float(value)
    if "XOrientation" in entry:
        for name, value in zip(("XOrientation", "YOrientation"), about(float(entry["XOrientation"]), float(entry.get("YOrientation", 0)))):
            new[name] = gff.Float(value)
    if "Bearing" in entry:
        new["Bearing"] = gff.Float((float(entry["Bearing"]) + way + math.pi) % (2 * math.pi) - math.pi)
    for key, (x, y) in (("Geometry", ("X", "Y")), ("SpawnPointList", ("X", "Y"))):
        if not entry.get(key):
            continue
        rows = []
        for one in entry[key]:
            names = (x, y) if x in one else (f"Point{x}", f"Point{y}")
            here = [float(one.get(name, 0)) for name in names]
            rows.append(gff.Struct(one.struct_id, **one | dict(zip(names, map(gff.Float, about(*here) if key == "Geometry" else place(*here))))))  # corners are counted from the thing, and spots from the area
        new[key] = gff.List(rows)
    return new


def keep(name, area, things, files, haks=()):
    """things: [(name of a list in the .git, its number)] of this area. -> what to say"""
    name = " ".join(str(name).split())
    if not file_of(name) or NAME.search(name) or len(name) > 40:
        raise ValueError(f"A set can't be called {name!r}: letters, digits and spaces, 40 at most. Nothing was kept.")
    if (folder() / f"{file_of(name)}.erf").exists():
        raise ValueError(f"There is a set {name} already, and it was not written over. Another name, or take that one away first. Nothing was kept.")
    (are, are_kind), (git, git_kind) = (load_gff(files[f"{area}.{ending}"]) for ending in ("are", "git"))
    doors = [one for one in things if LISTS[one[0]] in LEFT]
    things = [one for one in things if one not in doors]
    if not things:
        raise ValueError("A door hangs in the doorway of its house, so it can't be kept in a set. Nothing was kept.")
    stand = [spot(git[row][n])[1] for row, n in things]
    x, y = ((min(one[side] for one in stand) + max(one[side] for one in stand)) / 2 for side in (0, 1))
    floor = Walk(files[f"{area}.are"], tilebook.load(str(are["Tileset"]).lower(), list(haks)), haks).up(x, y)
    middle = (x, y, min(one[2] for one in stand) if floor is None else floor)
    own = lambda fields: {key: gff.ResRef("") if isinstance(value, gff.ResRef) and key != "Tileset" else value for key, value in fields.items() if key != "VarTable"}  # the scripts of that area don't belong to it
    small = gff.Struct(are.struct_id, **own(are) | {"Name": whole.words(name), "Width": gff.Int(1), "Height": gff.Int(1), "Tile_List": gff.List(are["Tile_List"][:1]), "Tag": gff.CExoString("")})
    held = gff.Struct(git.struct_id, **{key: gff.List([]) if key in LISTS else value for key, value in git.items()})
    for row in LISTS:
        held[row] = gff.List([fixed.let_go(turned(git[row][n], 0, middle, (0, 0, 0))) for one, n in things if one == row])
    parcel.write(file_of(name), [f"{AREA}.are"], {**files, f"{AREA}.are": packed(small, are_kind), f"{AREA}.git": packed(held, git_kind)}, haks, folder())
    return f"Kept as the set {name}: {listed_as(name)}" + (f". Without {len(doors)} door{'s' * (len(doors) > 1)}, which hang in the doorways of their house" if doors else "")


def listed_as(name):
    return next((row[2] for row in listed() if row[0] == file_of(name)), "")


def put(name, area, x, y, facing, own, haks=()):
    """Its things around this spot of an area, turned by so many degrees from how they stood when they were kept -> (the takeover.Plan with all files that come or change, what to say)"""
    files, small, _ = opened(name)
    title = palette.spoken(small.get("Name")) or name
    root, kind = load_gff(own[f"{area}.git"])
    are = load_gff(own[f"{area}.are"])[0]
    wide, high = (10 * int(are[side]) for side in ("Width", "Height"))
    if not (0 <= x <= wide and 0 <= y <= high):
        raise ValueError(f"({x:g}, {y:g}) is outside {area}, which is {wide} x {high} m. Nothing was placed.")
    plan = takeover.planned([f"{AREA}.are"], files, own, f"set {file_of(name)}", game=store.game_has, again=True, own_work=True)
    its = plan.renamed.get(AREA, AREA)
    come = load_gff(plan.files[f"{its}.git"])[0]
    ground = Walk(own[f"{area}.are"], tilebook.load(str(are["Tileset"]).lower(), list(haks)), haks)
    floor, lost = ground.up(x, y) or 0.0, 0
    new = gff.Struct(root.struct_id, **root)
    for row in LISTS:
        there = [turned(one, facing, (0, 0, 0), (x, y, floor)) for one in come.get(row, ())]
        good = [one for one in there if 0 <= spot(one)[1][0] <= wide and 0 <= spot(one)[1][1] <= high]
        lost += len(there) - len(good)
        for one in good:  # the ground may be another a few steps away
            names, at = spot(one)
            if (here := ground.up(*at[:2])) is not None:
                one[names[2]] = gff.Float(at[2] - floor + here)
        if good:
            new[row] = gff.List([*root.get(row, ()), *good])
    if lost:
        raise ValueError(f"{lost} of its things would stand outside {area}. A bit further from the edge. Nothing was placed.")
    rest = {file: data for file, data in plan.files.items() if file.rpartition(".")[0] != its}
    said = [f"{title} at ({x:g}, {y:g}) in {area}: {listed_as(name)}"] + ([f"With it came {parcel.told(rest)}"] if rest else [])
    return plan._replace(files={**rest, f"{area}.git": packed(new, kind)}, areas=[area]), ". ".join(said) + "."


def drop(name):
    """Takes a set away. What was placed from it stays"""
    opened(name)
    (folder() / f"{file_of(name)}.erf").unlink()
    return f"The set {name} is gone. What was placed from it stays where it is."
