"""A finished area, field by field as the toolset itself saves it: its ground (.are), what stands in it (.git) and the notes of the maker (.gic). So one that was planned here can go
into a module as a whole, with one import instead of hundreds of clicks, and nobody can tell it from one that was clicked together."""
import functools
import io
import math

from nwn import gff
from nwn.types import FileMagic, Gender, GenderedLanguage, Language

import gfftree
import hakbox
from module_check import LISTS as THINGS
from module_check import load_gff
from terrain import found_file

NOBODY = 0xFFFFFFFF
number, text, script, small, big = gff.Int, gff.CExoString, gff.ResRef, gff.Byte, gff.Dword
ARE = {"ID": number(-1), "Creator_ID": number(-1), "Version": big(1), "Tag": text(""), "Name": None, "ResRef": script(""), "Comments": text(""), "Expansion_List": gff.List([]), "Flags": big(0),
       "ModSpotCheck": number(0), "ModListenCheck": number(0), "MoonAmbientColor": big(0), "MoonDiffuseColor": big(0), "MoonFogAmount": small(0), "MoonFogColor": big(0), "MoonShadows": small(0),
       "SunAmbientColor": big(0), "SunDiffuseColor": big(0), "SunFogAmount": small(0), "SunFogColor": big(0), "SunShadows": small(0), "IsNight": small(0), "LightingScheme": small(0),
       "ShadowOpacity": small(60), "FogClipDist": gff.Float(45), "SkyBox": small(0), "DayNightCycle": small(0), "ChanceRain": number(0), "ChanceSnow": number(0), "ChanceLightning": number(0),
       "WindPower": number(0), "LoadScreenID": gff.Word(0), "PlayerVsPlayer": small(3), "NoRest": small(0), "Width": number(0), "Height": number(0), "OnEnter": script(""), "OnExit": script(""),
       "OnHeartbeat": script(""), "OnUserDefined": script(""), "TileBrdrDisabled": small(0), "Tileset": script(""), "Tile_List": gff.List([])}
SOUND = {"AmbientSndDay": number(0), "AmbientSndNight": number(0), "AmbientSndDayVol": number(32), "AmbientSndNitVol": number(32), "EnvAudio": number(0), "MusicBattle": number(0), "MusicDay": number(0),
         "MusicNight": number(0), "MusicDelay": number(90000)}
LISTS = {"Creature List": 4, "Door List": 8, "Encounter List": 7, "List": 0, "SoundList": 6, "StoreList": 11, "TriggerList": 1, "WaypointList": 5, "Placeable List": 9}  # and the number of their entries
SCRIPTS = ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnHeartbeat", "OnLock", "OnMeleeAttacked", "OnOpen", "OnSpellCastAt", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick")
STANDS = {"Tag": text(""), "LocName": None, "Description": None, "TemplateResRef": script(""), "AutoRemoveKey": small(0), "CloseLockDC": small(0), "Conversation": script(""), "Interruptable": small(1),
          "Faction": big(1), "Plot": small(0), "KeyRequired": small(0), "Lockable": small(0), "Locked": small(0), "OpenLockDC": small(18), "PortraitId": gff.Word(0), "TrapDetectable": small(1),
          "TrapDetectDC": small(0), "TrapDisarmable": small(1), "DisarmDC": small(15), "TrapFlag": small(0), "TrapOneShot": small(1), "TrapType": small(0), "KeyName": text(""),
          "AnimationState": small(0), "Appearance": big(0), "HP": gff.Short(15), "CurrentHP": gff.Short(15), "Hardness": small(5), "Fort": small(16), "Ref": small(0), "Will": small(0),
          **{name: script("") for name in SCRIPTS}}
PLACE = {"X": gff.Float(0), "Y": gff.Float(0), "Z": gff.Float(0), "Bearing": gff.Float(0)}
KINDS = {"Door List": {**STANDS, "LinkedTo": text(""), "LinkedToFlags": small(0), "LoadScreenID": gff.Word(0), "GenericType_New": big(0), "OnFailToOpen": script(""), **PLACE},
         "Placeable List": {**STANDS, "HasInventory": small(0), "BodyBag": small(0), "Static": small(0), "Type": small(0), "Useable": small(0), "OnInvDisturbed": script(""), "OnUsed": script(""), **PLACE}}
