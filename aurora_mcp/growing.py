"""A finished area made larger or smaller, or turned, with all that is in it. The old ground stays as it is, tile by tile with its lights, and every object keeps its place on it.
The new ground goes on from the old edge: hills run out, roads and streams lead on to the new border, woods and water end. It is planned here and checked against the
tileset; the toolset then takes the area in by its own import."""
import copy
import io
import itertools
import math
import random
import re
import zlib

from nwn import gff

import gfftree
from land import AROUND, SIDE_NAMES, SIDES, Land, edge, shape
from module_check import LISTS, load_gff
from terrain import TILE, buildings

SPOTS = (("X", "Y"), ("XPosition", "YPosition"))  # where an object of an area stands, by its kind
WHERE = {"southwest": (0, 0), "south": (.5, 0), "southeast": (1, 0), "west": (0, .5), "middle": (.5, .5), "east": (1, .5), "northwest": (0, 1), "north": (.5, 1), "northeast": (1, 1)}
WILD = re.compile(r"tree|forest|wood|jungle|water|swamp|lava|rock|cliff|chas|pit|mountain|ice|sand")  # grounds that go on beyond the old border for a bit
DROP = re.compile(r"\b(drop|delete|lose|remove|without)\b", re.I)  # what lies outside of a smaller area may go
METERS = re.compile(r"\bVector\s*\(\s*-?[\d.]+f?\s*,\s*-?[\d.]+f?\s*[,)]")  # a place in a script, by its meters
NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "a": 1, "an": 1}


# ---- what was asked for ----------------------------------------------------------------------------------------
def understood(words, width, height):
    """ "20 x 16", "20 x 16, the old ground in the northeast", "4 more in the west, 2 in the north" -> (new width, new height, (x, y) of the tile where the old southwest one goes)"""
    text = " ".join(str(words).lower().replace("×", "x").split())
    size, more = re.search(r"\b(\d+)\s*(?:x|by|,)\s*(\d+)\b", text), dict.fromkeys(SIDE_NAMES, 0)
    if size:
        wide, high = int(size[1]), int(size[2])
        corner = re.search(r"\b((?:north|south)(?:east|west)|north|south|east|west|cent(?:er|re)|middle)\b", text.replace("north ", "north").replace("south ", "south") if re.search(r"(north|south) (east|west)", text) else text)
        a, b = WHERE[{"center": "middle", "centre": "middle"}.get(corner[1], corner[1])] if corner else (0, 0)
        return wide, high, (round((wide - width) * a), round((high - height) * b))
    for part in re.split(r",|;|\band\b", text):
        side = re.search(r"\b(north|south|east|west)", part)
        number = re.search(r"\b(\d+|" + "|".join(NUMBER) + r")\b", part)
        if side and number:
            more[side[1]] += (int(number[1]) if number[1].isdigit() else NUMBER[number[1]]) * (-1 if re.search(r"\b(less|fewer|off|smaller|away|cut)\b", part) else 1)
        elif number and re.search(r"\b(every|each|all) (?:side|direction)|\ball (?:around|sides)|\baround\b", part):
            for one in more:
                more[one] += int(number[1]) if number[1].isdigit() else NUMBER[number[1]]
    if not any(more.values()):
        raise ValueError(f"How large? {words!r} says neither a size nor a side. Say \"20 x 16\" (the old ground stays in the southwest), \"20 x 16, the old ground in the middle\", or \"4 more in the west, 2 in the north\"")
    return width + more["east"] + more["west"], height + more["north"] + more["south"], (more["west"], more["south"])


