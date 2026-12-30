"""What grows: trees of several kinds and a hedge, in the way of recipes.py. A trunk and its boughs are bodies as everything else; the leaves are pictures of the game with gaps between them (shapebox.Leaves),
on small surfaces that stand every way, as the game makes its own trees. One more kind is one more entry"""
import math
import random

import glb
import paintbox
from recipes import shape
from shapebox import Leaves

paintbox.MORE.append(paintbox.Paints((paintbox.Material(r"birch bark", "trm02_bark04", "wood", None, 1.0, "", 1.6, True), paintbox.Material(r"tree bark", "ttf02_bark21", "wood", None, 1.25, "", 1.8, True),
                                      paintbox.Material(r"fir bark", "ttf02_bark02", "wood", None, 1.2, "", 1.6, True), paintbox.Material(r"hedge leaves", "tcm02_treefol01", "earth", (58, 74, 30), 1.4, "", 1.1, True))))
GREEN, FRESH, SILVER, TWIG, NEEDLES, FALL, BLOOM, HANGING = (Leaves("ttf02_treefol03", 1.0, (72, 86, 40)), Leaves("ttf02_treefol03", 1.0, (74, 98, 44)), Leaves("tcm02_treefol05", 1.05, (122, 150, 74)), Leaves("tcm02_treefol03", 1.2), Leaves("ttf02_treefol05", 1.35),
                                                             Leaves("ttf02_treefol07", 1.25), Leaves("tts01_treefol02", 1.0, (226, 170, 186)), Leaves("tts01_ivy01", 1.0, (86, 102, 52), (0.0, 0.3, 1.0, 1.0)))
NOT = r"(?![\w-]| ?(?:houses?|trunks?|stumps?|branch(?:es)?|tops?|roots?|bark|spirits?|folk|maz(?:e|es)|witch(?:es)?|knights?|wizards?)\b)"  # "a tree house" is a house
ALONE = r"(?= (?:with|without|in|of|that|which|and|by|on|at|for|from|about|\d)\b|[^\w-]*$| \d)"  # "a willow basket" is a basket, "a willow" and "a willow 5 m high" a tree


def add(a, b, much=1.0):
    return tuple(p + q * much for p, q in zip(a, b))


def side_of(way, turn):
    """A direction across another one, turned around it"""
    a = glb.unit((way[1], -way[0], 0.0)) if abs(way[2]) < 0.95 * math.sqrt(sum(v * v for v in way)) else (1.0, 0.0, 0.0)
    way = glb.unit(way)
    b = (way[1] * a[2] - way[2] * a[1], way[2] * a[0] - way[0] * a[2], way[0] * a[1] - way[1] * a[0])
    return add(tuple(v * math.cos(turn) for v in a), b, math.sin(turn))


def leaves_of(b, usual, blossom=False, much=0.72):
    """In the color that somebody wants: "a tree with red leaves", which is never as loud as a cloth of that color. blossom: those that bloom -> None if nobody spoke of any"""
    name = b.trim.stuff.name if b.trim is not None and b.trim.stuff.name != b.main.stuff.name else ""
    if name.endswith(" blossom"):
        return BLOOM._replace(color=paintbox.color_in(name)[0])
    if blossom or not name:
        return None if blossom else usual
    own = usual.color or (52, 78, 40)
    return usual._replace(color=tuple(round(much * v + (0.85 - much) * w) for v, w in zip(paintbox.color_in(name)[0] or b.trim.stuff.mean, own)))


def limb(b, points, thick, sides=8, flare=None):
    """Wood along points, one piece without a joint. thick: across it at each point; flare(k, turn): how much wider it is there, for the roots"""
    long = [0.0]
    for p, q in zip(points, points[1:]):
        long.append(long[-1] + math.dist(p, q))
    around = math.pi * max(thick)
    field, rows, side = b.field(around, min(long[-1], 2.6), b.main, True), [], None
    for k, p in enumerate(points):
        way = glb.unit(add(points[min(k + 1, len(points) - 1)], points[max(k - 1, 0)], -1.0))
        side = side_of(way, 0.0) if side is None else glb.unit(add(side, way, -sum(u * v for u, v in zip(side, way))))
        up = (way[1] * side[2] - way[2] * side[1], way[2] * side[0] - way[0] * side[2], way[0] * side[1] - way[1] * side[0])
        row = []
        for n in range(sides + 1):
            t = 2 * math.pi * (n % sides) / sides
            out = add(tuple(v * math.cos(t) for v in side), up, math.sin(t))
            row.append((add(p, out, thick[k] / 2 * (flare(k, t) if flare else 1.0)), out))
        rows.append(row)
    for k in range(len(points) - 1):
        low = long[k] % 2.6 if long[k] % 2.6 + long[k + 1] - long[k] <= 2.6 else 0.0
        high = low + min(long[k + 1] - long[k], 2.6)
        for n in range(sides):
            u, v = around * n / sides, around * (n + 1) / sides
            b.quad(field, [(*rows[k][n], (u, low)), (*rows[k][n + 1], (v, low)), (*rows[k + 1][n + 1], (v, high)), (*rows[k + 1][n], (u, high))])