BESIDES = {"TriggerList": {"LoadScreenID": gff.Word(0), "PortraitId": gff.Word(0), "TrapDetectable": small(1)},  # what these have besides, once the toolset has saved them
           "Creature List": {"IsImmortal": small(0), "Lootable": small(0), "StartingPackage": small(0), "DecayTime": big(0)},
           "StoreList": {"IdentifyPrice": number(100), "MaxBuyPrice": number(-1), "StoreGold": number(-1), "OnStoreClosed": script(""), "WillNotBuy": gff.List([]), "WillOnlyBuy": gff.List([])}}
ONLY_BLUEPRINT = ("Comment", "PaletteID")  # they stay behind when a blueprint is placed; the comment goes into the notes
HOLDS = {"Creature List": "utc", "Placeable List": "utp", "StoreList": "utm"}  # who wears, carries, holds and sells something, and the ending of their blueprints
LIST_OF = {"creature": "Creature List", "door": "Door List", "placeable": "Placeable List", "store": "StoreList", "merchant": "StoreList", "trigger": "TriggerList"}  # those of which the toolset wants more
IN_NO_PLACE = {"XPosition": -1, "YPosition": -1, "ZPosition": -1, "XOrientation": 0, "YOrientation": 1}  # what the toolset writes as the place of a thing that somebody has


def words(said=""):
    return gff.CExoLocString(NOBODY, {GenderedLanguage(Language.ENGLISH, Gender.MALE): said} if said else {})


def filled(fields, wanted, number=None):
    """These fields in the order and with the types of the toolset, and with what is missing. What it doesn't know stays, at the end"""
    known = {name: fields.get(name) for name in wanted}
    out = {name: words() if value is None and usual is None else usual if value is None else value if usual is None or isinstance(value, (list, dict)) or type(value) is type(usual) else type(usual)(value)
           for (name, value), usual in zip(known.items(), wanted.values())}
    return gff.Struct(fields.struct_id if number is None else number, **out, **{name: value for name, value in fields.items() if name not in wanted})


def newer(fields):
    """There are more than 255 wings, tails and doors by now. So the number has a field of its own, and the older one goes, as in the toolset"""
    for name in ("Wings", "Tail", "GenericType"):
        if name in fields:
            fields.setdefault(f"{name}_New", big(int(fields.pop(name))))
    return fields


def newest(item):
    """An item as the toolset saves it, whatever it was made with: there are more than 255 shapes of a part by now, so each of them stands there a second time"""
    item.setdefault("Cursed", small(0))
    if any(name.startswith("ArmorPart_") for name in item):
        item.setdefault("ArmorPart_Robe", small(0))
    for name in [name for name in item if name.startswith(("ModelPart", "ArmorPart_"))]:
        item.setdefault(f"x{name}"[:16], gff.Word(int(item[name])))
    if "PropertiesList" in item:
        item["PropertiesList"] = gff.List([gff.Struct(0, **one) for one in item["PropertiesList"]])
    return item


def picture_called(name, haks=()):
    """The number of a portrait with this name in portraits.2da, or None"""
    try:
        rows = hakbox.read_table("portraits", haks)[0]
    except ValueError:
        return None
    return next((n for n, row in enumerate(rows.rows) if name and str(row[rows.column("BaseResRef")] or "").lower() == name.lower()), None)


class Finder:
    """What a module, its haks and the game have. Called with a file such as "coat.uti" it gives its fields, or None if there is none"""
    def __init__(self, files, haks=()):
        self.files, self.haks, self.had = files, tuple(haks), {}
        self.picture = functools.cache(functools.partial(picture_called, haks=self.haks))

    def __call__(self, file):
        if file not in self.had:
            try:
                self.had[file] = load_gff(self.files.get(file) or found_file(file, self.haks)[0])[0]
            except ValueError:
                self.had[file] = None
        return self.had[file]

    @functools.cached_property
    def skills(self):
        """How many of them the game has"""
        try:
            return len(hakbox.read_table("skills", self.haks)[0].rows)
        except ValueError:  # a made-up one
            return 0


def finder(files, haks=()):
    """-> a function: the fields of a file such as "coat.uti", or None if there is none. It knows some tables, too, see Finder"""
    return Finder(files, haks)


