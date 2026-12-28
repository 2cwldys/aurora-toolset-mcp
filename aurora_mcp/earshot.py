"""All that is heard in an area at once, for a page that plays it: its music and its background by day and by night, and each sound that lies in it, with its place and how far it reaches.

    of_area(on, git, are) -> {"day": {"music": [name, file], "around": [name, file], "loud": 0.6}, "night": {...}, "wait": 90, "placed": [{"name": "Birds", "at": [x, y, z], "files": [...], ...}]}
    told(heard) -> one line for whoever has no ears, such as an agent
Nothing is changed. Engine."""
import functools

import palette

MOST = 40  # so many sounds are kept for the page, those with the farthest reach first
FULL = 127  # as loud as the game knows
HOURS = {"day": range(6, 18), "night": (*range(18, 24), *range(6))}


def _named(on, table, row):
    """[what a list calls it, its file for the page] of a row of ambientmusic.2da or ambientsound.2da, or None if it is silence"""
    cells = on.row(table, row) if row > 0 else {}
    name = str(cells.get("RESOURCE") or "").lower()
    file = on.sound(data, packed=True) if name and (data := on.sound_file(name)) else None
    return [called(cells) or name, file] if file else None


def called(cells):
    """What a row of a table is called in a list: by its own words, or by a text of the game"""
    if cells.get("DISPLAYNAME"):
        return str(cells["DISPLAYNAME"]).replace("_", " ")
    number = str(cells.get("DESCRIPTION") or "")
    return palette.text_of(int(number)) if number.isdigit() else ""


def times_of(sound):
    """{"day", "night"} when it is heard. Times: 0 single hours, 1 by day, 2 by night, 3 always"""
    times = int(sound.get("Times", 3))
    if times:
        return [name for name, bit in (("day", 1), ("night", 2)) if times & bit]
    return [name for name, hours in HOURS.items() if any(int(sound.get("Hours", 0)) >> hour & 1 for hour in hours)]


def of_sound(on, sound):
    """What a page needs of a sound that lies in an area, or None if it is never heard"""
    number = lambda name, least=0.0: max(least, round(float(sound.get(name, 0)), 2))
    files = [on.sound(data, packed=True) for one in sound.get("Sounds", ()) if (data := on.sound_file(str(one.get("Sound", "")).lower()))]
    if not int(sound.get("Active", 1)) or not any(files) or not times_of(sound):
        return None
    everywhere = not int(sound.get("Positional", 0))
    return {"name": palette.palette_name(sound) or "a sound", "at": [round(float(sound.get(f"{axis}Position", 0)), 2) for axis in "XYZ"], "files": [file for file in files if file], "when": times_of(sound),
            "loud": round(min(1, number("Volume") / FULL), 3), "everywhere": everywhere, "near": number("MinDistance", 0.1), "far": number("MaxDistance", 0.1), "loops": bool(int(sound.get("Looping", 0))),
            "again": bool(int(sound.get("Continuous", 0))), "mixed": bool(int(sound.get("Random", 0))), "wait": [number("Interval") / 1000, number("IntervalVrtn") / 1000],
            "strays": [number("RandomRangeX"), number("RandomRangeY")] if int(sound.get("RandomPosition", 0)) else [0, 0]}


def always(are):
    """"day" or "night" where the sun never moves, else None"""
    return ("night" if int(are.get("IsNight", 0)) else "day") if are and not int(are.get("DayNightCycle", 1)) else None


def of_area(on, git, are=None):
    """on: a scenes.Stage, git and are: the fields of what stands in the area and of the area itself. None if nothing at all is heard there"""
    has = git.get("AreaProperties") or {}
    row = functools.partial(_named, on)
    out = {}
    for time, word, loud in (("day", "Day", "AmbientSndDayVol"), ("night", "Night", "AmbientSndNitVol")):
        out[time] = {"music": row("ambientmusic", int(has.get(f"Music{word}", 0))), "around": row("ambientsound", int(has.get(f"AmbientSnd{word}", 0))),
                     "loud": round(min(1, max(0, int(has.get(loud, 0))) / FULL), 3)}
    placed = [one for sound in git.get("SoundList", ()) if (one := of_sound(on, sound))]
    if only := always(are):  # whatever light one looks at it with, it is heard as it is there
        out = {time: out[only] for time in out}
        placed = [one | {"when": [*HOURS]} for one in placed if only in one["when"]]
    if not placed and not any(one["music"] or one["around"] for one in out.values()):
        return None
    return out | {"wait": round(int(has.get("MusicDelay", 0)) / 1000, 1), "placed": sorted(placed, key=lambda one: (not one["everywhere"], -one["far"]))[:MOST]}


def told(heard):
    """What of_area found, in a line for an agent, which can't hear it"""
    if not heard:
        return "Nothing at all is heard in it: no music, no background, no sound."
    times = {time: " and ".join(filter(None, [f"the music {one['music'][0]}" if one["music"] else "", f"{one['around'][0]} in the background" if one["around"] else ""])) or "neither music nor background"
             for time, one in heard.items() if time in ("day", "night")}
    lies = [f"{one['name']} " + ("everywhere" if one["everywhere"] else f"at {one['at'][0]:g}, {one['at'][1]:g}, up to {one['far']:g} m") + (f" (by {one['when'][0]})" if len(one["when"]) == 1 else "") for one in heard["placed"]]
    return ("Heard in it: " + (f"{times['day']}, by day and by night" if times["day"] == times["night"] else f"by day {times['day']}, by night {times['night']}")
            + (f". Besides: {'; '.join(lies[:8])}{f' and {len(lies) - 8} more' if len(lies) > 8 else ''}" if lies else "") + '. The user hears all of it with "Hear it" below the picture of the area.')
