"""What one can listen to in the window of our own toolset before taking it: aurora://heard/KEY gives [[what it is, [its files for the page]]].

    row:soundset/12, row:ambientmusic/3, row:ambientsound/7   a row of a table that says how something sounds, as a long list has it
    area:harbor                                       all of an area at once, see earshot.py: not a list, but what a page needs to play it
    blueprint:nw_bell.uts                                     a blueprint, of the module, its haks or the game
    file:as_an_wolf.wav                               any sound that there is
    thing:harbor/sound/0, thing:harbor/creature/2, thing:harbor/door/1   what stands in an area
    thing:harbor/door/1~opens, blueprint:nw_guard.utc~34      only this one of all that it has, for whoever plays: a word, or the place in a voice set (VOICE_CHAT_... of the scripts)
A thing without a sound gives nothing. Nothing is changed. Engine."""
import re

import earshot
import gamesounds
from asking import ROWS
from module_check import load_gff

TABLES = {"ambientmusic": "Music", "ambientsound": "In the background"}  # their column RESOURCE names one file
VOICED = ("soundset", "placeableobjsnds")
MOST = 12  # so many of one kind are kept for the page


def of_files(on, names):
    """[[name, [its file]]]"""
    out = []
    for name in list(dict.fromkeys(str(one).lower() for one in names if str(one)))[:MOST]:
        if (data := on.pictures.find(f"{name}.wav") or gamesounds.data_of(name, on.haks)) and (file := on.sound(data)):
            out.append([name, [file]])
    return out


def of_row(on, table, row):
    if table in VOICED:
        return on.heard(table, row)
    return [[TABLES[table], files] for _, files in of_files(on, [on.row(table, row).get("RESOURCE") or ""])]


def of_fields(on, fields, kind):
    """What a creature, a thing or a sound that lies there is heard with"""
    if kind == "sound":
        return of_files(on, [one.get("Sound", "") for one in fields.get("Sounds", ())])
    if kind == "creature":
        return on.heard("soundset", int(fields.get("SoundSetFile", 0xFFFF)))
    if kind == "placeable" and str(row := on.row("placeables", int(fields.get("Appearance", 0))).get("SOUNDAPPTYPE")).isdigit():
        return on.heard("placeableobjsnds", int(row))
    if kind == "door":  # one that belongs to a tileset, or one that fits everywhere
        table, name = ("doortypes", "Appearance") if int(fields.get("Appearance", 0)) else ("genericdoors", "GenericType_New" if "GenericType_New" in fields else "GenericType")
        if str(row := on.row(table, int(fields.get(name, 0))).get("SOUNDAPPTYPE")).isdigit():
            return on.heard("placeableobjsnds", int(row))
    return []


def of_place(on, fields, place):
    """What stands at this place of somebody's voice set, for it has 49 and only a few of them are kinds of their own"""
    code = str(on.row("soundset", int(fields.get("SoundSetFile", 0xFFFF))).get("RESREF")).lower()
    data = on.pictures.find(f"{code}.ssf")
    return of_files(on, gamesounds.read_set(data).get(place, ("",))[:1]) if data else []


def whose(key, on):
    """(the fields of what stands in an area or of a blueprint, its kind), or None"""
    if hit := re.fullmatch(r"blueprint:(\w+)\.(uts|utc|utp)", key):
        fields = on.fields(f"{hit[1]}.{hit[2]}")
        return (fields, {"uts": "sound", "utc": "creature", "utp": "placeable"}[hit[2]]) if fields else None
    if (hit := re.fullmatch(r"thing:(\w+)/(sound|creature|door|placeable)/(\d+)", key)) and (git := on.own.get(f"{hit[1]}.git")):
        those = load_gff(git)[0].get(ROWS[hit[2]], ())
        return (those[int(hit[3])], hit[2]) if int(hit[3]) < len(those) else None
    return None


def of(key, on):
    """on: a scenes.Stage with the files of the module"""
    if (hit := re.fullmatch(r"row:(\w+)/(\d+)", key)) and hit[1] in (*TABLES, *VOICED):
        return of_row(on, hit[1], int(hit[2]))
    if hit := re.fullmatch(r"file:([\w-]+)\.(?:wav|bmu|mp3)", key):
        return of_files(on, [hit[1]])
    if (hit := re.fullmatch(r"area:(\w+)", key)) and (git := on.own.get(f"{hit[1]}.git")):
        are = on.own.get(f"{hit[1]}.are")
        return earshot.of_area(on, load_gff(git)[0], load_gff(are)[0] if are else None) or {}
    key, _, only = key.partition("~")
    if its := whose(key, on):
        if only.isdigit():
            return of_place(on, its[0], int(only)) if its[1] == "creature" else []
        return [one for one in of_fields(on, *its) if only in ("", one[0].lower())]
    raise ValueError(f"There is nothing to hear of {key}")