def as_saved(kind, fields, find=None):
    """Somebody or something with all that the toolset adds when it saves the area in which they stand. Older blueprints lack some of it. So a copy can only be held against its blueprint
    once both are like this, or a rank of 0 for a skill of today would look like something of its own. kind: "creature", "item" and so on, find: see finder"""
    name = LIST_OF.get(kind, "")
    if kind in ("creature", "door"):
        newer(fields)
    if kind == "item":
        newest(fields)
    for more, usual in BESIDES.get(name, {}).items():
        fields.setdefault(more, gff.List() if isinstance(usual, list) else usual)
    if kind == "creature":
        ranks = fields.get("SkillList", ())
        fields["SkillList"] = gff.List([*ranks, *(gff.Struct(0, Rank=small(0)) for _ in range(len(ranks), find.skills if find else 0))])
    if find and str(fields.get("Portrait", "")) and "PortraitId" not in fields and (its := find.picture(str(fields["Portrait"]).lower().removeprefix("po_"))) is not None:
        fields["PortraitId"] = gff.Word(its)  # what has a picture by its name alone has none any more once the toolset has saved the area
        del fields["Portrait"]
    row = filled(fields, KINDS[name], fields.struct_id) if name in KINDS else fields
    if "Portrait" in row and "PortraitId" not in fields:
        row.pop("PortraitId", None)  # it is there by its name. The number of none beside it would count, and so all chests had lost their pictures
    return row


def is_empty(item):
    """What the toolset makes of a thing that it knows only by its name: a thing without a name, a blueprint and a kind"""
    return not any(str(item.get(name) or "") for name in ("EquippedRes", "InventoryRes", "TemplateResRef", "Tag")) and not int(item.get("BaseItem", 0))


def lacking(root):
    """Who and what in the .git of an area has things that are empty or only names -> their entries"""
    has = lambda one: (item for part in (one, *one.get("StoreList", ())) for key in ("Equip_ItemList", "ItemList") for item in part.get(key, ()))
    return [one for name in HOLDS for one in root.get(name, ()) if any("BaseItem" not in item or is_empty(item) for item in has(one))]


def refilled(data, find):
    """A .git in which whoever lacks things has them again -> (the new bytes, the tags of who got something back). find: see finder"""
    root, magic = load_gff(data)
    before = {id(one) for one in lacking(root)}
    if not before:
        return data, []
    those = [(name, n) for name in HOLDS for n, one in enumerate(root.get(name, ())) if id(one) in before]
    for name, n in those:
        one = root[name][n]
        root[name][n] = with_things(one, find, find(f"{str(one.get('TemplateResRef') or one.get('ResRef') or '').lower()}.{HOLDS[name]}"))
    still = {id(one) for one in lacking(root)}
    back = [str(root[name][n].get("Tag") or root[name][n].get("TemplateResRef") or "") for name, n in those if id(root[name][n]) not in still]
    return (written(root, magic), back) if back else (data, [])


def with_things(entry, find, blueprint=None):
    """Somebody, a chest or a page of a shop as they stand in an area: what they wear, carry, hold and sell is whole in there. A blueprint only names it, and of a name alone the toolset
    makes an empty thing when it opens the area: people stood there without their clothes. An empty one becomes again what the blueprint has in that place. What is nowhere stays behind,
    as the toolset leaves it out, too. find: see finder"""
    out = gff.Struct(entry.struct_id, **entry)
    for key in ("Equip_ItemList", "ItemList"):
        has, rows = (blueprint or {}).get(key, ()), []
        for n, item in enumerate(entry.get(key, ())):
            if is_empty(item):
                item = next((one for one in has if one.struct_id == item.struct_id), item) if key == "Equip_ItemList" else has[n] if len(has) == len(entry[key]) else item
            if "BaseItem" not in item:
                code = str(item.get("EquippedRes") or item.get("InventoryRes") or "").lower()
                fields = find(f"{code}.uti")
                if fields is None:
                    continue
                own = {name: value for name, value in item.items() if name not in ("EquippedRes", "InventoryRes")}  # where it lies in the bag, and whether it can be stolen
                own["TemplateResRef"] = gff.ResRef(code)  # in the file of a hak another name may stand, and then nobody would find its blueprint again
                item = gff.Struct(item.struct_id, **{name: gff.Float(value) for name, value in IN_NO_PLACE.items()}, **{name: value for name, value in fields.items() if name not in (*ONLY_BLUEPRINT, *IN_NO_PLACE)} | own)
            rows.append(newest(gff.Struct(item.struct_id, **item)))
        if key in entry:
            out[key] = gff.List(rows)
    if "StoreList" in entry:  # the pages of a shop
        pages = {page.struct_id: page for page in (blueprint or {}).get("StoreList", ())}
        out["StoreList"] = gff.List([with_things(page, find, pages.get(page.struct_id)) for page in entry["StoreList"]])
    return out


def written(root, magic):
    out = io.BytesIO()
    gfftree.write(out, root, magic if isinstance(magic, FileMagic) else FileMagic(magic))
    return out.getvalue()