# ---- the ground --------------------------------------------------------------------------------------------------
def ground(old, width, height, at, name=""):
    """-> (the Land of that size, what goes on over the old border in words). at: the tile where the old southwest one lies then.
    Its .old are the tiles of the old ground"""
    if not (2 <= width <= 32 and 2 <= height <= 32):
        raise ValueError(f"{width} x {height} tiles: an area has 2 to 32 each way")
    (ax, ay), new, told = at, copy.copy(old), []
    new.width, new.height = new.size = width, height
    kept = new.old = {(x + ax, y + ay) for x, y in old.tiles() if 0 <= x + ax < width and 0 <= y + ay < height}
    new.looks = {(x + ax, y + ay): look for (x, y), look in old.looks.items() if (x + ax, y + ay) in kept}
    if not new.looks:
        raise ValueError("Nothing of the old ground would be left")
    corners = {(x + dx, y + dy) for x, y in new.looks for dx, dy in AROUND}
    new.fixed = {(x + ax, y + ay): what for (x, y), what in old.fixed.items() if (x + ax, y + ay) in kept}
    new.corner = {(x + ax, y + ay): what for (x, y), what in old.corner.items() if (x + ax, y + ay) in corners}
    new.edge = {}
    for x, y in kept:
        for side in range(4):
            if what := old.edge.get(edge(x - ax, y - ay, side)):
                new.edge[edge(x, y, side)] = what
    new.remove, new.clear, new.wear, new.extras, new.lights = [], [], {}, [], {}
    fresh = [(x, y) for y in range(height + 1) for x in range(width + 1) if (x, y) not in new.corner]
    low, high = [min(v) for v in zip(*corners)], [max(v) for v in zip(*corners)]
    rim = [new.corner[spot] for spot in sorted(corners) if spot[0] in (low[0], high[0]) or spot[1] in (low[1], high[1])]
    grounds, levels = [ground for ground, _ in rim], [level for _, level in rim]
    plain = [old.set.usual["default"].lower()] + ([] if old.set.interior else [old.set.usual["floor"].lower()])
    plain = [one for one in plain if one] or [max(sorted(set(grounds)), key=grounds.count)]  # not every set says what is usual in it
    usual, base = max(plain, key=grounds.count), max(sorted(set(levels)), key=levels.count)
    run_out(new, low, high, usual, random.Random(zlib.crc32(f"{name}{new.size}{at}".encode())))
    known = [(spot, new.corner[spot][1]) for spot in new.corner if not (low[0] < spot[0] < high[0] and low[1] < spot[1] < high[1])]
    rest = [spot for spot in fresh if spot not in new.corner]
    for x, y in rest:  # hills run out: each step away from the old ground goes one level towards the usual height there
        far, level = min((max(abs(x - a), abs(y - b)), level) for (a, b), level in known)
        new.corner[x, y] = usual, max(base, level - far) if level > base else min(base, level + far)
    even(new, set(rest))
    new.was = dict(new.corner), dict(new.edge)
    for x, y in sorted(kept):
        for side, (dx, dy) in enumerate(SIDES):
            what, to = new.edge.get(edge(x, y, side)), (x + dx, y + dy)
            if what and new.inside(*to) and to not in kept:
                ends = lead_on(new, to, (side + 2) % 4, what, kept)
                told.append(f"{old.set.called.get(what, what)} goes on from tile {(x, y)} to the {SIDE_NAMES[side]}" + ("" if ends is None else f" and ends at {ends}"))
    mended(new, set(fresh), kept)
    for reach in (1, 2, 3):
        if not solved(new, set(fresh), kept, reach):
            break
    return new, told


