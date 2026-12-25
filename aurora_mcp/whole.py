"""A finished area, field by field as the toolset itself saves it: its ground (.are), what stands in it (.git) and the notes of the maker (.gic). So one that was planned here can go
into a module as a whole, with one import instead of hundreds of clicks, and nobody can tell it from one that was clicked together."""
import io

from nwn import gff
from nwn.types import FileMagic, Gender, GenderedLanguage, Language

from module_check import load_gff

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
ONLY_BLUEPRINT = ("Comment", "PaletteID")  # they stay behind when a blueprint is placed; the comment goes into the notes


def words(said=""):
    return gff.CExoLocString(NOBODY, {GenderedLanguage(Language.ENGLISH, Gender.MALE): said} if said else {})


def filled(fields, wanted, number=None):
    """These fields in the order and with the types of the toolset, and with what is missing. What it doesn't know stays, at the end"""
    known = {name: fields.get(name) for name in wanted}
    out = {name: words() if value is None and usual is None else usual if value is None else value if usual is None or isinstance(value, (list, dict)) or type(value) is type(usual) else type(usual)(value)
           for (name, value), usual in zip(known.items(), wanted.values())}
    return gff.Struct(fields.struct_id if number is None else number, **out, **{name: value for name, value in fields.items() if name not in wanted})


def written(root, magic):
    out = io.BytesIO()
    gff.write(out, root, FileMagic(magic))
    return out.getvalue()


def ground(data, area, version=1):
    """The .are file of an area, complete"""
    root = filled(load_gff(data)[0], ARE, NOBODY)
    root["ResRef"], root["Version"], root["Tag"] = script(area), big(version), text("".join(str(root["Tag"]).split())[:32])
    root["Tile_List"] = gff.List([gff.Struct(1, **{**tile, **{f"Tile_AnimLoop{n}": tile.get(f"Tile_AnimLoop{n}", small(1)) for n in (1, 2, 3)}}) for tile in root["Tile_List"]])
    return written(root, b"ARE ")


def things(data, notes=None):
    """The .git and .gic files of an area, complete. notes: the .gic file there is"""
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
            fields = gff.Struct(kind, **{field: value for field, value in entry.items() if field not in ONLY_BLUEPRINT})
            if name == "Door List" and "GenericType" in fields:
                fields.setdefault("GenericType_New", big(int(fields.pop("GenericType"))))
            rows.append(filled(fields, KINDS[name], kind) if name in KINDS else fields)
        root[name], remarks[name] = gff.List(rows), gff.List(said)
    root.update({name: value for name, value in old.items() if name not in root})
    return written(root, b"GIT "), written(remarks, b"GIC ")


def area_files(files, area):
    """{name: bytes} of an area, complete. files: those of the module, with at least its .are and .git"""
    git, gic = things(files[f"{area}.git"], files.get(f"{area}.gic"))
    return {f"{area}.are": ground(files[f"{area}.are"], area), f"{area}.git": git, f"{area}.gic": gic}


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
