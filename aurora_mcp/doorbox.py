"""From parts to a door that opens: its model with the movements that the game asks of a door, what is in the way while it is closed and while it is open, its row in genericdoors.2da and its blueprint. What
of it moves, and how, is said by Wings; what a door looks like is the matter of a library. Engine."""
import functools
import math
from typing import NamedTuple

import hakbox
import modelbox
import modeltext
import moves
import moving
import stage
from moves import Bone
from nwn import gff
from terrain import found_file

WIDE, HIGH = 2.04, 2.97  # meters: as large as the game's own leaves for doorways that take any door. It stands in the middle, closed along x, and looks to the front (-y)
OPENS, CLOSES = 1.0, 0.7  # how long it opens, and how much of that it needs to close, as the game's own do
THICK = 0.3  # meters: how deep a closed door is in the way
AJAR = 0.7  # meters beside the end of an open leaf: there somebody stands who closes it
SOUNDS = {"wood": "medium_wood", "metal": "medium_metal", "stone": "medium_stone", "portcullis": "medium_metal_portcullis", "cloth": "cloth_object_large", "magic": "Force_Field_Door",
          "large wood": "large_wood", "large metal": "large_metal", "large stone": "large_stone_gears", "sliding wood": "very_large_wood_sliding", "sliding metal": "medium_metal_sliding", "sliding stone": "large_stone_gears"}  # labels of placeableobjsnds.2da
STAYS = "closed", "opened1", "opened2"  # AnimationState of a door: 0, 1, 2
JOINTS = tuple(joint for n in (1, 2) for joint in ((f"opening{n}", 0, "closed", 0), (f"opening{n}", 1, f"opened{n}", 0), (f"closing{n}", 0, f"opened{n}", 0), (f"closing{n}", 1, "closed", 0))) + (("die", 0, "closed", 0), ("die", 1, "dead", 0))
SETS = (("closed", "opening1", "opened1", "closing1", "opening2", "opened2", "closing2", "die", "dead", "trans"),)


class Wing(NamedTuple):
    """What moves when the door opens: the objects of this name, and those of it with _ and more behind it"""
    name: str
    spot: tuple = (0.0, 0.0, 0.0)   # meters: where it turns, or where it slides from
    turn: tuple = (0.0, 0.0, 0.0)   # degrees around x, y and z when it is open. Around z it is the other way when somebody opens it from behind
    slide: tuple = (0.0, 0.0, 0.0)  # meters that it has moved then
    seen: float = 1.0               # how much of it is seen then: 0 for what fades away
    on: str = ""                    # another Wing that takes it along: a handle is on its leaf
    when: tuple = (0.0, 1.0)        # the part of the movement in which it moves
    returns: bool = False           # as a handle does: at the end of its part it is where it was


class Fit(NamedTuple):
    """What a doorway takes, in meters. side: how high it is at its sides, lower than high: it is an arch. x, y: where its middle is, seen from the spot of the door"""
    wide: float = WIDE
    high: float = HIGH
    side: float = HIGH
    x: float = 0.0
    y: float = 0.0


@functools.lru_cache(64)
def fits(kind, haks=()):
    """The Fit of a doorway of this type: any door for type 0, and otherwise as large as the door that its tileset has for it"""
    if kind:
        table = hakbox.read_table("doortypes", haks)[0]
        name = table.rows[kind][table.column("Model")] if kind < len(table.rows) else None
        try:
            return measured(modeltext.read(found_file(f"{name}.mdl".lower(), haks)[0]))
        except (ValueError, IndexError, KeyError, OSError):
            pass
    return Fit()


def measured(model):
    """The same for the model of a door"""
    ways = model.ways()
    spots = [ways[node](tuple(float(v) for v in p[:3])) for node in model.nodes if stage.is_seen(node) for p in node.tables["verts"]]
    left, right, high = min(p[0] for p in spots), max(p[0] for p in spots), max(p[2] for p in spots)
    front, back = min(p[1] for p in spots), max(p[1] for p in spots)
    if right - left < 0.5 or high < 0.8:
        raise ValueError("no leaf")
    middle, half = (left + right) / 2, (right - left) / 2
    side = min(max((p[2] for p in spots if way * (p[0] - middle) > 0.9 * half), default=high) for way in (-1, 1))
    flat = back - front < 0.8  # else a part of it stands far out, and its middle says nothing about the wall
    return Fit(round(2 * half, 2), round(high, 2), round(high if side > 0.88 * high else max(side, 0.45 * high), 2), round(middle, 2) if abs(middle) > 0.05 else 0.0, round((front + back) / 2, 2) if flat and abs(front + back) > 0.1 else 0.0)


