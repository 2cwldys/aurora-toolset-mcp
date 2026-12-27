"""What the files that a tool would write look like on the preview page"""
import itertools

import colortext
import doll
import tilebook
from module_check import load_gff
from scenes import Worn, palette_name, told_of

MOST = 8  # people side by side in one picture. Of more one sees no face
SHOWN = 24  # buildings of a tileset, if nobody asked for some of them


def blueprints(files):
    """[(kind of file, its code, its fields)]"""
    return [(name[-3:], name[:-4], load_gff(data)[0]) for name, data in files.items() if name[-4:] in (".utp", ".uti", ".utc", ".utd")]


def worth_a_look(files, fields_of, wearers=(), said=""):
    """Which of these blueprints one picture shows, people first. Clothes are part of whoever wears them: they are shown alone only if nobody does. files: names of files, fields_of(file): its fields,
    wearers: people who may wear one of them and are no news themselves, said: the words of the wish, for people come in the order they were named -> ([people], [things])"""
    ones = [*dict.fromkeys(file for file in (*files, *(wearers if any(file.endswith(".uti") for file in files) else ())) if file.endswith(".utc"))]
    wears = {one: {f"{entry.get('EquippedRes') or entry.get('TemplateResRef') or ''}.uti".lower() for entry in (fields_of(one) or {}).get("Equip_ItemList", ())} for one in ones}
    people = [one for one in ones if one in files or wears[one] & {*files}]
    place = {one: said.lower().find(palette_name(fields_of(one) or {}).lower()) for one in people}
    dressed = set().union(*(wears[one] for one in people))
    return sorted(people, key=lambda one: (place[one] < 0, place[one]))[:MOST], [file for file in files if not file.endswith(".utc") and file not in dressed][:max(0, MOST - 2 - len(people))]


def alone(on, kind, code, side=768):
    """One thing of the game before a plain light ground, for whoever needs a picture to go by. No window and no browser is needed for it -> a PIL.Image, or None for what has no model of its own,
    such as clothes. kind: utc, utp, utd, uti or mdl"""
    import glb
    import modelbox
    import skeletons
    fields = on.fields(f"{code}.{kind}") if kind != "mdl" else {}
    if kind == "utc":
        parts = skeletons.as_parts(skeletons.skeleton(on.row("appearance", int(fields.get("Appearance_Type", 0))).get("RACE") or "")[0])
    else:
        names = [code] if kind == "mdl" else [on.row("placeables", int(fields.get("Appearance", 0))).get("MODELNAME")] if kind == "utp" else doll.models_of(fields, on.haks) if kind == "uti" else [
            on.row("doortypes", int(fields.get("Appearance", 0) or 0)).get("MODEL") or on.row("genericdoors", int(fields.get("GenericType_New", fields.get("GenericType", 0)) or 0)).get("MODELNAME")]
        parts = [part for name in names if name for part in modelbox.of_game(name.lower())]
    if not parts:
        return None
    wide = lambda view: (lambda seen: max(p[0] for p in seen) - min(p[0] for p in seen))([view(p) for part in parts for p in part.spots])
    turn = 30 if kind != "uti" else max((0, 90), key=lambda turn: wide(glb.angle(turn, 0)))  # a weapon from its broad side
    return glb.draw(parts, (side, side), glb.angle(turn, 0 if kind == "uti" else 15), margin=0.12, back="#d4d4d4").convert("RGB")


def titled(names, people=0):
    """(what a picture is called, all names in it). names: of what it shows, people: so many of them, the first ones, are somebody"""
    names = [colortext.plain(name) for name in names if name.strip()]  # cut off in the middle a color would never end
    title = ", ".join(dict.fromkeys([f"{people} people", *names[people:]] if people > 1 else names))
    return title if len(title) < 60 else f"{title[:57]}...", ", ".join(dict.fromkeys(names))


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
    first = first._replace(tells=[*first.tells, *told_of(fields)])  # a find with a story looks like any other sword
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
