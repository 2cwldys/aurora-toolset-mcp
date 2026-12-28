"""Surfaces along a chain of bones: builds them, paints one picture for them that takes the colors of whoever wears it (.plt), hangs them on the bones, and works out how such
a chain follows the movements of a body of the game. It is told all forms, sizes and paints, and knows none itself."""
import hashlib
import math
import random
from pathlib import Path

import glb
import modelbox
import modeltext
import stage
from mender import cross, dot, less
from moves import at as at_time
from moves import back, between, product
from gamemodels import rotated
from gamepictures import dds, read_picture

DYE = {name: n for n, name in enumerate(modelbox.DYES)}
add = lambda a, b, much=1.0: tuple(p + q * much for p, q in zip(a, b))


# ---- a picture in the wearer's colors --------------------------------------------------------------------------
def grain(seed, across, along):
    """-> noise(u, v) from -1 to 1 that is the same at u = 0 and u = 1, with so many bumps across and along"""
    chance = random.Random(seed)
    grid = [[chance.uniform(-1, 1) for _ in range(across)] for _ in range(along + 2)]

    def noise(u, v):
        x, y = u % 1 * across, min(max(v, 0), 1) * along
        i, j = int(x), int(y)
        s, t = x - i, y - j
        s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
        a, b = grid[j], grid[j + 1]
        i, k = i % across, (i + 1) % across
        return (a[i] * (1 - s) + a[k] * s) * (1 - t) + (b[i] * (1 - s) + b[k] * s) * t
    return noise


def shaded(light, tint):
    """A gray picture in one color of its own, (red, green, blue) up to 255: what is light becomes nearly white"""
    from PIL import Image
    ramp = lambda c: [round(c * v / 140 if v < 140 else c + (255 - c) * min(1, (v - 140) / 150)) for v in range(256)]
    return Image.merge("RGBA", (*(light.point([min(255, v) for v in ramp(c)]) for c in tint), Image.new("L", light.size, 255)))


def picture_files(name, light, numbers, tint=None, colors=None):
    """{file: bytes}: a .plt that takes the colors of the wearer, or a .dds: in one color of its own (tint), or in just these of the wearer (colors: {dye: number}), from the same palettes as the body"""
    if tint or colors is not None:
        return {f"{name}.dds": dds(shaded(light, tint) if tint else modelbox.dyed(light, numbers, colors))}
    return {f"{name}.plt": modelbox.plt(light, numbers)}


class Sheet:
    """One picture for a surface, see picture_files. Its fields are given out from left to right, each as high as the picture"""
    def __init__(self, wide=256, high=512, tint=None):
        from PIL import Image
        self.size, self.used, self.fields, self.tint = (wide, high), 0, {}, tint
        self.light, self.numbers = Image.new("L", self.size, 120), Image.new("L", self.size, DYE["skin"])

    def field(self, name, wide, paint, high=(0.0, 1.0)):
        """wide: dots; paint(u, v) -> (light 0 to 255, a dye of modelbox.DYES); high: which part of the height, from below"""
        left, height = self.used, self.size[1]
        low, top = (round(h * height) for h in high)
        if high[1] >= 1:
            self.used += wide
        dots, which = self.light.load(), self.numbers.load()
        for y in range(low, top):
            for x in range(wide):
                light, dye = paint(min(1, max(0, (x - 1) / (wide - 3))), min(1, max(0, (y - low - 1) / (top - low - 3))))
                dots[left + x, height - 1 - y], which[left + x, height - 1 - y] = round(min(250, max(4, light))), DYE[dye]
        self.fields[name] = left, low, wide, top - low

    def at(self, name, u, v):
        left, low, wide, high = self.fields[name]
        return (left + 1.5 + u * (wide - 3)) / self.size[0], (low + 1.5 + v * (high - 3)) / self.size[1]

    def files(self, name, colors=None):
        return picture_files(name, self.light, self.numbers, self.tint, colors)

    def material(self, colors=None):
        """For a drawing. colors: {dye: number}"""
        return glb.Material("sheet", (1, 1, 1, 1), shaded(self.light, self.tint) if self.tint else modelbox.dyed(self.light, self.numbers, {"skin": 3, "hair": 5} | (colors or {})), False)


# ---- a surface around a path ------------------------------------------------------------------------------------
def heading(down, side=0.0):
    """The direction that points backwards from somebody, so many degrees down and to his right"""
    a, b = math.radians(down), math.radians(side)
    return math.sin(b) * math.cos(a), -math.cos(b) * math.cos(a), -math.sin(a)


