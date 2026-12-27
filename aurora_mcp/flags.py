"""Numbered flags that the user put on things and spots of a preview. To them these are tags: "look at my 3rd tag", "put the statue at tag 2". Here each gets the words an agent needs:
what it stands on, where that is in meters, in which room, on which side and how high, and what the user wrote on it. Nothing here needs the toolset: a scene knows it all.
(The Tag among the properties of an object is something else.)"""
import json
import math
import os
import re
import threading
import time
from pathlib import Path
from typing import NamedTuple

import gamepictures
from modelbox import BODY
from stage import keep
from terrain import TILE

MOST, LONG = 30, 300  # flags of a scene, letters on each
numbering = False  # whether what has no tag of the user gets a number by itself: only while they are on the phone, see phone.py
OLD = 2 * 86400  # seconds: older ones don't come back in a new preview
FLAT = 0.7  # how far up a face looks that is a floor or a top
NEAR = 6  # meters: what is so close is named
LAID = 0.25, 2.2  # so high a top can be on which something is put
BEFORE = 0.6  # meters before a wall something stands that shall be at it
WALL = {"stone", "wood", "rock", "brick", "plaster", "ground", "ice", "other", "shadow"}  # what the walls of a room are made of. All else is something on them
FACES = r"\b(?:facing|looking)\b"
WAYS = ("north", "northwest", "west", "southwest", "south", "southeast", "east", "northeast")  # counterclockwise from north
SIDES = ("front", "front left", "left side", "back left", "back", "back right", "right side", "front right")  # its own left and right
JOINTS = {"head_g": "the head", **{joint: "the " + {"l": "left ", "r": "right "}.get(joint[0] if part[:-1] in ("sho", "bicep", "fore", "hand", "leg", "shin", "foot") else "", "") + {
    "sho": "shoulder", "bicep": "upper arm", "fore": "forearm", "leg": "thigh"}.get(part[:-1], part.rstrip("lr") if part[:-1] in ("hand", "shin", "foot") else part) for part, (joint, _, _) in BODY.items()},
          "rhand": "what the right hand holds", "lhand": "what the left hand holds", "cloak_g": "the cloak"}
PARTS = r"head|helmet|horn|beard|hair|ear|eye|jaw|neck|chest|torso|body|belly|spine|pelvis|hip|shoulder|arm|elbow|hand|claw|finger|leg|thigh|knee|shin|foot|toe|tail|wing|lid|door|handle|wheel|blade|hilt|grip"
NUMBERS = {word: n for n, word in enumerate(("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"), 1)}
ONE = rf"(?:(?:the|my|our|your|that)\s+)?(?:(?:tag|flag)\s*(?:number\s*|no\.?\s*|nr\.?\s*|#\s*)?(\d{{1,2}})|#?\s*(\d{{1,2}}|{'|'.join(NUMBERS)})(?:st|nd|rd|th)?\s+(?:tag|flag))(?:\s+is)?(?!\w)"
SPOKEN = re.compile(rf"(?P<how>\b(?:right\s+|directly\s+|just\s+)?(?:next to|beside|besides|close to|near(?: to)?|in front of|alongside|behind|around|round|by|at|on|onto|to|where|facing(?: to)?|looking (?:at|to))\s+)?{ONE}", re.I)
BESIDE = r"next to|beside|close|near|front|along|by\b"


class Flag(NamedTuple):
    number: int
    words: str
    at: tuple  # x, y, z in meters
    up: tuple  # where the face looks to
    thing: dict | None  # what it stands on: one of the things of the scene
    part: list  # the names of the piece it is on, and of all that this hangs on
    look: str  # the picture there
    seen: list  # the numbers that are in its picture
    shot: str = ""

    @property
    def ground(self):
        """Whether it stands on a floor or on top of something"""
        return self.up[2] >= FLAT

    @property
    def way(self):
        """Where a wall looks to, in degrees counterclockwise from north"""
        return math.degrees(math.atan2(-self.up[0], self.up[1])) % 360


