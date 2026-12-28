"""The same area in another tileset: the summer village of Rural in the snow of Rural Winter, or a cellar of City Interior in its newer version. A tile is known by its four corners and by what
crosses its edges, so each is looked up by that in the other tileset. What only has another name there is the same: Grass is Snow. A building stays if the other tileset has one of that name that
fits its place. Where nothing fits, the ground beside it gives way, and what went or changed is said.

    laid(files, area, old, tileset, wanted, haks)  -> ({file: what is in it then}, the new Land, [what to say]). old: the Land as it is, wanted: {ground: what it becomes}. A ValueError says why it can't be

Engine. Whoever wants it: set_properties("Old Mill", {"Tileset": "Rural Winter"}), or a step "tileset" of shape_terrain."""
import copy
import math
import random
import re
import zlib

import growing
import terrain
import walk
from land import AROUND, TILE, Land, edge, shape, turned
from module_check import load_gff
from nwn import gff

SAME = (  # what lies at the same place in different tilesets, under names of their own
    ("grass", "snow", "sand", "dirt", "desert", "grass2"), ("water", "ice"), ("trees", "forest"), ("floor", "stone", "livingroom", "barrow", "cobble"), ("wall", "black", "rock", "cliff"), ("pit", "chasm", "chasym", "lava", "water"),
    ("road", "street"), ("stream", "river", "trench"), ("wall1", "wall", "stonewall", "fence"), ("wall2", "wall", "smallwall", "fence"), ("doorway", "door"), ("dock", "bridge"))
AS = re.compile(r"\s*(?P<one>.+?)\s+(?:as|becomes?|into|to)\s+(?P<other>.+?)\s*")
FAR = 5.0  # meters: a doorway of the same building may lie a little beside the old one, and in no other tile
INSIDE = 1  # the first of the area's flags


def pairs(old, new, wanted, called, what):
    """{name in the old tileset: name in the new one, "" if it has nothing like that}. wanted: what the user said of it, {name: name}"""
    there, out = {one.lower() for one in new if one}, {}
    for name in {one.lower() for one in old if one}:
        named = {name, str(called.get(name, name)).lower()}
        if said := next((wanted[one] for one in named if one in wanted), None):
            if said not in there:
                raise ValueError(f"The other tileset has no {what} {said!r}. It has: {', '.join(sorted(there)) or 'none'}")
            out[name] = said
        else:
            out[name] = name if name in there else next((one for row in SAME if name in row for one in row if one in there), "")
    return out


def understood(words):
    """"Rural Winter, water as snow" -> ("Rural Winter", {"water": "snow"})"""
    title, *rest = (part.strip() for part in str(words).split(","))
    out = {}
    for part in rest:
        if not (hit := AS.fullmatch(part)):
            title += f", {part}"  # some names have a comma: Castle Exterior, Rural
            continue
        out[hit["one"].lower()] = hit["other"].lower()
    return title, out


def alike(old, new):
    """How much of what the old one can show the new one can, too: 0 to 1"""
    grounds, crossing = pairs(old.terrains, new.terrains, {}, {}, "ground"), pairs(old.crossers, new.crossers, {}, {}, "way")
    there = [(tuple((grounds.get(name, ""), high) for name, high in corners), tuple(crossing.get(what, "?") if what else "" for what in edges)) for corners, edges in old.shapes]
    return sum(one in new.shapes for one in there) / max(1, len(there))


def names_of(tileset):
    """{number of a feature or group: all that it is called}"""
    bare = lambda name: re.sub(r"\W+", "", str(name).lower())
    out = {n: {bare(one["name"])} for n, one in enumerate(tileset.groups)}
    for entry in tileset.entries:
        out[entry["group"]].add(bare(entry["path"][-1]))
    return {n: some - {""} for n, some in out.items()}


def stands(land, group, x, y, turns):
    """Whether a building fits there exactly as the ground is"""
    for spot, number in land.covers(group, x, y, turns).items():
        if not land.inside(*spot) or spot in land.fixed or shape(turned(land.set.tiles[number], turns), turned(land.set.edges[number], turns)) != shape(land.corners_of(*spot), land.edges_of(*spot)):
            return False
    return True


