"""This runs inside Blender: studio.py sends the text of this file, and then work([steps]). Nothing here is imported by the server. Each piece is one object whose corners stand where they are in
the model: meters, z up, the front looks to -y. SHAPES makes a shape between -0.5 and 0.5, standing on 0, as large as asked; VERBS changes pieces. One more is one more entry there."""
import heapq
import json
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

SIDES = {"top": (0, 0, 1), "under": (0, 0, -1), "front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0)}
A_LITTLE = 0.002  # so far a piece goes into the one it stands on


class Wrong(Exception):
    pass


# ---- shapes: each fills w x d x h, stands on z = 0 and has its middle at x = y = 0 ----------------------------------------------
def prism(bm, outline, low, high, axis="z"):
    """An outline [(a, b)] made thick. axis z: seen from above, y: seen from the front (x, z)"""
    put = (lambda a, b, c: (a, b, c)) if axis == "z" else (lambda a, b, c: (a, c, b))
    rows = [[bm.verts.new(put(a, b, c)) for a, b in outline] for c in (low, high)]
    bm.faces.new(rows[0])
    bm.faces.new(rows[1])
    for n in range(len(outline)):
        m = (n + 1) % len(outline)
        bm.faces.new((rows[0][n], rows[0][m], rows[1][m], rows[1][n]))


def lathe(bm, rows, sides=20, wide=1.0, deep=1.0):
    """rows: [(radius, height)] from below"""
    rings = []
    for r, z in rows:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * wide * math.cos(t), r * deep * math.sin(t), z)) for t in (2 * math.pi * n / sides for n in range(sides))])
    for one, two in zip(rings, rings[1:]):
        for n in range(sides):
            m = (n + 1) % sides
            corners = [one[n % len(one)], one[m % len(one)], two[m % len(two)], two[n % len(two)]]
            corners = [v for i, v in enumerate(corners) if v not in corners[:i]]
            if len(corners) > 2:
                bm.faces.new(corners)
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1:
            bm.faces.new(ring)


def tube_along(bm, spots, radius, sides=8, closed=False):
    """A round bar along spots. radius: a number, or one for each spot"""
    spots, rings, before = [Vector(p) for p in spots], [], None
    many = len(spots)
    for n, p in enumerate(spots):
        way = (spots[(n + 1) % many] - spots[n - 1] if closed else spots[min(n + 1, many - 1)] - spots[max(n - 1, 0)]).normalized()
        side = before - way * before.dot(way) if before else way.orthogonal()
        side.normalize()
        before, other, r = side, way.cross(side), radius[n] if isinstance(radius, (list, tuple)) else radius
        rings.append([bm.verts.new(p + (side * math.cos(t) + other * math.sin(t)) * max(r, 0.0008)) for t in (2 * math.pi * k / sides for k in range(sides))])
    if closed:  # the last one may be turned against the first: join them where they are nearest
        shift = min(range(sides), key=lambda k: (rings[-1][0].co - rings[0][k].co).length)
        rings.append(rings[0][shift:] + rings[0][:shift])
    for one, two in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((one[k], one[(k + 1) % sides], two[(k + 1) % sides], two[k]))
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])


def box(bm, w, d, h, **_):
    prism(bm, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 0, h)


def round_(rows, sides=20):
    """A shape by its profile: [(radius 0 to 1, height 0 to 1)]"""
    return lambda bm, w, d, h, sides_=None, **_: lathe(bm, [(r / 2, z * h) for r, z in rows], sides_ or sides, w, d)


def ball(bm, w, d, h, part=(0.0, 1.0), **_):
    rows = [math.pi * (part[0] + (part[1] - part[0]) * n / 10) for n in range(11)]
    low, high = -math.cos(rows[0]), -math.cos(rows[-1])
    lathe(bm, [(math.sin(t) / 2 if 0.001 < t < math.pi - 0.001 else 0, (-math.cos(t) - low) / (high - low) * h) for t in rows], 20, w, d)


def ring(bm, w, d, h, **_):
    r = min(h, 0.45 * min(w, d)) / 2
    tube_along(bm, [((w / 2 - r) * math.cos(t), (d / 2 - r) * math.sin(t), h / 2) for t in (2 * math.pi * n / 24 for n in range(24))], r, 8, True)


def tube(bm, w, d, h, wall=None, **_):
    inner = 1 - 2 * (wall or 0.12 * min(w, d)) / min(w, d)
    lathe(bm, [(inner / 2, 0), (0.5, 0), (0.5, h), (inner / 2, h)], 24, w, d)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES_ONLY")
    rows = sorted(bm.verts, key=lambda v: Vector((v.co.x / w, v.co.y / d)).length)[:48]
    low, high = ([v for v in rows if abs(v.co.z - z) < 1e-6] for z in (0, h))
    for some in (low, high):
        some.sort(key=lambda v: math.atan2(v.co.y / d, v.co.x / w))
    for n in range(24):
        bm.faces.new((low[n], low[(n + 1) % 24], high[(n + 1) % 24], high[n]))


def bars_between(bm, lines, thick, high):
    for (ax, ay), (bx, by) in lines:
        way = Vector((bx - ax, by - ay))
        if way.length < 1e-4:
            continue
        side = Vector((-way.y, way.x)).normalized() * thick / 2
        prism(bm, [(ax - side.x, ay - side.y), (bx - side.x, by - side.y), (bx + side.x, by + side.y), (ax + side.x, ay + side.y)], 0, high)


def lattice(bm, w, d, h, many=None, straight=False, one_way=False, thick=None, frame=True, even=False, **_):
    """Crossed bars, lying flat, with a frame"""
    t = thick or max(0.015, min(0.06, 0.07 * min(w, d)))
    x, y = w / 2 - t / 2, d / 2 - t / 2
    lines, cells = [], max(1, many or max(2, round(max(w, d) / max(0.16, 0.24 * min(w, d) + 0.08))))
    if straight:
        lines += [((x * (2 * n / cells - 1), -y), (x * (2 * n / cells - 1), y)) for n in (range(cells + 1) if one_way and not frame else range(1, cells))]
        rows = max(1, round(cells * d / w))
        lines += [] if one_way else [((-x, y * (2 * n / rows - 1)), (x, y * (2 * n / rows - 1))) for n in range(1, rows)]
    elif many == 1:
        lines += [((-x, -y), (x, y)), ((-x, y), (x, -y))]
    else:
        step, high = 2 * max(x, y) / cells * 1.0, 2 * y
        n = -math.ceil(high / step)
        while -x + n * step < x:
            for up in (True, False):
                a, b = Vector((-x + n * step, -y if up else y)), Vector((-x + n * step + high, y if up else -y))
                way = b - a  # cut at the sides
                s, e = max(0.0, (-x - a.x) / way.x), min(1.0, (x - a.x) / way.x)
                if e - s > 0.02:
                    lines.append((tuple(a + way * s), tuple(a + way * e)))
            n += 1
    for n, line in enumerate(lines):  # those of the other direction lie a little lower, so that nothing flickers
        bars_between(bm, [line], t, h * (1 if even else 0.8 if n % 2 and not straight else 0.72 if straight and n >= cells - 1 else 0.86))
    if frame:
        for a, b in (((-w / 2, -y), (w / 2, -y)), ((-w / 2, y), (w / 2, y)), ((-x, -d / 2), (-x, d / 2)), ((x, -d / 2), (x, d / 2))):
            bars_between(bm, [(a, b)], t, h if a[1] == b[1] else h * 0.97)
    else:
        stretch(bm.verts, (w, d, h))


def pointed(bm, w, d, h, sides=4, **_):
    lathe(bm, [(0.5 / math.cos(math.pi / sides), 0), (0, h)], sides, 1, 1)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / sides, 3, "Z"))
    stretch(bm.verts, (w, d, h))


def roof(bm, w, d, h, **_):
    prism(bm, [(-d / 2, 0), (d / 2, 0), (0, h)], -w / 2, w / 2, "y")
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Z"))


def wedge(bm, w, d, h, **_):
    prism(bm, [(-d / 2, 0), (d / 2, 0), (d / 2, h)], -w / 2, w / 2, "y")
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Z"))


def arch(bm, w, d, h, wall=None, **_):
    t = wall or 0.18 * w
    lower = max(0.0, h - w / 2)
    half = lambda r, up: [(-r * math.cos(a), lower + up * math.sin(a)) for a in (math.pi * n / 14 for n in range(15))]
    prism(bm, [(-w / 2, 0), *half(w / 2, h - lower), (w / 2, 0), (w / 2 - t, 0), *reversed(half(w / 2 - t, h - lower - t)), (-w / 2 + t, 0)] if lower else
          [*half(w / 2, h), *reversed(half(w / 2 - t, h - t))], -d / 2, d / 2, "y")


def doorway(bm, w, d, h, **_):
    """What an arch leaves open: to cut with"""
    lower = max(0.0, h - w / 2)
    prism(bm, [*([(-w / 2, 0)] if lower else []), *((-w / 2 * math.cos(a), lower + (h - lower) * math.sin(a)) for a in (math.pi * n / 14 for n in range(15))), *([(w / 2, 0)] if lower else [])], -d / 2, d / 2, "y")


def flat(spots):
    """A flat shape by its outline between -0.5 and 0.5, lying: its upper end looks to +y"""
    return filled(lambda bm, w, d, h, **_: prism(bm, [(x * w, y * d) for x, y in spots], 0, h))


def filled(shape):
    """Its corners don't reach all sides by themselves"""
    def build(bm, w, d, h, **more):
        shape(bm, w, d, h, **more)
        stretch(bm.verts, (w, d, h))
    return build


def star(bm, w, d, h, many=5, **_):
    prism(bm, [((0.5 if n % 2 == 0 else 0.21) * w * math.sin(math.pi * n / many), (0.5 if n % 2 == 0 else 0.21) * d * math.cos(math.pi * n / many)) for n in range(2 * many)], 0, h)


HEART = [(0.0, -0.5), (0.24, -0.24), (0.44, 0.02), (0.5, 0.22), (0.45, 0.39), (0.33, 0.49), (0.2, 0.49), (0.08, 0.41), (0.0, 0.27)]
HEART += [(-x, y) for x, y in reversed(HEART[1:-1])]
CRESCENT = [(0.5 * math.cos(math.radians(a)), 0.5 * math.sin(math.radians(a))) for a in range(50, 311, 20)] + [(0.14 + 0.38 * math.cos(math.radians(a)), 0.38 * math.sin(math.radians(a))) for a in range(290, 69, -20)]


def horn(bm, w, d, h, turns=0.0, **_):
    """It stands on its thick end, and its tip bends to the back"""
    r, spots = min(w, d) / 2, []
    for n in range(13):
        s = n / 12
        spots.append((0, (d - 2 * r) * s ** 1.8 if d > 2 * r else 0.35 * h * s ** 1.8, h * math.sin(s * math.pi / 2 * 0.92) / math.sin(math.pi / 2 * 0.92)))
    tube_along(bm, spots, [r * (1 - n / 12) ** 0.8 for n in range(13)], 10)


def spiral(bm, w, d, h, many=None, thick=None, **_):
    turns = many or 4
    r = (thick or min(0.12 * w, 0.35 * h / turns)) / 2
    count = min(12 * turns, 160)
    tube_along(bm, [((w / 2 - r) * math.cos(2 * math.pi * turns * n / count), (d / 2 - r) * math.sin(2 * math.pi * turns * n / count), r + (h - 2 * r) * n / count) for n in range(count + 1)], r, 6)


def rock(bm, w, d, h, seed=1, **_):
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.5)
    noise(bm.verts, 0.09, 0.45, seed)
    for v in bm.verts:
        v.co.z = max(v.co.z, -0.3)
    stretch(bm.verts, (w, d, h))


def wheel(bm, w, d, h, many=8, **_):
    ring(bm, w, d, h * 0.9)
    lathe(bm, [(0.13, 0), (0.13, h)], 12, w, d)
    r = 0.44
    for n in range(many):
        a = 2 * math.pi * n / many
        tube_along(bm, [(0.1 * w * math.cos(a), 0.1 * d * math.sin(a), h / 2), (r * w * math.cos(a), r * d * math.sin(a), h / 2)], 0.2 * h, 6)


def stairs(bm, w, d, h, many=5, **_):
    spots = [(-d / 2, 0)]
    for n in range(many):
        spots += [(-d / 2 + d * n / many, h * (n + 1) / many), (-d / 2 + d * (n + 1) / many, h * (n + 1) / many)]
    prism(bm, [*spots, (d / 2, 0)], -w / 2, w / 2, "y")
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Z"))


def path(bm, w, d, h, spots=(), thick=0.05, tip=None, **_):
    """A bar through spots of the model, bent smoothly"""
    points = [Vector(p) for p in spots]
    if len(points) > 2:
        ends, smooth = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]], []
        for a, b, c, e in zip(ends, ends[1:], ends[2:], ends[3:]):
            for k in range(6):
                t = k / 6
                smooth.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
        points = [*smooth, points[-1]]
    last = thick if tip is None else tip
    tube_along(bm, points, [(thick + (last - thick) * n / max(1, len(points) - 1)) / 2 for n in range(len(points))], 8)


def outline(bm, w, d, h, spots=(), **_):
    """An own outline, seen from the front [(x, z)], as thick as it is deep"""
    prism(bm, spots, -d / 2, d / 2, "y")


def profile(bm, w, d, h, spots=(), **_):
    """An own profile [(radius, height)], turned around the middle"""
    lathe(bm, spots, 24)


