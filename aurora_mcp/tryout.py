"""What the files that a tool would write look like on the preview page"""
import itertools

import doll
import tilebook
from module_check import load_gff
from scenes import Worn, palette_name

SHOWN = 24  # buildings of a tileset, if nobody asked for some of them


def blueprints(files):
    """[(kind of file, its code, its fields)]"""
    return [(name[-3:], name[:-4], load_gff(data)[0]) for name, data in files.items() if name[-4:] in (".utp", ".uti", ".utc", ".utd")]


def pieces(on, kind, fields, name="", both=False):
    """[scenes.Piece] for one blueprint. both: clothes on a man and on a woman"""
    name = name or palette_name(fields)
    if kind == "utc":
        return [on.creature(fields, name)]
    if kind == "utp":
        return [on.placeable(fields, name)]
    if kind == "utd":
        return [on.door(fields, name)]
    first = on.carried(fields, name)
    if both and "ArmorPart_Torso" in fields:
        return [first, on.creature({"Appearance_Type": 6, "Gender": 1, "Equip_ItemList": [Worn(doll.CHEST, fields)]}, " ")]
    return [first]


def new_places(on, files, base=None, name=""):
    """-> (the tileset as it would be, its buildings that are new, or some of it if none is). base: the tileset it was before"""
    code = next((file[:-4] for file in files if file.endswith(".set")), "")
    if not code:  # only its pictures are others
        return base, some(base)
    made = tilebook.read(code, on.haks, files)
    new = [e for e in made.entries if name and e["path"][-1].lower() == name.lower()] or ([e for e in made.entries if e["group"] >= len(base.groups)] if base and len(made.groups) > len(base.groups) else [])
    return made, new or some(made)


def some(tileset, most=SHOWN):
    """Some buildings from every folder of its palette"""
    folders = {}
    for entry in tileset.entries:
        folders.setdefault(tuple(entry["path"][:-1]), []).append(entry)
    turns = itertools.chain.from_iterable(itertools.zip_longest(*folders.values()))
    return list(itertools.islice((entry for entry in turns if entry), most))