def housed(land, old, are_data):
    """Puts the buildings of the old ground there again -> (how many stay, [names of those that have no like in the new tileset])"""
    was, now, waiting, gone = names_of(old.set), names_of(land.set), [], []
    for one in (there := terrain.buildings(are_data, old.set)):
        size = old.set.groups[one["group"]]["rows"], old.set.groups[one["group"]]["columns"]
        like = [n for n, names in now.items() if names & was[one["group"]] and (land.set.groups[n]["rows"], land.set.groups[n]["columns"]) == size]
        place = (*one["tile"], one["turns"])
        if (fits := next((n for n in like if stands(land, n, *place)), None)) is None:
            waiting.append((like, place, one["name"]))
        else:
            land.put(fits, *place)
    for like, place, name in waiting:  # the ground around may follow a little, once all others stand
        if (fits := next((n for n in like if land.group_problem(n, *place) is None), None)) is not None:
            land.put(fits, *place)
        else:
            gone.append(old.set.called.get(name, name))
    return len(there) - len(gone), gone


def raised(git, before, after):
    """Things go up and down with the ground they stand on: a step is 5 m in one tileset and 2 m in another. before, after: how high it is at x, y"""
    for name, things in git.items():
        for thing in things if isinstance(things, list) and name != "Door List" else ():
            if not (keys := growing.spot_keys(thing)) or (up := keys[0].replace("X", "Z")) not in thing:
                continue
            spot = [float(thing[key]) for key in keys]
            if abs(more := after(*spot) - before(*spot)) > 0.01:
                thing[up] = gff.Float(float(thing[up]) + more)


def high(land, data, haks):
    """-> how high the ground is at x, y: by the walk map, or from the corners of the tile where it has a hole"""
    ground, size = walk.Walk(data, land.set, haks), [side * TILE for side in land.size]

    def at(x, y):
        up = ground.up(x, y)
        return land.high_at(*(min(max(one, 0), most) for one, most in zip((x, y), size))) * land.set.step if up is None else up
    return at


def doors_moved(git, before, after):
    """Doors go to the doorway that the same place has now -> [names or tags of those without one]"""
    lost = []
    for door in git.get("Door List", ()):
        at = float(door["X"]), float(door["Y"])
        if not (slot := min((one for one in before if math.dist(at, (one["x"], one["y"])) < 1.5), key=lambda one: math.dist(at, (one["x"], one["y"])), default=None)):
            continue  # it stood free before, too
        near = [one for one in after if one["tile"] == slot["tile"] and math.dist(at, (one["x"], one["y"])) < FAR]
        if not near:
            lost.append(str(door.get("Tag") or "a door"))
            continue
        new = min(near, key=lambda one: (abs(math.remainder(one["facing"] - slot["facing"], 360)) > 45, math.dist(at, (one["x"], one["y"]))))
        door["X"], door["Y"], door["Z"] = (gff.Float(float(door[key.upper()]) + new[key] - slot[key]) for key in "xyz")
        door["Bearing"] = gff.Float(math.remainder(float(door.get("Bearing", 0)) + math.radians(new["facing"] - slot["facing"]), math.tau))
        if new["type"] != slot["type"]:  # this doorway takes a leaf of its own, or any
            door["Appearance"] = gff.Dword(new["type"])
    return lost


