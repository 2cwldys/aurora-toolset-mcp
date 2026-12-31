"""Buildings in the difficult places of a tileset that exists: in the side of a cliff, against or inside a castle wall, half in the water, over a wall.

Such a building becomes a tile of its own: a copy of the tileset's cliff or wall tile with the building set into it. Its corners and edges stay what they
were, so it fits wherever the tile did. Here everything lies as in Blender: meters from the middle of the place, the low or open side to the front (-y)."""
import functools
import math
import re
from collections import Counter

from PIL import Image, ImageStat

import foreign
import gamemodels
import gamepictures
import glb
import modelbox
import modeltext
import stage
import tilebook
import tilemix
from land import turned
from shelf import bench
from terrain import TILE, found_file
from walk import height, inside, solid

TALL = 1.8  # m a person needs above the ground
SMALL = 6.0  # m: rocks, bushes and the like are not wider than this
PLANT = re.compile("leaf|tree|fol|bush|fern|flow|bark|shrub|rock|mush|root|branch|twig|vine|plant|weed|log|stump|ivy")
DOOR = 2.0, 3.0, 1.4  # m: the hole the game's door goes into: wide, high, deep
OVER = 0.3  # m: rails, a curb and a low step are walked over


# ---- which places there are -------------------------------------------------------------
class Place:
    """One kind of tile: name, the tiles that look like it, how often each was turned so that its front looks to -y"""
    def __init__(self, name, corners, edges):
        self.name, self.corners, self.edges, self.tiles = name, corners, edges, []


def places(tileset):
    """[Place] of a tileset, those with the most tiles first. Tiles of buildings don't count."""
    built = {n for ids in tileset.group_tiles for n in ids}
    usual, called = (tileset.usual["floor"] or tileset.usual["default"]).lower(), lambda name: tilebook.plain(tileset.called.get(name, name)).capitalize()
    found = {}
    for number, corners in tileset.tiles.items():
        if number in built:
            continue
        best = None
        for turns in range(4):  # what is high or strange goes to the back, a wall or road runs from left to right
            four, sides = turned(corners, turns), turned(tileset.edges[number], turns)
            low = min(h for _, h in four)
            four = [(t, h - low) for t, h in four]
            strange = [2 * h + (t != usual) for t, h in four]
            rank = strange[0] + strange[1] - strange[2] - strange[3], bool(sides[1]) + bool(sides[3]), strange[0], sides[0] != "", -turns
            if best is None or rank > best[0]:
                best = rank, turns, four, sides
        _, turns, four, sides = best
        if name := name_of(four, sides, usual, called):
            key = name, tuple(four), tuple(sides)
            found.setdefault(key, Place(name, four, sides)).tiles.append((number, turns))
    return sorted(found.values(), key=lambda p: (-len(p.tiles), p.name))


def name_of(corners, edges, usual, called):
    grounds, heights = [t for t, _ in corners], [h for _, h in corners]
    kinds, steps = list(dict.fromkeys(grounds)), set(heights)
    if len(kinds) > 2 or max(steps) > 1:
        return None
    form = lambda one: {1: " corner", 3: " inner corner"}.get(sum(one), "" if one[:2] == [True, True] or one[2:] == [True, True] else None if any(one) else "")
    words = []
    if len(kinds) == 2:
        other = next((k for k in kinds if k != usual), kinds[0])
        base = next(k for k in kinds if k != other)
        if (shape := form([t == other for t in grounds])) is None:
            return None
        words.append(f"{called(other)} beside {called(base)}{shape}")
    elif kinds[0] != usual:
        words.append(f"only {called(kinds[0])}")
    if len(steps) == 2:
        if (shape := form([h == 1 for h in heights])) is None:
            return None
        words.append(f"cliff{shape if len(kinds) == 1 or shape not in words[0] else ''}")
    for what in sorted({e for e in edges if e}):
        sides = [e == what for e in edges]
        words.append(called(what) + {1: " end", 3: " fork", 4: " crossing"}.get(sum(sides), "" if sides[0] == sides[2] else " bend"))
    return (", ".join(words) or f"open {called(usual)}") if words or len(steps) == 1 else None


def find(tileset, what):
    """-> (Place, number of the tile, quarter turns). what: a name or a part of it, or the number of a tile"""
    every = places(tileset)
    if str(what).strip().isdigit():
        for place in every:
            for number, turns in place.tiles:
                if number == int(what):
                    return place, number, turns
        raise ValueError(f"Tile {what} belongs to a building, or mixes more than two grounds or heights, so nothing can be set into it")
    words = set(re.findall(r"[a-z0-9]+", str(what).lower()))
    names = lambda p: set(re.findall(r"[a-z0-9]+", p.name.lower()))
    more = lambda p: len(set(re.findall(r"[a-z]+", re.sub(r"\bbeside \S+", "", p.name.lower()))) - words)  # its edge comes before the middle of it
    fits = sorted((more(p), n, p) for n, p in enumerate(every) if words <= names(p))
    if not fits:
        raise ValueError(f"{tileset.title} has no place called {what!r}. It has: {'; '.join(dict.fromkeys(p.name for p in every))}")
    place = fits[0][2]
    return place, *place.tiles[0]


# ---- the ground of a place ------------------------------------------------------------------
def around(spot, turns):
    """Quarter turns against the clock"""
    x, y, z = spot
    for _ in range(turns % 4):
        x, y = -y, x
    return x, y, z


class Ground:
    """The tiles of a place, wide x deep. front, behind: rows of open ground before it and after it"""
    def __init__(self, tileset, what, wide=1, front=0, behind=0):
        if not (1 <= wide <= 4 and 0 <= front <= 2 and 0 <= behind <= 2):
            raise ValueError("wide is 1 to 4 tiles, front and behind 0 to 2")
        self.set, self.haks = tileset, tileset.haks
        self.place, number, self.turns = find(tileset, what)
        corners = self.place.corners
        if wide > 1 and not (corners[0] == corners[1] and corners[2] == corners[3] and self.place.edges[1] == self.place.edges[3]):
            raise ValueError(f"{self.place.name} can't be repeated side by side. wide goes with straight places only.")
        if front and (corners[2] != corners[3] or self.place.edges[2]) or behind and (corners[0] != corners[1] or self.place.edges[0]):
            raise ValueError(f"{self.place.name} doesn't end in open ground on that side, so front or behind can't be used")
        self.wide, self.deep, self.tiles = wide, front + 1 + behind, []  # tiles: (column, row, its number, quarter turns it has against the others, m to raise it)
        same = [n for n, t in self.place.tiles if t == self.turns]
        for row in range(self.deep):
            for col in range(wide):
                if row == front:
                    self.tiles.append((col, row, number if wide == 1 else same[(same.index(number) + col) % len(same)], 0, 0.0, tileset.tiles[number]))
                else:
                    terrain, high = corners[2] if row < front else corners[0]
                    self.tiles.append((col, row, self.open(terrain), 0, high * tileset.step, [(terrain, high)] * 4))
        self.models = {spot[:2]: modeltext.read(found_file(f"{tileset.models[spot[2]]}.mdl", self.haks)[0]) for spot in self.tiles}
        self.walks = {spot[:2]: walk_node(tileset.models[spot[2]], self.haks) for spot in self.tiles}
        self.low = min(z for _, _, z in self.low_front())

    def open(self, terrain):
        from land import shape
        looks = self.set.shapes.get(shape([(terrain, 0)] * 4, ("",) * 4))
        if not looks:
            raise ValueError(f"There is no tile with only {terrain} on it, so front or behind can't be used here")
        return looks[0][0]

    def native(self, col, row):
        """Where a tile lies in the group as the tileset stores it: (column, row), each counted from the southwest"""
        x, y, _ = around(((col - (self.wide - 1) / 2), (row - (self.deep - 1) / 2), 0), -self.turns)
        wide, deep = (self.deep, self.wide) if self.turns % 2 else (self.wide, self.deep)
        return round(x + (wide - 1) / 2), round(y + (deep - 1) / 2)

    def out(self, col, row, up=0.0):
        """A function that brings a spot of a tile to its spot in the place"""
        dx, dy = (col - (self.wide - 1) / 2) * TILE, (row - (self.deep - 1) / 2) * TILE

        def go(spot):
            x, y, z = around(spot, self.turns)
            return x + dx, y + dy, z + up
        return go

    def back(self, col, row):
        dx, dy = (col - (self.wide - 1) / 2) * TILE, (row - (self.deep - 1) / 2) * TILE
        return lambda spot: around((spot[0] - dx, spot[1] - dy, spot[2]), -self.turns)

    def floor(self):
        """[(three corners, material)] of the walk map of the whole place"""
        return [([go(tuple(node.tables["verts"][int(c)])) for c in f[:3]], int(f[7])) for col, row, _, _, up, _ in self.tiles if (node := self.walks[col, row])
                for go in [self.out(col, row, up)] for f in node.tables["faces"]]

    def low_front(self):
        side = -self.deep * TILE / 2
        return [p for corners, _ in self.floor() for p in corners if p[1] < side + 0.01] or [(0, 0, 0.0)]

    def parts(self):
        """What is seen there, to draw it or for Blender"""
        out = []
        for col, row, number, _, up, _ in self.tiles:
            out += seen(modeltext.write(self.models[col, row]), self.haks, self.out(col, row, up), f"place_{col}_{row}")
        return out