def trunk(b, points, thick, chance, roots=5, end=0.36):
    """points: its middle from the ground to the top; thick: how thick it is above its roots, which are a part of it"""
    way, smooth = chance.uniform(0, 6.28), [points[0], add(points[0], add(points[1], points[0], -1.0), 0.25), add(points[0], add(points[1], points[0], -1.0), 0.6), *points[1:]]
    far = [math.dist(smooth[0], p) / math.dist(smooth[0], smooth[-1]) for p in smooth]
    spread = (1.35, 0.55, 0.16)
    limb(b, smooth, [thick * (1 - (1 - end) * t) for t in far], 14, lambda k, t: 1 + (spread[k] * (0.35 + 0.65 * abs(math.cos(roots / 2 * t + way)) ** 1.6) if k < len(spread) else 0))


def boughs(b, start, way, long, thick, chance, levels, rise=0.25, wide=0.9):
    """A bough that parts again and again -> the ends of the last ones, with their directions"""
    way = glb.unit(way)
    middle = add(add(start, way, 0.5 * long), (chance.uniform(-1, 1), chance.uniform(-1, 1), chance.uniform(0, 1)), 0.09 * long)
    end = add(start, way, long)
    with b.put(name="boughs"):  # nobody bumps into them: modelbox.GIVES_WAY
        limb(b, [add(start, way, -0.4 * thick), middle, end], [thick * 1.15, thick * 0.85, thick * (0.62 if levels else 0.25)], 6 if levels else 4)
    if not levels:
        return [(end, way), (middle, way)]
    out, turn = [], chance.uniform(0, 6.28)
    for k in range(3 if levels > 1 else 2):
        aside = side_of(way, turn + 2 * math.pi * k / (3 if levels > 1 else 2))
        out += boughs(b, add(start, way, long * (0.98 - 0.12 * k)), add(add(way, aside, wide * chance.uniform(0.6, 1.0)), (0, 0, 1), rise), long * chance.uniform(0.55, 0.72), thick * 0.6, chance, levels - 1, rise, wide)
    return out


def tuft(b, leaves, spot, size, chance, middle, many=2, flat=0.75):
    """Leaves around one place: surfaces across each other. middle: of the crown, away from which they look"""
    out = glb.unit(add(spot, middle, -1.0))
    for k in range(many):
        lean = glb.unit(add(add(out, (chance.uniform(-1, 1), chance.uniform(-1, 1), chance.uniform(-0.6, 1)), 0.9), (0, 0, 1), 0.2))
        across = side_of(lean, chance.uniform(0, 6.28))
        up = (lean[1] * across[2] - lean[2] * across[1], lean[2] * across[0] - lean[0] * across[2], lean[0] * across[1] - lean[1] * across[0])
        s, at = size * chance.uniform(0.8, 1.15) / 2, add(spot, (chance.uniform(-1, 1), chance.uniform(-1, 1), chance.uniform(-1, 1) * flat), 0.16 * size)
        b.leaf(leaves, [add(add(at, across, x * s), up, y * s) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], out)


