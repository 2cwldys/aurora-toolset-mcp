"""Where a creature can stand, read from the walk maps of the tiles. The toolset doesn't save an area with a creature anywhere else. Placeables have walk maps
as well, so there is also an answer to where nothing stands yet."""
import functools
import itertools
import math
import re

import hakbox
import modeltext
import tilebook
from module_check import load_gff
from terrain import TILE, found_file, while_same

ROOM = 0.6  # meters a creature needs around it
SLIM = 0.3  # meters that a person takes up in the game itself (PERSPACE in appearance.2da). So much is enough on narrow stairs
GAP = 0.4  # and what is left free between two of them at least
CAMERA = 9  # meters behind a player over which the camera looks at them


@functools.cache
def solid():
    """The kinds of ground in surfacemat.2da that nobody can walk on."""
    rows = found_file("surfacemat.2da")[0].decode("latin1").splitlines()[3:]
    return {int(cells[0]) for row in rows if len(cells := row.split()) > 2 and cells[2] == "0"}


@functools.cache
def water():
    """The kinds of ground in surfacemat.2da that are water. One can wade through most of it"""
    rows = found_file("surfacemat.2da")[0].decode("latin1").splitlines()[3:]
    return {int(cells[0]) for row in rows if len(cells := row.split()) > 2 and "water" in cells[1].lower()}


def flows(picture, haks=()):
    """Whether a picture is water: the game lets it flow, or it is called so"""
    try:
        return bool(re.search(rb"proceduretype\s+(?:arturo|water)", found_file(f"{picture}.txi", haks)[0].lower()))
    except ValueError:
        return bool(re.search(r"water|wtr(?!fall)", picture.lower()))  # "ttd01_wtrgrad" is the shallow water of an oasis


@functools.cache
def pools(model, haks=()):
    """[(three corners, True)] of the water that one sees in a tile, as floor gives its ground, in meters from its middle. The walk map can't tell where it ends: at the edge of a stream it says "dirt", and
    that lies a hand under the water"""
    return [(corners, True) for picture, some in wet_parts(model, haks) if flows(picture, haks) for corners in some]


@while_same(".wok", ".mdl")
def wet_parts(model, haks=()):
    """[(picture, [three corners])] of all that one sees of a tile, if one can stand in water there"""
    try:
        if not any(int(kind) in water() for _, kind in triangles(found_file(f"{model}.wok", haks)[0].decode("latin1"))):
            return []  # most tiles have none, and their models are big
        return seen(model, haks)
    except ValueError:
        return []


@functools.cache
@while_same(".mdl")
def lakes(model, haks=()):
    """As pools, but of all water that one sees in a tile, however deep it is: the walk map of the sewers and of the sea knows nothing of it"""
    try:
        return [(corners, True) for picture, some in seen(model, haks) if flows(picture, haks) for corners in some]
    except ValueError:
        return []


@functools.cache
def reaches_over(pools, model, haks=()):
    """Whether the water of a tile lies over the ones beside it, too"""
    return any(abs(way) > TILE / 2 + 0.5 for corners, _ in pools(model, haks) for spot in corners for way in spot[:2])


def seen(model, haks=()):
    """[(picture, [three corners])] of all that one sees of a tile, in meters from its middle"""
    tile, out = modeltext.read(found_file(f"{model}.mdl", haks)[0]), []
    for node, whole in tile.ways().items():
        if node.tables.get("faces") and node.numbers("render", (1,))[0]:
            spots = [whole(tuple(float(v) for v in row[:3])) for row in node.tables["verts"]]
            out.append((str((node.values.get("bitmap") or [""])[0]).lower(), [tuple(spots[int(n)] for n in face[:3]) for face in node.tables["faces"]]))
    return out


@functools.cache
@while_same(".wok")
def floor(model, haks=()):
    """[(three corners, is it walkable)] of a tile's ground, in meters from its middle. None if it has no walk map, and [] if its walk map is empty: nobody walks
    there, as in the basin of the sewers, which is all water. As "not known" it was free ground, and people stood down there whom nobody could reach"""
    try:
        text = found_file(f"{model}.wok", haks)[0].decode("latin1")
    except ValueError:
        return None
    return [(corners, int(kind) not in solid()) for corners, kind in triangles(text)] or (None if not text.strip() or text.startswith("BWM") else [])


