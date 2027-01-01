"""Sounds: what this library brings along"""
import re
from typing import Literal

from mcp.server.mcpserver.exceptions import ToolError

import allowed
import ambience
import demands
import gamesounds
import listened
import naming
import settings
import soundbook
import soundlist
import switcher
import voicebook
from module_check import load_gff
from shelf import Library, Net, bench

here = Library(
    __file__, "1.0", "sounds in areas, of creatures and things, in scripts; the game's own, made here, free ones from the internet; who made them",
    start='`make_sound` (a sound in an area, from a sentence: "crows now and then by day") and `find_sounds` (the user listens and takes one, also free ones from the internet)',
    rule='Sounds in an area: make_sound, "crows now and then by day, everywhere". To choose one, find_sounds plays some in their browser, with where="online" also free ones from the internet.',
    parts=[["sounds", r"\b(?:sounds?|music|noises?)\b", "make_sound", "new_area set_properties edit_blueprint"]],
    alive=["a sound of its own", "make_sound"],
    online={"sounds": Net("online free sounds", "look for free sounds on the internet (only the words it looks for go out)",
                          "The Aurora agent wants to look for free sounds on the internet (openverse.org, freesound.org, wikimedia.org). Only these words go out: {words}, nothing about you or your module. "
                          "Is that all right?",
                          hosts=("api.openverse.org", "commons.wikimedia.org", "upload.wikimedia.org", "freesound.org", "cdn.freesound.org"), who="free-sound-search/1.0",
                          instead="sounds of the game or those made here")},
    settings={"sounds": ({"game": "the game's own first, then those the agent makes, and from the internet if you ask", "made": "those the agent makes first", "online": "free ones from the internet first",
                          "offline": "never from the internet"}, "Where the agent looks for sounds"),
              "freesound key": (r"\w{0,80}", "Only if you want more than ten searches a day: your own free key from https://freesound.org/apiv2/apply")},
    tries=[("a quiet forest where an owl hoots now and then at night", {
            "outside": lambda old, new: any(not new.inside(area) for area in new.areas),
            "the owl": lambda old, new: any(part.startswith("owl") for sound in new.sounds for part in sound.replace("_", " ").split())})])


@here.tool(asks=("sounds", lambda given: soundbook.goes_online(given["words"], given.get("where") or "") and not voicebook.meant(given["words"], given.get("where") or "")), always=True, doing="Looks for a sound: {words}", less=("wait",))
def find_sounds(words: str, where: Literal["", "game", "made", "online", "voices"] = "", wait: int = 0):
    """Sounds by what one hears: "old door creaks", of the game and made here; where="online": free ones from the internet, if the user likes none of these or prefers those.
    The page plays them, and the user takes one there: wait up to so many seconds for it, or go on and hear it later. What a line begins with is what make_sound,
    make_placeable, make_monster and edit_blueprint take. 14.2 is the second part of 14."""
    if voicebook.meant(words, where):
        rows, said = voicebook.find(words)
        if not rows:
            raise ToolError(" ".join(said or [f"No voice for {words!r} has a sound here."]))
        return "\n".join([*(f"{row['take']} | {'fits partly: ' if row['near'] else ''}{row['name']} | {row['from']} | {row['like']}" for row in rows),
                          *said, *bench.played(words, rows, wait), 'Somebody gets it with {"Sound Set": "..."}, or by the words of make_person.'])
    try:
        rows, said = soundbook.find(words, where, tuple(bench.module_haks()))
    finally:
        allowed.stay_offline("sounds")
    if not rows:
        raise ToolError(" ".join([f"No sound for {words!r}.", *said, "Try other words" + ("." if where == "online" or said else ", or where='online'.")]))
    more = lambda row: f" | {len(row['variants'])} of them, to {row['variants'][-1]}" if row.get("variants") else f" | {len(row['parts'])} parts" if len(row.get("parts") or ()) > 1 else ""
    lines = [f"{row['take']} | {'fits partly: ' if row.get('near') else ''}{row['name']} | {row['from']} | {row['like']}{more(row)}" for row in rows]
    said += bench.played(words, rows, wait)
    if where != "online" and not any(row["take"].isdigit() for row in rows) and settings.of("sounds") != "offline":
        said.append("Not what they want? where='online' finds free ones on the internet.")
    return "\n".join([*lines, *filter(None, said)])