def crown(b, w, d, h, leaves, chance, *, foot, thick, first=5, levels=2, size=0.26, many=2, rise=0.25, more=40, lean=0.05, low=0.0):
    """A tree with a round head. foot: where its boughs begin, against its height; more: tufts on the outside, so that it is full"""
    top = (chance.uniform(-lean, lean) * w, chance.uniform(-lean, lean) * d, 0.72 * h)
    points = [(top[0] * t ** 1.5, top[1] * t ** 1.5, top[2] * t) for t in (0, 0.18, 0.4, 0.62, 0.82, 1.0)]
    trunk(b, points, thick, chance)
    middle, ends = (0.0, 0.0, (foot + 1) / 2 * h), []
    radius = (0.5 * w - 0.42 * size * w, 0.5 * d - 0.42 * size * w, (1 - foot) / 2 * h * 0.86)
    for k in range(first):
        t, a = foot + (0.66 - foot) * k / max(1, first - 1), 2.4 * k + chance.uniform(-0.3, 0.3)
        start = tuple(p * (t / 0.72) ** 1.5 for p in top[:2]) + (t * h,)
        ends += boughs(b, start, (math.cos(a), math.sin(a) * d / w, 0.35 + 0.5 * k / first), 0.25 * w * (1 - 0.35 * k / first), thick * 0.42, chance, levels, rise)
    into = lambda p: tuple(m + (v - m) * min(1.0, 1 / max(1e-6, math.sqrt(sum(((q - n) / r) ** 2 for q, n, r in zip(p, middle, radius))))) for v, m in zip(p, middle))  # nothing grows beyond the size it has
    spots = [into(end) for end, _ in ends]
    for k in range(more):  # evenly over the outside
        z = 1 - (2 - low) * (k + 0.5) / more
        a, r = 2.39996 * k, math.sqrt(max(0.0, 1 - z * z))
        spots.append(tuple(m + v * q * chance.uniform(0.82, 1.0) for m, v, q in zip(middle, (r * math.cos(a), r * math.sin(a), z), radius)))
    for spot in spots:
        tuft(b, leaves, spot, size * w, chance, middle, many)
    return middle, radius


@shape("tree", rf"(?<!coat )(?<!hat )(?<!shoe )(?<!family )(?<!palm )(?:(?:oak|elm|beech|ash|maple|chestnut|linden|lime|walnut|leafy|shady|green|summer|broad ?leaf(?:ed)?) )?trees?{NOT}|(?:oak|elm|beech|maple|linden)(?:e?s)?{ALONE}", (8.5, 8.5, 9.0), "tree bark", "", "", "nature", top=None)
def tree(b, w, d, h):
    crown(b, w, d, h, leaves_of(b, GREEN), random.Random(4), foot=0.26, thick=0.1 * w, first=6, size=0.27, more=46)


@shape("autumn tree", rf"(?:autumn(?:al)?|fall|golden) (?:(?:oak|birch|maple) )?trees?{NOT}|trees? in (?:the )?(?:autumn|fall)", (8.0, 8.0, 8.6), "tree bark", "", "", "nature", top=None)
def autumn_tree(b, w, d, h):
    crown(b, w, d, h, leaves_of(b, FALL), random.Random(9), foot=0.26, thick=0.09 * w, first=6, size=0.26, more=36)


@shape("birch tree", rf"(?:birch|aspen|poplar) ?trees?{NOT}|(?:birch(?:es)?|aspens?|poplars?){ALONE}", (4.6, 4.6, 9.5), "birch bark", "", "", "nature", top=None)
def birch(b, w, d, h):
    crown(b, w, d, h, leaves_of(b, SILVER), random.Random(3), foot=0.3, thick=0.062 * w, first=9, levels=1, size=0.33, rise=0.1, more=44, lean=0.06)


@shape("apple tree", rf"(?:apple|fruit|pear|plum|orange|cherry|peach|olive) ?trees?{NOT}", (5.2, 5.2, 4.8), "tree bark", "", "", "nature", top=None)
def apple_tree(b, w, d, h):
    chance = random.Random(6)
    middle, radius = crown(b, w, d, h, leaves_of(b, FRESH), chance, foot=0.3, thick=0.085 * w, first=5, size=0.29, more=36)
    red = b.look("bright red silk")
    for k in range(30):
        z = 0.7 - 1.5 * (k + 0.5) / 30
        a, r = 2.39996 * k + 0.7, math.sqrt(1 - z * z)
        with b.put(name="boughs"):
            b.ball(0.075, red, tuple(m + v * q * 1.13 for m, v, q in zip(middle, (r * math.cos(a), r * math.sin(a), z), radius)), sides=6)


