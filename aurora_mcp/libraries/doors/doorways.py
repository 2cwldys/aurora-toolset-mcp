"""Which door of an area somebody means, "the door to the cellar", "the front door of the mill", "all doors in the crypt", and what becomes of it in the files of a plan: its look, its lock and key, its trap,
and what it says. Where it leads, its tag and what else its owner gave it stay"""
import functools
import itertools
import math
import re
import struct
from collections import defaultdict
from typing import NamedTuple

import creatures
import doing
import doorbox
import doorwords
import fieldbook
import gamemodels
import gamepictures
import gameplay
import meant
import roomsense
import shelf
import snares
import terrain
import tilesense
import walk
import ways
import yardstick
from jobs import full_names, names_of
from module_check import load_gff, variables_of, with_variables
from nwn import gff
from terrain import TILE, door_slots, found_file

DEEP = 1.2     # meters before and behind a doorway in which its wall is looked for
WALLS = "plaster", "stone", "brick", "wood", "rock", "frame", "metal", "bark", "other"  # kinds of pictures that a wall can go on with. A relief of two standing figures can't
ALIKE = 40     # as far as the color of a wall may be from the middle of its whole picture. Else there are beams or a base in that
NEAR = 1.5     # meters between a door and the doorway that it hangs in
BARS = "AU_BARRED", "AU_WAS", "AU_TEXT"  # what the library life remembers of a door that it has locked because it led nowhere
PLAIN = re.compile(r"(?:[a-z]+ ){0,2}(?:door|gate|portcullis|grate)(?: \d+)?", re.I)  # what the game calls its doors
LEVEL = 3      # for a trap, if nobody says how strong
KEY, KEYS = 65, {1: r"gold(?:en)?|brass|yellow|sun", 2: r"iron|steel|silver|metal|gr[ae]y|white|black|moon", 3: r"copper|bronze|rust\w*|red|blood\w*|old"}  # baseitems.2da, and the colors that its pictures have


class Spot(NamedTuple):
    """A doorway"""
    x: float
    y: float
    z: float
    facing: float
    kind: int          # its row in doortypes.2da, 0: it takes any door
    door: dict | None  # the fields of what hangs there
    of: tuple = ()     # the names of the building that it belongs to
    leads: str = ""    # the area that is behind it
    rooms: tuple = ()  # what is on both sides of it, if that are rooms: "kitchen", "room 5"

    @property
    def named(self):
        return " ".join(filter(None, (str(self.door.get("Tag") or ""), *names_of(self.door)))) if self.door else ""


def spots(work, area):
    """Each doorway of an area once, and doors that hang in none -> [Spot]"""
    files = work.drv.check.files()
    doors, tileset = load_gff(files[f"{area}.git"])[0].get("Door List", ()), work.tileset(area)
    goals = {way["tag"]: way["to_area"] for way in gameplay.transitions(files)[0] if way["from_area"] == area and way["kind"] == "door"}
    standing = [(next((e["path"][-1] for e in tileset.entries if e["group"] == b["group"]), ""), b["name"], {tuple(tile) for tile in b["covers"]}) for b in work.standing(area)]
    out, left = [], [*doors]
    for slot in door_slots(files[f"{area}.are"], tileset):
        if any(math.dist((slot["x"], slot["y"]), (one.x, one.y)) < NEAR for one in out):  # both tiles beside it know it
            continue
        door = next((one for one in left if math.dist((slot["x"], slot["y"]), (one["X"], one["Y"])) < NEAR), None)
        left = [one for one in left if one is not door]
        out.append(Spot(slot["x"], slot["y"], slot["z"], slot["facing"], slot["type"], door, next(((name, code) for name, code, those in standing if tuple(slot["tile"]) in those), ()), goals.get(str(door["Tag"]), "") or "" if door else ""))
    out += [Spot(float(one["X"]), float(one["Y"]), float(one["Z"]), math.degrees(float(one["Bearing"])) % 360, int(one.get("Appearance") or 0), one, (), goals.get(str(one["Tag"]), "") or "") for one in left]
    if not tileset.interior:
        return out
    rooms = work.rooms_in(area)
    kinds = {number: rooms.names.get(number) or kind for number, (_, kind) in rooms.items()}  # as the user called it: the ready-made piece of a storeroom is a "kitchen room"
    called = {number: f"the {kind}" if kind and [*kinds.values()].count(kind) == 1 else f"room {number}{f' ({kind})' if kind else ''}" for number, kind in kinds.items()}
    return [one._replace(rooms=tuple(dict.fromkeys(called[n] for tile in sorted(sides(one)) for n, (tiles, _) in rooms.items() if tile in tiles))) for one in out]