@functools.cache
@while_same(of=floor)
def paths(model, haks=()):
    """[(left, low, right, high, the three corners)] of the ground of a tile that people walk on. None if it has no walk map"""
    if (ground := floor(model, haks)) is None:
        return None
    return [(min(a[0] for a in corners), min(a[1] for a in corners), max(a[0] for a in corners), max(a[1] for a in corners), corners) for corners, free in ground if free]


@functools.lru_cache(maxsize=2000)
@while_same(of=floor)
def sheet(model, haks=(), free=False):
    """{(east, north) in whole meters from the middle of the tile: [the pieces of its ground that reach there, as floor() has them]}. Whoever asks how high one spot is needs three of them and not all two hundred: whether a hiding
    place can be seen from the way asks for forty thousand spots. free: only where people walk"""
    out = {}
    for one in floor(model, haks) or ():
        if one[1] or not free:
            across, up = ([spot[n] for spot in one[0]] for n in (0, 1))
            for cell in itertools.product(*(range(math.floor(min(some) - 0.02), math.floor(max(some) + 0.02) + 1) for some in (across, up))):
                out.setdefault(cell, []).append(one)
    return out


def triangles(text):
    """[(three corners with their height, the number of its kind of ground)] of a walk map"""
    block = lambda word: re.search(rf"(?m)^\s*{word}\s+(\d+)\s*$", text)
    verts, faces = block("verts"), block("faces")
    if not verts or not faces:
        return []
    lines = lambda found: [line.split() for line in text[found.end():].split("\n")[1:int(found[1]) + 1]]
    numbers = lambda word: [float(v) for v in m[1].split()] if (m := re.search(rf"(?m)^\s*{word}\s+([-\d.e+ \t]+?)\s*$", text)) else [0.0] * 4
    (px, py, pz, *_), (_, _, axis, angle) = numbers("position"), numbers("orientation")
    cos, sin = math.cos(angle * axis), math.sin(angle * axis)
    spots = [(px + float(x) * cos - float(y) * sin, py + float(x) * sin + float(y) * cos, pz + float(z)) for x, y, z, *_ in lines(verts)]
    return [(tuple(spots[int(v)] for v in face[:3]), face[7]) for face in lines(faces)]