# ---- keeping them ----------------------------------------------------------------------------------------------------
def clean(rows):
    """What the page sent, without anything that doesn't belong there"""
    out = []
    numbers = lambda value, many: [round(float(v), 4) for v in value] if isinstance(value, list) and len(value) == many and all(isinstance(v, (int, float)) and math.isfinite(v) and abs(v) < 1e5 for v in value) else None
    for row in rows[:MOST] if isinstance(rows, list) else ():
        if not isinstance(row, dict) or not isinstance(n := row.get("n"), int) or not 0 < n < 1000 or not (at := numbers(row.get("at"), 3)):
            continue
        new = {"n": n, "words": " ".join(str(row.get("words") or "").split())[:LONG], "at": at, "up": numbers(row.get("up"), 3) or [0, 0, 1], "look": str(row.get("look") or "")[:32],
               "shot": shot if re.fullmatch(r"[\w-]{1,60}", shot := str(row.get("shot") or "")) else "",  # the name of its picture
               "part": [str(name)[:40] for name in row.get("part") or () if isinstance(name, str)][:8], "seen": [v for v in row.get("seen") or () if isinstance(v, int)][:MOST]}
        on = row.get("on") if isinstance(row.get("on"), dict) else {}
        if row.get("auto"):  # the user didn't set it
            new["auto"] = True
        if isinstance(row.get("thing"), int) and row["thing"] >= 0:
            new["thing"] = row["thing"]
            if isinstance(on.get("mesh"), int) and numbers(on.get("face"), 3) and numbers(on.get("share"), 3):
                new["on"] = {"mesh": on["mesh"], "face": [int(v) for v in on["face"]], "share": numbers(on["share"], 3)}
        out.append(new)
    return out


def file_of(folder, scene):
    return Path(folder) / "scenes" / f"{scene}.json"


WRITES = threading.Lock()  # the page sends its tags while a tool writes something else into the same scene
latest = 0  # when the last one was written, in nanoseconds


def changed(folder, scene, newest=True, **what):
    """Writes into a scene that is there -> whether it is there. The file that was written last is the newest preview: for what must not change that, newest is False"""
    global latest
    path = file_of(folder, scene)
    try:
        with WRITES:
            before = path.stat().st_mtime_ns
            keep(path, json.dumps(json.loads(path.read_text("utf-8")) | what, ensure_ascii=False), same=False)
            latest = max(path.stat().st_mtime_ns, latest + 1000) if newest else latest  # the clock of Windows gives two quick ones the same time
            os.utime(path, ns=(latest, latest) if newest else (before, before))
        return True
    except (OSError, ValueError):
        return False  # it was tidied away


def on_the_same(row, before, now):
    """A flag in the next picture: on the same thing, wherever that is now. If it is gone, the flag stays at its place"""
    if (n := row.get("thing")) is None or n >= len(before):
        return row
    own = lambda one: (one.get("is"), one.get("name"))
    at = lambda one: one.get("at") or [0, 0, 0]
    near = sorted((math.dist(at(one), at(before[n])), m) for m, one in enumerate(now) if own(one) == own(before[n]))
    if not near:
        return {key: value for key, value in row.items() if key not in ("thing", "on")} | {"part": []}
    return row | {"thing": near[0][1], "at": [round(a + b - c, 3) for a, b, c in zip(row["at"], at(now[near[0][1]]), at(before[n]))]}


def carried_on(folder, name, things=()):
    """The flags of the last preview of the same thing: whoever set them looks at it again. things: what stands in the new one, for their order may be another. In an area a flag stays at its place if
    its thing is gone. What was shown for itself, such as a robe beside the king who wears it, has no place without the king"""
    try:
        for path in sorted((Path(folder) / "scenes").glob("*.json"), key=lambda file: -file.stat().st_mtime)[:40]:
            if time.time() - path.stat().st_mtime > OLD:
                break
            scene = json.loads(path.read_text("utf-8"))
            if name in (scene.get("name"), scene.get("area")):
                rows = [(row, on_the_same(row, scene.get("things") or (), things)) for row in scene.get("flags") or () if numbering or not row.get("auto")]
                return [new for old, new in rows if scene.get("area") or "thing" in new or "thing" not in old]
    except (OSError, ValueError):
        pass
    return []


def scenes_with(folder):
    """Every scene that has flags, the latest first"""
    try:
        files = sorted((Path(folder) / "scenes").glob("*.json"), key=lambda file: -file.stat().st_mtime)
    except OSError:
        return
    for path in files:
        try:
            scene = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if scene.get("flags"):
            yield scene