def canopy(bm, w, d, h, **_):
    """A roof of boards on two posts, as over a well"""
    t, eaves = 0.05, 0.76 * h
    prism(bm, [(-d / 2, eaves), (0, h), (d / 2, eaves), (d / 2 - t, eaves - 0.4 * t), (0, h - 1.4 * t), (-d / 2 + t, eaves - 0.4 * t)], -w / 2, w / 2, "y")
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "Z"))
    x, r = 0.42 * w, 0.055
    for side in (-x, x):
        prism(bm, [(side - r, -r), (side + r, -r), (side + r, r), (side - r, r)], 0, h - 1.2 * t)
    for y in (-0.25 * d, 0.25 * d):  # what the boards lie on
        for side in (-x, x):
            a, b = Vector((side, 0, eaves - 0.1 * h)), Vector((side, y, eaves + 0.5 * (h - eaves) - 1.2 * t))
            tube_along(bm, [a, b], 0.035, 4)


def bucket(bm, w, d, h, **_):
    lathe(bm, [(0, 0), (0.38, 0), (0.5, 0.64 * h), (0.44, 0.64 * h), (0.34, 0.06 * h), (0, 0.06 * h)], 14, w, d)
    tube_along(bm, [(0.47 * w * math.cos(t), 0, 0.6 * h + (0.4 * h - 0.012) * math.sin(t)) for t in (math.pi * n / 10 for n in range(11))], 0.012, 5)


def candle(bm, w, d, h, **_):
    """Wax that ran down, and a flame"""
    r = 0.36
    lathe(bm, [(0, 0), (0.5, 0), (0.46, 0.05 * h), (r, 0.12 * h), (0.31, 0.3 * h), (0.31, 0.72 * h), (0.34, 0.77 * h), (0.24, 0.78 * h), (0, 0.76 * h)], 12, w, d)
    lathe(bm, [(0, 0.76 * h), (0.09, 0.82 * h), (0.1, 0.86 * h), (0, h)], 6, w, d)


def crucifix(bm, w, d, h, **_):
    a, t, low = w / 2, 0.14 * h, 0.6 * h
    prism(bm, [(-t / 2, 0), (t / 2, 0), (t / 2, low), (a, low), (a, low + t), (t / 2, low + t), (t / 2, h), (-t / 2, h), (-t / 2, low + t), (-a, low + t), (-a, low), (-t / 2, low)], -d / 2, d / 2, "y")


def crown(bm, w, d, h, sides=32, **_):
    """A band with eight points"""
    rows, points = [], (1.0, 0.72, 0.5, 0.72)
    for share in (1.0, 0.92):
        turn = [2 * math.pi * n / sides for n in range(sides)]
        rows.append([[bm.verts.new((w / 2 * share * math.cos(t), d / 2 * share * math.sin(t), z * h * (points[n % 4] if z else 0))) for n, t in enumerate(turn)] for z in (0, 1)])
    (low, high), (low_, high_) = rows
    for one, two in ((low, high), (high, high_), (high_, low_), (low_, low)):
        for n in range(sides):
            bm.faces.new((one[n], one[(n + 1) % sides], two[(n + 1) % sides], two[n]))


def flame(bm, w, d, h, **_):
    """Three tongues, the middle one the highest"""
    for x, y, wide, high, lean in ((0, 0, 0.62, 1.0, 0.1), (-0.22, 0.08, 0.42, 0.68, -0.16), (0.2, -0.1, 0.42, 0.58, 0.2)):
        rows = [(0.45, 0), (0.85, 0.12), (1, 0.27), (0.8, 0.48), (0.45, 0.7), (0.16, 0.88), (0, 1)]
        many = len(bm.verts)
        lathe(bm, [(r / 2 * wide, z * h * high) for r, z in rows], 8, w, d)
        bm.verts.ensure_lookup_table()
        for v in bm.verts[many:]:
            up = v.co.z / (h * high)
            v.co += Vector((w * (x + lean * math.sin(2.6 * up)), d * y, 0))
    low, high = extent(v.co for v in bm.verts)
    for v in bm.verts:
        v.co = Vector([(v.co[i] - (low[i] + high[i]) / 2) * size / (high[i] - low[i]) for i, size in ((0, w), (1, d))] + [v.co.z])


def cushion(bm, w, d, h, many=8, **_):
    """Thick in its middle and thin at its seams"""
    full = lambda u, v: h * (0.12 + 0.38 * ((1 - abs(u) ** 3) * (1 - abs(v) ** 3)) ** 0.5)
    at = [2 * n / many - 1 for n in range(many + 1)]
    sheets = [[[bm.verts.new((w / 2 * u * (1 - 0.05 * (1 - v * v)), d / 2 * v * (1 - 0.05 * (1 - u * u)), h / 2 + side * full(u, v))) for v in at] for u in at] for side in (-1, 1)]
    for side, rows in zip((-1, 1), sheets):
        for a in range(many):
            for b in range(many):
                bm.faces.new([rows[a][b], rows[a + 1][b], rows[a + 1][b + 1], rows[a][b + 1]][::side])
    edge = [(n, 0) for n in range(many)] + [(many, n) for n in range(many)] + [(many - n, many) for n in range(many)] + [(0, many - n) for n in range(many)]
    for (a, b), (c, e) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((sheets[0][a][b], sheets[0][c][e], sheets[1][c][e], sheets[1][a][b]))


SHAPES = {
    "crown": crown, "flame": flame, "cushion": cushion, "candle": candle, "crucifix": crucifix,
    "canopy": canopy, "bucket": bucket,
    "box": box, "cylinder": round_([(1, 0), (1, 1)]), "cone": round_([(1, 0), (0, 1)]), "stump": round_([(1, 0), (0.6, 1)]), "ball": ball, "dome": lambda *a, **k: ball(*a, **{**k, "part": (0.5, 1.0)}),
    "bowl": lambda *a, **k: ball(*a, **{**k, "part": (0.0, 0.5)}), "egg": round_([(0, 0), (0.55, 0.05), (0.85, 0.18), (1, 0.38), (0.93, 0.58), (0.7, 0.79), (0.38, 0.94), (0, 1)]),
    "drop": round_([(0, 0), (0.6, 0.05), (0.92, 0.17), (1, 0.3), (0.85, 0.48), (0.5, 0.68), (0.2, 0.86), (0, 1)]),
    "vase": round_([(0.5, 0), (0.55, 0.03), (0.85, 0.2), (1, 0.42), (0.85, 0.65), (0.5, 0.82), (0.42, 0.9), (0.6, 1)]), "ring": ring, "tube": tube, "lattice": lattice,
    "grid": lambda *a, **k: lattice(*a, **{**k, "straight": True}), "bars": lambda *a, **k: lattice(*a, **{**k, "straight": True, "one_way": True, "frame": False}),
    "pyramid": pointed, "roof": roof, "wedge": wedge, "arch": arch, "doorway": doorway, "star": filled(star), "heart": flat(HEART), "crescent": flat(CRESCENT),
    "gem": lambda bm, w, d, h, **_: lathe(bm, [(0, 0), (0.5, 0.6 * h), (0.32, h)], 8, w, d), "crystal": filled(lambda bm, w, d, h, **_: lathe(bm, [(0.36, 0), (0.5, 0.72 * h), (0, h)], 6, w, d)),
    "horn": horn, "spiral": spiral, "rock": rock, "wheel": wheel, "stairs": stairs, "path": path, "outline": outline, "profile": profile,
}
STANDS = {"arch", "doorway", "outline", "horn"}  # what is made standing, seen from the front
OPENS = {"arch", "doorway"}  # and of these what one goes through or looks through: at the side of a tower it opens to that side
WALKS = 1.6  # m: from this height on somebody goes through it, so it stands at the foot of a wall. A lower one is a window


# ---- pieces ---------------------------------------------------------------------------------------------------------------------
def stretch(verts, size):
    """What fills these spots fills w x d x h afterwards, and stands on 0"""
    low, high = extent([v.co for v in verts])
    for v in verts:
        v.co = Vector(((v.co[i] - (low[i] + high[i]) / 2) * size[i] / max(1e-9, high[i] - low[i]) for i in range(2))).to_3d() + Vector((0, 0, (v.co.z - low.z) * size[2] / max(1e-9, high.z - low.z)))


def extent(spots):
    spots = [*spots]
    if not spots:
        raise Wrong("nothing is left of it")
    return Vector([min(p[i] for p in spots) for i in range(3)]), Vector([max(p[i] for p in spots) for i in range(3)])


def noise(verts, much, size, seed):
    chance = random.Random(seed)
    waves = [(Vector([chance.gauss(0, 2.4 / size) for _ in range(3)]), chance.uniform(0, 6.28), Vector([chance.gauss(0, 1) for _ in range(3)]).normalized()) for _ in range(9)]
    for v in verts:
        v.co = v.co + sum((w * math.sin(k.dot(v.co) + t) for k, t, w in waves), Vector()) * much / 3


def piece(name):
    if name in (None, "", "all", "it", "everything", "whole"):
        return [o for o in bpy.data.objects if o.type == "MESH"]
    names = {o.name.lower(): o for o in bpy.data.objects if o.type == "MESH"}
    key = name.lower()
    for one in (key, key.removesuffix("s"), key + "s"):
        if one in names:
            return [names[one]]
    near = [o for n, o in names.items() if key in n.split("_") or n in key.split()]
    if len(near) == 1:
        return near
    raise Wrong(f"there is no piece called {name!r}. The pieces are: {', '.join(sorted(names)) or 'none yet'}")


def one_piece(name):
    found = piece(name)
    if len(found) != 1:
        raise Wrong(f"say which piece: {', '.join(o.name for o in found) or 'there is none yet'}")
    return found[0]