def run_out(land, low, high, usual, deal):
    """Woods, water and rock don't end in a straight line at the old border: they go on for a few steps, more here and less there"""
    wild = lambda spot: land.corner[spot][0] if land.corner[spot][0] != usual and WILD.search(land.corner[spot][0]) else None
    deep = {}
    for side, (dx, dy) in enumerate(SIDES):
        border = [(x, high[1] if dy > 0 else low[1]) for x in range(low[0], high[0] + 1)] if dy else [(high[0] if dx > 0 else low[0], y) for y in range(low[1], high[1] + 1)]
        for ground, some in itertools.groupby(border, wild):
            some = list(some)
            if not ground or len(some) < 2 or land.set.interior:
                continue
            step = deal.choice((1, 2))
            for n, spot in enumerate(some):
                ends = [m for m, end in ((n, some[0]), (len(some) - 1 - n, some[-1])) if end not in (border[0], border[-1])]  # round towards its ends
                deep[spot, side] = min([step, *(m + deal.choice((0, 1)) for m in ends)])
                step = min(max(step + deal.choice((-1, 0, 0, 1)), 1), 3)
    for ((x, y), side), many in deep.items():
        dx, dy = SIDES[side]
        for n in range(1, many + 1):
            if 0 <= (a := x + n * dx) <= land.width and 0 <= (b := y + n * dy) <= land.height:
                land.corner.setdefault((a, b), land.corner[x, y])
    for x, y in ((a, b) for a in (low[0], high[0]) for b in (low[1], high[1])):  # and around the corners of the old ground
        both = [(many, SIDES[side]) for (spot, side), many in deep.items() if spot == (x, y)]
        if len(both) == 2:
            for a, b in itertools.product(range(1, both[0][0] + 1), range(1, both[1][0] + 1)):
                spot = x + a * both[0][1][0] + b * both[1][1][0], y + a * both[0][1][1] + b * both[1][1][1]
                if a + b <= max(both[0][0], both[1][0]) + 1 and 0 <= spot[0] <= land.width and 0 <= spot[1] <= land.height:
                    land.corner.setdefault(spot, land.corner[x, y])


def even(land, free):
    """Neighboring corners differ by one level at most: the free ones give way"""
    again = True
    while again:
        again = False
        for x, y in free:
            around = [land.corner[spot][1] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (spot := (x + dx, y + dy)) in land.corner]
            name, level = land.corner[x, y]
            wanted = min(max(level, max(around) - 1), min(around) + 1)
            if wanted != level and max(around) - min(around) < 4:
                land.corner[x, y], again = (name, max(around) - 1 if level < max(around) - 1 else min(around) + 1), True
                break


def lead_on(land, tile, came, what, kept):
    """A road, stream or wall that ran out over the old border leads straight on to the new one, or as far as it can -> the tile where it ends, None at the border"""
    way, (dx, dy) = [], SIDES[(came + 2) % 4]
    x, y = tile
    while land.inside(x, y) and (x, y) not in kept:
        way.append((x, y))
        x, y = x + dx, y + dy
    for many in range(len(way), 0, -1):
        before = dict(land.edge)
        for one in way[:many]:
            land.edge[edge(*one, came)] = what
        if many == len(way):  # out over the new border
            land.edge[edge(*way[-1], (came + 2) % 4)] = what
        if all(land.fits(*one) for one in way[:many]):
            return None if many == len(way) else way[many - 1]
        land.edge = before
    return tile  # no tile for it: mended() looks for another ground there


def mended(land, free, kept):
    """Where the tileset has no tile for the new ground beside the old, it takes on more of the old: the ground or height of a corner close by"""
    wrong = lambda tiles: [tile for tile in tiles if tile not in kept and land.inside(*tile) and not land.fits(*tile)]
    around = lambda spot: [(spot[0] - dx, spot[1] - dy) for dx, dy in AROUND]
    left = wrong(land.tiles())
    for _ in range(60):
        if not left:
            return
        tile = left[0]
        own = [spot for dx, dy in AROUND if (spot := (tile[0] + dx, tile[1] + dy)) in free]
        grounds = sorted({land.corner[spot] for dx in range(-1, 3) for dy in range(-1, 3) if (spot := (tile[0] + dx, tile[1] + dy)) in land.corner})
        touched, now, best = {t for spot in own for t in around(spot)}, {spot: land.corner[spot] for spot in own}, None
        for some in itertools.product(*([land.corner[spot], *(g for g in grounds if g != land.corner[spot])] for spot in own)):
            land.corner.update(zip(own, some))
            if not land.fits(*tile):
                continue
            count = len(wrong(touched)), sum(a != b for a, b in zip(some, now.values()))
            if best is None or count < best[0]:
                best = count, some
            if count == (0, 1):
                break
        land.corner.update(now if best is None else dict(zip(own, best[1])))
        if best is None:  # a road that finds no way on: its last piece goes, if it isn't the old area's own
            for side, (dx, dy) in enumerate(SIDES):
                if land.edge.get(edge(*tile, side)) and (tile[0] + dx, tile[1] + dy) not in kept:
                    del land.edge[edge(*tile, side)]
        after = wrong(land.tiles())
        if after == left:
            left = after[1:] + after[:1]
            if len(left) == 1 or _ > 40:
                break
        else:
            left = after