def of(scene):
    """[Flag] of a scene"""
    things = scene.get("things") or []
    return [Flag(row["n"], row["words"], tuple(row["at"]), tuple(row["up"]), things[row["thing"]] if row.get("thing", len(things)) < len(things) else None,
                 row.get("part") or [], row.get("look") or "", row.get("seen") or [], row.get("shot", ""))
            for row in scene.get("flags") or ()]


def found(folder, number=0):
    """(the scene, its flags): that of the latest one that has this number, or any -> None if there is none"""
    for scene in scenes_with(folder):
        flags = of(scene)
        if not number or any(flag.number == number for flag in flags):
            return scene, flags
    return None


# ---- in words --------------------------------------------------------------------------------------------------------
def way_to(a, b):
    """In which direction b lies, seen from a"""
    return WAYS[round(math.degrees(math.atan2(a[0] - b[0], b[1] - a[1])) / 45) % 8]


def side_of(thing, up):
    """Which side of a thing a face belongs to, with its own left and right"""
    if up[2] >= FLAT or up[2] <= -FLAT:
        return "top" if up[2] > 0 else "underside"
    if "looks" not in thing:
        return ""
    return SIDES[round((math.degrees(math.atan2(-up[0], up[1])) - thing["looks"]) / 45) % 8]


def part_of(names):
    """A piece of a model in plain words, by the names of its joints, or """""
    lower = [name.lower() for name in names]
    for name in lower:
        if name in JOINTS:
            return JOINTS[name]
    for name in lower[:3]:
        if hit := re.search(rf"(?:^|[\d_])(left_?|right_?|[lr]_?)?({PARTS})(?![a-z]{{3}})", name):
            side = {"l": "left ", "r": "right "}.get((hit[1] or " ")[0], "")
            return f"the {side}{hit[2]}"
    return ""


def picture_of(name):
    """(the kind of the game's picture there, what it shows)"""
    swatch = gamepictures.swatches().get(name.lower())
    return (swatch.kind, swatch.words.lstrip("~").strip()) if swatch else ("", "")