def edited(o, change, again=True):
    """change(bm) on the mesh of a piece"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    change(bm)
    if again and not any(e.is_boundary for e in bm.edges):  # of what is open Blender can't tell the outside, and the models of the game know theirs
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) < 0:  # Blender guesses, and what is bent far it may turn inside out
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def material(look):
    return bpy.data.materials.get(look) or bpy.data.materials.new(look)


def whole_thing(name, size, options):
    """A thing of the game that came along in the file, as a new piece"""
    mesh = bpy.data.meshes[options["thing"]].copy()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    if options.get("upright"):
        mesh.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    low, high = box_of([o])
    if options.get("lies") and high.x - low.x < high.z - low.z:
        mesh.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
        size = [size[2], size[1], size[0]]
        low, high = box_of([o])
    if options.get("faces") and high.x - low.x < 0.6 * (high.y - low.y):  # a shield is made for an arm, and looks sideways. Its outside goes to the front
        mesh.transform(Matrix.Rotation(math.pi / 2 if options["faces"] == "left" else -math.pi / 2, 4, "Z"))
        size = [size[1], size[0], size[2]]
        low, high = box_of([o])
        if high.x - low.x > 1.15 * (high.z - low.z):  # on an arm it lies, and before a statue its point looks down
            mesh.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
            size = [size[2], size[1], size[0]]
    low, high = box_of([o])
    if not options.get("grip"):
        mesh.transform(Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))))
    mesh.transform(Matrix.Diagonal((*(s / max(b - a, 1e-4) if s else 1 for s, a, b in zip(size, low, high)), 1)))
    return o


def made(name, shape, size, look, options):
    if shape == "thing":
        return whole_thing(name, size, options)
    if shape not in SHAPES:
        raise Wrong(f"no shape {shape!r}")
    mesh = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    SHAPES[shape](bm, *size, **options)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(look))
    return o


def box_of(objects):
    return extent(v.co for o in objects for v in o.data.vertices)


def settled(mesh, side, others, most=0.5):
    """Lets a shape sink along its side until it touches what is there: a round thing is lower beside its middle. Where nothing is below, or only far below (most: a share of the others), it stays"""
    way, (low, high) = Vector(SIDES[side]), extent(v.co for v in mesh.vertices)
    i = next(i for i in range(3) if way[i])
    middle, foot = (low + high) / 2, low[i] if way[i] > 0 else high[i]
    hits = []
    for o in others:
        tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons])
        start = middle.copy()
        start[i] = foot + way[i] * 0.05
        hit = tree.ray_cast(start, -way)[0]
        hits += [hit[i]] if hit else []
    if not hits and side == "top" and others:  # it was bent away from there: on its highest spot, then
        top = max((v.co for o in others for v in o.data.vertices), key=lambda p: p.z)
        near = [v.co for o in others for v in o.data.vertices if (v.co - top).length < 0.35 * max(high.x - low.x, high.y - low.y) + 0.05]
        spot = sum(near, Vector()) / len(near)
        mesh.transform(Matrix.Translation(Vector((spot.x - middle.x, spot.y - middle.y, spot.z - A_LITTLE - foot))))
    if hits:
        gone = Vector((0, 0, 0))
        gone[i] = (max(hits) if way[i] > 0 else min(hits)) - way[i] * A_LITTLE - foot
        a, b = box_of(others)
        if abs(gone[i]) <= most * (b[i] - a[i]) + 0.01:
            mesh.transform(Matrix.Translation(gone))


def turned(o, turn, about):
    if any(turn):
        m = Matrix.Translation(about) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X") @ Matrix.Translation(-about)
        o.data.transform(m)


def tip_of(others):
    """The end of a bent thing: what is farthest from its foot, on the way along it"""
    best = (-1.0, Vector())
    whole = [([v.co for v in o.data.vertices], [[*e.vertices] for e in o.data.edges]) for o in others]
    if len(whole) > 1:  # a post of several pieces is one way from its foot to its end: each is tied to the nearest of those before it
        whole.sort(key=lambda one: min(p.z for p in one[0]))
        spots, edges = [*whole[0][0]], [*whole[0][1]]
        for own, lines in whole[1:]:
            tree = KDTree(len(spots))
            for n, p in enumerate(spots):
                tree.insert(p, n)
            tree.balance()
            links = sorted((tree.find(p)[2], tree.find(p)[1], n) for n, p in enumerate(own))[:4]
            edges += [[a, len(spots) + n] for _, a, n in links] + [[a + len(spots), b + len(spots)] for a, b in lines]
            spots += own
        whole = [(spots, edges)]
    for spots, edges in whole:
        beside = {}
        for a, b in edges:
            beside.setdefault(a, []).append(b)
            beside.setdefault(b, []).append(a)
        foot = min(p.z for p in spots)
        far = {n: 0.0 for n, p in enumerate(spots) if p.z < foot + 0.01}
        todo = [(0.0, n) for n in far]
        while todo:
            way, n = heapq.heappop(todo)
            if way > far[n]:
                continue
            for m in beside.get(n, ()):
                if (new := way + (spots[n] - spots[m]).length) < far.get(m, 1e9):
                    far[m] = new
                    heapq.heappush(todo, (new, m))
        most = max(far.values())
        near = [spots[n] for n, way in far.items() if way > most - 0.03]
        best = max(best, (most, sum(near, Vector()) / len(near)), key=lambda one: one[0])
    return best[1]


def ledges(others):
    """([the middle of the left one, and of the right one], how wide they are) of the two level places at the sides of a seat"""
    a, b = box_of(others)
    trees = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]) for o in others]
    size, out, wide = b - a, [], []
    for side in (-1, 1):
        rows = {}
        for x in range(14):
            for y in range(20):
                spot = Vector(((a.x + b.x) / 2 + side * size.x * (0.27 + 0.23 * (x + 0.5) / 14), a.y + size.y * (y + 0.5) / 20, a.z + 0.68 * size.z))
                hits = [(hit, normal) for tree in trees for hit, normal, *_ in [tree.ray_cast(spot, Vector((0, 0, -1)))] if hit]
                if hits and (top := max(hits, key=lambda h: h[0].z))[1].z > 0.7 and top[0].z > a.z + 0.2 * size.z:
                    rows.setdefault(round(top[0].z / (0.06 * size.z)), []).append(top[0])
        good = [sum((rows.get(n + k, []) for k in (-1, 0, 1)), []) for n in rows]
        good = [some for some in good if len(some) >= 12]
        if not good:
            raise Wrong("it has no armrests on which something could stand")
        some = max(good, key=len)
        front = min(p.y for p in some) + 0.3 * (max(p.y for p in some) - min(p.y for p in some))
        near = [p for p in some if abs(p.y - front) < 0.12 * size.y] or some
        out.append(sum(near, Vector()) / len(near))
        wide.append(max(p.x for p in near) - min(p.x for p in near) + 0.23 * size.x / 14)
    if abs(out[0].z - out[1].z) > 0.08 * size.z:
        raise Wrong("its two sides are not alike, so it has no armrests on which something could stand")
    return out, min(wide)


def hand_of(others, side):
    """Where the hand of a figure is that looks to the front, if no piece is called so: what is farthest to that side, below its chest"""
    a, b = box_of(others)
    row = [v.co for o in others for v in o.data.vertices if 0.3 < (v.co.z - a.z) / (b.z - a.z) < 0.58]
    if not row:
        return (a + b) / 2
    end = max(row, key=lambda p: p.x * side)
    near = [p for p in row if (p - end).length < 0.06 * (b.z - a.z)]
    return sum(near, Vector()) / len(near)


def below_the_end(others, end):
    """Where something hangs from a bent thing: under the middle of its end. At the very tip it would stand inside a lantern that sits there"""
    a, b = box_of(others)
    near = [v.co for o in others for v in o.data.vertices if (v.co - end).length < 0.13 * max(b - a)]
    low, high = extent(near)
    middle, best = (low + high) / 2, None
    for o in others:
        hit = BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]).ray_cast(Vector((middle.x, middle.y, low.z - 0.15 * (b.z - a.z))), Vector((0, 0, 1)), 0.4 * (b.z - a.z))[0]
        if hit and (best is None or hit.z < best.z):
            best = hit
    return best if best and best.z > a.z + 0.5 * (b.z - a.z) and low.z - 0.15 * (b.z - a.z) > a.z else None


def within(o, others):
    """How much of a piece is inside of others, 0 to 1. A ray from what is inside meets a wall an odd number of times"""
    trees = [BVHTree.FromPolygons([v.co for v in p.data.vertices], [f.vertices for f in p.data.polygons]) for p in others]
    spots = [f.center for f in o.data.polygons]
    spots = spots[::max(1, len(spots) // 60)]

    def inside(tree, spot):
        votes = 0
        for way in (Vector((0.31, 0.17, 0.93)), Vector((-0.71, 0.63, 0.31)), Vector((0.2, -0.9, 0.38))):
            at, count = spot, 0
            while count < 40 and (hit := tree.ray_cast(at, way)[0]):
                count, at = count + 1, hit + way * 1e-4
            votes += count % 2
        return votes > 1
    return sum(any(inside(tree, p) for tree in trees) for p in spots) / max(1, len(spots))


def outwards(o, side):
    """Lays a flat shape against a side: what was above looks outwards, what was behind looks up"""
    way = Vector(SIDES[side])
    if side in ("top",):
        return
    if side == "under":
        o.data.transform(Matrix.Rotation(math.pi, 4, "X"))
        return
    x = Vector((0, 0, 1)).cross(way)
    o.data.transform(Matrix((x, Vector((0, 0, 1)), way)).transposed().to_4x4())


def placed(o, step, inwards=0.0):
    """Moves a new shape to where the step says. inwards: how deep it goes into that side, for what cuts"""
    rel, at, moved = step.get("rel"), step.get("at"), Vector(step.get("moved") or (0, 0, 0))
    turned(o, step.get("turn") or (0, 0, 0), Vector(((0, 0, 0))) if not o.data.vertices else sum(extent(v.co for v in o.data.vertices), Vector()) / 2)
    if at is not None:
        low, high = box_of([o])
        o.data.transform(Matrix.Translation(Vector(at) - Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)) + moved))
        return
    if not rel:
        o.data.transform(Matrix.Translation(moved))
        return
    others = piece(step.get("to"))
    others = [p for p in others if p is not o]
    if not others:
        raise Wrong("there is nothing yet that it could be placed at")
    a, b = box_of(others)
    middle = (a + b) / 2
    low, high = box_of([o])
    own, half = (low + high) / 2, (high - low) / 2
    if rel == "corners":  # a copy at each corner
        x, y = (b.x - a.x) / 2 - half.x, (b.y - a.y) / 2 - half.y
        place = step.get("where")
        z = b.z - low.z - A_LITTLE if place == "top" else a.z - high.z + A_LITTLE if place == "under" else a.z - low.z
        out = half.x if not place else 0.0
        first = o.data.copy()
        bm = bmesh.new()
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            many = len(bm.verts)
            bm.from_mesh(first)
            bm.verts.ensure_lookup_table()
            for v in bm.verts[many:]:
                v.co += Vector((middle.x - own.x + sx * (x + out * 0.6), middle.y - own.y + sy * (y + out * 0.6), z)) + Vector((sx * moved.x, sy * moved.y, moved.z))
        bm.to_mesh(o.data)
        bm.free()
        return
    if rel == "ledges":  # one on each armrest, as large as fits there
        spots, wide = ledges(others)
        much = min(1.0, 1.25 * wide / max(2 * half.x, 0.01))
        first, bm = o.data.copy(), bmesh.new()
        first.transform(Matrix.Scale(much, 4) @ Matrix.Translation(-Vector((own.x, own.y, low.z))))
        for spot in spots:
            copy = first.copy()
            copy.transform(Matrix.Translation(spot - Vector((0, 0, 0.03 * much * 2 * half.z)) + moved))
            bm.from_mesh(copy)
        bm.to_mesh(o.data)
        bm.free()
        return
    if rel == "rim":  # in front, a little to the side, where one sees it
        top = [v.co for p in others for v in p.data.vertices if v.co.z > b.z - 0.06 * (b.z - a.z)]
        at = max(top, key=lambda p: (p.x - middle.x) * 0.5 - (p.y - middle.y) * 0.87)
        o.data.transform(Matrix.Translation(Vector((middle.x + 0.96 * (at.x - middle.x) - own.x, middle.y + 0.96 * (at.y - middle.y) - own.y, at.z - low.z - 0.06 * 2 * half.z)) + moved))
        return
    if rel in ("above", "over"):
        o.data.transform(Matrix.Translation(Vector((middle.x - own.x, middle.y - own.y, a.z - low.z if rel == "above" else b.z - low.z + 0.04)) + moved))
        return
    grip = (step.get("options") or {}).get("grip")
    if grip and len(others) > 1 or grip and "hand" not in others[0].name:
        middle = hand_of(others, -1 if grip == "right" else 1)
    spot = middle - own if not grip else middle  # a hand holds it where the game's hands do
    if rel in SIDES:
        way = Vector(SIDES[rel])
        i = next(i for i in range(3) if way[i])
        edge = b[i] if way[i] > 0 else a[i]
        spot[i] = edge - (low[i] if way[i] > 0 else high[i]) - way[i] * (inwards or A_LITTLE)
        if rel not in ("top", "under") and step.get("low"):  # it stands beside it, on the same ground
            spot.z = a.z - low.z
    elif rel == "tip":
        end = tip_of(others)
        spot = end - own
        if step.get("hangs"):
            spot.z = end.z - high.z + 0.02
            if under := below_the_end(others, end):
                spot = Vector((under.x - own.x, under.y - own.y, under.z - high.z + 0.02))
    elif rel == "around":
        spot.z = (a.z + b.z) / 2 - own.z
    elif rel == "inside" and step["shape"] == "thing" and not grip and step.get("to") == "all" and not (step.get("options") or {}).get("faces"):  # a skeleton hangs in a cage
        spot.z = b.z - high.z - 0.02
    elif rel == "bottom":  # inside, on its ground
        spot.z = a.z - low.z + (step.get("wall") or 0.0)
    if rel == "under" and step["shape"] == "thing":  # it stands on the middle of what is flat there, and the roots of a stump reach to one side
        top = extent(v.co for v in o.data.vertices if v.co.z > high.z - 0.05 * (high.z - low.z))
        spot.x, spot.y = middle.x - (top[0].x + top[1].x) / 2, middle.y - (top[0].y + top[1].y) / 2
    if rel == "top" and step["shape"] == "crown":  # on a head it sits around it, and on a lid it lies
        head = extent(v.co for p in others for v in p.data.vertices if v.co.z > b.z - half.z)
        wide = max(head[1].x - head[0].x, head[1].y - head[0].y)
        if 0.02 < wide < 2.7 * half.x:
            o.data.transform(Matrix.Translation(Vector((own.x, own.y, low.z))) @ Matrix.Scale(1.1 * wide / (2 * half.x), 4) @ Matrix.Translation(-Vector((own.x, own.y, low.z))))
            spot = Vector(((head[0].x + head[1].x) / 2 - own.x, (head[0].y + head[1].y) / 2 - own.y, spot.z - 0.8 * wide / (2 * half.x) * half.z))
            step["worn"] = True
    o.data.transform(Matrix.Translation(spot + moved))


def cut_by(o, tool, how="DIFFERENCE"):
    before = len(o.data.polygons)
    change = o.modifiers.new("cut", "BOOLEAN")
    change.object, change.operation, change.solver = tool, how, "EXACT"
    change.use_self = True
    change.material_mode = "TRANSFER"  # by number the walls of a cut would get the first material of the piece
    applied(o)
    if not len(o.data.polygons):
        raise Wrong(f"nothing would be left of {o.name}")
    return before != len(o.data.polygons)


def apart(tool):
    """Each thing in it as one of its own: of bars that cross, Blender would cut only the first"""
    groups = islands(tool)
    if len(groups) < 2:
        return [tool]
    out = []
    for faces in groups:
        number = {n: k for k, n in enumerate(sorted({n for f in faces for n in f.vertices}))}
        mesh = bpy.data.meshes.new("tool")
        mesh.from_pydata([tool.data.vertices[n].co for n in number], [], [[number[n] for n in f.vertices] for f in faces])
        mesh.materials.append(tool.data.materials[0])
        one = bpy.data.objects.new("tool", mesh)
        bpy.context.scene.collection.objects.link(one)
        out.append(one)
    return out


def applied(o):
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
    o.modifiers.clear()
    o.data = mesh


def finer(bm, axis, low, high, many):
    """More corners along one direction, so that it can be bent"""
    way = Vector([1.0 if i == axis else 0.0 for i in range(3)])
    for n in range(1, many):
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=way * (low[axis] + (high[axis] - low[axis]) * n / many), plane_no=way)


def longest(low, high, but=None):
    return max((i for i in range(3) if i != but), key=lambda i: round(high[i] - low[i], 4))


# ---- what a step can do. Each gets the step, and may give back a line that is told -------------------------------------------------
def draped(o, others):
    """A lattice on an arched lid follows the arch. What is flat or hollow below lets it lie as it is -> whether it was bent"""
    trees = [BVHTree.FromPolygons([v.co for v in p.data.vertices], [f.vertices for f in p.data.polygons]) for p in others]
    (low, high), (a, b) = box_of([o]), box_of(others)

    def drop(x, y):
        hits = [hit.z for tree in trees if (hit := tree.ray_cast(Vector((x, y, b.z + 1)), Vector((0, 0, -1)))[0])]
        return b.z - max(hits) if hits else None
    middle = (low + high) / 2
    top = drop(middle.x, middle.y)
    for share in (1.0, 0.92, 0.84, 0.76):  # smaller, until it doesn't hang down the sides
        spots = [(middle.x + (x - middle.x) * share, middle.y + (y - middle.y) * share) for x in (low.x, middle.x, high.x) for y in (low.y, middle.y, high.y)]
        rim = [drop(x, y) for x, y in spots]
        if top is None or top > 0.01 or None not in rim and max(rim) < 0.015:
            return False
        if None not in rim and max(rim) < 0.6 * (b.z - a.z):
            break
    else:
        return False
    o.data.transform(Matrix.Translation(middle) @ Matrix.Diagonal((share, share, 1, 1)) @ Matrix.Translation(-middle))
    low, high = box_of([o])

    def change(bm):
        for axis in (0, 1):
            finer(bm, axis, low, high, 7)
        for v in bm.verts:
            v.co.z -= drop(v.co.x, v.co.y) or 0
    edited(o, change)
    return True


def on_the_peak(o, others):
    """On top of a throne is on its back, and not in the air above the seat"""
    (low, high), (a, b) = box_of([o]), box_of(others)
    middle = (low + high) / 2
    if any(high[i] - low[i] > 0.4 * (b[i] - a[i]) for i in (0, 1)):
        return
    trees = [BVHTree.FromPolygons([v.co for v in p.data.vertices], [f.vertices for f in p.data.polygons]) for p in others]
    hits = [hit.z for tree in trees if (hit := tree.ray_cast(Vector((middle.x, middle.y, b.z + 1)), Vector((0, 0, -1)))[0])]
    if hits and b.z - max(hits) < 0.25 * (b.z - a.z):
        return
    near = [v.co for p in others for v in p.data.vertices if v.co.z > b.z - 0.05 * (b.z - a.z)]
    spot = sum(near, Vector()) / len(near)
    o.data.transform(Matrix.Translation(Vector((spot.x - middle.x, spot.y - middle.y, 0))))


def closed(o):
    """Models of the game are open where nobody looks, and out of such a one nothing can be cut"""
    if told(o)["open"]:
        def change(bm):
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)  # the walls of a chest are planes of their own that only lie side by side
            flat, seen = set(), set()  # a black square that is painted on a chimney is no hole, and filled it would lie there twice
            for first in bm.faces:
                if first in seen:
                    continue
                some, todo = [], [first]
                seen.add(first)
                while todo:
                    f = todo.pop()
                    some.append(f)
                    for e in f.edges:
                        for g in e.link_faces:
                            if g not in seen:
                                seen.add(g)
                                todo.append(g)
                if all(abs((v.co - first.verts[0].co).dot(first.normal)) < 1e-4 for f in some for v in f.verts):
                    flat.update(e for f in some for e in f.edges)
            bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and e not in flat], sides=0)
            rest = {e for e in bm.edges if e.is_boundary and e not in flat}
            while rest:  # a rim that isn't level, as where the lock of a chest is let in, is left out by Blender: a fan around its middle
                ring, todo = set(), [rest.pop()]
                while todo:
                    e = todo.pop()
                    ring.add(e)
                    near = {f for v in e.verts for f in v.link_edges} & rest
                    rest -= near
                    todo += near
                if len(ring) > 2 and all(sum(e in ring for e in v.link_edges) == 2 for e in ring for v in e.verts):
                    spots = {v for e in ring for v in e.verts}
                    middle = bm.verts.new(sum((v.co for v in spots), Vector()) / len(spots))
                    for e in ring:
                        loop = e.link_loops[0]
                        bm.faces.new((loop.link_loop_next.vert, loop.vert, middle)).material_index = loop.face.material_index
        edited(o, change, False)


def laid(o, step):
    """What was put to a side touches it, also where that is round or bent"""
    rel, moved = step.get("rel"), step.get("moved") or (0, 0, 0)
    if rel not in SIDES or step.get("worn") or step.get("low") or step.get("at") is not None or any(a and b for a, b in zip(moved, SIDES[rel])):
        return
    others = [p for p in piece(step.get("to")) if p is not o]
    if rel == "top" and step.get("shape") in ("lattice", "grid", "bars", "frame") and others and not any(moved) and draped(o, others):
        return
    (low, high), (a, b) = box_of([o]), box_of(others)
    small = low.x < high.x and all(high[i] - low[i] < 0.4 * (b[i] - a[i]) for i in range(3) if not SIDES[rel][i])  # what is large lies on its rim, and not in what is hollow
    away = (rel == "top" or step.get("flat")) and o.name in loose()
    if any(moved) or small or away:
        settled(o.data, rel, others, 1.0 if (away or rel != "top" and step.get("flat") and o.name in loose()) and step.get("shape") in ("thing", "star", "heart", "crescent", "plate", "ring", "gem", "crucifix") else 0.5 if any(moved) or away else 0.15)
    if rel == "top" and step.get("shape") == "thing":
        grounded(o, others)
    if rel == "under" and step.get("to") == "all" and others:
        o["bears"], high = True, high.z - low.z
        if A_LITTLE < (gap := air(o, others)) < 0.6 * high:
            o.data.transform(Matrix.Translation(Vector((0, 0, gap + 0.04 * high))))


def air(o, others, many=21):
    """How far it is from the top of a piece to what is above it. The tail of a raven hangs lower than its belly, but behind the stump. Below zero they are in each other"""
    (low, high), (a, b), below, above, gaps = box_of([o]), box_of(others), sampled([o])[0], sampled(others)[0], []
    for n in range(many * many):
        x, y = (max(low[i], a[i]) + (min(high[i], b[i]) - max(low[i], a[i])) * (k + 0.5) / many for i, k in enumerate(divmod(n, many)))
        top, foot = below.ray_cast(Vector((x, y, high.z + 1)), Vector((0, 0, -1)))[0], above.ray_cast(Vector((x, y, a.z - 1)), Vector((0, 0, 1)))[0]
        gaps += [foot.z - top.z] if top and foot else []
    return min(gaps, default=0.0)


def grounded(o, others):
    """A thing of the game has no flat foot: a skull stands on its teeth and floats beside a round top. It sinks until some of it is in what is below"""
    gaps = []
    for other in others:
        tree = BVHTree.FromPolygons([v.co for v in other.data.vertices], [f.vertices for f in other.data.polygons])
        for v in o.data.vertices:
            hit = tree.ray_cast(v.co + Vector((0, 0, 0.001)), Vector((0, 0, -1)))
            gaps += [hit[3]] if hit[0] else []
    low, high = box_of([o])
    if gaps and A_LITTLE < min(gaps) < high.z - low.z:
        o.data.transform(Matrix.Translation(Vector((0, 0, -min(gaps) - 0.04 * (high.z - low.z)))))


def fitted(step, size):
    """What nobody gave a size is made for the side where it is put: feet for a chest, and not a chest on four cubes -> (size, what to say). A lattice is never much wider than what it lies on, whatever was said"""
    rel, free, others = step.get("rel"), step.get("free") or [], piece(step.get("to")) if step.get("to") else []
    if not rel or not others or step.get("low"):
        return size, ""
    low, high = box_of(others)
    x, y, z = high - low
    if step["shape"] in ("lattice", "grid", "bars") and not free and rel in SIDES:
        wide, deep = {"front": (x, z), "back": (x, z), "left": (y, z), "right": (y, z)}.get(rel, (x, y))
        if size[0] > 1.15 * wide or size[1] > 1.15 * deep:
            new = [min(size[0], 0.96 * wide), min(size[1], 0.96 * deep), size[2]]
            return new, f"The {step['name']} was {size[0]:.2f} x {size[1]:.2f} m, wider than the side it lies on, and is {new[0]:.2f} x {new[1]:.2f} m now."
        return size, ""
    flat, long = step.get("flat"), max(x, y, z)
    most = {"corners": (0.2 * min(x, y), 0.2 * min(x, y), 0.35 * z), "tip": (0.18 * long,) * 3, "inside": (0.8 * x, 0.8 * y, 0.75 * z), "top": (0.9 * x, 0.9 * y, 0.6 * long), "under": (0.9 * x, 0.9 * y, long),
            "front": (0.9 * x, 0.9 * z, long) if flat else (0.9 * x, long, 0.9 * z),
            "left": (0.9 * y, 0.9 * z, long) if flat else (0.9 * y, long, 0.9 * z) if step["shape"] in OPENS else (long, 0.9 * y, 0.9 * z)}.get({"back": "front", "right": "left"}.get(rel, rel))
    if not most or not free:
        return size, ""
    if len(free) == 3:
        much = min([1.0, *(m / v for m, v in zip(most, size) if v and m > 0.01)])
        return [v * much for v in size], ""
    return [min(v, m) if i in free and m > 0.01 else v for i, (v, m) in enumerate(zip(size, most))], ""


def add(step):
    names = {o.name.lower() for o in bpy.data.objects}
    if step["name"].lower() in names:
        n = 2
        while f"{step['name']}{n}".lower() in names:
            n += 1
        step["name"] = f"{step['name']}{n}"
    rel, size, options = step.get("rel"), step["size"], step.get("options") or {}
    if None in size:  # it takes the size of the side where it lies
        fits = Vector((1, 1, 1))
        if rel and (others := piece(step.get("to"))):
            low, high = box_of(others)
            fits = high - low
        wide, deep = {"front": (fits.x, fits.z), "back": (fits.x, fits.z), "left": (fits.y, fits.z), "right": (fits.y, fits.z)}.get(rel, (fits.x, fits.y))
        if rel == "around":
            grown = 0.6 * (size[2] or (step.get("usual") or (0, 0, 0.05))[2])
            wide, deep = fits.x + grown, fits.y + grown
        much, high_ = step.get("cover", 0.9), (step.get("usual") or (1, 1, 1))[2]
        side = min(wide, deep) * much
        square = step.get("square")
        size = [side if square and v is None else v if v is not None else (wide * (1 if rel == "around" else much), deep * (1 if rel == "around" else much), high_)[i] for i, v in enumerate(size)]
    size, said = fitted(step, size)
    if rel == "above" and step.get("free") is None and step["size"] == list(step.get("usual") or ()):  # so large that all of it is under the roof
        low, high = box_of(piece(step.get("to")))
        size = [1.08 * (high.x - low.x) + 0.25, 1.1 * (high.y - low.y) + 0.2, (high.z - low.z) / 0.72 + 0.1]
    o = made(step["name"], step["shape"], size, step.get("look"), options)
    if step["shape"] == "thing" and step.get("look"):
        paint({"piece": o.name, "look": step["look"], "keep": step.get("keep", ())})
    if rel in SIDES and rel != "top" and step.get("flat") and not step.get("low"):
        if step["shape"] in STANDS:
            o.data.transform(Matrix.Rotation(-math.pi / 2, 4, "X"))
        outwards(o, rel)
    elif rel in ("left", "right") and step["shape"] in OPENS and not step.get("low"):
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    placed(o, step)
    if step["shape"] in OPENS and rel in ("front", "back", "left", "right") and step.get("at") is None and not any(step.get("moved") or ()) and not step.get("low"):
        against(o, [p for p in piece(step.get("to")) if p is not o], rel)
        if step.get("many", 1) > 1:
            repeat({"piece": o.name, "many": step["many"], **(step.get("row") or {})})
        return said
    if rel == "top" and step.get("at") is None and not any(step.get("moved") or ()) and (others := [p for p in piece(step.get("to")) if p is not o]):
        on_the_peak(o, others)
    many = step.get("many", 1)
    if rel in ("front", "back") and step["shape"] == "thing" and step.get("at") is None and not any(step.get("moved") or ()) and not step.get("low"):
        others, (low, high) = [p for p in piece(step.get("to")) if p is not o], box_of([o])
        if high.z - low.z > 1.5 * (high.x - low.x) and 4 < (slope := slope_of(others, rel)) < 50:  # swords lean against a rack that leans
            turned(o, (-slope if rel == "front" else slope, 0, 0), (low + high) / 2)
            if many > 1:
                repeat({"piece": o.name, "many": many, **(step.get("row") or {}), "share": 0.7, "leans": (rel, step.get("to"))})
            else:
                leant(o.data, rel, others)
            return said
    if many > 1:
        repeat({"piece": o.name, "many": many, "settles": (rel, step.get("to")) if rel in SIDES and not step.get("low") else None, **(step.get("row") or {})})
    else:
        laid(o, step)
    return said


def front_of(o, rel, low, high):
    """What one sees from a side -> ((low, high) of the wall there, (low, high) of an opening that it has already or None). What lies far behind the wall doesn't count: the front of an oven is narrower than the oven"""
    i, way = next(i for i in range(3) if SIDES[rel][i]), Vector(SIDES[rel])
    j, k = [n for n in range(3) if n != i]
    tree, long = BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]), high[i] - low[i]

    def seen(a, b, many=30):
        """{(column, row): the spot}, one cell more on each side, and how large a cell is"""
        cell, out = [(b[n] - a[n]) / many for n in (j, k)], {}
        for x in range(-1, many + 1):
            for y in range(-1, many + 1):
                spot = Vector((0, 0, 0))
                spot[i], spot[j], spot[k] = (high if way[i] > 0 else low)[i] + way[i], a[j] + cell[0] * (x + 0.5), a[k] + cell[1] * (y + 0.5)
                if hit := tree.ray_cast(spot, -way)[0]:
                    out[x, y] = hit
        near = {at for at, hit in out.items() if abs(hit[i] - (high if way[i] > 0 else low)[i]) < 0.2 * long}
        return out, near, cell
    a, b = low, high
    for _ in range(2):  # the second look is at the wall alone, so that it is exact
        out, near, cell = seen(a, b)
        if len(near) < 9:
            return (low, high), None
        a, b = extent(out[at] for at in near)
    rows = {y: [x for x, y2 in near if y2 == y] for _, y in near}
    deep = [at for at in out if at not in near and at[1] in rows and min(rows[at[1]]) < at[0] < max(rows[at[1]])]
    there = None
    if len(deep) > 20:
        c, d = extent(out[at] for at in deep)
        there = [Vector([v[n] + sign * (cell[(j, k).index(n)] / 2 if n != i else 0) for n in range(3)]) for v, sign in ((c, -1), (d, 1))]
    a[i], b[i] = low[i], high[i]
    return (a, b), there


