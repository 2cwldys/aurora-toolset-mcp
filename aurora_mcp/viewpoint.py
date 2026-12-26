"""From where a finished area is best looked at: what a player sees who comes in, and the heart of the scene, where most is going on"""
import collections
import math
import re

import scenes
import walk

NEAR = 7  # meters around the heart that one picture shows
MOST = 14  # so many spots shall not be hidden by a wall
BEHIND = 12  # meters behind a player that the camera of a picture is, see "eye" in scenes.py
SKYWARD, BACK, FREE = -7, 5, 30  # degrees down and meters behind of a camera that looks past somebody up to the sky, and so many meters nothing shall stand before them
BEST = re.compile(rb"(?im)^#.*\bbest seen to (\d+) degrees")  # what the model of a sky may say of itself: where the best of it stands, clockwise from north
WEIGHT = {"creature": 3.0, "placeable": 0.4}
STOPS, TOGETHER, DOORSTEP = 5, 3.5, 2.0  # of a walk: people and things it goes to, meters between those that are one of them, and meters inside of the door where it begins
HEART = re.compile(r"throne|altar|shrine|dais|stage|(^|\W)(bar|counter|statue of)(\W|$)|portal|coffin|sarcophag", re.I)  # what a room is about, even with nobody there. The same as in inside.js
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


def skyward(ground, model=None, way=None):
    """(x, y, height, the way they look to) of somebody who looks up to the sky: with open ground before them, for a house would hide it. model: the file of that sky, way: where to, if somebody said it"""
    across, along = ground.width * scenes.TILE, ground.height * scenes.TILE
    off = lambda spot: math.dist(spot, (across / 2, along / 2))
    spots = sorted((spot for a in range(12) for b in range(12) if ground.up(*(spot := (across * (a + 0.5) / 12, along * (b + 0.5) / 12)), free=True) is not None), key=off)
    if not spots:
        raise ValueError("Nobody can stand there and look up")
    if way is None:
        best = BEST.search(model or b"")
        way = -int(best[1]) % 360 if best else ground.look_out(*spots[0])[3]
    return ground.look_out(*max(spots, key=lambda spot: 5 * ground.open_for(*spot, way + 180, BACK) + ground.open_for(*spot, way, FREE) - off(spot) / 20), way)


def tour(git, rooms=()):
    """What a walk through an area shows -> (where it begins or None, [(x, y) of what it goes to, the heart of it all last]). git: the fields of its .git, rooms: see scenes.main_room, or none outside.
    In the room that matters it begins at the door which is farthest from its heart, for so one has it before one's eyes"""
    there = [one for one in standing(git) if one[0] == "creature" or HEART.search(one[1])]
    tiles = None
    if rooms:
        number = scenes.main_room(rooms, [one[2:4] for one in there if one[0] == "creature"])
        tiles = {tuple(spot) for spot in next(room[2] for room in rooms if room[0] == number)}
        there = [one for one in there if (int(one[2] // scenes.TILE), int(one[3] // scenes.TILE)) in tiles]
    many = collections.Counter(re.sub(r"[\d\s]+$", "", one[1]).lower() for one in there)
    groups = []  # [[how much it counts, x, y, how many]]
    for one in sorted(there, key=lambda one: many[re.sub(r"[\d\s]+$", "", one[1]).lower()]):
        worth = 1.5 if many[re.sub(r"[\d\s]+$", "", one[1]).lower()] > 1 and one[0] == "creature" else 3
        if near := next((group for group in groups if math.dist(group[1:3], one[2:4]) < TOGETHER), None):
            near[:] = near[0] + worth, (near[1] * near[3] + one[2]) / (near[3] + 1), (near[2] * near[3] + one[3]) / (near[3] + 1), near[3] + 1
        else:
            groups.append([worth, one[2], one[3], 1])
    groups = sorted(groups, key=lambda group: -group[0])[:STOPS]
    begin, last = None, groups[0][1:3] if groups else None
    if tiles:
        middle = [sum(tile[k] for tile in tiles) / len(tiles) * scenes.TILE + scenes.TILE / 2 for k in (0, 1)]
        last = last or middle
        beside = lambda x, y: any(a * scenes.TILE - 1 <= x <= (a + 1) * scenes.TILE + 1 and b * scenes.TILE - 1 <= y <= (b + 1) * scenes.TILE + 1 for a, b in tiles)
        doors = [spot for one in git.get("Door List", ()) if beside(*(spot := (float(one.get("X", 0)), float(one.get("Y", 0)))))]
        begin = max(doors or [((a + 0.5) * scenes.TILE, (b + 0.5) * scenes.TILE) for a, b in tiles], key=lambda spot: (math.dist(spot, last), spot))
        if doors and (far := math.dist(begin, middle)):
            begin = tuple(v + (m - v) * min(1, DOORSTEP / far) for v, m in zip(begin, middle))
    stops, here = [], begin
    others = [tuple(group[1:3]) for group in groups[1:]]
    while others:  # each time to the nearest
        here = min(others, key=lambda spot: math.dist(spot, here or (0, 0)))
        others.remove(here)
        stops.append(here)
    return begin, stops + ([tuple(last)] if groups else [])


def told(there):
    """What stands there, counted"""
    many = {kind: collections.Counter(name for one, name, *_ in there if one == kind) for kind in WEIGHT}
    line = lambda kind, most: ", ".join(f"{n} {name}" for name, n in many[kind].most_common(most)) or "nobody" * (kind == "creature") or "nothing"
    return f"People there: {line('creature', 20)}. Things: {line('placeable', 16)}."