def to_be_heard(pieces, where):
    """"crows now and then", "a dripping sound": most of it is known, and only a sound goes like that"""
    for wish in map(ambience.understood, pieces):
        if not wish.words or len(wish.unused) > len(wish.words.split()) or not (wish.goes or wish.every or re.search(r"\b(?:sounds?|noises?|heard)\b", wish.sentence, re.I)):
            return None
    return {"what": "\n".join(pieces), **where}


@here.tool(always=True, tags=True, whole=True, takes=to_be_heard, doing="Makes the sound {name} {what}")
def make_sound(what: str, sounds: list[str] | None = None, name: str = "", area: str = "", x: float | None = None, y: float | None = None, next_to: str = "", hak: str = "my_things"):
    """QUICKEST way to a sound in an area, from a sentence: "a waterfall, heard 30 m far, next to the mill", "crows now and then by day, everywhere", "whispers around the tomb at
    night, quietly, every 20 to 40 seconds", "a deep bell for scripts". What is not said gets what fits. sounds: from find_sounds, such as ["14.2", "as_an_crow1"], or .wav
    and .mp3 files; without them the best there is. area with x and y in meters, or next_to, also places it.

    The same name again changes it, also the placed ones, and only what is said: "quieter, heard 8 m far". How it goes: on and on, now and then, every 20 to 40 seconds, once or for
    scripts. When: by day, at night, at dawn, in the evening, from 20 to 5 o'clock. Where: everywhere, heard 30 m far, around something. How loud: loud, quietly, very quietly.
    Several sounds play in turn, by chance. One that ends is made into a loop for "on and on". Several sentences: one in each line, without sounds.
    For scripts: PlaySound("code") by a creature or a thing, or SoundObjectPlay(GetObjectByTag("TAG")) and SoundObjectStop for one that is placed.
    What creatures and placeables sound like: edit_blueprint with {"Sounds": "attack: 14, growl; death: 15"} or {"Sounds": "open: 14; close: creak"}."""
    lines = [line for line in re.split(r"[\n;]+", str(what)) if line.strip()]
    lines = [part for line in lines for part in ambience.several(line)] if not sounds and not name else lines
    if not lines:
        raise ToolError("Say what shall be heard, such as 'crows now and then by day'")
    if sounds and len(lines) > 1:
        raise ToolError("sounds are for one sentence: call make_sound for each of them")
    near = [re.sub(r"\b(?:all )?a?round (?=(?:the|an?|my|our|that)\s)", "near ", line, flags=re.I) for line in lines]
    lines, wheres, lost = bench.places_of(near, area, x, y, next_to)
    rows, own = [naming.lines_of(line)[0] for line in lines], bench.own_files()
    spots = ["" if not where else "area" if where.x is None and not where.next_to and not where.rooms else "around" if near[min(n, len(near) - 1)] not in str(what) else "spot" for n, where in enumerate(wheres)]
    files, blueprints, made = ambience.built([ambience.understood(sentence, name if len(rows) == 1 and name else title) for title, sentence in rows], sounds or (), own, tuple(bench.module_haks()), hak, spots)
    text = [*map(ambience.line_of, made), bench.brought_in(hak, files, blueprints)]
    if old := {one.code: load_gff(own[f"{one.code}.uts"])[0] for one in made if not one.fresh}:
        text += bench.jobs().renew(old, "sound")
    if any(wheres):
        text += bench.put(bench.jobs(), wheres, [bench.Put("sound", one.code, one.title, 1, 0, one.fresh) for one in made])
    elif any(one.fresh and one.goes != ambience.ONCE for one in made):
        text.append(f"To place it: place(area, [{{'kind': 'sound', 'what': {made[0].code!r}, 'x': ..., 'y': ...}}]), in meters.")
    return "\n".join([*text, *lost])


switcher.SHOWS.append(soundlist.KIND)
gamesounds.SOURCES.append(gamesounds.Source(soundbook.known, "no number of find_sounds", f"nothing that is made here ({', '.join(soundbook.HERE)})"))
demands.HEARS.append(listened.hears)
demands.CHECKS.append(listened.checks)