def ground(data, area, version=1):
    """The .are file of an area, complete"""
    root = filled(load_gff(data)[0], ARE, NOBODY)
    root["ResRef"], root["Version"], root["Tag"] = script(area), big(version), text("".join(str(root["Tag"]).split())[:32])
    root["Tile_List"] = gff.List([gff.Struct(1, **{**tile, **{f"Tile_AnimLoop{n}": tile.get(f"Tile_AnimLoop{n}", small(1)) for n in (1, 2, 3)}}) for tile in root["Tile_List"]])
    return written(root, b"ARE ")


def placed(name, entry, find=None, note=None):
    """An entry for the list with this name in the .git of an area, as the toolset saves it. note: what its maker wrote about it, or what the entry itself says"""
    fields = gff.Struct(LISTS[name], **{field: value for field, value in entry.items() if field not in ONLY_BLUEPRINT})
    if find and name in HOLDS:
        fields = with_things(fields, find, find(f"{str(entry.get('TemplateResRef') or entry.get('ResRef') or '').lower()}.{HOLDS[name]}"))
    if name == "Creature List" and str(note := entry.get("Comment", "") if note is None else note):
        fields["Comment"] = note  # of creatures alone it stands in here, too
    if name == "StoreList":
        fields.setdefault("ResRef", fields.pop("TemplateResRef", script("")))
        for gone in ("TemplateResRef", "ID"):  # where the palette lists it, and that says nothing about a shop that stands somewhere
            fields.pop(gone, None)
    if "Bearing" in fields:
        fields["Bearing"] = gff.Float(math.remainder(float(fields["Bearing"]), math.tau))
    return as_saved(THINGS[name], fields, find)


OF_PLACE = {"X", "Y", "Z", "Bearing", "XPosition", "YPosition", "ZPosition", "XOrientation", "YOrientation", "LinkedTo", "LinkedToFlags", "LinkedToModule", "TransitionDestin", "LoadScreenID",
            "ZOrientation", "Geometry", "SpawnPointList"}  # the last: where a trigger or an encounter lies, and where its creatures appear
OF_BAG = ("Repos_PosX", "Repos_Posy", "Repos_PosY", "Dropable", "Pickpocketable", "Infinite")  # what the things have from whoever has them, and not from their own blueprint


TURNED = {"Creature List": "utc", "Door List": "utd", "Placeable List": "utp", "StoreList": "utm", "SoundList": "uts", "WaypointList": "utw", "TriggerList": "utt", "Encounter List": "ute"}  # of which a blueprint can be made


def as_blueprint(name, entry, code, find, note=""):
    """What stands in the list with this name of an area, as a blueprint with the file name code: placed() turned round -> ({file: bytes}, the first is the blueprint itself).
    What they wear and carry is named in there. A thing with a color or a power of its own is like no blueprint, so it gets one, too"""
    ending = TURNED[name]
    files, was = {}, find(f"{str(entry.get('TemplateResRef') or entry.get('ResRef') or '').lower()}.{ending}") or {}

    def named(item, key):
        old = str(item.get("TemplateResRef") or item.get("EquippedRes") or item.get("InventoryRes") or "").lower()
        if "BaseItem" in item:
            its = {field: value for field, value in item.items() if field not in (*IN_NO_PLACE, *OF_BAG, "EquippedRes", "InventoryRes", "TemplateResRef", "Cost")}
            like = find(f"{old}.uti") if old else None
            like = newest(gff.Struct(0, **like)) if like else {}
            if not old or any(value != like.get(field) for field, value in newest(gff.Struct(0, **its)).items() if field not in (*OF_BAG, "TemplateResRef", "Cost")):
                old = next(one for n in range(1, 1000) if f"{(one := f'{code[:13]}_{n}')}.uti" not in files and find(f"{one}.uti") is None)
                files[f"{old}.uti"] = written(gff.Struct(NOBODY, **its, **{"Cost": item["Cost"]} if "Cost" in item else {}, TemplateResRef=gff.ResRef(old), Comment=text(""), PaletteID=small(int(like.get("PaletteID", 0)))), b"UTI ")
        return gff.Struct(item.struct_id, **{key: gff.ResRef(old)}, **{field: item[field] for field in OF_BAG if field in item})

    def has(one):
        out = {field: value for field, value in one.items() if field not in ("Equip_ItemList", "ItemList", "StoreList")}
        for part, key in (("Equip_ItemList", "EquippedRes"), ("ItemList", "InventoryRes")):
            if part in one:
                out[part] = gff.List([named(item, key) for item in one[part] if not is_empty(item)])
        if "StoreList" in one:
            out["StoreList"] = gff.List([gff.Struct(page.struct_id, **has(page)) for page in one["StoreList"]])
        return out
    its = {field: value for field, value in has(entry).items() if field not in OF_PLACE}
    its |= {"ResRef" if name == "StoreList" else "TemplateResRef": gff.ResRef(code), "Comment": text(note), "PaletteID": small(int(was.get("PaletteID", 0)))}
    if name == "StoreList":
        its.pop("TemplateResRef", None)
        its |= {field: was[field] for field in ("ID",) if field in was}
    return {f"{code}.{ending}": written(gff.Struct(NOBODY, **its), f"{ending.upper()} ".encode()), **files}


