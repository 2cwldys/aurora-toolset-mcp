"""Surfaces around the parts of a body: cuts a part of any body at some heights, puts rings around the cuts, and packs what was made for one part, with its pictures in relief, into one piece
that modelbox.armor hangs on that body. It knows bodies and surfaces, no armor: how thick, how high and how painted is told to it. Another body is another Body, nothing here has numbers of one."""
import functools
import math

from PIL import Image

import glb
import modelbox
import modeltext
import stage
from mender import cross
from relief import DYE, Relief
from relief import soft as soft_light



def surface(model):
    """[(spot, spot, spot)] of all that is seen of a model, in its own place"""
    ways = model.ways()
    return [tuple(ways[node](tuple(float(v) for v in node.tables["verts"][int(c)][:3])) for c in face[:3]) for node in model.nodes if stage.is_seen(node) for face in node.tables["faces"]]


class Body:
    """One body of parts. name: such as pmh0; find(file) -> bytes, from the game if left out"""
    def __init__(self, name="pmh0", find=None, bare=1):
        self.name, self.find, self.bare = name, find or modelbox.game().get, bare
        self.joints = modelbox.joints(name)

    @functools.lru_cache(maxsize=64)
    def faces(self, part, number=None):
        """[(corner, corner, corner)] of a part, from its joint: x to the right, y to the front, z up"""
        data = self.find(f"{self.name}_{part}{number or self.bare:03}.mdl")
        return surface(modeltext.read(data)) if data else []

    @functools.lru_cache(maxsize=64)
    def extent(self, part):
        spots = [p for f in self.faces(part) for p in f]
        return tuple((min(p[k] for p in spots), max(p[k] for p in spots)) for k in range(3))

    @functools.lru_cache(maxsize=2048)
    def cut(self, part, at, axis=2):
        """-> (its middle, [lines]) where a plane goes through the part, in the two other directions"""
        a, b = [k for k in range(3) if k != axis]
        low, high = self.extent(part)[axis]
        at, lines = min(high - 1e-4, max(low + 1e-4, at)), []
        for face in self.faces(part):
            ends = []
            for p, q in zip(face, (*face[1:], face[0])):
                if (p[axis] - at) * (q[axis] - at) < 0:
                    t = (at - p[axis]) / (q[axis] - p[axis])
                    ends.append((p[a] + (q[a] - p[a]) * t, p[b] + (q[b] - p[b]) * t))
            if len(ends) == 2:
                lines.append(ends)
        spots = [p for line in lines for p in line] or [(0.0, 0.0)]
        return tuple((min(p[k] for p in spots) + max(p[k] for p in spots)) / 2 for k in (0, 1)), lines

    def ring(self, part, at, sides, axis=2, round_=0.35, middle=None):
        """-> (middle, [how far the body goes to each side]). round_: how much its corners are taken off"""
        found, lines = self.cut(part, at, axis)
        middle, far = middle or found, []
        for n in range(sides):
            x, y = way(n / sides)
            hits = [0.0]
            for (ax, ay), (bx, by) in lines:
                ax, ay, bx, by = ax - middle[0], ay - middle[1], bx - middle[0], by - middle[1]
                dx, dy = bx - ax, by - ay
                if abs(cross := x * dy - y * dx) > 1e-9:
                    t, s = (ax * dy - ay * dx) / cross, (ax * y - ay * x) / cross
                    if t > 0 and -0.001 <= s <= 1.001:
                        hits.append(t)
            far.append(max(hits))
        known = [r for r in far if r > 0] or [0.02]
        far = [r or sum(known) / len(known) for r in far]
        even = [(far[n - 1] + 2 * far[n] + far[(n + 1) % sides]) / 4 for n in range(sides)]
        return middle, [max(r * (1 - round_ * 0.12), r + (e - r) * round_ * 2) for r, e in zip(far, even)]


def way(u):
    """The direction from the middle at a part of the way around: 0 is the back, 0.25 the right, 0.5 the front, 0.75 the left. So a
    picture is seen the right way around from outside"""
    a = 2 * math.pi * u
    return math.sin(a), -math.cos(a)