def walk_node(model, haks):
    """The walk map of a tile, its corners where they lie in the tile. None if it has none"""
    try:
        text = found_file(f"{model}.wok", haks)[0].decode("latin1")
    except ValueError:
        return None
    if not (nodes := modeltext.nodes_of(text)) or "faces" not in nodes[-1].tables:
        return None
    node = nodes[-1]
    here, turn = node.place
    node.tables["verts"] = [[a + b for a, b in zip(gamemodels.rotated(tuple(map(float, v[:3])), turn), here)] for v in node.tables["verts"]]
    node.values = {}
    return node


def seen(model, haks, change=lambda p: p, name="", files=None):
    """The model of a tile as [Part] with its pictures"""
    out, groups = [], {}
    whole = modeltext.read(model)
    for node, way in whole.ways().items():
        if stage.is_seen(node) and node.tables.get("tverts"):
            spots, laid = [way(tuple(map(float, p[:3]))) for p in node.tables["verts"]], node.tables["tverts"]
            groups.setdefault((str((node.values.get("bitmap") or ["null"])[0]).lower(), tint_of(node)), []).extend(
                [(spots[int(v)], tuple(map(float, laid[int(t)][:2]))) for v, t in zip(f[:3], f[4:7])] for f in node.tables["faces"])
    for (picture, tint), faces in groups.items():
        material = glb.Material(f"game:{picture}", (*(v ** 2.2 for v in tint), 1), None, False)
        for ending in ("dds", "tga"):
            data = (files or {}).get(f"{picture}.{ending}")
            try:
                data = data or found_file(f"{picture}.{ending}", haks)[0]
            except ValueError:
                continue
            material.picture = gamepictures.read_picture(data, f".{ending}")
            break
        spots = [change(p) for face in faces for p, _ in face]
        numbers = [(n, n + 1, n + 2) for n in range(0, len(spots), 3)]
        out.append(glb.Part(material, spots, modelbox.normals_of(spots, numbers), [u for face in faces for _, u in face], numbers, name))
    return out


def tint_of(node):
    """The color a mesh is given beside its picture"""
    values = [min(1.0, max(0.0, float(v))) for v in node.values.get("diffuse", (1, 1, 1))[:3]]
    return tuple(round(v, 2) for v in values) if len(values) == 3 else (1.0, 1.0, 1.0)


@functools.lru_cache(maxsize=16)
def tints(tileset):
    """{picture: the color most of it has} on the buildings of a tileset"""
    found = {}
    for model in {tileset.models[n] for ids in tileset.group_tiles for n in ids if n in tileset.models}:
        try:
            data = found_file(f"{model}.mdl", tileset.haks)[0]
        except ValueError:
            continue
        if re.search(rb"_b\d{3}", model.encode()) or data[:4] != b"\0\0\0\0" and len(data) > 1_000_000:
            continue
        collect(modeltext.read(data).nodes, found)
    return {picture: colors.most_common(1)[0][0] for picture, colors in found.items()}


def collect(nodes, found):
    for node in nodes:
        if node.kind == "trimesh" and node.tables.get("faces"):
            size = 0.0
            spots = node.tables["verts"]
            for f in node.tables["faces"]:
                size += flat([tuple(map(float, spots[int(c)][:3])) for c in f[:3]])
            found.setdefault(str((node.values.get("bitmap") or [""])[0]).lower(), Counter())[tint_of(node)] += size
    return found


def measured(ground):
    """What somebody has to know to model a building for this place"""
    floor = ground.floor()
    if not floor:
        return "It has no walk map."
    wide, deep = ground.wide * TILE / 2, ground.deep * TILE / 2
    out = [f"The place is {2 * wide:g} m wide (x {-wide:g} to {wide:g}) and {2 * deep:g} m deep (y {-deep:g} to {deep:g}). The front is y {-deep:g}, z is up."]
    rows = []
    for x in dict.fromkeys((-wide + 0.5, -wide / 2, 0.0, wide / 2, wide - 0.5)):
        line = [(y, z) for n in range(int(4 * deep) + 1) if (z := height(floor, x, y := min(deep - 0.01, max(-deep + 0.01, -deep + n / 2)))) is not None]
        steep = [(a, b) for a, b in zip(line, line[1:]) if abs(b[1] - a[1]) > 0.6 * abs(b[0] - a[0])]
        if line:
            rows.append(f"  x {x:g}: front {line[0][1]:.2f} m high, back {line[-1][1]:.2f}" + (
                f", steep from y {steep[0][0][0]:.1f} (z {steep[0][0][1]:.1f}) to y {steep[-1][1][0]:.1f} (z {steep[-1][1][1]:.1f})" if steep else ", no steep face"))
    tops = [[p[:3] for p in (part.spots[n] for n in f)] for part in ground.parts() for f in part.faces]
    stands = []
    for n in range(int(4 * deep)):
        y, tall = -deep + 0.25 + n / 2, []
        for x in (-wide + 1, -wide / 2, 0.0, wide / 2, wide - 1):
            low, high = height(floor, x, y), height([(c, 0) for c in tops], x, y)
            if low is not None and high is not None and high > low + 1.5:
                tall.append(high)
        if len(tall) > 2:
            stands.append((y, max(tall)))
    if stands:
        rows.append(f"  A wall or the like stands from y {stands[0][0] - 0.25:.1f} to y {stands[-1][0] + 0.25:.1f}, up to z {max(z for _, z in stands):.1f}")
    walk = sum(area(c) for c, m in floor if m not in solid()) / max(1e-6, sum(area(c) for c, _ in floor))
    looks = Counter()
    for part in ground.parts():
        for f in part.faces:
            a, b, c = (part.spots[n] for n in f)
            looks[part.material.name] += math.dist((0, 0, 0), [(b[i - 2] - a[i - 2]) * (c[i - 1] - a[i - 1]) - (b[i - 1] - a[i - 1]) * (c[i - 2] - a[i - 2]) for i in range(3)]) / 2
    return "\n".join([*out, "Its ground, from left to right:", *rows, f"People can walk on {walk:.0%} of it.",
                      "Its pictures, to use as names of materials: " + ", ".join(f"{n} ({m:.0f} m2)" for n, m in looks.most_common(8))])


def area(corners):
    (ax, ay, *_), (bx, by, *_), (cx, cy, *_) = corners
    return abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2


# ---- cutting ----------------------------------------------------------------------------------
def divided(polygon, plane):
    """A flat piece on both sides of a plane (x, y, z, d): (what lies outside, where the sum is above d; what lies inside). Each corner is a row of
    numbers that begins with its spot, and the new corners get the numbers in between."""
    far = [sum(p * n for p, n in zip(corner, plane[:3])) - plane[3] for corner in polygon]
    if min(far) >= -1e-6:
        return polygon, []
    if max(far) <= 1e-6:
        return [], polygon
    outer, inner = [], []
    for n, (corner, d) in enumerate(zip(polygon, far)):
        other, e = polygon[(n + 1) % len(polygon)], far[(n + 1) % len(polygon)]
        if d >= -1e-6:
            outer.append(corner)
        if d <= 1e-6:
            inner.append(corner)
        if d > 1e-6 and e < -1e-6 or d < -1e-6 and e > 1e-6:
            first, second, a, b = (corner, other, d, e) if tuple(corner[:3]) < tuple(other[:3]) else (other, corner, e, d)  # both neighbors get the same spot
            t = a / (a - b)
            new = tuple(p + t * (q - p) for p, q in zip(first, second))
            outer.append(new)
            inner.append(new)
    return outer if len(outer) > 2 else [], inner if len(inner) > 2 else []


