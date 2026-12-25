"""From where a finished area is best looked at: what a player sees who comes in, and the heart of the scene, where most is going on"""
import collections
import math
import re

import scenes
import walk

NEAR = 7  # meters around the heart that one picture shows
MOST = 14  # so many spots shall not be hidden by a wall
BEHIND = 12  # meters behind a player that the camera of a picture is, see "eye" in scenes.py
WEIGHT = {"creature": 3.0, "placeable": 0.4}
SMALL = {"the", "and", "with", "his", "her", "its", "their", "who", "that", "there", "for", "from", "has"}


def words_of(text):
    return {word.rstrip("s") for word in re.findall(r"[a-z]{3,}", text.lower())} - SMALL


def standing(git):
    """[(kind, name, x, y, z)] of the people and things of an area. git: the fields of its .git"""
    return [(kind, scenes.palette_name(entry), *(float(entry.get(f"{axis}Position", entry.get(axis, 0))) for axis in "XYZ")) for kind, entry in scenes.placed(git) if kind in WEIGHT]


def heart(there, wish=""):
    """there: see standing. wish: what somebody wanted, for what they named counts most -> {"at": its middle, "points": [the spots that matter, the most important first]}"""
    if not there:
        raise ValueError("Nothing stands in it yet, so it has no heart")
    named = words_of(wish)
    heavy = lambda one: WEIGHT[one[0]] + (3.0 if named & words_of(one[1]) else 0)
    around = lambda spot: [one for one in there if math.dist(one[2:4], spot[2:4]) <= NEAR and abs(one[4] - spot[4]) < 3]
    most = max(there, key=lambda spot: sum(heavy(one) * (1 - math.dist(one[2:4], spot[2:4]) / NEAR / 2) for one in around(spot)))
    its = sorted(around(most), key=lambda one: (-heavy(one), math.dist(one[2:4], most[2:4])))
    whole = sum(map(heavy, its))
    return {"at": [round(sum(heavy(one) * one[axis] for one in its) / whole, 2) for axis in (2, 3, 4)], "points": [[round(one[2], 2), round(one[3], 2), round(one[4] + 1, 2)] for one in its[:MOST]]}


def room_behind(git, ground, stands):
    """So many meters of the same room lie behind a player who stands and looks so, at most BEHIND. The ground goes on through a door, so doors count by themselves"""
    x, y, _, way = stands
    ahead = -math.sin(math.radians(way)), math.cos(math.radians(way))
    doors = [-along for one in git.get("Door List", []) for a, b in ((float(one["X"]) - x, float(one["Y"]) - y),) if (along := a * ahead[0] + b * ahead[1]) < 0 and abs(a * ahead[1] - b * ahead[0]) < 3]
    return min([ground.open_for(x, y, way + 180, BEHIND), BEHIND, *map(int, doors)])


def way_in(info, area, git, ground, to):
    """(x, y, height, the way they look to) of a player who comes into the area: where the module begins, else a few steps inside of a door. None if nobody knows. info: the fields of
    module.ifo, to: where they shall look"""
    if str(info.get("Mod_Entry_Area", "")).lower() == area:
        x, y = float(info["Mod_Entry_X"]), float(info["Mod_Entry_Y"])
    else:
        doors = sorted(git.get("Door List", []), key=lambda one: not str(one.get("LinkedTo", "")))  # first of all one that leads somewhere
        if not doors:
            return None
        x, y = float(doors[0]["X"]), float(doors[0]["Y"])
        if far := math.dist((x, y), to):
            x, y = x + min(3, far / 2) * (to[0] - x) / far, y + min(3, far / 2) * (to[1] - y) / far
    if (far := math.dist((x, y), to)) <= 1:
        return ground.look_out(x, y)
    way = math.degrees(math.atan2(x - to[0], to[1] - y))
    ahead = (to[0] - x) / far, (to[1] - y) / far
    # the camera is behind them: who stands right at a door has it outside, and sees that door
    room = lambda on: room_behind(git, ground, (x + on * ahead[0], y + on * ahead[1], 0, way))
    on = max(range(int(min(BEHIND, far / 2)) + 1), key=lambda on: (room(on), -on))
    return ground.look_out(x + on * ahead[0], y + on * ahead[1], way)


def told(there):
    """What stands there, counted"""
    many = {kind: collections.Counter(name for one, name, *_ in there if one == kind) for kind in WEIGHT}
    line = lambda kind, most: ", ".join(f"{n} {name}" for name, n in many[kind].most_common(most)) or "nobody" * (kind == "creature") or "nothing"
    return f"People there: {line('creature', 20)}. Things: {line('placeable', 16)}."