def through(stops, at):
    """A value between [(place, value or values)], softly"""
    n = next((n for n in range(1, len(stops)) if at <= stops[n][0]), len(stops) - 1)
    (a, x), (b, y) = stops[n - 1], stops[n]
    t = min(1, max(0, (at - a) / max(b - a, 1e-9)))
    t = t * t * (3 - 2 * t)
    return x + (y - x) * t if isinstance(x, (int, float)) else tuple(p + (q - p) * t for p, q in zip(x, y))


class Limb:
    """Surfaces along a chain of bones, for each picture one: self.layers = [(Sheet, glb.Part)]. path: the joints, from the root to the tip; names: of the bones, one less than joints, or none if it is stiff"""
    def __init__(self, path, names):
        self.path, self.names, self.layers = [tuple(map(float, p)) for p in path], names, []
        self.long = [0.0]
        for a, b in zip(self.path, self.path[1:]):
            self.long.append(self.long[-1] + math.dist(a, b))

    def onto(self, sheet):
        """What is made from now on is painted with this one"""
        self.sheet, self.part = sheet, glb.Part(None, [], [], [], [])
        self.part.links = []
        self.layers.append((sheet, self.part))

    def seen(self, colors=None):
        """[glb.Part] for a drawing, in Blender's directions"""
        return [glb.Part(sheet.material(colors), [modelbox.FACING(p) for p in part.spots], part.normals, part.laid, part.faces) for sheet, part in self.layers]

    def spot(self, t):
        """Where the middle is at a part of the length, on a soft curve through the joints. Beyond the ends it goes straight on"""
        if t < 0 or t > 1:
            end = min(1, max(0, t))
            return add(self.spot(end), self.way(end), (t - end) * self.long[-1])
        far = t * self.long[-1]
        n = min(len(self.path) - 2, max(0, next((k for k, long in enumerate(self.long) if long > far), len(self.long)) - 1))
        s = (far - self.long[n]) / (self.long[n + 1] - self.long[n])
        p1, p2 = self.path[n], self.path[n + 1]
        p0 = self.path[n - 1] if n else add(p1, less(p1, p2))
        p3 = self.path[n + 2] if n + 2 < len(self.path) else add(p2, less(p2, p1))
        return tuple(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3) for a, b, c, d in zip(p0, p1, p2, p3))

    def way(self, t):
        a, b = max(0, min(t, 1) - 0.01), min(1, max(t, 0) + 0.01)
        return glb.unit(less(self.spot(b), self.spot(a)))

    def frame(self, t):
        """-> (the way it goes, to the right, up from its back)"""
        way = self.way(t)
        right = glb.unit(less((1.0, 0.0, 0.0), tuple(v * way[0] for v in way)))
        return way, right, cross(way, right)

    def held(self, t):
        """Which bones move what is there"""
        if not self.names:
            return {}
        x = min(len(self.names) - 1e-6, max(0, next((n + (t * self.long[-1] - a) / (b - a) for n, (a, b) in enumerate(zip(self.long, self.long[1:])) if t * self.long[-1] <= b), len(self.names)))) - 0.5
        n = max(0, min(len(self.names) - 1, math.floor(x)))
        much = min(1, max(0, x - n)) if n + 1 < len(self.names) else 0
        return {name: m for name, m in ((self.names[n], 1 - much), (self.names[min(n + 1, len(self.names) - 1)], much)) if m > 0.001}

    def corner(self, spot, normal, laid, t):
        part = self.part
        part.spots.append(spot), part.normals.append(glb.unit(normal)), part.laid.append(laid), part.links.append(self.held(t) if isinstance(t, (int, float)) else t)
        return len(part.spots) - 1

    def face(self, a, b, c):
        """The side of its normals is the outside"""
        p, q, r = (self.part.spots[n] for n in (a, b, c))
        flat = cross(less(q, p), less(r, p))
        if dot(flat, flat) > 1e-16:
            self.part.faces.append((a, b, c) if sum(dot(flat, self.part.normals[n]) for n in (a, b, c)) > 0 else (a, c, b))

    def grid(self, rows):
        for one, two in zip(rows, rows[1:]):
            for n in range(len(one) - 1):
                self.face(one[n], one[n + 1], two[n + 1])
                self.face(one[n], two[n + 1], two[n])

    def tube(self, thick, field, rings=16, sides=10, start=0.0, end=1.0, bump=None, field_to=1.0):
        """thick: [(part of the length, (half its width, half its height))]; its back is in the middle of the field, the seam runs along the belly. bump(t, u): how much thicker;
        field_to: how far up the field it ends"""
        rows, many = [], [start + (end - start) * n / rings for n in range(rings + 1)]
        for t in many:
            (way, right, up), middle, (w, h) = self.frame(t), self.spot(t), through(thick, t)
            step = 0.01
            slope = [(a - b) / (2 * step * self.long[-1]) for a, b in zip(through(thick, t + step), through(thick, t - step))]
            row = []
            for n in range(sides + 1):
                u = n / sides
                x, y = -math.sin(2 * math.pi * u), -math.cos(2 * math.pi * u)
                more = bump(t, u) if bump else 1
                spot = add(add(middle, right, x * w * more), up, y * h * more)
                normal = add(add(tuple(v * x / w for v in right), up, y / h), way, -(x * x * slope[0] / w + y * y * slope[1] / h))
                row.append(self.corner(spot, normal, self.sheet.at(field, u, (t - start) / (end - start) * field_to), t))
            rows.append(row)
        self.grid(rows)

    def closed(self, t, field, long, thick, sides=10):
        """A round end behind the last ring"""
        way, right, up = self.frame(t)
        tip = self.corner(add(self.spot(t), way, long), way, self.sheet.at(field, 0.5, 1), t)
        row = []
        for n in range(sides + 1):
            x, y = -math.sin(2 * math.pi * n / sides), -math.cos(2 * math.pi * n / sides)
            row.append(self.corner(add(add(self.spot(t), right, x * thick[0]), up, y * thick[1]), add(add(way, right, x), up, y), self.sheet.at(field, n / sides, 0.97), t))
        for a, b in zip(row, row[1:]):
            self.face(a, b, tip)

    def leaf(self, field, outline, thick, start, end, across=None, bend=0.0):
        """A flat blade with a rib in its middle, along the path: outline [(part from start to end, half its width)]. across: which way it is wide; bend: how far its edges
        hang towards the belly, for its width"""
        rows = {1: [], -1: []}
        for s, wide in outline:
            t = start + (end - start) * s
            (way, right, up), middle = self.frame(t), self.spot(t)
            right, up = (up, tuple(-v for v in right)) if across == "up" else (right, up)
            rib = thick * math.sin(math.pi * min(1, max(0.02, 0.12 + 0.88 * s))) ** 0.7
            for side, store in rows.items():
                row = []
                for x in (-1, 0, 1):
                    spot = add(add(middle, right, x * wide), up, (side * rib if x == 0 else 0) - bend * wide * abs(x))
                    row.append(self.corner(spot, add(add(tuple(side * v for v in up), right, 0.45 * x), way, 0.0), self.sheet.at(field, 0.5 + x * 0.5, s), t))
                store.append(row)
        for store in rows.values():
            self.grid(store)

    def cone(self, field, base, tip, radius, held, sides=6, bent=None, flat=1.0, steps=1, spread=(0.0, 1.0)):
        """A spike, a claw, a tuft. held: a part of the length, or {bone: how much}; bent: a spot it leans towards on its way; flat: how thick for its width"""
        middle = bent or tuple((a + b) / 2 for a, b in zip(base, tip))
        point = lambda s: tuple((1 - s) ** 2 * a + 2 * s * (1 - s) * b + s * s * c for a, b, c in zip(base, middle, tip))
        rows, last = [], glb.unit(less(tip, base))
        for k in range(steps + (steps > 1)):
            s = k / max(steps, 1) if steps > 1 else 0
            way = glb.unit(less(point(min(1, s + 0.05)), point(max(0, s - 0.05))))
            right = glb.unit(cross(way, (0.0, 0.0, 1.0) if abs(way[2]) < 0.9 else (0.0, 1.0, 0.0)))
            up, r = cross(right, way), radius * (1 - s) ** 0.85
            if s >= 0.999:
                break
            rows.append([self.corner(add(add(point(s), right, math.cos(a) * r), up, math.sin(a) * r * flat), add(add(tuple(0.35 * v for v in way), right, math.cos(a) * flat), up, math.sin(a)),
                                     self.sheet.at(field, spread[0] + (spread[1] - spread[0]) * n / sides, s), held) for n in range(sides + 1) for a in (2 * math.pi * n / sides,)])
        self.grid(rows)
        for a, b in zip(rows[-1], rows[-1][1:]):
            u, _ = self.part.laid[a]
            self.face(a, b, self.corner(tip, add(last, self.part.normals[a]), (u, self.sheet.at(field, 0, 1)[1]), held))

    def sized(self, size):
        """All of it so much larger or smaller"""
        self.layers = [(sheet, part.moved(lambda p: tuple(v * size for v in p))) for sheet, part in self.layers]
        self.path, self.long = [tuple(v * size for v in p) for p in self.path], [v * size for v in self.long]
        return self

    def bones(self, above, base=None, thick=0.01):
        """The bones as nodes, with the hard pieces that nobody sees and that throw the shadow"""
        out, base = [], base or (0.0, 0.0, 0.0)
        for n, name in enumerate(self.names):
            here, long = less(self.path[n], self.path[n - 1] if n else base), less(self.path[n + 1], self.path[n])
            right = glb.unit(cross(glb.unit(long), (0.0, 0.0, 1.0) if abs(glb.unit(long)[2]) < 0.9 else (1.0, 0.0, 0.0)))
            up, spots, normals = cross(right, glb.unit(long)), [], []
            for end in ((0.0, 0.0, 0.0), long):
                for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    normals.append(add(tuple(v * x for v in right), up, y))
                    spots.append(add(end, normals[-1], thick))
            faces = [f for k in range(4) for f in ((k, (k + 1) % 4, 4 + (k + 1) % 4), (k, 4 + (k + 1) % 4, 4 + k))]
            faces = [(a, b, c) if dot(cross(less(spots[b], spots[a]), less(spots[c], spots[a])), normals[a]) > 0 else (a, c, b) for a, b, c in faces]
            shade = glb.Part(glb.Material("none", (1, 1, 1, 1), None, False), spots, normals, [(0.0, 0.0)] * 8, faces)
            text = modelbox.mesh(shade, name, self.names[n - 1] if n else above, "NULL", seen=False)
            out.append(text.replace("  position 0 0 0", "  position " + " ".join(f"{v:.5f}" for v in here), 1))
        return out