def without(polygon, planes):
    """-> ([pieces outside of a body with these sides], the piece inside or [])"""
    out = []
    for plane in planes:
        outer, polygon = divided(polygon, plane)
        if outer:
            out.append(outer)
        if not polygon:
            break
    return out, polygon


def sides(outline):
    """The upright planes around a polygon that runs against the clock"""
    out = []
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        long = math.hypot(bx - ax, by - ay)
        if long > 1e-6:
            nx, ny = (by - ay) / long, -(bx - ax) / long
            out.append((nx, ny, 0.0, nx * ax + ny * ay))
    return out


def body(part):
    """The planes around an object that marks what to cut away. It must bulge outwards everywhere, as a box does."""
    middle = [sum(p[i] for p in part.spots) / len(part.spots) for i in range(3)]
    planes = {}
    for f in part.faces:
        a, b, c = (part.spots[n] for n in f)
        n = glb.unit([(b[i - 2] - a[i - 2]) * (c[i - 1] - a[i - 1]) - (b[i - 1] - a[i - 1]) * (c[i - 2] - a[i - 2]) for i in range(3)])
        if n == (0.0, 0.0, 0.0):
            continue
        d = sum(p * q for p, q in zip(n, a))
        if sum(p * q for p, q in zip(n, middle)) > d:
            n, d = tuple(-v for v in n), -d
        planes[tuple(round(v, 3) for v in (*n, d))] = (*n, d)
    if any(sum(p * q for p, q in zip(plane, spot)) - plane[3] > 0.02 for plane in planes.values() for spot in part.spots):
        raise ValueError(f"{part.name} has dents or holes. What marks a cut must be a box or another body that bulges outwards; use several for other forms.")
    return list(planes.values())


def cut(node, out, planes, taken=None):
    """Takes what lies inside a body away from a mesh. out: brings its spots into the place. -> m2 that went. taken: a list that gets the pieces"""
    if node.kind not in ("trimesh", "danglymesh", "animmesh") or "faces" not in node.tables:
        return 0
    spots, laid = node.tables["verts"], node.tables.get("tverts", [])
    there = [out(tuple(map(float, p[:3]))) for p in spots]
    keep, gone, known = [], 0, {}
    colors = node.tables.get("colors")
    whole = node.kind != "trimesh"  # what waves or flows keeps its corners: only whole faces can go
    for f in node.tables["faces"]:
        rows = [(*there[int(v)], *map(float, spots[int(v)][:3]), *(map(float, laid[int(t)][:2]) if laid else (0, 0)), *(map(float, colors[int(v)][:3]) if colors else ()))
                for v, t in zip(f[:3], f[4:7])]
        pieces, inner = without(rows, planes)
        if not inner or whole and pieces:
            keep.append(f)
            continue
        gone += flat(inner)
        if taken is not None:
            taken.append([row[:3] for row in inner])
        for piece in pieces:
            numbers = []
            for row in piece:
                key = tuple(round(v, 5) for v in row[3:])
                if key not in known:
                    known[key] = len(spots), len(laid)
                    spots.append(list(row[3:6]))
                    if laid:
                        laid.append([*row[6:8], 0])
                    if colors:
                        colors.append(list(row[8:11]))
                numbers.append(known[key])
            for b, c in zip(numbers[1:], numbers[2:]):
                a = numbers[0]
                if len({a[0], b[0], c[0]}) == 3:
                    keep.append([a[0], b[0], c[0], f[3], *((a[1], b[1], c[1]) if laid else (0, 0, 0)), f[7]])
    node.tables["faces"] = keep
    return gone


def flat(polygon):
    total = [0.0, 0.0, 0.0]
    a = polygon[0]
    for b, c in zip(polygon[1:], polygon[2:]):
        for i in range(3):
            total[i] += (b[i - 2] - a[i - 2]) * (c[i - 1] - a[i - 1]) - (b[i - 1] - a[i - 1]) * (c[i - 2] - a[i - 2])
    return math.hypot(*total) / 2


def tidy(node):
    """Corners that no face uses any more go"""
    for table, places_ in (("verts", (0, 1, 2)), ("tverts", (4, 5, 6))):
        if table not in node.tables:
            continue
        used = sorted({int(f[i]) for f in node.tables["faces"] for i in places_})
        new = {old: n for n, old in enumerate(used)}
        for f in node.tables["faces"]:
            for i in places_:
                f[i] = new[int(f[i])]
        if table == "verts" and "colors" in node.tables:
            node.tables["colors"] = [node.tables["colors"][n] for n in used]
        node.tables[table] = [node.tables[table][n] for n in used]


def share(part, low_x, high_x, low_y, high_y):
    """The part of a building that lies over one tile"""
    new = glb.Part(part.material, [], [], [], [], part.name)
    for f in part.faces:
        piece = [(*part.spots[n], *part.normals[n], *part.laid[n]) for n in f]
        for plane in ((-1, 0, 0, -low_x), (1, 0, 0, high_x), (0, -1, 0, -low_y), (0, 1, 0, high_y)):
            if piece and abs(plane[3]) < 1e6:
                piece = divided(piece, plane)[1]
        if piece:
            at = len(new.spots)
            new.spots += [p[:3] for p in piece]
            new.normals += [glb.unit(p[3:6]) for p in piece]
            new.laid += [p[6:8] for p in piece]
            new.faces += [(at, at + n, at + n + 1) for n in range(1, len(piece) - 1)]
    return new


# ---- the walk map of the new tile ------------------------------------------------------------------
def standing(parts, z):
    """[outline] of what is in the way of somebody who stands at height z"""
    out = []
    for part in parts:
        new = glb.Part(part.material, [], [], [], [])
        for f in part.faces:
            piece = [part.spots[n] for n in f]
            for plane in ((0, 0, -1, -(z + OVER)), (0, 0, 1, z + TALL)):
                piece = piece and divided(piece, plane)[1]
            if piece:
                at = len(new.spots)
                new.spots += [(x, y, h - z) for x, y, h in piece]
                new.faces += [(at, at + n, at + n + 1) for n in range(1, len(piece) - 1)]
        if new.faces:
            out.append(new)
    return modelbox.feet(out, TALL + 1) if out else []


KINDS = {"dirt": 1, "grass": 3, "stone": 4, "wood": 5, "water": 6, "carpet": 9, "metal": 10, "puddles": 11, "swamp": 12, "mud": 13, "leaves": 14, "snow": 19, "sand": 20}


def walked(floor, parts, paths, blocks):
    """The walk map of a place with a building in it: [(polygon, material)]. paths: objects people walk on; blocks: objects nobody gets through"""
    at_height, out = {}, []
    closed = [modelbox.hull([p[:2] for p in b.spots]) for b in blocks]
    for corners, kind in floor:
        pieces = [[tuple(p) for p in corners]]
        if kind not in solid():
            z = round(sum(p[2] for p in corners) / 3 * 4) / 4
            if z not in at_height:
                at_height[z] = standing(parts, z)
            for outline in [*at_height[z], *closed]:
                left = []
                for piece in pieces:
                    outer, inner = without(piece, sides(outline))
                    left += outer
                    if inner:
                        out.append((inner, 7))
                pieces = left
        out += [(piece, kind) for piece in pieces]
    for path in paths:
        kind = next((n for word, n in KINDS.items() if word in path.name.lower()), KINDS["stone"])
        for f in path.faces:
            corners = [path.spots[n] for n in f]
            (ax, ay, _), (bx, by, _), (cx, cy, _) = corners
            if (bx - ax) * (cy - ay) - (cx - ax) * (by - ay) < 1e-6:  # it faces down or stands upright
                continue
            out = [(piece, old) for polygon, old in out for piece in without(polygon, sides([p[:2] for p in corners]))[0]]
        out += [([path.spots[n] for n in f], kind) for f in path.faces if upward(path, f)]
    return mended(out, paths)


