"""New things from words, without Blender: ready-made shapes ("chest", "pillar"), put together from a few simple bodies with proper edges, and one picture for all
of it with the shadows of its corners. The materials and patterns are painted by paintbox.py. A person's words in, parts as from a .glb out."""
import contextlib
import math
import random
from collections import defaultdict
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFilter, ImageStat

import gamepictures
import glb
import paintbox
from mender import across, cross, dot, less

LARGE = 2.6      # m: larger sides are laid out in several equal pieces
SHARP = 512      # dots for a meter, if there is room
PAGE = 1024      # the largest picture
AROUND = 8       # dots of each piece that go on beyond its edge, so that nothing of its neighbor shows from far away
STILL = (((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0))


class Look(NamedTuple):
    """What a surface is made of. unit: how large the parts of its pattern are, in meters; light: what the patterns in lit are made of, if they glow"""
    stuff: paintbox.Stuff
    patterns: tuple = ()
    trim: paintbox.Stuff | None = None
    unit: float = 0.25
    grain: str = ""
    light: paintbox.Stuff | None = None
    lit: tuple = ()
    text: str = ""  # what the pattern "text" writes

    def with_(self, *patterns, **more):
        return self._replace(patterns=patterns, **more)


class Leaves(NamedTuple):
    """A picture with gaps, for what is no body: leaves, needles, moss that hangs down"""
    picture: str                   # its name in the game
    strong: float = 1.0            # its light
    color: tuple | None = None     # it gets this one, None: it has its own
    part: tuple = (0.0, 0.0, 1.0, 1.0)  # which part of it, from its left lower corner

    def drawn(self, side=256):
        """Its picture. Where the game has none of that name, some leaves are painted"""
        try:
            page = gamepictures.opened(self.picture)
        except ValueError:
            page = painted_leaves()
        page = page.crop((round(self.part[0] * page.width), round((1 - self.part[3]) * page.height), round(self.part[2] * page.width), round((1 - self.part[1]) * page.height)))
        page = page.resize((side, side), Image.Resampling.LANCZOS)
        clear, light = page.getchannel("A"), page.convert("RGB")
        if self.color:
            gray = light.convert("L")
            mean = ImageStat.Stat(gray, clear).mean[0] or 1
            light = Image.merge("RGB", [gray.point(lambda v, c=c: min(255, round(c * v / mean))) for c in self.color])
        light = light.point(lambda v: min(255, round(v * self.strong)))
        return Image.merge("RGBA", (*light.split(), clear.point(lambda v: 255 if v > 96 else 0)))


def painted_leaves(side=256):
    """A tuft of leaves for a game without such a picture"""
    page, chance = Image.new("RGBA", (side, side), (58, 84, 38, 0)), random.Random(3)
    draw = ImageDraw.Draw(page)
    for _ in range(420):
        a, far, long, way = chance.uniform(0, 6.28), 0.44 * side * math.sqrt(chance.random()), side * chance.uniform(0.035, 0.06), chance.uniform(0, 6.28)
        x, y, much = side / 2 + far * math.cos(a), side / 2 + far * math.sin(a), chance.uniform(0.7, 1.35)
        tip = lambda t, w: (x + long * t * math.cos(way) - w * long * math.sin(way), y + long * t * math.sin(way) + w * long * math.cos(way))
        draw.polygon([tip(-1, 0), tip(0, 0.45), tip(1, 0), tip(0, -0.45)], fill=(round(58 * much), round(92 * much), round(38 * much), 255))
    return page


class Field(NamedTuple):
    """A piece of surface, flat or unrolled, with a place of its own in the picture. Pieces that are alike share one"""
    wide: float
    high: float
    look: Look
    around: bool
    worn: bool
    side: str = ""  # "top" or "under": they get other light than the sides


def turned_by(turn, mirror=""):
    """Rows of a matrix: degrees around x, then y, then z; mirror: "x" or "y" """
    (a, b, c), (d, e, f) = ([math.cos(math.radians(v)) for v in turn], [math.sin(math.radians(v)) for v in turn])
    rows = ((b * c, d * e * c - a * f, a * e * c + d * f), (b * f, d * e * f + a * c, a * e * f - d * c), (-e, d * b, a * b))
    return tuple(tuple(-v if mirror and i == "xyz".index(mirror) else v for v in row) for i, row in enumerate(rows))


def ears(outline):
    """Triangles [(a, b, c)] that fill an outline, which runs against the clock"""
    left, out = list(range(len(outline))), []
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            p, q, r = outline[a], outline[b], outline[c]
            if side(p, q, r) > 1e-12 and not any(side(p, q, o) >= -1e-12 and side(q, r, o) >= -1e-12 and side(r, p, o) >= -1e-12 for n in left if n not in (a, b, c)
                                                 for o in (outline[n],) if o not in (p, q, r)):
                out.append((a, b, c))
                del left[i]
                break
        else:  # nothing fits any more: what is left has no surface
            left.pop()
    return out + [tuple(left)]


class Builder:
    """Collects triangles: each lies in a Field, and belongs to an object by its name. seed: for what is made by chance; sides: how many, if somebody says it"""
    def __init__(self, main, trim, seed=0, sides=None):
        self.main, self.trim, self.plain, self.seed, self.sides = main, trim, main and main.with_(), seed, sides
        self.leaves = []  # (name, Leaves, [(spot, where in the picture)] * 4, the way of the light)
        self.others, self.faces, self.name, self.place, self.prefix, self.size, self.other, self.light = [], [], "body", STILL, "", 1.0, None, ""  # prefix: before the names of what moves, if there are several things; size: of all of it

    # ---- what things are made of ----
    @staticmethod
    def stuff(words):
        return paintbox.stuff(words)

    def fire(self, *patterns, other="glowing yellow light"):
        """What burns: in the color somebody wants, or as fire does"""
        return self.look(self.light.replace(" light", " lava") if self.light and other == "lava" else self.light or other, *patterns)

    def look(self, words, *patterns, **more):
        """Another material, by its name"""
        return Look(paintbox.stuff(words), patterns, unit=self.main.unit)._replace(**more)

    # ---- where things are ----
    @contextlib.contextmanager
    def put(self, at=(0, 0, 0), turn=(0, 0, 0), mirror="", name=None, axes=None):
        """axes: where x, y and z point there, instead of turn"""
        before = self.place, self.name
        rows, spot = self.place
        inner = tuple(zip(*axes)) if axes else turned_by(turn, mirror)
        self.place = tuple(tuple(sum(row[k] * inner[k][i] for k in range(3)) for i in range(3)) for row in rows), self.spot(at)
        self.name = self.prefix + name if name else self.name
        yield self
        self.place, self.name = before

    @contextlib.contextmanager
    def rough(self, much, size, seed=0, smooth=True, floor=None):
        """What is made inside is bent by chance, by up to so many meters, in bumps of about that size: rocks, sacks, heaps. floor: nothing goes below that"""
        first = len(self.faces)
        yield self
        chance = random.Random(seed)
        waves = [(tuple(chance.gauss(0, 2.4 / size) for _ in range(3)), chance.uniform(0, 6.28), glb.unit(tuple(chance.gauss(0, 1) for _ in range(3)))) for _ in range(9)]
        moved = {}
        for _, _, rows in self.faces[first:]:
            for p, _, _ in rows:
                key = tuple(round(v, 5) for v in p)
                if key not in moved:
                    push = [math.sin(dot(k, p) + t) for k, t, _ in waves]
                    x, y, z = (v + much * sum(s * w[2][i] for s, w in zip(push, waves)) / 3 for i, v in enumerate(p))
                    moved[key] = x, y, z if floor is None else max(z, floor)
        self.moved(first, moved, smooth)

    @contextlib.contextmanager
    def bent(self, to):
        """What is made inside is bent: to is asked for each of its corners, as (x, y, z) here, and tells where that goes. The ribs of a pumpkin"""
        first, (rows, at) = len(self.faces), self.place
        yield self
        moved = {}
        for p in (p for _, _, corners in self.faces[first:] for p, _, _ in corners):
            key = tuple(round(v, 5) for v in p)
            if key not in moved:
                off = [v - w for v, w in zip(p, at)]
                moved[key] = self.spot(to(*(sum(rows[k][i] * off[k] for k in range(3)) for i in range(3))))
        self.moved(first, moved, True)

    def moved(self, first, moved, smooth):
        """The faces from the first one on get their corners where moved says, and take the light as they lie now"""
        ways = defaultdict(lambda: (0.0, 0.0, 0.0))
        for n, (name, field, rows) in enumerate(self.faces[first:], first):
            rows = [(moved[tuple(round(v, 5) for v in p)], way, laid) for p, way, laid in rows]
            self.faces[n] = name, field, rows
            flat = across(*(p for p, _, _ in rows))
            for p, _, _ in rows:
                ways[p] = tuple(a + b for a, b in zip(ways[p], flat))
        if smooth:
            for n, (name, field, rows) in enumerate(self.faces[first:], first):
                flat = glb.unit(across(*(p for p, _, _ in rows)))
                self.faces[n] = name, field, [(p, way if dot(way := glb.unit(ways[p]), flat) > 0.4 else flat, laid) for p, _, laid in rows]

    @staticmethod
    def towards(way, roll=0.0):
        """Where x, y and z point if z looks that way"""
        way = glb.unit(way)
        side = glb.unit(cross((0, 0, 1), way)) if abs(way[2]) < 0.999 else (1.0, 0.0, 0.0)
        other, c, s = cross(way, side), math.cos(math.radians(roll)), math.sin(math.radians(roll))
        return tuple(c * a + s * b for a, b in zip(side, other)), tuple(c * b - s * a for a, b in zip(side, other)), way

    def spot(self, p):
        rows, at = self.place
        return tuple(dot(row, p) + a for row, a in zip(rows, at))

    def field(self, wide, high, look, around=False, worn=False, way=None):
        """way: where the piece looks, here"""
        up = dot(self.place[0][2], way) if way else 0
        return Field(round(wide, 4), round(high, 4), look, around, worn, "top" if up > 0.7 else "under" if up < -0.7 else "")

    def face(self, field, corners):
        """corners: [(spot, direction of the light, (m to the right, m up) in the field)] * 3. Their order doesn't matter: the direction tells the outside"""
        rows = [(self.spot(p), tuple(dot(row, n) for row in self.place[0]), laid) for p, n, laid in corners]
        way = across(*(p for p, _, _ in rows))
        if dot(way, way) < 1e-16:
            return
        if sum(dot(way, n) for _, n, _ in rows) < 0:
            rows[1], rows[2] = rows[2], rows[1]
        self.faces.append((self.name, field, rows))

    def quad(self, field, corners):
        a, b, c, d = corners
        self.face(field, (a, b, c))
        self.face(field, (a, c, d))

    def leaf(self, leaves, corners, light, part=(0.0, 1.0)):
        """A surface with a picture that has gaps, seen from both sides. corners: from the left lower one around; light: which way it takes it, that of the whole crown and not its own, or each surface would show;
        part: how much of the height of the picture is on it"""
        way = tuple(dot(row, light) for row in self.place[0])
        self.leaves.append((self.name, leaves, [(self.spot(p), at) for p, at in zip(corners, ((0, part[0]), (1, part[0]), (1, part[1]), (0, part[1])))], glb.unit(way)))

    # ---- simple bodies ----
    def block(self, wide, deep, high, look=None, at=(0, 0, 0), turn=(0, 0, 0), edge=None, looks=None, without=()):
        """A box whose base has its middle at a spot. edge: how much is taken off its edges. looks: other ones for "top", "bottom", "front", "back", "left", "right" """
        look, looks, e = look or self.main, looks or {}, min(0.014, 0.1 * min(wide, deep, high)) if edge is None else edge
        e = 0 if e < 0.002 * self.size else e  # nobody sees it
        x, y, z = wide / 2, deep / 2, high
        sides = {"front": ((0, -1, 0), (1, 0, 0), (0, 0, 1), (-x, -y, 0), wide, high), "back": ((0, 1, 0), (-1, 0, 0), (0, 0, 1), (x, y, 0), wide, high),
                 "right": ((1, 0, 0), (0, 1, 0), (0, 0, 1), (x, -y, 0), deep, high), "left": ((-1, 0, 0), (0, -1, 0), (0, 0, 1), (-x, y, 0), deep, high),
                 "top": ((0, 0, 1), (1, 0, 0), (0, 1, 0), (-x, -y, z), wide, deep), "bottom": ((0, 0, -1), (1, 0, 0), (0, -1, 0), (-x, y, 0), wide, deep)}
        on = lambda side, p: (dot(less(p, side[3]), side[1]), dot(less(p, side[3]), side[2]))
        at_ = lambda side, u, v: tuple(o + r * u + s * v for o, r, s in zip(side[3], side[1], side[2]))
        with self.put(at, turn):
            fields, cuts = {}, lambda long: max(1, math.ceil(long / LARGE))
            steps = lambda long: [e, *(long * n / cuts(long) for n in range(1, cuts(long))), long - e]
            for name, side in sides.items():
                if name in without:
                    continue
                normal, _, _, _, w, h = side
                many, rows = cuts(w), cuts(h)
                fields[name] = field = self.field(w / many, h / rows, looks.get(name, look), False, many * rows == 1 and e > 0, normal)
                us, vs = steps(w), steps(h)
                for n in range(many):
                    for m in range(rows):
                        self.quad(field, [(at_(side, u, v), normal, (u - w * n / many, v - h * m / rows)) for u, v in
                                          ((us[n], vs[m]), (us[n + 1], vs[m]), (us[n + 1], vs[m + 1]), (us[n], vs[m + 1]))])
            if not e:
                return
            names = list(sides)
            by_way = {side[0]: name for name, side in sides.items()}

            def laid(name, spots):
                """Where they lie in the picture of a side: each part of a long one has the same picture"""
                field, spots = fields[name], [on(sides[name], p) for p in spots]
                piece = [math.floor(sum(q[k] for q in spots) / len(spots) / long) * long for k, long in enumerate(field[:2])]
                return [tuple(min(long, max(0, q[k] - piece[k])) for k, long in enumerate(field[:2])) for q in spots]
            for name, side in sides.items():
                normal, right, up, _, w, h = side
                us, vs = steps(w), steps(h)
                for way, rows in ((right, [(w - e, v) for v in vs]), (up, [(u, h - e) for u in us]), (tuple(-v for v in right), [(e, v) for v in vs]), (tuple(-v for v in up), [(u, e) for u in us])):
                    other = by_way[tuple(v + 0 for v in way)]
                    if names.index(name) > names.index(other) or name not in fields and other not in fields:
                        continue
                    for a, b in zip(rows, rows[1:]):  # cut where the sides are, or there would be gaps
                        first = [at_(side, *a), at_(side, *b)]
                        ends = first + [tuple(p + (w_ - n) * e for p, w_, n in zip(q, way, normal)) for q in first[::-1]]
                        mine = name if name in fields else other
                        self.quad(fields[mine], list(zip(ends, (normal, normal, way, way), laid(mine, ends))))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (0, 1):
                        name = "front" if sy < 0 else "back"
                        if name not in fields:
                            continue
                        corner, up = (sx * x, sy * y, sz * z), 2 * sz - 1
                        three = [((corner[0], corner[1] - sy * e, corner[2] - up * e), (sx, 0, 0)), ((corner[0] - sx * e, corner[1], corner[2] - up * e), (0, sy, 0)),
                                 ((corner[0] - sx * e, corner[1] - sy * e, corner[2]), (0, 0, up))]
                        self.face(fields[name], [(p, n, uv) for (p, n), uv in zip(three, laid(name, [p for p, _ in three]))])

    @staticmethod
    def round(radius):
        """How many sides something round gets"""
        return 8 if radius < 0.05 else 10 if radius < 0.12 else 14 if radius < 0.34 else 18 if radius < 0.8 else 24

    def turned(self, profile, look=None, at=(0, 0, 0), turn=(0, 0, 0), sides=None, low=None, high=None, smooth=True, squash=1.0):
        """A body turned around its height: [(radius, height)] from below. low, high: how its ends look, else they stay open; squash: how deep it is for its width"""
        look, most = look or self.main, max(r for r, _ in profile)
        sides = sides or self.round(most)
        long = [0.0]
        for a, b in zip(profile, profile[1:]):
            long.append(long[-1] + math.dist(a, b))
        field = self.field(2 * math.pi * most, long[-1], look, True)
        ways = [glb.unit((b[1] - a[1], 0, a[0] - b[0])) for a, b in zip(profile, profile[1:])]
        soft = lambda k, j: ways[k] if not (0 <= j < len(ways)) or not smooth or dot(ways[k], ways[j]) < 0.7 else glb.unit(tuple(a + b for a, b in zip(ways[k], ways[j])))
        turn_ = lambda i: (math.cos(2 * math.pi * (i - 0.5) / sides - math.pi / 2), math.sin(2 * math.pi * (i - 0.5) / sides - math.pi / 2))

        def corner(i, k, way, flat=None):
            (c, s), (r, z) = turn_(i), profile[k]
            cc, ss = flat or (c, s)
            return (c * r, s * r * squash, z), glb.unit((cc * way[0], ss * way[0] / squash, way[2])), (field.wide * i / sides, long[k])
        with self.put(at, turn):
            for k in range(len(ways)):
                if long[k + 1] - long[k] < 1e-6:
                    continue
                for i in range(sides):
                    flat = None if smooth else tuple((a + b) / 2 for a, b in zip(turn_(i), turn_(i + 1)))
                    below, above = soft(k, k - 1), soft(k, k + 1)
                    self.quad(field, [corner(i, k, below, flat), corner(i + 1, k, below, flat), corner(i + 1, k + 1, above, flat), corner(i, k + 1, above, flat)])
            for end, look_, up in ((0, low, -1), (-1, high, 1)):
                (r, z) = profile[end]
                if look_ and r > 1e-6:
                    page = self.field(2 * r, 2 * r, look_, way=(0, 0, up))
                    rim = [((c * r, s * r * squash, z), (0, 0, up), (r + c * r, r + s * r)) for c, s in map(turn_, range(sides))]
                    for a, b in zip(rim, rim[1:] + rim[:1]):
                        self.face(page, [((0, 0, z), (0, 0, up), (r, r)), a, b])

    def tapered(self, low, high, tall, look=None, at=(0, 0, 0), turn=(0, 0, 0), top=None, bottom=None):
        """Four slanted sides: from (wide, deep) below to (wide, deep) above"""
        look = look or self.main
        (a, b), (c, d) = low, high
        with self.put(at, turn):
            for way, (w1, off1), (w2, off2) in (((0, -1), (a, b / 2), (c, d / 2)), ((1, 0), (b, a / 2), (d, c / 2)), ((0, 1), (a, b / 2), (c, d / 2)), ((-1, 0), (b, a / 2), (d, c / 2))):
                right, slant = (-way[1], way[0]), math.hypot(tall, off1 - off2)
                normal, most = glb.unit((way[0] * tall, way[1] * tall, off1 - off2)), max(w1, w2)
                field = self.field(most, slant, look, False, True, normal)
                spot = lambda u, off, z: ((way[0] * off + right[0] * u, way[1] * off + right[1] * u, z), normal, (most / 2 + u, slant * z / tall))
                self.quad(field, [spot(-w1 / 2, off1, 0), spot(w1 / 2, off1, 0), spot(w2 / 2, off2, tall), spot(-w2 / 2, off2, tall)])
            for (w, h), z, up, look_ in ((high, tall, 1, top), (low, 0, -1, bottom)):
                if look_ and w * h > 1e-8:
                    self.quad(self.field(w, h, look_, False, True, (0, 0, up)), [((sx * w / 2, sy * h / 2, z), (0, 0, up), (w / 2 + sx * w / 2, h / 2 + sy * h / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

    def plate(self, outline, thick, look=None, at=(0, 0, 0), turn=(0, 0, 0), rim=None, back=True):
        """An outline [(x, z)] against the clock, seen from the front, and so thick from -y to +y"""
        look = look or self.main
        left, low = min(p[0] for p in outline), min(p[1] for p in outline)
        with self.put(at, turn):
            fields = {side: self.field(max(p[0] for p in outline) - left, max(p[1] for p in outline) - low, look, way=(0, side, 0)) for side in (-1, 1)}
            for three in ears(outline):
                for side in (-1, 1) if back else (-1,):
                    self.face(fields[side], [((x, side * thick / 2, z), (0, side, 0), (x - left, z - low)) for x, z in (outline[n] for n in three)])
            long = [0.0]
            for a, b in zip(outline, outline[1:] + outline[:1]):
                long.append(long[-1] + math.dist(a, b))
            strip = self.field(long[-1], thick, rim or look.with_(), True)
            ways = [glb.unit((b[1] - a[1], 0, a[0] - b[0])) for a, b in zip(outline, outline[1:] + outline[:1])]
            soft = lambda k, j: glb.unit(tuple(a + b for a, b in zip(ways[k], ways[j]))) if dot(ways[k], ways[j]) > 0.75 else ways[k]
            for k, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
                one, two = soft(k, k - 1), soft(k, (k + 1) % len(ways))
                self.quad(strip, [((a[0], -thick / 2, a[1]), one, (long[k], 0)), ((b[0], -thick / 2, b[1]), two, (long[k + 1], 0)),
                                  ((b[0], thick / 2, b[1]), two, (long[k + 1], thick)), ((a[0], thick / 2, a[1]), one, (long[k], thick))])

    def rod(self, path, thick, look=None, closed=False, sides=6, ends=True):
        """A round bar along spots"""
        look, r = look or self.trim, thick / 2
        spots = [tuple(map(float, p)) for p in path]
        near = spots + spots[:1] if closed else spots
        long = [0.0]
        for a, b in zip(near, near[1:]):
            long.append(long[-1] + math.dist(a, b))
        field = self.field(2 * math.pi * r, min(long[-1], LARGE), look, True)
        rows, side = [], None
        for k, p in enumerate(spots):
            before, after = spots[k - 1] if k or closed else p, spots[(k + 1) % len(spots)] if k < len(spots) - 1 or closed else p
            way = glb.unit(less(after, before))
            if side is None:
                side = glb.unit(cross(way, (0, 0, 1) if abs(way[2]) < 0.9 else (1, 0, 0)))
            side = glb.unit(less(side, tuple(v * dot(side, way) for v in way)))
            up = cross(way, side)
            rows.append([(tuple(a + r * (math.cos(t) * s + math.sin(t) * u) for a, s, u in zip(p, side, up)), tuple(math.cos(t) * s + math.sin(t) * u for s, u in zip(side, up)))
                         for t in (2 * math.pi * i / sides for i in range(sides + 1))])
        for k in range(len(near) - 1):
            start = 0.0 if long[-1] <= LARGE else long[k] % LARGE if long[k] % LARGE + long[k + 1] - long[k] <= LARGE else 0.0
            step = min(long[k + 1] - long[k], LARGE)
            for i in range(sides):
                one, two = rows[k], rows[(k + 1) % len(rows)]
                self.quad(field, [(*one[i], (field.wide * i / sides, start)), (*one[i + 1], (field.wide * (i + 1) / sides, start)),
                                  (*two[i + 1], (field.wide * (i + 1) / sides, start + step)), (*two[i], (field.wide * i / sides, start + step))])
        if ends and not closed:
            for row, p, q in ((rows[0], spots[0], spots[1]), (rows[-1], spots[-1], spots[-2])):
                way = glb.unit(less(p, q))
                page = self.field(thick, thick, look.with_())
                for a, b in zip(row, row[1:]):
                    self.face(page, [(p, way, (r, r)), *((s, way, (r + dot(less(s, p), row[0][1]), r + dot(less(s, p), cross(way, row[0][1])))) for s, _ in (a, b))])

    def beam(self, start, end, wide, deep=None, look=None, edge=None, roll=0.0, without=()):
        """A square bar from one spot to another; wide: of what is level, deep: of the other side"""
        with self.put(start, axes=self.towards(less(end, start), roll)):
            self.block(wide, deep or wide, math.dist(start, end), look or self.trim, edge=edge, without=without)

    def cone(self, base, tip, radius, look=None, sides=8):
        with self.put(base, axes=self.towards(less(tip, base))):
            self.turned([(radius, 0), (0, math.dist(base, tip))], look or self.trim, sides=sides)

    def sheet(self, outline, look=None, at=(0, 0, 0), turn=(0, 0, 0)):
        """Something thin: an outline that one sees from both sides"""
        look = look or self.main
        left, low = min(p[0] for p in outline), min(p[1] for p in outline)
        with self.put(at, turn):
            field = self.field(max(p[0] for p in outline) - left, max(p[1] for p in outline) - low, look)
            for three in ears(outline):
                for side in (-1, 1):
                    self.face(field, [((x, 0, z), (0, side, 0), (x - left, z - low)) for x, z in (outline[n] for n in three)])

    def cloth(self, wide, high, look=None, at=(0, 0, 0), turn=(0, 0, 0), end=lambda x: 0.0, sway=0.03, many=8):
        """Cloth that hangs from its upper edge, in folds. at: the middle of that edge; end: how much shorter it is at a spot, -1 to 1 from left to right"""
        look, rows = look or self.main, 6
        with self.put(at, turn):
            field = self.field(wide, high, look)

            def spot(i, k):
                x, down = 2 * i / many - 1, k / rows
                z = -(high - end(x)) * down
                y = sway * (0.35 + 0.65 * down) * math.sin(i * 1.9 + down * 1.3)
                return (x * wide / 2, y, z), (x * wide / 2 + wide / 2, high + z)
            for i in range(many):
                for k in range(rows):
                    four = [spot(i, k + 1), spot(i + 1, k + 1), spot(i + 1, k), spot(i, k)]
                    for side in (-1, 1):
                        slope = (four[1][0][1] - four[0][0][1]) / (wide / many)
                        way = glb.unit((-slope * side * -1, side, 0))
                        self.quad(field, [(p, way, uv) for p, uv in four])

    def ring(self, radius, thick, look=None, at=(0, 0, 0), turn=(0, 0, 0), many=16, sides=6):
        with self.put(at, turn):
            self.rod([(radius * math.cos(2 * math.pi * n / many), radius * math.sin(2 * math.pi * n / many), 0) for n in range(many)], thick, look, True, sides)

    def ball(self, radius, look=None, at=(0, 0, 0), tall=1.0, sides=None, part=(0.0, 1.0)):
        """at: its middle; part: from which of its height to which"""
        steps = 5 if radius < 0.06 else 8
        rows = [math.pi * (part[0] + (part[1] - part[0]) * n / steps) for n in range(steps + 1)]
        self.turned([(max(0.0, radius * math.sin(t)), -radius * tall * math.cos(t)) for t in rows], look, at, sides=sides)

    def tub(self, wide, deep, high, wall, look=None, inside=None, at=(0, 0, 0), looks=None):
        """A box that is open above, with walls"""
        look, inside = look or self.main, inside or self.plain
        with self.put(at):
            self.block(wide, deep, high, look, looks=looks, without=("top",))
            x, y, a, b = wide / 2, deep / 2, wide / 2 - wall, deep / 2 - wall
            e = min(0.014, 0.1 * min(wide, deep, high))
            x, y = x - e, y - e
            rim = self.field(wall, max(wide, deep), inside.with_(), way=(0, 0, 1))
            for sx, sy, long in ((0, -1, wide), (0, 1, wide), (-1, 0, deep), (1, 0, deep)):
                ends = [(-x, sy * y), (x, sy * y), (a, sy * b), (-a, sy * b)] if sy else [(sx * x, -y), (sx * x, y), (sx * a, b), (sx * a, -b)]
                laid = [(0, 0), (0, long), (wall, long - wall), (wall, wall)]
                self.quad(rim, [((px, py, high), (0, 0, 1), uv) for (px, py), uv in zip(ends, laid)])
            depth, floor = high - wall, wall
            for (px, py), (qx, qy), way in (((-a, -b), (a, -b), (0, 1, 0)), ((-a, b), (a, b), (0, -1, 0)), ((-a, -b), (-a, b), (1, 0, 0)), ((a, -b), (a, b), (-1, 0, 0))):
                long = math.hypot(qx - px, qy - py)
                self.quad(self.field(long, depth, inside), [((px, py, floor), way, (0, 0)), ((qx, qy, floor), way, (long, 0)), ((qx, qy, high), way, (long, depth)), ((px, py, high), way, (0, depth))])
            self.quad(self.field(2 * a, 2 * b, inside, way=(0, 0, 1)), [((px, py, floor), (0, 0, 1), (px + a, py + b)) for px, py in ((-a, -b), (a, -b), (a, b), (-a, b))])


# ---- one picture for all -----------------------------------------------------------------------------------------------------
def nearer(depth, side, a, b, c):
    """Lays a triangle into a picture of side x side dots that says how near what one sees in each dot is. a, b, c: (to the right, up, near) of its corners, in dots"""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = a, b, c
    whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
    if abs(whole) < 1e-9:
        return
    first, last = max(0, math.ceil(min(ax, bx, cx))), min(side - 1, math.floor(max(ax, bx, cx))) + 1
    lines = range(max(0, math.ceil(min(ay, by, cy))), min(side - 1, math.floor(max(ay, by, cy))) + 1)
    bx, by, bz, cx, cy, cz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    slope = (cy * bz - by * cz) / whole  # how much nearer it comes with each dot to the right
    for y in lines:
        off, row, start, end = y - ay, y * side, first, last
        p, q = cx * off, bx * off
        # where in this row it begins and ends: a dot is inside for v >= 0, w >= 0 and v + w <= 1, and each of these says "from there on" or "up to there"
        for much, least in ((cy / whole, p / whole), (-by / whole, -q / whole), ((by - cy) / whole, (q - p) / whole - 1)):
            if much > 0:
                start = max(start, math.ceil(ax + least / much - 1e-9))
            elif much < 0:
                end = min(end, math.floor(ax + least / much + 1e-9) + 1)
            elif least > 0:
                end = start
        if start < end:
            base = az + (q * cz - p * bz) / whole - ax * slope
            depth[row + start:row + end] = map(max, depth[row + start:row + end], [base + x * slope for x in range(start, end)])


def shadows(faces, fields, many=5000):
    """{field: a small picture of how much of the sky each spot sees}, 255: all of it. Alike pieces get the mean of a few of them"""
    spots = [p for _, _, rows in faces for p, _, _ in rows]
    low, high = [min(p[i] for p in spots) for i in range(3)], [max(p[i] for p in spots) for i in range(3)]
    size = max(math.dist(low, high), 0.01)
    step = max(0.012, math.sqrt(sum(f.wide * f.high for f in fields) / many))
    grids = {f: (max(2, round(f.wide / step)), max(2, round(f.high / step))) for f in fields}
    there = {f: defaultdict(list) for f in fields}
    for _, field, rows in faces:
        (wide, high_), way = grids[field], glb.unit(across(*(p for p, _, _ in rows)))
        (ax, ay), (bx, by), (cx, cy) = ((u / field.wide * wide, v / field.high * high_) for _, _, (u, v) in rows)
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(whole) < 1e-9:
            continue
        for y in range(max(0, int(min(ay, by, cy) - 0.5)), min(high_, int(max(ay, by, cy) + 1.5))):
            for x in range(max(0, int(min(ax, bx, cx) - 0.5)), min(wide, int(max(ax, bx, cx) + 1.5))):
                px, py = x + 0.5, y + 0.5
                v = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / whole
                w = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / whole
                if v > -1e-6 and w > -1e-6 and v + w < 1 + 1e-6 and len(there[field][x, y]) < 3:
                    a, b, c = (row[0] for row in rows)
                    there[field][x, y].append((tuple(o + v * (p - o) + w * (q - o) + n * 0.004 * size for o, p, q, n in zip(a, b, c, way)), way))
    asked = [(field, at, spot, way) for field, cells in there.items() for at, row in cells.items() for spot, way in row]
    seen, every, alike = [0.0] * len(asked), defaultdict(float), defaultdict(list)
    for k, (_, _, spot, normal) in enumerate(asked):
        alike[normal].append((k, *spot))  # all spots of a flat side look the same way, so most is worked out once for all of them
    ways, side = 40, 96
    for n in range(ways):  # from everywhere above, and a little light that the ground gives back
        z = 1 - (n + 0.5) / ways * 1.45
        r, t = math.sqrt(max(0.0, 1 - z * z)), n * math.pi * (3 - math.sqrt(5))
        way = r * math.cos(t), r * math.sin(t), z
        right = glb.unit(cross((0, 0, 1), way)) if abs(z) < 0.99 else (1.0, 0.0, 0.0)
        up = cross(way, right)
        (rx, ry, rz), (ux, uy, uz), (wx, wy, wz) = right, up, way
        flat = lambda p: (p[0] * rx + p[1] * ry + p[2] * rz, p[0] * ux + p[1] * uy + p[2] * uz, p[0] * wx + p[1] * wy + p[2] * wz)
        ends = [flat(p) for p in ((x, y, z_) for x in (low[0], high[0]) for y in (low[1], high[1]) for z_ in (low[2], high[2]))]
        left, bottom = min(e[0] for e in ends), min(e[1] for e in ends)
        dots = (side - 1) / max(max(e[0] for e in ends) - left, max(e[1] for e in ends) - bottom, 1e-6)
        depth = [-1e9] * (side * side)
        for _, _, rows in faces:
            nearer(depth, side, *(((q[0] - left) * dots, (q[1] - bottom) * dots, q[2]) for q in (flat(p) for p, _, _ in rows)))
        near, strong = 1.6 / dots, 1.0 if z > 0 else 0.35
        for normal, row in alike.items():
            much = dot(normal, way)
            if much <= 0.02:
                continue
            light, room = much * strong, near / max(much, 0.3)
            every[normal] += light
            for k, px, py, pz in row:
                x, y = round((px * rx + py * ry + pz * rz - left) * dots), round((px * ux + py * uy + pz * uz - bottom) * dots)
                if not (0 <= x < side and 0 <= y < side) or depth[y * side + x] < px * wx + py * wy + pz * wz + room:
                    seen[k] += light
    values = defaultdict(list)
    for (field, at, _, normal), a in zip(asked, seen):
        values[field, at].append(a / every[normal] if every[normal] else 1.0)
    out = {}
    for field, (wide, high_) in grids.items():
        rows = {at: sum(values[field, at]) / len(values[field, at]) for at in there[field]}
        mean = sum(rows.values()) / len(rows) if rows else 1.0
        page = Image.new("L", (wide, high_))
        page.putdata([round(255 * (0.24 + 0.76 * rows.get((x, high_ - 1 - y), mean))) for y in range(high_) for x in range(wide)])
        out[field] = page.filter(ImageFilter.GaussianBlur(0.6))
    return out


def fitting(fields, sharp, most):
    """-> (dots for a meter, (wide, high) of the picture, [where each field begins]): the smallest picture that is about as sharp as asked, or the largest"""
    pages = [p for p in ((64, 64), (128, 64), (128, 128), (256, 128), (256, 256), (512, 256), (512, 512), (1024, 512), (1024, 1024), (2048, 1024), (2048, 2048)) if max(p) <= most]
    for page in pages:
        def places(scale):
            return packed([(max(2, round(f.wide * scale)) + 2 * AROUND, max(2, round(f.high * scale)) + 2 * AROUND) for f in fields], page)
        low, high = 0.0, sharp * 1.25
        for _ in range(9):
            middle = (low + high) / 2
            low, high = (middle, high) if places(middle) else (low, middle)
        if low > 0.85 * sharp or page == pages[-1] and low:
            return low, page, places(low)
    raise ValueError("It has too many different surfaces for one picture. Make it of fewer parts, or as two things")


def packed(sizes, page):
    """Places for rectangles on a page -> [(x, y)] or None: in rows, and small ones above one another where a row has room"""
    (wide, high), out, shelves, top = page, [None] * len(sizes), [], 0  # shelves: [y, height, [[x, width, how far it is full upwards]], how far it is full]
    for n in sorted(range(len(sizes)), key=lambda n: (-sizes[n][1], -sizes[n][0])):
        w, h = sizes[n]
        stack = min(((s, c) for s in shelves for c in s[2] if c[1] >= w and s[1] - c[2] >= h), key=lambda both: (both[1][1] - w, both[0][1] - both[1][2] - h), default=None)
        if stack:
            out[n] = stack[1][0], stack[0][0] + stack[1][2]
            stack[1][2] += h
            continue
        shelf = min((s for s in shelves if s[1] >= h and s[3] + w <= wide), key=lambda s: s[1] - h, default=None)
        if shelf is None:
            if top + h > high or w > wide:
                return None
            shelf = [top, h, [], 0]
            shelves.append(shelf)
            top += h
        out[n] = shelf[3], shelf[0]
        shelf[2].append([shelf[3], w, h])
        shelf[3] += w
    return out


def finished(builder, name, sharp=SHARP, most=PAGE, *, alive=False):
    """-> [Part], one for each object, with one picture for all that doesn't shine and one for all that does. alive: its objects bend away from each other, so none throws its shadow on another"""
    out, dark = [], {}
    for shines in (False, True):
        faces = [row for row in builder.faces if row[1].look.stuff.glows == shines]
        if not faces:
            continue
        fields = list(dict.fromkeys(field for _, field, _ in faces))
        if not shines:
            for own in ([[row for row in builder.faces if row[0] == each] for each in dict.fromkeys(row[0] for row in builder.faces)] if alive else [builder.faces]):
                dark |= shadows(own, list(dict.fromkeys(field for _, field, _ in own)))
            if alive:
                dark = {field: page.point(lambda v: 110 + v * 145 // 255) for field, page in dark.items()}
        scale, (wide, high), places = fitting(fields, sharp, most)
        lights, glow = set(), Image.new("RGBA", (wide, high))
        page = Image.new("RGB", (wide, high), tuple(round(v) for v in fields[0].look.stuff.mean))
        for seed, (field, (x, y)) in enumerate(zip(fields, places)):
            look = field.look
            piece, light = paintbox.painted(field.wide, field.high, scale, look.stuff, look.patterns, look.trim, field.around, look.grain, look.unit, seed,
                                            (field.worn,) * 4, None if shines else dark[field], AROUND, look.light, look.lit, look.text)
            page.paste(piece, (x, y))
            if light:
                glow.paste(light, (x, y))
                lights.add(field)
        layers = [(glb.Material(f"{name}_light" if shines else name, (1, 1, 1, 1), page.convert("RGBA"), shines), fields, 0.0)]
        if lights:  # what glows on a surface lies a little before it
            layers.append((glb.Material(f"{name}_glow", (1, 1, 1, 1), glow, True), lights, 0.004))
        spot = {field: at for field, at in zip(fields, places)}
        for material, some, far in layers:
            objects, known = {}, {}
            for object_, field, rows in faces:
                if field not in some:
                    continue
                part = objects.setdefault(object_, glb.Part(material, [], [], [], [], object_))
                face, (x, y) = [], spot[field]
                for p, n, (u, v) in rows:
                    laid = (x + AROUND + u * scale) / wide, 1 - (y + AROUND + (field.high - v) * scale) / high
                    key = object_, *(round(c, 5) for c in (*p, *n, *laid))
                    if key not in known:
                        known[key] = len(part.spots)
                        part.spots.append(tuple(a + far * b for a, b in zip(p, n)))
                        part.normals.append(n)
                        part.laid.append(laid)
                    face.append(known[key])
                part.faces.append(tuple(face))
            out += objects.values()
    known = {}
    for object_, leaves, corners, way in builder.leaves:
        if (object_, leaves) not in known:
            material = next((part.material for (_, other), part in known.items() if other == leaves), None) or glb.Material(f"{name}_leaf{len({other for _, other in known}) or ''}", (1, 1, 1, 1), leaves.drawn(), False)
            known[object_, leaves] = glb.Part(material, [], [], [], [], object_)
        part = known[object_, leaves]
        for order in ((0, 1, 2, 3), (3, 2, 1, 0)):
            first = len(part.spots)
            for n in order:
                part.spots.append(corners[n][0])
                part.normals.append(way)
                part.laid.append(corners[n][1])
            part.faces += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
    return out + [*known.values()]