def room_at(scene, x, y):
    """(its number, what it is) of the room at a spot, as the scene has them"""
    return next(((n, kind) for n, kind, tiles in scene.get("rooms") or () if [int(x // TILE), int(y // TILE)] in tiles), None)


def called(thing):
    """A thing of an area as other tools take it: its tag and where it is, for there may be several"""
    kind, code, tag = thing["is"]
    return f"{tag or code} at {thing['at'][0]:g}, {thing['at'][1]:g}"


def in_words(scene, flag):
    """One line for one flag"""
    x, y, z = flag.at
    area, thing, text = scene.get("area"), flag.thing, f"Tag {flag.number}" + (f", the user wrote \"{flag.words}\"" if flag.words else "") + ": "
    kind, shows = picture_of(flag.look)
    known = f" ({', '.join(filter(None, (kind, shows if shows != kind else '', f'picture {flag.look}')))})" if flag.look and flag.look != "null" else ""
    room = area and room_at(scene, x, y)
    where = f"{f'room {room[0]}' + (f', the {room[1]}' if room[1] else '') if room else scene.get('title', '')} at {x:.1f}, {y:.1f} m" if area else ""
    if thing and thing.get("name"):
        part, side, up = part_of(flag.part), side_of(thing, flag.up), z - thing.get("at", (0, 0, 0))[2]
        piece = " of ".join(filter(None, (part, f"the {side}" if side and not part else "", thing["name"])))
        what = f" ({thing['is'][1]}), who isn't there yet: {thing['comes']}" if thing.get("comes") else f" ({thing['is'][0]} {thing['is'][1]}, tag {thing['is'][2] or 'none'})" if thing.get("is") else ""
        text += piece + what + f", {up:.2f} m up" + (f" at {x:.1f}, {y:.1f} m" if area and flag.ground and what[2:].startswith("placeable") else "") + (f", on its {side}" if part and side else "")
        if area and thing.get("comes"):
            text += f". Shown in {where.replace(f'{x:.1f}, {y:.1f}', '{:.1f}, {:.1f}'.format(*thing['at'][:2]))}. No tool finds anybody there: change what brings them"
        elif area and thing.get("is"):
            text += f". It stands in {where.replace(f'{x:.1f}, {y:.1f}', '{:.1f}, {:.1f}'.format(*thing['at'][:2]))}. For set_properties: {area + ' > ' + called(thing)!r}"
        elif not area:
            own = " > ".join(flag.part[:3])
            text += f". The piece is called {own}{known}" if own else known
        return text + "."
    house = next((place for place in scene.get("places") or () if place[0] <= x <= place[2] and place[1] <= y <= place[3]), None)
    if flag.ground:
        text += f"the {'ground' if z < 0.3 or not area else 'floor or a top'}{known}"
    else:
        looks = f"that looks {WAYS[round(flag.way / 45) % 8]}"
        text += (f"the ceiling{known}" if flag.up[2] < -FLAT else f"a wall {looks}{known}" if not kind or kind in WALL else f"the {shows or kind} {looks}, a part of the {'room' if scene.get('inside') else 'tile'} itself{known}") \
            + (f", {z:.1f} m up" if area else "")
    if house:
        return f"{text} of the {house[4]}, {house[5]}, {z:.1f} m up."
    if not area:
        return f"{text}, {math.dist((x, y), (0, 0)):.1f} m from the middle."
    text += f", {where}" + (f", {z:.2f} m high" if flag.ground and abs(z) > 0.05 else "") + f", tile {int(x // TILE)}, {int(y // TILE)}"
    near = sorted((math.dist((x, y), one["at"][:2]), n) for n, one in enumerate(scene.get("things") or ()) if one.get("is") and one.get("name") and not one.get("comes"))
    close = [f"{far:.1f} m {way_to(scene['things'][n]['at'], (x, y))} of the {scene['things'][n]['name']}" for far, n in near[:2] if 0.05 < far < NEAR]
    return text + (f"; {' and '.join(close)}" if close else "") + "."


def shots(folder, flags, number=0):
    """The pictures that show them, each from where the user stood when they set a flag: that of one number, or as few as show all, two at most"""
    there = lambda flag: (Path(folder) / "shots" / f"{flag.shot}.jpg") if flag.shot else None
    rows = [flag for flag in reversed(flags) if number in (0, flag.number) and (path := there(flag)) and path.is_file()]
    left, out = {flag.number for flag in flags}, []
    while rows and left and len(out) < 2:
        best = max(rows, key=lambda flag: len(left & {*flag.seen, flag.number}))
        if out and not left & {*best.seen, best.number}:
            break
        out.append(there(best))
        left -= {*best.seen, best.number}
        rows.remove(best)
    return out[:1] if number else out


def told(scene, number=0):
    """All flags of a scene in words, or one -> [lines]"""
    return [in_words(scene, flag) for flag in of(scene) if number in (0, flag.number)]


# ---- as a place for the tools -------------------------------------------------------------------------------------------
class Spot(NamedTuple):
    """What "tag 3" means as a place in an area"""
    area: str
    x: float
    y: float
    up: float = 0  # meters above the ground, if it is on top of something, such as a table
    thing: str = ""  # what it stands on: "CHAIR at 30, 41"
    facing: str = ""  # away from the wall it is on
    flat: bool = False  # it is a rug or the like, on which everything can stand

    @property
    def beside(self):
        return "" if self.flat else self.thing

    @property
    def looked_at(self):
        return self.beside or f"{self.x:g}, {self.y:g}"

    def as_next_to(self, people=False):
        """As next_to takes it: beside the thing, or exactly there. Nobody is set on a table"""
        if self.beside and (people or not self.up):
            return self.beside
        return f"{self.x:g}, {self.y:g}" + (f", {self.up:g} m up" if self.up and not people else "")


def number_in(said):
    return next((int(part) if part.isdigit() else NUMBERS[part.lower()] for part in said if part), 0)


def alone(text):
    """The number in "tag 3", "my 3rd tag" or "at tag 3", if there is nothing else, or 0"""
    hit = SPOKEN.fullmatch(str(text).strip(" .!"))
    return number_in(hit.groups()[1:]) if hit else 0


def mentioned(value):
    """Whether something that a tool was given speaks of a tag"""
    if isinstance(value, dict):
        return any(mentioned(part) for part in value.values())
    if isinstance(value, (list, tuple)):
        return any(mentioned(part) for part in value)
    return isinstance(value, str) and bool(SPOKEN.search(value))


def numbers(value):
    """Every number of a tag that a tool was given"""
    parts = value.values() if isinstance(value, dict) else value if isinstance(value, (list, tuple)) else ()
    return {number_in(hit.groups()[1:]) for hit in SPOKEN.finditer(value)} if isinstance(value, str) else {number for part in parts for number in numbers(part)}


def spot(folder, number, area="", ground=None, planned=True):
    """-> Spot. area: the one that the tool was told. ground(area, x, y): how high it is there, or None if there is no such area yet. planned: whether that is good enough"""
    if not (hit := found(folder, number)):
        there = sorted({flag.number for scene in scenes_with(folder) for flag in of(scene)})
        raise ValueError(f"There is no tag {number}. " + (f"There are: {', '.join(map(str, there))}" if there else "The user has set none: on the preview page they press Tag, then click on a thing or a spot")
                         + ". Nothing was made.")
    scene, flags = hit
    flag = next(one for one in flags if one.number == number)
    if not scene.get("area"):
        raise ValueError(f"Tag {number} is no place in an area. {in_words(scene, flag)} Say it in your own words, or make another preview. Nothing was made.")
    if area and area.lower().removesuffix(".are") not in (scene["area"], str(scene.get("title")).lower()):
        raise ValueError(f"Tag {number} is in {scene['area']}, not in {area}. Nothing was made.")
    x, y, z = (round(v, 2) for v in flag.at)
    low = ground(scene["area"], x, y) if ground else None
    if ground and low is None and not planned and scene.get("state") == "preview":
        raise ValueError(f"Tag {number} is in {scene['title']}, which is only a preview so far. preview(number={scene.get('number', 0)}, things=[...]) changes it there; after the user's yes make_it makes it. "
                         "Nothing was made.")
    low = low or 0 if ground or scene.get("inside") else z
    if flag.thing and flag.thing.get("comes"):
        return Spot(scene["area"], *(round(v, 2) for v in flag.thing["at"][:2]), 0)  # nobody is there yet to stand beside, but the ground is
    thing = flag.thing if flag.thing and flag.thing.get("is") else None
    up = round(z - low, 2) if flag.ground and (not thing or thing["is"][0] == "placeable") else 0
    flat = bool(thing) and flag.ground and thing["is"][0] == "placeable" and up <= LAID[0]
    up = up if LAID[0] < up < LAID[1] else 0
    if thing:
        return Spot(scene["area"], *((x, y) if up or flat else (round(v, 2) for v in thing["at"][:2])), up, called(thing), flat=flat)
    if flag.ground:
        return Spot(scene["area"], x, y, up)
    return Spot(scene["area"], round(x + flag.up[0] * BEFORE, 2), round(y + flag.up[1] * BEFORE, 2), 0, "", WAYS[round(flag.way / 45) % 8])


def is_somebody(folder, number, what):
    """Whether "hall > GUARD" is a creature in the picture that has this flag"""
    tag = str(what or "").split(">")[-1].split(" at ")[0].strip().lower()
    return any(one["is"][0] == "creature" and tag in (one["is"][2].lower(), str(one.get("name")).lower()) for one in found(folder, number)[0].get("things") or () if one.get("is"))


def in_sentence(text, folder, area="", people=False, ground=None, planned=True):
    """"a guard next to my 2nd tag" -> ("a guard next to CHAIR at 30, 41", the area it is in, or area). What stands in quotes is what somebody says"""
    def said(hit):
        nonlocal area
        number, how = number_in(hit.groups()[1:]), " ".join((hit["how"] or "").lower().split())
        place = spot(folder, number, area, ground, planned)
        area = place.area
        if not how:
            raise ValueError(f"{told(found(folder, number)[0], number)[0]} Say what it is instead of \"tag {number}\": that names only a place. Nothing was made.")
        if re.search("facing|looking", how):
            return f"{how} {place.looked_at}"
        if place.beside and (people or not place.up or re.search(f"{BESIDE}|round|behind", how)):
            return f"{how if re.search(f'{BESIDE}|round|behind', how) else 'next to'} {place.beside}"
        return f"at {place.as_next_to(people)}" + (f", facing {place.facing}" if place.facing and not re.search(FACES, text, re.I) else "")
    return "".join(part if n % 2 else SPOKEN.sub(said, part) for n, part in enumerate(re.split(r"(\"[^\"]*\"|“[^”]*”)", text))), area


def read(given, folder, people=False, ground=None, looks=False):
    """What a tool was given, with real places where it says "tag 3": in next_to, where, facing, in the settings of what stands there, and in sentences.
    looks: it only shows, also what isn't made yet"""
    given, area = dict(given), str(given.get("area") or "")
    looks = looks or "steps" in given  # preview
    if given.get("tool") and isinstance(given.get("values"), dict):  # what another tool would make
        usual = {"area": "", "where": ""} if given["tool"] == "furnish" else {}
        given["values"] = {name: value for name, value in read(usual | given["values"], folder, ground=ground, looks=True).items() if value != "" or name in given["values"]}
        return given
    if looks and (number := alone(area.split(">")[-1])):  # what a player sees there
        place = spot(folder, number, area.split(">")[0].strip() if ">" in area else "", ground)
        given["area"] = f"{place.area} > {place.x:g}, {place.y:g}" + (f", {place.facing}" if place.facing else "")
        return given
    if number := alone(given.get("where") or ""):
        place = spot(folder, number, area, ground, looks)
        area, given["where"] = place.area, f"{place.x:g}, {place.y:g}"
    if "where" in given and mentioned(given.get("what")):  # furnish: "two statues beside my 3rd tag"
        hit = SPOKEN.search(given["what"])
        place = spot(folder, number_in(hit.groups()[1:]), area, ground, looks)
        area, given["what"] = place.area, " ".join(SPOKEN.sub("", given["what"]).split()).strip(" ,")
        given["where"] = given["where"] or f"{place.x:g}, {place.y:g}"
    if number := alone(given.get("next_to") or ""):
        place = spot(folder, number, area, ground, looks)
        area, given["next_to"] = place.area, place.as_next_to(people)
    if "things" in given:
        things = []
        for thing in given["things"] or ():
            thing = dict(thing) if isinstance(thing, dict) else thing
            if isinstance(thing, dict) and (number := alone(thing.get("next_to") or "")):
                place = spot(folder, number, area, ground, looks)
                if thing.get("kind", "building") == "building":  # it stands on whole tiles
                    del thing["next_to"]
                    area, thing["x"], thing["y"] = place.area, int(place.x // TILE), int(place.y // TILE)
                    things.append(thing)
                    continue
                area, thing["next_to"] = place.area, place.as_next_to(thing.get("kind") == "creature")
                if place.facing and "facing" not in thing:
                    thing["facing"] = place.facing
            if isinstance(thing, dict) and (number := alone(thing.get("facing") or "")):
                place = spot(folder, number, area, ground, looks)
                area, thing["facing"] = place.area, place.looked_at
            things.append(thing)
        given["things"] = things
    if isinstance(given.get("values"), dict) and mentioned(given["values"]):
        values = {}
        for name, value in given["values"].items():
            if number := alone(value) if isinstance(value, str) and name.strip().lower() in ("next to", "facing") else 0:
                place = spot(folder, number, "", ground, planned=False)
                value = place.as_next_to(is_somebody(folder, number, given.get("what"))) if name.strip().lower() == "next to" else place.looked_at
            elif isinstance(value, str) and name.strip().lower() == "start" and (hit := SPOKEN.search(value)):
                place = spot(folder, number_in(hit.groups()[1:]), "", ground, planned=False)
                value = f"{value[:hit.start()].strip() or place.area} at {place.x:g}, {place.y:g}{value[hit.end():]}"
            values[name] = value
        given["values"] = values
    if number := alone(str(given.get("what") or "").split(">")[-1]) if "values" in given and not looks else 0:  # set_properties: the thing itself
        place = spot(folder, number, "", ground, planned=False)
        if not place.thing:
            raise ValueError(f"{told(found(folder, number)[0], number)[0]} That is no object whose settings could be changed. Nothing was changed.")
        given["what"] = f"{place.area} > {place.thing}"
    for name in ("who", "what"):
        if isinstance(given.get(name), str) and "where" not in given and mentioned(given[name]):
            given[name], area = in_sentence(given[name], folder, area, people, ground, looks)
    return given | ({"area": area} if "area" in given and area else {})