def parted(pieces, xs, ys):
    """The same, cut where a new tile begins: each tile has a walk map of its own, and the toolset stumbles over one that reaches beyond its tile"""
    for plane in [*((1, 0, 0, x) for x in xs), *((0, 1, 0, y) for y in ys)]:
        pieces = [(piece, kind) for polygon, kind in pieces for piece in divided(polygon, plane) if piece]
    return pieces


def upward(part, f):
    (ax, ay, _), (bx, by, _), (cx, cy, _) = (part.spots[n] for n in f)
    return (bx - ax) * (cy - ay) - (cx - ax) * (by - ay) > 1e-6


def mended(polygons, paths=()):
    """Pieces that touch get the same corners along their common edge, so that whoever walks gets from one to the next. Up to 0.4 m of height between a
    path and the ground beside it is closed."""
    spots, on_path = {}, set()

    def one(p, path=False):
        cx, cy = round(p[0] / 0.02), round(p[1] / 0.02)
        for dx in (0, -1, 1):
            for dy in (0, -1, 1):
                for known in spots.get((cx + dx, cy + dy), ()):
                    if math.dist(known[:2], p[:2]) < 0.02 and abs(known[2] - p[2]) < (0.4 if known in on_path else 0.02):
                        return known
        spots.setdefault((cx, cy), []).append(p := tuple(p))
        if path:
            on_path.add(p)
        return p
    for path in paths:
        for p in path.spots:
            one(p, True)
    joined = [([one(p) for p in polygon], kind) for polygon, kind in polygons]
    every, grid = {p for polygon, _ in joined for p in polygon}, {}
    for p in every:
        grid.setdefault((math.floor(p[0]), math.floor(p[1])), []).append(p)
    out = []
    for polygon, kind in joined:
        polygon = [p for n, p in enumerate(polygon) if p != polygon[n - 1]]
        if len(polygon) < 3 or area_of(polygon) < 1e-5:
            continue
        full = []
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            full.append(a)
            long, between = math.dist(a[:2], b[:2]), []
            for cx in range(math.floor(min(a[0], b[0]) - 0.05), math.floor(max(a[0], b[0]) + 0.05) + 1):
                for cy in range(math.floor(min(a[1], b[1]) - 0.05), math.floor(max(a[1], b[1]) + 0.05) + 1):
                    for p in grid.get((cx, cy), ()):
                        if p in (a, b) or long < 1e-6:
                            continue
                        t = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / long ** 2
                        off = abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / long
                        if 1e-4 < t < 1 - 1e-4 and off < 0.01 and abs(a[2] + t * (b[2] - a[2]) - p[2]) < (0.4 if on_path & {a, b, p} else 0.05):
                            between.append((t, p))
            full += [p for _, p in sorted(between)]
        out.append((full, kind))
    return out


def area_of(polygon):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:] + polygon[:1]))) / 2


def triangles(polygon):
    """Of a piece that bulges outwards and may have corners along its edges: none of them without a surface"""
    if len(polygon) == 3:
        return [tuple(polygon)]
    out, left = [], list(polygon)
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    way = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:] + polygon[:1])) > 0 else -1
    while len(left) > 3:
        best = None
        for n in range(len(left)):
            a, b, c = left[n - 1], left[n], left[(n + 1) % len(left)]
            size = way * turn(a, b, c)
            rest = [left[k] for k in range(len(left)) if k != n]
            if size > 1e-7 and abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(rest, rest[1:] + rest[:1]))) > 1e-7:
                shape = size / max(math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2]), math.dist(c[:2], a[:2])) ** 2
                if best is None or shape > best[0]:
                    best = shape, n, (a, b, c)
        if best is None:
            break
        out.append(best[2])
        left.pop(best[1])
    return out + ([tuple(left)] if len(left) == 3 and abs(turn(*left)) > 1e-7 else [])


def reached(floor, x, y, wide, deep):
    """Whether somebody who stands there gets to the edge of the place. floor: [(three corners, material)]"""
    key = lambda p: (round(p[0], 2), round(p[1], 2), round(p[2], 1))
    free = [[key(p) for p in corners] for corners, kind in floor if kind not in solid()]
    start = [n for n, c in enumerate(free) if inside((x, y), [p[:2] for p in c])]
    beside = {}
    for n, c in enumerate(free):
        for a, b in zip(c, c[1:] + c[:1]):
            beside.setdefault(frozenset((a, b)), []).append(n)
    seen_, todo = set(start), list(start)
    while todo:
        c = free[todo.pop()]
        if any(abs(abs(p[0]) - wide) < 0.02 or abs(abs(p[1]) - deep) < 0.02 for p in c):
            return True
        for a, b in zip(c, c[1:] + c[:1]):
            for n in beside[frozenset((a, b))]:
                if n not in seen_:
                    seen_.add(n)
                    todo.append(n)
    return False


# ---- setting a building into it ----------------------------------------------------------------------
HELPERS = ("place_", "door", "cut", "walk", "block")
FACES = {"front": 270, "right": 0, "back": 90, "left": 180}  # which way it looks, in degrees


def doors_of(wanted, marks, parts):
    """[(x, y, z, the way it looks in degrees)] from what was asked for, and from objects called door"""
    out, faces = [], solid_faces([p.spots[n] for n in f] for p in parts for f in p.faces) if marks else []
    low, high = glb.box(parts)
    middle = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
    for mark in marks:
        (ax, ay, az), (bx, by, _) = glb.box([mark])
        x, y = (ax + bx) / 2, (ay + by) / 2
        looks = (270 if y <= middle[1] else 90) if bx - ax >= by - ay else 0 if x >= middle[0] else 180
        there, back = (sees(x, y, az, way, faces) for way in (looks, looks + 180))
        if back > 1.5 * there:  # its dark hole ends soon behind it, and before it one sees far, also from the depth of a tunnel
            looks = (looks + 180) % 360
        for word, way in FACES.items():
            looks = way if word in mark.name.lower() else looks
        out.append((x, y, az, looks))
    for door in wanted or ():
        looks = door.get("looks", "front")
        out.append((float(door["x"]), float(door["y"]), float(door.get("z", 0)), FACES[looks] if looks in FACES else float(looks)))
    return out


