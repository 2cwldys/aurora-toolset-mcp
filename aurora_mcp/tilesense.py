"""What tiles show, not only what fits: reads each tile's model and tells what stands on it, how high, where, and which sides one can walk
through. Draws tiles, plans and whole areas at an angle, and judges an area by what the game's own makers did with the same tileset.
All of it comes from the files on this computer, so it works for custom tilesets too."""
import functools
import itertools
import json
import math
import re
import statistics
import struct
from collections import Counter, defaultdict, deque

from PIL import Image, ImageDraw

import gamemodels
import gamepictures
import tilebook
import walk
from land import SIDES, shape, turned
from module_check import load_gff
from shelf import Hook
from terrain import TILE, buildings, found_file, while_same

# What a picture on a model stands for, by a word in its name. The first that fits counts. None: ground, or nothing to tell of.
KINDS = [(re.compile(words), kind) for words, kind in (
    (r"black|null|alpha|grad|fade|shad|fog|transp|splotch|trans\d*$|transwin|blkg|testa|testc|scater", None),
    (r"wtfall|waterfall", "waterfall"), (r"lillies|lily", "water lilies"), (r"typha|reed", "reeds"), (r"rockwat|watcliff|wtcliff|watsand|watgr|watrstn|wallstn", None),
    (r"lava", "lava"), (r"water|wtsea|e_wat|stream|slundge", "water"),
    (r"treewall|treehs", "big tree trunks"), (r"palm", "palms"), (r"treefern|fern", "ferns"), (r"treefol|leaves|willow|oakleaf|^leaf|leave$|branch|thicket|bush|bramble|heyalpha", "leaves"),
    (r"bark|twood|^tree", "bark"), (r"logend|^log|stump", "logs"), (r"flower", "flowers"), (r"ivy|vine", "ivy"), (r"cactus", "cactuses"),
    (r"mush|shroom", "mushrooms"), (r"plant|cabbage|pumpkin|corn", "plants"), (r"cr[iy]?st|cryst", "crystals"), (r"web", "spider webs"), (r"coral|shell|barnicle", "corals and shells"),
    (r"scull|skull|skel|bone|mummy|tusk", "bones"), (r"tomb|grave(?!l)|croses", "graves"), (r"lith", "standing stones"), (r"statue|lion|ornam", "statues and ornaments"),
    (r"torch|candle|lamp|litwin|fire|coals", "lights"), (r"tent|circus", "tents"), (r"wdfence|fence|fnc|i_fen|rail|grill|lattice", "fences and railings"),
    (r"bridge|deck|walkw", "a bridge or walkway"), (r"boat|^net|sail", "boats and nets"), (r"rope|chain|cage|grate", "ropes, chains or grates"),
    (r"stair|ramp", "stairs"), (r"roof|thatch|shutter|window|windows|winglass|glas|leaded|chim", "a house"), (r"doorway|metaldoor|^door|arc\d*$|arch", "a doorway"),
    (r"pill|column|collumn", "pillars"), (r"crate|crtes|bar+e?l|^sac|burlap|hay|hey", "crates, barrels and sacks"),
    (r"book|libr|shelf|furn|seat|couch|^bed|thron|table", "furniture"), (r"rug|fabric|velvet|cloth|banner|flag|tapest", "cloth and banners"),
    (r"pipe|gear|wheel|wdwhl", "pipes and machines"), (r"anthill", "an ant hill"), (r"rub|rubble", "rubble"), (r"tentcle|creat|evil|beetle", "strange growths"),
    (r"stonewall", "low walls"), (r"plank|post|beam|^wood|decowd|hrdwd", "timber"), (r"snow|drift|gravel", None), (r"cliff|rough|crvn", "cliffs"), (r"rock|stonemoss|boulder", "rocks"), (r"wall|castle|stucco|plaster|plstr|stcco|brick", "walls"), (r"^stone\d*$", "stone"),
)]
SEEN = {"trees": "trees", "tree": "trees", "forest": "trees", "wood": "trees", "woods": "trees", "bush": "bushes", "shrubs": "bushes", "rock": "rocks", "stones": "rocks", "stone": "rocks",
        "boulders": "rocks", "flower": "flowers", "log": "logs", "house": "a house", "bridge": "a bridge or walkway", "furniture": "furniture", "reed": "reeds"}


def kind_of(picture):
    name = re.sub(r"^(plc|pt|tm|tnp|pdag|tib|tii|t|i|e|[a-z]{3}\d\d)_+", "", picture.lower().lstrip("_"))
    return next((kind for pattern, kind in KINDS if pattern.search(name)), None)