def together(ground, wide, deep, step=2):
    """{(east, north) in steps of two meters}: the largest piece of ground on which one can walk from one spot to all others"""
    left = {(x, y) for x in range(int(wide // step)) for y in range(int(deep // step)) if ground.stands((x + 0.5) * step, (y + 0.5) * step)}
    best = set()
    while len(left) > len(best):
        piece, open_ones = set(), [left.pop()]
        while open_ones:
            x, y = open_ones.pop()
            piece.add((x, y))
            for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if near in left:
                    left.remove(near)
                    open_ones.append(near)
        best = max(best, piece, key=len)
    return best


@functools.lru_cache(maxsize=2000)
@while_same(".pwk")
def footprint(model, haks=()):
    """(left, low, right, high): the ground a placeable takes up, in meters around its spot. None: people walk through it"""
    try:
        text = found_file(f"{model}.pwk", haks)[0].decode("latin1")
    except ValueError:
        return None
    mesh = re.search(r"(?ims)^\s*node\s+trimesh\b.*?^\s*endnode", text)
    spots = [spot for corners, _ in (triangles(mesh[0]) if mesh else ()) for spot in corners]
    return (min(p[0] for p in spots), min(p[1] for p in spots), max(p[0] for p in spots), max(p[1] for p in spots)) if spots else None


@functools.lru_cache(maxsize=256)
@while_same(".pwk")
def stage(model, haks=()):
    """(left, low, right, high): the ground within the edge of a stage, see modelbox.rim. Nobody walks onto it, and whoever was put there can stand. None for any other thing"""
    try:
        text = found_file(f"{model}.pwk", haks)[0].decode("latin1")
    except ValueError:
        return None
    if not (mesh := re.search(r"(?ims)^\s*node\s+trimesh\s+\S+_rim\s.*?^\s*endnode", text)):
        return None
    x, y = (sorted({round(spot[n], 3) for corners, _ in triangles(mesh[0]) for spot in corners}) for n in (0, 1))
    return (x[1], y[1], x[-2], y[-2]) if min(len(x), len(y)) >= 4 else None


@functools.lru_cache(maxsize=16)
def column(table, name, haks=()):
    """One column of a table, row by row: reading placeables.2da takes a moment, and an area asks for each of its things"""
    found = hakbox.read_table(table, haks)[0]
    at = found.column(name)
    return tuple(row[at] for row in found.rows)


tilebook.forget += [floor, pools, footprint, stage, column, sheet]


def model_of(entry, haks=()):
    """The model of a placeable as it is in a file"""
    return str(column("placeables", "ModelName", tuple(haks))[int(entry["Appearance"])]).lower()


def forget():
    """What was read from haks, for one of them has changed"""
    for one in (footprint, column, floor, floor_of, pools, paths, sheet, stands):
        one.cache_clear()


def ground_of(kind, entry, haks=()):
    """The same for a creature, placeable or door as it is in a file, or None if it is in nobody's way"""
    try:
        if kind == "placeable":
            return footprint(model_of(entry, haks), haks)
        if kind == "creature":
            far = max(0.3, float(column("appearance", "CREPERSPACE", tuple(haks))[int(entry["Appearance_Type"])]))
            return -far, -far, far, far
    except (ValueError, KeyError, IndexError, TypeError):  # a row that no table has
        return -0.5, -0.5, 0.5, 0.5
    return (-1, -1, 1, 1) if kind == "door" else None


def in_the_way(git, haks=()):
    """[[the thing as our own toolset calls it, x, y, its turn, left, low, right, high]] of what nobody walks through in an area, in meters around its spot. A door only as long as it is closed, and it is thin"""
    out = []
    for kind, key in (("creature", "Creature List"), ("placeable", "Placeable List"), ("door", "Door List")):
        for n, entry in enumerate(git.get(key, ())):
            if ground := (-1.1, -0.15, 1.1, 0.15) if kind == "door" else ground_of(kind, entry, haks):
                x, y = (float(entry.get(long, entry.get(short, 0))) for long, short in (("XPosition", "X"), ("YPosition", "Y")))
                turn = math.atan2(float(entry.get("YOrientation", 0)), float(entry.get("XOrientation", 1) or 1e-9)) if kind == "creature" else float(entry.get("Bearing", 0))
                out.append([f"{kind}/{n}", *(round(value, 3) for value in (x, y, turn, *ground))])
    return out


def to_use(git):
    """What of an area a player can click on, by the names of our own toolset"""
    can = {"placeable": lambda one: int(one.get("Useable", 0) or 0) and not int(one.get("Static", 0) or 0)}
    return [f"{kind}/{n}" for kind, key in (("creature", "Creature List"), ("door", "Door List"), ("placeable", "Placeable List"), ("item", "List")) for n, one in enumerate(git.get(key, ())) if can.get(kind, bool)(one)]


def away(thing, x, y):
    """How many meters it is from a spot to (x, y, turn, its ground). 0 inside"""
    at_x, at_y, turn, (left, low, right, high) = thing
    cos, sin = math.cos(turn), math.sin(turn)
    a, b = (x - at_x) * cos + (y - at_y) * sin, (y - at_y) * cos - (x - at_x) * sin
    return math.hypot(max(left - a, 0, a - right), max(low - b, 0, b - high))


def around(thing, gap, to):
    """Spots all around a thing with this gap: the one in the middle of the side that looks to a spot first, then the other sides, then what is between"""
    at_x, at_y, turn, (left, low, right, high) = thing
    left, low, right, high = left - gap, low - gap, right + gap, high + gap
    a, b = (left + right) / 2, (low + high) / 2
    sides = [(left, b), (right, b), (a, low), (a, high)]
    steps = lambda low, high: [low + (high - low) * n / max(1, round((high - low) / 0.5)) for n in range(max(1, round((high - low) / 0.5)) + 1)]
    between = [(x, y) for x in steps(left, right) for y in (low, high)] + [(x, y) for y in steps(low, high) for x in (left, right)]
    placed = lambda spot: (round(at_x + spot[0] * math.cos(turn) - spot[1] * math.sin(turn), 2), round(at_y + spot[0] * math.sin(turn) + spot[1] * math.cos(turn), 2))
    first = sorted(map(placed, sides), key=lambda spot: math.dist(spot, to))
    return list(dict.fromkeys(first + sorted(map(placed, between), key=lambda spot: math.dist(spot, first[0]))))


def inside(spot, corners):
    x, y = spot
    sides = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(corners, corners[1:] + corners[:1])]
    return min(sides) >= -1e-6 or max(sides) <= 1e-6


def height(floor, x, y):
    """How high the ground is at a spot, or None beside it"""
    best = None
    for corners, _ in floor:
        a, b, c = corners
        whole = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(whole) < 1e-9 or not inside((x, y), corners):
            continue
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / whole
        w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / whole
        z = a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2])
        best = z if best is None else max(best, z)
    return best