# ---- put onto a model that is there ---------------------------------------------------------------------------------
SECTORS = 48


def seen_from(faces, start):
    """What outermost() needs of [(spot, spot, spot)], worked out once for all rays that begin there: a head of hair sends thousands of them -> [the surfaces of each sector around the start, for a ray
    meets none of the others]"""
    out = [[] for _ in range(SECTORS)]
    for a, b, c in faces:
        one, flat = from_there((a, b, c), start), [less(p, start)[:2] for p in (a, b, c)]
        turns = sorted(math.atan2(y, x) / math.tau * SECTORS for x, y in flat)
        gaps = [(turns[(n + 1) % 3] - turns[n]) % SECTORS or (SECTORS if turns[0] == turns[2] and n == 2 else 0) for n in range(3)]
        n = max(range(3), key=gaps.__getitem__)  # it lies on the other side of the widest gap
        if gaps[n] < SECTORS / 2 + 0.01 or min(math.hypot(*p) for p in flat) < 1e-9:  # it lies right above or below the start: every ray could meet it
            for some in out:
                some.append(one)
            continue
        first = math.floor(turns[(n + 1) % 3] - 0.01)
        for k in range(first, math.floor(turns[(n + 1) % 3] + SECTORS - gaps[n] + 0.01) + 1):
            out[k % SECTORS].append(one)
    return out