def solved(land, free, kept, reach, tries=60000):
    """What mended() leaves: all corners so near to such a tile are tried together, until each tile there has a look -> the tiles that still have none"""
    wrong = {tile for tile in land.tiles() if tile not in kept and not land.fits(*tile)}
    while wrong:
        group, more = set(), [min(wrong)]
        while more:  # those that lie close together are one question
            group.add(tile := more.pop())
            more += [other for other in wrong - group if max(abs(other[0] - tile[0]), abs(other[1] - tile[1])) <= 2 * reach]
        wrong -= group
        near = sorted({spot for x, y in group for dx in range(1 - reach, reach + 1) for dy in range(1 - reach, reach + 1) if (spot := (x + dx, y + dy)) in free})
        about = {land.corner[x + dx, y + dy] for x, y in group for dx in range(-reach, reach + 2) for dy in range(-reach, reach + 2) if (x + dx, y + dy) in land.corner}
        levels, was = [level for _, level in about], {spot: land.corner[spot] for spot in near}
        grounds = [(name, level) for name in sorted({name for name, _ in about}) for level in range(min(levels), max(levels) + 1)]
        order, spots = {spot: n for n, spot in enumerate(near)}, []
        for n, (x, y) in enumerate(near):  # the tiles that are complete once this corner is set
            spots.append([tile for dx, dy in AROUND if land.inside(*(tile := (x - dx, y - dy))) and tile not in kept
                          and all(order.get((tile[0] + a, tile[1] + b), -1) <= n for a, b in AROUND)])
        choices = [sorted(grounds, key=lambda ground, now=was[spot]: (ground != now, abs(ground[1] - now[1]) + (ground[0] != now[0]))) for spot in near]
        at, left, deep = [0] * len(near), tries, 0
        while 0 <= deep < len(near) and left:
            if at[deep] == len(grounds):
                at[deep], deep = 0, deep - 1
                continue
            land.corner[near[deep]], at[deep], left = choices[deep][at[deep]], at[deep] + 1, left - 1
            if all(land.fits(*tile) for tile in spots[deep]):
                deep += 1
        if deep < len(near):
            land.corner.update(was)
    return [tile for tile in land.tiles() if tile not in kept and not land.fits(*tile)]


# ---- its files -----------------------------------------------------------------------------------------------------
LIT = ("Tile_MainLight1", "Tile_MainLight2", "Tile_SrcLight1", "Tile_SrcLight2")


def tiles(are, old, new, at, name=""):
    """The list of tiles of the new size: the old ones as they are, the new ones dealt as the toolset does it, lit like others with the same ground"""
    deal, out, like = random.Random(zlib.crc32(f"{name}{new.size}".encode())), [], {}
    fresh = {spot: deal.choice(fits) for spot in new.tiles() if spot not in new.old and (fits := new.set.shapes.get(shape(new.corners_of(*spot), new.edges_of(*spot))))}
    laid = {(x, y): (number, turns, round(up / new.set.step)) for x, y, number, turns, up in new.as_tiles(fresh)}
    was = lambda x, y: are["Tile_List"][(y - at[1]) * old.width + x - at[0]]
    grounds = lambda spot: frozenset(ground for ground, _ in new.corners_of(*spot))
    for spot in sorted(set(new.looks) - set(new.fixed)):
        like.setdefault(grounds(spot), []).append(was(*spot))
    for spot in new.tiles():
        if spot in new.old:
            out.append(was(*spot))
            continue
        number, turns, level = laid[spot]
        lights = deal.choice(like.get(grounds(spot), [{}]))
        out.append(gff.Struct(1, Tile_ID=gff.Int(number), Tile_Orientation=gff.Int(turns), Tile_Height=gff.Int(level), **{key: gff.Byte(int(lights.get(key, 0))) for key in LIT},
                              **{f"Tile_AnimLoop{n}": gff.Byte(1) for n in (1, 2, 3)}))
    return gff.List(out)