def wing_of(name, wings):
    """The one that moves the object of this name, or None for what stands still, such as a frame"""
    return max((wing for wing in wings if name == wing.name or name.startswith(f"{wing.name}_")), key=lambda wing: len(wing.name), default=None)


def boned(code, wings):
    """-> [Bone]: the root, all of it, and one for each Wing"""
    root = Bone(code, None, (0.0, 0.0, 0.0), moving.NOTHING)
    whole = Bone(f"{code}_all", root, (0.0, 0.0, 0.0), moving.NOTHING)
    out, by_name = [root, whole], {"": (whole, (0.0, 0.0, 0.0))}
    for wing in wings:
        above, spot = by_name[wing.on]
        by_name[wing.name] = Bone(wing.name, above, tuple(a - b for a, b in zip(wing.spot, spot)), moving.NOTHING), wing.spot
        out.append(by_name[wing.name][0])
    return out


def opening(name, wings, bones, side=1, seconds=OPENS):
    """All that happens from closed to open. side: 1 if a leaf goes to the front, -1 to the back"""
    move, there = moves.Move(name, seconds), {bone.name: bone for bone in bones}
    for wing in wings:
        a, b = (seconds * part for part in wing.when)
        rows = lambda end: sorted({0.0: (0.0,) * 3, a: (0.0,) * 3, **({(a + b) / 2: end, b: (0.0,) * 3} if wing.returns else {b: end}), seconds: (0.0,) * 3 if wing.returns else end}.items())
        if any(wing.turn):
            x, y, z = wing.turn
            move.turns[wing.name] = [(t, moves.degrees(-v[0], v[1], v[2])) for t, v in moves.dense(rows((x, y, z * side)), seconds)]
        if any(wing.slide):
            move.places[wing.name] = [(t, tuple(p + q for p, q in zip(there[wing.name].here, v))) for t, v in moves.dense(rows(wing.slide), seconds, most=1e9)]
    return move


def states(wings, bones, high):
    """{the game's name: (Move, which opening it shows, which way: 1, -1, or the moment it stands at)}, as moving.states has it for a placeable"""
    out = {"closed": (moving.still("closed", bones), None, 0.0)}
    for n, side in ((1, 1), (2, -1)):
        move = opening(f"open{n}", wings, bones, side)
        close = moving.filled(f"closing{n}", move, bones, True, 0.25)
        for kept in (close.turns, close.places):
            for bone, keys in kept.items():
                kept[bone] = [(t * CLOSES, v) for t, v in keys]
        close.long = OPENS * CLOSES
        out |= {f"opening{n}": (moving.filled(f"opening{n}", move, bones, blend=0.25), f"open{n}", 1), f"opened{n}": (moving.still(f"opened{n}", bones, move, move.long), f"open{n}", float(move.long)),
                f"closing{n}": (close, "shut", 1)}
    die, dead = moving.still("die", bones, None, 0.0, 0.7, 0.0), moving.still("dead", bones, None, 0.0, moving.STILL, 0.0)
    for wing in wings:  # it falls over, and is gone under the ground, as the game's own. What fades away does that here, too
        if not wing.on and wing.seen == 1:
            here = tuple(a - b for a, b in zip(wing.spot, (0.0, 0.0, 0.0)))
            low, flat = (here[0], here[1], here[2] - high - 0.5), moves.degrees(80, 0, 0)
            die.turns[wing.name] = [(0.0, moving.NOTHING), (0.15, moves.degrees(12, 0, 0)), (0.4, moves.degrees(78, 0, 0)), (0.7, flat)]
            die.places[wing.name] = [(0.0, here), (0.4, here), (0.7, low)]
            dead.turns[wing.name], dead.places[wing.name] = [(0.0, flat)], [(0.0, low)]
    return out | {"die": (die, "gone", 1), "dead": (dead, "gone", float(die.long))}