def from_there(face, start):
    """What last_of() needs of a surface for all rays that begin at start"""
    a, b, c = face
    e, f, t = less(b, a), less(c, a), less(start, a)
    q = cross(t, e)
    return *cross(f, e), *cross(f, t), *q, dot(f, q)


def slices(faces, axis, many=64):
    """[(spot, spot, spot)] cut along x (0) or z (2): a level or an upright ray stays in one slice of them -> what one_ray() needs"""
    low, high = min(p[axis] for one in faces for p in one), max(p[axis] for one in faces for p in one)
    out, wide = [[] for _ in range(many)], (high - low) / many or 1.0
    for one in faces:
        ends = [(p[axis] - low) / wide for p in one]
        for k in range(max(0, math.floor(min(ends) - 0.01)), min(many - 1, math.floor(max(ends) + 0.01)) + 1):
            out[k].append(one)
    return axis, low, wide, out


def one_ray(cut, start, way):
    """As farthest(), for a place from which only a few rays begin: seen_from() would sort all surfaces around it first. cut: of slices(), along an axis in which the ray doesn't move"""
    axis, low, wide, some = cut
    k = math.floor((start[axis] - low) / wide)
    return last_of([from_there(one, start) for one in some[min(k, len(some) - 1)]], way) if 0 <= k <= len(some) else None


def farthest(seen, way):
    """How far away the last of these surfaces lies that a ray meets, or None. seen: of seen_from"""
    return last_of(seen[math.floor(math.atan2(way[1], way[0]) / math.tau * SECTORS) % SECTORS], way)


def last_of(some, way):
    out, (x, y, z) = None, way
    for ex, ey, ez, tx, ty, tz, qx, qy, qz, depth in some:
        whole = x * ex + y * ey + z * ez
        if abs(whole) < 1e-12:
            continue
        u = (x * tx + y * ty + z * tz) / whole
        if u < 0 or u > 1:
            continue
        v = (x * qx + y * qy + z * qz) / whole
        if v >= 0 and u + v <= 1 and (far := depth / whole) > 0 and (out is None or far > out):
            out = far
    return out