def spot_keys(thing):
    return next((keys for keys in SPOTS if keys[0] in thing and keys[1] in thing), None)


def moved(git, east, north, wide, deep):
    """Moves all objects of an area by so many meters -> [(name of their list, their place in it, tag, x, y)] of those that lie outside then. Outlines are counted from
    their object and go along by themselves"""
    out = []
    for name, rows in git.items():
        for number, thing in enumerate(rows if isinstance(rows, list) else ()):
            if not (keys := spot_keys(thing)):
                continue
            x, y = (float(thing[key]) + more for key, more in zip(keys, (east, north)))
            thing[keys[0]], thing[keys[1]] = gff.Float(x), gff.Float(y)
            for point in thing.get("SpawnPointList", ()):
                point["X"], point["Y"] = gff.Float(float(point["X"]) + east), gff.Float(float(point["Y"]) + north)
            outline = [(x + float(point.get("PointX", point.get("X", 0))), y + float(point.get("PointY", point.get("Y", 0)))) for point in thing.get("Geometry", ())]
            if any(not (-.01 <= a <= wide * TILE + .01 and -.01 <= b <= deep * TILE + .01) for a, b in [(x, y), *outline]):
                out.append((name, number, str(thing.get("Tag", "")), round(x - east, 1), round(y - north, 1)))
    return out


def written(root, kind):
    out = io.BytesIO()
    gfftree.write(out, root, kind)
    return out.getvalue()


def grown(files, area, old, words):
    """-> ({file: what is in it then}, the new Land, the tile where the old southwest one lies then, [what to say])"""
    width, height, at = understood(words, *old.size)
    if (width, height, *at) == (*old.size, 0, 0):
        raise ValueError(f"{area} is {width} x {height} tiles already")
    new, on = ground(old, width, height, at, area)
    if cut := [building["name"] for building in buildings(files[f"{area}.are"], old.set) if 0 < sum((x + at[0], y + at[1]) in new.old for x, y in building["covers"]) < len(building["covers"])]:
        raise ValueError(f"The new border would cut through {', '.join(cut)}. Remove it first, or say another size")
    if missing := [(spot, why) for spot, why in new.missing() if spot not in new.old]:
        raise ValueError("The tileset can't show the new ground: " + "; ".join(f"tile {spot}: {why}" for spot, why in missing[:5]) + ". Say another size, or level the ground at that border first")
    (are, kind), (git, kind2) = load_gff(files[f"{area}.are"]), load_gff(files[f"{area}.git"])
    are["Tile_List"], are["Width"], are["Height"] = tiles(are, old, new, at, area), gff.Int(width), gff.Int(height)
    lost = moved(git, at[0] * TILE, at[1] * TILE, width, height)
    if lost and not DROP.search(words):
        raise ValueError(f"Outside of the new border would lie: {'; '.join(f'{LISTS.get(name, name)} {tag} at {x:g}, {y:g}' for name, _, tag, x, y in lost[:12])}"
                         + f" and {len(lost) - 12} more" * (len(lost) > 12) + ". Move them first, or ask the user whether they may go, and then say so: \"8 x 8, drop what lies outside\"")
    made = {}
    if f"{area}.gic" in files:  # the comments, in the same order as the objects
        gic, kind3 = load_gff(files[f"{area}.gic"])
        for name, number, *_ in reversed(lost):
            if number < len(gic.get(name, ())):
                del gic[name][number]
        made[f"{area}.gic"] = written(gic, kind3) if lost else files[f"{area}.gic"]
    for name, number, *_ in reversed(lost):
        del git[name][number]
    many = {LISTS[name]: len(rows) for name, rows in git.items() if name in LISTS and len(rows)}
    x, y = (part * TILE for part in at)
    way = " and ".join(f"{abs(meters):g} m to the {side[meters < 0]}" for meters, side in ((x, ("east", "west")), (y, ("north", "south"))) if meters)
    said = [f"{width} x {height} tiles, before {old.width} x {old.height}. The old ground {f'lies {way} of where it was, and all that stands on it with it' if way else 'stays where it was'}: "
            + (", ".join(f"{n} {kind}{'s' * (n != 1)}" for kind, n in many.items()) or "nothing stands there yet")]
    if on:
        said.append("; ".join(on))
    if lost:
        said.append(f"Gone, for they lay outside: {', '.join(tag or LISTS.get(name, name) for name, _, tag, *_ in lost)}")
    if way and (fixed := fixed_spots(files)):
        said.append(f"Scripts with fixed positions, which don't move along. If one means this area, add {x:g} to x and {y:g} to y: " + "; ".join(fixed[:6]) + f"; and {len(fixed) - 6} more" * (len(fixed) > 6))
    return {**made, f"{area}.are": written(are, kind), f"{area}.git": written(git, kind2)}, new, at, said