def told(work, one):
    """What a door is called in an answer"""
    name = next(iter(full_names(one.door)), "") or str(one.door["Tag"]) if one.door else "a doorway without a door"
    return f"{name} at ({one.x:g}, {one.y:g})" + (f" to {work.shown(one.leads)}" if one.leads else f" between {' and '.join(one.rooms)}" if len(one.rooms) > 1 else f" of {(*one.rooms, *one.of)[0]}" if one.rooms or one.of and one.of[0] else "")


def both(one):
    """A spot before a doorway and one behind it"""
    way = math.radians(one.facing)
    return [(one.x + s * 2 * math.sin(way), one.y - s * 2 * math.cos(way)) for s in (1, -1)]


def sides(one):
    """The tiles on both sides of a doorway"""
    return {(int(x // TILE), int(y // TILE)) for x, y in both(one)}


@functools.lru_cache(256)
def beside(model, x, y, z, facing, wide, haks=()):
    """What one sees of a tile next to a doorway in it, from both sides: [(picture, (u, v), how high it is there, how much v grows with a meter up)] at some spots, up to a meter from it"""
    way, faces, out = math.radians(facing), [], []
    c, s = math.cos(way), math.sin(way)
    try:
        shown = gamemodels.meshes(found_file(f"{model}.mdl", haks)[0])
    except (ValueError, IndexError, struct.error):
        return out
    for name, corners in shown:
        at = [((px - x) * c + (py - y) * s, (py - y) * c - (px - x) * s, pz - z, uv) for (px, py, pz), uv in corners]
        if min(p[0] for p in at) < wide / 2 + 1 and max(p[0] for p in at) > -wide / 2 - 1 and min(p[1] for p in at) < DEEP and max(p[1] for p in at) > -DEEP:
            faces.append((name, at))
    for across, high in itertools.product((s * (wide / 2 + off) for s in (-1, 1) for off in (0.12, 0.25, 0.4, 0.6, 0.8, 1.0)), (0.6, 0.9, 1.2, 1.5, 1.8, 2.1)):
        hits = []
        for name, (a, b, d) in faces:
            flat = (b[0] - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (b[2] - a[2])
            if abs(flat) < 1e-6:
                continue
            v, w = ((across - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (high - a[2])) / flat, ((b[0] - a[0]) * (high - a[2]) - (across - a[0]) * (b[2] - a[2])) / flat
            deep = a[1] + v * (b[1] - a[1]) + w * (d[1] - a[1])
            if v >= 0 and w >= 0 and v + w <= 1 and abs(deep) < DEEP:
                spot = tuple(a[3][k] + v * (b[3][k] - a[3][k]) + w * (d[3][k] - a[3][k]) for k in (0, 1))
                hits.append((deep, name, spot, high, ((b[0] - a[0]) * (d[3][1] - a[3][1]) - (d[0] - a[0]) * (b[3][1] - a[3][1])) / flat))
        out += [pick(hits)[1:] for pick in (min, max) if hits]
    return out


def laid_there(spots, form):
    """How a picture is laid on a wall, for paintbox: " at 0.02 over 3.1" (what of it is at the foot of the wall, and how many meters one covers), so that its courses and its dark foot go on. form: how
    wide it is for its height. "" if it is laid in more than one way"""
    ups = sorted(up for *_, up in spots)
    if (up := ups[len(ups) // 2]) < 0.05:
        return ""
    foot = next((v - up * high) % 1 for (_, v), high, own in spots if own == up)
    alike = sum(abs(own - up) < 0.1 * up and abs((v - up * high - foot + 0.5) % 1 - 0.5) < 0.08 for (_, v), high, own in spots)
    return f" at {foot:.2f} over {form / up:.2f}" if alike > 0.6 * len(spots) else ""


def wall_beside(work, area, one, wide, haks=()):
    """The wall that a doorway is in, for paintbox: "game:ttr01_stone05 at 0.02 over 3.1" (see laid_there), or if only a part of a picture is seen there, its color: "plaster #8f8474". "" if there is none"""
    seen, tileset = defaultdict(list), work.tileset(area)
    for col, row, number, turns, high in tilesense.tiles_of(work.drv.check.files()[f"{area}.are"], tileset)[0]:
        if (col, row) in sides(one):
            x, y = terrain.turned_by(one.x - (col + 0.5) * TILE, one.y - (row + 0.5) * TILE, -turns)
            for name, *spot in beside(tileset.models[number], round(x, 2), round(y, 2), round(one.z - high, 2), round(one.facing - 90 * turns) % 360, wide, haks):
                seen[name.lower()].append(spot)
    known, many = gamepictures.swatches(), sum(map(len, seen.values()))
    wall = lambda name: (known[name].kind if name in known else "other") in WALLS and not re.search("column|pillar|window|caravan|misc|thron|spdr", name) and len(seen[name]) >= many / 8
    for name in sorted((name for name in seen if name not in known or known[name].kind != "door"), key=lambda name: (not wall(name), -len(seen[name]))):
        if re.search("door|black", name):
            continue
        try:
            page = gamepictures.opened(name, haks).convert("RGB")
        except (ValueError, OSError, struct.error):
            continue
        dots = [page.getpixel((int(u % 1 * page.width) % page.width, int((1 - v % 1) * page.height) % page.height)) for (u, v), *_ in seen[name]]
        color, swatch = [sum(dot[n] for dot in dots) / len(dots) for n in range(3)], known.get(name)
        if swatch and swatch.again and wall(name) and math.dist(color, swatch.color) < ALIKE:
            return f"game:{name}{laid_there(seen[name], page.width / page.height)}"
        return f"{ {'brick': 'bricks', 'wood': 'wood', 'rock': 'rock'}.get(swatch.kind if swatch else '', 'plaster')} #{bytes(round(v) for v in color).hex()}"
    return ""


def by_words(work, area, how, words, those):
    """Those of the doors that are meant by "to the cellar", "of the mill", "between the hall and the crypt", or None if nothing there is called so"""
    plain = re.sub(r"^(?:the|an?|my|our|its|their)\s+", "", words.lower().strip())
    if how == "side":
        return by_side(work, area, plain, those)
    if how == "spot":
        x, y = map(float, plain.split(", "))
        return sorted((one for one in those if math.dist((one.x, one.y), (x, y)) < TILE / 2), key=lambda one: math.dist((one.x, one.y), (x, y)))[:1] or None
    if side := re.fullmatch(rf"({doorwords.SIDES})(?: (?:wall|side|end))?(?: of .+)?", plain):
        return by_side(work, area, side[1], those)
    if how == "between" and " and " in plain:
        parts = [by_words(work, area, "of", part, those) for part in plain.split(" and ", 1)]
        if not all(parts):
            return None
        return [one for one in parts[0] if one in parts[1]] or [min(parts[0], key=lambda one: min(math.dist((one.x, one.y), (other.x, other.y)) for other in parts[1]))]  # with a passage between them each has a door of its own
    if plain == work.shown(area).lower() or plain in ("area", "place", "map", "building", "house") and not any(one.of for one in those):
        return those
    whole = rf"(?<![a-z]){re.escape(plain)}(?![a-z])"
    tests = [lambda one: bool(one.leads) and bool(re.search(whole, f"{work.shown(one.leads)} {one.leads}".lower().replace("_", " "))), lambda one: bool(re.search(whole, one.named.lower().replace("_", " ")))]
    for fits in tests if how not in ("in", "at", "of") else tests[::-1]:
        if got := [one for one in those if fits(one)]:
            return got
    if (got := work.room_meant(area)(words if re.match(r"(?:the|an?|each|every|all|rooms?)\s", words, re.I) else f"the {words}")) and got[0]:
        every = work.rooms_in(area)
        tiles = {tile for number in got[0] for tile in every[number][0]}
        if near := [one for one in those if sides(one) & tiles]:
            return near
    like = shelf.planner().like if work.tileset(area).interior and re.search(r"(?:^|\s)(?:to|into|of|in|at|for|from)$", how) else None
    if like and (wanted := like(plain)):  # "the tomb" is told as a crypt when it is furnished as one
        tiles = {tile for tiles, kind in work.rooms_in(area).values() if kind and like(kind) is wanted for tile in tiles}
        if near := [one for one in those if sides(one) & tiles]:
            return near
    built = [[name, one] for one in those for name in one.of if name]
    if hits := [row[1] for row in work.called_so(area, words, built)] if built else []:
        return [one for one in those if one in hits]
    if rows := work.called_so(area, words, [[name, thing] for name, thing in work.all_in(area)]):  # "beside the well": the door that is nearest to it
        x, y, _, (left, low, right, high) = rows[0][1]
        middle = (x, y) if x or y else ((left + right) / 2, (low + high) / 2)
        if at := [one for one in those if not (x or y) and left - 1 <= one.x <= right + 1 and low - 1 <= one.y <= high + 1]:
            return at
        near = min(those, key=lambda one: math.dist((one.x, one.y), middle), default=None)
        return [near] if near and math.dist((near.x, near.y), middle) < 1.5 * TILE else None
    return None


def from_before(work, area, found):
    """The doors by which one leaves the room before, for those that hang at the far end of a corridor. A bookcase there hid nothing: in the library itself was a door like any other"""
    rooms = work.rooms_in(area) if work.tileset(area).interior else {}
    within = lambda tile: next((number for number, (tiles, _) in rooms.items() if tile in tiles), None)
    out, every = [], spots(work, area) if rooms else []
    for one in found:
        own = {within(tile) for tile in sides(one)}
        others = [other for other in every if other.door and len(ends := {within(tile) for tile in sides(other)} - {None}) == 1 and not ends & own and not other.leads and not int(other.door.get("Locked") or 0)]
        corridor = len(own) == 2 and None in own and not one.leads
        out.append(min(others, key=lambda other: math.dist((one.x, one.y), (other.x, other.y))) if corridor and others else one)
    return out


def by_side(work, area, side, those):
    if side in ("front", "main", "outer", "outside", "street", "entrance", "entry"):
        return front(work, area, those)
    if side in ("back", "rear", "side"):
        first = front(work, area, those)
        return [one for one in those if one not in first] or None if first else None
    to = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
    x, y = (sum(way[k] for name, way in to.items() if name in side) for k in (0, 1))
    if not x and not y or not those:
        return None
    far = [x * one.x + y * one.y for one in those]
    return [one for one, much in zip(those, far) if much > max(far) - 2] if max(far) - min(far) > 2 or len(those) == 1 else None


def at_spot(git, one):
    """The fields of the door that hangs in a doorway"""
    return min(git["Door List"], key=lambda door: (float(door["X"]) - one.x) ** 2 + (float(door["Y"]) - one.y) ** 2)


def before(ground, one):
    """(x, y, height, the way they look to) of somebody who stands before a door, a little aside so that they don't hide it: on the side with more ground behind them. ground: a walk.Walk"""
    spots = []
    for side, far, aside in ((s, f, a) for s in (1, -1) for f in (3.4, 2.6, 4.5) for a in (1.5, -1.5, 0.8)):
        way = math.radians(one.facing)
        x, y = one.x + side * far * math.sin(way) + aside * math.cos(way), one.y - side * far * math.cos(way) + aside * math.sin(way)
        look = (one.facing + (0 if side > 0 else 180)) % 360
        if ground.up(x, y, free=True) is not None:
            spots.append((min(ground.open_for(x, y, look + 180, 8), 5), -abs(far - 3.4), aside, x, y, look))
    return ground.look_out(*max(spots)[3:]) if spots else ground.look_at(one.x, one.y, one.facing)


def front(work, area, those):
    """The door by which players come in: one that leads to another area, else one that leads nowhere yet, inside one with nothing but rock or wall behind it, and of several the first that one
    comes to on foot"""
    if not those:
        return []
    files, tileset = work.drv.check.files(), work.tileset(area)
    ground = walk.Walk(files[f"{area}.are"], tileset, work.haks())
    ends = lambda one: tileset.interior and sum(ground.up(*spot, free=True) is not None for spot in both(one)) < 2
    for fits in (lambda one: one.leads, lambda one: one.door and "AU_BARRED" in variables_of(one.door), ends):
        if got := [one for one in those if fits(one)]:
            those = got
            break
    spot = (work.start_in(area) or (ground.width * TILE / 2, ground.height * TILE / 2))[:2]
    if len(those) == 1:
        return those
    paths = work.ways(area)
    if paths.guessed:  # a place that is only shown, and not the first of its module: from its stairs, or the door that leads out
        into = [((x + 0.5) * TILE, (y + 0.5) * TILE) for tiles, kind in work.rooms_in(area).values() if len(tiles) == 1 and roomsense.WAY.search(kind) for x, y in tiles] or [spot for one in spots(work, area) if ends(one) for spot in both(one)] if tileset.interior else []
        paths = ways.Ways(work.ground(area), into) if into else None
    return [min(those, key=lambda one: (min(paths.meters(*side) for side in both(one)) if paths else 0, math.dist((one.x, one.y), spot)))]


def deepest(work, area, those):
    """The one of these doors that lies farthest from where one comes in, on foot"""
    paths = work.ways(area)
    return [max(those, key=lambda one: min(paths.meters(*side) if paths else 0 for side in both(one)))]


def which(work, area, wish):
    """-> ([Spot] that a doorwords.Wish means, [what to say about it])"""
    every, shown = spots(work, area), work.shown(area)
    if not every:
        raise ValueError(f"{shown} has no doorway: doors hang only in buildings and between rooms. Nothing was changed.")
    known = lambda some: f"There are: {'; '.join(told(work, one) for one in some[:12])}{f' and {len(some) - 12} more' if len(some) > 12 else ''}"
    hung = [one for one in every if one.door]
    if not wish.plan and not hung:
        raise ValueError(f"No door hangs in {shown} yet. Say how it looks, too, such as \"an oak door, locked\", and it is hung into a doorway. Nothing was changed.")
    those, said = every if wish.plan else hung, []
    for how, words in wish.which:
        got = by_words(work, area, how, words, those)
        if not got:
            raise ValueError(f"No door of {shown} is known as {'' if how in ('side', 'called') else f'{how} '}{words!r}. {known(hung or every)}. Say one of these names, or a place such as \"at {(hung or every)[0].x:g}, {(hung or every)[0].y:g}\". Nothing was changed.")
        those = got
    if wish.is_ and (like := [one for one in those if one.door and re.search(rf"\b{re.escape(wish.is_.split()[0].removesuffix('en'))}", look_of(work, one).lower())]):
        those = like
    if wish.every or any(re.match(r"(?:each|every|all)\b", words, re.I) for _, words in wish.which):
        those = [one for one in those if one.door] or those
        if wish.every == "inside" and wish.lock.locked and (inner := [one for one in those if not one.leads]) and len(inner) < len(those):  # nor here
            said.append(f"All {len(inner)} inside. What leads out stays as it is, or nobody comes in: \"all doors\" are these, too")
            those = inner
        return those, said
    if len(those) > 1:
        first = [one for one in those if one.door] or those
        inside = wish.lock.locked and not wish.which and any(one.leads for one in first)  # nobody wants to lock everybody out who only says "a locked iron door"
        inner = [one for one in first if not one.leads] if inside else []
        if wish.plan and 1 < wish.many > len(inner if inside else first):  # a new one can hang in a free doorway, too
            free = [one for one in those if one not in first]
            first, inner = first + free, inner + free if inside else []
        left, first = inner or first, []
        while left and len(first) < wish.many and (nearest := left if len(left) == 1 else deepest(work, area, left) if inner else front(work, area, left)):
            first, left = first + nearest, [one for one in left if one not in nearest]
        if not first:
            raise ValueError(f"Which door? {known(those)}. Say \"the door to ...\", \"the door of ...\", \"all doors\", or a place such as \"at {those[0].x:g}, {those[0].y:g}\". Nothing was changed.")
        if others := [one for one in those if one not in first]:
            these, one_of_them = ("These are the ones", "they") if len(first) > 1 else ("This is the one", "it")
            said.append(f"Several doors could be meant. {f'{these} farthest from the way in, for {one_of_them} shall be locked' if inner else f'{these} that players come to first' if len(first) > 1 else 'This is the one that leads out' if first[0].leads else 'This is the first that players come to' if wish.which else 'This is the one by which players come in'}. Others: {'; '.join(told(work, one) for one in others[:6])}.")
        those = first
    if len(those) < wish.many:
        said.append(f"ONLY {len(those)} OF {wish.many}: no other {'doorway' if wish.plan else 'door that hangs there'} could be meant.")
    return those, said


def look_of(work, one):
    """What a door looks like now, in the words of its table"""
    import hakbox
    kind = int(one.door.get("Appearance") or 0)
    table = hakbox.read_table("doortypes" if kind else "genericdoors", work.haks())[0]
    row = kind or int(one.door.get("GenericType_New") or one.door.get("GenericType") or 0)
    return f"{table.rows[row][table.column('Label')]} {one.named}" if row < len(table.rows) else one.named


# ---- what becomes of it ----------------------------------------------------------------------------------------------------------------
def number(value, kind=gff.Byte):
    return kind(int(value))


def looked(door, row, code, kind, title, before=()):
    """It looks like this row of genericdoors.2da from now on, and is as strong as what it is made of. before: what its blueprint was called, so what it is called, too, if nobody gave it a name"""
    door.update(doorbox.look(row))
    door["TemplateResRef"] = gff.ResRef(code)
    points, hard, _ = kind.strong
    door["HP"], door["CurrentHP"], door["Hardness"] = number(points, gff.Short), number(points, gff.Short), number(hard)
    if all(PLAIN.fullmatch(name) or name in before for name in names_of(door)):  # what somebody has called it themselves stays
        door["LocName"] = creatures.text(title)


def free_again(door):
    """What the library life had locked because it led nowhere becomes a door like others"""
    had = variables_of(door)
    if "AU_BARRED" in had:
        door["Locked"], door["KeyRequired"], door["Plot"] = (number(value) for value in str(had.get("AU_WAS") or "0,0,0").split(","))
        door["OnFailToOpen"] = gff.ResRef("")
        with_variables(door, {}, lambda name: name in BARS)


def locked(door, lock, key, usual):
    """-> what is told of its lock"""
    if lock.locked is None:
        return ""
    free_again(door)
    if not lock.locked:
        door["Locked"] = door["KeyRequired"] = number(0)
        return "Its lock is open"
    dc = lock.dc or (int(door.get("OpenLockDC") or 0) if int(door.get("Locked") or 0) else 0) or usual
    door["Locked"], door["Lockable"], door["KeyRequired"] = number(1), number(1), number(lock.sure)
    door["OpenLockDC"], door["CloseLockDC"], door["AutoRemoveKey"] = number(dc), number(dc), number(0)
    if key:
        door["KeyName"] = gff.CExoString(key)
    return "Locked, and only its key opens it" if lock.sure else f"Locked, difficulty {dc} for lock picks" + ("" if str(door.get("KeyName") or "") else ", and no key opens it")


def armed(door, trap, gone, haks):
    if gone:
        had = int(door.get("TrapFlag") or 0)
        snares.disarm(door)
        return "Its trap is gone" if had else "It had no trap"
    if not trap:
        return ""
    yard = yardstick.Yard(haks)
    for level in [trap.level] if trap.level else range(LEVEL, 41):  # if they name no level, a kind that is only for higher ones begins where its weakest does
        try:
            one = snares.fitting(yard, level, trap.kind)[0]
            break
        except ValueError:
            if level in (trap.level, 40):
                raise
    snares.arm(door, one, level)
    with_variables(door, {snares.MARK: None})  # what grade laid goes when grade is said once more, and this one was asked for by itself
    return f"Trapped: {snares.told(one)}, for level {level}"


def spoken(door, text):
    if not text:
        return ""
    if "AU_BARRED" in variables_of(door):  # it stays locked, and says this from now on
        with_variables(door, {"AU_TEXT": text})
    elif str(door.get("OnFailToOpen") or "").lower() not in ("", "au_barred"):
        return f"NOT SET: what it says, for its own script {door['OnFailToOpen']} runs already when it doesn't open"
    else:
        with_variables(door, {"AU_TEXT": text})
        door["OnFailToOpen"] = gff.ResRef("au_barred")
    return f"Whoever can't open it reads: \"{text}\""


# ---- its key -------------------------------------------------------------------------------------------------------------------------------
def key_of(files, name, place):
    """-> (the code and tag of the key with this name, its title, its file or None if there is one already). place: what the door leads to or belongs to"""
    title = " ".join(word if word in ("of", "the", "to") else word.capitalize() for word in (name if name != "key" else f"key to {place}" if place else "key").replace("_", " ").split())
    for file, data in files.items():
        if file.endswith(".uti") and int((fields := load_gff(data)[0]).get("BaseItem", 0)) == KEY and title.lower() in (one.lower() for one in names_of(fields)):
            return str(fields["Tag"]), file[:-4], title, None
    code = meant.file_name(f"key_{re.sub(r'\bkey\b|\bto\b|\bthe\b|\bof\b', ' ', title.lower())}", {file[:-4] for file in files if file.endswith(".uti")})
    seed = sum(map(ord, title))
    color = next((n for n, words in KEYS.items() if re.search(rf"\b(?:{words})\b", name, re.I)), 1 + seed % 3)
    part = number(10 * (6 if re.search(r"skull|bone|death|dead", name, re.I) else 1 + seed % 5) + color)
    fields = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), BaseItem=gff.Int(KEY), LocalizedName=creatures.text(title), Description=creatures.text(""), DescIdentified=creatures.text(""), Tag=gff.CExoString(code), Charges=number(0), Cost=gff.Dword(0), Stolen=number(0),
                        StackSize=gff.Word(1), Plot=number(1), AddCost=gff.Dword(0), Identified=number(1), Cursed=number(0), ModelPart1=part, ModelPart2=part, ModelPart3=part, PropertiesList=gff.List([]), PaletteID=number(23), Comment=gff.CExoString(""))
    return code, code, title, fields


def handed(plan, areas, who, code):
    """Gives a key to somebody, or puts it where it lies -> what is told, or "" if nobody is called so. areas: where to look, the first one first"""
    for area in areas:
        rows = plan.called_so(area, who, [[name, thing] for name, thing in plan.all_in(area)])
        root, form = load_gff(plan.drv.check.kept[f"{area}.git"])
        for _, thing in rows:
            for key, kind, x, y in (("Creature List", "creature", "XPosition", "YPosition"), ("Placeable List", "placeable", "X", "Y")):
                for one in root.get(key, ()):
                    if math.dist((float(one[x]), float(one[y])), thing[:2]) < 0.01:
                        if any(str(it.get("TemplateResRef") or it.get("InventoryRes") or "").lower() == code for it in one.get("ItemList", ())):
                            return f"{fieldname(one)} has it already"
                        fieldbook.set_in(kind, one, {"Add Items": code}, fieldbook.On(plan.drv.check.kept, plan.haks()))
                        if kind == "placeable":
                            one["Static"], one["Useable"] = number(0), number(1)
                        plan.kept(f"{area}.git", root, form)
                        return f"{fieldname(one)} has it" if kind == "creature" else f"it lies in {fieldname(one)}"
    return ""


def fieldname(one):
    return next(iter(full_names(one)), "") or str(one.get("Tag") or "it")


def scripts():
    return doing.script_files(["au_barred"])