def outermost(faces, start, way):
    """How far away the last surface lies that a ray meets, or None. faces: [(spot, spot, spot)]. For many rays from one place: seen_from and farthest"""
    return farthest(seen_from(faces, start), way)


def surface(model):
    """[(spot, spot, spot)] of all that is seen of a model, in its own place"""
    ways = model.ways()
    return [tuple(ways[node](tuple(float(v) for v in node.tables["verts"][int(c)][:3])) for c in face[:3]) for node in model.nodes if stage.is_seen(node) for face in node.tables["faces"]]


def with_more(model, name, limb, note="", colors=None, find=None):
    """{file: bytes} of a part of a body, such as a head, under a new name, with surfaces added to it: [(Sheet, glb.Part)], which swing where they are soft. note: a line that stands in the file. All of it shares one picture
    with the name of the model, for the toolset and the game show any other on a part of the body like silver: a .plt that takes the colors of the wearer, or, if a surface has a color of its own,
    a .dds in colors: {dye: number}. find: gives the bytes of a file, for the .plt it has"""
    from PIL import Image
    old, more = model.nodes[0].name, []
    seen = [node for node in model.nodes if "tverts" in node.tables and node.values.get("bitmap")]
    paint = next((data for node in seen if (data := find(f"{str(node.values['bitmap'][0]).lower()}.plt"))), None)
    light, numbers = modelbox.painted("", paint) if paint else (Image.new("L", (64, 64), 128), Image.new("L", (64, 64), DYE["skin"]))
    laid = [[float(v) for v in row[:2]] for node in seen for row in node.tables["tverts"]]
    low, high = [math.floor(min((p[k] for p in laid), default=0) + 0.02) for k in (0, 1)], [math.ceil(max((p[k] for p in laid), default=1) - 0.02) for k in (0, 1)]
    many = [max(1, b - a) for a, b in zip(low, high)]  # some heads of the game go on over the edge of their picture
    (w, h), side = light.size, 2 ** math.ceil(math.log2(max(light.size)))  # the smaller versions of a .dds halve them
    fields = 2 ** math.ceil(math.log2(1 + len(limb)))
    page = {"L": Image.new("L", (side * fields, side), 120), "N": Image.new("L", (side * fields, side), DYE["skin"])}
    for kind, picture in (("L", light.convert("L")), ("N", numbers)):
        tiles = Image.new("L", (w * many[0], h * many[1]))
        for x in range(many[0]):
            for y in range(many[1]):
                tiles.paste(picture, (x * w, y * h))
        page[kind].paste(tiles.resize((side, side), Image.Resampling.NEAREST if kind == "N" else Image.Resampling.LANCZOS), (0, 0))
    for node in model.nodes:
        if node in seen:
            node.values["bitmap"] = [name]
            node.tables["tverts"] = [[(float(row[0]) - low[0]) / many[0] / fields, (float(row[1]) - low[1]) / many[1], *row[2:]] for row in node.tables["tverts"]]
        node.name = name if node.name == old else node.name
        node.parent = name if (node.parent or "").lower() == old.lower() else node.parent
    whole, own = modelbox.dyed(page["L"], page["N"], colors or {}).convert("RGBA"), any(sheet.tint for sheet, _ in limb)
    for n, (sheet, part) in enumerate(limb, 1):
        for kind, picture, how in (("L", sheet.light, Image.Resampling.LANCZOS), ("N", sheet.numbers, Image.Resampling.NEAREST)):
            page[kind].paste(picture.resize((side, side), how), (n * side, 0))
        if own:
            whole.paste(sheet.material(colors).picture.convert("RGBA").resize((side, side), Image.Resampling.LANCZOS), (n * side, 0))
        added = glb.Part(glb.Material(name, (1, 1, 1, 1), None, False), part.spots, part.normals, [((n + u) / fields, v) for u, v in part.laid], part.faces)
        added.soft, added.sway = part.soft, part.sway
        more.append(modelbox.mesh(added, f"{name}_m{n}", name, name))
    model.name, model.more = name, [*model.more, *more]
    picture = {f"{name}.dds": dds(whole)} if own else {f"{name}.plt": modelbox.plt(page["L"], page["N"])}
    return picture | {f"{name}.mdl": noted(note, modeltext.write(model))}