def glow(code, size, films):
    """What shines blue in the doorway if the door leads to another area, as in each of the game's doors: a flat piece that is seen only in the movement "trans" -> (its node, the movements with it)"""
    wide, high = size.wide / 2, size.high
    node = "\n".join(["node trimesh SAM", f"  parent {code}", "  position 0 0 0", "  orientation 0 0 0 0", "  alpha 0", "  ambient 0.2 0.2 0.2", "  diffuse 0.8 0.8 0.8", "  specular 0 0 0", "  shininess 1", "  selfillumcolor 0.07 0 1",
                      "  render 1", "  shadow 0", "  transparencyhint 1", "  bitmap NULL", "  verts 4", *(f"  {x:g} 0 {z:g}" for x, z in ((size.x - wide, 0), (size.x + wide, 0), (size.x + wide, high), (size.x - wide, high))),
                      "  tverts 4", "  0 0 0", "  1 0 0", "  1 1 0", "  0 1 0", "  faces 4", "  0 1 2 1 0 1 2 1", "  0 2 3 1 0 2 3 1", "  2 1 0 2 2 1 0 1", "  3 2 0 2 3 2 0 1", "endnode"])
    how = lambda much: f"  node trimesh SAM\n    parent {code}\n    alphakey\n      0 {much:g}\n    endlist\n  endnode\n"
    films = [text.replace("\ndoneanim ", f"\n{how(0)}doneanim ") for text in films]
    return node, [*films, f"newanim trans {code}\n  length {moving.STILL:.4f}\n  transtime 0.25\n  animroot {code}\n  node dummy {code}\n    parent NULL\n  endnode\n{how(0.25)}doneanim trans {code}"]


# ---- what is in the way ----------------------------------------------------------------------------------------------------
def box(start, end, high, thick):
    """The corners of a piece of wall from one spot on the ground to another"""
    (a, b), (c, d) = start, end
    far = math.hypot(c - a, d - b) or 1.0
    x, y = (b - d) / far * thick / 2, (c - a) / far * thick / 2
    return [(a + x, b + y), (a - x, b - y), (c - x, d - y), (c + x, d + y)], high


def walls(code, name, boxes):
    """A trimesh of the walk map out of some boxes"""
    spots, faces = [], []
    for corners, high in boxes:
        n = len(spots)
        spots += [(*corner, z) for z in (0.0, high) for corner in corners]
        for k in range(4):
            a, b = n + k, n + (k + 1) % 4
            faces += [(a, b, b + 4, 1 << k), (b + 4, a + 4, a, 1 << k)]
    return "\n".join([f"node trimesh {code[-2:]}_DWK_wg_{name}", f"  parent {code}_DWK", "  position 0.0 0.0 0.0", "  orientation 1.0 0.0 0.0 0.0", "  bitmap NULL", f"  verts {len(spots)}", *("    {:.3f} {:.3f} {:.3f}".format(*spot) for spot in spots),
                      f"  faces {len(faces)}", *(f"    {a} {b} {c}  {group}  0 0 0  7" for a, b, c, group in faces), "endnode"])


def walk_map(code, size, wings):
    """The .dwk: what is in the way when it is closed, open to the front (1) and open to the back (2), and where somebody stands who uses it. As the game's own, without a node above them"""
    wide, high, mx, my = size.wide, size.high, size.x, size.y
    out = [walls(code, "closed", [box((mx - wide / 2 - 0.05, my), (mx + wide / 2 + 0.05, my), high, THICK)])]
    spots = {"closed_01": (mx + wide * 0.19, my - max(0.9, wide / 5)), "closed_02": (mx + wide * 0.19, my + max(0.9, wide / 5))}
    for n, side in ((1, 1), (2, -1)):
        boxes, ends = [], []
        for wing in wings:
            if wing.on or not wing.turn[2]:
                continue
            x, y, _ = wing.spot
            toward = 1 if x <= mx else -1  # where its leaf is when it is closed
            long = reach(wing, wings, wide, mx)
            way = math.radians(wing.turn[2] * side)
            end = x + toward * long * math.cos(way), y + toward * long * math.sin(way)
            boxes.append(box((x, y), end, high, 0.17))
            ends.append((end, toward))
        spots[f"open{n}_01"] = (ends[0][0][0] + ends[0][1] * AJAR, ends[0][0][1]) if len(ends) == 1 else (mx, ends[0][0][1]) if ends else (mx + wide * 0.12, my - side * 0.9)
        out.append(walls(code, f"open{n}", boxes or [box((mx - wide / 2 - 0.05, my), (mx - wide / 2 - 0.02, my), high, 0.2)]))  # what slides or fades away leaves only a post at the side
    return "\n".join([*(f"node dummy {code[-2:]}_DWK_dp_{name}\n  parent {code}_DWK\n  position {x:.4f} {y:.4f} 0.0\n  orientation 1.0 0.0 0.0 0.0\nendnode" for name, (x, y) in spots.items()), *out, ""]).encode("ascii")