class Grid:
    """Rows of spots with a place on a picture. self.real: meters around and along"""
    def __init__(self, rows, closed=True, back=False):
        """rows: from the bottom, or from what comes first on the picture; closed: around; back: it is seen from inside, too"""
        self.rows, self.closed, self.back = [[tuple(p) for p in row] for row in rows], closed, back
        across = [sum(math.dist(p, q) for p, q in zip(row, row[1:] + row[:1] if closed else row[1:])) for row in self.rows]
        steps = [sum(math.dist(p, q) for p, q in zip(a, b)) / len(a) for a, b in zip(self.rows, self.rows[1:])]
        self.long, self.v = sum(steps) or 1e-6, [0.0]
        for s in steps:
            self.v.append(self.v[-1] + s / self.long)
        self.real = max(across), self.long

    def part(self, at):
        """The glb.Part. at(u, v) -> its place on the whole picture"""
        many, out = len(self.rows[0]), glb.Part(None, [], [], [], [])
        self.made = out
        wide = many + 1 if self.closed else many
        for row, v in zip(self.rows, self.v):
            for n in range(wide):
                out.spots.append(row[n % many])
                out.laid.append(at(n / (wide - 1), v))
        for r in range(len(self.rows) - 1):
            for n in range(wide - 1):
                a, b, c, d = r * wide + n, r * wide + n + 1, (r + 1) * wide + n + 1, (r + 1) * wide + n
                out.faces += [f for f in ((a, b, c), (a, c, d)) if len({out.spots[k] for k in f}) == 3]
        out.normals = modelbox.normals_of(out.spots, out.faces)
        if self.back:
            first = len(out.spots)
            inside = [tuple(p - 0.004 * q for p, q in zip(spot, normal)) for spot, normal in zip(out.spots, out.normals)]
            out.faces += [(a + first, c + first, b + first) for a, b, c in out.faces]
            out.spots, out.laid, out.normals = out.spots + inside, out.laid * 2, out.normals + [tuple(-v for v in n) for n in out.normals]
        return out


def around(body, part, rows, sides=16, axis=2, lift=None, shape=None, middle=None, round_=0.35, close=(0, 0), span=None, back=False):
    """A Grid around a part. rows: [(where along the axis, how far from the body)], from the bottom; the same place twice makes a step. lift(u, k): moves a spot of row k along the axis;
    shape(u, k): more or less distance there; span: (u, u) if it goes only so far around; back: seen from inside, too; close: how much of the lowest and the highest ring is closed, 1 is all"""
    a, b = [k for k in range(3) if k != axis]
    out, last = [], len(rows) - 1

    @functools.lru_cache(maxsize=None)
    def ring(at):
        return body.ring(part, at, sides, axis, round_, middle)

    def spot(n, k, much=1.0):
        at, off = rows[k]
        u = n / sides if not span else span[0] + (span[1] - span[0]) * n / sides
        z = at + (lift(u, k) if lift else 0)
        centre, far = ring(round(z, 3))
        r = (between(far, u) + off + (shape(u, k) if shape else 0)) * much
        x, y = way(u)
        p = [0.0] * 3
        p[a], p[b], p[axis] = centre[0] + x * r, centre[1] + y * r, z
        return p
    for k in range(len(rows)):
        out.append([spot(n, k) for n in range(sides + bool(span))])
    for much, k, first in ((close[0], 0, True), (close[1], last, False)):
        if much:
            ring_ = [spot(n, k, 1 - much) for n in range(sides)]
            out = [ring_, *out] if first else [*out, ring_]
    if axis == 1:  # seen from the front the way around is the other one
        out = [[row[0], *reversed(row[1:])] if not span else row[::-1] for row in out]
    return Grid(out, not span, back)


def dome(middle, radii, rows, front=(-72, 72), sides=8, bulge=None, back=True):
    """A Grid over the right shoulder or something like it. rows: [(degrees from the top to the outside, how far from the radii, and
    if it is narrower which part of front)], what is lowest first; front: degrees from back to front;
    bulge(u, v): more height there"""
    out = []
    centre, half = (front[0] + front[1]) / 2, (front[1] - front[0]) / 2
    for k, (a, off, *much) in enumerate(rows):
        a, row = math.radians(a), []
        for n in range(sides + 1):
            b, more = math.radians(centre + half * (much[0] if much else 1) * (2 * n / sides - 1)), off + (bulge(n / sides, k / (len(rows) - 1)) if bulge else 0)
            x, y, z = (r + more for r in radii)
            row.append((middle[0] + x * math.cos(b) * math.sin(a), middle[1] + y * math.sin(b), middle[2] + z * math.cos(b) * math.cos(a)))
        out.append(row)
    return Grid(out, False, back)


def cone(base, tip, radius, sides=6, bend=(0, 0, 0), steps=3, flat=1.0):
    """A Grid of a spike. bend: how far its middle is moved; flat: how thick it is across, for its width"""
    out, axis = [], glb.unit(tuple(q - p for p, q in zip(base, tip)))
    aside = glb.unit(cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (0, 1, 0)))
    up = cross(axis, aside)
    for k in range(steps + 1):
        t = k / steps
        r, middle = radius * (1 - t) ** 0.85 if k < steps else 0.0004, tuple(p + (q - p) * t + b * 4 * t * (1 - t) for p, q, b in zip(base, tip, bend))
        out.append([tuple(m + r * (x * a + y * b * flat) for m, a, b in zip(middle, aside, up)) for x, y in (way(-n / sides) for n in range(sides))])
    return Grid(out)