# ---- how it sways -------------------------------------------------------------------------------------------------
class Gait:
    """The movements of a body of the game, as far as they concern what hangs behind it. joint: the one it hangs on"""
    LEGS = (("lthigh_g", "lshin_g", 0.1), ("lshin_g", "lfoot_g", 0.075), ("rthigh_g", "rshin_g", 0.1), ("rshin_g", "rfoot_g", 0.075))
    CLOAK = ("cm1_g", "cm2_g", "cm3_g", "cm4_g")

    def __init__(self, body, pictures, joint):
        model = pictures.model(body)
        chain = {node.name.lower(): node for node in model.nodes}
        needed, self.joint = set(), joint
        for name in (joint, "lfoot_g", "rfoot_g", *self.CLOAK):
            while name and name in chain:
                needed.add(name)
                name = (chain[name].parent or "").lower()
        self.nodes, self.moves = [n for n in model.nodes if n.name.lower() in needed], stage.moves_of(model, pictures)

    def frames(self, changes, seconds, step):
        """[{joint: (spot, turn)}] for each moment"""
        keyed = {node.name.lower(): {kind: [(k[0], k[1:]) for k in rows] for kind, rows in changes.get(node.name.lower(), {}).items() if kind in ("turn", "place")} for node in self.nodes}
        mix = lambda a, b, part: tuple(x + (y - x) * part for x, y in zip(a, b))
        out, many = [], max(1, round(seconds / step))
        for n in range(many + 1):
            now, time = {}, seconds * n / many
            for node in self.nodes:
                name, (spot, turn) = node.name.lower(), node.place
                turn = at_time(rows, time, between) if (rows := keyed[name].get("turn")) else turn
                spot = at_time(rows, time, mix) if (rows := keyed[name].get("place")) else spot
                if above := now.get((node.parent or "").lower()):
                    spot, turn = add(above[0], rotated(spot, above[1])), product(above[1], turn)
                now[name] = tuple(spot), tuple(turn)
            out.append(now)
        return out


def turned_to(a, b, most=1.0):
    """The shortest turn that brings direction a to b, at most so many radians"""
    axis, c = cross(a, b), max(-1.0, min(1.0, dot(a, b)))
    long = math.sqrt(dot(axis, axis))
    if long < 1e-7:
        return 0.0, 0.0, 0.0, 1.0
    half = min(math.acos(c), most) / 2
    return (*(v / long * math.sin(half) for v in axis), math.cos(half))