def sees(x, y, z, looks, faces):
    """How far one sees out of a doorway in one direction: meters in the middle, at most 12"""
    a = math.radians(looks)
    way = math.cos(a), math.sin(a), 0.0
    far = sorted(min(12.0, (met((x - s * way[1] + 0.05 * way[0], y + s * way[0] + 0.05 * way[1], z + up), way, faces) or (12.0,))[0]) for s in (-0.6, 0, 0.6) for up in (0.5, 1.5, 2.5))
    return far[len(far) // 2]


def recess(x, y, z, looks):
    """The body of the hole behind a door: what is of the tile in there goes. It reaches a little into the walls and the floor, so that nothing shows"""
    a = math.radians(looks)
    ax, ay = math.cos(a), math.sin(a)
    return [(ax, ay, 0, ax * x + ay * y + 0.3), (-ax, -ay, 0, -(ax * x + ay * y) + DOOR[2] + 0.05), (-ay, ax, 0, -ay * x + ax * y + DOOR[0] / 2 + 0.03),
            (ay, -ax, 0, ay * x - ax * y + DOOR[0] / 2 + 0.03), (0, 0, 1, z + DOOR[1] + 0.03), (0, 0, -1, -(z + 0.015))]


def footing(parts, floor, picture, scale, haks):
    """A foundation below the walls where the ground falls away. -> (Part or None, [(x, y, how far it hung in the air)])"""
    low = glb.box(parts)[0][2]
    outlines = modelbox.feet([p.moved(lambda q: (q[0], q[1], q[2] - low)) for p in parts], 1.0)
    spots, normals, laid, faces, hung = [], [], [], [], []
    for outline in outlines:
        long = 0.0
        for a, b in zip(outline, outline[1:] + outline[:1]):
            size = math.dist(a, b)
            steps = max(1, math.ceil(size / 0.5))
            for n in range(steps):
                ends = [tuple(p + (n + k) / steps * (q - p) for p, q in zip(a, b)) for k in (0, 1)]
                under = [h if (h := height(floor, *e)) is not None else low for e in ends]
                if (gap := low - min(under)) > 0.05:
                    hung.append((*ends[0], gap))
                    at = len(spots)
                    normal = ((b[1] - a[1]) / size, -(b[0] - a[0]) / size, 0.0)
                    for (x, y), ground, along in zip(ends, under, (long + size * n / steps, long + size * (n + 1) / steps)):
                        for z in (low + 0.02, min(low, ground) - 0.5):
                            spots.append((x, y, z))
                            normals.append(normal)
                            laid.append((along / scale, z / scale))
                    faces += [(at, at + 1, at + 3), (at, at + 3, at + 2)]
            long += size
    if not faces:
        return None, []
    material = glb.Material(f"game:{picture}", (1, 1, 1, 1), gamepictures.read_picture(*game_picture(picture, haks)), False)
    material.of_game = picture
    return glb.Part(material, spots, normals, laid, faces, "foundation"), hung


def game_picture(name, haks):
    for ending in ("dds", "tga"):
        try:
            return found_file(f"{name}.{ending}", haks)[0], f".{ending}"
        except ValueError:
            pass
    raise ValueError(f"There is no picture {name}")


def loose(node, out):
    """Whether it is a plant, a rock or a small thing that can go without leaving a hole. -> its corners in the place, or None"""
    if node.kind not in ("trimesh", "danglymesh") or not node.tables.get("faces"):
        return None
    spots = [out(tuple(map(float, p[:3]))) for p in node.tables["verts"]]
    low, high = [min(p[i] for p in spots) for i in range(3)], [max(p[i] for p in spots) for i in range(3)]
    wide = max(high[0] - low[0], high[1] - low[1])
    picture = str((node.values.get("bitmap") or [""])[0]).lower()
    if wide > (0.95 * TILE if re.search("tree|fol|bark", picture) else SMALL) or high[2] - low[2] < 0.05:
        return None  # a piece of the ground or of a wall, or a flat spot on it
    return spots if PLANT.search(picture) or max(wide, high[2] - low[2]) < 1.2 else None


def tall(way, node):
    """Whether it is high enough to hide a hole in the wall behind it"""
    heights = [way(tuple(map(float, p[:3])))[2] for p in node.tables["verts"]]
    return max(heights) - min(heights) > 0.6


def before(spot, door):
    """Whether something is in front of a door"""
    x, y, z, looks = door
    a = math.radians(looks)
    dx, dy = spot[0] - x, spot[1] - y
    return -0.2 < dx * math.cos(a) + dy * math.sin(a) < 1.6 and abs(dy * math.cos(a) - dx * math.sin(a)) < 1.2 and z + 0.15 < spot[2] < z + 3


def in_the_way(things, parts, doors):
    """Which of these plants and rocks {node: its corners} stand before a door or stick out of the building. A tree goes as a whole: its trunk and its crown"""
    outlines, out = {}, set()

    def within(spot):
        z = round(spot[2] * 2) / 2
        if z not in outlines:
            outlines[z] = standing(parts, z - 1)
        return any(inside(spot[:2], outline) for outline in outlines[z])
    picture = {node: str((node.values.get("bitmap") or [""])[0]).lower() for node in things}
    middle = {node: [sum(p[i] for p in spots) / len(spots) for i in (0, 1)] for node, spots in things.items()}
    trunks = [node for node in things if re.search("bark|trunk", picture[node])]
    whole = {}
    for node in things:
        near = min(trunks, key=lambda t: math.dist(middle[t], middle[node]), default=None) if re.search("tree|fol|leaf|branch|bark|trunk", picture[node]) else None
        whole.setdefault(near if near and math.dist(middle[near], middle[node]) < 3 else node, []).append(node)
    for some in whole.values():
        for node in some:
            if any(before(p, d) for p in things[node] for d in doors) or 0.15 <= sum(map(within, things[node])) / len(things[node]) < 1:
                out.update(some)
                break
    return out


def freed(floor, gone):
    """The walk map without the small spots nobody could walk on, because something stood there that is gone now. gone: [corners of each]"""
    boxes = [(min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s)) for s in gone]
    key = lambda p: (round(p[0], 2), round(p[1], 2), round(p[2], 1))
    shut = {n: [key(p) for p in c] for n, (c, kind) in enumerate(floor) if kind in solid()}
    at, usual = {}, Counter(kind for c, kind in floor if kind not in solid())
    for n, corners in shut.items():
        for p in corners:
            at.setdefault(p, []).append(n)
    out, seen_ = list(floor), set()
    for first in shut:
        if first in seen_:
            continue
        patch, todo = {first}, [first]
        while todo:
            for p in shut[todo.pop()]:
                for n in at[p]:
                    if n not in patch:
                        patch.add(n)
                        todo.append(n)
        seen_ |= patch
        spots = [p for n in patch for p in floor[n][0]]
        x, y = (sum(p[i] for p in spots) / len(spots) for i in (0, 1))
        if usual and sum(area(floor[n][0]) for n in patch) < 4 and any(a <= x <= c and b <= y <= d for a, b, c, d in boxes):
            for n in patch:
                out[n] = floor[n][0], usual.most_common(1)[0][0]
    return out


def named(model, new):
    """The same model under another name, with all that is called like it"""
    old = model.name.lower()
    change = lambda name: new + name[len(old):] if name and name.lower().startswith(old) else name
    for node in [*model.nodes, *(n for move in model.moves for n in move.nodes)]:
        node.name, node.parent = change(node.name), change(node.parent)
    for move in model.moves:
        move.root = change(move.root)
    model.name = new
    return model


def raised(model, up):
    root = model.nodes[0].name.lower()
    for node in model.nodes:
        if up and (node.parent or "").lower() == root:
            x, y, z = node.place[0]
            node.values["position"] = [x, y, z + up]
    for move in model.moves:
        for node in move.nodes:
            if up and (node.parent or "").lower() == root and "positionkey" in node.tables:
                node.tables["positionkey"] = [[t, x, y, z + up] for t, x, y, z in node.tables["positionkey"]]


def map_picture(tileset, number, parts, back, haks):
    """The tile on the map, with the building seen from above in its own color"""
    try:
        page = gamepictures.read_picture(found_file(f"{tileset.icons[number]}.tga", haks)[0], ".tga").convert("RGB")
    except (ValueError, OSError):
        page = Image.new("RGB", (32, 32), (70, 80, 50))
    size, high = page.width, {}
    for part in parts:
        color = [sum(band) / len(band) for band in zip(*part.material.image(64).convert("RGB").resize((4, 4)).get_flattened_data())]
        for f in part.faces:
            corners = [back(part.spots[n]) for n in f]
            (x0, y0), (x1, y1) = ((min(c[i] for c in corners) for i in (0, 1)), (max(c[i] for c in corners) for i in (0, 1)))
            for px in range(max(0, int((x0 / TILE + 0.5) * size)), min(size - 1, int((x1 / TILE + 0.5) * size)) + 1):
                for py in range(max(0, int((y0 / TILE + 0.5) * size)), min(size - 1, int((y1 / TILE + 0.5) * size)) + 1):
                    x, y = ((px + 0.5) / size - 0.5) * TILE, ((py + 0.5) / size - 0.5) * TILE
                    z = height([(corners, 0)], x, y)
                    if z is not None and z > high.get((px, py), (-99,))[0]:
                        high[px, py] = z, color
    for (px, py), (z, color) in high.items():
        beside = high.get((px - 1, py + 1), (z - 1,))[0]
        light = 0.75 if z > beside + 0.2 else 0.6
        page.putpixel((px, size - 1 - py), tuple(min(255, round(v * light)) for v in color))
    return modelbox.tga(page.convert("RGBA"))


def land_around(floor, wide, deep):
    """The land goes on around the place, so nobody looks under its ground from the side: triangles from the ground at its edge downwards"""
    out, step = [], 1.0
    for a, b in (((-wide, -deep), (wide, -deep)), ((wide, -deep), (wide, deep)), ((wide, deep), (-wide, deep)), ((-wide, deep), (-wide, -deep))):
        many = max(1, round(math.dist(a, b) / step))
        spots = [tuple(p + (q - p) * n / many for p, q in zip(a, b)) for n in range(many + 1)]
        heights = [height(floor, x * 0.995, y * 0.995) for x, y in spots]
        for (p, h), (q, k) in zip(zip(spots, heights), list(zip(spots, heights))[1:]):
            if h is not None and k is not None:
                one, two, three, four = (*p, h), (*q, k), (*q, -20.0), (*p, -20.0)
                out += [(one, two, three), (one, three, four)]
    return out