def cut(step):
    some = piece(step.get("to"))
    if step.get("to") == "all" and len(some) > 1:  # "at the front" of a thing of several pieces is in its body, the largest
        room = lambda o: (lambda low, high: math.prod(b - a + 0.01 for a, b in zip(low, high)))(*box_of([o]))
        some = [next((o for o in some if o.name == "body"), max(some, key=room))]
        step = {**step, "to": some[0].name}
    o = some[0] if len(some) == 1 else one_piece(step.get("to"))
    closed(o)
    if tool := step.get("with"):  # another piece as the tool: it stays
        other = one_piece(tool)
        if not cut_by(o, other):
            raise Wrong(f"{other.name} doesn't touch {o.name}, so nothing was cut")
        return
    rel, (low, high) = step.get("rel") or "top", box_of([o])
    i = next(i for i in range(3) if SIDES[rel][i])
    long = high[i] - low[i]
    deep = long + 0.02 if step.get("through") else min(step.get("deep") or 0.5 * long, long + 0.02)
    w, d = step["size"][:2]
    shape = step["shape"]
    (wall, there), told_ = front_of(o, rel, low, high) if shape == "doorway" and not step.get("through") else ((low, high), None), None
    j = next(k for k in range(3) if k != i)
    if shape == "doorway" and not step.get("fits") and not step.get("through") and (w > 0.9 * (wall[1][j] - wall[0][j]) or d > 0.96 * (wall[1].z - wall[0].z)):
        step, told_, wall_ = {**step, "fits": True}, (w, d), (wall[1][j] - wall[0][j], wall[1].z - wall[0].z)  # a gap without walls would be left. The measures were meant for a body that is there no more
    if step.get("fits"):  # nobody said how large: then it leaves something of the wall
        most = min([1.0, *((0.55 if k != 2 else 0.65) * (wall[1][k] - wall[0][k]) / v for k, v in zip([k for k in range(3) if k != i], (w, d)) if v)])
        w, d = w * most, d * most
    if there and shape == "doorway" and rel in ("front", "back", "left", "right"):  # it has a square one: the arch goes round it, or nobody would see an arch
        half, up = (there[1][j] - there[0][j]) / 2, there[1].z - there[0].z
        r = min(1.27 * half, 0.45 * (wall[1][j] - wall[0][j]))
        w, d = 2 * r, min(up - math.sqrt(max(r * r - half * half, 0)) + r, 0.96 * (wall[1].z - there[0].z))
        wall = tuple(Vector([there[m][n] if n in (j, 2) else wall[m][n] for n in range(3)]) for m in (0, 1))
    standing = shape in STANDS
    tool = made("tool", shape, (w, deep + 0.02, d) if standing else (w, d, deep + 0.02), step.get("look") or mostly(o), {"even": True, "thick": 0.12 * min(w, d) + 0.01, **(step.get("options") or {})} if shape in ("lattice", "grid", "bars") else step.get("options") or {})
    if standing and rel in ("front", "back", "left", "right"):
        if rel in ("left", "right"):
            tool.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    else:
        if standing:
            tool.data.transform(Matrix.Rotation(-math.pi / 2, 4, "X"))
        outwards(tool, rel)
    placed(tool, {**step, "at": None, "rel": rel, "to": o.name}, deep)
    if step.get("low"):  # a doorway begins at the ground
        a, _ = box_of([tool])
        sill = 0.0 if there else 0.12 * (wall[1].z - wall[0].z) if step.get("fits") and not step.get("through") else -0.01  # what isn't gone through keeps its floor
        tool.data.transform(Matrix.Translation((0, 0, wall[0].z - a.z + sill)))
    if step.get("fits") and not step.get("moved") and step.get("many", 1) < 2:
        tool.data.transform(Matrix.Translation([0 if n in (i, 2) else (wall[0][n] + wall[1][n] - low[n] - high[n]) / 2 for n in range(3)]))
    if step.get("many", 1) > 1:
        repeat({"piece": "tool", "many": step["many"], **(step.get("row") or {})})
    good = any([cut_by(o, one) for one in apart(tool)])
    for one in list(bpy.data.objects):
        if one.name.startswith("tool"):
            bpy.data.objects.remove(one)
    if not good:
        raise Wrong(f"it doesn't reach {o.name}, so nothing was cut")
    if told_:
        return f"The opening of {told_[0]:g} x {told_[1]:g} m is larger than the {rel} of {o.name} ({wall_[0]:.2f} x {wall_[1]:.2f} m), so it became {w:.2f} x {d:.2f} m."