def laid(files, area, old, tileset, wanted=None, haks=()):
    data = files[f"{area}.are"]
    (are, kind), (git, kind2) = load_gff(data), load_gff(files[f"{area}.git"])
    if tileset.file.lower().removesuffix(".set") == str(are.get("Tileset", "")).lower():
        raise ValueError(f"{area} has this tileset already")
    wanted, called, told = dict(wanted or {}), old.set.called, []
    grounds = pairs(old.set.terrains, tileset.terrains, wanted, called, "ground")
    crossing = pairs(old.set.crossers, tileset.crossers, {one: other for one, other in wanted.items() if other in {name.lower() for name in tileset.crossers}}, called, "way")
    usual = {key: name.lower() for key, name in tileset.usual.items()}
    say = lambda name, of: str(of.called.get(name, name[:1].upper() + name[1:]))
    there = {name for name, _ in old.corner.values()}
    lacking = {name for name in there if not grounds.get(name)}
    for name in sorted(there):
        if name in lacking:  # the usual ground for it: rock stays rock, and any floor becomes the floor
            grounds[name] = usual["default"] if name == old.set.usual["default"].lower() or not usual["floor"] else usual["floor"]
            told.append(f"LOOK, {tileset.title} has no {say(name, old.set)}: it is {say(grounds[name], tileset)} now. Another one: \"{tileset.title}, {say(name, old.set)} as ...\"")
    new = copy.copy(old)
    new.set, new.fixed, new.looks = tileset, {}, {}
    level = tileset.heights or not any(high for _, high in old.corner.values())
    if not level:
        told.append(f"LOOK, {tileset.title} is flat, so its hills are gone")
    new.corner = {spot: (grounds[name], high if tileset.heights else 0) for spot, (name, high) in old.corner.items()}
    new.edge = {where: crossing[what] for where, what in old.edge.items() if crossing.get(what)}
    if lost := sorted({say(what, old.set) for what in old.edge.values() if not crossing.get(what)}):
        told.append(f"LOOK, {tileset.title} has nothing like {', '.join(lost)}: gone")
    stay, gone = housed(new, old, data)
    if gone:
        told.append(f"LOOK, no such building in {tileset.title}, or it needs another ground: {', '.join(f'{name} ({gone.count(name)} times)' if gone.count(name) > 1 else name for name in dict.fromkeys(gone))}. There is plain ground now")
    new.was = dict(new.corner), dict(new.edge)
    kept, before = set(new.fixed), dict(new.corner)
    free = {spot for spot in new.corner if not any((spot[0] - dx, spot[1] - dy) in kept for dx, dy in AROUND)}
    growing.mended(new, free, kept)
    for reach in (1, 2, 3):
        if not growing.solved(new, free, kept, reach):
            break
    if missing := new.missing():
        raise ValueError(f"{tileset.title} can't show this ground: " + "; ".join(f"tile {spot}: {why}" for spot, why in missing[:5]) + f" and {len(missing) - 5} more" * (len(missing) > 5)
                         + ". Take away what stands or leads there, or say what a ground shall become, such as \"water as grass\"")
    if gave := sum(new.corner[spot] != before[spot] for spot in before):
        told.append(f"{gave} corner{'s' * (gave != 1)} of the ground gave way, for {tileset.title} has no tile for them as they were")
    are["Tile_List"], are["Tileset"] = tiles(are, old, new, area), gff.ResRef(tileset.file.lower().removesuffix(".set"))
    if old.set.interior != tileset.interior and "Flags" in are:
        are["Flags"] = gff.Dword(int(are["Flags"]) & ~INSIDE | INSIDE * tileset.interior)
    made = {f"{area}.are": growing.written(are, kind)}
    if alone := doors_moved(git, terrain.door_slots(data, old.set), terrain.door_slots(made[f"{area}.are"], tileset)):
        told.append(f"LOOK, doors without a doorway now, take them away or give them another place: {', '.join(alone)}")
    raised(git, high(old, data, haks), high(land := Land(made[f"{area}.are"], tileset), made[f"{area}.are"], haks))
    made[f"{area}.git"] = growing.written(git, kind2)
    if f"{area}.gic" in files:
        made[f"{area}.gic"] = files[f"{area}.gic"]
    same = sorted({f"{say(name, old.set)} is {say(grounds[name], tileset)}" for name in there - lacking if grounds[name] != name and say(name, old.set) != say(grounds[name], tileset)})
    said = [f"the tileset {tileset.title} instead of {old.set.title}, with all that stands there" + (f". {', '.join(same)}" if same else "") + (f". {stay} of {stay + len(gone)} buildings stayed" if stay or gone else "")]
    return made, land, [*said, *told]


def tiles(are, old, new, area):
    """The tiles as they are called in the new tileset, with the lights of the old ones. Of several that fit it takes the one that looks like the old: tilesets that belong together count their models alike"""
    part = lambda model: model.partition("_")[2]
    deal, alike, out = random.Random(zlib.crc32(f"{area}{new.set.file}".encode())), {}, []
    for number, model in new.set.models.items():
        alike.setdefault(part(model), number)
    for n, tile in enumerate(are["Tile_List"]):
        spot = n % new.width, n // new.width
        corners = new.corners_of(*spot)
        if spot in new.fixed:
            number, turns = new.looks[spot]
        else:
            fits, floor = new.set.shapes[shape(corners, new.edges_of(*spot))], min(high for _, high in corners)
            fits = [one for one in fits if min(high for _, high in new.set.tiles[one[0]]) <= floor] or fits  # some are lifted by themselves, and none can be put lower than the lowest ground
            had, turn = old.looks.get(spot, (None, 0))
            like = alike.get(part(old.set.models.get(had, "")) or None)
            number, turns = next((one for one in ((like, turn), (had, turn)) if one in fits), None) or next((one for one in fits if one[0] == like), None) or deal.choice(fits)
        low = min(high for _, high in corners) - min(high for _, high in new.set.tiles[number])
        out.append(gff.Struct(tile.struct_id, **{**tile, "Tile_ID": gff.Int(number), "Tile_Orientation": gff.Int(turns), "Tile_Height": gff.Int(max(0, low))}))
    return gff.List(out)