def things(data, notes=None, find=None):
    """The .git and .gic files of an area, complete. notes: the .gic file there is, find: see finder; without it things that somebody has stay as they are in there"""
    old, kept = load_gff(data)[0], load_gff(notes)[0] if notes else {}
    root = gff.Struct(NOBODY, AreaProperties=filled(old.get("AreaProperties") or gff.Struct(100), SOUND, 100))
    remarks = gff.Struct(NOBODY)
    for name, kind in LISTS.items():
        rows, said = [], []
        for n, entry in enumerate(old.get(name, [])):
            had = kept.get(name, [])[n] if n < len(kept.get(name, [])) else {}
            remark = {"PlayInToolset": had.get("PlayInToolset", small(1))} if name == "SoundList" else {}
            if name != "Encounter List":
                remark["Comment"] = had.get("Comment", entry.get("Comment", text("")))
            said.append(gff.Struct(kind, **remark))
            rows.append(placed(name, entry, find, remark.get("Comment")))
        root[name], remarks[name] = gff.List(rows), gff.List(said)
    root.update({name: value for name, value in old.items() if name not in root})
    return written(root, b"GIT "), written(remarks, b"GIC ")


def in_step(notes, was, now):
    """The notes about the things of an area (.gic) have no name on them: the third one belongs to the third thing of its list. So they go with their things when some of these were taken away, or
    changed. was: the .git to which they belong, now: the one to which they shall belong"""
    (old, _), (new, _), (said, magic) = load_gff(was), load_gff(now), load_gff(notes)
    called = lambda one: (str(one.get("TemplateResRef") or one.get("ResRef") or ""), str(one.get("Tag", "")))
    for name, kind in LISTS.items():
        had, has, there = old.get(name, ()), new.get(name, ()), said.get(name, ())
        left, whose = list(range(len(had))), [None] * len(has)
        for fits in (lambda one, other: one == other, lambda one, other: called(one) == called(other)):  # who is as before, and then who was moved or changed
            for n, one in enumerate(has):
                if whose[n] is None and (at := next((at for at in left if fits(one, had[at])), None)) is not None:
                    whose[n] = at
                    left.remove(at)
        if has or there:
            said[name] = gff.List([there[at] if at is not None and at < len(there) else gff.Struct(kind) for at in whose])
    return written(said, magic)


def area_files(files, area, find=None, version=1):
    """{name: bytes} of an area, complete. files: those of the module, with at least its .are and .git. find: see finder. version: how often it was saved"""
    git, gic = things(files[f"{area}.git"], files.get(f"{area}.gic"), find)
    return {f"{area}.are": ground(files[f"{area}.are"], area, version), f"{area}.git": git, f"{area}.gic": gic}


def differences(wanted, there, most=8):
    """What two .are or .git files don't have in common, in words. Numbers with a fraction may differ by a hair"""
    out = []

    def look(a, b, where):
        if len(out) >= most:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for name in dict.fromkeys((*a, *b)):
                if name not in a or name not in b:
                    out.append(f"{where}{name}: {'not wanted' if name not in a else 'missing'}")
                else:
                    look(a[name], b[name], f"{where}{name}.")
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                out.append(f"{where[:-1]}: {len(b)} instead of {len(a)}")
            for n, (one, other) in enumerate(zip(a, b)):
                look(one, other, f"{where[:-1]}[{n}].")
        elif isinstance(a, float) or isinstance(b, float):
            if abs(float(a) - float(b)) > 0.002 and abs(abs(float(a) - float(b)) - 6.283185) > 0.002:  # a full turn is none
                out.append(f"{where[:-1]}: {b:g} instead of {a:g}")
        elif str(a) != str(b):
            out.append(f"{where[:-1]}: {str(b)[:40]!r} instead of {str(a)[:40]!r}")
    look(load_gff(wanted)[0], load_gff(there)[0], "")
    return out