def hollow(step):
    o = one_piece(step.get("piece"))
    low, high = box_of([o])
    size, wall, way = high - low, step.get("wall") or 0.08 * min(high - low), step.get("open", "top")
    if 2 * wall > 0.9 * min(size):
        raise Wrong(f"walls of {wall:g} m leave no room in {o.name}")
    tool = o.copy()
    tool.data = o.data.copy()
    bpy.context.scene.collection.objects.link(tool)
    middle = (low + high) / 2
    for v in tool.data.vertices:
        v.co = Vector([middle[i] + (v.co[i] - middle[i]) * (size[i] - 2 * wall) / size[i] for i in range(3)])
    if way in SIDES:
        i = next(i for i in range(3) if SIDES[way][i])
        up, far = SIDES[way][i], (size[i] - 2 * wall) / 2
        for v in tool.data.vertices:  # from its middle on it goes beyond that side
            much = (v.co[i] - middle[i]) * up
            if much > 0.35 * far:
                v.co[i] += up * (wall + 0.02) * (1 if much > 0.5 * far else 0)
    if step.get("look"):
        tool.data.materials.clear()
        tool.data.materials.append(material(step["look"]))
    cut_by(o, tool)
    bpy.data.objects.remove(tool)


def trim(step):
    """Cuts a side off, flat"""
    those, whole = piece(step.get("piece")), step.get("piece") in (None, "all")
    ends, way = box_of(those), Vector(SIDES[step["side"]])
    i = next(i for i in range(3) if way[i])
    if whole and len(those) > 1:  # one cut through all of it, not one through each
        much = step["much"] if step.get("much") else (ends[1][i] - ends[0][i]) * step.get("share", 0.5)
        at = ends[1][i] - much if way[i] > 0 else ends[0][i] + much
        if much >= ends[1][i] - ends[0][i]:
            raise Wrong("nothing would be left of it")
        for o in those:
            low, high = box_of([o])
            if (low[i] >= at - 1e-4) if way[i] > 0 else (high[i] <= at + 1e-4):
                bpy.data.objects.remove(o)
            elif (high[i] > at + 1e-4) if way[i] > 0 else (low[i] < at - 1e-4):
                trim({"piece": o.name, "side": step["side"], "much": high[i] - at if way[i] > 0 else at - low[i]})
        return
    for o in those:
        low, high = box_of([o])
        edge = high[i] if way[i] > 0 else low[i]
        much = step["much"] if step.get("much") else (high[i] - low[i]) * step.get("share", 0.5)
        if not told(o)["open"]:  # as a cut, so that what is hollow stays open
            size = high - low + Vector((1, 1, 1))
            knife = made("knife", "box", size, mostly(o), {})
            spot = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, (low.z + high.z - size.z) / 2))
            spot[i] = edge - way[i] * much + way[i] * size[i] / 2 - (size.z / 2 if i == 2 else 0)
            knife.data.transform(Matrix.Translation(spot))
            cut_by(o, knife)
            bpy.data.objects.remove(knife)
            continue

        def change(bm, at=edge - way[i] * much):
            spot = Vector((0, 0, 0))
            spot[i] = at
            found = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=spot, plane_no=way, clear_outer=True)
            bmesh.ops.holes_fill(bm, edges=[e for e in found["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
            if not bm.faces:
                raise Wrong(f"nothing would be left of {o.name}")
        edited(o, change)


def bend(step):
    names = piece(step.get("piece"))
    low, high = box_of(names)
    way = Vector(SIDES[step.get("side", "back")])
    d = next(i for i in range(3) if way[i])
    a = longest(low, high, d)
    start = low[a] + (0.65 * (high[a] - low[a]) if step.get("upper") and a == 2 else 0.0)  # below it nothing changes
    long, angle = high[a] - start, math.radians(min(350, max(1, step.get("degrees", 40))))
    radius, middle, both = long / angle, (low[d] + high[d]) / 2, a != 2  # what lies is bent like a bow around its middle, what stands from its foot
    for o in names:
        def change(bm):
            many = max(4, min(24, round(math.degrees(angle) / 9)))
            finer(bm, a, Vector([start if i == a else low[i] for i in range(3)]), high, many)
            if start > low[a]:
                finer(bm, a, low, Vector([2 * start - low[a] if i == a else high[i] for i in range(3)]), 2)
            for v in bm.verts:
                s = v.co[a] - (low[a] + high[a]) / 2 if both else v.co[a] - start
                if s < 0 and not both:
                    continue
                off = (v.co[d] - middle) * way[d]
                t = s / radius
                along, out = (radius - off) * math.sin(t), radius - (radius - off) * math.cos(t)
                v.co[a] = along + ((low[a] + high[a]) / 2 if both else start)
                v.co[d] = middle + way[d] * out
        edited(o, change)


def by_height(step, change_, many=12):
    names = piece(step.get("piece"))
    low, high = box_of(names)
    a = longest(low, high) if step.get("long") else 2
    middle = (low + high) / 2
    for o in names:
        def change(bm):
            finer(bm, a, low, high, many)
            for v in bm.verts:
                change_(v, (v.co[a] - low[a]) / max(1e-9, high[a] - low[a]), [i for i in range(3) if i != a], middle)
        edited(o, change)


def twist(step):
    shafts_ = {}
    angle, said, those = math.radians(step.get("degrees") or 180), "", piece(step.get("piece"))
    (low, high), tall = box_of(those), lambda o: box_of([o])[1].z - box_of([o])[0].z
    if len(those) > 1 and len(shafts := [o for o in those if tall(o) > 0.6 * (high.z - low.z)]) == 1:  # a pillar turns around itself on its foot, which stays
        step = {**step, "piece": shafts[0].name}
        for o in those:
            if o is not shafts[0]:
                closed(o)  # its foot had no top where the shaft stood
    for o in piece(step.get("piece")):
        low, high = box_of([o])
        middle, size = (low + high) / 2, high - low
        rows = sorted({round(v.co.z, 3) for v in o.data.vertices})
        ends = max(zip(rows, rows[1:]), key=lambda two: two[1] - two[0])
        shaft = ends if ends[1] - ends[0] > 0.45 * size.z and ends[1] - ends[0] < 0.97 * size.z else None  # the foot and the head of a pillar stay as they are, and only the long part between them turns
        corners = {round(math.degrees(math.atan2(v.co.y - middle.y, v.co.x - middle.x)) / 9) for v in o.data.vertices if math.hypot((v.co.x - middle.x) / max(size.x, 1e-6), (v.co.y - middle.y) / max(size.y, 1e-6)) > 0.35}
        if 6 <= len(corners) < 16 or shaft and len(corners) >= 6:  # a shaft of the game with eight sides has long triangles, and twisted it would look crumpled: so it gets more corners all around
            def rounder(bm, spot=middle):
                for n in range(8):
                    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=spot, plane_no=Vector((math.cos(math.pi * n / 8), math.sin(math.pi * n / 8), 0)))
            edited(o, rounder)
        around = {round(math.degrees(math.atan2((v.co.y - middle.y) / max(size.y, 1e-6), (v.co.x - middle.x) / max(size.x, 1e-6))) / 9) for v in o.data.vertices if ((v.co.x - middle.x) / max(size.x, 1e-6)) ** 2 + ((v.co.y - middle.y) / max(size.y, 1e-6)) ** 2 > 0.2}
        far = [math.hypot((v.co.x - middle.x) / max(size.x, 1e-6), (v.co.y - middle.y) / max(size.y, 1e-6)) for v in o.data.vertices]
        far = [r for r in far if r > 0.8 * max(far)]
        if shaft:
            within = [v for v in o.data.vertices if shaft[0] - 0.001 <= v.co.z <= shaft[1] + 0.001]
            wide = {n: [math.hypot(v.co.x - middle.x, v.co.y - middle.y) for v in within if round((math.degrees(math.atan2(v.co.y - middle.y, v.co.x - middle.x)) % 90) / 45) % 2 == n] for n in (0, 1)}
            ribs = o.name, shaft, 1 if max(wide[1] or [0]) >= max(wide[0] or [0]) else 0
            shafts_[o.name] = ribs[1:]
        elif len(around) >= 12 and max(far) < 1.12 * sorted(far)[len(far) // 4]:  # on what is smooth and round nobody would see a twist
            for v in o.data.vertices:
                t = 4 * math.atan2(v.co.y - middle.y, v.co.x - middle.x)
                for i in (0, 1):
                    v.co[i] = middle[i] + (v.co[i] - middle[i]) * (0.86 + 0.14 * math.cos(t))
            said = f"{o.name} is round, so it got four ribs: without them nobody sees a twist."

    def change(v, s, sides, middle):
        i, j = sides
        x, y, c, t = v.co[i] - middle[i], v.co[j] - middle[j], math.cos(angle * s), math.sin(angle * s)
        v.co[i], v.co[j] = middle[i] + c * x - t * y, middle[j] + t * x + c * y
    many = max(6, min(32, round(math.degrees(abs(angle)) / 12)))
    for o in piece(step.get("piece")):
        if o.name not in shafts_:
            by_height({**step, "piece": o.name}, change, many)
            continue
        (a, b), corner = shafts_[o.name]
        low, high = box_of([o])
        if high.z - b > 0.02:  # its head has four sides, and stands as it stood when the shaft comes round to one of them. The slab on it is often a piece of its own, and gaps were seen under it
            angle = math.copysign(math.pi / 2 * max(1, math.ceil(abs(angle) / (math.pi / 2) - 0.01)), angle)
        spot = (low + high) / 2

        def turned_(bm):
            finer(bm, 2, (0, 0, a), (0, 0, b), max(12, many))
            for v in bm.verts:
                s = min(1.0, max(0.0, (v.co.z - a) / (b - a)))
                x, y = v.co.x - spot.x, v.co.y - spot.y
                t, r = math.atan2(y, x), math.hypot(x, y)
                if a - 0.001 <= v.co.z <= b + 0.001:  # its four ribs grow out of the foot and end in the head
                    r *= 1 - 0.2 * min(1.0, 8 * s, 8 * (1 - s)) * (0.5 + 0.5 * math.cos(4 * t) * (1 if corner else -1))
                v.co.x, v.co.y = spot.x + r * math.cos(t + angle * s), spot.y + r * math.sin(t + angle * s)
        edited(o, turned_)
        said = f"The shaft of {o.name} turns between its foot and its head, with four ribs so that it is seen."
    return said


def taper(step):
    much, low = step.get("share", 0.6), step.get("side") == "under"

    def change(v, s, sides, middle):
        for i in sides:
            v.co[i] = middle[i] + (v.co[i] - middle[i]) * (1 + (much - 1) * (1 - s if low else s))
    by_height(step, change, 4)


def swell(step):
    much = step.get("share", 1.3) - 1

    def change(v, s, sides, middle):
        for i in sides:
            v.co[i] = middle[i] + (v.co[i] - middle[i]) * (1 + much * math.sin(math.pi * s))
    by_height(step, change, 10)


def soften(step):
    """Takes the edges off"""
    for o in piece(step.get("piece")):
        low, high = box_of([o])
        thin = min(v for v in high - low if v > 1e-5)
        much = min(step.get("much") or 0.12 * thin, 0.45 * thin)
        edited(o, lambda bm: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5))
        change = o.modifiers.new("round", "BEVEL")
        change.width, change.segments, change.limit_method, change.angle_limit = much, 3 if much > 0.015 else 1, "ANGLE", math.radians(35)
        change.use_clamp_overlap = True
        applied(o)


def outline_of(spots):
    """How far a thing goes from its middle, seen from above -> (its middle, radius(angle))"""
    flat = sorted({(round(p.x, 4), round(p.y, 4)) for p in spots})

    def half(row):
        out = []
        for p in row:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    hull = half(flat) + half(flat[::-1])
    if len(hull) < 3:
        raise Wrong("it is too thin to be made round")
    x, y = ((min(p[i] for p in hull) + max(p[i] for p in hull)) / 2 for i in (0, 1))

    def radius(t):
        c, s, best = math.cos(t), math.sin(t), 1e-6
        for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1]):
            ex, ey, ox, oy = bx - ax, by - ay, ax - x, ay - y
            under = c * ey - s * ex
            if abs(under) > 1e-9 and -1e-6 <= (ox * s - oy * c) / under <= 1 + 1e-6:
                best = max(best, (ox * ey - oy * ex) / under)
        return best
    return Vector((x, y, 0)), radius


