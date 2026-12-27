"""What own armor is made of: kinds of armor, coverings, forms of each piece, shoulders, ornaments, signs. A new one is one more entry in one of the tables; armory.py understands
the words and puts a suit together. Uses the engine files relief (painting) and shells (surfaces around any body); every size here is a part of the body's own piece, or meters on a human."""
import functools
import math
import random
from typing import Any, Callable, NamedTuple

from PIL import Image, ImageDraw, ImageFilter

import shells
from relief import Relief

TAU = 2 * math.pi


# ---- coverings: a texture (0 is low) and what it is made of -------------------------------------------------------------
@functools.lru_cache
def rings():
    """Chain: rows of rings, each through the next"""
    page = Image.new("L", (96, 64), 0)
    pen = ImageDraw.Draw(page)
    for y, turn in ((-32, 1), (0, 0), (32, 1), (64, 0)):
        for x in range(-48, 145, 48):
            left = x + (24 if turn else 0)
            for k, light in ((0, 90), (2, 170), (4, 255), (6, 170)):
                pen.arc((left - 4 + k, y - 8 + k, left + 44 - k, y + 40 - k), 0 if turn else 180, 360 + (0 if turn else 180), fill=light, width=3)
    return page.filter(ImageFilter.GaussianBlur(1))


@functools.lru_cache
def shingles(point=0.0, vein=0, long=1.0):
    """Scales, leaves or feathers, each row over the next. point: 0 is round, 1 is a pointed leaf; vein: lines on it"""
    w, h = 64, round(64 * long)
    page = Image.new("L", (w, 2 * h), 0)

    def one(cx, top):
        leaf, size = Image.new("L", (w, 2 * h), 0), h * 1.45
        pen = ImageDraw.Draw(leaf)
        for k in range(26):
            t = k / 25
            half = w * 0.5 * math.sqrt(max(0, 1 - max(0, (t - 0.45) / 0.55) ** (2 - 0.85 * point))) if t > 0.45 else w * 0.5
            y = top + t * size
            for x in range(round(cx - half), round(cx + half) + 1):
                off = abs(x - cx) / max(1, half)
                light = 70 + 165 * t ** 0.8 - 70 * off ** 2.2
                if vein:
                    light += 40 * max(0, 1 - abs(x - cx) / 3) - 30 * (((t * 9 + off * 1.6) % 1) < 0.2) * (off < 0.9)
                pen.rectangle((x, y, x + 1, y + size / 25 + 1), fill=round(max(1, min(255, light))))
        return leaf
    for n in (-2, 3, 2, 1, 0, -1)[1:]:  # what is higher lies over what is lower
        for cx in ((w / 2, -w / 2, w * 1.5) if n % 2 else (0, w)):
            leaf = one(cx, n * h - h * 0.45)
            dark = leaf.point(lambda v: 255 if v else 0).filter(ImageFilter.GaussianBlur(4))
            page = Image.composite(page.point(lambda v: v * 6 // 10), page, dark)
            page.paste(leaf, mask=leaf.point(lambda v: 255 if v else 0))
    return page


@functools.lru_cache
def quilt():
    page = Image.new("L", (64, 64))
    for y in range(64):
        for x in range(64):
            a, b = ((x + y) % 64) / 64, ((x - y) % 64) / 64
            page.putpixel((x, y), round(255 * (math.sin(math.pi * a) * math.sin(math.pi * b)) ** 0.45))
    return page


@functools.lru_cache
def weave():
    page = Image.new("L", (32, 32))
    for y in range(32):
        for x in range(32):
            over = (x // 8 + y // 8) % 2
            page.putpixel((x, y), round(110 + 130 * math.sin(math.pi * ((y if over else x) % 8 + 0.5) / 8)))
    return page


@functools.lru_cache
def hair():
    chance, page = random.Random(5), Image.new("L", (256, 256), 40)
    pen = ImageDraw.Draw(page)
    for n in range(1500):
        x, y, long, light = chance.randrange(256), chance.randrange(-40, 256), chance.randrange(26, 60), 60 + n * 190 // 1500
        lean = chance.uniform(-9, 9)
        thick = chance.choice((1, 2, 2, 3))
        for side in (-256, 0, 256):
            for up in (-256, 0):
                pen.line([(x + side, y + up), (x + side + lean * 0.4, y + up + long * 0.6), (x + side + lean, y + up + long)], fill=light, width=thick)
    return page


def wrinkled(r, mask, much=1.0):
    r.clouds(9, 22 * much, 1, mask=mask).clouds(34, 11 * much, 2, mask=mask)
    r.bumps(noised(r, 60, 3), 13, mask)
    r.shade(sheen(r, mask), 30)
    r.shade(rim(r, mask, 0.022), -36)


def noised(r, cells, seed, stretch=1.0):
    from relief import noise
    return noise(r.size, r.seed * 17 + seed, cells, stretch)


def polished(r, mask):
    """Metal is dark and light side by side: a bright streak where it turns to the light, dark towards every edge"""
    r.clouds(6, 20, 1, 1.6, mask).clouds(60, 6, 2, mask=mask).clouds(17, 11, 3, 2.5, mask)
    r.shade(sheen(r, mask), 95)
    r.shade(rim(r, mask, 0.02), -52)


def rim(r, mask, wide):
    """What of a mask is near its edges"""
    from PIL import ImageChops
    return ImageChops.multiply(ImageChops.invert(shells.soft_light(mask, wide * r.per[0])).point([min(255, v * 2) for v in range(256)]), mask)


@functools.lru_cache
def streaks():
    glow = Image.new("L", (128, 32))
    for y in range(32):
        for x in range(128):
            u, up = x / 127, 1 - y / 31
            glow.putpixel((x, y), round(255 * min(1, (sum(much * hill(u, at, wide) for at, wide, much in ((0.44, 0.035, 0.85), (0.6, 0.05, 0.45), (0.25, 0.06, 0.5), (0.75, 0.06, 0.4), (0.06, 0.04, 0.5), (0.93, 0.035, 0.6)))) * (0.45 + 0.55 * up)
                                                      + 0.16 * up)))
    return glow


def sheen(r, mask):
    """The light on a round and polished thing: more in the upper half"""
    return Image.composite(streaks().resize(r.size, Image.Resampling.BICUBIC), Image.new("L", r.size), mask)


def folded(r, mask, much=1.0):
    r.bumps(noised(r, 9, 4, 5.0), round(75 * much), mask, 0.10).bumps(noised(r, 20, 5, 3.5), round(26 * much), mask)
    r.bumps(r.tiled(weave(), 0.012), 7, mask)
    r.shade(rim(r, mask, 0.03), -30)


class Cover(NamedTuple):
    words: str
    dye: str  # of a .plt
    tone: int
    gloss: float
    paint: Callable
    rough: str = ""  # the dye of its trim, if not the usual one


COVERS = {
    "plate": Cover(r"plates?|solid|steel|metal|iron|smooth", "metal1", 88, 1.0, polished),
    "chain": Cover(r"chain\w*|ringmail|mail|links?", "metal1", 88, 0.75, lambda r, m: (r.bumps(r.tiled(rings(), 0.026), 105, m, 0.24), r.clouds(6, 14, 3, mask=m), r.shade(sheen(r, m), 45), r.shade(rim(r, m, 0.02), -40))),
    "scales": Cover(r"scale[sd]?|scalemail|fish\w*|dragon ?scales?|reptil\w*", "metal1", 108, 0.75, lambda r, m: (r.bumps(r.tiled(shingles(0.25), 0.05), 95, m, 0.3), r.clouds(7, 14, 3, mask=m), r.shade(sheen(r, m), 60), r.shade(rim(r, m, 0.02), -40))),
    "leather": Cover(r"leather\w*|hide|skin", "leather1", 112, 0.12, wrinkled),
    "studded": Cover(r"stud\w*|brigandine", "leather1", 108, 0.12, lambda r, m: (wrinkled(r, m), studs(r, m))),
    "quilt": Cover(r"quilt\w*|padded|gambeson|stitched", "cloth1", 122, 0.0, lambda r, m: (r.bumps(r.tiled(quilt(), 0.055), 85, m, 0.2), r.bumps(r.tiled(weave(), 0.01), 8, m), r.clouds(8, 12, 2, mask=m))),
    "cloth": Cover(r"cloth|linen|silk|wool\w*|robe\w*|velvet|cotton", "cloth1", 118, 0.0, folded),
    "fur": Cover(r"furs?|furry|pelts?|hides?|bearskin", "leather2", 122, 0.0, lambda r, m: (r.bumps(r.tiled(hair(), 0.16), 105, m, 0.22), r.clouds(9, 18, 2, mask=m))),
    "leaves": Cover(r"lea(?:f|ves|fy)|foliage|bark", "leather1", 128, 0.1, lambda r, m: (r.bumps(r.tiled(shingles(1.0, 1, 1.2), 0.075), 95, m, 0.32), r.clouds(9, 14, 2, mask=m))),
    "feathers": Cover(r"feather\w*|plume\w*", "cloth2", 128, 0.05, lambda r, m: (r.bumps(r.tiled(shingles(0.55, 1, 1.9), 0.05), 90, m, 0.3), r.clouds(9, 12, 2, mask=m))),
    "boots": Cover(r"(?!)", "leather2", 112, 0.12, wrinkled),  # of the second leather, so that it shows beside belt and straps
    "other cloth": Cover(r"(?!)", "cloth2", 116, 0.0, folded),  # trousers under a robe or a coat
    "other plate": Cover(r"(?!)", "metal2", 96, 1.0, polished),  # "with gold shoulders"
}


def studs(r, mask, step=0.045, size=0.0062, dye="metal2"):
    around, up = max(2, round(r.real[0] / step)), max(1, round(r.real[1] / step))
    spots = [((n + 0.5 * (k % 2)) / around, (k + 0.5) / up) for k in range(up) for n in range(around)]
    from PIL import ImageChops
    dots = ImageChops.multiply(r.rounds(spots, size), mask)
    r.put(dots, dye, 85, 0.0045, 150, 1.0, 0.8, 0.006)


# ---- signs: drawn in a square from -1 to 1, "up" is raised, "dent" lies lower, "cut" is a dark hole ---------------------------------
def oval(x, y, rx, ry=None, start=0, end=360):
    ry = ry or rx
    return [(x + rx * math.cos(math.radians(a)), y + ry * math.sin(math.radians(a))) for a in (start + (end - start) * n / 24 for n in range(25))]


def both(*shapes):
    """The same on the other side, too"""
    return [*shapes, *([(-x, y) for x, y in s] for s in shapes)]


def star(points, outer=1.0, inner=0.4, turn=90, middle=(0, 0)):
    return [(middle[0] + r * math.cos(a), middle[1] + r * math.sin(a)) for n in range(points * 2) for r, a in [(inner if n % 2 else outer, math.radians(turn + n * 180 / points))]]


def ribbon(points, wide):
    """A line that gets thinner to its end, as a shape"""
    left, right = [], []
    for n, (x, y) in enumerate(points):
        (ax, ay), (bx, by) = points[max(0, n - 1)], points[min(len(points) - 1, n + 1)]
        long, w = math.hypot(bx - ax, by - ay) or 1, wide * (1 - 0.85 * n / (len(points) - 1)) / 2
        left.append((x - (by - ay) / long * w, y + (bx - ax) / long * w))
        right.append((x + (by - ay) / long * w, y - (bx - ax) / long * w))
    return left + right[::-1]


MANE = [star(15, 1.0, 0.72, 90, (0, 0.02)), star(13, 0.84, 0.6, 104, (0, 0.02))]
WING = [[(0.1, 0.2), (0.35, 0.55), (0.75, 0.85), (1.0, 0.8), (0.86, 0.6), (0.96, 0.42), (0.76, 0.32), (0.82, 0.1), (0.6, 0.08), (0.6, -0.14), (0.4, -0.08), (0.34, -0.28), (0.1, -0.2)]]


def bent(start, end, much=0.12, steps=8):
    """The middle line of a feather, bent upwards"""
    (a, b), (c, d) = start, end
    m = (a + c) / 2 - (d - b) * much, (b + d) / 2 + (c - a) * much
    return [((1 - t) ** 2 * a + 2 * t * (1 - t) * m[0] + t * t * c, (1 - t) ** 2 * b + 2 * t * (1 - t) * m[1] + t * t * d) for t in (k / steps for k in range(steps + 1))]


def feather(line, wide):
    """The shape of a feather around its middle line"""
    left, right, last = [], [], len(line) - 1
    for k, (x, y) in enumerate(line):
        (a, b), (c, d) = line[max(0, k - 1)], line[min(last, k + 1)]
        long, t = math.dist((a, b), (c, d)), k / last
        w = wide * (0.6 + 0.5 * t) * (1 if t < 0.85 else 0.62 if t < 0.99 else 0.0) / long
        left.append((x - (d - b) * w, y + (c - a) * w))
        right.append((x + (d - b) * w, y - (c - a) * w))
    return left + right[::-1]


FEATHERS = [bent(*one) for one in (((-0.7, 0.2), (0.06, 1.0)), ((-0.7, 0.06), (0.46, 0.86)), ((-0.69, -0.1), (0.76, 0.6)), ((-0.67, -0.26), (0.93, 0.28)), ((-0.65, -0.42), (0.96, -0.06)), ((-0.62, -0.58), (0.84, -0.38)),
                                   ((-0.6, -0.74), (0.58, -0.68)))]  # of a wing seen from its side, in a square from -1 to 1: it grows out below and in front


def wing_shape():
    """The outline of that wing: its arm in front, and behind it a step for each feather"""
    out = [(-0.72, -0.96), (-0.92, -0.6), (-0.96, -0.1), (-0.86, 0.3), (-0.6, 0.66), (-0.28, 0.9)]
    for k, line in enumerate(FEATHERS):
        (a, b), (c, d) = line[-2:]
        long = math.dist((a, b), (c, d))
        x, y = (c - a) / long, (d - b) / long
        out += [(c - x * 0.08 - y * 0.085, d - y * 0.08 + x * 0.085)] * (k > 0) + [(c, d), (c - x * 0.09 + y * 0.085, d - y * 0.09 - x * 0.085)]
        if k + 1 < len(FEATHERS):
            e, f = FEATHERS[k + 1][-1]
            out.append(((c + e) / 2 - x * 0.3, (d + f) / 2 - y * 0.3))
    return [*out, (0.1, -0.78), (-0.5, -0.98)]


def paired(shape, middle=0.06):
    """Such a shape and its mirror image, side by side in the same square"""
    return both([(middle + (x + 1) / 2 * (1 - middle), y * 0.8) for x, y in shape])


def smaller(shapes, much):
    return [[(x * much, y * much) for x, y in shape] for shape in shapes]


SKULL = [oval(0, 0.28, 0.72, 0.66), [(-0.5, 0.0), (-0.42, -0.5), (0.42, -0.5), (0.5, 0.0)]]
HOLLOWS = [*both([(0.1, 0.12), (0.2, 0.32), (0.44, 0.34), (0.56, 0.16), (0.46, -0.04), (0.2, -0.02)]), [(0, 0.02), (-0.11, -0.2), (0.11, -0.2)]]
TEETH = [[(x - 0.075, -0.4), (x + 0.075, -0.4), (x + 0.06, -0.72 + abs(x) * 0.25), (x - 0.06, -0.72 + abs(x) * 0.25)] for x in (-0.36, -0.18, 0, 0.18, 0.36)]
SIGNS = {  # name: (words, [("up" or "cut", height, shapes)])
    "winged skull": (r"winged skulls?|skulls? with wings", [("up", 45, [*paired(wing_shape(), 0.3), *smaller(SKULL, 0.7)]), ("cut", 45, [one for line in FEATHERS for one in paired(ribbon(line[2:], 0.09), 0.3)]), ("up", 60, smaller(SKULL, 0.7)),
                                                            ("cut", 120, smaller(HOLLOWS, 0.7)), ("up", 60, smaller(TEETH, 0.7))]),
    "wings": (r"(?:pair of |two |spread |angel'?s? |eagle'?s? )?wings", [("up", 60, paired(wing_shape())), ("cut", 45, [one for line in FEATHERS for one in paired(ribbon(line[2:], 0.09))])]),
    "skull": (r"skulls?|death'?s? heads?|bones", [("up", 70, SKULL), ("up", 25, [oval(0, 0.5, 0.42, 0.3), *both(oval(0.52, -0.02, 0.16, 0.1))]), ("cut", 120, HOLLOWS), ("up", 60, TEETH)]),
    "lion": (r"lions?(?: heads?)?", [("up", 40, [MANE[0]]), ("up", 35, [MANE[1]]), ("up", 45, [[(-0.42, 0.46), (0.42, 0.46), (0.5, 0.05), (0.3, -0.5), (0, -0.66), (-0.3, -0.5), (-0.5, 0.05)], *both(oval(0.46, 0.5, 0.16))]),
                                     ("up", 50, [[(-0.13, 0.4), (0.13, 0.4), (0.24, -0.16), (0.3, -0.34), (0, -0.46), (-0.3, -0.34), (-0.24, -0.16)]]),
                                     ("cut", 100, [*both([(0.18, 0.16), (0.42, 0.26), (0.38, 0.1), (0.22, 0.06)]), [(-0.15, -0.12), (0.15, -0.12), (0, -0.27)], [(-0.24, -0.42), (0.24, -0.42), (0.14, -0.54), (-0.14, -0.54)]]),
                                     ("up", 80, both([(0.12, -0.4), (0.2, -0.4), (0.16, -0.53)]))]),
    "wolf": (r"wol(?:f|ves)(?: heads?)?|hounds?|fox(?:es)?", [("up", 60, [[(-0.62, 0.95), (-0.28, 0.5), (0.28, 0.5), (0.62, 0.95), (0.68, 0.25), (0.9, -0.1), (0.52, -0.2), (0.56, -0.44), (0.28, -0.42), (0.14, -0.88), (-0.14, -0.88), (-0.28, -0.42), (-0.56, -0.44), (-0.52, -0.2), (-0.9, -0.1), (-0.68, 0.25)]]),
                                                              ("up", 50, [[(-0.16, 0.42), (0.16, 0.42), (0.17, -0.3), (0.11, -0.82), (-0.11, -0.82), (-0.17, -0.3)]]), ("cut", 110, [*both([(0.2, 0.06), (0.5, 0.24), (0.42, 0.04)]), [(-0.1, -0.68), (0.1, -0.68), (0, -0.84)], *both([(0.4, 0.5), (0.58, 0.78), (0.58, 0.38)])])]),
    "dragon": (r"dragons?(?: heads?)?|drakes?|wyrms?", [("up", 60, [*both([(0.3, 0.4), (0.62, 0.62), (0.9, 1.0), (0.8, 0.5), (0.55, 0.2)], [(0.42, 0.1), (0.86, 0.12), (0.52, -0.14)], [(0.34, -0.1), (0.7, -0.26), (0.32, -0.36)]), [(-0.42, 0.42), (0, 0.6), (0.42, 0.42), (0.44, 0.0), (0.22, -0.5), (0.2, -0.86), (-0.2, -0.86), (-0.22, -0.5), (-0.44, 0.0)]]),
                                                       ("up", 45, [[(-0.1, 0.56), (0.1, 0.56), (0.12, -0.6), (-0.12, -0.6)], *both([(0.12, 0.3), (0.46, 0.38), (0.42, 0.24), (0.14, 0.14)])]), ("cut", 115, [*both([(0.14, 0.1), (0.42, 0.2), (0.3, 0.02)], oval(0.1, -0.7, 0.045, 0.07))])]),
    "eagle": (r"eagles?|hawks?|falcons?|birds?|ravens?|phoenix|griffons?|gryphons?", [("up", 60, [*both(*WING), oval(0, 0.08, 0.2, 0.42), oval(0.02, 0.6, 0.15), [(0.1, 0.66), (0.34, 0.54), (0.1, 0.52)], [(-0.12, -0.3), (0.12, -0.3), (0.32, -0.85), (0, -0.7), (-0.32, -0.85)]]),
                                                                          ("cut", 45, [*both(*[ribbon([(0.24 + 0.1 * n, 0.3 + 0.08 * n), (0.36 + 0.12 * n, -0.1 + 0.12 * n)], 0.05) for n in range(5)]), oval(0.05, 0.63, 0.035)])]),
    "sun": (r"suns?|sunbursts?|dawn|lathander", [("up", 50, [star(12, 1.0, 0.5), star(12, 0.78, 0.46, 105)]), ("up", 45, [oval(0, 0, 0.42)]), ("dent", 40, [oval(0, 0, 0.32)]), ("up", 45, [oval(0, 0, 0.27)])]),
    "moon": (r"moons?|crescents?|sel[uû]ne", [("up", 70, [oval(0, 0, 0.8, 0.8, 50, 310) + oval(0.3, 0, 0.58, 0.62, 282, 78)[:0] + [(0.32 + 0.6 * math.cos(math.radians(a)), 0.62 * math.sin(math.radians(a))) for a in range(285, 74, -10)]]), ("up", 60, [star(5, 0.3, 0.12, 90, (0.42, 0.02))])]),
    "star": (r"stars?|pentagrams?", [("up", 60, [star(8, 1.0, 0.36)]), ("up", 45, [star(4, 0.86, 0.16)])]),
    "cross": (r"cross(?:es)?|crusad\w*|templars?", [("up", 75, [[(-0.16, 1), (0.16, 1), (0.13, 0.36), (0.72, 0.42), (0.72, 0.06), (0.13, 0.12), (0.18, -1), (-0.18, -1), (-0.13, 0.12), (-0.72, 0.06), (-0.72, 0.42), (-0.13, 0.36)]]), ("up", 45, [oval(0, 0.24, 0.16)])]),
    "tree": (r"trees?|oaks?|druid\w*|silvanus", [("up", 60, [oval(0, 0.5, 0.5, 0.42), *both(oval(0.46, 0.26, 0.38, 0.32)), [(-0.12, 0.2), (0.12, 0.2), (0.12, -0.4), (0.5, -0.82), (0.1, -0.62), (0, -0.95), (-0.1, -0.62), (-0.5, -0.82), (-0.12, -0.4)]]),
                                                  ("cut", 50, [oval(x, y, 0.09, 0.07) for x, y in ((-0.5, 0.3), (-0.2, 0.62), (0.12, 0.38), (0.42, 0.2), (0.3, 0.7), (-0.2, 0.28), (0.66, 0.36))])]),
    "leaf": (r"lea(?:f|ves)", [("up", 70, [[(0, 1), (0.36, 0.56), (0.5, 0.05), (0.34, -0.42), (0.05, -0.68), (0.04, -1), (-0.04, -1), (-0.05, -0.68), (-0.34, -0.42), (-0.5, 0.05), (-0.36, 0.56)]]),
                               ("cut", 55, [ribbon([(0, -0.7), (0, 0.85)], 0.09), *both(*[ribbon([(0.02, y), (0.36 - 0.1 * abs(y), y + 0.26)], 0.06) for y in (-0.5, -0.2, 0.1, 0.4)])])]),
    "flame": (r"flames?|fires?|kossuth", [("up", 60, [[(0.05, 1), (0.02, 0.6), (0.4, 0.3), (0.42, 0.62), (0.68, 0.1), (0.6, -0.5), (0.25, -0.9), (-0.25, -0.9), (-0.6, -0.5), (-0.62, 0.0), (-0.4, 0.42), (-0.36, 0.1), (-0.14, 0.4)]]),
                                           ("up", 55, [[(0, 0.3), (0.26, -0.1), (0.3, -0.5), (0, -0.8), (-0.3, -0.5), (-0.22, -0.15), (-0.1, -0.2)]])]),
    "snowflake": (r"snowflakes?|frost|ice crystals?|auril", [("up", 65, [ribbon([(0.0, 0.0), (r * math.cos(a), r * math.sin(a))], 0.2) for n in range(6) for r, a in [(1.0, math.radians(90 + 60 * n))]]
                                               + [ribbon([(0.5 * math.cos(a), 0.5 * math.sin(a)), (0.5 * math.cos(a) + 0.36 * math.cos(b), 0.5 * math.sin(a) + 0.36 * math.sin(b))], 0.13) for n in range(6) for a in [math.radians(90 + 60 * n)] for b in (a + 0.8, a - 0.8)]
                                               + [star(6, 0.3, 0.2)])]),
    "crown": (r"crowns?|kings?|royal", [("up", 65, [[(-0.8, -0.5), (0.8, -0.5), (0.95, 0.45), (0.5, 0.02), (0, 0.72), (-0.5, 0.02), (-0.95, 0.45)], oval(0, 0.78, 0.12), *both(oval(0.92, 0.52, 0.1))]), ("cut", 40, [[(-0.68, -0.32), (0.68, -0.32), (0.7, -0.22), (-0.7, -0.22)]])]),
    "sword": (r"swords?|blades?|tempus", [("up", 70, [[(0, -1), (0.12, -0.8), (0.12, 0.42), (-0.12, 0.42), (-0.12, -0.8)], [(-0.44, 0.4), (0.44, 0.4), (0.44, 0.54), (-0.44, 0.54)], [(-0.07, 0.5), (0.07, 0.5), (0.07, 0.84), (-0.07, 0.84)], oval(0, 0.9, 0.12)]), ("cut", 35, [ribbon([(0, 0.4), (0, -0.7)], 0.07)])]),
    "hammer": (r"hammers?|anvils?|tyr|moradin", [("up", 70, [[(-0.62, 0.3), (0.62, 0.3), (0.7, 0.42), (0.7, 0.78), (0.62, 0.9), (-0.62, 0.9), (-0.7, 0.78), (-0.7, 0.42)], [(-0.12, 0.4), (0.12, 0.4), (0.12, -0.95), (-0.12, -0.95)]]), ("cut", 35, both([(0.5, 0.36), (0.42, 0.36), (0.42, 0.84), (0.5, 0.84)]))]),
    "eye": (r"eyes?|(?:symbol |eye )of helm|beholders?", [("up", 55, [[(-1, 0), (-0.5, 0.42), (0, 0.56), (0.5, 0.42), (1, 0), (0.5, -0.42), (0, -0.56), (-0.5, -0.42)]]), ("dent", 60, [oval(0, 0, 0.42)]), ("up", 70, [oval(0, 0, 0.32)]), ("cut", 100, [oval(0, 0, 0.08, 0.26)])]),
    "rose": (r"roses?|flowers?|blossoms?|sune", [("up", 45, [oval(0.5 * math.cos(a), 0.5 * math.sin(a), 0.42) for a in (math.radians(90 + 72 * n) for n in range(5))]), ("up", 40, [oval(0.24 * math.cos(a), 0.24 * math.sin(a), 0.27) for a in (math.radians(54 + 72 * n) for n in range(5))]), ("up", 40, [oval(0, 0, 0.17)]),
                                             ("cut", 35, [ribbon([(0.3 * math.cos(a), 0.3 * math.sin(a)), (0.9 * math.cos(a), 0.9 * math.sin(a))], 0.06) for a in (math.radians(126 + 72 * n) for n in range(5))])]),
    "spider": (r"spiders?|lolth|drow", [("up", 60, [oval(0, -0.3, 0.3, 0.42), oval(0, 0.24, 0.2), *both(*[ribbon(p, 0.12) for p in ([(0.1, 0.3), (0.5, 0.8), (0.42, 1.0)], [(0.15, 0.22), (0.72, 0.44), (0.95, 0.16)], [(0.15, 0.12), (0.72, -0.1), (0.95, -0.52)], [(0.1, 0.05), (0.46, -0.5), (0.6, -0.98)])])]),
                                        ("cut", 60, [[(-0.12, -0.12), (0.12, -0.12), (-0.12, -0.5), (0.12, -0.5)]])]),
}


def sign(r, name, u, v, size, dye, on=None, tone=135, gloss=0.7):
    """Draws a sign; size: half of it, in meters"""
    at = lambda shape: [(u + x * size / r.real[0], v + y * size / r.real[1]) for x, y in shape]
    first = True
    if on == dye:  # of the same field as what it lies on: a dark groove around it, and lighter than that
        whole = r.area(*[at(s) for what, _, shapes in SIGNS[name][1] if what == "up" for s in shapes])
        r.shade(shells.soft_light(whole, size * 0.16 * r.per[0]), -75)
        tone = 200
    for what, high, shapes in SIGNS[name][1]:
        mask = r.area(*[at(s) for s in shapes])
        if what == "up":
            r.put(mask, dye, high, 0.006, tone if first else None, gloss if first else None, 1.0 if first else 0.4, 0.01)
            first = False
        else:
            r.put(mask, None, -high, 0.002, 34 if what == "cut" else 100, 0.2 if what == "cut" else None, 0)
    return r


# ---- runes and lines -----------------------------------------------------------------------------------------------------
LETTERS = (((0, 0, 0, 1), (0, 1, 0.6, 0.7), (0, 0.7, 0.6, 0.4)), ((0, 0, 0, 1), (0.6, 0, 0.6, 1), (0, 0.7, 0.6, 0.4)), ((0.3, 0, 0.3, 1), (0, 0.65, 0.3, 1), (0.6, 0.65, 0.3, 1)), ((0, 0, 0, 1), (0, 1, 0.5, 0.75), (0.5, 0.75, 0, 0.5), (0, 0.5, 0.6, 0)),
           ((0, 0, 0.6, 1), (0, 1, 0.6, 0)), ((0.1, 0, 0.1, 1), (0.1, 0.55, 0.6, 0.9), (0.1, 0.55, 0.6, 0.1)), ((0, 0, 0, 1), (0, 1, 0.6, 0.55), (0, 0.45, 0.6, 0.0)), ((0.3, 0, 0.3, 1), (0, 0.3, 0.6, 0.7)),
           ((0, 0, 0.3, 0.5), (0.3, 0.5, 0, 1), (0.6, 0, 0.3, 0.5), (0.3, 0.5, 0.6, 1)), ((0, 0.2, 0.3, 0.6), (0.3, 0.6, 0.6, 0.2), (0.3, 0.6, 0.3, 1)))  # own signs of straight strokes, as if cut with a knife


def strokes_of(r, low, high, start=0.0, end=1.0, seed=3):
    """-> the strokes [((u, v), (u, v))] of a row of runes between two heights"""
    chance, tall = random.Random(seed), (high - low) * r.real[1]
    step = tall * 0.95
    many = max(1, int((end - start) * r.real[0] / step))
    strokes = []
    for n in range(many):
        left = start + (end - start) * (n + 0.2) / many
        for x, y, p, q in chance.choice(LETTERS):
            strokes.append(((left + x * tall / r.real[0], low + y * (high - low)), (left + p * tall / r.real[0], low + q * (high - low))))
    return strokes


def runes(r, low, high, start=0.0, end=1.0, seed=3, wide=0.0042):
    """-> the mask of a row of them between two heights"""
    return masked(r, strokes_of(r, low, high, start, end, seed), wide)


def masked(r, strokes, wide):
    from PIL import ImageChops
    page = r.line(strokes[0], wide)
    for s in strokes[1:]:
        page = ImageChops.lighter(page, r.line(s, wide))
    return page


def scrolls(r, spots, size, wide=0.006):
    """Curls of leaves, (u, v, 1 or -1 for the side)"""
    from PIL import ImageChops
    page = Image.new("L", r.size)
    for u, v, side in spots:
        curl = lambda x, y, big, turn, way_: [(u + side * (x + way_ * big * (1 - t / 14) * math.cos(turn + t * 0.42)) * size / r.real[0], v + (y + big * (1 - t / 14) * math.sin(turn + t * 0.42)) * size / r.real[1]) for t in range(13)]
        for line in (curl(0.35, 0.3, 0.55, 3.6, 1), curl(0.75, -0.25, 0.4, 0.6, -1), curl(0.1, -0.5, 0.38, 2.2, 1)):
            page = ImageChops.lighter(page, r.line(line, (wide, wide * 0.35)))
    return page


# ---- forms: the rows around a part of the body --------------------------------------------------------------------------------
# (how far up the part, how far from the body in meters, what the strip above is made of). Zones: main, under (what is worn beneath), legs (trousers), second (another material), hem (the second cloth), skin.
# The same height twice is a step: the edge of a plate over what lies beneath
FORMS = {
    "chest": {
        "plate": ((0, 0.006, "under"), (0.09, 0.008, "under"), (0.11, 0.026, "main"), (0.18, 0.014, "main"), (0.27, 0.014, "main"), (0.38, 0.024, "main"), (0.38, 0.013, "main"), (0.52, 0.02, "main"), (0.67, 0.025, "main"),
                  (0.78, 0.018, "main"), (0.8, 0.03, "second"), (0.87, 0.026, "second"), (0.94, 0.02, "second"), (0.985, 0.022, "second")),
        "bands": ((0, 0.006, "under"), (0.1, 0.018, "main"), (0.25, 0.012, "main"), (0.25, 0.02, "main"), (0.4, 0.012, "main"), (0.4, 0.021, "main"), (0.55, 0.013, "main"), (0.55, 0.023, "main"), (0.72, 0.014, "main"),
                  (0.72, 0.024, "second"), (0.86, 0.02, "second"), (0.985, 0.016, "second")),
        "coat": ((0, 0.009, "main"), (0.12, 0.01, "main"), (0.3, 0.011, "main"), (0.5, 0.012, "main"), (0.66, 0.013, "main"), (0.78, 0.012, "main"), (0.86, 0.01, "main"), (0.95, 0.01, "main"), (0.985, 0.011, "main")),
        "vest": ((0, 0.008, "main"), (0.12, 0.013, "main"), (0.3, 0.013, "main"), (0.5, 0.014, "main"), (0.66, 0.015, "main"), (0.78, 0.014, "main"), (0.82, 0.021, "second"), (0.88, 0.017, "second"), (0.95, 0.014, "second"), (0.985, 0.017, "second")),
    },
    "pelvis": {
        "fauld": ((0.0, 0.03, "hem"), (0.12, 0.031, "hem"), (0.2, 0.032, "hem"), (0.24, 0.05, "main"), (0.44, 0.028, "main"), (0.44, 0.04, "main"), (0.64, 0.02, "main"), (0.64, 0.031, "main"), (0.86, 0.012, "main"), (1, 0.008, "main"), (1.0, 0.0, "under"), (1.45, -0.012, "under")),
        "skirt": ((0.0, 0.004, "under"), (0.14, 0.006, "under"), (0.2, 0.034, "main"), (0.4, 0.025, "main"), (0.6, 0.017, "main"), (0.8, 0.012, "main"), (1, 0.008, "main"), (1.0, 0.0, "under"), (1.45, -0.012, "under")),
        "trousers": ((0.0, 0.004, "under"), (0.2, 0.006, "under"), (0.4, 0.007, "under"), (0.6, 0.007, "under"), (0.8, 0.007, "under"), (1, 0.007, "under"), (1.45, -0.012, "under")),
    },
    "belt": {
        "belt": ((0.34, 0.012, "belt"), (0.38, 0.021, "belt"), (0.68, 0.022, "belt"), (0.72, 0.012, "belt")),
        "sash": ((0.22, 0.012, "belt"), (0.3, 0.019, "belt"), (0.55, 0.023, "belt"), (0.8, 0.019, "belt"), (0.88, 0.012, "belt")),
    },
    "bicep": {
        "plate": ((0.0, 0.004, "under"), (0.2, 0.006, "under"), (0.24, 0.018, "main"), (0.3, 0.013, "main"), (0.5, 0.013, "main"), (0.68, 0.015, "main"), (0.7, 0.006, "under"), (0.85, 0.005, "under"), (1, 0.003, "under")),
        "sleeve": ((0.0, 0.005, "main"), (0.25, 0.007, "main"), (0.5, 0.009, "main"), (0.72, 0.009, "main"), (0.88, 0.006, "main"), (1, 0.003, "main")),
        "short": ((0.0, 0.0, "skin"), (0.3, 0.0, "skin"), (0.44, 0.0, "skin"), (0.45, 0.016, "main"), (0.6, 0.011, "main"), (0.8, 0.007, "main"), (1, 0.003, "main")),
        "bare": (),
    },
    "fore": {
        "plate": ((0.02, 0.004, "under"), (0.07, 0.005, "under"), (0.08, 0.02, "main"), (0.15, 0.012, "main"), (0.4, 0.012, "main"), (0.68, 0.016, "main"), (0.7, 0.007, "under"), (0.76, 0.007, "under"), (0.77, 0.021, "second"), (0.89, 0.028, "second"), (1.0, 0.02, "second")),
        "bracer": ((0.02, 0.004, "under"), (0.08, 0.006, "under"), (0.1, 0.017, "second"), (0.2, 0.012, "second"), (0.5, 0.013, "second"), (0.72, 0.018, "second"), (0.74, 0.007, "main"), (0.88, 0.008, "main"), (1, 0.005, "main")),
        "wrapped": ((0.02, 0.0, "skin"), (0.08, 0.0, "skin"), (0.1, 0.012, "second"), (0.3, 0.009, "second"), (0.6, 0.011, "second"), (0.66, 0.013, "second"), (0.67, 0.0, "skin"), (0.85, 0.0, "skin"), (1, 0.0, "skin")),
        "wide": ((0.02, 0.0, "under"), (0.02, 0.064, "main"), (0.1, 0.058, "main"), (0.3, 0.04, "main"), (0.55, 0.022, "main"), (0.8, 0.011, "main"), (1, 0.005, "main")),
        "sleeve": ((0.02, 0.02, "main"), (0.1, 0.018, "main"), (0.4, 0.012, "main"), (0.7, 0.01, "main"), (0.9, 0.008, "main"), (1, 0.005, "main")),
    },
    "leg": {
        "plate": ((0.0, 0.004, "legs"), (0.12, 0.006, "legs"), (0.15, 0.019, "main"), (0.22, 0.014, "main"), (0.45, 0.014, "main"), (0.68, 0.017, "main"), (0.7, 0.007, "legs"), (0.85, 0.006, "legs"), (1, 0.003, "legs")),
        "trousers": ((0.0, 0.005, "legs"), (0.2, 0.007, "legs"), (0.45, 0.008, "legs"), (0.7, 0.007, "legs"), (0.86, 0.005, "legs"), (1, 0.003, "legs")),
    },
    "shin": {
        "plate": ((0.0, 0.006, "under"), (0.05, 0.024, "main"), (0.12, 0.013, "main"), (0.35, 0.013, "main"), (0.6, 0.014, "main"), (0.76, 0.018, "main"), (0.78, 0.007, "legs"), (0.8, 0.02, "second"), (0.92, 0.03, "second"), (1.0, 0.02, "second")),
        "boot": ((0.0, 0.007, "second"), (0.1, 0.01, "second"), (0.3, 0.011, "second"), (0.55, 0.012, "second"), (0.68, 0.016, "second"), (0.72, 0.026, "second"), (0.73, 0.006, "legs"), (0.9, 0.008, "legs"), (1, 0.005, "legs")),
    },
    "neck": {
        "gorget": ((0.0, 0.03, "second"), (0.25, 0.016, "second"), (0.5, 0.013, "second"), (0.66, 0.021, "second")),
        "collar": ((0.0, 0.018, "main"), (0.3, 0.01, "main"), (0.5, 0.013, "main")),
        "bare": (),
    },
    "foot": {  # from the heel to the toes
        "plate": ((0.0, 0.004, "second"), (0.04, 0.012, "second"), (0.3, 0.012, "main"), (0.46, 0.009, "main"), (0.46, 0.014, "main"), (0.62, 0.009, "main"), (0.62, 0.014, "main"), (0.78, 0.009, "main"), (0.78, 0.014, "main"), (0.9, 0.011, "main"), (0.96, 0.004, "main")),
        "boot": ((0.0, 0.004, "second"), (0.04, 0.01, "second"), (0.3, 0.01, "second"), (0.55, 0.009, "second"), (0.8, 0.01, "second"), (0.9, 0.009, "second"), (0.96, 0.003, "second")),
    },
}
SIDES = {"chest": 20, "pelvis": 18, "belt": 18, "bicep": 12, "fore": 12, "leg": 14, "shin": 12, "neck": 12, "foot": 12}
SHEETS = {"chest": (512, 256), "pelvis": (256, 128), "belt": (256, 32), "neck": (128, 64)}  # dots; all others have 128 x 128


class Hang(NamedTuple):
    """Cloth that hangs from the belt over all else, and may cover the chest"""
    words: str
    spans: tuple  # from where to where around the body, 0.5 is the front, 0 the back
    long: float  # how far down, 1 is the height of the hips
    out: float  # how far its lower edge stands off, so that a leg has room to walk: it hangs from the hips, which don't follow the legs
    chest: float = 0  # half of its width on the chest, in parts of the way around, or nothing
    dye: str = "cloth1"
    thigh: tuple = ()  # what of it lies on the right thigh and goes along when it walks, 0.25 is outside, 0.75 inside


HANGS = {
    "tabard": Hang(r"tabards?", ((0.4, 0.6), (-0.1, 0.1)), 0.95, 0.12, 0.13, thigh=((0.4, 0.72), (0.78, 1.1))), "surcoat": Hang(r"surcoats?", ((0.32, 0.68), (-0.18, 0.18)), 1.05, 0.13, 0.19, thigh=((0.3, 0.74), (0.76, 1.2))),
    "loincloth": Hang(r"loin ?cloths?", ((0.42, 0.58), (-0.08, 0.08)), 0.5, 0.09, thigh=((0.46, 0.72), (0.78, 1.04))), "skirt": Hang(r"skirts?|kilts?", ((0.0, 1.0),), 0.35, 0.1, thigh=((0.0, 1.0),)), "sash": Hang(r"(?!)", ((0.3, 0.38),), 0.6, 0.09, 0, "cloth2"),  # the end of the belt's form "sash"
}


class Kind(NamedTuple):
    words: str
    ac: int
    main: str  # coverings
    under: str
    second: str
    forms: dict[str, str]
    shoulder: str = "round"
    trim: float = 0.011  # m wide
    belt: str = "leather"
    glove: str = "leather1"
    rivets: bool = True
    legs: str = "cloth"  # what the trousers are made of


PLATED = {"chest": "plate", "pelvis": "fauld", "belt": "belt", "bicep": "plate", "fore": "plate", "leg": "plate", "shin": "plate", "neck": "gorget", "foot": "plate"}
SOFT = {"chest": "vest", "pelvis": "skirt", "belt": "belt", "bicep": "sleeve", "fore": "bracer", "leg": "trousers", "shin": "boot", "neck": "collar", "foot": "boot"}
KINDS = {
    "plate": Kind(r"full[- ]?plate|plate(?:mail| ?armou?r| mail)?|field plate|knight(?:'s|ly)? armou?r|plated|heavy", 8, "plate", "chain", "plate", PLATED, trim=0.012, glove="metal1"),
    "half plate": Kind(r"half[- ]?plate|three[- ]quarter", 7, "plate", "chain", "plate", PLATED | {"leg": "trousers", "shin": "boot", "foot": "boot"}, glove="metal1", legs="chain"),
    "banded": Kind(r"banded|splint\w*|lamellar|laminar|lames?|segmented|layered plates?", 6, "plate", "chain", "leather", PLATED | {"chest": "bands"}, "layered", 0.007),
    "breastplate": Kind(r"breast ?plates?|cuirass", 5, "plate", "cloth", "leather", SOFT | {"chest": "plate"}),
    "chain": Kind(r"chain ?(?:mail|shirt)?|ring ?mail|mail(?:shirt)?|hauberk", 5, "chain", "chain", "leather", SOFT | {"chest": "coat"}, trim=0.013, legs="chain"),
    "scale": Kind(r"scale ?(?:mail|armou?r)?|scaled|dragon ?scales?|dragonhide", 4, "scales", "leather", "leather", SOFT | {"fore": "bracer"}, "layered", legs="leather"),
    "hide": Kind(r"hides?|furs?|furry|pelts?|barbarian\w*|savage|tribal", 3, "leather", "leather", "fur", SOFT | {"bicep": "bare", "fore": "wrapped", "neck": "bare"}, "fur", rivets=False, legs="leather"),
    "studded": Kind(r"studded(?: leather)?|brigandine|coat of plates", 3, "studded", "leather", "leather", SOFT, legs="leather"),
    "leather": Kind(r"leathers?|ranger\w*|rogue\w*|thie\w+|assassin\w*|hunter\w*|scout\w*", 2, "leather", "cloth", "leather", SOFT),
    "padded": Kind(r"padded|gambeson|quilted|aketon", 1, "quilt", "cloth", "leather", SOFT, "none", rivets=False),
    "cloth": Kind(r"cloth(?:es|ing)?|robes?|(?:great|trench|over|frock ?|tail ?)?coats?(?! of)|gowns?|cassocks?|tunic|silk\w*|linen|velvet|outfit|vestments?|dress", 0, "cloth", "cloth", "cloth", SOFT | {"chest": "coat", "fore": "sleeve"}, "none", 0.016, "cloth", rivets=False),
}
SHOULDERS = {
    "round": r"round(?:ed)?|smooth|plain", "layered": r"layer\w*|lames?|overlapping|banded|segmented|articulated", "spiked": r"spik\w*|thorn\w*|horned", "leaf": r"lea(?:f|ves|fy)", "winged": r"wing\w*|flared|swept|high|massive|huge|big|large",
    "fur": r"furs?|furry|pelts?|mantle", "head": r"heads?|face", "none": r"no|without|none",
}


# ---- a piece ------------------------------------------------------------------------------------------------------------------------
class Look(NamedTuple):
    """What a suit is to look like. armory.py makes it from words"""
    kind: str = "plate"
    covers: dict[str, str] = {}  # zone: covering, where it isn't that of the kind
    forms: dict[str, str] = {}  # piece: form, the same
    shoulder: tuple[str, str] = ("", "")  # right and left, "" is that of the kind
    signs: dict[str, tuple] = {}  # chest, shor, shol, belt: (name of the sign, dye)
    extras: frozenset = frozenset()  # spikes, studs, ridges, scrolls, runes, fur, chains, straps, pouches
    glow: tuple | None = None  # (red, green, blue) of the runes
    seed: int = 3
    robe: Any = None  # a robes.Robe: a cloth from the belt down that moves with the legs
    more: dict[str, frozenset] = {}  # what only one thing of an outfit has: {"gloves": {"claws"}, "boots": {"spurs"}}, see ornaments.EXTRAS
    stones: dict[str, tuple] = {}  # {"ring", "amulet": (red, green, blue)}
    own: dict[str, Any] = {}  # {piece: the Look of a thing that others see there}: boots of leather under a suit of plate, see outfits.py
    models: dict[str, str] = {}  # {piece, or the name of a thing: the model from Blender that it has instead of a form}, see forge.py

    def form(self, part):
        return self.forms.get(part) or KINDS[self.kind].forms.get(part, "")

    def cover(self, zone):
        kind = KINDS[self.kind]
        if zone == "hem" or zone == "belt" and self.form("belt") == "sash":
            return "cloth", COVERS["cloth"]._replace(dye="cloth2")
        name = self.covers.get(zone) or {"main": kind.main, "robe": kind.main, "under": kind.under, "second": kind.second, "belt": kind.belt, "legs": kind.legs}[zone]
        return name, COVERS[name]


HARD = ("plate", "scales", "chain")
EDGE = {"metal1": "metal2", "leather1": "leather2", "leather2": "leather1", "cloth1": "cloth2", "cloth2": "cloth1", "metal2": "metal1"}
hill = lambda u, at, wide: math.exp(-(((u - at + 0.5) % 1 - 0.5) / wide) ** 2)


def runs(rows, v):
    """[(zone, from v, to v, a step below, a step above)]"""
    out = []
    for k in range(len(rows) - 1):
        (f, _, zone), (g, *_), step = rows[k], rows[k + 1], k > 0 and rows[k - 1][0] == rows[k][0]
        if f == g:
            continue
        if out and out[-1][0] == zone and not step:
            out[-1][2] = v[k + 1]
        else:
            out.append([zone, v[k], v[k + 1]])
    return [(zone, a, b, n > 0, n < len(out) - 1) for n, (zone, a, b) in enumerate(out)]


def covered(r, rows, v, look, wave=None, part_rivets=True):
    """Paints the strips of a piece, with their trims. wave(u): how much an edge goes down there, in parts of the picture"""
    kind = KINDS[look.kind]
    steps = [w for (f, *_), (g, *_), w in zip(rows, rows[1:], v) if f == g]
    down = lambda at: (lambda u: at + wave(u)) if wave and any(abs(at - w) < 0.03 for w in steps) else at
    strips = [run for run in runs(rows, v) if run[0] != "skin"]
    for zone, low, high, _, _ in strips:
        name, cover = look.cover(zone)
        mask = r.band(down(low) if low > 0.001 else 0, down(high) if high < 0.999 else 1)
        dye = "leather2" if zone == "second" and cover.dye == "leather1" and look.cover("main")[1].dye == "leather1" else cover.dye
        r.tones.paste(cover.tone, mask=mask)
        r.dyes.paste(shells.DYE[dye], mask=mask.point(lambda x: 255 if x > 127 else 0))
        r.shines.paste(round(cover.gloss * 255), mask=mask)
        cover.paint(r, mask)
    for zone, low, high, below, above in strips:
        cover = look.cover(zone)[1]
        if zone == "under" or not kind.trim or cover.dye == "leather2" and zone != "belt" and look.cover(zone)[0] == "fur":
            continue
        wide = kind.trim * (0.8 if zone == "belt" else 1)
        dye = EDGE["leather2" if zone == "second" and cover.dye == "leather1" else cover.dye]
        ends = [at for at, there in ((low, True), (high, above or high > 0.97)) if there]
        for at in ends:
            up = at == low
            a, b = (at, at + wide / r.real[1]) if up else (at - wide / r.real[1], at)
            if b - a > (high - low) * 0.2:
                a, b = (at, at + (high - low) * 0.2) if up else (at - (high - low) * 0.2, at)
            f, g = down(a), down(b)
            r.put(r.band(f, g), dye, 48, 0.0035, 128 if cover.dye.startswith("metal") else 112, 1.0 if cover.dye.startswith("metal") else 0.1, 1.0, 0.012)
            if kind.rivets and cover.dye.startswith("metal") and cover.paint is polished and (high - low) * r.real[1] > 0.045 and part_rivets:
                many = max(6, round(r.real[0] / 0.05))
                place = (b + 0.009 / r.real[1]) if up else a - 0.009 / r.real[1]
                r.put(r.rounds([((n + 0.5) / many, place) for n in range(many)], 0.0036), "metal2", 60, 0.002, 150, 1.0, 0.7, 0.005)
            elif cover.dye[:4] in ("leat", "clot"):  # a seam beside the edge
                many = round(r.real[0] / 0.013)
                place = (b + 0.006 / r.real[1]) if up else a - 0.006 / r.real[1]
                for part in (r.line([(n / many, place), ((n + 0.55) / many, place)], 0.0025) for n in range(0)):
                    r.put(part)
                stitched(r, [(n / many, place, (n + 0.55) / many) for n in range(many)])
    return r


def stitched(r, places, wide=0.0026):
    from PIL import ImageDraw as pens
    page = Image.new("L", r.size)
    pen = pens.Draw(page)
    for u, v, end in places:
        (x, y), (z, _) = r.dots((u, v)), r.dots((end, v))
        half = max(1, wide * r.per[1] / 2)
        pen.rectangle((x, y - half, z, y + half), fill=255)
    return r.put(page, None, 45, 0.001, 165, None, 0.8, 0.004)


def carved(r, look, places):
    """Rows of runes, [(low, high, start, end)] -> their shells.Glow or None"""
    if "runes" not in look.extras:
        return None
    strokes = [s for n, (low, high, start, end) in enumerate(places) for s in strokes_of(r, low, high, start, end, look.seed + n)]
    whole = masked(r, strokes, 0.0062 if look.glow else 0.0042)
    if look.glow:
        r.put(whole, None, -50, 0.001, 60, 0.3, 0)
        return shells.Glow(tuple(strokes), 0.0048, tuple((c / max(*look.glow, 1)) ** 1.5 for c in look.glow))
    r.put(whole, "metal2", 35, 0.0015, 165, 1.0, 0.7, 0.005)
    return None


def size_of(body):
    return body.joints["head_g"][2] / 1.753  # as many times as tall as the man all sizes here are for


def built(body, part, rows, look, **how):
    """-> (Grid, Relief, v of each row)"""
    low, high = body.extent(NAMES.get(part, part))[1 if part == "foot" else 2]
    big = size_of(body)
    grid = shells.around(body, NAMES.get(part, part), [(low + (high - low) * f, out * big) for f, out, _ in rows], SIDES[part], 1 if part == "foot" else 2, **how)
    wide, tall = SHEETS.get(part, (128, 128))
    extra = len(grid.v) - len(rows)
    v = grid.v[1 if how.get("close", (0, 0))[0] else 0:][:len(rows)] if extra else grid.v
    return grid, Relief(wide, tall, grid.real, seed=look.seed * 7 + len(part)), v


NAMES = {"bicep": "bicepr", "fore": "forer", "leg": "legr", "shin": "shinr", "foot": "footr", "hand": "handr", "sho": "shor"}


def chest(body, look):
    form = look.form("chest")
    rows, plate = FORMS["chest"][form], look.cover("main")[0] == "plate"
    collar = next((k for k, row in enumerate(rows) if row[2] == "second"), None)
    big = size_of(body)
    step = next((k for k in range(1, len(rows)) if form == "plate" and rows[k][0] == rows[k - 1][0]), None)
    ridge = (lambda u, k: 0.014 * big * hill(u, 0.5, 0.05) * math.sin(math.pi * rows[k][0] / 0.85) if 0.12 < rows[k][0] < 0.8 else 0.0) if form == "plate" else None
    point = lambda u: 0.07 * hill(u, 0.5, 0.085) + 0.03 * hill(u, 0, 0.08)  # the lower plate of a breastplate goes up in front
    lift = (lambda u, k: (-0.045 * hill(u, 0.5, 0.11) - 0.03 * hill(u, 0, 0.11)) * big if k in (collar, collar - (rows[collar - 1][0] == rows[collar][0])) else point(u) * big if step and k in (step, step - 1) else 0.0) if collar else None
    grid, r, v = built(body, "chest", rows, look, shape=ridge, lift=lift)
    wave = (lambda u: (-0.045 * hill(u, 0.5, 0.11) - 0.03 * hill(u, 0, 0.11)) * big / grid.long) if collar else None
    # only the edge of the collar is drawn down, all others are straight
    straight = [row if row[2] != "second" else (row[0], row[1], "main") for row in rows]
    if collar:
        covered(r, straight, v, look, (lambda u: point(u) * big / grid.long * 1.05) if step else None, not step)
        top = [*rows[collar:]]
        cover_top(r, top, v[collar:], look, wave)
    else:
        covered(r, rows, v, look)
    chest_paint(r, look, plate, form, v, grid)
    shine = None
    if "runes" in look.extras:
        waist = v[3] if form == "plate" else v[1]
        shine = carved(r, look, [(waist + 0.02, waist + 0.02 + 0.034 / r.real[1], 0.3, 0.7), (0.845, 0.845 + 0.03 / r.real[1], 0.1, 0.36), (0.845, 0.845 + 0.03 / r.real[1], 0.64, 0.9)])
    layers = [(grid, r, shine)]
    if "fur" in look.extras or look.kind == "hide":
        layers.append(fur_edge(body, "chest", 0.93, 0.03 * big, look))
    return layers + hanging(body, look, "chest")


def hanging(body, look, part):
    """The layers of what hangs over this part, chest, pelvis or leg"""
    names = [look.form("hang")] * bool(look.form("hang")) + ["sash"] * (look.form("belt") == "sash" and part == "pelvis")
    return [layer for name in names if {"pelvis": True, "chest": HANGS[name].chest, "leg": HANGS[name].thigh}[part] for layer in hung(body, look, part, HANGS[name], 0.012 * (name == "sash"))]


def hung(body, look, part, one, over=0.0):
    """over: how much further out it hangs than another"""
    big, out = size_of(body), []
    if part == "chest":
        rows = ((0.02, 0.03), (0.11, 0.043), (0.27, 0.036), (0.38, 0.043), (0.52, 0.037), (0.67, 0.039), (0.78, 0.037), (0.9, 0.036), (0.985, 0.03))
        spans, shape = ((0.5 - one.chest, 0.5 + one.chest), (-one.chest, one.chest)), lambda u, k: 0.012 * big * hill(u, 0.5, 0.05) * (0 < k < 7)
    elif part == "leg":
        (_, _, (low, high)), (_, _, (hips, top)) = body.extent("legr"), body.extent("pelvis")
        end = max(0.06, (hips - one.long * (top - hips) - low) / (high - low))
        spans, shape = one.thigh, lambda u, k: 0.004 * big * math.sin(u * TAU * 7) * (k < 3)
        rows = ((end, 0.034), (end + (0.6 - end) * 0.4, 0.029), (0.6, 0.026), (0.78, 0.022), (0.96, 0.01))
    else:
        rows = ((-one.long, one.out), (-one.long * 0.6, 0.35 * 0.062 + 0.65 * one.out), (-one.long * 0.25, 0.066), (0.1, 0.06), (0.26, 0.058), (0.46, 0.048), (0.66, 0.039), (0.88, 0.028), (1.0, 0.018))
        spans, shape = one.spans, lambda u, k: big * (0.007 * math.sin(u * TAU * 12) * max(0, 4 - k) / 4 + (0.05, 0.05, 0.045, 0.03, 0.014, 0, 0, 0, 0)[k] * hill(u, 0.5, 0.24))  # a leg that walks comes forward
    name = NAMES.get(part, part)
    low, high = body.extent(name)[2]
    dye = {"cloth1": "cloth2", "cloth2": "cloth1"}[one.dye] if look.cover("main")[1].dye == "cloth1" else one.dye
    for start, end in spans:
        grid = shells.around(body, name, [(low + (high - low) * f, (off + over) * big) for f, off in rows], max(3, round((end - start) * 20)), shape=shape, span=(start, end), back=True)
        r = Relief(128 if end - start < 0.6 else 256, 128, grid.real, dye, 118, 0.0, seed=look.seed + len(out))
        whole, wide = r.band(0, 1), 0.02
        folded(r, whole)
        sides = () if end - start > 0.9 else (0.0, 1.0) if part != "leg" else (0.0,) if start < 0.5 else (1.0,)  # inside it goes on over the other leg
        edges = [[(u, 0), (u, 1)] for u in sides] + ([[(0, 0), (1, 0)]] if part != "chest" else [])
        for line in edges:
            r.put(r.line(line, wide * 2), EDGE[dye], 30, 0.003, 124, 0.05, 0.8, 0.008)
        if part == "chest" and start > 0:
            if "straps" in look.extras:
                crossed(r)
            if "chest" in look.signs:
                sign(r, look.signs["chest"][0], 0.5, 0.6, 0.095, look.signs["chest"][1], tone=140, gloss=0.8 if look.signs["chest"][1].startswith("metal") else 0.2)
        out.append((grid, r, None))
    return out


def hanging_over(look):
    """Whether something covers the chest"""
    return bool(look.form("hang") and HANGS[look.form("hang")].chest)


def crossed(r):
    """Two straps across the chest with a ring where they meet"""
    a = lambda x: x / r.real[0]
    for side in (-1, 1):
        r.put(r.line([(0.5 + side * a(0.2), 0.8), (0.5 - side * a(0.17), 0.1)], 0.03), "leather1", 45, 0.004, 104, 0.1, 1.0)
    r.put(r.rounds([(0.5 + a(0.012), 0.45)], 0.026), "metal2", 80, 0.006, 135, 1.0)
    r.put(r.rounds([(0.5 + a(0.012), 0.45)], 0.014), "metal1", -60, 0.003, 60, 1.0, 0)


def cover_top(r, rows, v, look, wave):
    """The strip over the shoulders, whose lower edge hangs down in front and behind"""
    name, cover = look.cover("second")
    dye = "leather2" if cover.dye == "leather1" and look.cover("main")[1].dye == "leather1" else cover.dye
    edge = lambda u: v[0] + wave(u) * 0.6
    mask = r.band(edge, 1)
    r.put(mask, dye, 20, 0.004, cover.tone, cover.gloss, 1.0, 0.016)
    cover.paint(r, mask)
    wide = KINDS[look.kind].trim / r.real[1]
    metal = cover.dye.startswith("metal")
    for a, b in ((edge, lambda u: edge(u) + wide), (0.985 - wide, 0.995)):
        r.put(r.band(a, b), EDGE[dye], 48, 0.0035, 128 if metal else 112, 1.0 if metal else 0.1, 1.0, 0.01)
    if metal and KINDS[look.kind].rivets:
        r.put(r.rounds([((n + 0.5) / 26, edge((n + 0.5) / 26) + wide + 0.012 / r.real[1]) for n in range(26)], 0.004), "metal2", 65, 0.002, 150, 1.0, 0.7, 0.005)


def chest_paint(r, look, plate, form, v, grid):
    m = lambda x: x / r.real[1]
    a = lambda x: x / r.real[0]
    if form == "plate" and plate:
        for side in (-1, 1):  # the muscles of a breastplate, softly
            r.put(r.line([(0.5 + side * a(0.02), 0.56), (0.5 + side * a(0.1), 0.52), (0.5 + side * a(0.2), 0.58)], 0.012), None, -26, 0.006, None, None, 0.0)
            r.shade(shells.soft_light(r.area([(0.5 + side * a(x), 0.68 + m(y)) for x, y in ((0.03, -0.05), (0.15, -0.05), (0.17, 0.03), (0.04, 0.05))]), 0.03 * r.per[0]), 24)
        r.put(r.line([(0.5, v[2] + 0.02), (0.5, 0.74)], 0.006), None, 40, 0.003, None, None, 0.4)
        r.put(r.line([(0.0, v[2] + 0.02), (0.0, 0.76)], 0.009), None, -45, 0.003, 70, None, 0)
        for u in (0.25, 0.75):  # straps hold front and back together
            r.put(r.line([(u, v[2] + 0.03), (u, 0.72)], 0.005), None, -60, 0.002, 45, None, 0)
            for at in (0.32, 0.5):
                r.put(r.line([(u - a(0.045), at), (u + a(0.045), at)], 0.02), "leather1", 45, 0.003, 105, 0.1, 1.0)
                r.put(r.line([(u - a(0.012), at - m(0.012)), (u + a(0.012), at - m(0.012)), (u + a(0.012), at + m(0.012)), (u - a(0.012), at + m(0.012))], 0.006, True), "metal2", 60, 0.002, 150, 1.0)
    elif look.cover("main")[0] in ("leather", "studded", "leaves"):
        r.put(r.line([(0.5, 0.05), (0.5, 0.76)], 0.02), None, -50, 0.004, 62, None, 0)
        for n in range(9):
            y = 0.12 + n * 0.075
            for side in (-1, 1):
                r.put(r.line([(0.5 - side * a(0.026), y), (0.5 + side * a(0.026), y + 0.06)], 0.006), "leather2", 50, 0.002, 130, 0.1, 0.8, 0.006)
        r.put(r.rounds([(0.5 + s * a(0.029), 0.12 + n * 0.075) for n in range(10) for s in (-1, 1)], 0.0055), "metal2", 55, 0.002, 140, 1.0, 0.6)
        for u in (0.3, 0.7, 0.17, 0.83):
            r.put(r.line([(u, 0.02), (u + (0.5 - u) * 0.1, 0.4), (u, 0.78)], 0.004), None, -45, 0.002, 78, None, 0)
    elif look.cover("main")[0] in ("cloth", "quilt"):
        r.put(r.line([(0.5, 0.0), (0.5, 0.86)], 0.05), "cloth2", 32, 0.005, 116, 0.0, 0.8)
        r.put(r.rounds([(0.5, 0.1 + 0.1 * n) for n in range(8)], 0.0085), "metal2", 65, 0.003, 150, 1.0)
    if "scrolls" in look.extras:
        r.put(scrolls(r, [(0.5 + a(0.045), 0.44, 1), (0.5 - a(0.045), 0.44, -1), (0.5 + a(0.075), 0.68, 1), (0.5 - a(0.075), 0.68, -1), (0.06, 0.6, 1), (0.94, 0.6, -1)], 0.1, 0.0075), "metal2", 40, 0.002, 150, 1.0, 0.7, 0.006)
    if "studs" in look.extras and look.cover("main")[0] != "studded":
        studs(r, r.band(v[1], 0.76), 0.05, 0.006)
    if "straps" in look.extras:
        crossed(r)
    if "chains" in look.extras:
        for side in (-1, 1):
            links = [(0.5 + side * a(0.17) * (1 - t) ** 1.0, 0.74 - 0.2 * math.sin(math.pi * t / 2)) for t in (n / 15 for n in range(16))]
            r.put(r.rounds(links, 0.0075), "metal2", 75, 0.002, 150, 1.0, 1.0, 0.007)
            r.put(r.rounds(links[::2], 0.0032), None, -80, 0.001, 45, 1.0, 0)
    if "chest" in look.signs and not hanging_over(look):
        name, dye = look.signs["chest"]
        middle = 0.6 if form == "plate" else 0.52
        sign(r, name, 0.5, middle, 0.125, dye, look.cover("main")[1].dye, tone=140, gloss=0.8 if dye.startswith("metal") else 0.35)


def fur_edge(body, part, f, high, look):
    """A collar of fur around a part"""
    low, top = body.extent(part)[2]
    at = low + (top - low) * f
    chance = random.Random(4)
    tufts = [chance.uniform(0.7, 1.35) for _ in range(20)]
    grid = shells.around(body, part, [(at - high * 2.2, 0.012), (at - high * 1.9, high * 0.9), (at - high * 0.6, high * 1.3), (at + high * 0.5, high * 0.8), (at + high * 0.9, 0.0)], 20,
                         lift=lambda u, k: -high * (tufts[round(u * 20) % 20] - 0.7) * (k < 2) - high * 1.3 * hill(u, 0.5, 0.12))
    r = Relief(256, 64, grid.real, "leather2", 122, 0.0)
    COVERS["fur"].paint(r, r.band(0, 1))
    r.shade(r.band(0, 0.16), -45)
    return grid, r, None


def pelvis(body, look):
    form = look.form("pelvis")
    big = size_of(body)
    rows = FORMS["pelvis"][form]
    if form != "fauld":  # below a short skirt one sees the trousers
        look = look._replace(covers=look.covers | {"under": look.cover("legs")[0]})
    if form == "skirt":
        shape = lambda u, k: 0.012 * big * math.sin(u * TAU * 7) * (k in (2, 3))
        lift = lambda u, k: 0.012 * big * math.cos(u * TAU * 6) * (k == 2)
    else:
        shape, lift = None, lambda u, k: 0.03 * big * (hill(u, 0.25, 0.1) + hill(u, 0.75, 0.1)) * (k in (3,)) - 0.0
    grid, r, v = built(body, "pelvis", rows, look, shape=shape, lift=lift if form != "trousers" else None)
    covered(r, rows, v, look)
    if form == "skirt":
        for u in (0.12, 0.31, 0.42, 0.58, 0.69, 0.88):
            r.put(r.line([(u, v[2]), (u, v[2] + (1 - v[2]) * 0.75)], 0.005), None, -70, 0.003, 48, None, 0)
    if form == "fauld":
        for u in (0.25, 0.75):
            r.put(r.line([(u, v[3]), (u, 1)], 0.004), None, -50, 0.002, 60, None, 0)
    return [(grid, r, None), *hanging(body, look, "pelvis")]


def belt(body, look):
    rows = FORMS["belt"][look.form("belt")]
    grid, r, v = built(body, "belt", rows, look)
    dye = look.cover("belt")[1]
    covered(r, rows, v, look)
    if look.form("belt") == "belt":
        r.put(r.rounds([(n / 24, 0.5) for n in range(24) if abs(n / 24 - 0.5) > 0.07], 0.005), "metal2", 70, 0.002, 145, 1.0, 0.8, 0.006)
    big, (x, y, z) = size_of(body), max((row[SIDES["belt"] // 2] for row in grid.rows[1:-1]), key=lambda p: p[1])
    layers = [(grid, r, None)]
    buckle = Relief(64, 64, (0.1, 0.1), "metal2", 126, 1.0)
    polished(buckle, buckle.band(0, 1))
    buckle.put(buckle.line([(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)], 0.011, True), None, 60, 0.004, 140)
    if "belt" in look.signs:
        sign(buckle, look.signs["belt"][0], 0.5, 0.5, 0.036, look.signs["belt"][1])
    else:
        buckle.put(buckle.rounds([(0.5, 0.5)], 0.022), "metal1", 70, 0.008, 140, 1.0)
    layers.append((shells.plate((x, y + 0.006 * big, z), (0.05 * big, 0.043 * big), 0.012 * big), buckle, None))
    if "pouches" in look.extras or look.kind in ("leather", "studded", "hide"):
        bag = Relief(64, 64, (0.08, 0.08), "leather1", 108, 0.1)
        wrinkled(bag, bag.band(0, 1))
        bag.put(bag.area([(0, 1), (1, 1), (1, 0.55), (0.5, 0.42), (0, 0.55)]), "leather2", 45, 0.004, 112)
        bag.put(bag.rounds([(0.5, 0.52)], 0.006), "metal2", 70, 0.002, 150, 1.0)
        bags = []
        for u in (0.36, 0.7):
            (mx, my), ring = body.ring("belt", z, 18)
            dx, dy = shells.way(u)
            f = shells.between(ring, u) + 0.03 * big
            bags.append(shells.plate((mx + dx * f, my + dy * f, z - 0.03 * big), (0.04 * big, 0.045 * big), 0.028 * big, (dx, dy)))
        layers.append((bags, bag, None))
    return layers


def limb(part):
    def make(body, look):
        form, layers = look.form(part), []
        if form in ("boot", "bracer") and look.cover("main")[1].dye != "leather1" and look.cover("second")[0] in ("plate", "leather"):
            look = look._replace(covers=look.covers | {"second": "boots"})
        if part in ("bicep", "fore") and "arms" in look.covers:  # "with red sleeves" under a breastplate
            look = look._replace(covers=look.covers | {"main": look.covers["arms"]})
        rows, big = FORMS[part].get(form, ()), size_of(body)
        if not rows or any(row[2] == "skin" for row in rows) or part == "neck":
            layers.append((*shells.game_piece(body, NAMES.get(part, part), body.bare, wide=64, high=64), None))
        rows = [row for k, row in enumerate(rows) if row[2] != "skin"]
        if not rows:
            return layers
        shape = lift = None
        if part == "fore" and form == "plate":  # the elbow: a wing to the outside
            shape = lambda u, k: big * (0.03 * hill(u, 0.12, 0.12) if k == 9 else 0.012 * hill(u, 0.12, 0.14) if k in (8, 10) else 0)
        if part == "shin" and form == "plate":  # the knee stands out and goes up in front
            shape = lambda u, k: big * (0.016 * hill(u, 0.5, 0.13) if k in (8, 9) else 0.007 * hill(u, 0.5, 0.06) if 1 < k < 6 else 0)
            lift = lambda u, k: big * (0.055 * hill(u, 0.5, 0.16) if k == 9 else 0.022 * hill(u, 0.5, 0.16) if k == 8 else -0.03 * hill(u, 0.5, 0.16) if k == 7 else 0)
        if part == "foot":
            shape = lambda u, k: -big * 0.011 * max(0, math.cos(TAU * u)) ** 0.5  # flat on the ground
        grid, r, v = built(body, part, rows, look, shape=shape, lift=lift, close=(1, 1))
        covered(r, rows, v, look)
        shine = None
        a = lambda x: x / r.real[0]
        if part in ("shin", "leg") and form == "plate":
            r.put(r.line([(0.5, 0.12), (0.5, 0.62)], 0.005), None, 40, 0.003, None, None, 0.4)
        if part == "shin" and form == "plate":
            r.put(r.rounds([(0.5, v[8] + 0.02)], 0.03), None, 50, 0.012, None, None, 0.6)
        if part in ("shin", "fore") and form in ("boot", "bracer"):
            many = 5
            for n in range(many):
                y = 0.14 + n * (0.55 / many)
                r.put(r.line([(0.0, y), (0.5, y + 0.02), (1.0, y)], 0.013), "leather1" if look.cover("main")[1].dye == "leather1" else "leather2", 45, 0.003, 104, 0.1, 1.0)
            r.put(r.rounds([(u, 0.15 + n * (0.55 / many)) for n in range(many) for u in (0.25, 0.75)], 0.007), "metal2", 65, 0.002, 145, 1.0)
        if part in ("fore", "shin", "leg") and form in ("plate", "bracer", "boot") and "scrolls" in look.extras:
            at = 0.25 if part == "fore" else 0.5
            r.put(scrolls(r, [(at + a(0.012), 0.36, 1), (at - a(0.012), 0.36, -1)], 0.05, 0.006), "metal2", 38, 0.002, 150, 1.0, 0.7, 0.005)
        if part in ("fore", "shin") and "runes" in look.extras:
            shine = carved(r, look, [(0.3, 0.3 + 0.028 / r.real[1], 0.02, 0.98)])
        layers.append((grid, r, shine))
        if part == "leg":
            layers += hanging(body, look, "leg")
        if "spikes" in look.extras and part in ("fore", "shin", "bicep"):
            u, f, long = {"fore": (0.14, 0.88, 0.075), "shin": (0.5, 0.95, 0.06), "bicep": (0.25, 0.45, 0.05)}[part]
            layers.append(thorns(body, NAMES[part], [(u, f, long)] + ([(0.2, 0.3, 0.045), (0.2, 0.5, 0.05)] if part == "fore" else []), look))
        if part == "shin" and form == "boot" and ("fur" in look.extras or look.kind == "hide"):
            layers.append(fur_edge(body, "shinr", 0.74, 0.02 * big, look))
        return layers
    return make


def thorns(body, name, places, look, radius=0.013):
    """Spikes that stand out from a part: [(around, how far up, length)]"""
    low, high = body.extent(name)[2]
    big, out = size_of(body), []
    for u, f, long in places:
        z = low + (high - low) * f
        (mx, my), far = body.ring(name, z, 12)
        (x, y), d = shells.way(u), shells.between(far, u) + 0.008 * big
        base = mx + x * d, my + y * d, z
        out.append(shells.cone(base, (base[0] + x * long * big, base[1] + y * long * big, z + long * 0.35 * big), radius * big, 6, (0, 0, -0.004)))
    return out, thorn_paint(), None


@functools.lru_cache
def thorn_paint(dye="metal2"):
    r = Relief(32, 64, (0.06, 0.08), dye, 118, 1.0)
    r.shade(r.band(0, 0.16), -60)
    r.shade(r.band(0.6, 1), 45)
    r.shade(r.line([(0.5, 0), (0.5, 1)], 0.012), 50)
    return r


def wings(place, half, sides=(-1, 1), dye="metal2"):
    """A pair of wings with feathers, each cut out of a sheet. place(which side, how far up, how far back, both from 0 to 1) -> the spot; half: half of its height, in meters"""
    r = Relief(128, 128, (2 * half, 2 * half), dye, 112, 1.0)
    at = lambda shape: [((x + 1) / 2, (y + 1) / 2) for x, y in shape]
    for line in reversed(FEATHERS):
        r.put(r.area(at(feather(line, 0.13))), dye, 26, half * 0.02, 122, 1.0, 1.0, half * 0.05)
        r.put(r.line(at(line[1:]), half * 0.035), None, -45, half * 0.01, None, None, 0)
    for line in reversed(FEATHERS):  # the short ones, over them
        r.put(r.area(at(feather([(x * 0.45 + line[0][0] * 0.55, y * 0.45 + line[0][1] * 0.55) for x, y in line], 0.12))), dye, 30, half * 0.02, 134, 1.0, 1.0, half * 0.05)
    r.put(r.line(at([(-0.62, -0.92), (-0.82, -0.5), (-0.84, -0.05), (-0.72, 0.3), (-0.45, 0.62)]), (half * 0.34, half * 0.16)), dye, 46, half * 0.05, 140, 1.0, 1.0, half * 0.05)

    def sheet(s):
        def spot(x, y, d):
            a, b, c = place(s, (y + 1) / 2, (x + 1) / 2)
            return a - d, b, c
        return shells.cut_out([wing_shape()], spot, half * 0.06)
    return [sheet(s) for s in sides], r, None


def hand(body, look):
    glove = KINDS[look.kind].glove if look.kind != "cloth" else "skin"
    if look.covers.get("glove") == "bare":
        glove = "skin"
    first, other = ("leather1", "leather2") if look.cover("main")[1].dye == "leather1" else ("leather2", "leather1")  # not that of the belt
    layers = [(*shells.game_piece(body, "handr", body.bare, {d: "skin" if glove == "skin" else first for d in shells.modelbox.DYES}, 64, 64), None)]
    big = size_of(body)
    low, high = body.extent("handr")[2]
    at = lambda f: low + (high - low) * f
    if glove == "metal1":
        grid = shells.around(body, "handr", [(at(f), out * big) for f, out in ((0.34, 0.008), (0.5, 0.008), (0.5, 0.013), (0.68, 0.009), (0.68, 0.014), (0.9, 0.01))], 6, span=(0.02, 0.48), back=True)
        r = Relief(64, 64, grid.real, "metal1", 122, 1.0)
        polished(r, r.band(0, 1))
        for v in (grid.v[2], grid.v[4], 0.0):
            r.put(r.band(v, v + 0.1), "metal2", 45, 0.002, 130, 1.0, 1.0, 0.006)
        layers.append((grid, r, None))
    if glove != "skin":
        rows = ((0.86, 0.009, "main" if glove == "metal1" else "second"), (0.98, 0.013, "main"), (1.12, 0.03 if glove == "metal1" else 0.018, "main"))
        cuff = shells.around(body, "handr", [(at(f), out * big) for f, out, _ in rows], 10, back=True)
        r = Relief(64, 32, cuff.real, "metal1" if glove == "metal1" else other, 118, 1.0 if glove == "metal1" else 0.1)
        (polished if glove == "metal1" else wrinkled)(r, r.band(0, 1))
        r.put(r.band(0.78, 1), "metal2" if glove == "metal1" else first, 45, 0.002, 130)
        layers.append((cuff, r, None))
    return layers


def shoulder(body, look, side):
    """side: 0 is the right one, 1 the left. Both are built as the right one"""
    style = look.shoulder[side] or KINDS[look.kind].shoulder
    known = look.signs.get(("shor", "shol")[side])
    if style == "none":
        return [(shells.dome((0, 0, -0.1), (0.005,) * 3, ((90, 0), (0, 0)), sides=2), Relief(16, 16, (0.01, 0.01), "leather1", 60, 0), None)]
    big = size_of(body)
    (x0, x1), (y0, y1), (z0, z1) = body.extent("shor")
    half = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    middle, radii = ((x0 + x1) / 2 - 0.022 * big, (y0 + y1) / 2, (z0 + z1) / 2 - 0.03 * big), (half[0] + 0.022 * big, half[1] + 0.012 * big, half[2] + 0.02 * big)
    name, cover = look.cover("shoulder") if "shoulder" in look.covers else look.cover("main" if look.cover("main")[0] in ("plate", "scales", "leaves") else "second")
    if name == "chain":
        name, cover = "plate", COVERS["plate"]
    if name == "leather" and look.cover("main")[1].dye == "leather1" and "shoulder" not in look.covers:
        cover = cover._replace(dye="leather2")
    dye, trim, layers = cover.dye, EDGE[cover.dye], []
    top = lambda rows: [(a, off * big, *w) for a, off, *w in rows]

    def lame(rows, front=(-86, 86), sides=9, dots=(128, 64), edge=True, bulge=None, mark=None, own=None):
        grid = shells.dome(middle, radii, top(rows), front, sides, bulge)
        r = Relief(*dots, grid.real, dye, cover.tone, cover.gloss, seed=look.seed + len(layers))
        cover.paint(r, r.band(0, 1))
        r.shade(r.band(0.8, 1), 20)
        metal = dye.startswith("metal")
        if edge:
            w = KINDS[look.kind].trim or 0.01
            r.put(r.band(0, w / r.real[1]), trim, 48, 0.003, 128, 1.0 if metal else 0.1, 1.0, 0.012)
            for u in (0.0, 1.0):
                r.put(r.line([(u, 0), (u, 1)], w * 1.5), trim, 40, 0.003, 126, 1.0 if metal else 0.1, 1.0, 0.012)
            if metal and KINDS[look.kind].rivets:
                r.put(r.rounds([((n + 0.5) / 9, (w + 0.009) / r.real[1]) for n in range(9)], 0.0042), "metal2", 65, 0.002, 150, 1.0, 0.7, 0.005)
        if mark:
            sign(r, mark[0], 0.5, 0.5 if style != "round" else 0.42, min(0.062, r.real[1] * 0.36), mark[1], dye, tone=140)
        glowing = own(r) if own else None
        layers.append((grid, r, glowing))
        return grid, r
    rune = (lambda r: carved(r, look, [(0.3, 0.3 + 0.026 / r.real[1], 0.12, 0.88)])) if "runes" in look.extras else None
    if style == "layered":
        for n, (a, b, off) in enumerate(((122, 92, 0.004), (100, 68, 0.012), (76, 42, 0.02), (50, 8, 0.028), (16, -42, 0.034))):
            lame(((a, off + 0.008), ((a + b) / 2, off + 0.003), (b, off - 0.004)), own=rune if n == 3 else None, mark=None)
        if known:
            layers.extend(head(body, look, middle, radii, known, big))
    elif style == "leaf":
        dye, trim, cover = (dye, trim, cover) if name != "plate" else (dye, trim, cover)
        leafs = [(c, reach, off) for c, reach, off in ((-46, 112, 0.012), (46, 112, 0.012), (0, 126, 0.02), (-26, 84, 0.03), (26, 84, 0.03), (0, 66, 0.038))]
        r = Relief(128, 128, (0.14, 0.2), dye, 124, max(0.1, cover.gloss))
        (polished if dye.startswith("metal") else wrinkled)(r, r.band(0, 1))
        r.shade(r.band(0.72, 1), -30)
        vein = lambda pts, w: r.put(r.line(pts, w), trim, 45, 0.002, 140, None, 0.8, 0.007)
        vein([(0.5, 0.0), (0.5, 1.0)], (0.004, 0.011))
        for n in range(6):
            y = 0.08 + n * 0.14
            for s in (-1, 1):
                r.put(r.line([(0.5, y + 0.1), (0.5 + s * 0.24, y + 0.03), (0.5 + s * 0.45, y - 0.07)], (0.006, 0.002)), None, -45, 0.002, 88, None, 0)
        for u in (0, 1):
            r.put(r.line([(u, 0), (u, 1)], 0.011), trim, 42, 0.003, 134, None, 0.6)
        grids = []
        for c, reach, off in leafs:
            grids.append(shells.dome(middle, radii, top([(reach, off + 0.018, 0.03), (reach - 13, off + 0.012, 0.42), (reach - 34, off + 0.004, 0.86), (reach - 58, off, 1.0), (reach - 86, off - 0.004, 0.8), (reach - 112, off - 0.012, 0.5)]), (c - 34, c + 34), 4,
                                     lambda u, v: -0.012 * big * abs(2 * u - 1) ** 2))
        layers.append((grids, r, None))
    elif style == "fur":
        chance = random.Random(8)
        cover, dye = COVERS["fur"], "leather2"
        for a, b, off in ((128, 60, 0.012), (84, 20, 0.026), (40, -48, 0.036)):
            tuft = [chance.uniform(-0.004, 0.02) for _ in range(12)]
            grid = shells.dome(middle, radii, top([(a, off + 0.012), (a - 12, off + 0.014), ((a + b) / 2, off + 0.01), (b, off - 0.012)]), (-84, 84), 11, lambda u, v: tuft[round(u * 11)] * big * (v < 0.4))
            r = Relief(128, 64, grid.real, "leather2", 124, 0.0)
            cover.paint(r, r.band(0, 1))
            r.shade(r.band(0, 0.14), -40)
            layers.append((grid, r, None))
        if known:
            layers.extend(head(body, look, middle, tuple(q + 0.024 * big for q in radii), known, big))
    else:
        wing = style == "winged"
        lame(((134, 0.012), (112, 0.01), (92, 0.002)))
        lame(((106, 0.024), (84, 0.017), (64, 0.008)))
        crown = ((76, 0.032), (58, 0.03), (34, 0.03), (8, 0.028), (-20, 0.022), (-46, 0.012)) if not wing else ((78, 0.05), (62, 0.036), (36, 0.034), (8, 0.036), (-16, 0.05), (-27, 0.1))
        lame(crown, (-88, 88), 12, (128, 128), own=rune, mark=known if known and not head_wanted(known) else None, bulge=lambda u, v: 0.01 * big * hill(u, 0.5, 0.12))
        if known and head_wanted(known):
            layers.extend(head(body, look, middle, radii, known, big))
        if style == "spiked" or "spikes" in look.extras:
            grids = []
            for a, b, long in ((40, -34, 0.085), (34, 0, 0.12), (40, 34, 0.085), (2, 0, 0.07)):
                s, c, t, w = math.sin(math.radians(a)), math.cos(math.radians(a)), math.sin(math.radians(b)), math.cos(math.radians(b))
                way_ = shells.glb.unit((w * s, t, w * c))
                base = tuple(m + (q + 0.022 * big) * d for m, q, d in zip(middle, radii, (w * s, t, w * c)))
                grids.append(shells.cone(base, tuple(p + d * long * big for p, d in zip(base, (way_[0] * 0.9, way_[1], way_[2] + 0.25))), 0.017 * big, 6, (0.0, 0.0, -0.006 * big)))
            layers.append((grids, thorn_paint(), None))
    return layers


def head_wanted(known):
    return known[0] in ("lion", "wolf", "dragon", "skull") and len(known) > 2


def head(body, look, middle, radii, known, big):
    """A beast's head on a shoulder: its sign as a surface that stands out"""
    r = Relief(256, 256, (0.19, 0.19), "metal2" if known[1] == "metal2" else known[1], 116, 0.8)
    polished(r, r.band(0, 1))
    sign(r, known[0], 0.5, 0.5, 0.092, known[1], tone=132, gloss=0.8)
    from relief import soft
    high = soft(r.height, r.per[0] * 0.004).resize((64, 64), Image.Resampling.BOX)
    low = min(high.tobytes())
    push = lambda u, v: max(0.0, (high.getpixel((min(63, round(u * 63)), min(63, round((1 - v) * 63)))) - low) / 165) * 0.055 * big * max(0, 1 - (2 * u - 1) ** 6)
    grid = shells.dome(middle, radii, [(100 - 100 * n / 14, 0.027 * big) for n in range(15)], (-52, 52), 14, push)
    return [(grid, r, None)]


PIECES = {"chest": chest, "pelvis": pelvis, "belt": belt, "hand": hand, **{part: limb(part) for part in ("neck", "bicep", "fore", "leg", "shin", "foot")}}


ADDED = []  # added(body, part, look) -> more layers of a part. ornaments.py puts one here, for it needs this file


def with_more(name, layers, body, look):
    return [*layers, *(layer for added in ADDED for layer in added(body, name, look))] if look.more else layers


def modeled(body, look, piece):
    import forge  # which needs this file
    return forge.form(body, look, piece)


def suit(body, look, parts=None):
    """{part of modelbox.BODY: (Part, Part that shines or None)} for one body. parts: only these"""
    out = {}
    for name, make in PIECES.items():
        if parts and name not in parts:
            continue
        mine = look.own.get(name, look)
        if name in mine.models:
            out |= modeled(body, mine, name)
            continue
        ready = shells.packed(with_more(name, make(body, mine), body, mine))
        if name in ("chest", "pelvis", "belt", "neck"):
            out[name] = ready
        else:
            out[f"{name}r"], out[f"{name}l"] = ready, shells.mirrored(ready)
    if "sho" in look.models and (not parts or "sho" in parts):
        out |= modeled(body, look, "sho")
    elif not parts or "sho" in parts:
        right, left = (shells.packed(shoulder(body, look, side)) for side in (0, 1)) if look.shoulder[0] != look.shoulder[1] or look.signs.get("shor") != look.signs.get("shol") else [shells.packed(shoulder(body, look, 0))] * 2
        out["shor"], out["shol"] = right, shells.mirrored(left)
    return out


# ---- helmets: closed on all sides, for the game takes the head away under them ---------------------------------------------------------
class Helm(NamedTuple):
    words: str
    rows: tuple  # (height from the joint of the head, half its width, half its depth), from below
    point: float  # how far the visor stands out in front
    cover: str = "main"
    slit: float = 0.112  # how high the eyes are
    more: str = ""


HELMS = {
    "knight": Helm(r"visor(?:ed)?|knight\w*|sallet|armet|closed?", ((-0.095, 0.125, 0.135), (-0.06, 0.1, 0.118), (-0.01, 0.104, 0.125), (0.05, 0.112, 0.134), (0.1, 0.116, 0.14), (0.15, 0.116, 0.14), (0.2, 0.104, 0.128), (0.24, 0.074, 0.096), (0.262, 0.03, 0.045)), 0.05),
    "great": Helm(r"great ?helm\w*|bucket|barrel|crusader\w*|templar\w*|flat", ((-0.1, 0.118, 0.135), (-0.05, 0.114, 0.134), (0.03, 0.116, 0.138), (0.1, 0.118, 0.14), (0.17, 0.115, 0.136), (0.225, 0.104, 0.124), (0.235, 0.08, 0.098), (0.24, 0.03, 0.04)), 0.02),
    "mask": Helm(r"masks?|hooded|hood|cowl", ((-0.1, 0.13, 0.13), (-0.05, 0.1, 0.112), (0.0, 0.1, 0.12), (0.06, 0.108, 0.13), (0.12, 0.114, 0.138), (0.17, 0.112, 0.138), (0.215, 0.096, 0.122), (0.25, 0.066, 0.09), (0.268, 0.026, 0.04)), 0.012, "second"),
}
HELM_EXTRAS = {"plume": r"plumes?|plumed|feather(?:s|ed)? crest", "crest": r"crest(?:ed)?|comb|mohawk", "horns": r"horns?|horned", "wings": r"wings?|winged"}


def helmet(look, form="knight", extras=(), big=1.0):
    """[(Grid, Relief, what shines)] around the joint of the head"""
    kind, sides = HELMS[form], 18
    zone = kind.cover if KINDS[look.kind].ac > 3 or form == "mask" else "second"
    name, cover = look.cover(zone)
    if name in ("chain", "studded") or name == "cloth" and form != "mask":
        name, cover = "plate", COVERS["plate"]
    dye = cover.dye
    rows = []
    for z, a, b in kind.rows:
        row = []
        for n in range(sides):
            u = n / sides
            x, y = shells.way(u)
            out = kind.point * hill(u, 0.5, 0.075) * hill(z / 0.35, (kind.slit - 0.045) / 0.35, 0.28)
            row.append((x * a * big, (y * (b + out) + 0.008) * big, z * big))
        rows.append(row)
    top = rows[-1]
    middle = tuple(sum(p[k] for p in top) / sides for k in range(3))
    bottom = rows[0]
    under = tuple(sum(p[k] for p in bottom) / sides for k in (0, 1)) + (bottom[0][2],)
    grid = shells.Grid([[tuple(m + (p - m) * 0.15 for p, m in zip(q, under)) for q in bottom], *rows, [middle] * sides])
    r = Relief(256, 256, grid.real, dye, cover.tone, cover.gloss, seed=look.seed)
    cover.paint(r, r.band(0, 1))
    v_of = lambda z: next((grid.v[k + 1] + (grid.v[k + 2] - grid.v[k + 1]) * (z - a[0]) / (b[0] - a[0]) for k, (a, b) in enumerate(zip(kind.rows, kind.rows[1:])) if a[0] <= z <= b[0]), 0.5)
    a, m, trim, metal = (lambda x: x / r.real[0]), (lambda x: x / r.real[1]), EDGE[dye], dye.startswith("metal")
    eyes = v_of(kind.slit)
    r.shade(r.band(0, grid.v[1]), -80)
    r.put(r.band(grid.v[1], grid.v[1] + m(0.014)), trim, 50, 0.003, 128, 1.0 if metal else 0.1)
    if metal:  # the visor: its edge, a slit, breaths
        r.put(r.area([(0.27, eyes - m(0.03)), (0.33, eyes + m(0.036)), (0.67, eyes + m(0.036)), (0.73, eyes - m(0.03)), (0.66, v_of(-0.03)), (0.34, v_of(-0.03))]), None, 34, 0.004, None, None, 1.0)
        r.put(r.line([(0.27, eyes - m(0.03)), (0.33, eyes + m(0.036)), (0.67, eyes + m(0.036)), (0.73, eyes - m(0.03)), (0.66, v_of(-0.03)), (0.34, v_of(-0.03))], 0.007, True), trim, 40, 0.002, 130, 1.0)
        r.put(r.line([(0.36, eyes + m(0.004)), (0.485, eyes - m(0.004))], (0.009, 0.013)), None, -120, 0.001, 8, 0.0, 0)
        r.put(r.line([(0.64, eyes + m(0.004)), (0.515, eyes - m(0.004))], (0.009, 0.013)), None, -120, 0.001, 8, 0.0, 0)
        r.put(r.rounds([(0.5 + s * a(0.03 + 0.013 * n), eyes - m(0.045 + 0.016 * k)) for s in (-1, 1) for n in range(3) for k in range(3 if form == "knight" else 4)], 0.0032), None, -120, 0.001, 10, 0.0, 0)
        r.put(r.rounds([(u, eyes - m(0.006)) for u in (0.255, 0.745)], 0.011), "metal2", 70, 0.004, 140, 1.0)
        r.put(r.line([(0.5, eyes + m(0.036)), (0.5, 0.97)], 0.012), trim, 45, 0.004, 128, 1.0)
        r.put(r.line([(0.0, 0.2), (0.0, 0.97)], 0.012), trim, 45, 0.004, 128, 1.0)
        if form == "great":
            r.put(r.line([(0.5, eyes + m(0.05)), (0.5, v_of(-0.08))], 0.016), trim, 45, 0.004, 128, 1.0)
            r.put(r.line([(0.34, eyes + m(0.022)), (0.66, eyes + m(0.022))], 0.008), trim, 45, 0.003, 128, 1.0)
        if KINDS[look.kind].rivets:
            r.put(r.rounds([((n + 0.5) / 22, grid.v[1] + m(0.026)) for n in range(22)], 0.0035), "metal2", 60, 0.002, 150, 1.0)
    else:  # a hood with a mask over the face
        r.put(r.area([(0.4, eyes + m(0.028)), (0.5, eyes + m(0.036)), (0.6, eyes + m(0.028)), (0.61, eyes - m(0.02)), (0.5, eyes - m(0.03)), (0.39, eyes - m(0.02))]), None, -80, 0.004, 26, 0.0, 0)
        r.put(r.area([(0.33, eyes - m(0.012)), (0.5, eyes - m(0.02)), (0.67, eyes - m(0.012)), (0.64, v_of(-0.06)), (0.36, v_of(-0.06))]), trim, 50, 0.005, 116, 0.1, 1.0)
        r.put(r.rounds([(0.5 + s * a(0.03), eyes + m(0.002)) for s in (-1, 1)], 0.0065), None, 60, 0.002, 150, 0.6, 0)
        stitched(r, [(0.36 + n * 0.012, eyes - m(0.028), 0.36 + n * 0.012 + 0.007) for n in range(23)])
        r.put(r.line([(0.38, eyes - m(0.03)), (0.36, eyes + m(0.04)), (0.43, eyes + m(0.09)), (0.57, eyes + m(0.09)), (0.64, eyes + m(0.04)), (0.62, eyes - m(0.03))], 0.012), None, 45, 0.005, None, None, 1.0)
    shine = carved(r, look, [(eyes + m(0.052), eyes + m(0.076), 0.02, 0.44), (eyes + m(0.052), eyes + m(0.076), 0.56, 0.98)]) if metal else None
    if "chest" in look.signs and metal:
        sign(r, look.signs["chest"][0], 0.5, eyes + m(0.07), 0.026, look.signs["chest"][1])
    layers = [(grid, r, shine)]
    high = kind.rows[-1][0]
    if "crest" in extras or "plume" in extras:
        soft_ = "plume" in extras
        size = 0.075 if soft_ else 0.045
        arc = [(math.radians(a), size * math.sin(math.pi * min(1, (k + 0.6) / 9)) ** 0.6) for k, a in enumerate(range(-35, 146, 20))]
        spots = [[(t, (0.012 + (0.13 + h * lift) * -math.sin(q - 0.3) * 1.0) * big, (0.12 + (0.135 + h * lift) * math.cos(q - 0.3)) * big) for q, h in arc] for t, lift in ((0.012 * big, 0.0), (0.009 * big, 0.8), (0.0, 1.0), (-0.009 * big, 0.8), (-0.012 * big, 0.0))]
        fan = shells.Grid(spots, False)
        c = Relief(128, 64, fan.real, "cloth2" if soft_ else "metal2", 122, 0.0 if soft_ else 1.0)
        (COVERS["fur"] if soft_ else COVERS["plate"]).paint(c, c.band(0, 1))
        layers.append((fan, c, None))
    if "horns" in extras:
        layers.append(([shells.cone((s * 0.104 * big, 0.02 * big, 0.17 * big), (s * 0.2 * big, 0.05 * big, 0.36 * big), 0.026 * big, 8, (s * 0.035 * big, 0.0, -0.02 * big), 6) for s in (-1, 1)], thorn_paint(), None))
    if "wings" in extras:  # on the temples: up, back, and away from the head
        layers.append(wings(lambda s, up, back: (s * (0.12 + 0.055 * up ** 1.5 + 0.03 * back) * big, (0.05 - 0.25 * back) * big, (0.105 + 0.3 * up) * big), 0.14 * big))
    return layers


# ---- what a set has besides: only their icons are seen ----------------------------------------------------------------------------------
def ring_item(look, sign_=None):
    """A finger ring, lying as its icon shows it"""
    rows = []
    for n in range(25):
        a = TAU * n / 24
        rows.append([((0.009 + 0.0022 * x) * math.cos(a), 0.0022 * y * 1.3, (0.009 + 0.0022 * x) * math.sin(a)) for x, y in (shells.way(k / 8) for k in range(8))])
    band = shells.Grid(rows)
    r = Relief(64, 64, band.real, "metal2", 120, 1.0)
    polished(r, r.band(0, 1))
    gem = Relief(64, 64, (0.012, 0.012), "cloth2", 128, 0.9)
    gem.put(gem.area(star(6, 0.45, 0.4, 90, (0.5, 0.5))), None, 80, 0.0016, 150)
    stone = shells.Grid([[(x * far, y * far, z) for x, y in (shells.way(k / 8) for k in range(8))] for z, far in ((0.0098, 0.003), (0.0125, 0.0066), (0.0148, 0.005), (0.0154, 0.0001))])
    return [(band, r, None), (stone, gem, None)]


def small_things(body, look):
    """{"boots", "gloves", "belt": layers}: the pieces of the suit as things of their own"""
    look = look._replace(extras=look.extras - {"spikes"})
    way = [p - q for p, q in zip(body.joints["rfoot_g"], body.joints["rshin_g"])]
    foot = [(shells.moved(grid, way), *more) for grid, *more in with_more("foot", limb("foot")(body, look), body, look)]
    return {"boots": [*with_more("shin", limb("shin")(body, look), body, look), *foot], "gloves": hand(body, look), "belt": with_more("belt", belt(body, look), body, look)}
