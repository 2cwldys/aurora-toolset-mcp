"""What a library hangs below the name of whoever or whatever is chosen in our own toolset: a button, a few questions, and the calls that come of the answers. The calls are those that an agent would make for the
same, so whoever chooses "sweeps" from a list and whoever says "Ada sweeps" get the same. See shelf.Button. Engine"""
import re

import creatures
import palette
import shelf
from module_check import load_gff

LISTS = {"creature": "Creature List", "placeable": "Placeable List", "door": "Door List", "trigger": "TriggerList", "waypoint": "WaypointList", "store": "StoreList", "sound": "SoundList", "encounter": "Encounter List"}
KEY = re.compile(r"thing:(\w+)/(\w+)/(\d+)")


def meant(key, files):
    """-> shelf.Chosen of a KEY of panels.py: "thing:inn/creature/2", or None. A blueprint has no place in which something could be done"""
    hit = KEY.fullmatch(key)
    if not hit or hit[2] not in LISTS or f"{hit[1]}.git" not in files:
        return None
    rows = load_gff(files[f"{hit[1]}.git"])[0].get(LISTS[hit[2]], ())
    return shelf.Chosen(hit[1], hit[2], int(hit[3]), rows[int(hit[3])]) if int(hit[3]) < len(rows) else None


def beside(kind, fields, haks):
    """[{name, title, about}] of the buttons for this one, for the form of it"""
    return [{"name": one.name, "title": one.title, "about": one.about} for one in shelf.BUTTONS if one.kind == kind and one.fits(fields, haks)]


def its(name, key, files, haks):
    button, one = next((button for button in shelf.BUTTONS if button.name == name), None), meant(key, files)
    if not button:
        raise ValueError(f"No library has a button {name!r}")
    if not one or one.kind != button.kind or not button.fits(one.fields, haks):
        raise ValueError(f"{key} has no button {name!r}")
    return button, one


def called(one):
    return (creatures.called(one.fields) if one.kind == "creature" else palette.spoken(one.fields.get("LocName") or one.fields.get("LocalizedName"))) or str(one.fields.get("Tag", "")) or one.kind


def asked(name, key, files, haks):
    """What the page asks: the title of the window, and its boxes as they are filled in now"""
    button, one = its(name, key, files, haks)
    return {"title": f"{button.title}: {called(one)}", "boxes": [box._asdict() for box in button.asks(one, files, haks)]}


def answered(name, key, files, haks, answers):
    """{"steps": [the calls that come of it], "says": what is done, for Undo}"""
    button, one = its(name, key, files, haks)
    steps, says = button.calls(one, files, haks, {str(name): value for name, value in answers.items()})
    return {"steps": steps, "says": f"{called(one)}: {says}"}