def circle(step):
    """Round, seen from above: each corner keeps its share of the way from the middle to the rim, and the rim becomes a circle"""
    some = piece(step.get("piece"))
    low, high = box_of(some)
    rows = {}
    for o in some:
        for v in o.data.vertices:
            rows.setdefault(min(7, int(8 * (v.co.z - low.z) / max(high.z - low.z, 1e-6))), []).append(v.co)
    room = {n: (lambda a, b: (b.x - a.x) * (b.y - a.y))(*extent(row)) for n, row in rows.items()}
    middle, radius = outline_of([p for n, row in rows.items() if room[n] > 0.6 * max(room.values()) for p in row])  # without the pipe that leans out behind an oven
    far = [radius(math.pi * n / 36) for n in range(72)]
    if min(far) > 0.9 * max(far):
        return "It is round already, seen from above."
    wide = math.sqrt(sum(r * r for r in far) / len(far))
    for o in some:
        a, b = box_of([o])

        def change(bm):
            if max(b.x - a.x, b.y - a.y) > 0.4 * max(high.x - low.x, high.y - low.y):  # what goes far around needs corners all around
                for n in range(8):
                    t = math.pi * n / 8
                    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=middle, plane_no=Vector((math.cos(t), math.sin(t), 0)))
            for v in bm.verts:
                x, y = v.co.x - middle.x, v.co.y - middle.y
                if math.hypot(x, y) > 1e-5:
                    share = wide / radius(math.atan2(y, x))
                    v.co.x, v.co.y = middle.x + x * share, middle.y + y * share
        edited(o, change)


def crack(step):
    """Narrow jagged grooves, dark inside, that run down a side of it. A piece that is too small for one leaves them to the largest"""
    broad = lambda o: (lambda low, high: (high.x - low.x + 0.01) * (high.z - low.z + 0.01))(*box_of([o]))
    some = sorted(piece(step.get("piece")), key=broad, reverse=True)[:2]
    for o in dict.fromkeys([*some, max(piece("all"), key=broad)]):
        if said := cracked(o, step):
            return said
    raise Wrong(f"{some[0].name} is too thin or too open for a crack. \"make the {some[0].name} rough\" makes it uneven instead")


def cracked(o, step):
    low, high = box_of([o])
    size, chance, done = max(high - low), random.Random(step.get("seed", 5)), 0
    way = Vector(SIDES[step["side"]] if step.get("side") in ("front", "back", "left", "right") else SIDES["front"])
    i = 0 if way.x else 1
    j = 1 - i
    wide = min(0.045, max(0.012, 0.022 * size)) * (1.5 if step.get("deep") else 1.0)
    before, was = told(o)["open"], 0.0
    if before:
        closed(o)
    for n in range(step.get("many", 3) * 6):
        if done >= step.get("many", 3):
            break
        side = way if done % 3 != 2 else -way  # the third one is behind it
        tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons])
        at = [0.0, low.z + (high.z - low.z) * chance.uniform(0.6, 0.92)]
        seen = []
        for k in range(25):  # where the piece really is at this height: a shaft is narrower than its foot
            spot = Vector((0, 0, at[1]))
            spot[j] = low[j] + (high[j] - low[j]) * (k + 0.5) / 25
            spot[i] = (high if side[i] > 0 else low)[i] + side[i]
            hit, normal, *_ = tree.ray_cast(spot, -side)
            if hit and abs(normal.dot(side)) > 0.5:
                seen.append(spot[j])
        if not seen:
            continue
        at[0] = seen[int(len(seen) * chance.uniform(0.3, 0.7))]
        lean, line = chance.uniform(-0.5, 0.5), []
        for k in range(chance.randint(7, 10)):
            spot = Vector((0, 0, at[1]))
            spot[j] = at[0]
            spot[i] = (high if side[i] > 0 else low)[i] + side[i]
            hit, normal, *_ = tree.ray_cast(spot, -side)
            if hit is None or line and (hit - line[-1][0]).length > 0.3 * size:
                break
            line.append((hit, normal if normal.dot(side) > 0 else -normal))
            step_ = size * chance.uniform(0.035, 0.075)
            turn_ = lean + (0.75 if k % 2 else -0.75) * chance.uniform(0.6, 1.2)
            at = [at[0] + step_ * math.sin(turn_), at[1] - step_ * math.cos(turn_)]
        if len(line) < 5:
            continue
        bm, rows = bmesh.new(), []
        for k, (hit, normal) in enumerate(line):
            along = (line[min(k + 1, len(line) - 1)][0] - line[max(k - 1, 0)][0]).normalized()
            across = along.cross(normal).normalized()
            w = wide * (0.12 + 0.88 * math.sin(math.pi * (k + 0.35) / (len(line) - 0.3)) ** 0.6) / 2
            rows.append([bm.verts.new(hit + across * w * 1.4 + normal * wide * 0.5), bm.verts.new(hit - across * w * 1.4 + normal * wide * 0.5), bm.verts.new(hit - normal * 2.2 * w)])
        for a, b in zip(rows, rows[1:]):
            for m in range(3):
                bm.faces.new((a[m], a[(m + 1) % 3], b[(m + 1) % 3], b[m]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new("tool")
        bm.to_mesh(mesh)
        bm.free()
        tool = bpy.data.objects.new("tool", mesh)
        bpy.context.scene.collection.objects.link(tool)
        mesh.materials.append(material(step["look"]))
        whole, (a, b) = o.data.copy(), box_of([o])
        try:
            good = cut_by(o, tool) and all((c - d).length < 0.02 * size for c, d in zip(box_of([o]), (a, b)))
        except Wrong:
            good = False
        dark = sum(f.area for f in o.data.polygons if o.data.materials[f.material_index] and o.data.materials[f.material_index].name == step["look"]) if good else 0
        good = good and dark - was > 0.6 * wide * sum((c[0] - d[0]).length for c, d in zip(line, line[1:]))  # else it is a scratch of a few triangles
        was = dark if good else was
        if not good:
            o.data = whole
        done += good
        bpy.data.objects.remove(tool)
    return done and f"{o.name} has {done} crack{'s' * (done > 1)}: jagged grooves, {wide * 100:.0f} cm wide and dark inside.{' There was no room for more.' if done < step.get('many', 3) else ''}"


def smooth(step):
    for o in piece(step.get("piece")):
        edited(o, lambda bm: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5))
        change = o.modifiers.new("smooth", "SUBSURF")
        change.levels = 1 if len(o.data.polygons) > 400 else 2
        applied(o)


def rough(step):
    some = piece(step.get("piece"))
    for o in some:
        low, high = box_of([o])
        size, much = max(high - low), step.get("much") or (0.012 if step.get("worn") else 0.03) * max(high - low)

        def change(bm):
            for n in range(6):
                long = [e for e in bm.edges if e.calc_length() > size / 7]
                if not long or len(bm.faces) > 3000 or n and len(bm.faces) > 900 / len(some):  # a figure of twenty pieces shall not have thousands of faces
                    break
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm, faces=bm.faces)
            noise(bm.verts, much, size * 0.35, step.get("seed", 3))
            for v in bm.verts:
                v.co.z = max(v.co.z, low.z)
        edited(o, change)
    if step.get("worn"):
        return f"{step['worn']}: the surface became uneven, without lines drawn on it. For a deep one: \"cut a slot 0.02 x 0.3 m into the front of the NAME\"."


def repeat(step):
    o, many = one_piece(step.get("piece")), step.get("many", 2)
    low, high = box_of([o])
    size, first, bm = high - low, o.data.copy(), bmesh.new()
    if step.get("circle"):  # those that lie on it stay within its edge
        others = [p for p in piece(step.get("to")) if p is not o] if step.get("to") else []
        a, b = box_of(others) if others else (low * 0, high * 0)
        middle, own = (a + b) / 2, (low + high) / 2
        far = step.get("radius") or (Vector((own.x - middle.x, own.y - middle.y)).length if (own - middle).xy.length > 0.02 else max(b.x - a.x, b.y - a.y) / 2 - (0.7 * max(size.x, size.y) if (step.get("settles") or [""])[0] == "top" else 0) or 0.5)
        moves = []
        start = Vector((own.x - middle.x, own.y - middle.y))
        angle0 = math.atan2(start.y, start.x) if start.length > 0.02 else -math.pi / 2
        for n in range(many):
            t = 2 * math.pi * n / many
            home = Matrix.Translation(Vector((middle.x + far * math.cos(angle0), middle.y + far * math.sin(angle0), 0)) - Vector((own.x, own.y, 0)))
            centre = Vector((middle.x, middle.y, 0))
            moves.append(Matrix.Translation(centre) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Translation(-centre) @ home)
    else:
        way = Vector(SIDES[step.get("side", "right")])
        i = next(i for i in range(3) if way[i])
        if step.get("over"):  # so many spread over a piece
            a, b = box_of([p for p in piece(step["over"]) if p is not o] or [o])
            room = (b[i] - a[i]) - size[i]
            gap = room / max(1, many - 1) * step.get("share", 0.9)
            start = (a[i] + b[i]) / 2 - gap * (many - 1) / 2 - (low[i] + high[i]) / 2
            offsets = [start + gap * n for n in range(many)]
        else:
            gap = (step.get("gap") or size[i] * 1.5) * way[i]
            offsets = [gap * n for n in range(many)]
        moves = [Matrix.Translation(Vector([v if k == i else 0 for k in range(3)])) for v in offsets]
    for m in moves:
        copy = first.copy()
        copy.transform(m)
        if step.get("leans"):
            leant(copy, step["leans"][0], [p for p in piece(step["leans"][1]) if p is not o])
        if step.get("settles"):
            settled(copy, step["settles"][0], [p for p in piece(step["settles"][1]) if p is not o])
        bm.from_mesh(copy)
    bm.to_mesh(o.data)
    bm.free()