@shape("blossom tree", rf"(?:blossom(?:ing)?|bloss?oms|blooming|flowering|spring|cherry blossom) trees?{NOT}|trees? in (?:full )?(?:bloom|blossom|spring)", (5.6, 5.6, 5.4), "tree bark", "", "", "nature", top=None)
def blossom_tree(b, w, d, h):
    crown(b, w, d, h, leaves_of(b, BLOOM), random.Random(12), foot=0.3, thick=0.08 * w, first=5, size=0.28, more=64)


@shape("willow tree", rf"(?:weeping )?willow ?trees?{NOT}|(?:weeping )?willows?{ALONE}", (8.4, 8.4, 7.4), "tree bark", "", "", "nature", top=None)
def willow(b, w, d, h):
    """Its twigs hang down to the ground all around"""
    chance, leaves = random.Random(8), leaves_of(b, HANGING)
    middle, radius = crown(b, w * 0.78, d * 0.78, h, leaves_of(b, FRESH), chance, foot=0.36, thick=0.11 * w, first=6, levels=1, size=0.27, rise=0.3, more=26, low=0.9)
    for ring, many, top, end in ((0.49, 26, 0.6, 0.06), (0.41, 20, 0.76, 0.2), (0.28, 13, 0.88, 0.34)):
        for k in range(many):
            a = 2 * math.pi * (k + chance.uniform(-0.3, 0.3)) / many
            out, wide, high, low = (math.cos(a), math.sin(a)), 0.19 * w * chance.uniform(0.8, 1.2), h * top * chance.uniform(0.94, 1.08), h * max(0.03, end + chance.uniform(-0.03, 0.12))
            far = lambda r: (out[0] * r * w, out[1] * r * d)
            yaw = a + chance.uniform(-0.5, 0.5)  # not one of them stands just as its neighbor
            across = (-math.sin(yaw) * wide / 2, math.cos(yaw) * wide / 2)
            spots = [((x - across[0] * s, y - across[1] * s, z)) for (x, y), z in ((far(ring), low), (far(ring * 0.98), low + 0.7 * (high - low)), (far(ring * 0.86), low + 0.9 * (high - low)), (far(ring * 0.62), high)) for s in (1, -1)]
            for n, part in ((0, (0.0, 0.6)), (2, (0.6, 0.8)), (4, (0.8, 1.0))):
                b.leaf(leaves, [spots[n], spots[n + 1], spots[n + 3], spots[n + 2]], (out[0], out[1], 0.35), part)


@shape("fir tree", rf"(?:fir|pine|spruce|conifer|evergreen|larch|cedar|yew|christmas|yule|needle) ?trees?{NOT}|(?:firs?|spruces?|conifers?|evergreens?|larch(?:es)?|pines?){ALONE}", (4.4, 4.4, 9.5), "fir bark", "", "", "nature", top=None)
def fir(b, w, d, h):
    chance, leaves = random.Random(5), leaves_of(b, NEEDLES, much=0.32)
    trunk(b, [(0, 0, 0), (0, 0, 0.3 * h), (0, 0, 0.6 * h), (0, 0, 0.8 * h), (0, 0, 0.97 * h)], 0.075 * w, chance, 4)
    rows = 17
    for k in range(rows):
        t = k / (rows - 1)
        z, long, many = h * (0.13 + 0.8 * t ** 0.92), 0.53 * w * (1 - t) ** 0.85 + 0.07 * w, round(9 - 4 * t)
        for n in range(many):
            a = 2 * math.pi * (n + 0.5 * (k % 2) + chance.uniform(-0.12, 0.12)) / many
            far, drop = long * chance.uniform(0.88, 1.08), (0.42 - 0.5 * t) * long
            start, end = (0, 0, z + 0.05 * h * (1 - t)), (far * math.cos(a), far * math.sin(a) * d / w, z - drop)
            for roll in (0.35, -0.35) if t < 0.85 else (1.2, 0.0):  # each twig stands on two surfaces, so that one sees it from the side, too
                half = 0.36 * long + 0.06 * w
                side = (-math.sin(a) * math.cos(roll) * half, math.cos(a) * math.cos(roll) * half, math.sin(roll) * half)
                mid = add(tuple((p + q) / 2 for p, q in zip(start, end)), (0, 0, 0.09 * long))
                b.leaf(leaves, [start, add(mid, side, -1.0), end, add(mid, side)], (0.6 * math.cos(a), 0.6 * math.sin(a), 0.8))
    for n in range(3):  # its tip
        a = math.pi * n / 3
        side = (0.09 * w * math.cos(a), 0.09 * w * math.sin(a), 0)
        b.leaf(leaves, [(0, 0, 0.88 * h), add((0, 0, 0.94 * h), side, -1.0), (0, 0, h), add((0, 0, 0.94 * h), side)], (0, 0, 1))