TURN = re.compile(r"\b(?:turn(?:ed)?|rotated?|quarters?|clockwise|counterclockwise|upside down|degrees)\b")


def quarters(words):
    """How many quarters of a turn to the left, as one sees it from above, or None: then it is about the size. "turned to the left", "turned 180 degrees", "a quarter clockwise" """
    text = " ".join(str(words).lower().replace("anti", "counter").replace("counter-", "counter").split())
    if not TURN.search(text):
        return None
    many = re.search(r"(-?\d+)", text)
    if many and int(many[1]) % 90:
        raise ValueError(f"An area is made of square tiles, so it turns by 90, 180 or 270 degrees, and not by {many[1]}")
    right = bool(re.search(r"\bright\b|(?<!counter)clockwise", text))
    if not (many or right or re.search(r"left|counterclockwise|around|half|upside", text)):
        raise ValueError('Which way? Say "turned to the left", "turned to the right" or "turned around"')
    some = int(many[1]) // 90 if many else 2 if re.search(r"\baround\b|half|upside", text) else 1
    return (-some if right else some) % 4


def carries(words, size):
    """Whether a spot of the old ground lies somewhere else then, and not only its border"""
    return quarters(words) is not None or understood(words, *size)[2] != (0, 0)


def turned(files, area, old, times):
    """The whole area turned so many quarters to the left, as if it lay on a plate -> ({file: what is in it then}, the new Land, the place of a spot (x, y, degrees) then, [what to say])"""
    if not times:
        raise ValueError(f"{area} would look as it does now")
    (are, kind), (git, kind2) = load_gff(files[f"{area}.are"]), load_gff(files[f"{area}.git"])

    def spot(x, y, wide=old.width * TILE, deep=old.height * TILE):
        for _ in range(times):
            x, y, wide, deep = deep - y, x, deep, wide
        return x, y

    def way(x, y):
        for _ in range(times):
            x, y = -y, x
        return x, y
    wide, deep = old.size if times == 2 else (old.height, old.width)
    rows = [None] * (wide * deep)
    for n, tile in enumerate(are["Tile_List"]):
        x, y = (int(side) for side in spot(n % old.width, n // old.width, old.width - 1, old.height - 1))
        rows[y * wide + x] = gff.Struct(tile.struct_id, **{**tile, "Tile_Orientation": gff.Int((int(tile["Tile_Orientation"]) + times) % 4)})
    are["Tile_List"], are["Width"], are["Height"] = gff.List(rows), gff.Int(wide), gff.Int(deep)
    for things in git.values():
        for thing in things if isinstance(things, list) else ():
            if not (keys := spot_keys(thing)):
                continue
            thing |= dict(zip(keys, map(gff.Float, spot(*(float(thing[key]) for key in keys)))))
            if "Bearing" in thing:
                thing["Bearing"] = gff.Float(math.remainder(float(thing["Bearing"]) + times * math.pi / 2, math.tau))
            outline = thing.get("Geometry", ())
            if "XOrientation" in thing and not outline:  # an outline is turned itself
                thing |= dict(zip(("XOrientation", "YOrientation"), map(gff.Float, way(float(thing["XOrientation"]), float(thing.get("YOrientation", 0))))))
            for point in outline:
                sides = ("PointX", "PointY") if "PointX" in point else ("X", "Y")
                point |= dict(zip(sides, map(gff.Float, way(*(float(point.get(side, 0)) for side in sides)))))
            for point in thing.get("SpawnPointList", ()):
                point |= dict(zip("XY", map(gff.Float, spot(float(point["X"]), float(point["Y"])))))
                point["Orientation"] = gff.Float(math.remainder(float(point.get("Orientation", 0)) + times * math.pi / 2, math.tau))
    made = {f"{area}.are": written(are, kind), f"{area}.git": written(git, kind2), **({f"{area}.gic": files[f"{area}.gic"]} if f"{area}.gic" in files else {})}
    many = sum(len(rows) for name, rows in git.items() if name in LISTS)
    said = [f"{wide} x {deep} tiles, turned {('', 'a quarter to the left', 'around', 'a quarter to the right')[times]}, and {many} thing{'s' * (many != 1)} with it. What was in the north is in the {('', 'west', 'south', 'east')[times]} now"]
    if fixed := fixed_spots(files):
        said.append("Scripts with fixed positions, which don't turn along. Look whether one means this area: " + "; ".join(fixed[:6]) + f"; and {len(fixed) - 6} more" * (len(fixed) > 6))
    return made, Land(made[f"{area}.are"], old.set), lambda x, y, facing: (*spot(x, y), (facing + 90 * times) % 360), said


def fixed_spots(files):
    """Lines of the module's scripts that name a place by its meters: ["SCRIPT line 12: ..."]"""
    out = []
    for name, data in sorted(files.items()):
        if name.endswith(".nss"):
            for number, line in enumerate(data.decode("cp1252", "replace").splitlines(), 1):
                if METERS.search(line.split("//")[0]):
                    out.append(f"{name[:-4]} line {number}: {line.strip()[:90]}")
    return out


def compared(wanted, saved, area):
    """What of an area isn't in the saved module as it was meant: [what to say]"""
    out = []
    for ending in ("are", "git"):
        meant, there = load_gff(wanted[f"{area}.{ending}"])[0], load_gff(saved[f"{area}.{ending}"])[0]
        for name, value in meant.items():
            if name in ("Version", "ID", "Creator_ID"):
                continue
            its = there.get(name)
            if name in LISTS or name == "Tile_List":
                what = LISTS.get(name, "tile")
                if len(value) != len(its or ()):
                    out.append(f"{len(its or ())} {what}s, not {len(value)}")
                    continue
                for number, (one, other) in enumerate(zip(value, its)):
                    if other_ones := [key for key, part in one.items() if not same(part, other.get(key))]:
                        spot = tuple(round(float(one[key]), 1) for key in spot_keys(one) or ()) or number
                        out.append(f"{what} {one.get('Tag', '')} at {spot}: " + ", ".join(f"{key} is {str(other.get(key))[:40]!r}, not {str(one[key])[:40]!r}" for key in other_ones[:4]))
            elif not same(value, its):
                out.append(f"{name} is {str(its)[:60]!r}, not {str(value)[:60]!r}")
    return out


def same(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and all(same(value, b.get(key)) for key, value in a.items())
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(map(same, a, b))
    if isinstance(a, float):
        return b is not None and abs(a - float(b)) < 0.011
    return a == b or b is not None and str(a).lower() == str(b).lower()