def mirror(step):
    i = {"left": 0, "right": 0, "front": 1, "back": 1, "top": 2, "under": 2}[step.get("side", "left")]
    middle = 0.0
    if step.get("to"):
        a, b = box_of(piece(step["to"]))
        middle = (a[i] + b[i]) / 2
    for o in piece(step.get("piece")):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        many = len(bm.verts)
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        for v in bm.verts[many:]:
            v.co[i] = 2 * middle - v.co[i]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()


def move(step):
    names = piece(step.get("piece"))
    if step.get("rel") or step.get("at") is not None:
        o = one_piece(step.get("piece"))
        placed(o, step)
        laid(o, step)
        return
    for o in names:
        o.data.transform(Matrix.Translation(Vector(step.get("moved") or (0, 0, 0))))


def turn(step):
    names = piece(step.get("piece"))
    low, high = box_of(names)
    about = (low + high) / 2
    if step.get("edge"):
        way = Vector(SIDES[step["edge"]])
        about = Vector([about[i] if not way[i] else (high[i] if way[i] > 0 else low[i]) for i in range(3)])
        about.z = low.z
    elif step.get("piece") not in (None, "all") and any(step["turn"][:2]) and high.z - low.z > 1.5 * max(high.y - low.y, min(high.x - low.x, high.y - low.y)):
        foot = [v.co for o in names for v in o.data.vertices if v.co.z < low.z + 0.05 * (high.z - low.z)]  # it may lean, and then its foot isn't under its middle
        about = Vector([sum(p[i] for p in foot) / len(foot) for i in (0, 1)] + [low.z])  # what stands upright tilts on its foot, and stays where it is fixed
    for o in names:
        turned(o, step["turn"], about)


def size(step):
    names = piece(step.get("piece"))
    low, high = box_of(names)
    foot = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    borne = [o for o in piece("all") if o not in names] if len(names) == 1 and names[0].get("bears") else []
    if borne:  # its middle is that of its top, for the roots of a stump reach to one side
        top = extent(v.co for v in names[0].data.vertices if v.co.z > high.z - 0.05 * (high.z - low.z))
        foot.x, foot.y = (top[0].x + top[1].x) / 2, (top[0].y + top[1].y) / 2
    wanted = step.get("size") or (None, None, None)
    much = [w / max(1e-9, high[i] - low[i]) if w else None for i, w in enumerate(wanted)]
    if step.get("axis_share"):
        much[step["axis"]] = step["axis_share"]
    elif step.get("share"):
        much = [step["share"]] * 3
    elif step.get("alone") is None and sum(v is not None for v in much) == 1:
        much = [next(v for v in much if v)] * 3
    for o in names:
        for v in o.data.vertices:
            v.co = Vector([foot[i] + (v.co[i] - foot[i]) * (much[i] or 1) for i in range(3)])
    for o in borne:  # what it bears stays on it
        o.data.transform(Matrix.Translation(Vector((0, 0, (high.z - low.z) * ((much[2] or 1) - 1)))))


def paint(step):
    """What the original is made of stays known behind an @, and what keeps its own material gets a ~ before the new one that it lies beside"""
    for o in piece(step.get("piece")):
        old = [m.name for m in o.data.materials]
        first = [f.material_index for f in o.data.polygons]
        new = []
        for name in old:
            base = name.split("@")[-1] if "own" in name else ""
            if step.get("only") is not None and base not in step["only"] or base in step.get("keep", ()) and name[0] != "~" and "@" in name:
                new.append(name)  # it was painted by itself before
            else:
                new.append(f"~{step['look']}@{base}" if base in step.get("keep", ()) else f"{step['look']}@{base}" if base else step["look"])
        o.data.materials.clear()
        for name in new or [step["look"]]:
            o.data.materials.append(material(name))
        for face, n in zip(o.data.polygons, first):
            face.material_index = n if new else 0


def mostly(o):
    """The name of the material that most of it has"""
    much = {}
    for f in o.data.polygons:
        much[f.material_index] = much.get(f.material_index, 0.0) + f.area
    return o.data.materials[max(much, key=much.get)].name


def remove(step):
    for o in piece(step.get("piece")):
        bpy.data.objects.remove(o)


def rename(step):
    one_piece(step.get("piece")).name = step["name"]


def simpler(step):
    for o in piece(step.get("piece")):
        many = sum(len(p.vertices) - 2 for p in o.data.polygons)
        change = o.modifiers.new("simpler", "DECIMATE")
        change.ratio = min(1, step["faces"] / many) if step.get("faces") else step.get("share", 0.5)
        applied(o)


def split(step):
    """A part of a piece becomes a piece of its own: "make the top 0.2 m of the body a piece called lid" """
    o = one_piece(step.get("piece"))
    other = o.copy()
    other.data = o.data.copy()
    other.name = step["name"]
    bpy.context.scene.collection.objects.link(other)
    low, high = box_of([o])
    i = next(i for i in range(3) if SIDES[step["side"]][i])
    much = step.get("much") or (high[i] - low[i]) * step.get("share", 0.5)
    opposite = {"top": "under", "under": "top", "front": "back", "back": "front", "left": "right", "right": "left"}
    trim({"piece": o.name, "side": step["side"], "much": much})
    trim({"piece": other.name, "side": opposite[step["side"]], "much": high[i] - low[i] - much})


def fittings(step):
    """Metal on the corners of a thing that has some: only where its surface really reaches into the corner"""
    others = piece(step.get("piece"))
    low, high = box_of(others)
    side = min(0.12, max(0.04, 0.07 * min(high.x - low.x, high.z - low.z)))
    trees = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]) for o in others]
    mesh, bm, many = bpy.data.meshes.new(step["name"]), bmesh.new(), 0
    for spot in (Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)):
        if min(tree.find_nearest(spot)[3] for tree in trees) > 0.6 * side:
            continue
        a, b = [], []
        for i in range(3):
            out = 0.0 if i == 2 and spot.z == low.z else 0.012  # it stands on the ground
            a.append(spot[i] - out if spot[i] == low[i] else spot[i] - side)
            b.append(spot[i] + side if spot[i] == low[i] else spot[i] + out)
        prism(bm, [(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], a[2], b[2])
        many += 1
    if many < 4:
        bm.free()
        raise Wrong("it has no corners on which fittings could sit")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(step["look"]))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(step["name"], mesh))


def bare(step):
    """What hangs on a rack goes: it is of metal, and the rack isn't"""
    many = 0
    for o in piece("all"):
        gone = {f.index for f in o.data.polygons if o.data.materials[f.material_index].name.split("@")[-1] in step["only"]}
        many += len(gone)
        if len(gone) == len(o.data.polygons):
            bpy.data.objects.remove(o)
        elif gone:
            edited(o, lambda bm, gone=gone: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in gone], context="FACES"), False)
    if not many:
        raise Wrong("nothing hangs on it")
    return "What hung on it is gone."


def breaks(step):
    """A jagged hole in the side of something thin, a little before its middle, where boards are gone"""
    others = piece(step.get("piece"))
    low, high = box_of(others)
    size, chance = high - low, random.Random(7)
    long, across = (0, 1) if size.x >= size.y else (1, 0)
    side = -1 if across == 1 else 1  # the side that one sees in the picture
    at, r = (low + high) / 2, min(0.3 * size[long], 0.34 * size.z)
    at[long] += (-0.12 if across == 1 else 0.12) * size[long]
    at.z = low.z + 0.62 * size.z
    hits = [hit for o in others for hit in [BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]).ray_cast(at + Vector([side * size[across] if i == across else 0 for i in range(3)]), Vector([-side if i == across else 0 for i in range(3)]))[0]] if hit]
    if not hits:
        raise Wrong("nothing thin is there that could break")
    at[across] = max(hits, key=lambda p: p[across] * side)[across]
    edge, gone = [chance.uniform(0.7, 1.25) for _ in range(14)], 0
    for o in others:
        def change(bm):
            nonlocal gone
            near = [f for f in bm.faces if (bmesh.geometry.intersect_face_point(f, at) or min((v.co - at).length for v in f.verts) < 3 * r or f.calc_area() > r * r)]
            for _ in range(5):
                long_ = [e for e in {e for f in near if f.is_valid for e in f.edges} if e.calc_length() > 0.28 * r]
                if not long_:
                    break
                made_ = bmesh.ops.subdivide_edges(bm, edges=long_, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
                near = [f for f in bm.faces if (f.calc_center_median() - at).length < 1.8 * r]
            lost = []
            for f in bm.faces:
                away = f.calc_center_median() - at
                turn = math.atan2(away.z, away[long]) / (2 * math.pi) % 1
                if abs(away[across]) < 0.3 * size[across] and math.hypot(away[long] / 1.5, away.z) < r * edge[int(turn * 14)]:
                    lost.append(f)
            gone += len(lost)
            bmesh.ops.delete(bm, geom=lost, context="FACES")
            if lost:  # one looks inside, and the walls have a back
                bm.normal_update()
                copy = bmesh.ops.duplicate(bm, geom=[*bm.verts, *bm.edges, *bm.faces])["geom"]
                for v in (one for one in copy if isinstance(one, bmesh.types.BMVert)):
                    v.co -= 0.012 * v.normal
                bmesh.ops.reverse_faces(bm, faces=[f for f in copy if isinstance(f, bmesh.types.BMFace)])
        edited(o, change, False)
    if not gone:
        raise Wrong("nothing thin is there that could break")
    return "A hole is broken into its side."


def plated(step):
    """Plates that follow the walls of a thing on both sides, with rivets"""
    o, mesh, bm = one_piece(step["piece"]), bpy.data.meshes.new(step["name"]), bmesh.new()
    low, high = box_of([o])
    tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons])
    for side in (-1, 1):
        far = lambda y, z, side=side: Vector((high.x + 1 if side > 0 else low.x - 1, y, z))
        seen = [f for f in o.data.polygons if f.normal.x * side > 0.6 and f.area > 0.002 and (hit := tree.ray_cast(far(f.center.y, f.center.z), Vector((-side, 0, 0))))[0] and (hit[0] - f.center).length < 0.02]
        if sum(f.area for f in seen) < 0.15 * (high.y - low.y) * (high.z - low.z):
            continue
        spots = [o.data.vertices[n].co for f in seen for n in f.vertices]
        a, b = extent(spots)
        middle, own = (a + b) / 2, bmesh.new()
        at = {n: own.verts.new((o.data.vertices[n].co.x + side * 0.006, *(middle[i] + 0.93 * (o.data.vertices[n].co[i] - middle[i]) for i in (1, 2)))) for n in {n for f in seen for n in f.vertices}}
        for f in seen:
            own.faces.new([at[n] for n in f.vertices])
        bmesh.ops.remove_doubles(own, verts=own.verts, dist=1e-3)
        own.normal_update()
        grown = bmesh.ops.extrude_face_region(own, geom=[*own.faces])
        bmesh.ops.translate(own, verts=[v for v in grown["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(side * 0.014, 0, 0))
        bmesh.ops.recalc_face_normals(own, faces=own.faces)
        plate = BVHTree.FromBMesh(own)
        for n in range(6):
            for share in (0.12, 0.88):
                hit = plate.ray_cast(far(a.y + (b.y - a.y) * (0.08 + 0.84 * n / 5), a.z + (b.z - a.z) * share), Vector((-side, 0, 0)))[0]
                if hit:
                    r, ring = 0.022, []
                    for y, z in ((-r, -r), (r, -r), (r, r), (-r, r)):
                        ring.append(own.verts.new((hit.x - side * 0.004, hit.y + y, hit.z + z)))
                    tip = own.verts.new((hit.x + side * 0.018, hit.y, hit.z))
                    for p, q in zip(ring, ring[1:] + ring[:1]):
                        own.faces.new((p, q, tip) if side > 0 else (q, p, tip))
        part = bpy.data.meshes.new("part")
        own.to_mesh(part)
        own.free()
        bm.from_mesh(part)
    if not bm.faces:
        bm.free()
        raise Wrong(f"{o.name} has no walls at its sides on which plates could lie")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(step["look"]))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(step["name"], mesh))


def bands(step):
    """Two bands of metal around a thing, as wide as it is at that height"""
    others = piece(step.get("piece"))
    (low, high), bm, mesh = box_of(others), bmesh.new(), bpy.data.meshes.new(step["name"])
    tall = high.z - low.z
    wide = min(0.12, max(0.03, 0.05 * tall))
    for share in (0.2, 0.8):
        spots, z = [], low.z + share * tall
        for o in others:
            for a, b in ((o.data.vertices[i].co for i in e.vertices) for e in o.data.edges):
                for at in (z - wide / 2, z + wide / 2):
                    if min(a.z, b.z) <= at <= max(a.z, b.z) and abs(a.z - b.z) > 1e-5:
                        spots.append(a.lerp(b, (at - a.z) / (b.z - a.z)))
        if len(spots) < 3:
            continue
        middle, radius = outline_of(spots)
        rings = [[bm.verts.new((middle.x + r * math.cos(t), middle.y + r * math.sin(t), at)) for t in (2 * math.pi * n / 24 for n in range(24)) for r in [radius(t) + out]]
                 for at, out in ((z - wide / 2, -0.01), (z - wide / 2, 0.014), (z + wide / 2, 0.014), (z + wide / 2, -0.01))]
        for one, two in zip(rings, rings[1:] + rings[:1]):
            for n in range(24):
                bm.faces.new((one[n], one[(n + 1) % 24], two[(n + 1) % 24], two[n]))
    if not bm.faces:
        bm.free()
        raise Wrong("there is nothing around which a band could go")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(step["look"]))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(step["name"], mesh))