def tones(ground):
    """The mean colors of what is around the building: rock, ground and the houses of the tileset"""
    out = [ImageStat.Stat(p.material.picture.convert("RGB")).mean for p in ground.parts() if p.material.picture and p.material.picture.getchannel("A").getextrema()[0] > 200]
    return out + [m[1] for some in tilemix.wardrobe(ground.set).values() for m in some]


def build(base_name, name, what, path, wide=1, front=0, behind=0, at=(0, 0, 0), turn=0, doors=None, foundation=None, keep_all=False, code=None, title=None, haks=(), repair=True):
    """-> ({file: bytes} for a hak, [what to say], code of the tileset, a picture)"""
    label = re.sub(r"[^\x20-\x7e]", " ", name).strip()
    if not label:
        raise ValueError("The building needs a name")
    parts_, notes, files, code, base, same = tilemix.begun(base_name, code, title, haks)
    ground = Ground(base, what, wide, front, behind)
    a = math.radians(turn)
    move = lambda p: (p[0] * math.cos(a) - p[1] * math.sin(a) + at[0], p[0] * math.sin(a) + p[1] * math.cos(a) + at[1], p[2] + at[2])
    spin = lambda n: (n[0] * math.cos(a) - n[1] * math.sin(a), n[0] * math.sin(a) + n[1] * math.cos(a), n[2])
    if str(path).lower().endswith((".glb", ".gltf", *foreign.ENDS)):
        every = modelbox.read(path)
        notes += foreign.told(path) + foreign.painted(path, every)
        every = [p.moved(move, spin) for p in every]
    else:  # a model of the game
        every = [p.moved(move, spin) for p in modelbox.of_game(str(path).lower().removesuffix(".mdl"))]
        if not every:
            raise modelbox.not_there(path)
        for p in every:
            p.material.of_game = p.material.name
    helps = {word: [p for p in every if p.name.lower().startswith(word)] for word in HELPERS}
    own = [p for p in every if not p.name.lower().startswith(HELPERS)]
    if not own:
        raise ValueError("There is no building in the file: every object is called " + ", ".join(HELPERS))
    wide_m, deep_m = ground.wide * TILE / 2, ground.deep * TILE / 2
    low, high = glb.box(own)
    over = max(-wide_m - low[0], high[0] - wide_m, -deep_m - low[1], high[1] - deep_m)
    if over > 0.05:
        raise ValueError(f"The building reaches {over:.1f} m over the edge of its place, which is x {-wide_m:g} to {wide_m:g}, y {-deep_m:g} to {deep_m:g}. "
                         "Move it with at, make it smaller, or take a wider place.")
    floor = ground.floor()
    openings = doors_of(doors, helps["door"], own)
    # what hangs in the air gets a foundation
    if foundation is not False:
        stone = foundation if isinstance(foundation, str) else None
        if not stone:
            rows = tilemix.wardrobe(base).get("stone") or tilemix.wardrobe(base).get("brick")
            stone = max(rows, key=lambda m: m[3])[0] if rows else Counter({p.material.name[5:]: len(p.faces) for p in ground.parts()}).most_common(1)[0][0]
        base_part, hung = footing(own, floor, stone.lower(), 3.3, haks)
        if base_part:
            own.append(base_part)
            deepest = max(h for *_, h in hung)
            notes.append(f"The ground falls up to {deepest:.1f} m away under its walls: a foundation of {stone} goes down to it.")
    new = {(col, row): modeltext.read(modeltext.write(model)) for (col, row), model in ground.models.items()}
    bodies = [body(p) for p in helps["cut"]] + [recess(*d) for d in openings]
    gone, removed, stood = 0.0, [], []
    ways = {node: lambda p, way=way, out=ground.out(col, row, up): out(way(p)) for col, row, *_, up, _ in ground.tiles for node, way in new[col, row].ways().items()}
    seen_ones = [n for n in ways if stage.is_seen(n)]
    laid = lambda node: [[ways[node](tuple(map(float, node.tables["verts"][int(c)][:3]))) for c in f[:3]] for f in node.tables.get("faces") or ()]
    if not keep_all:
        stands = in_the_way({n: spots for n, way in ways.items() if (spots := loose(n, way))}, own, openings)
        rest = [t for node in seen_ones if node not in stands for t in laid(node)] + [[p.spots[n] for n in f] for p in own for f in p.faces]
        for node in stands:
            if tall(ways[node], node) and seen_through(laid(node), rest, floor, wide_m, deep_m, 12):
                continue  # a pillar of the wall itself, with nothing behind it: only what is in the way of an opening is cut out of it
            stood.append([ways[node](tuple(map(float, p[:3]))) for p in node.tables["verts"]])
            node.tables["faces"] = []
            removed.append(str((node.values.get("bitmap") or ["?"])[0]).lower())
    holes = []
    for node, way in ways.items():
        for planes in bodies:
            gone += cut(node, way, planes, holes)
    for model in new.values():
        model.nodes = [n for n in model.nodes if n.tables.get("faces") != [] or any(o.parent == n.name for o in model.nodes)]
        for node in model.nodes:
            if node.tables.get("faces") == []:
                node.kind, node.tables, node.values = "dummy", {}, {k: v for k, v in node.values.items() if k in ("position", "orientation")}
            elif node.kind == "trimesh" and "faces" in node.tables:
                tidy(node)
    if removed:
        notes.append("Plants and rocks that stuck out of the building or stood before its door were taken away: "
                     + ", ".join(f"{n} x {name}" for name, n in Counter(removed).most_common()) + ". keep_all=true leaves them.")
    if gone > 0.01:
        notes.append(f"{gone:.1f} m2 of the ground or rock were cut away for openings.")
    rest = [t for node in seen_ones for t in laid(node)]
    own, told = modelbox.mended(own, repair, room=ground.set.interior, like=tones(ground), others=land_around(floor, wide_m, deep_m) + rest)
    notes += told
    many = sum(len(p.faces) for p in own)
    # a way that crosses a spot where nothing lies is shown itself
    around_it = [(t, 0) for t in rest] + [([p.spots[n] for n in f], 0) for p in own for f in p.faces]
    for path in helps["walk"]:
        if bare(path, around_it) > 0.05:
            shown = path.moved(lambda q: (q[0], q[1], q[2] + 0.015))
            shown.faces = [f for f in path.faces if upward(path, f)]
            own.append(shown)
            notes.append(f"Under a part of {path.name} there was nothing to see, so it is shown itself, in its own material {path.material.name}.")
    if open_ := seen_through(holes, rest + [[p.spots[n] for n in f] for p in own for f in p.faces], floor, wide_m, deep_m):
        x, y, z = open_[len(open_) // 2]
        notes.append(f"WRONG: where the rock or ground was cut away one looks into nothing, for example at ({x:.1f}, {y:.1f}, {z:.1f}). Let the building reach "
                     "further into the rock there, or make the cut smaller.")
    clear = {}
    for p in own:
        if p.material.picture is not None and p.material.name not in clear:
            alpha = p.material.picture.getchannel("A").resize((32, 32)).get_flattened_data()
            clear[p.material.name] = sum(v < 100 for v in alpha) / len(alpha)
    if through := [name for name, much in clear.items() if much > 0.08]:
        notes.append(f"Partly see-through: {', '.join(through)}. Good for grills, plants and spots of dirt, but not for walls or floors: there take another picture.")
    # who can walk where
    pieces = walked(freed(floor, stood), [p for p in own if not p.name.lower().startswith("walk")], helps["walk"], helps["block"])
    # its tiles
    known = next((n for n, g in enumerate(base.groups) if g["name"] == label), None)
    count, groups = max(base.tiles, default=-1) + 1, len(base.groups)
    numbers = {}
    where = {n.upper(): k for k, (n, _) in enumerate(parts_)}
    size = (ground.deep, ground.wide) if ground.turns % 2 else (ground.wide, ground.deep)
    shape = {ground.native(col, row): (col, row, number, up, corners) for col, row, number, _, up, corners in ground.tiles}
    if known is not None:
        ids, info = base.group_tiles[known], base.groups[known]
        ours = all(n >= 0 and re.fullmatch(r".+_b\d{3}", base.models[n]) for n in ids)
        fits = ours and (info["columns"], info["rows"]) == size and all(
            [(t, h - 0) for t, h in base.tiles[n]] == [(t, h) for t, h in shape[i % size[0], i // size[0]][4]] for i, n in enumerate(ids))
        if not fits:
            raise ValueError(f"{base.title} has a building called {label} already" + (", in another kind of place" if ours else "") + ". Take another name.")
        for i, n in enumerate(ids):
            numbers[i % size[0], i // size[0]] = n, base.models[n]
    else:
        taken = set(base.models.values())
        free = (name for n in range(1, 1000) if (name := f"{'x' if same else ''}{code}_b{n:03d}") not in taken)
        for spot in sorted(shape, key=lambda s: (s[1], s[0])):
            numbers[spot] = count, next(free)
            count += 1
    first = numbers[min(numbers, key=lambda s: (s[1], s[0]))][1]
    here = {picture: colors.most_common(1)[0][0] for picture, colors in collect([n for m in ground.models.values() for n in m.nodes], {}).items()}
    for material in {id(p.material): p.material for p in own}.values():  # rock beside rock and wood beside wood: in the same light
        if material.of_game:
            material.tint = here.get(material.of_game.lower()) or tints(base).get(material.of_game.lower())
    whole = modelbox.together(own)
    names, more = modelbox.pictures(whole, first)
    files |= more
    pictures = {id(p.material): n for p, n in zip(whole, names)}
    pieces = parted(pieces, [-wide_m + n * TILE for n in range(ground.wide + 1)], [-deep_m + n * TILE for n in range(ground.deep + 1)])
    new_tiles, triangles_ = [], [(t, kind) for polygon, kind in pieces for t in triangles(polygon)]
    slots = {spot: [] for spot in shape}
    for x, y, z, looks in openings:
        col = min(ground.wide - 1, max(0, math.floor((x + wide_m) / TILE)))
        row = min(ground.deep - 1, max(0, math.floor((y + deep_m - 0.01) / TILE)))
        px, py, _ = ground.back(col, row)((x, y, z))
        slots[ground.native(col, row)].append((px, py, z, (looks + 90 - 90 * ground.turns) % 360))
    for spot, (col, row, number, up, corners) in shape.items():
        tile, model = numbers[spot][0], named(new[col, row], numbers[spot][1])
        back = ground.back(col, row)
        raised(model, up)
        x0, y0 = -wide_m + col * TILE, -deep_m + row * TILE
        edge = lambda v, far: v if abs(v) < far - 0.01 else math.copysign(1e9, v)  # at the outer edge nothing is cut
        lies = [share(p, edge(x0, wide_m), edge(x0 + TILE, wide_m), edge(y0, deep_m), edge(y0 + TILE, deep_m)) for p in whole]
        spin_ = lambda n: around(n, -ground.turns)
        model.more = [modelbox.mesh(p.moved(back, spin_), f"{model.name}_h{n}", model.nodes[0].name, pictures[id(p.material)])
                      for n, p in enumerate(lies) if p.faces]
        mine = [([back(p) for p in t], kind) for t, kind in triangles_ if x0 < sum(p[0] for p in t) / 3 < x0 + TILE and y0 < sum(p[1] for p in t) / 3 < y0 + TILE]
        node = ground_node(mine, f"{model.name}_wok", model.nodes[0].name)
        model.nodes = [n for n in model.nodes if n.kind != "aabb"] + [node]
        files[f"{model.name}.mdl"], files[f"{model.name}.wok"] = modeltext.write(model), modeltext.walk_text(model, node)
        icon = f"mi{model.name}"
        files[f"{icon}.tga"] = map_picture(base, number, [p for p in lies if p.faces], back, haks)
        body_ = dict((n.upper(), b) for n, b in parts_)[f"TILE{number}"]
        terrain = {t.lower(): t for t in base.terrains}
        old_doors = [b for n, b in parts_ if re.fullmatch(rf"TILE{number}DOOR\d+", n, re.I)]
        for key, value in (("Model", model.name), ("ImageMap2D", icon), ("Doors", len(old_doors) + len(slots[spot]))):
            body_ = tilemix.put(body_, key, value)
        for side, (kind, level) in zip(("TopLeft", "TopRight", "BottomRight", "BottomLeft"), corners):
            body_ = tilemix.put(tilemix.put(body_, side, terrain[kind]), side + "Height", level)
        rows = [(f"TILE{tile}", body_.rstrip("\n") + "\n\n")]
        rows += [(f"TILE{tile}DOOR{n}", b.rstrip("\n") + "\n\n") for n, b in enumerate(old_doors)]
        rows += [(f"TILE{tile}DOOR{len(old_doors) + n}", f"Type=0\nX={px:.2f}\nY={py:.2f}\nZ={z:.2f}\nOrientation={o:.1f}\n\n") for n, (px, py, z, o) in enumerate(slots[spot])]
        if known is None:
            new_tiles += rows
        else:
            parts_ = [r for r in parts_ if not re.fullmatch(rf"TILE{tile}DOOR\d+", r[0], re.I)]
            k = next(k for k, r in enumerate(parts_) if r[0].upper() == f"TILE{tile}")
            parts_[k:k + 1] = rows
    new_tiles.sort(key=lambda r: [int(n) for n in re.findall(r"\d+", r[0])])
    new_groups, new_rows = [], []
    if known is None:
        ids = [numbers[i % size[0], i // size[0]][0] for i in range(len(shape))]
        new_groups = [(f"GROUP{groups}", f"Name={label}\nRows={size[1]}\nColumns={size[0]}\n" + "".join(f"Tile{i}={n}\n" for i, n in enumerate(ids)) + "\n")]
        new_rows = [("Groups" if len(ids) > 1 else "Features", label, numbers[0, 0][1])]
    tilemix.finished(base, parts_, files, code, haks, same, count, groups + len(new_groups), new_tiles, new_groups, new_rows)
    finished_floor = [(t, kind) for t, kind in triangles_]
    south, east, north, west = ((ground.turns + n) % 4 for n in range(4))
    notes.insert(0, f"{label} stands in {ground.place.name} of {base.title}, {many} triangles. Its front looks south with turns {south} in place, "
                    f"east with {east}, north with {north}, west with {west}.")
    notes += judged(finished_floor, ground, openings, helps["walk"])
    if bench.hurried():
        return files, notes, code, None
    done = []
    for spot, (col, row, number, up, _) in shape.items():
        done += seen(files[f"{numbers[spot][1]}.mdl"], haks, ground.out(col, row), f"{col}_{row}", files)
    return files, notes, code, views(done, finished_floor, openings)


def solid_faces(triangles_):
    """These triangles as met() needs them: (a corner, two edges, what stands upright on them)"""
    out = []
    for a, b, c in triangles_:
        u, v = tuple(q - p for p, q in zip(a, b)), tuple(q - p for p, q in zip(a, c))
        n = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
        if any(abs(w) > 1e-9 for w in n):
            out.append((a, u, v, n))
    return out


def met(start, way, faces):
    """-> (how far a ray goes until it meets a face, whether that one looks towards where the ray comes from), or None"""
    best = None
    for a, u, v, n in faces:
        slope = n[0] * way[0] + n[1] * way[1] + n[2] * way[2]
        if -1e-9 < slope < 1e-9:
            continue
        s = a[0] - start[0], a[1] - start[1], a[2] - start[2]
        far = (s[0] * n[0] + s[1] * n[1] + s[2] * n[2]) / slope
        if far < 0.004 or best and far >= best[0]:
            continue
        p = start[0] + far * way[0] - a[0], start[1] + far * way[1] - a[1], start[2] + far * way[2] - a[2]
        uu, uv, vv = u[0] * u[0] + u[1] * u[1] + u[2] * u[2], u[0] * v[0] + u[1] * v[1] + u[2] * v[2], v[0] * v[0] + v[1] * v[1] + v[2] * v[2]
        pu, pv, whole = p[0] * u[0] + p[1] * u[1] + p[2] * u[2], p[0] * v[0] + p[1] * v[1] + p[2] * v[2], uu * vv - uv * uv
        if whole < 1e-12:
            continue
        k, m = (pu * vv - pv * uv) / whole, (pv * uu - pu * uv) / whole
        if k >= -1e-4 and m >= -1e-4 and k + m <= 1.0002:
            best = far, slope < 0
    return best


def seen_through(holes, faces, floor, wide, deep, most=70):
    """The spots of cut away surfaces where a player would look into nothing or at the back of something, from the directions of the game's camera.
    Looking through a gate to the land behind it is no hole."""
    def below(spot, way):  # whether the look goes on under the ground, seen where it leaves the place
        far = min((far for i, most_ in ((0, wide), (1, deep)) if abs(way[i]) > 1e-6 and (far := (math.copysign(most_ - 0.01, way[i]) - spot[i]) / way[i]) >= 0), default=0)
        x, y, z = (p + far * w for p, w in zip(spot, way))
        ground = height(floor, x, y)
        return ground is None or z < ground - 0.05
    ready_ = solid_faces(faces)
    spots, whole = [], sum(map(flat, holes))
    for piece in holes:  # evenly over all that was cut away
        many = max(1, round(most * flat(piece) / max(whole, 1e-6)))
        middle = tuple(sum(p[i] for p in piece) / len(piece) for i in range(3))
        n = glb.unit([sum((b[i - 2] - piece[0][i - 2]) * (c[i - 1] - piece[0][i - 1]) - (b[i - 1] - piece[0][i - 1]) * (c[i - 2] - piece[0][i - 2])
                          for b, c in zip(piece[1:], piece[2:])) for i in range(3)])
        if flat(piece) > 0.02 and n != (0.0, 0.0, 0.0):
            spots += [(middle, n)] + [(tuple(m + 0.62 * (p - m) for p, m in zip(corner, middle)), n) for corner in piece[:many - 1]]
    out = []
    for spot, n in spots[:3 * most]:
        side = math.degrees(math.atan2(n[1], n[0])) if math.hypot(n[0], n[1]) > 0.3 else None
        for turn in ((side - 40, side, side + 40) if side is not None else (0, 90, 180, 270)):
            for tilt in (12, 45):
                way = tuple([math.cos(math.radians(turn)) * math.cos(math.radians(tilt)), math.sin(math.radians(turn)) * math.cos(math.radians(tilt)), math.sin(math.radians(tilt))])
                if sum(p * q for p, q in zip(way, n)) < 0.15 or met(spot, way, ready_):  # not to be seen from there, or something stands before it
                    continue
                away = tuple(-w for w in way)
                behind = met(spot, away, ready_)
                if below(spot, away) if not behind else not behind[1]:
                    out.append(spot)
                    break
            else:
                continue
            break
    return out if len(out) > 1 else []


def bare(path, faces):
    """How much of a way has nothing to stand on that can be seen, 0 to 1"""
    spots = []
    for f in path.faces:
        if upward(path, f):
            a, b, c = (path.spots[n] for n in f)
            steps = max(2, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) / 0.5))
            spots += [tuple(p + (i + 0.33) / steps * (q - p) + (j + 0.33) / steps * (r - p) for p, q, r in zip(a, b, c)) for i in range(steps) for j in range(steps - i)]
    boxes = [(min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c), c) for c, _ in faces]
    empty = 0
    for x, y, z in spots:
        for x0, y0, x1, y1, c in boxes:
            if x0 <= x <= x1 and y0 <= y <= y1 and (h := height([(c, 0)], x, y)) is not None and abs(h - z) < 0.25:
                break
        else:
            empty += 1
    return empty / max(1, len(spots))


def ground_node(faces, name, parent):
    node = modeltext.Node("aabb", name, parent)
    node.values = {"bitmap": ["NULL"], "render": [0], "shadow": [0]}
    node.tables["verts"] = [list(p) for t, _ in faces for p in t]
    node.tables["faces"] = [[3 * n, 3 * n + 1, 3 * n + 2, 1, 0, 0, 0, kind] for n, (_, kind) in enumerate(faces)]
    modeltext.welded(node)
    node.tables["aabb"] = modeltext.tree(node)
    return node


def judged(floor, ground, openings, paths):
    """What is wrong with it for somebody who walks there"""
    out, wide, deep = [], ground.wide * TILE / 2, ground.deep * TILE / 2
    for n, (x, y, z, looks) in enumerate(openings, 1):
        a = math.radians(looks)
        spot = x + 0.9 * math.cos(a), y + 0.9 * math.sin(a)
        here = height(floor, *spot)
        if here is None:
            out.append(f"Door {n} opens at the edge of the place: look at what comes next to it.")
        elif abs(here - z) > 0.3:
            out.append(f"WRONG: door {n} is at z {z:.1f}, and the ground before it at {here:.1f}. Move the building, or model steps with an object called walk.")
        elif not any(kind not in solid() and inside(spot, [p[:2] for p in corners]) for corners, kind in floor):
            out.append(f"WRONG: nobody can stand before door {n}. The building or the rock is in the way there.")
        elif not reached(floor, *spot, wide, deep):
            out.append(f"WRONG: nobody gets from the edge of the place to door {n}.")
        else:
            out.append(f"Door {n} at ({x:.1f}, {y:.1f}, {z:.1f}) can be reached.")
    for path in paths:
        corners = [p for f in path.faces if upward(path, f) for p in [tuple(sum(path.spots[n][i] for n in f) / 3 for i in range(3))]]
        if corners and not reached(floor, *corners[0][:2], wide, deep):
            out.append(f"WRONG: {path.name} doesn't touch the ground around it. Its edge must lie on the ground, at most 0.4 m higher or lower.")
    return out


# ---- pictures ----------------------------------------------------------------------------------------------
def views(parts, floor=(), openings=(), side=430):
    """The place from the front left, the front right, the height of a player's eyes, and from above, where green is where people can walk"""
    from PIL import ImageDraw
    back = (40, 44, 52)
    (x0, y0, _), (x1, y1, _) = glb.box(parts)
    tiles = [glb.draw(parts, (side, side), glb.angle(turn, tilt), back=back) for turn, tilt in ((28, 28), (-38, 40), (0, 7))]
    if floor:
        page = glb.draw(parts, (side, side), glb.angle(0, 90), margin=0, back=back, frame=(x0, x1, y0, y1)).convert("RGBA")
        scale = min(side / (x1 - x0), side / (y1 - y0))
        at = lambda p: (side / 2 + (p[0] - (x0 + x1) / 2) * scale, side / 2 - (p[1] - (y0 + y1) / 2) * scale)
        over = Image.new("RGBA", page.size)
        pen = ImageDraw.Draw(over)
        for corners, kind in floor:
            pen.polygon([at(p) for p in corners], fill=(200, 60, 40, 110) if kind in solid() else (60, 220, 90, 90), outline=(20, 20, 20, 60))
        for x, y, _, looks in openings:
            a = math.radians(looks)
            pen.line([at((x, y)), at((x + 1.5 * math.cos(a), y + 1.5 * math.sin(a)))], fill=(255, 230, 60, 255), width=4)
        page.alpha_composite(over)
        tiles.append(page.convert("RGB"))
    whole = Image.new("RGB", (side * len(tiles) + 6 * (len(tiles) - 1), side), (90, 96, 110))
    for n, tile in enumerate(tiles):
        whole.paste(tile, (n * (side + 6), 0))
    return whole


def worn(tileset):
    """What the houses of the tileset are made of: [(material, picture)], and what has no material in its name at the end"""
    return ([(kind, name) for kind, some in tilemix.wardrobe(tileset).items() for name, *_ in sorted(some, key=lambda m: -m[3])[:4]]
            + [("also", name) for name in tilemix.others(tileset)])


def swatches(tileset, side=96, across=14):
    """These pictures, each with its name"""
    from PIL import ImageDraw
    rows = worn(tileset)
    if not rows:
        return None
    page = Image.new("RGB", (across * (side + 6), math.ceil(len(rows) / across) * (side + 26)), (40, 44, 52))
    pen = ImageDraw.Draw(page)
    for n, (kind, name) in enumerate(rows):
        x, y = n % across * (side + 6), n // across * (side + 26)
        page.paste(gamepictures.read_picture(*game_picture(name, tileset.haks)).convert("RGB").resize((side, side)), (x, y))
        pen.text((x + 2, y + side + 1), f"{kind}\n{name}", fill=(230, 230, 230), spacing=0, font_size=11)
    return page


def stacked(pages):
    pages = [p for p in pages if p]
    whole = Image.new("RGB", (max(p.width for p in pages), sum(p.height for p in pages) + 6 * (len(pages) - 1)), (40, 44, 52))
    y = 0
    for page in pages:
        whole.paste(page, (0, y))
        y += page.height + 6
    return whole