def plate(middle, half, thick, way_=(0.0, 1.0), sides=(3, 2)):
    """A Grid of a flat box that looks to way_: a buckle, a bag. half: half its width and its height. Its picture is its front, the last dots of it go around the edges"""
    (x, y), (a, b) = way_, half
    right, out = (-y, x), []
    put = lambda s, t, d: (middle[0] + right[0] * s * a + x * d, middle[1] + right[1] * s * a + y * d, middle[2] + t * b)
    across = [-1.0, -1.0, *(-1 + 2 * n / sides[0] for n in range(1, sides[0])), 1.0, 1.0]
    for t, edge in ((-1.0, True), (-0.94, False), *((-1 + 2 * n / sides[1], False) for n in range(1, sides[1])), (0.94, False), (1.0, True)):
        out.append([put(s, t, -thick if edge or n in (0, len(across) - 1) else thick * (0.25 if abs(s) == 1 else 0.5)) for n, s in enumerate(across)])
    return Grid(out, False)


def between(far, u):
    n = u % 1 * len(far)
    k = int(n)
    return far[k % len(far)] * (1 - n + k) + far[(k + 1) % len(far)] * (n - k)


def game_piece(body, part, number, dyes=None, wide=128, high=128):
    """A piece of the game as it is -> (what packed() takes for a Grid, Relief). dyes: {dye of the game's picture: another one}"""
    piece = modelbox.of_game(f"{body.name}_{part}{number:03}")[0]
    low = [math.floor(min(p[k] for p in piece.laid)) for k in (0, 1)]
    turned = [modelbox.FACING(p) for p in piece.spots]  # back from Blender's directions
    normals = [modelbox.FACING(p) for p in piece.normals]
    make = lambda at: glb.Part(None, list(turned), list(normals), [at(u - low[0], v - low[1]) for u, v in piece.laid], list(piece.faces))
    change = [DYE[dyes[modelbox.DYES[n]]] if dyes and n < len(modelbox.DYES) and modelbox.DYES[n] in dyes else n for n in range(256)]
    return make, Relief(wide, high, (1, 1)).taken(piece.material.picture.convert("L"), piece.material.numbers.point(change))


def packed(layers, most=512):
    """[(Grid or [Grid], Relief, light of its own or None)] -> (Part with one picture, Part that shines or None). Several grids of one entry take the same picture."""
    order, room = sorted(range(len(layers)), key=lambda n: -layers[n][1].high), {}
    wide = max(layer[1].wide for layer in layers)
    for total in sorted({2 ** k for k in range(5, 11)}):
        if total < wide:
            continue
        x = y = row = 0
        for n in order:
            w, h = layers[n][1].wide, layers[n][1].high
            if x + w > total:
                x, y, row = 0, y + row, 0
            room[n], x, row = (x, y), x + w, max(row, h)
        high = next(2 ** k for k in range(4, 13) if 2 ** k >= y + row)
        if high <= total * 2 or total >= most:
            break
    light, numbers = Image.new("L", (total, high), 60), Image.new("L", (total, high))
    shine, shown, whole = Image.new("RGBA", (total, high)), [], glb.Part(None, [], [], [], [])
    for n, (grids, relief, own) in enumerate(layers):
        (x, y), (one, two) = room[n], relief.finished()
        light.paste(one, (x, y))
        numbers.paste(two, (x, y))
        at = lambda u, v, x=x, y=y, r=relief: ((x + 0.75 + u * (r.wide - 1.5)) / total, 1 - (y + 0.75 + (1 - v) * (r.high - 1.5)) / high)
        for grid in grids if isinstance(grids, list) else [grids]:
            part = grid.part(at) if isinstance(grid, Grid) else grid(at)
            if own:
                shine.paste(own.resize((relief.wide, relief.high)), (x, y))
                shown.append(part)
            joined(whole, part)
    whole.material = glb.Material("sheet", (1, 1, 1, 1), Image.merge("RGBA", (light, light, light, Image.new("L", light.size, 255))), False)
    whole.material.numbers = numbers
    bright = None
    if shown:
        bright = glb.Part(glb.Material("glow", (1, 1, 1, 1), shine, True), [], [], [], [])
        for part in shown:
            joined(bright, part)
        bright.spots = [tuple(p + 0.003 * q for p, q in zip(spot, normal)) for spot, normal in zip(bright.spots, bright.normals)]
    return whole, bright


def joined(whole, part):
    first = len(whole.spots)
    whole.spots += part.spots
    whole.normals += part.normals
    whole.laid += part.laid
    whole.faces += [tuple(k + first for k in f) for f in part.faces]


def mirrored(ready):
    """The same for the other side of the body"""
    flip = lambda p: (-p[0], p[1], p[2])
    turn = lambda part: part and glb.Part(part.material, [flip(p) for p in part.spots], [flip(p) for p in part.normals], part.laid, [(a, c, b) for a, b, c in part.faces])
    return tuple(turn(part) for part in ready)