def swung(gait, path, thick, step=1 / 24, stiff=(0.5, 0.12), damp=0.8, alive=7.0, cloak=False):
    """[(name, seconds, blend, [{seconds: turn} for each bone])]: how a chain of bones follows each movement of the body: it keeps its form like something with muscles, is late like
    something with weight, and goes around the legs and never into the ground. alive: how many degrees it moves by itself while the body rests; cloak: it stays under one"""
    many = len(path) - 1
    ways, longs = [glb.unit(less(b, a)) for a, b in zip(path, path[1:])], [math.dist(a, b) for a, b in zip(path, path[1:])]
    pull = [stiff[0] + (stiff[1] - stiff[0]) * n / max(1, many - 1) for n in range(many)]
    out, down = [], (0.0, 0.0, -1.0)
    for name, seconds, _, changes in gait.moves:
        frames = gait.frames(changes, seconds, step)
        first, last = frames[0], frames[-1]
        loops = seconds > 0.3 and all(math.dist(first[j][0], last[j][0]) < 0.02 for j in (gait.joint, "lfoot_g", "rfoot_g") if j in first) and abs(sum(a * b for a, b in zip(first[gait.joint][1], last[gait.joint][1]))) > 0.999
        limp = any(word in name for word in ("die", "deadfnt", "deadbck", "spasm"))
        idle = alive if loops and not limp and "ps" != name[-2:] else 0.0
        order = [*range(len(frames) - 1)] * 3 + [len(frames) - 1] if loops else [0] * (60 if limp else 14) + [*range(len(frames))]
        spots = was = None
        kept, start = [], len(order) - len(frames)
        for count, k in enumerate(order):
            now = frames[k]
            root, turn = now[gait.joint]
            legs = [(now[a][0], now[b][0], r) for a, b, r in gait.LEGS if a in now and b in now]
            sheet = [now[j][0] for j in gait.CLOAK if j in now] if cloak else []
            behind = rotated((0.0, -1.0, 0.0), now[gait.joint][1])
            joints, whole, turns, before = [add(root, rotated(path[0], turn))], turn, [], spots
            spots = []
            wave = 2 * math.pi * k / max(1, len(frames) - 1)
            for n in range(many):
                rest = ways[n]
                if idle:
                    side = math.radians(idle) * (0.35 + 0.65 * n / many) * math.sin(wave - 0.75 * n)
                    rest = glb.unit(add(rest, (1.0, 0.0, 0.0), side))
                aim = add(joints[-1], rotated(rest, whole), longs[n])
                if before is None:
                    spot = aim
                else:
                    moved = tuple((a - b) * damp for a, b in zip(before[n], was[n])) if was else (0.0, 0.0, 0.0)
                    gone = min(1.0, max(0.0, (0.7 - root[2]) / 0.4)) if limp else 0.0  # who lies there has no strength left
                    spot = add(add(before[n], moved), less(aim, add(before[n], moved)), pull[n] * (1 - 0.93 * gone))
                    spot = add(spot, down, 0.022 * gone)
                for again in range(2):
                    for a, b, r in legs if n else ():
                        line = less(b, a)
                        much = min(1, max(0, dot(less(spot, a), line) / max(dot(line, line), 1e-9)))
                        off = less(spot, add(a, line, much))
                        far, need = math.sqrt(dot(off, off)), r + thick[n]
                        if far < need:  # out to the back rather than to a side, or it would change sides at each step
                            spot = add(spot, glb.unit(add(glb.unit(off) if far > 1e-6 else behind, behind, 1.2)), need - far)
                    if len(sheet) > 1:
                        for a, b in zip(sheet, sheet[1:]):
                            if min(a[2], b[2]) - 0.03 <= spot[2] <= max(a[2], b[2]):
                                on = add(a, less(b, a), min(1, max(0, (spot[2] - a[2]) / min(-1e-6, b[2] - a[2]))))
                                over = dot(less(spot, on), behind) + thick[n] + 0.015
                                spot = add(spot, behind, -over) if over > 0 else spot
                    spot = add(joints[-1], glb.unit(less(spot, joints[-1])), longs[n])
                    low = thick[n] + 0.012
                    if spot[2] < low:
                        rise = min(1.0, max(-1.0, (low - joints[-1][2]) / longs[n]))
                        flat = less(spot, joints[-1])
                        flat = glb.unit((flat[0], flat[1], 0.0)) if math.hypot(flat[0], flat[1]) > 1e-4 else glb.unit((behind[0], behind[1], 0.0))
                        level = math.sqrt(1 - rise * rise)
                        spot = add(joints[-1], (flat[0] * level, flat[1] * level, rise), longs[n])
                turn_ = turned_to(ways[n], rotated(glb.unit(less(spot, joints[-1])), back(whole)), 1.1)
                whole = product(whole, turn_)
                spot = add(joints[-1], rotated(ways[n], whole), longs[n])
                turns.append(turn_)
                spots.append(spot)
                joints.append(spot)
            was = before
            if count >= start:
                kept.append(turns)
        if loops:
            kept[-1] = kept[0]
        times = [seconds * n / max(1, len(kept) - 1) for n in range(len(kept))]
        out.append((name, seconds, 0.25, [thinned(times, [row[n] for row in kept]) for n in range(many)]))
    return out


def thinned(times, turns, error=0.045):
    """Only the moments that matter: between them it goes straight on"""
    keep, todo = {0, len(times) - 1}, [(0, len(times) - 1)]
    while todo:
        a, b = todo.pop()
        worst, where = error, None
        for n in range(a + 1, b):
            guess = between(turns[a], turns[b], (times[n] - times[a]) / (times[b] - times[a]))
            off = 2 * math.acos(min(1.0, abs(sum(p * q for p, q in zip(guess, turns[n])))))
            if off > worst:
                worst, where = off, n
        if where is not None:
            keep.add(where)
            todo += [(a, where), (where, b)]
    return [(times[n], turns[n]) for n in sorted(keep)]


def moves_text(moves, model, root, names, above):
    """The movements for a model of that name: its bones hang on the node above"""
    out = []
    for name, seconds, blend, bones in moves:
        out += [f"newanim {name} {model}", f"  length {seconds:.4f}", f"  transtime {blend:g}", f"  animroot {model}", f"  node dummy {model}\n    parent NULL\n  endnode", f"  node dummy {above}\n    parent {root}\n  endnode"]
        for n, (bone, keys) in enumerate(zip(names, bones)):
            out += [f"  node dummy {bone}", f"    parent {names[n - 1] if n else above}", f"    orientationkey {len(keys)}"]
            for time, turn in keys:
                x, y, z, angle = modeltext.axis_angle(turn)
                out.append(f"      {time:.3g} {x:.2f} {y:.2f} {z:.2f} {angle:.2f}")
            out.append("  endnode")
        out.append(f"doneanim {name} {model}")
    return out


def sway_model(name, path, names, above, moves):
    """A model of bones alone, whose movements others borrow"""
    bones = Limb(path, names).bones(above)
    return modelbox.model(name, [modelbox.dummy(above, name, (0, 0, 0)), *bones], moves=moves_text(moves, name, name, names, above))