def slope_of(others, side):
    """How far a wall leans away from who stands before it, in degrees"""
    way = Vector(SIDES[side])
    total = sum((f.normal * f.area for o in others for f in o.data.polygons if f.normal.dot(way) > 0.4), Vector())
    return math.degrees(math.atan2(total.z, total.dot(way))) if total.length else 0.0


def leant(mesh, side, others):
    """What stands before a wall goes to it until the first corner of it touches"""
    way, (a, b) = Vector(SIDES[side]), box_of(others)
    trees = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [f.vertices for f in o.data.polygons]) for o in others]
    mesh.transform(Matrix.Translation(way * (b - a).length))
    gaps = [hit[3] for v in mesh.vertices for tree in trees if (hit := tree.ray_cast(v.co, -way))[0]]
    mesh.transform(Matrix.Translation(-way * (min(gaps) + A_LITTLE if gaps else (b - a).length)))


def against(o, others, side):
    """An arch at a wall leans as that does and touches it, and one that somebody goes through stands at its foot"""
    (low, high), slope = box_of([o]), slope_of(others, side)
    if 1 < abs(slope) < 50:
        turned(o, {"front": (-slope, 0, 0), "back": (slope, 0, 0), "left": (0, slope, 0), "right": (0, -slope, 0)}[side], (low + high) / 2)
    if high.z - low.z > WALKS:
        o.data.transform(Matrix.Translation(Vector((0, 0, box_of(others)[0].z - box_of([o])[0].z))))
    leant(o.data, side, others)


def rest(some, heavy, most=40):
    """How it comes to lie when nobody holds it: on three points of its own with the weight between them, the pose that is nearest to this one. heavy: where the load slides to, for there a wheel is
    missing -> (degrees, the matrix), or None if it would have to turn more than that"""
    bm, middle, much = bmesh.new(), Vector(), 0.0
    for o in some:
        for f in o.data.polygons:
            middle, much = middle + f.center * f.area, much + f.area
        for v in o.data.vertices:
            bm.verts.new(v.co)
    middle /= max(much, 1e-9)
    middle.xy += 0.35 * (heavy - middle).xy
    bmesh.ops.convex_hull(bm, input=[*bm.verts])
    inside, best = sum((v.co for v in bm.verts), Vector()) / max(len(bm.verts), 1), None
    for f in bm.faces:
        corners = [v.co for v in f.verts]
        way = (corners[1] - corners[0]).cross(corners[2] - corners[0])
        if way.length < 1e-9:
            continue
        way.normalize()
        if way.dot(corners[0] - inside) < 0:
            way, corners = -way, corners[::-1]
        spot, turn = middle + way * way.dot(corners[0] - middle), math.degrees(math.acos(max(-1.0, min(1.0, -way.z))))
        if turn < min(most, best[0] if best else 360) and all((b - a).cross(spot - a).dot(way) > -1e-5 for a, b in zip(corners, corners[1:] + corners[:1])):
            best = turn, way.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
    bm.free()
    return best


def lose(step):
    """A wheel is gone, and the rest leans to that side until it lies on the ground"""
    side, whole = -1 if step.get("side") == "left" else 1, box_of(piece("all"))
    wheels = []
    for o in piece("all"):
        for faces in islands(o):
            low, high = extent(o.data.vertices[n].co for f in faces for n in f.vertices)
            size = high - low
            if size.x < 0.4 * size.z and 0.7 < size.y / max(size.z, 1e-3) < 1.4 and size.z > 0.2 * (whole[1].z - whole[0].z) and low.z < whole[0].z + 0.15 * size.z:
                wheels.append((((low + high) / 2).x * side, low, high))
    if not wheels:
        raise Wrong("it has no wheel of its own that could go")
    _, low, high = max(wheels, key=lambda w: (round(w[0], 1), (w[2] - w[1]).z))
    a, b = (at + sign * (high.z - low.z) * Vector((0.12, 0.12, 0.12)) for at, sign in ((low, -1), (high, 1)))  # with the iron around it, that lies a little farther out
    for o in piece("all"):
        gone = {f.index for f in o.data.polygons if all(a[i] <= o.data.vertices[n].co[i] <= b[i] for n in f.vertices for i in range(3))}
        if len(gone) == len(o.data.polygons):
            bpy.data.objects.remove(o)
        elif gone:
            edited(o, lambda bm, gone=gone: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in gone], context="FACES"), False)
    if lean := rest(piece("all"), (low + high) / 2):
        for o in piece("all"):
            o.data.transform(lean[1])
        lean = lean[0]
    else:
        lean = min(13.0, math.degrees(math.atan2(0.5 * (high.z - low.z), whole[1].x - whole[0].x)))
        for o in piece("all"):
            turned(o, (0, side * lean, 0), Vector())
    low, _ = box_of(piece("all"))
    for o in piece("all"):
        o.data.transform(Matrix.Translation((0, 0, whole[0].z - low.z)))
    return f"One wheel is gone, and it leans {lean:.0f} degrees to that side."


def count(step):
    """Another number of what stands in a circle on it: eight candles instead of six"""
    o, groups = one_piece(step["piece"]), []
    for faces in islands(o):
        spots = [o.data.vertices[n].co for n in {n for f in faces for n in f.vertices}]
        middle = sum(extent(spots), Vector()) / 2
        if near := next((g for g in groups if (g[0] - middle).xy.length < 0.08), None):
            near[1].extend(faces)
        else:
            groups.append((middle, [*faces]))
    if len(groups) < 2:
        raise Wrong(f"{o.name} is only one, so it can't be counted")
    if len(groups) == step["many"]:
        return f"It has {len(groups)} already."
    middle = sum((g[0] for g in groups), Vector()) / len(groups)
    if max((g[0] - middle).xy.length for g in groups) > 1.6 * min((g[0] - middle).xy.length for g in groups):
        raise Wrong(f"its {o.name} don't stand in a circle, so their number stays {len(groups)}")
    kept = {f.index for f in groups[0][1]}
    edited(o, lambda bm: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in kept], context="FACES"), False)
    first, bm = o.data.copy(), bmesh.new()
    for n in range(step["many"]):
        copy = first.copy()
        copy.transform(Matrix.Translation(Vector((middle.x, middle.y, 0))) @ Matrix.Rotation(2 * math.pi * n / step["many"], 4, "Z") @ Matrix.Translation(Vector((-middle.x, -middle.y, 0))))
        bm.from_mesh(copy)
    bm.to_mesh(o.data)
    bm.free()
    return f"There are {step['many']} now instead of {len(groups)}."


VERBS = {"fittings": fittings, "bare": bare, "break": breaks, "plated": plated, "bands": bands, "lose": lose, "count": count, "add": add, "cut": cut, "hollow": hollow, "trim": trim, "bend": bend, "twist": twist, "taper": taper, "swell": swell, "round": soften, "smooth": smooth, "rough": rough, "crack": crack, "circle": circle, "repeat": repeat,
         "mirror": mirror, "move": move, "turn": turn, "size": size, "paint": paint, "remove": remove, "rename": rename, "simpler": simpler, "split": split}


# ---- what came out ------------------------------------------------------------------------------------------------------------------
def cleaned(o):
    def change(bm):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
        flat = [f for f in bm.faces if len(f.verts) > 4]
        bmesh.ops.triangulate(bm, faces=flat)
    edited(o, change, False)


def islands(o):
    """[[numbers of its corners]] of what hangs together"""
    above = list(range(len(o.data.vertices)))

    def top(n):
        while above[n] != n:
            above[n] = above[above[n]]
            n = above[n]
        return n
    for e in o.data.edges:
        a, b = map(top, e.vertices)
        above[a] = b
    out = {}
    for f in o.data.polygons:
        out.setdefault(top(f.vertices[0]), []).append(f)
    return list(out.values())


def loose(whole=()):
    """[name of the piece] of what touches nothing that leads to the ground. whole: pieces of which one part that is held holds the others, as the teeth of a skull"""
    some = []
    for o in piece("all"):
        spots = [v.co for v in o.data.vertices]
        for faces in islands(o)[:80]:
            used = sorted({n for f in faces for n in f.vertices})
            number = {n: k for k, n in enumerate(used)}
            own = [spots[n] for n in used]
            some.append((o.name, own, BVHTree.FromPolygons(own, [[number[n] for n in f.vertices] for f in faces]), *extent(own)))
    if not some or len(some) > 160:
        return []
    ground = min(low.z for *_, low, _ in some)
    held, todo = set(), [n for n, one in enumerate(some) if one[3].z < ground + 0.02]
    gap = 0.012

    def meets(a, b):
        if any(a[3][i] > b[4][i] + gap or b[3][i] > a[4][i] + gap for i in range(3)):
            return False
        if a[2].overlap(b[2]):
            return True
        inside = lambda p, t: (hit := t.find_nearest(p))[0] is not None and (hit[3] <= gap or (p - hit[0]).dot(hit[1]) < 0)
        return any(inside(p, b[2]) for p in a[1][::max(1, len(a[1]) // 60)]) or any(inside(p, a[2]) for p in b[1][::max(1, len(b[1]) // 60)])
    while todo:
        n = todo.pop()
        if n in held:
            continue
        held.add(n)
        todo += [m for m in range(len(some)) if m not in held and meets(some[n], some[m])]
    own = {n for n, one in enumerate(some) if bpy.data.objects[one[0]].get("game")}  # what hangs in the original hangs there as its makers wanted it, and holds what is put on it
    new, todo = {*own}, [*own]
    while todo:
        n = todo.pop()
        todo += (more := [m for m in range(len(some)) if m not in new and m not in held and meets(some[n], some[m])])
        new |= {*more}
    held |= new - own
    good = {some[n][0] for n in held} & {*whole}
    return sorted({one[0] for n, one in enumerate(some) if n not in held} - good)


def shaded(o, angle=38):
    for f in o.data.polygons:
        f.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(angle))


def told(o):
    low, high = box_of([o])
    count = {}
    for f in o.data.polygons:
        for e in f.edge_keys:
            count[e] = count.get(e, 0) + 1
    return {"name": o.name, "low": [*low], "high": [*high], "faces": sum(len(f.vertices) - 2 for f in o.data.polygons), "open": sum(n == 1 for n in count.values())}


def begun():
    """What was brought in from a file: its pieces with their corners where they are"""
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            o.data.flip_normals()
        o.parent = None
        o.matrix_world = Matrix()
        edited(o, lambda bm: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5), False)
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
        elif o.name.startswith("_thing"):
            name = o.name
            o.data.use_fake_user = True
            mesh = o.data
            bpy.data.objects.remove(o)
            mesh.name = name
        else:
            o["game"] = True


def emptied():
    for some in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for one in list(some):
            some.remove(one)


def lifted():
    """What got feet stands on them, and not in the ground"""
    low, _ = box_of(piece("all"))
    if low.z < 0:
        for o in piece("all"):
            o.data.transform(Matrix.Translation((0, 0, -low.z)))


SEEN = {"bend", "twist", "taper", "swell", "round", "circle", "crack", "rough", "trim", "cut", "hollow", "turn"}  # words for a shape: afterwards it is measured whether something happened


def sampled(some=None):
    """What everything looks like now, or these pieces: a tree of its surface, and how large it is"""
    spots, faces = [], []
    for o in some or piece("all"):
        first = len(spots)
        spots += [v.co.copy() for v in o.data.vertices]
        faces += [[first + n for n in f.vertices] for f in o.data.polygons]
    return (BVHTree.FromPolygons(spots, faces), spots, max(b - a for a, b in zip(*extent(spots)))) if faces else None


def changed(before):
    """How far the surface moved at the most, as a share of the whole thing"""
    now = sampled()
    if not now:
        return 1.0
    far = lambda tree, spots: max((hit[3] for p in spots[::max(1, len(spots) // 1500)] if (hit := tree.find_nearest(p))[0] is not None), default=0.0)
    return max(far(before[0], now[1]), far(now[0], before[1])) / before[2]


def work(steps):
    """Does all steps -> {"pieces": [...], "loose": [...]} or {"wrong": what, "step": its number}"""
    told_, did = [], []
    for n, step in enumerate(steps):
        try:
            before = sampled() if step["do"] in SEEN else None
            told_ += filter(None, [VERBS[step["do"]](step)])
            if before:
                did.append([step["do"], round(changed(before), 4)])
            if step["do"] == "add" and "under" in (step.get("rel"), step.get("where")):
                lifted()
        except Wrong as err:
            return {"wrong": str(err), "step": n}
        except Exception as err:
            return {"wrong": f"Blender could not do it: {err}", "step": n}
    some = piece("all")
    if not some:
        return {"pieces": [], "loose": []}
    for o in some:
        cleaned(o)
        shaded(o)
    stuck = {}
    for name in {s["name"] for s in steps if s["do"] == "add" and s.get("rel") not in ("inside", "ledges")}:
        if (o := bpy.data.objects.get(name)) and len(o.data.polygons) < 4000 and (rest := [p for p in some if p is not o and min((lambda a, b: b - a)(*box_of([p]))) > 0.06]):  # nothing is inside of a flag
            stuck[name] = round(within(o, rest), 2)
    return {"pieces": [told(o) for o in some], "loose": loose({s["name"] for s in steps if s.get("shape") == "thing"}), "told": told_, "did": did, "stuck": stuck}