def reach(wing, wings, wide, middle=0.0):
    """How long the leaf is that turns around this hinge: to the next hinge, or to the other side of the doorway"""
    other = [one.spot[0] for one in wings if one is not wing and not one.on and one.turn[2]]
    x = wing.spot[0] - middle
    return abs(wing.spot[0] - other[0]) / 2 if other else (wide / 2 - x if x <= 0 else x + wide / 2)


# ---- all of it ---------------------------------------------------------------------------------------------------------------
def built(code, title, parts, wings, size=Fit(), clear=False, sound="wood", haks=(), table=None, sounds=None, about="", comment="", was=None, values=None):
    """parts: [glb.Part] in meters as it stands closed, around the middle of the doorway, wings: [Wing]. size: a Fit. clear: one sees through it, as through bars. sound: one of SOUNDS, values: more fields of its blueprint, such as its strength
    -> ({file: bytes}, its row in genericdoors.2da, [glb.Part] that follow the bones, [Bone], {state: Move})"""
    code = modelbox.short(code)
    parts = [part.moved(lambda p: (p[0] + size.x, p[1] + size.y, p[2])) for part in parts] if size.x or size.y else parts
    wings = [wing._replace(spot=(wing.spot[0] + size.x, wing.spot[1] + size.y, wing.spot[2])) for wing in wings]
    bones, grouped, high = boned(code, wings), {}, size.high
    names, files = modelbox.pictures(modelbox.together([*parts]), code)
    by_material = {id(part.material): name for part, name in zip(modelbox.together([*parts]), names)}
    for part in parts:
        wing = wing_of(part.name, wings)
        bone = wing.name if wing else f"{code}_all"
        part.links = [{bone: 1.0}] * len(part.spots)
        grouped.setdefault(bone, []).append(part)
    made, fading = states(wings, bones, high), {}
    for wing in wings:
        if wing.seen < 1:
            a, b = (OPENS * part for part in wing.when)
            fading[wing.name] = thing = moving.Thing(wing.name, wing.name, wing.spot, moving.NOTHING, None)
            rows = sorted({0.0: (1.0,), a: (1.0,), b: (wing.seen,), OPENS: (wing.seen,)}.items())
            thing.fade = {"open1": rows, "open2": rows, "shut": [((OPENS - t) * CLOSES, v) for t, v in rows[::-1]], "gone": [(0.0, (1.0,)), (0.5, (0.0,)), (0.7, (0.0,))]}
    nodes, films = moving.written(code, bones, grouped, made, fading, lambda material: by_material[id(material)])
    shining, films = glow(code, size, films)
    nodes += [modelbox.dummy(f"{code}{what}", code, (0, 0, high * part)) for what, part in (("grnd", 0), ("head", 0.85), ("hhit", 0.73), ("impc", 0.55))]
    files[f"{code}.mdl"] = modelbox.model(code, [*nodes, shining], "Door", moves=films)
    moving.checked(files[f"{code}.mdl"].decode("ascii"), code, JOINTS, SETS)
    files[f"{code}.dwk"] = walk_map(code, size, wings)
    table, sounds = table or hakbox.read_table("genericdoors", haks)[0], sounds or hakbox.read_table("placeableobjsnds", haks)[0]
    label = sounds.column("Label")
    noise = next((n for n, row in enumerate(sounds.rows) if str(row[label] or "").lower() == SOUNDS[sound].lower()), 0)
    row = modelbox.put_row(table, "ModelName", code, {"Label": title.replace('"', "'"), "StrRef": None, "ModelName": code, "BlockSight": int(not clear), "VisibleModel": 1, "SoundAppType": noise, "Name": 5349})  # the game calls it "Door" if it has no name
    files |= {"genericdoors.2da": table.data(), f"{code}.utd": modelbox.blueprint("utd", code, title, {**look(row), **({"Comment": gff.CExoString(comment)} if comment else {}), **(values or {})}, "nw_door_normal", "LocName", about, was)}
    return files, row, parts, bones, {name: move for name, (move, *_) in made.items()}


def look(row):
    """The fields of a door that make it look like this row of genericdoors.2da"""
    return {"Appearance": gff.Dword(0), "GenericType": gff.Byte(row if row < 256 else 0), "GenericType_New": gff.Dword(row)}