# ---- one tile --------------------------------------------------------------------
FAR = 30  # meters from the middle of a tile. A few of the game's tiles have a part that lies 300 m away, where nobody sees it


@functools.lru_cache(maxsize=6000)
@while_same(".mdl")
def faces_of(model, haks=()):
    """[(picture, [(x, y, z) * 3])] of a tile's model"""
    try:
        faces = [(name, [spot for spot, _ in corners]) for name, corners in gamemodels.meshes(found_file(f"{model}.mdl", haks)[0])]
        return [(name, corners) for name, corners in faces if max(abs(v) for x, y, _ in corners for v in (x, y)) < FAR]
    except (ValueError, IndexError, struct.error):
        return []


@functools.lru_cache(maxsize=6000)
@while_same(of=faces_of)
def sight(model, haks=()):
    """{kind: {"high": m above the ground, "size": m2 of its surface, "at": (x, y) of its middle}}"""
    ground, found = [], defaultdict(list)
    for picture, corners in faces_of(model, haks):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners
        across = (by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        size = math.hypot(*across) / 2
        kind = kind_of(picture)
        if kind:
            found[kind].append((size, min(az, bz, cz), max(az, bz, cz), (ax + bx + cx) / 3, (ay + by + cy) / 3))
        elif across[2] > 0.5 * size and "black" not in picture:
            ground.append((size, (az + bz + cz) / 3))
    low = min((z for _, z in ground), default=0)
    out = {}
    for kind, parts in found.items():
        size = sum(p[0] for p in parts)
        if size < 0.4:
            continue
        near = max(min(p[1] for p in parts), low)
        out[kind] = {"high": round(max(p[2] for p in parts) - near, 1), "size": round(size, 1),
                     "at": tuple(round(sum(p[0] * p[i] for p in parts) / size, 1) for i in (3, 4))}
    leaves, bark = out.pop("leaves", None), out.pop("bark", None)
    if leaves:
        out["trees" if leaves["high"] > 3 or bark and bark["high"] > 3 else "bushes"] = {**leaves, "high": max(leaves["high"], bark["high"] if bark else 0)}
    elif bark:
        out["bare trees" if bark["high"] > 3 else "logs"] = bark
    for kind, part_of in (("walls", "a house"), ("timber", "a house"), ("timber", "a bridge or walkway"), ("timber", "fences and railings"), ("big tree trunks", "trees")):
        if part_of in out:  # it is no news then
            out.pop(kind, None)
    for flat in ("water", "lava", "water lilies"):
        if flat in out:
            out[flat]["high"] = 0
    return out


def shows(tileset, number):
    """sight() of a tile. Outdoors, stone that is no wall or building is a boulder; indoors it is what the rooms are made of."""
    seen = sight(tileset.models.get(number, ""), tileset.haks)
    if stone := seen.get("stone"):
        seen = {kind: v for kind, v in seen.items() if kind != "stone"}
        if not tileset.interior and not {"a house", "walls", "low walls", "fences and railings", "graves", "a doorway", "a bridge or walkway"} & set(seen):
            rocks = seen.get("rocks", stone)
            seen["rocks"] = max(stone, rocks, key=lambda v: v["high"])
    if "rocks" in seen and seen["rocks"]["high"] < 0.8:
        seen = {"pebbles" if kind == "rocks" else kind: v for kind, v in seen.items()}
    return seen


def where(at):
    """The part of a tile a spot lies in"""
    x, y = at
    return (("north" if y > 1.7 else "south" if y < -1.7 else "") + ("east" if x > 1.7 else "west" if x < -1.7 else "")) or "middle"


def turned_spot(at, turns):
    x, y = at
    for _ in range(turns % 4):
        x, y = -y, x
    return x, y


def in_words(tileset, number, turns=0):
    """What stands on a tile, the most striking first"""
    seen = shows(tileset, number)
    rows = sorted(seen.items(), key=lambda i: -i[1]["size"] * (0.3 if i[0] in ("pebbles", "water", "cliffs") else 1))
    words = [kind + (f" up to {v['high']:.0f} m" if v["high"] >= 3 else "") + (f" ({spot})" if (spot := where(turned_spot(v["at"], turns))) != "middle" else "")
             for kind, v in rows[:5]]
    said = notes(tileset.file).get(number)
    return (", ".join(words) or "bare ground") + (f'. Noted: "{said}"' if said else "")


tilebook.forget += [faces_of, sight]


# ---- drawings ----------------------------------------------------------------------
@functools.lru_cache(maxsize=3000)
@while_same(".dds", ".tga")
def color_of(picture, haks=()):
    """The usual color of a picture, without its see-through parts"""
    for ending in ("dds", "tga"):
        try:
            small = gamepictures.read_picture(found_file(f"{picture}.{ending}", haks)[0], f".{ending}").resize((8, 8), Image.Resampling.BOX)
        except (ValueError, OSError, struct.error):
            continue
        dots = [d for d in small.getdata() if d[3] > 40] or [(120, 120, 120, 255)]
        weight = sum(d[3] for d in dots)
        return tuple(sum(d[i] * d[3] for d in dots) / weight for i in range(3))
    return 120, 120, 120


def draw(tiles, tileset, width, height, marks=(), room=900, turn=0):
    """A picture at an angle, seen from the south. tiles: [(x, y, number, turns, meters up)]. marks: [(x, y, z, color)] in meters.
    turn: look from another side, in quarters counterclockwise"""
    todo = []
    tilt = math.radians(48)
    up, away = math.cos(tilt), math.sin(tilt)
    mx, my = width * TILE / 2, height * TILE / 2
    for x, y, number, turns, lift in tiles:
        for picture, corners in faces_of(tileset.models.get(number, ""), tileset.haks):
            if "black" in picture or picture in ("", "null"):
                continue
            points = []
            for px, py, pz in corners:
                px, py = turned_spot((px, py), turns)
                px, py = turned_spot((px + (x + .5) * TILE - mx, py + (y + .5) * TILE - my), turn)
                points.append((px, py, pz + lift))
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = points
            nx, ny, nz = (by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            size = math.hypot(nx, ny, nz)
            if size < 0.02 or nz * away - ny * up <= 0:  # too small, or its back
                continue
            light = 0.62 + 0.5 * max(0.0, (-0.45 * nx - 0.35 * ny + 0.82 * nz) / size)
            level = nz > 0.97 * size  # the ground goes first, the lowest before what lies on it, then all that stands, from the back
            todo.append((1e6 - sum(p[2] for p in points) / 3 * 100 if level and max(p[2] for p in points) - lift < 5.6 else sum(p[1] * up - p[2] * away for p in points) / 3, [(p[0], -(p[1] * away + p[2] * up)) for p in points],
                         tuple(min(255, int(c * light * 1.25)) for c in color_of(picture, tileset.haks))))
    for x, y, z, color in marks:
        px, py = turned_spot((x - mx, y - my), turn)
        todo.append((py * up - (z + 1) * away - 1, (px, -(py * away + (z + 1) * up)), color))
    if not todo:
        return Image.new("RGB", (60, 60), "#20242e")
    todo.sort(key=lambda t: -t[0])
    spots = [p for _, shape, _ in todo for p in (shape if isinstance(shape, list) else [shape])]
    left, top = min(p[0] for p in spots), min(p[1] for p in spots)
    scale = room / max(max(p[0] for p in spots) - left, max(p[1] for p in spots) - top, 1)
    at = lambda p: ((p[0] - left) * scale * 2, (p[1] - top) * scale * 2)
    size = tuple(max(2, int(max(at(p)[i] for p in spots)) + 1) for i in (0, 1))
    page = Image.new("RGB", size, "#20242e")
    pen = ImageDraw.Draw(page)
    for _, shape, color in todo:
        if isinstance(shape, list):
            pen.polygon([at(p) for p in shape], fill=color)
        else:
            x, y = at(shape)
            pen.ellipse((x - 9, y - 9, x + 9, y + 9), fill=color, outline="black", width=2)
    return page.resize((max(1, size[0] // 2), max(1, size[1] // 2)), Image.Resampling.LANCZOS)


def group_tiles(tileset, group):
    """A building as tiles to draw"""
    across = tileset.groups[group]["columns"]
    return [(i % across, i // across, n, 0, 0) for i, n in enumerate(tileset.group_tiles[group]) if n in tileset.tiles]


def sample(tileset, do, what):
    """What a palette shows of the ground, as tiles to draw: a terrain, a road or wall on its usual ground, or a building. Nothing if no tile has only that. do, what: as asking.ground gives them"""
    if do == "building":
        return group_tiles(tileset, tilebook.find(tileset, what)[0]["group"])
    if do == "group":  # by its number in the file, whether or not a palette has it
        return group_tiles(tileset, int(what))
    if do == "tile":
        return [(0, 0, int(what), 0, 0)]
    named = {called.lower(): own for own, called in tileset.called.items()}
    name, usual = named.get(what.lower(), what.lower()), tileset.usual.get("default", "").lower()
    if do == "paint":
        fits = [tileset.shapes.get(shape([(name, 0)] * 4, tilebook.NONE))]
    else:
        fits = [tileset.shapes.get(shape([(usual, 0)] * 4, (name, "", name, "")))] + [rows for (corners, edges), rows in tileset.shapes.items() if name in edges and {*edges} <= {name, ""} and not any(up for _, up in corners)]
    return next(([(0, 0, *rows[0], 0)] for rows in fits if rows), [])


def building_sheet(tileset, entries, across=6, cell=230):
    """Buildings at an angle from the south, each with its name and size"""
    entries = entries[:36]
    across = min(across, max(1, len(entries)))
    page = Image.new("RGB", (across * cell, -(-len(entries) // across) * (cell + 18)), "#20242e")
    pen = ImageDraw.Draw(page)
    for index, entry in enumerate(entries):
        info = tileset.groups[entry["group"]]
        small = draw(group_tiles(tileset, entry["group"]), tileset, info["columns"], info["rows"], room=cell - 14)
        left, top = index % across * cell, index // across * (cell + 18)
        page.paste(small, (left + (cell - small.width) // 2, top + (cell - small.height) // 2))
        pen.text((left + 6, top + cell), f"{entry['path'][-1]} {info['columns']}x{info['rows']}"[:36], fill="white")
    return page


def draw_area(are_data, git_data, tileset, turn=0):
    """A saved area at an angle, with its doors (yellow), creatures (red) and placeables (white)"""
    from module_check import objects_in
    tiles, width, height = tiles_of(are_data, tileset)
    colors = {"door": "#ffd84a", "creature": "#ff4d4d", "placeable": "#ffffff"}
    marks = [(o["x"], o["y"], o.get("z") or 0, colors[o["kind"]]) for o in (objects_in(git_data) if git_data else ()) if o["kind"] in colors]
    return draw(tiles, tileset, width, height, marks, room=1100, turn=turn)


def tile_sheet(tileset, numbers, across=6, cell=210):
    """Single tiles at an angle, with their numbers"""
    numbers = list(numbers)[:36]
    across = min(across, max(1, len(numbers)))
    page = Image.new("RGB", (across * cell, -(-len(numbers) // across) * (cell + 16)), "#20242e")
    pen = ImageDraw.Draw(page)
    for index, number in enumerate(numbers):
        small = draw([(0, 0, number, 0, 0)], tileset, 1, 1, room=cell - 12)
        left, top = index % across * cell, index // across * (cell + 16)
        page.paste(small, (left + (cell - small.width) // 2, top + (cell - small.height) // 2))
        pen.text((left + 6, top + cell), str(number), fill="white")
    return page


# ---- walking ---------------------------------------------------------------------------
STEP = 1.2  # meters of height a creature gets over from one meter to the next


@functools.lru_cache(maxsize=6000)
@while_same(".wok")
def ways(model, haks=()):
    """10 x 10 heights of a tile, row by row from the southwest, None where nobody can walk. None if it has no walk map."""
    try:
        text = found_file(f"{model}.wok", haks)[0].decode("latin1")
    except ValueError:
        return None
    verts, faces = (re.search(rf"(?m)^\s*{word}\s+(\d+)\s*$", text) for word in ("verts", "faces"))
    if not verts or not faces:
        return None
    lines = lambda found: [line.split() for line in text[found.end():].split("\n")[1:int(found[1]) + 1]]
    numbers = lambda word: [float(v) for v in m[1].split()] if (m := re.search(rf"(?m)^\s*{word}\s+([-\d.e+ \t]+?)\s*$", text)) else [0.0] * 4
    (px, py, pz, *_), (_, _, axis, angle) = numbers("position"), numbers("orientation")
    cos, sin = math.cos(angle * axis), math.sin(angle * axis)
    spots = [(px + float(x) * cos - float(y) * sin, py + float(x) * sin + float(y) * cos, pz + float(z)) for x, y, z, *_ in lines(verts)]
    grid, blocked = [None] * 100, set()
    for face in lines(faces):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (spots[int(v)] for v in face[:3])
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(whole) < 1e-9:
            continue
        free = int(face[7]) not in walk.solid()
        for row in range(max(0, math.ceil(min(ay, by, cy) + 4.5 - 1e-6)), min(9, math.floor(max(ay, by, cy) + 4.5 + 1e-6)) + 1):
            for col in range(max(0, math.ceil(min(ax, bx, cx) + 4.5 - 1e-6)), min(9, math.floor(max(ax, bx, cx) + 4.5 + 1e-6)) + 1):
                x, y = col - 4.5, row - 4.5
                v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole
                w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
                if v >= -1e-6 and w >= -1e-6 and v + w <= 1 + 1e-6:
                    if free:
                        z = az + v * (bz - az) + w * (cz - az)
                        grid[row * 10 + col] = z if grid[row * 10 + col] is None else max(z, grid[row * 10 + col])
                    else:
                        blocked.add(row * 10 + col)
    return tuple(None if n in blocked else z for n, z in enumerate(grid))


def places(grid):
    """The ground of a tile, as places from which one can't walk to another one: [{the numbers of their meters}]"""
    left, out = {n for n, z in enumerate(grid) if z is not None}, []
    while left:
        todo = [left.pop()]
        out.append(set(todo))
        while todo:
            n = todo.pop()
            for other in ((n - 1) if n % 10 else -1, (n + 1) if n % 10 < 9 else -1, n - 10, n + 10):
                if other in left and abs(grid[other] - grid[n]) <= STEP:
                    left.discard(other)
                    out[-1].add(other)
                    todo.append(other)
    return out


def parted(grid):
    """Into how many places that are cut off from each other this ground falls, if both lie at its border: [so many m2 of each], the largest first"""
    return sorted((len(place) for place in places(grid) if len(place) > 2 and any(n % 10 in (0, 9) or n // 10 in (0, 9) for n in place)), reverse=True)


@functools.lru_cache(maxsize=6000)
def climbs(tileset, number):
    """Can one walk on this tile from the low ground to the high ground? Most slopes are cliffs"""
    levels = [high for _, high in tileset.tiles[number]]
    rise, grid = (max(levels) - min(levels)) * tileset.step, ways(tileset.models.get(number, ""), tileset.haks)
    return bool(rise and grid) and any(max(grid[n] for n in place) - min(grid[n] for n in place) > 0.7 * rise for place in places(grid))


@functools.lru_cache(maxsize=6000)
def open_ones(tileset, looks):
    """Of the looks that a tile may get by chance those that leave the way through it open, the narrowest first: in some passages the ceiling has come down"""
    parts = {look: parted(ways(tileset.models.get(look[0], ""), tileset.haks) or ()) for look in looks}
    fewest = min(map(len, parts.values()), default=0)
    return sorted((look for look in looks if len(parts[look]) == fewest), key=lambda look: sum(parts[look]))


def cut_off(tiles, tileset, width, height, rooms):
    """The numbers of the rooms to which nobody can walk from the first one, by the walk maps. tiles: as Ground takes them, rooms: {number: its tiles}"""
    ground = Ground(tiles, tileset, width, height)
    def usual(those):  # the part of the area that most of a room belongs to
        count = Counter(ground.part[spot] for x, y in those for spot in itertools.product(range(10 * x, 10 * x + 10), range(10 * y, 10 * y + 10)) if spot in ground.part)
        return count.most_common(1)[0][0] if count else None
    start = usual(rooms[min(rooms)]) if rooms else None
    return [number for number, those in rooms.items() if usual(those) != start]


tilebook.forget += [ways, color_of, open_ones, climbs]


class Ground:
    """Where one can walk in a whole area, meter by meter, and which places are cut off from each other"""
    def __init__(self, tiles, tileset, width, height):
        self.width, self.height, self.high = width * 10, height * 10, {}
        for x, y, number, turns, lift in tiles:
            grid = ways(tileset.models.get(number, ""), tileset.haks) or ()
            for n, z in enumerate(grid):
                if z is not None:
                    px, py = turned_spot((n % 10 - 4.5, n // 10 - 4.5), turns)
                    self.high[(round(x * 10 + 4.5 + px), round(y * 10 + 4.5 + py))] = z + lift
        self.part, self.sizes = {}, []
        for start in self.high:
            if start in self.part:
                continue
            name, todo, size = len(self.sizes), deque([start]), 0
            self.part[start] = name
            while todo:
                x, y = todo.popleft()
                size += 1
                for spot in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if spot in self.high and spot not in self.part and abs(self.high[spot] - self.high[(x, y)]) <= STEP:
                        self.part[spot] = name
                        todo.append(spot)
            self.sizes.append(size)

    def at(self, x, y, reach=3):
        """The part of the area at a spot in meters, or the nearest one"""
        spots = sorted(((abs(a - x) + abs(b - y), (a, b)) for a in range(int(x) - reach, int(x) + reach + 1) for b in range(int(y) - reach, int(y) + reach + 1)))
        return next((self.part[s] for _, s in spots if s in self.part), None)


# ---- a whole area ------------------------------------------------------------------------
def tiles_of(are_data, tileset):
    root = load_gff(are_data)[0]
    width, height = int(root["Width"]), int(root["Height"])
    return [(i % width, i // width, int(t["Tile_ID"]), int(t["Tile_Orientation"]) % 4, int(t.get("Tile_Height", 0)) * tileset.step)
            for i, t in enumerate(root["Tile_List"])], width, height


def where_trees_begin(are_data, tileset):
    """[(x, y)] in meters: a spot on each open tile at a side where the next one shows trees. A tree beside the hut is no wood: where four tiles or more of them lie together, only those count"""
    seen = {(x, y): set(shows(tileset, number)) for x, y, number, *_ in tiles_of(are_data, tileset)[0]}
    trees = {at for at, kinds in seen.items() if kinds & {"trees", "bare trees", "palms", "big tree trunks"}}
    beside, left, woods = lambda x, y: {(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}, set(trees), []
    while left:
        wood, todo = set(), [left.pop()]
        while todo:
            wood.add(one := todo.pop())
            todo += (found := beside(*one) & left)
            left -= found
        woods.append(wood)
    trees = set().union(*(wood for wood in woods if len(wood) > 3)) or trees
    bare = {at for at, kinds in seen.items() if at not in set().union(*woods) and not kinds & {"water", "lava", "a house"}}
    return sorted({((x + 0.5 + dx * 0.3) * 10, (y + 0.5 + dy * 0.3) * 10) for x, y in bare for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) in trees})


BIG = ("trees", "a house", "bare trees", "palms", "tents", "big tree trunks")


def shares(tiles, tileset, built):
    """What an area is made of, in shares of its tiles"""
    count, number_of = Counter(), len(tiles) or 1
    for x, y, number, _, _ in tiles:
        seen = shows(tileset, number)
        count.update({"built": (x, y) in built, "paths": any(tileset.edges.get(number, ())), "bare": not seen and (x, y) not in built,
                      "trees": bool({"trees", "bare trees", "palms", "big tree trunks"} & set(seen)), "water": "water" in seen, "rocks": "rocks" in seen})
    return {kind: count[kind] / number_of for kind in ("built", "paths", "bare", "trees", "water", "rocks")}


@functools.lru_cache(maxsize=8)
def usual(name):
    """{kind: sorted shares in the original areas made with this tileset}, for areas of 20 tiles or more"""
    areas = [a for a in tilebook.original(name) if a["width"] * a["height"] >= 20][:60]
    if not areas:  # a custom tileset: there is nothing to compare with
        return {}
    out, tileset = defaultdict(list), tilebook.load(name)
    for area in areas:
        data = tilebook.parts(area)[0]
        tiles, _, _ = tiles_of(data, tileset)
        for kind, share in shares(tiles, tileset, {tuple(s) for b in buildings(data, tileset) for s in b["covers"]}).items():
            out[kind].append(share)
    return {kind: sorted(values) for kind, values in out.items()}


REMARKS = Hook("tilesense.REMARKS")  # libraries that know what else can be wrong in an area: remarks(files, haks, area, the user's words or "") -> [(3 it must be put right, 2 a question, 1 maybe, 0 an answer to those words, what)]


def remarks(files, haks, area, wish=""):
    """What the libraries have to say about an area, the gravest first"""
    return sorted((one for ask in REMARKS for one in ask(files, haks, area, wish)), key=lambda one: -one[0])


def review(are_data, tileset, things=(), grave=False):
    """Looks at an area as a person would. things: [(name, x, y)] in meters, doors and creatures that must be reached. -> [(how much it matters, what)]. grave: only what matters more than 1. The
    rest takes far longer, for it looks at all tiles, and at dozens of the game's own areas"""
    tiles, width, height = tiles_of(are_data, tileset)
    stands, out = buildings(are_data, tileset), []
    built = {tuple(spot): b["name"] for b in stands for spot in b["covers"]}
    here = {(x, y): (number, turns) for x, y, number, turns, _ in tiles}
    # 1. can one get everywhere? What lies cut off at the border is only scenery, unless something is there
    ground = Ground(tiles, tileset, width, height)
    if ground.sizes:
        main, spots = max(range(len(ground.sizes)), key=ground.sizes.__getitem__), defaultdict(list)
        for spot, part in ground.part.items():
            spots[part].append(spot)
        beside = lambda part: {(x // 10 + dx, y // 10 + dy) for x, y in spots[part] for dx, dy in ((0, 0), *SIDES)}
        def slope(tile):  # a cliff that has another look, one that can be walked up
            number, turns = here.get(tile, (None, 0))
            key = tile not in built and number in tileset.tiles and shape(turned(tuple(tileset.tiles[number]), turns), turned(tuple(tileset.edges.get(number, ("",) * 4)), turns))
            return key and not climbs(tileset, number) and any(climbs(tileset, n) for n, _ in tileset.shapes.get(key, ()))
        for part, size in sorted(enumerate(ground.sizes), key=lambda i: -i[1]):
            if part == main or size < 40 or any(x in (0, width * 10 - 1) or y in (0, height * 10 - 1) for x, y in spots[part]):
                continue
            x, y = min(spots[part], key=lambda s: sum(abs(s[i] - statistics.median(p[i] for p in spots[part][:400])) for i in (0, 1)))
            up = next((f' Do "look" with "ramp" on tile {tile}: its slope can be one to walk up.' for tile in sorted(beside(part) & beside(main)) if slope(tile)), "")
            out.append((2 if size >= 100 else 1, f"Nobody can walk to the {size} m2 around tile ({x // 10}, {y // 10}). Meant so? If not, it needs a road or ramp up, a bridge, or a gap.{up}"))
        for name, x, y in things:
            if (part := ground.at(x, y)) is not None and part != main and ground.sizes[part] > 8:
                out.append((3, f"Nobody can walk from the main part of the area to {name} at ({x:.0f}, {y:.0f}) m."))
    if grave:
        return sorted(out, key=lambda o: -o[0]), ""
    # 2. paths that lead nowhere
    cross = lambda x, y: turned(tileset.edges.get(here[(x, y)][0], ("",) * 4), here[(x, y)][1])
    ends = defaultdict(list)
    for (x, y) in here:
        sides = [w for w in cross(x, y) if w]
        near = [(x + dx, y + dy) for dx, dy in SIDES]
        if len(sides) == 1 and (x, y) not in built and not any(n in built or n not in here for n in near):
            ends[sides[0]].append((x, y))
    for what, spots in ends.items():
        if what in ("doorway", "bridge"):
            continue
        out.append((1, f"{tileset.called.get(what, what)} ends in the open on tile{'s' * (len(spots) > 1)} {', '.join(map(str, spots[:6]))}: lead it to a building, another path "
                       "or the border, or give the end a reason, such as a camp or a ruin."))
    # 3. the same look again and again
    again, looks = Counter(), tileset.shapes
    for (x, y), look in here.items():
        if (x, y) in built or not shows(tileset, look[0]):
            continue
        for dx, dy in ((1, 0), (0, 1)):
            if here.get((x + dx, y + dy), (None,))[0] == look[0]:
                again[look[0]] += 1
    for number, times in again.most_common(3):
        if times >= 4:
            out.append((1, f"The same tile lies beside itself {times} times ({in_words(tileset, number)}). Another look in between: do \"look\" with \"varied\"."))
    # 4. nothing to see
    if not tileset.interior:
        empty = {(x, y) for (x, y), (number, _) in here.items() if (x, y) not in built and not shows(tileset, number) and not any(cross(x, y))}
        best = (0,)
        for x, y in empty:
            side = 1
            while all((x + a, y + b) in empty for a in range(side + 1) for b in range(side + 1)):
                side += 1
            best = max(best, (side, x, y))
        if best[0] >= 4:
            out.append((1, f"Nothing but bare ground on {best[0]} x {best[0]} tiles from ({best[1]}, {best[2]}). A clearing or field for something? If not, put trees, rocks or a "
                           "building there."))
    # 5. compared with the original areas
    now, norms = shares(tiles, tileset, built), usual(tileset.file)
    words = {"built": "buildings and features", "paths": "roads, streams and walls", "bare": "bare ground", "trees": "trees", "water": "water", "rocks": "rocks"}
    lines = []
    for kind, share in now.items():
        values = norms.get(kind, [])
        if len(values) >= 5:
            low, middle, high = (values[int(len(values) * q)] for q in (.1, .5, .9))
            lines.append(f"{words[kind]} {share:.0%} (usually {middle:.0%})")
            if share < low - 0.04 or share > high + 0.04:
                out.append((1, f"{'Less' if share < low else 'More'} {words[kind]} than in nearly all original areas with this tileset: {share:.0%} of the tiles, there {low:.0%} to {high:.0%}."))
        else:
            lines.append(f"{words[kind]} {share:.0%}")
    return sorted(out, key=lambda o: -o[0]), "Tiles with " + ", ".join(lines) + "."


# ---- choosing looks ------------------------------------------------------------------------
def matching(tileset, numbers, what):
    """The looks among these that show what is asked for: a kind, a word of one, or a word of a note about the tile. A ramp is a slope that one can walk up. "tile 214" is that one"""
    want = SEEN.get(what.lower().strip(), what.lower().strip())
    if one := re.fullmatch(r"(?:tile |number |no\.? ?)?(\d+)", want):
        return {int(one[1])} & {*numbers}
    if re.fullmatch(r"(an? |the )?(ramps?|slopes?|way up|ways up|ascent|climb)", want):
        return {n for n in numbers if climbs(tileset, n)}
    said = notes(tileset.file)
    return {n for n in numbers if want in said.get(n, "").lower() or any(want in kind for kind in shows(tileset, n))}


# ---- what was seen by looking ---------------------------------------------------------------
NOTES = None  # the folder for notes, set by the server


def notes(name):
    """{tile: what somebody wrote about it}"""
    try:
        return {int(n): text for n, text in json.loads((NOTES / f"{name}.json").read_text("utf-8")).items()} if NOTES else {}
    except (OSError, ValueError):
        return {}


def note(tileset, said):
    """Keeps notes about tiles for good. An empty one deletes it."""
    if bad := [n for n in said if n not in tileset.tiles]:
        raise ValueError(f"{tileset.file} has no tile {bad[0]}")
    now = {**notes(tileset.file), **{n: " ".join(text.split())[:200] for n, text in said.items()}}
    NOTES.mkdir(parents=True, exist_ok=True)
    partial = NOTES / f"{tileset.file}.partial"
    partial.write_text(json.dumps({n: text for n, text in sorted(now.items()) if text}, ensure_ascii=False, indent=0), "utf-8")
    partial.replace(NOTES / f"{tileset.file}.json")


def choose(land):
    """For the tiles that should show something: -> ({tile: {the numbers it may get}}, {what: [tiles that have no such look]})"""
    out, without = {}, defaultdict(list)
    worn = {spot: look[0] for spot, look in land.looks.items() if spot not in land.wear}
    for spot, what in sorted(land.wear.items()):
        numbers = {n for n, _ in land.set.shapes.get(shape(land.corners_of(*spot), land.edges_of(*spot)), ())}
        now = land.looks.get(spot, (None,))[0]
        if what == "another":  # one after the other, as Shift and a right click do it in Aurora's toolset
            order = sorted(numbers)
            after = [n for n in order if now is not None and n > now] or order
            if after[:1] in ([], [now]):
                without[what].append(spot)
            else:
                out[spot], worn[spot] = {after[0]}, after[0]
            continue
        fits = numbers if what == "varied" else matching(land.set, numbers, what)
        if not fits:
            without[what].append(spot)
            continue
        near = Counter()  # the same look beside it is worse than one a little further away
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                near[worn.get((spot[0] + dx, spot[1] + dy))] += 20 if abs(dx) + abs(dy) == 1 else 1
        least = min(near[n] for n in fits)
        best = sorted(n for n in fits if near[n] == least)
        pick = now if now in best else best[(spot[0] * 7 + spot[1] * 13) % len(best)]
        out[spot], worn[spot] = {pick}, pick
    return out, dict(without)


def find_tiles(tileset, what="", most=60):
    """[(number, words, uses)] of the loose tiles that show something, for the usual ground first"""
    loose = {n for looks in tileset.shapes.values() for n, _ in looks}
    return sorted(matching(tileset, loose, what) if what else loose)[:most]


def kinds_of(tileset):
    """Counter {kind: on how many loose tiles}"""
    loose = {n for looks in tileset.shapes.values() for n, _ in looks}
    return Counter(kind for n in loose for kind in shows(tileset, n))