@functools.lru_cache(maxsize=2000)
def floor_of(model, haks=()):
    """How high above its own foot people walk on a tile, in meters, in the middle of all heights there. None if nobody does. In Medieval Rural 2 the meadow lies five meters up, for its gorges are deep"""
    there = sheet(model, haks, True)
    found = sorted(here for a in range(-4, 5, 2) for b in range(-4, 5, 2) if (here := height(there.get((a, b), ()), a + 0.01, b + 0.01)) is not None)
    return round(found[len(found) // 2], 1) if found else None


@functools.lru_cache(maxsize=80000)  # the same tile comes many times in an area, and a way looks at the same spots of it
def stands(model, haks, x, y, turns=0, room=ROOM):
    """Whether a creature fits at x, y meters from the middle of a tile that was turned counterclockwise. None: not known."""
    if (ground := paths(model, haks)) is None:
        return None
    around = [(0, 0), (room, 0), (-room, 0), (0, room), (0, -room)]
    for dx, dy in around:
        a, b = x + dx, y + dy
        for _ in range(turns % 4):
            a, b = b, -a
        if max(abs(a), abs(b)) <= TILE / 2 and not any(left <= a <= right and low <= b <= high and inside((a, b), corners) for left, low, right, high, corners in ground):
            return False
    return True


IN_TILE = 0.5, 0.3, 0.7, 0.15, 0.85  # where Walk.some_floor looks, its middle first


class Walk:
    """The walk map of a saved area. git_data: its objects, if they count, too."""
    small = ()  # where something lies that is in nobody's way, [(x, y)]

    def __init__(self, are_data, tileset, haks=(), git_data=None):
        root, _ = load_gff(are_data)
        self.width, self.height, self.set, self.haks = int(root["Width"]), int(root["Height"]), tileset, tuple(haks)
        self.tiles = [(int(t["Tile_ID"]), int(t["Tile_Orientation"]) % 4) for t in root["Tile_List"]]
        self.levels = [int(t.get("Tile_Height", 0)) * tileset.step for t in root["Tile_List"]]
        self.things, self.people, self.small = [], [], []  # people: where they are, for nobody stands in somebody else
        for kind, key in (("creature", "Creature List"), ("placeable", "Placeable List"), ("door", "Door List")) if git_data else ():
            for entry in load_gff(git_data)[0].get(key, []):
                if ground := ground_of(kind, entry, self.haks):
                    self.things.append((*(float(entry.get(name[0], entry.get(name[1], 0))) for name in (("XPosition", "X"), ("YPosition", "Y"))), float(entry.get("Bearing", 0)), ground))
                    self.people += [self.things[-1][:2]] if kind == "creature" else []
                elif kind == "placeable":
                    self.small.append((float(entry.get("X", 0)), float(entry.get("Y", 0))))

    def stands(self, x, y, room=ROOM):
        col, row = int(x // TILE), int(y // TILE)
        if not (0 <= col < self.width and 0 <= row < self.height):
            return False
        number, turns = self.tiles[row * self.width + col]
        return stands(self.set.models.get(number, ""), self.haks, round(x - (col + 0.5) * TILE, 3), round(y - (row + 0.5) * TILE, 3), turns, room)

    def slips(self, x, y):
        """Whether a person gets through there, though it is too narrow to stand about: on the stairs to the wheel of a ship"""
        return bool(self.stands(x, y, SLIM))

    def stuck(self, x, y):
        """Whether somebody there stands in a wall or a tree for certain. The toolset never saves such an area"""
        return self.stands(x, y) is False and self.up(x, y, free=True) is None

    def up(self, x, y, free=False):
        """How high the ground is at a spot, in meters. None where the walk map has a hole, and outside. free: also None where nobody walks, for a rock or a wall
        may be higher there than the walk map says"""
        col, row = int(x // TILE), int(y // TILE)
        if not (0 <= col < self.width and 0 <= row < self.height):
            return None
        number, turns = self.tiles[row * self.width + col]
        a, b = x - (col + 0.5) * TILE, y - (row + 0.5) * TILE
        for _ in range(turns):
            a, b = b, -a
        here = height(sheet(self.set.models.get(number, ""), self.haks, bool(free)).get((math.floor(a), math.floor(b)), ()), a, b)
        return None if here is None else here + self.levels[row * self.width + col]

    def surface(self, x, y, pools=pools):
        """(how high the water is that one sees at a spot, how high the ground that one walks on is there), in meters. Each None where there is none. pools=lakes counts water that nobody stands in, too"""
        col, row = int(x // TILE), int(y // TILE)
        if not (0 <= col < self.width and 0 <= row < self.height):
            return None, None
        def its(col, row):
            """The model of a tile, and the spot as that one sees it"""
            number, turns = self.tiles[row * self.width + col]
            a, b = x - (col + 0.5) * TILE, y - (row + 0.5) * TILE
            for _ in range(turns):
                a, b = b, -a
            return self.set.models.get(number, ""), a, b
        level, (model, a, b) = self.levels[row * self.width + col], its(col, row)
        if (over := height(pools(model, self.haks), a, b)) is None:
            for near in ((col + i, row + k) for i in (-1, 0, 1) for k in (-1, 0, 1) if (i or k) and 0 <= col + i < self.width and 0 <= row + k < self.height):  # the pool of an oasis is one sheet in its middle tile
                there, *at = its(*near)
                if reaches_over(pools, there, self.haks) and (over := height(pools(there, self.haks), *at)) is not None:
                    over += self.levels[near[1] * self.width + near[0]] - level
                    break
        if over is None:
            return None, None
        ground = height([one for one in floor(model, self.haks) or () if one[1]], a, b)
        return over + level, None if ground is None else ground + level

    def wet(self, x, y):
        """Whether somebody would stand in water there: it lies above the ground they walk on"""
        over, ground = self.surface(x, y)
        return over is not None and ground is not None and over > ground

    def free(self, x, y, room=ROOM):
        """Whether something that needs so much room can go there: on ground for walking, inside of the area, and not on another thing"""
        return (1 <= x <= self.width * TILE - 1 and 1 <= y <= self.height * TILE - 1 and self.stands(x, y) is not False
                and all(away(thing, x, y) >= room for thing in self.things))

    def beside(self, thing, room=ROOM, many=1, close=True, gap=1.0):
        """Free spots next to a thing, on the side of the middle of the area if there is room, and in water only if no dry one is near. close: all of them together, such as guards, else on all sides, such
        as chairs. thing: (x, y, turn, its ground)"""
        middle, out = (self.width * TILE / 2, self.height * TILE / 2), []
        if not close and many > 3 and room > 1.2 and (ring := self.ring(thing, room, many)):
            return ring
        rings = [[spot for spot in around(thing, max(gap, room + GAP) + more, middle) if self.free(*spot, room) and all(math.dist(spot, other) > 0.3 for other in self.small)] for more in (0, 0.5, 1.5, 3, 4.5, 6)]
        for spots in [*([spot for spot in ring if not self.wet(*spot)] for ring in rings), *rings]:
            while len(out) < many and (left := [spot for spot in spots if all(math.dist(spot, other) >= 2 * room + GAP / 2 for other in out)]):
                out.append(min(left, key=lambda spot: math.dist(spot, out[0])) if out and close else left[0])
        if not out:
            out = [(x, y) for x, y in around(thing, max(gap, room + GAP), middle) if 1 < x < self.width * TILE - 1 and 1 < y < self.height * TILE - 1][:1] or [thing[:2]]
        return out + self.row(many, *out[0], room, told=False)[:many - len(out)]

    def ring(self, thing, room, many):
        """So many big things in a circle, tents around a fire: wide enough that people sit inside, and one walks in between any two. What stands there already has its place in the circle, which is
        wider then. [] if there is no floor for that"""
        half, wide = max(map(abs, thing[3])) + 2.5 + room, 1.35 * room + 0.7  # with their corners: they don't stand square to each other
        for far in (max(half, wide / math.sin(math.pi / many)) + more for more in range(9)):
            slots = int(math.pi / math.asin(wide / far) + 1e-6)
            for turn in range(0, 360 // slots, 10):
                ways = [math.radians(turn + 360 / slots * n) for n in range(slots)]
                spots = [spot for way in ways if self.free(*(spot := (round(thing[0] + far * math.sin(way), 2), round(thing[1] + far * math.cos(way), 2))), room)]
                if len(spots) >= many:
                    return [spots[n * len(spots) // many] for n in range(many)]
        return []

    def row(self, many, x, y, room=ROOM, told=True):
        """So many spots in rows of four from there, away from the border. What is taken is left out, but for a first one that somebody told"""
        across, back, step = (-1 if x > self.width * TILE / 2 else 1), (-1 if y > self.height * TILE / 2 else 1), 2 * room + GAP
        every = [(round(x + across * step * (n % 4), 2), round(y + back * step * (n // 4), 2)) for n in range(4 * many + 40)]
        spots = [spot for n, spot in enumerate(every) if told and not n or self.free(*spot, room)][:many]
        return spots + [spot for spot in every if spot not in spots][:many - len(spots)]

    def fill(self, spots, room, people=False):
        """Something stands at these spots now, and needs so much room around its middle"""
        self.people += spots if people else []
        self.things += [(x, y, 0, (0.1 - room, 0.1 - room, room - 0.1, room - 0.1)) for x, y in spots]

    def some_floor(self, x, y):
        """Whether one can stand somewhere in a tile: else it is wall through and through, and water or a lamp there would show behind the walls"""
        return any(self.stands((x + a) * TILE, (y + b) * TILE) is not False for a in IN_TILE for b in IN_TILE)

    def somewhere(self, many, room=ROOM, within=()):
        """So many spots for those of whom nobody said where: together on open floor, as near to the middle of the area as there is some. In a house or a cave the middle itself is
        often a wall. within: tiles, only there and as near to their middle. No more spots than there is floor for: nothing stands in a wall, or one thing in another"""
        wide, deep, step = self.width * TILE, self.height * TILE, max(2 * room + GAP, 0 if within else max(self.width, self.height) * TILE / 60)
        middle = tuple((sum(v) / len(within) + 0.5) * TILE for v in zip(*within)) if within else (wide / 2, deep / 2)
        at = lambda a, b: (round(middle[0] + a * step, 2), round(middle[1] + b * step, 2))
        inside = lambda x, y: 1 < x < wide - 1 and 1 < y < deep - 1 and (not within or (int(x // TILE), int(y // TILE)) in within)
        free = functools.cache(lambda a, b: inside(*at(a, b)) and self.free(*at(a, b), room))
        beside = lambda a, b: [(a + i, b + k) for i in (-1, 0, 1) for k in (-1, 0, 1) if (i or k) and free(a + i, b + k)]
        far = range(-int(max(wide, deep) / 2 / step) - 1, int(max(wide, deep) / 2 / step) + 2)
        open_, most = None, -1
        for spot in sorted(((a, b) for a in far for b in far), key=lambda one: one[0] ** 2 + one[1] ** 2):
            if free(*spot) and (air := len(beside(*spot))) > most:
                open_, most = spot, air
            if most == 8:
                break
        found, seen = [open_] if open_ else [], {open_}
        for spot in found:  # from one to the next, so that they stay in one room
            if len(found) >= many:
                break
            more = [one for one in beside(*spot) if one not in seen]
            seen.update(more)
            found += more
        if within and len(found) < many:  # a thing in its middle parts the floor
            found += [spot for spot in sorted(((a, b) for a in far for b in far if inside(*at(a, b))), key=lambda one: one[0] ** 2 + one[1] ** 2) if spot not in seen and free(*spot)]
        spots = [at(*spot) for spot in found[:many]]
        return spots if within or len(spots) == many else spots + self.wherever(many - len(spots), room, spots, middle)

    def wherever(self, many, room, taken, middle):
        """More of them, in short steps: a corner that the wide ones of somewhere() went past"""
        step, out = max(0.5, max(self.width, self.height) * TILE / 120), []
        every = [(round(a * step, 2), round(b * step, 2)) for a in range(int(self.width * TILE / step) + 1) for b in range(int(self.height * TILE / step) + 1)]
        for spot in sorted(every, key=lambda one: math.dist(one, middle)):
            if len(out) == many:
                break
            if all(math.dist(spot, other) >= 2 * room - 0.1 for other in (*taken, *out)) and self.free(*spot, room):
                out.append(spot)
        return out

    def bare(self):
        """Whether there is no floor at all: a new area inside is all wall until it gets rooms"""
        grounds = [floor(self.set.models.get(number, ""), self.haks) for number in {number for number, _ in self.tiles}]
        return all(ground is not None and not any(free for _, free in ground) for ground in grounds)

    def nearest(self, x, y, reach=15):
        """The closest spot where a creature can stand: (x, y) itself if it can, or None if there is none near."""
        if self.stands(x, y) is not False:
            return x, y
        for far in range(1, reach * 2 + 1):
            for step in range(8 + 2 * far):
                angle = 2 * math.pi * step / (8 + 2 * far)
                spot = round(x + far / 2 * math.cos(angle), 2), round(y + far / 2 * math.sin(angle), 2)
                if self.stands(*spot):
                    return spot
        return None

    def open_for(self, x, y, way, most):
        """So many meters of open ground lie before somebody who looks that way, in degrees counterclockwise from north"""
        turn = math.radians(way)
        return next((far for far in range(1, most) if self.up(x - far * math.sin(turn), y + far * math.cos(turn), free=True) is None), most)

    def look_out(self, x, y, way=None):
        """Of somebody who stands at a spot, or as near to it as one can: (x, y, height, the way they look to in degrees counterclockwise from north). way: None takes
        the one with most ground before them, and first of all with room behind them, or the camera has a rock before it"""
        if not (found := self.nearest(x, y)):
            raise ValueError(f"Nobody can stand near {x:g}, {y:g}")
        x, y = found
        if way is None:
            way = max(range(0, 360, 45), key=lambda way: self.open_for(x, y, way, 30) + 6 * self.open_for(x, y, way + 180, CAMERA))
        return round(x, 2), round(y, 2), round(self.up(x, y) or 0, 2), way % 360

    def look_at(self, x, y, facing=None, room=0.0):
        """The same for somebody who looks at what is there, from a few meters away. facing: of a doorway, to stand straight before it. room: as far as the thing itself reaches"""
        spots = []
        for far, way in itertools.product(range(4, 12), range(0, 360, 15)):
            a, b = (x + (room + far) * math.sin(math.radians(way)), y - (room + far) * math.cos(math.radians(way)))
            if self.up(a, b, free=True) is not None:
                aslant = abs((way - facing + 90) % 180 - 90) / 4 if facing is not None else 0
                spots.append((6 * self.open_for(a, b, way + 180, CAMERA) + 4 * self.open_for(a, b, way, far) - 3 * abs(far - 7) - aslant, -way, a, b))
        return self.look_out(*max(spots)[2:], -max(spots)[1]) if spots else self.look_out(x, y)