@shape("bare tree", rf"(?:dead|bare|leafless|withered|dry|gnarled|winter|burnt|charred|hanging|gallows) (?:(?:oak|birch|willow) )?trees?{NOT}|trees? (?:without|with no) leaves", (6.4, 6.4, 7.2), "tree bark", "", "", "nature", top=None)
def bare_tree(b, w, d, h):
    chance = random.Random(2)
    points = [(0, 0, 0), (0.03 * w, 0.01 * w, 0.14 * h), (-0.02 * w, 0.03 * w, 0.3 * h), (0.03 * w, 0.0, 0.46 * h), (0.0, -0.03 * w, 0.6 * h)]
    trunk(b, points, 0.105 * w, chance, 6)
    for k in range(6):
        t, a = 0.3 + 0.3 * k / 5, 2.4 * k
        boughs(b, (0, 0, t * h), (math.cos(a), math.sin(a) * d / w, 0.55 + 0.6 * k / 5), 0.24 * h * (1 - 0.3 * k / 5), 0.045 * w, chance, 3, 0.15, 0.8)


@shape("hedge", r"(?:box |garden |green |trimmed |clipped |tall |low |leafy )?hedge(?:s|rows?)?(?! ?(?:maz(?:e|es)|hogs?|knights?|witch|wizards?|mages?)\b)", (3.0, 0.8, 1.5), "hedge leaves", "", "", "nature", top=None, free=True)
def hedge(b, w, d, h):
    """Cut straight, but leaves stick out of it everywhere"""
    chance, bloom = random.Random(1), leaves_of(b, GREEN, True)
    leaves = GREEN if bloom else leaves_of(b, GREEN)
    look = b.main if leaves is GREEN else b.look("hedge leaves", stuff=paintbox.stuff(b.trim.stuff.name.replace("leaves", "hedge leaves")))
    with b.rough(0.05, 0.4, 3, floor=0.0):
        b.block(w - 0.12, d - 0.14, h - 0.08, look, edge=0.05, without=("bottom",))
    size = min(0.55, 0.5 * h, 0.8 * d)
    across, up = max(3, round(w / (0.55 * size))), max(2, round(h / (0.55 * size)))
    for s in (-1, 1):
        for i in range(across):
            for k in range(up):
                flush(b, leaves, ((i + 0.5 + chance.uniform(-0.3, 0.3)) / across * (w - size) - (w - size) / 2, s * (d / 2 - 0.05), size / 2 + (k + chance.uniform(0.1, 0.9)) / up * (h - size)), (0, s, 0.25), size, chance, bloom)
    for i in range(across):
        for k in range(max(1, round(d / (0.6 * size)))):
            flush(b, leaves, ((i + chance.random()) / across * (w - size) - (w - size) / 2, (k + 0.5) / max(1, round(d / (0.6 * size))) * d * 0.8 - 0.4 * d, h - 0.05), (0, 0, 1), size, chance, bloom)
    for s in (-1, 1):
        for k in range(up):
            flush(b, leaves, (s * (w / 2 - 0.05), chance.uniform(-0.2, 0.2) * d, size / 2 + (k + 0.5) / up * (h - size)), (s, 0, 0.25), size, chance, bloom)


def flush(b, leaves, spot, way, size, chance, bloom=None):
    """A few leaves that lie nearly flat on a surface, and here and there something that blooms"""
    if bloom and chance.random() < 0.5:
        flush(b, bloom, add(spot, way, 0.03), way, 0.6 * size, chance)
    lean = glb.unit(add(glb.unit(way), (chance.uniform(-1, 1), chance.uniform(-1, 1), chance.uniform(-1, 1)), 0.32))
    across = side_of(lean, chance.uniform(0, 6.28))
    up = (lean[1] * across[2] - lean[2] * across[1], lean[2] * across[0] - lean[0] * across[2], lean[0] * across[1] - lean[1] * across[0])
    b.leaf(leaves, [add(add(spot, across, x * size / 2), up, y * size / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], way)