def limb_files(name, limb, above, over="NULL", colors=None, note=""):
    """{file: bytes} of a model that hangs on a joint of that name. over: the model whose movements it borrows; colors: {dye: number}, see picture_files; note: a line that stands in the file"""
    skins, files = [], {}
    for n, (sheet, part) in enumerate(limb.layers):
        picture = name + "ab"[n]
        files |= sheet.files(picture, colors)
        part.material = glb.Material(picture, (1, 1, 1, 1), None, False)
        skins.append(modelbox.mesh(part, f"{name}_s{n}", name, picture))
    return files | {f"{name}.mdl": noted(note, modelbox.model(name, [modelbox.dummy(above, name, (0, 0, 0)), *limb.bones(above), *skins], over=over))}


def noted(note, data):
    return (f"# {note}\n".encode() if note else b"") + data


# ---- a model of the game in other colors -----------------------------------------------------------------------------
def gray_of(picture, area, size, middle, wide):
    """A part (left, right, low, high) of a picture in gray, so bright that a color laid over it looks like itself. middle, wide: the light it gets, and how far it goes to both sides"""
    from PIL import Image
    (w, h), (left, right, low, high) = picture.size, area
    page = Image.new("L", (round(3 * w), round(3 * h)))
    flat = Image.new("RGBA", picture.size, (0, 0, 0, 255))
    flat.alpha_composite(picture)
    for x in range(3):
        for y in range(3):
            page.paste(flat.convert("L"), (x * w, y * h))
    part = page.crop((round((1 + left) * w), round((2 - high) * h), round((1 + right) * w), round((2 - low) * h))).resize(size, Image.Resampling.LANCZOS)
    dots = sorted(v for v in part.tobytes() if v > 24) or [128]  # what is black around it isn't on it
    mean, spread = dots[len(dots) // 2], max(12, (dots[len(dots) * 9 // 10] - dots[len(dots) // 10]) / 2)
    return part.point([round(min(235, max(14, middle + (v - mean) * wide / spread))) for v in range(256)])


def recolored(source, name, find, dye=None, tint=None, middle=132, wide=48, colors=None, note=""):
    """{file: bytes} of a copy of a model of the game that takes a color of the wearer (dye) or has one of its own (tint). It borrows the movements of the source.
    find: gives the bytes of a file, or None; colors: {dye: number}, see picture_files; note: a line that stands in the file"""
    model, files, pictures = modeltext.read(find(f"{source}.mdl")), {}, {}
    old = model.nodes[0].name.lower()
    for node in model.nodes:
        picture = str((node.values.get("bitmap") or ["null"])[0]).lower()
        if stage.is_seen(node) and picture != "null" and node.tables.get("tverts"):
            pictures.setdefault(picture, []).append(node)
        elif node.kind in stage.SEEN and picture == "null":
            node.values["render"] = [0]
        elif node.kind in stage.SEEN:
            node.values["bitmap"] = ["NULL"]
    for n, (picture, nodes) in enumerate(pictures.items()):
        ending = next((e for e in ("dds", "tga") if find(f"{picture}.{e}")), None)
        if not ending:
            continue
        laid = [row for node in nodes for row in node.tables["tverts"]]
        area = [f(float(row[k]) for row in laid) for k in (0, 1) for f in (min, max)]
        light = gray_of(read_picture(find(f"{picture}.{ending}"), f".{ending}"), area, (256, 256), middle, wide)
        new = name + "ab"[n]
        files |= picture_files(new, light, light.point([DYE[dye or "skin"]] * 256), tint, colors)
        for node in nodes:
            node.values["bitmap"] = [new]
            node.tables["tverts"] = [[(float(u) - area[0]) / max(1e-6, area[1] - area[0]), (float(v) - area[2]) / max(1e-6, area[3] - area[2]), 0] for u, v, *_ in node.tables["tverts"]]
    for node in model.nodes:
        node.name = name if node.name.lower() == old else node.name
        node.parent = name if (node.parent or "").lower() == old else node.parent
    model.over = source if model.moves else model.over
    model.name, model.moves = name, []
    return files | {f"{name}.mdl": noted(note, modeltext.write(model))}


def kept_file(folder, key, make):
    """What takes some seconds to work out is kept"""
    path = Path(folder) / f"{hashlib.sha1(repr(key).encode()).hexdigest()[:16]}.bin"
    if path.is_file():
        return path.read_bytes()
    data = make()
    path.parent.mkdir(parents=True, exist_ok=True)
    stage.keep(path, data)
    return data
