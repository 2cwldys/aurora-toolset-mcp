"""What stands around a farm, a village square and a workshop, in the way of recipes.py: gallows, a pillory, a watchtower, a dovecote, a chicken coop, a pen and a pigsty, an outhouse, a covered wagon, a wheelbarrow,
a raft, a hitching post, a clothesline, a sundial, a loom, a spinning wheel, a butter churn, bellows, a sealed letter, towels and a stuffed crocodile"""
import math
import random

from handy import skin
from recipes import corners, gable, shape, wheel


def planks(b, w, d, z, thick, look, across=False, gap=0.012, wide=0.2):
    """A floor of boards, each of them a little other than its neighbor. across: they lie along y"""
    long, other = (w, d) if across else (d, w)
    many, chance = max(2, round(long / wide)), random.Random(round(100 * (w + d)))
    each = long / many
    for n in range(many):
        at, off = (n + 0.5) * each - long / 2, chance.uniform(-0.006, 0.006)
        size, spot = ((each - gap, other), (at, 0, z + off)) if across else ((other, each - gap), (0, at, z + off))
        b.block(*size, thick, look, spot, edge=0.008)


def rope(b, a, c, sag, thick, look=None, many=10):
    """A rope from a to c that hangs through by so many meters"""
    spot = lambda t: tuple(p + (q - p) * t for p, q in zip(a, c))
    b.rod([(*spot(n / many)[:2], spot(n / many)[2] - sag * 4 * n / many * (1 - n / many)) for n in range(many + 1)], thick, look or b.look("burlap"), sides=5)


# ---- the law ----
@shape("gallows", r"(?:hanging |old |wooden )*(?:gallows|gibbets?|hanging trees?)", (2.6, 2.4, 4.0), "old oak", "dark oak", "", "structures", top=None)
def gallows(b, w, d, h):
    """A platform with a trapdoor and steps, and above it the beam with the noose"""
    floor, rope_, post = 0.28 * h, b.look("burlap"), 0.17
    planks(b, 0.98 * w, 0.72 * d, floor - 0.06, 0.06, b.plain)
    with b.put((0, 0.0, 0)):
        for x, y in corners(0.9 * w, 0.62 * d):
            b.block(0.13, 0.13, floor - 0.06, b.trim, (x, y, 0), without=("bottom", "top"))
        for s in (-1, 1):
            b.beam((-0.43 * w, s * 0.31 * d, 0.06), (0.43 * w, s * 0.31 * d, floor - 0.1), 0.07, 0.05, b.trim)
            b.block(0.96 * w, 0.06, 0.13, b.trim, (0, s * 0.345 * d, floor - 0.19))
    for x in (-0.36 * w, 0.1 * w - 0.32, 0.1 * w + 0.32, 0.42 * w):  # what the boards lie on
        b.block(0.08, 0.7 * d, 0.1, b.trim, (x, 0, floor - 0.158))
    b.plate([(-0.3, 0), (0.3, 0), (0.3, 0.012), (-0.3, 0.012)], 0.62, b.look("jet"), (0.1 * w, -0.02 * d, floor + 0.001))
    for s in (-1, 1):  # two flaps, a little lower than their frame
        b.block(0.27, 0.56, 0.02, b.trim, (0.1 * w + s * 0.142, -0.02 * d, floor + 0.002), edge=0.004)
        b.block(0.05, 0.14, 0.012, b.look("black metal"), (0.1 * w + s * 0.25, -0.02 * d, floor + 0.022))
    left, top = -0.4 * w, h - 0.1
    b.block(post, post, h, b.plain, (left, 0.02 * d, 0), without=("bottom",))
    b.beam((left - 0.16, 0.02 * d, top - 0.07), (0.28 * w, 0.02 * d, top - 0.07), 0.15, 0.15, b.plain)
    b.beam((left, 0.02 * d, top - 0.85), (left + 0.75, 0.02 * d, top - 0.1), 0.1, 0.1, b.trim)
    x, y = 0.1 * w, 0.02 * d
    for n in range(3):
        b.ring(0.105, 0.03, rope_, (x + (n - 1) * 0.032, y, top - 0.07), (0, 90, 0), many=14, sides=5)
    loop = floor + 1.55
    b.rod([(x, y, top - 0.16), (x + 0.004, y, loop + 0.19)], 0.03, rope_, sides=6)
    for n in range(7):  # the knot
        b.ring(0.032, 0.026, rope_, (x, y, loop + 0.2 + n * 0.029), many=9, sides=5)
    b.rod([(x + 0.13 * math.sin(a) * (1 - 0.35 * max(0, math.cos(a))), y, loop + 0.04 + 0.17 * math.cos(a)) for a in (2 * math.pi * n / 16 for n in range(16))], 0.03, rope_, closed=True, sides=6)
    steps = 5
    for n in range(steps):  # in front of it, at the right
        z, far = floor * (n + 1) / (steps + 1), -0.36 * d - 0.19 * (steps - n) * d / 2.4 + 0.1
        b.block(0.7, 0.24, 0.05, b.plain, (0.28 * w, far, z - 0.05))
    for s in (-1, 1):
        b.beam((0.28 * w + s * 0.33, -0.36 * d - 0.19 * steps * d / 2.4, 0.0), (0.28 * w + s * 0.33, -0.345 * d, floor - 0.06), 0.05, 0.16, b.trim)


@shape("pillory", r"(?:wooden |old )*(?:pillor(?:y|ies)|stocks)", (1.3, 0.9, 1.75), "old oak", "black metal", "", "structures", top=None)
def pillory(b, w, d, h):
    """Two boards with a hole for the head and two for the hands"""
    planks(b, 0.98 * w, d, 0.1, 0.05, b.plain)
    for s in (-1, 1):
        b.block(0.1, d * 0.96, 0.1, b.plain, (s * 0.36 * w, 0, 0), without=("bottom",))
        b.block(0.11, 0.13, h - 0.15, b.plain, (s * 0.42 * w, 0.12 * d, 0.15))
        b.tapered((0.13, 0.15), (0.0, 0.0), 0.06, b.trim, (s * 0.42 * w, 0.12 * d, h - 0.001), bottom=b.trim)
        b.beam((s * 0.42 * w, 0.44 * d, 0.14), (s * 0.42 * w, 0.14 * d, 0.5 * h), 0.07, 0.07, b.plain)
    mid, high, dark = 0.76 * h, 0.17 * h, b.look("jet")
    wide = 0.84 * w - 0.11
    for z, name in ((mid - high, "low"), (mid + 0.006, "high")):
        b.block(wide, 0.075, high, b.plain, (0, 0.12 * d, z), edge=0.01)
    for x, r in ((0, 0.085), (-0.27 * w, 0.045), (0.27 * w, 0.045)):
        for s in (-1, 1):
            with b.put((x, 0.12 * d + s * 0.0385, mid), (90, 0, 0)):
                b.turned([(r, -0.002 * s), (0.0, -0.002 * s)], dark, sides=16, high=dark, low=dark)
                b.turned([(r + 0.012, -0.004), (r + 0.012, 0.004), (r - 0.004, 0.004), (r - 0.004, -0.004)], b.trim, sides=16)
    b.block(0.06, 0.1, 0.11, b.trim, (0.45 * wide, 0.12 * d, mid - 0.05), edge=0.006)  # hinge and lock
    b.block(0.1, 0.11, 0.12, b.trim, (-0.45 * wide, 0.12 * d, mid - 0.06), edge=0.01)
    b.ring(0.035, 0.014, b.trim, (-0.45 * wide, 0.12 * d - 0.07, mid - 0.08), (90, 0, 0), many=10, sides=5)


# ---- the farm ----
@shape("watchtower", r"(?:wooden |tall |old |guard |lookout |simple )*(?:watch ?towers?|look[- ]?out ?(?:towers?|posts?)|guard ?towers?)", (3.2, 3.2, 7.0), "old oak", "straw", "", "structures", top=None)
def watchtower(b, w, d, h):
    """Four legs that lean inward, a platform with a railing under a roof, and a ladder"""
    floor, wood, eaves = 0.56 * h, b.plain, 0.82 * h
    low, high = (0.88 * w, 0.88 * d), (0.62 * w, 0.62 * d)
    at = lambda sx, sy, z: (sx * (low[0] + (high[0] - low[0]) * z / floor) / 2, sy * (low[1] + (high[1] - low[1]) * z / floor) / 2, z)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        b.beam(at(sx, sy, 0), at(sx, sy, floor), 0.19, 0.19, wood)
        b.block(0.13, 0.13, eaves - floor + 0.05, wood, (sx * 0.4 * w, sy * 0.4 * d, floor))
    sides = (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))
    for n, (one, other) in enumerate(sides):
        for a, c in ((0.06, 0.46), (0.5, 0.92)):
            if n == 0 and a < 0.3:
                continue  # the ladder is there
            b.beam(at(*one, a * floor), at(*other, c * floor), 0.09, 0.06, wood)
            b.beam(at(*other, a * floor), at(*one, c * floor), 0.09, 0.06, wood)
        b.beam(at(*one, 0.48 * floor), at(*other, 0.48 * floor), 0.11, 0.09, wood)
    for s in (-1, 1):
        b.block(0.94 * w, 0.14, 0.16, wood, (0, s * 0.33 * d, floor - 0.16))
    planks(b, 0.94 * w, 0.94 * d, floor, 0.06, b.plain, across=True)
    rail = 0.95
    for s in (-1, 1):
        for z in (0.5, 1.0):
            b.block(0.86 * w, 0.07, 0.1, wood, (0, 0.42 * s * d, floor + z * rail - 0.05)) if s > 0 else None
            b.block(0.07, 0.86 * d, 0.1, wood, (0.42 * s * w, 0, floor + z * rail - 0.05))
        for n in range(7):  # boards below the rail
            b.block(0.115 * w, 0.035, 0.84 * rail, wood, (s * 0.39 * w, (n - 3) * 0.118 * d, floor + 0.07), (0, 0, 90), edge=0.006)
    for n in range(7):
        b.block(0.115 * w, 0.035, 0.84 * rail, wood, ((n - 3) * 0.118 * w, 0.39 * d, floor + 0.07), edge=0.006)
        if n not in (3, 4):
            b.block(0.115 * w, 0.035, 0.84 * rail, wood, ((n - 3) * 0.118 * w, -0.39 * d, floor + 0.07), edge=0.006)
    b.block(0.98 * w, 0.98 * d, 0.09, wood, (0, 0, eaves), edge=0.01)
    b.tapered((1.12 * w, 1.12 * d), (0.06, 0.06), h - eaves - 0.09, b.trim, (0, 0, eaves + 0.09), bottom=b.trim, top=b.trim)
    b.rod([(0, 0, h - 0.25), (0, 0, h)], 0.07, wood, sides=7)
    x, lean = 0.06 * w, (-0.5 * d - 0.28, -0.42 * d)
    for s in (-1, 1):
        b.beam((x + s * 0.24, lean[0], 0), (x + s * 0.24, lean[1], floor + 0.8), 0.07, 0.05, wood)
    for n in range(round(floor / 0.3) + 1):
        z = 0.22 + n * 0.3
        y = lean[0] + (lean[1] - lean[0]) * z / (floor + 0.8)
        b.rod([(x - 0.25, y, z), (x + 0.25, y, z)], 0.045, wood, sides=6)


@shape("dovecote", r"(?:dove|pigeon) ?(?:cotes?|houses?|lofts?|towers?)", (1.2, 1.2, 3.4), "white wood", "dark red roof tiles", "", "structures", top=None)
def dovecote(b, w, d, h):
    """A little house with eight sides on a post, a hole and a perch for each pair, and two doves"""
    wood, dark, white, low, high = b.look("old oak"), b.look("jet"), b.look("white porcelain"), 0.56 * h, 0.8 * h
    b.block(0.15, 0.15, low, wood, without=("bottom",))
    for a in range(4):
        x, y = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
        b.beam((0.05 * x, 0.05 * y, low - 0.5), (0.33 * w * x, 0.33 * d * y, low - 0.02), 0.06, 0.06, wood)
        b.beam((0.3 * w * x, 0.3 * d * y, 0.03), (0.04 * x, 0.04 * y, 0.45), 0.07, 0.07, wood)
    r, half = 0.36 * w, math.cos(math.pi / 8)
    b.turned([(1.28 * r, low), (1.28 * r, low + 0.05)], wood, sides=8, low=wood, high=wood, smooth=False)
    b.turned([(r, low + 0.05), (r, high)], b.main, sides=8, smooth=False)
    b.turned([(1.42 * r, high - 0.03), (1.42 * r, high + 0.01), (0.03, h - 0.06)], b.trim, sides=8, low=wood, smooth=False)
    b.ball(0.05, b.look("gold"), (0, 0, h - 0.05), sides=10)
    for n in range(8):
        a = math.pi / 4 * n
        for row in (0, 1):
            z = low + 0.05 + (high - low) * (0.14 + 0.47 * row)
            with b.put((0, 0, z), (0, 0, math.degrees(a))):
                s, out = 0.055, r * half + 0.004
                hole = [(-s, 0), (s, 0), (s, 0.09), *((s * math.cos(t), 0.09 + s * math.sin(t)) for t in (math.pi * k / 6 for k in range(1, 6))), (-s, 0.09)]
                b.plate(hole, 0.008, dark, (0, -out, 0), back=False)
                b.block(0.16, 0.07, 0.018, wood, (0, -out - 0.03, -0.02), edge=0.004)
    for x, y, z, way in ((0.05, -1.17 * r, low + 0.05, 30), (-0.62 * r, -0.98 * r, low + 0.05, 200)):  # the doves
        with b.put((x, y, z + 0.015), (0, 0, way)), b.put((0, 0, 0.065), (0, 72, 0)):
            b.turned([(0.0, -0.1), (0.035, -0.07), (0.055, 0.0), (0.045, 0.06), (0.0, 0.09)], white, sides=10)
            b.turned([(0.04, -0.16), (0.02, -0.08), (0.02, -0.02)], white, sides=6, squash=0.3, low=white)
        with b.put((x, y, z + 0.015), (0, 0, way)):
            b.ball(0.03, white, (0.07, 0, 0.14), sides=9)
            b.cone((0.095, 0, 0.14), (0.125, 0, 0.13), 0.009, b.look("gold"), sides=5)


@shape("chicken coop", r"(?:chicken|hen|poultry|goose|duck) ?(?:coops?|houses?|huts?|sheds?)|henhouses?|coops?", (2.2, 1.7, 1.75), "old wood", "thatch", "planks", "structures", top=None)
def chicken_coop(b, w, d, h):
    """A little house on legs, its flap with a ramp, nests at its side and straw below"""
    low, eaves, wood, dark, straw = 0.28 * h, 0.7 * h, b.look("old oak"), b.look("jet"), b.look("straw")
    long, deep = 0.62 * w, 0.72 * d
    with b.put((-0.1 * w, 0.06 * d, 0)):
        for x, y in corners(long - 0.1, deep - 0.1):
            b.block(0.09, 0.09, low + 0.04, wood, (x, y, 0), without=("bottom", "top"))
        b.block(long, deep, eaves - low, b.main, (0, 0, low), edge=0.01)
        for x, y in corners(long, deep):
            b.block(0.07, 0.07, eaves - low + 0.02, wood, (x, y, low - 0.01), edge=0.008)
        gable(b, 1.18 * long, 1.25 * deep, h - eaves - 0.03, eaves - 0.02, b.trim, wood, 0.07)
        door = 0.3 * long
        b.plate([(-0.15, 0), (0.15, 0), (0.15, 0.3), (0, 0.38), (-0.15, 0.3)], 0.012, dark, (-door + 0.1, -deep / 2 - 0.004, low + 0.04))
        for s in (-1, 1):
            b.block(0.035, 0.03, 0.36, wood, (-door + 0.1 + s * 0.17, -deep / 2 - 0.012, low + 0.03))
        start, end = (-door + 0.1, -deep / 2 - 0.6, 0.02), (-door + 0.1, -deep / 2 - 0.01, low + 0.03)
        b.beam(start, end, 0.28, 0.03, b.plain)
        for n in range(1, 6):  # so that they don't slip
            t = n / 6
            y, z = (start[k] + (end[k] - start[k]) * t for k in (1, 2))
            b.rod([(start[0] - 0.13, y, z + 0.025), (start[0] + 0.13, y, z + 0.025)], 0.022, wood, sides=5)
        b.plate([(0.09, 0), (0.45, 0), (0.45, 0.26), (0.09, 0.26)], 0.014, dark, (-0.02, -deep / 2 - 0.005, low + 0.17))  # a window with bars
        for n in range(5):
            b.rod([(0.09 + 0.09 * n, -deep / 2 - 0.022, low + 0.16), (0.09 + 0.09 * n, -deep / 2 - 0.022, low + 0.45)], 0.014, b.look("black metal"), sides=5)
        for z in (0.17, 0.42):
            b.block(0.44, 0.032, 0.028, wood, (0.27, -deep / 2 - 0.014, low + z), edge=0.004)
        with b.put((long / 2 + 0.16, 0, low + 0.05)):  # the nests
            b.block(0.32, 0.8 * deep, 0.26, b.plain, edge=0.01)
            b.block(0.42, 0.86 * deep, 0.035, wood, (-0.01, 0, 0.29), (0, 14, 0))
    chance = random.Random(4)
    for n in range(26):
        x, y, a = chance.uniform(-0.45, 0.45) * w, chance.uniform(-0.47, 0.1) * d, chance.uniform(0, 6.28)
        b.rod([(x, y, 0.012), (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), 0.02)], 0.01, straw, sides=3)


def rails(b, w, d, h, gate=0.0, look=None):
    """Posts and rails around w x d. gate: how wide an opening it has in the middle of its front"""
    look, chance = look or b.plain, random.Random(7)
    spots = []
    for s in (-1, 1):
        many = max(2, round(d / 1.5))
        spots += [[(s * w / 2, d * (n / many - 0.5)) for n in range(many + 1)]]
        cuts = [-w / 2, *((-gate / 2, gate / 2) if gate and s < 0 else ()), w / 2]
        for a, c in zip(cuts[::2], cuts[1::2]):
            many = max(1, round((c - a) / 1.5))
            spots += [[(a + (c - a) * n / many, s * d / 2) for n in range(many + 1)]]
    posts = {(round(x, 3), round(y, 3)) for row in spots for x, y in row}
    for x, y in sorted(posts):
        high = h * chance.uniform(0.96, 1.0)
        b.turned([(0.065, 0), (0.06, high - 0.05), (0.03, high)], look, (x, y, 0), sides=8, high=look)
    for row in spots:
        for (x1, y1), (x2, y2) in zip(row, row[1:]):
            for z in (0.3, 0.58, 0.85):
                off = [chance.uniform(-0.025, 0.025) for _ in range(2)]
                b.rod([(x1, y1, z * h + off[0]), (x2, y2, z * h + off[1])], 0.075, look, sides=7)


def gate(b, wide, h, at, look):
    """A gate of boards with a slanted one, between two posts of a pen"""
    with b.put(at):
        for z in (0.16, 0.5, 0.84):
            b.block(wide - 0.16, 0.04, 0.09, look, (0, 0, z * h - 0.045), edge=0.006)
        for s in (-1, 1):
            b.block(0.08, 0.045, 0.82 * h, look, (s * (wide / 2 - 0.12), -0.004, 0.08 * h), edge=0.006)
        b.beam((-wide / 2 + 0.14, -0.03, 0.18 * h), (wide / 2 - 0.14, -0.03, 0.82 * h), 0.07, 0.025, look)
        b.ring(0.05, 0.02, b.look("black metal"), (wide / 2 - 0.05, -0.02, 0.72 * h), (90, 0, 0), many=10, sides=5)


@shape("pen", r"(?:(?:sheep|goat|cattle|cow|horse|animal|livestock|lamb|calf) ?(?:pens?|folds?)|(?:horse |wooden )?paddocks?|corrals?|(?<!quill )(?<!ink )(?<!fountain )(?<!writing )(?<!his )(?<!her )pens?)", (4.5, 4.0, 1.25),
       "old wood", "", "", "structures", top=None, solid=False, free=True)
def pen(b, w, d, h):
    """Rails around a piece of ground, with a gate. Nobody is kept out: the animals stand inside"""
    wide = min(1.3, 0.4 * w)
    rails(b, 0.96 * w, 0.95 * d, h, wide)
    gate(b, wide, h, (0, -0.475 * d, 0), b.plain)
    straw, chance = b.look("straw"), random.Random(6)
    for n in range(40):
        x, y, a = chance.uniform(-0.42, 0.42) * w, chance.uniform(-0.1, 0.42) * d, chance.uniform(0, 6.28)
        b.rod([(x, y, 0.012), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), 0.02)], 0.011, straw, sides=3)


@shape("pigsty", r"(?:pig ?)st(?:y|ies)|pig ?(?:pens?|houses?)|hog ?(?:pens?|houses?)", (4.0, 3.6, 1.75), "old wood", "thatch", "", "structures", top=None, solid=False, free=True)
def pigsty(b, w, d, h):
    """A pen with mud, a trough, and a low roof at its back"""
    fence, wood, mud, water = 0.58 * h, b.look("old oak"), b.look("dark brown mud"), b.look("water")
    rails(b, 0.95 * w, 0.94 * d, fence, 1.1)
    gate(b, 1.1, fence, (0, -0.47 * d, 0), b.plain)
    with b.rough(0.02, 0.5, 3, floor=0.0):
        b.turned([(0.43 * w, 0.0), (0.38 * w, 0.03), (0.2 * w, 0.045), (0, 0.04)], mud, (0, -0.08 * d, 0), sides=22, squash=0.8 * d / w)
    b.turned([(0.17 * w, 0.056), (0, 0.056)], water, (-0.14 * w, -0.16 * d, 0), sides=16, squash=0.6)
    back, front, deep = 0.72 * h, h - 0.1, 0.4 * d  # the shelter: lower at the back
    for s in (-1, 0, 1):
        b.block(0.11, 0.11, back + 0.08, wood, (s * 0.44 * w, 0.45 * d, 0), without=("bottom",))
        b.block(0.11, 0.11, front - 0.02, wood, (s * 0.44 * w, 0.45 * d - deep, 0), without=("bottom",))
    b.block(0.9 * w, 0.04, back - 0.06, b.look("old wood", "planks"), (0, 0.46 * d, 0.03))
    b.beam((-0.48 * w, 0.45 * d - deep, front), (0.48 * w, 0.45 * d - deep, front), 0.1, 0.1, wood)
    slope, long = math.degrees(math.atan2(front - back, deep)), math.hypot(front - back, deep) + 0.3
    with b.put((0, 0.45 * d - deep / 2, (front + back) / 2 + 0.07), (-slope, 0, 0)):
        b.block(1.0 * w, long, 0.1, b.trim, (0, 0, 0), edge=0.02)
    with b.put((0.27 * w, -0.2 * d, 0.03), (0, 0, 12)):
        b.tub(0.95, 0.34, 0.26, 0.04, b.plain)
        b.block(0.86, 0.25, 0.02, b.look("pale yellow wax"), (0, 0, 0.17), edge=0)


@shape("outhouse", r"(?:out ?houses?|priv(?:y|ies)|latrines?|garderobes?)", (1.3, 1.5, 2.5), "old wood", "dark oak", "planks", "structures", top=None)
def outhouse(b, w, d, h):
    """A hut of boards with a moon in its door"""
    front, back, wood, dark = h - 0.12, 0.84 * h, b.trim, b.look("jet")
    wide, deep = 0.86 * w, 0.78 * d
    b.block(wide, deep, back, b.main, edge=0.008, without=("bottom",))
    for s in (-1, 1):  # the sides go up to the slanted roof
        b.plate([(-deep / 2, 0), (deep / 2, 0), (-deep / 2, front - back)] if s > 0 else [(-deep / 2, 0), (deep / 2, 0), (deep / 2, front - back)], 0.035, b.main, (s * (wide / 2 - 0.018), 0, back - 0.005), (0, 0, 90 * s))
    b.block(wide, 0.035, front - back, b.main, (0, -deep / 2 + 0.018, back - 0.005), edge=0)
    for x, y in corners(wide, deep):
        b.block(0.08, 0.08, (front if y < 0 else back) - 0.01, wood, (x, y, 0), without=("bottom",), edge=0.008)
    slope, long = math.degrees(math.atan2(front - back, deep)), math.hypot(front - back, deep) + 0.32
    with b.put((0, 0, (front + back) / 2 + 0.01), (-slope, 0, 0)):
        for n in range(6):
            b.block(w, long / 6 + 0.04, 0.035, wood, (0, (n - 2.5) * long / 6, 0.008 * (n % 2)), edge=0.006)
    y, high = -deep / 2 - 0.02, 0.76 * h
    for n in range(4):  # the door
        b.block(0.15 * w, 0.035, high, b.plain, ((n - 1.5) * 0.153 * w, y, 0.06), edge=0.005)
    for z in (0.16, 0.82):
        b.block(0.6 * w, 0.025, 0.09, wood, (0, y - 0.028, 0.06 + z * high - 0.045), edge=0.005)
    moon = [(0.085 * math.cos(a), 0.085 * math.sin(a)) for a in (math.pi * (0.3 + 1.4 * n / 12) for n in range(13))]
    moon += [(0.035 + 0.062 * math.cos(a), 0.066 * math.sin(a)) for a in (math.pi * (1.62 - 1.24 * n / 9) for n in range(1, 9))]
    b.plate(moon, 0.008, dark, (0, y - 0.022, 0.06 + 0.66 * high), back=False)
    b.rod([(0.22 * w, y - 0.03, 0.42 * h), (0.22 * w, y - 0.07, 0.44 * h), (0.22 * w, y - 0.07, 0.5 * h), (0.22 * w, y - 0.03, 0.52 * h)], 0.022, b.look("black metal"), sides=6)
    b.block(0.66 * w, 0.28, 0.07, b.look("stone"), (0, -deep / 2 - 0.16, 0), edge=0.02, without=("bottom",))


# ---- on the road ----
@shape("covered wagon", r"(?:covered|canvas|gypsy|travell?ing|travell?er'?s?|merchant'?s?|settler'?s?|pioneer|caravan) (?:wagons?|carts?)|(?:wagons?|carts?) with a (?:cover|canvas|roof)", (2.1, 4.6, 2.9), "old oak", "iron", "planks", "tools", top=None)
def covered_wagon(b, w, d, h):
    """Four wheels, a bed of boards and a canvas over its hoops. The shafts are in front"""
    cloth, deep, mid = b.look("canvas"), 0.66 * d, 0.12 * d
    back, front, bed = 0.36 * h, 0.29 * h, 0.27 * h
    with b.put((0, mid, bed)):
        b.tub(0.66 * w, deep, 0.2 * h, 0.05)
        for s in (-1, 1):
            b.block(0.07, deep * 1.02, 0.06, b.plain, (s * 0.34 * w, 0, 0.2 * h - 0.02))
            for n in range(4):
                b.block(0.05, 0.07, 0.21 * h, b.plain, (s * 0.345 * w, (n / 3 - 0.5) * 0.9 * deep, -0.01))
    for s in (-1, 1):
        wheel(b, 0, 0.12, back, (s * 0.43 * w, mid + 0.3 * deep, 0), (0, 0, 90))
        wheel(b, 0, 0.12, front, (s * 0.43 * w, mid - 0.34 * deep, 0), (0, 0, 90))
        b.beam((s * 0.16 * w, -0.5 * d, 0.2 * h), (s * 0.19 * w, mid - 0.42 * deep, 0.265 * h), 0.075, 0.075, b.plain)
    for y, r in ((mid + 0.3 * deep, back / 2), (mid - 0.34 * deep, front / 2)):
        b.rod([(-0.45 * w, y, r), (0.45 * w, y, r)], 0.09, b.plain, sides=8)
        b.block(0.2 * w, 0.13, bed - r + 0.02, b.plain, (0, y, r - 0.01))
    b.block(0.5 * w, 0.08, 0.08, b.plain, (0, -0.47 * d, 0.19 * h))
    b.block(0.07, 0.07, 0.2 * h, b.plain, (0, -0.47 * d, 0), without=("bottom", "top"))
    b.block(0.6 * w, 0.3, 0.05, b.plain, (0, mid - deep / 2 - 0.05, bed + 0.2 * h))  # who drives it sits here
    sill, tall, half = bed + 0.17 * h, h - bed - 0.17 * h - 0.03, 0.39 * w
    arch = lambda t: (-half * math.cos(math.pi * t) * (1 - 0.1 * (1 - math.sin(math.pi * t))), sill + tall * math.sin(math.pi * t) ** 0.72)
    start, end = mid - 0.47 * deep, mid + 0.5 * deep

    def spot(t, v):
        x, z = arch(t)
        sag = 0.035 * abs(math.sin(4 * math.pi * v)) * math.sin(math.pi * t)
        flare = 0.16 * (1 - v) ** 4  # it hangs over the one who drives
        return x, start - flare * 1.6 * math.sin(math.pi * t) + (end - start) * v, z - sag
    skin(b, spot, 14, 16, cloth, 2.4 * half + tall, end - start)
    for n in range(5):
        y = start + (end - start) * n / 4
        b.rod([(arch(t / 12)[0] * (1.012 if 0 < n < 4 else 0.985), y, arch(t / 12)[1] + 0.008 * (0 < n < 4)) for t in range(13)], 0.035, b.look("burlap") if 0 < n < 4 else b.plain, sides=6)
    face = [arch(t / 12) for t in range(13)]
    b.plate([(0.97 * x, z) for x, z in face[::-1]], 0.02, cloth.with_(), (0, end - 0.03, 0))
    b.plate([(0.93 * x, sill + 0.97 * (z - sill)) for x, z in face[::-1]], 0.01, b.look("black cloth"), (0, start + 0.5, 0))
    for s in (-1, 1):  # drawn back at the front
        b.plate([(s * q * half, sill + tall * r) for q, r in ((0.95, 0.0), (0.95, 0.5), (0.72, 0.8), (0.4, 0.93), (0.64, 0.5), (0.76, 0.0))][::s], 0.02, cloth, (0, start + 0.06, 0))
    b.ring(0.045, 0.015, b.look("iron"), (0.332 * w + 0.006, mid, bed + 0.1 * h), (0, 90, 0), many=10, sides=5)


@shape("wheelbarrow", r"(?:wheel|push|hand)[- ]?barrows?|barrows?(?= (?:of|with|full)\b)", (0.75, 1.8, 0.75), "old oak", "iron", "planks", "tools", top=None)
def wheelbarrow(b, w, d, h):
    """One wheel in front, two handles and two legs behind"""
    wheel(b, 0, 0.07, 0.62 * h, (0, -0.37 * d, 0), (0, 0, 90))
    axle = 0.31 * h
    for s in (-1, 1):
        b.beam((s * 0.09 * w, -0.4 * d, axle), (s * 0.4 * w, 0.46 * d, 0.72 * h), 0.055, 0.05, b.plain)
        b.rod([(s * 0.36 * w, 0.36 * d, 0.67 * h), (s * 0.41 * w, 0.5 * d, 0.745 * h)], 0.05, b.look("leather"), sides=8)
        b.beam((s * 0.3 * w, 0.17 * d, 0.0), (s * 0.28 * w, 0.14 * d, 0.56 * h), 0.055, 0.05, b.plain)
    b.rod([(-0.1 * w, -0.37 * d, axle), (0.1 * w, -0.37 * d, axle)], 0.045, b.trim, sides=7)
    b.block(0.56 * w, 0.04, 0.05, b.plain, (0, 0.16 * d, 0.2 * h))
    floor, top, slope = 0.5 * h, h, math.degrees(math.atan2(0.42 * h, 0.86 * d))
    with b.put((0, 0.02 * d, floor - 0.02), (slope * 0.55, 0, 0)):
        b.block(0.5 * w, 0.54 * d, 0.03, b.plain)
        for s in (-1, 1):
            with b.put((s * 0.25 * w, 0, 0.0), (0, s * 24, 0)):
                b.block(0.028, 0.56 * d, 0.42 * h, b.main, edge=0.006)
        with b.put((0, -0.27 * d, 0), (24, 0, 0)):
            b.plate([(-0.26 * w, 0), (0.26 * w, 0), (0.46 * w, 0.42 * h), (-0.46 * w, 0.42 * h)], 0.028, b.main)
        with b.put((0, 0.27 * d, 0), (-10, 0, 0)):
            b.plate([(-0.26 * w, 0), (0.26 * w, 0), (0.45 * w, 0.4 * h), (-0.45 * w, 0.4 * h)], 0.028, b.main)
        if "hay" in getattr(b, "goods", ()):
            straw, chance = b.look("straw"), random.Random(3)
            with b.rough(0.035, 0.16, 4):
                b.turned([(0.24 * w, 0.03), (0.4 * w, 0.32 * h), (0.47 * w, 0.44 * h), (0.38 * w, 0.58 * h), (0.2 * w, 0.66 * h), (0, 0.68 * h)], straw, sides=18, squash=0.6 * d / (0.88 * w))
            for n in range(26):  # stalks that hang over its boards
                a = 2.4 * n
                x, y, z = 0.44 * w * math.cos(a), 0.29 * d * math.sin(a), (0.44 + 0.06 * chance.random()) * h
                b.rod([(0.85 * x, 0.85 * y, z + 0.05), (1.03 * x, 1.03 * y, z), (1.2 * x, 1.12 * y, z - 0.09)], 0.01, straw, sides=3)


@shape("raft", r"(?:log |wooden )?rafts?|ferr(?:y|ies)(?: ?boats?)?", (2.6, 4.2, 0.42), "brown bark", "burlap", "", "structures", top=0.7, free=True)
def raft(b, w, d, h):
    """Logs side by side, tied to three bars, with a pole and a box. One can stand on it"""
    chance, r = random.Random(12), 0.325 * h
    many, cut = max(4, round(w / (2 * r))), b.look("pale pine")
    each = w / many
    for n in range(many):
        x, long, off = (n + 0.5) * each - w / 2, 0.5 * d * chance.uniform(0.94, 1.0), chance.uniform(-0.03, 0.03) * d
        size = each / 2 * chance.uniform(0.95, 1.05)
        with b.put((x, off, size), (-90, 0, 0)):
            b.turned([(0.97 * size, -long), (1.02 * size, 0), (0.95 * size, long)], b.main, sides=11, low=cut, high=cut)
    top = each * 0.98
    for y in (-0.36, 0.0, 0.36):
        b.rod([(-0.5 * w, y * d, top + 0.035), (0.5 * w, y * d, top + 0.045)], 0.095, b.look("old oak"), sides=8)
        for n in range(many + 1):  # the ropes go around both
            x = n * each - w / 2
            if n % 2 == 0 and 0 < n < many:
                b.rod([(x - 0.05, y * d - 0.07, top - 0.06), (x - 0.02, y * d - 0.03, top + 0.085), (x + 0.02, y * d + 0.03, top + 0.085), (x + 0.05, y * d + 0.07, top - 0.06)], 0.03, b.trim, sides=5)
    b.rod([(0.3 * w, -0.46 * d, top + 0.12), (0.22 * w, 0.48 * d, top + 0.13)], 0.055, b.look("oak"), sides=7)
    for n in range(4):  # a rope, coiled
        b.ring(0.17 - 0.012 * n, 0.045, b.trim, (-0.3 * w, 0.2 * d, top + 0.03 + 0.036 * n), many=18, sides=6)


@shape("hitching post", r"hitching (?:posts?|rails?|racks?|bars?)|(?:rails?|posts?) (?:to tie|for) (?:the |up )?horses", (2.4, 0.2, 1.15), "old oak", "iron", "", "structures", top=None, free=True)
def hitching_post(b, w, d, h):
    for s in (-1, 1):
        b.turned([(0.085, 0), (0.075, 0.9 * h), (0.05, 0.97 * h), (0, h)], b.plain, (s * 0.38 * w, 0, 0), sides=10)
        b.ring(0.06, 0.018, b.trim, (s * 0.2 * w, -0.065, 0.72 * h), (80, 0, 0), many=12, sides=6)
        b.ball(0.024, b.trim, (s * 0.2 * w, -0.055, 0.79 * h), sides=7)
    b.rod([(-0.5 * w, 0, 0.8 * h), (-0.1 * w, 0, 0.79 * h), (0.5 * w, 0, 0.8 * h)], 0.105, b.plain, sides=9)
    for s in (-1, 1):  # tied crosswise
        for t in (-1, 1):
            b.rod([(s * 0.38 * w - 0.08 * t, -0.07, 0.8 * h - 0.08), (s * 0.38 * w, -0.1, 0.8 * h), (s * 0.38 * w + 0.08 * t, -0.07, 0.8 * h + 0.08)], 0.028, b.look("burlap"), sides=5)


# ---- the house and its work ----
@shape("clothesline", r"(?:clothes|washing|laundry|drying) ?lines?|(?:lines?|ropes?) (?:of|with) (?:drying )?(?:laundry|washing|clothes)|(?:laundry|washing|clothes) (?:(?:that |which )?(?:hangs?|hanging|dry|dries|drying) )?on an? (?:clothes ?|washing )?lines?|(?:hanging |drying )?laundry", (4.0, 0.9, 2.1), "old oak", "white linen", "", "structures", top=None, solid=False, free=True)
def clothesline(b, w, d, h):
    """Two posts with a rope, and what was washed hangs on it"""
    line, high = b.look("burlap"), 0.9 * h + 0.075
    for s in (-1, 1):
        b.rod([(s * 0.48 * w, 0, 0), (s * 0.485 * w, 0, h)], 0.1, b.plain, sides=8)
        b.block(0.09, 0.8 * d, 0.07, b.plain, (s * 0.483 * w, 0, 0.9 * h))
        b.beam((s * 0.47 * w, 0.42 * d, 0), (s * 0.48 * w, 0.02, 0.5 * h), 0.06, 0.06, b.plain)
    sag = 0.07 * h
    for y in (-0.3, 0.3):
        rope(b, (-0.483 * w, y * d, high), (0.483 * w, y * d, high), sag, 0.022, line, 14)
    at = lambda x: high - sag * (1 - (2 * x / 0.966) ** 2) - 0.01
    looks = [b.trim, b.look("red cloth"), b.look("white linen"), b.look("blue cloth"), b.look("brown cloth")]
    for n, (x, wide, tall, y, k) in enumerate(((-0.34, 0.2, 0.55, -0.3, 0), (-0.1, 0.13, 0.36, -0.3, 1), (0.12, 0.2, 0.6, -0.3, 2), (0.34, 0.12, 0.3, -0.3, 3), (-0.22, 0.16, 0.42, 0.3, 4), (0.05, 0.22, 0.52, 0.3, 0), (0.31, 0.15, 0.4, 0.3, 1))):
        b.cloth(wide * w, tall * h, looks[k], (x * w, y * d, at(x)), sway=0.035)
        for s in (-1, 1):
            b.block(0.018, 0.035, 0.08, b.look("oak"), ((x + s * 0.42 * wide) * w, y * d, at(x + s * 0.42 * wide) - 0.05), edge=0.003)


@shape("sundial", r"sun ?(?:dials?|clocks?)", (0.85, 0.85, 1.15), "stone", "bronze", "", "structures", top=None)
def sundial(b, w, d, h):
    r = w / 2
    b.turned([(0.95 * r, 0), (r, 0.03 * h), (r, 0.09 * h), (0.72 * r, 0.13 * h), (0.5 * r, 0.2 * h), (0.38 * r, 0.3 * h), (0.34 * r, 0.55 * h), (0.42 * r, 0.7 * h), (0.68 * r, 0.77 * h), (0.86 * r, 0.8 * h), (0.86 * r, 0.86 * h)], b.main, sides=18, high=b.main)
    z = 0.86 * h
    b.turned([(0.76 * r, z), (0.76 * r, z + 0.015), (0.7 * r, z + 0.02)], b.trim, sides=28, high=b.trim)
    for n in range(13):  # the hours, and the longer ones at six, nine, twelve, three and six
        a, long = math.radians(180 - 15 * n), 0.2 if n % 3 == 0 else 0.1
        c, s = math.cos(a), math.sin(a)
        b.rod([((0.64 - long) * r * c, (0.64 - long) * r * s - 0.1 * r, z + 0.023), (0.64 * r * c, 0.64 * r * s - 0.1 * r, z + 0.023)], 0.011, b.look("black metal"), sides=4)
    with b.put((0, -0.12 * r, z + 0.02), (0, 0, 90)):  # its shadow tells the hour
        b.plate([(0, 0), (0.62 * r, 0), (0.56 * r, 0.1 * r), (0.6 * r, h - z - 0.02)], 0.014, b.trim)


@shape("loom", r"(?:weaving |weaver'?s? |wooden )*(?<!storm )(?<!danger )(?<!shadow )looms?(?!s| (?:over|above|large|ahead|behind|up|out|in the)\b)", (1.7, 1.4, 1.9), "oak", "dark red wool", "", "furniture", top=None)
def loom(b, w, d, h):
    """A frame with its threads, half of the cloth woven already, and a bench before it"""
    thread, x = b.look("white linen"), 0.44 * w
    front, back, mid = -0.2 * d, 0.42 * d, 0.44 * h
    for s in (-1, 1):
        for y, high in ((front, 0.5 * h), (0.1 * d, h), (back, 0.56 * h)):
            b.block(0.085, 0.085, high, b.plain, (s * x, y, 0), without=("bottom",))
        for z in (0.12 * h, 0.42 * h):
            b.block(0.06, back - front, 0.08, b.plain, (s * x, (front + back) / 2, z))
        b.beam((s * x, 0.1 * d, 0.94 * h), (s * x, back, 0.54 * h), 0.06, 0.05, b.plain)
    for y, z, r in ((front, mid, 0.06), (back, 0.48 * h, 0.065)):
        b.rod([(-0.5 * w, y, z), (0.5 * w, y, z)], 2 * r, b.plain, sides=12)
    b.rod([(-0.37 * w, front, mid), (0.37 * w, front, mid)], 0.18, b.trim, sides=14)  # the finished cloth is wound up
    b.block(0.96 * w, 0.07, 0.1, b.plain, (0, 0.1 * d, 0.94 * h))
    half = 0.36 * w
    skin(b, lambda t, v: ((2 * t - 1) * half, front + v * (0.02 * d - front), mid + 0.088), 2, 3, b.trim, 2 * half, 0.22 * d)
    for n in range(30):
        px = (n / 29 * 2 - 1) * 0.98 * half
        up = 0.05 if n % 2 else -0.02
        b.rod([(px, 0.02 * d, mid + 0.085), (px, 0.16 * d, mid + 0.085 + up), (px, back, 0.48 * h + 0.06)], 0.007, thread, sides=3)
    for y, z in ((0.06, 0.3), (0.16, 0.34)):  # what lifts every other thread
        for v in (mid - 0.06, mid + z):
            b.rod([(-0.4 * w, y * d + 0.05, v), (0.4 * w, y * d + 0.05, v)], 0.03, b.plain, sides=6)
        for s in (-1, 1):
            b.rod([(s * 0.3 * w, y * d + 0.05, mid + z), (s * 0.3 * w, 0.1 * d, 0.95 * h)], 0.014, b.look("burlap"), sides=4)
        for n in range(15):
            b.rod([((n / 14 * 2 - 1) * half, y * d + 0.05, mid - 0.05), ((n / 14 * 2 - 1) * half, y * d + 0.05, mid + z)], 0.006, thread, sides=3)
    b.block(0.72 * w, 0.03, 0.15, b.plain, (0, -0.005 * d, mid + 0.02), edge=0.006)
    with b.put((0.05 * w, -0.08 * d, mid + 0.09), (0, 0, 20)):  # the shuttle
        b.plate([(-0.14, 0), (0.14, 0), (0.1, 0.03), (-0.1, 0.03)], 0.045, b.look("dark oak"))
    b.block(0.66 * w, 0.17 * d, 0.045, b.plain, (0, -0.41 * d, 0.26 * h))
    for s in (-1, 1):
        b.block(0.05, 0.15 * d, 0.26 * h, b.plain, (s * 0.28 * w, -0.41 * d, 0), without=("bottom",))


@shape("spinning wheel", r"spinning[- ]?wheels?", (1.3, 0.55, 1.3), "oak", "white wool", "", "furniture", top=None)
def spinning_wheel(b, w, d, h):
    """The large wheel at the left, the spindle and the wool at the right"""
    r, x, z = 0.3 * h, -0.2 * w, 0.62 * h
    b.beam((-0.42 * w, 0, 0.27 * h), (0.42 * w, 0, 0.4 * h), 0.14, 0.06, b.plain)
    for px, pz, foot in ((-0.36, 0.28, (-0.46, 0.0)), (0.3, 0.37, (0.42, -0.46)), (0.3, 0.37, (0.42, 0.46))):
        b.rod([(foot[0] * w, foot[1] * d, 0), (px * w, 0.3 * foot[1] * d, pz * h)], 0.055, b.plain, sides=8)
    for s in (-1, 1):
        b.rod([(x, s * 0.09, 0.31 * h), (x, s * 0.1, z + 0.05)], 0.045, b.plain, sides=8)
    with b.put((x, 0, z), (90, 0, 0)):
        b.turned([(r, -0.022), (r, 0.022), (0.87 * r, 0.022), (0.87 * r, -0.022), (r, -0.022)], b.plain, sides=28)
        b.turned([(0, -0.1), (0.05, -0.05), (0.055, 0.05), (0, 0.1)], b.plain, sides=12)
        for n in range(10):
            a = math.pi * n / 5
            b.rod([(0.04 * math.cos(a), 0.04 * math.sin(a), 0), (0.45 * r * math.cos(a), 0.45 * r * math.sin(a), 0), (0.89 * r * math.cos(a), 0.89 * r * math.sin(a), 0)], 0.024, b.plain, sides=6)
    top = (0.24 * w, 0, 0.66 * h)
    for s in (-1, 1):  # the spindle between its two posts
        b.rod([(0.24 * w, s * 0.1, 0.36 * h), (0.24 * w, s * 0.1, 0.72 * h)], 0.035, b.plain, sides=7)
    b.rod([(0.24 * w, -0.17, 0.66 * h), (0.24 * w, 0.17, 0.66 * h)], 0.016, b.look("iron"), sides=6)
    with b.put(top, (90, 0, 0)):
        b.turned([(0.02, -0.07), (0.045, -0.03), (0.045, 0.03), (0.02, 0.07)], b.trim, sides=12)
    for s in (-1, 1):  # the cord goes around both
        a = math.radians(86 * s + 8)
        b.rod([(x + r * math.cos(a), 0.0, z + r * math.sin(a)), (top[0], 0, top[2] + s * 0.045)], 0.009, b.look("burlap"), sides=4)
    b.rod([(0.38 * w, 0.02, 0.39 * h), (0.38 * w, 0.02, 0.97 * h)], 0.03, b.plain, sides=7)
    with b.rough(0.015, 0.08, 3):
        b.turned([(0.02, 0.68 * h), (0.07, 0.74 * h), (0.085, 0.82 * h), (0.055, 0.92 * h), (0.0, 0.97 * h)], b.trim, (0.38 * w, 0.02, 0), sides=14)
    b.rod([(0.35 * w, 0.0, 0.76 * h), (0.3 * w, -0.02, 0.69 * h), (0.245 * w, 0, 0.67 * h)], 0.01, b.trim, sides=4)
    b.block(0.24 * w, 0.14, 0.022, b.plain, (-0.02 * w, -0.05, 0.08 * h), (0, -6, 0))  # where the foot is
    b.rod([(-0.1 * w, -0.05, 0.085 * h), (x + 0.02, -0.12, z)], 0.018, b.plain, sides=5)


@shape("butter churn", r"(?:butter |milk |wooden )*churns?", (0.44, 0.44, 1.25), "oak", "iron", "planks", "vessels", top=None)
def butter_churn(b, w, d, h):
    r, tall = w / 2, 0.66 * h
    b.turned([(0.96 * r, 0), (r, 0.03 * h), (0.68 * r, tall)], b.main, sides=18, low=b.plain)
    for z in (0.08, 0.5, 0.88):
        out = r * (1 - 0.32 * z) + 0.006
        b.turned([(out + 0.002, z * tall), (out + 0.006, z * tall + 0.005), (out - 0.01, z * tall + 0.045)], b.trim, sides=18)
    b.turned([(0.76 * r, tall), (0.76 * r, tall + 0.035), (0.3 * r, tall + 0.05), (0.24 * r, tall + 0.09), (0.12 * r, tall + 0.09)], b.plain, sides=18, low=b.plain, high=b.plain)
    b.rod([(0, 0, tall), (0, 0, h - 0.015)], 0.036, b.plain, sides=8)
    b.ball(0.032, b.plain, (0, 0, h - 0.03), sides=9)


@shape("bellows", r"(?:forge |smith'?s? |large |leather )*bellows", (0.75, 1.9, 1.1), "old oak", "brown leather", "", "tools", top=None)
def bellows(b, w, d, h):
    """Large ones on a stand, as a forge has them. The nozzle is in front"""
    iron, low, high = b.look("iron"), 0.5 * h, 0.8 * h
    outline = [(0.07, -0.34), (0.2, -0.26), (0.42, -0.02), (0.48, 0.16), (0.44, 0.32), (0.3, 0.41), (0.0, 0.44)]
    outline = [(x * w, y * d) for x, y in outline] + [(-x * w, y * d) for x, y in outline[-2::-1]]
    up = lambda y, t: low + 0.03 + t * (high - low) * (y / d + 0.36) / 0.8  # closed at the nozzle, open behind

    def board(t, thick):
        ring = [(x, y, up(y, t)) for x, y in outline]
        middle = (0, 0.05 * d, up(0.05 * d, t))
        field = b.field(w, d, b.plain)
        lay = lambda p, z: ((p[0], p[1], p[2] + z), (0, 0, 1 if z > 0 else -1), (p[0] + w / 2, p[1] + d / 2))
        for p, q in zip(ring, ring[1:] + ring[:1]):
            b.face(field, (lay(middle, thick), lay(p, thick), lay(q, thick)))
            b.face(field, (lay(middle, -0.001), lay(p, -0.001), lay(q, -0.001)))
        rim = b.field(w, 0.05, b.plain)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            way = (q[1] - p[1], p[0] - q[0], 0)
            size = math.hypot(*way) or 1
            way = tuple(v / size for v in way)
            b.quad(rim, [(p, way, (0, 0)), (q, way, (size, 0)), ((q[0], q[1], q[2] + thick), way, (size, thick)), ((p[0], p[1], p[2] + thick), way, (0, thick))])
    board(0.0, 0.035)
    board(1.0, 0.035)
    folds = 4
    for n in range(2 * folds):  # the leather goes in and out between the two
        t1, t2 = n / (2 * folds), (n + 1) / (2 * folds)
        in1, in2 = (0.95 if n % 2 == 0 else 0.84), (0.84 if n % 2 == 0 else 0.95)
        ends = lambda p, t, much: (p[0] * much, p[1] * (much if p[1] > 0 else 1), up(p[1], t) + 0.03 * (1 - t))
        ring = outline + outline[:1]
        field = b.field(2.4 * d, 0.1, b.trim, True)
        long = 0.0
        for p, q in zip(ring, ring[1:]):
            far, way = math.dist(p, q), (q[1] - p[1], p[0] - q[0])
            size = math.hypot(*way) or 1
            tilt = -0.5 if n % 2 == 0 else 0.5
            normal = (way[0] / size * 0.86, way[1] / size * 0.86, tilt)
            b.quad(field, [(ends(p, t1, in1), normal, (long, 0)), (ends(q, t1, in1), normal, (long + far, 0)), (ends(q, t2, in2), normal, (long + far, 0.1)), (ends(p, t2, in2), normal, (long, 0.1))])
            long += far
    with b.put((0, -0.32 * d, low + 0.035), (90, 0, 0)):
        b.turned([(0.085, 0.0), (0.07, 0.08 * d), (0.03, 0.17 * d)], iron, sides=12, low=iron, high=b.look("jet"))
    for y in (-0.27 * d, 0.3 * d):  # the stand
        for s in (-1, 1):
            b.beam((s * 0.44 * w, y, 0), (s * 0.3 * w, y, low), 0.07, 0.07, b.plain)
        b.block(0.78 * w, 0.07, 0.075, b.plain, (0, y, low - 0.035))
        b.block(0.8 * w, 0.06, 0.06, b.plain, (0, y, 0.16 * h))
    b.block(0.07, 0.6 * d, 0.06, b.plain, (0, 0.015 * d, 0.16 * h))
    b.beam((0, 0.4 * d, high + 0.04), (0, 0.5 * d, high + 0.1), 0.07, 0.05, b.plain)
    b.rod([(0, 0.49 * d, high + 0.1), (0.0, 0.495 * d, 0.62 * h)], 0.02, b.look("burlap"), sides=5)


@shape("sealed letter", r"(?:sealed|folded|unopened|waxed) (?:letters?|notes?|messages?)|envelopes?|(?<!with )(?<!golden )(?<!in )(?:(?:old|torn|crumpled|secret|love|lost|forgotten|yellowed|hidden|mysterious) )*(?:letters?|notes?(?! ?books?))(?! on\b)", (0.26, 0.18, 0.02), "tan parchment", "red wax", "", "furniture", top=None, solid=False)
def sealed_letter(b, w, d, h):
    b.block(w, d, 0.45 * h, b.main, edge=0.002)
    for s in (-1, 1):  # the four folds meet under the seal
        with b.put((0, 0, 0.45 * h), axes=((1, 0, 0), (0, 0, 1), (0, 1, 0))):
            b.plate([(s * 0.49 * w, -0.48 * d), (s * 0.49 * w, 0.48 * d), (0.02 * w * s, 0)][::s], 0.12 * h, b.main)
            b.plate([(-0.48 * w, s * 0.49 * d), (0.48 * w, s * 0.49 * d), (0, -0.06 * d * s)][::-s], 0.2 * h, b.main)
    with b.rough(0.08 * h, 0.02, 2):
        b.turned([(0.085 * w, 0.5 * h), (0.09 * w, 0.72 * h), (0.07 * w, 0.85 * h), (0.055 * w, 0.72 * h), (0, 0.72 * h)], b.trim, sides=14)


@shape("towels", r"(?:(?:stacks?|piles?) of )?(?:(?:clean|folded|fresh|white|linen) )*towels?", (0.48, 0.34, 0.3), "white linen", "blue cloth", "", "vessels", top=None, solid=False)
def towels(b, w, d, h):
    """Folded, one on the other. The fold is in front"""
    many = 4
    each, chance = h / many, random.Random(8)
    for n in range(many):
        look = b.main if n % 2 == 0 else b.trim if n == 1 else b.main
        wide, off, turn = w * chance.uniform(0.94, 1.0), chance.uniform(-0.012, 0.012), chance.uniform(-3, 3)
        with b.put((off, 0, n * each), (0, 0, turn)):
            for k in (0, 1):
                z = (k + 0.5) * each / 2
                b.block(wide, 0.86 * d, each / 2 - 0.004, look, (0, 0.05 * d, k * each / 2), edge=0.01)
            b.rod([(-0.495 * wide, -0.38 * d, each / 2), (0.495 * wide, -0.38 * d, each / 2)], 0.96 * each, look, sides=12)


@shape("stuffed crocodile", r"(?:stuffed|mounted|dried) (?:crocodiles?|alligators?|crocs?|lizards?)", (0.95, 2.6, 0.42), "olive leather", "bone", "scales", "furniture", top=None, unit=0.16)
def stuffed_crocodile(b, w, d, h):
    """As an alchemist has it: its mouth open, its tail bent to the side"""
    hide, pale, mouth, dark = b.main, b.look("tan leather", "scales", unit=0.12), b.look("dark red leather"), b.look("jet")
    r = 0.17 * w
    bend = lambda y: 0.5 * w * max(0.0, (y / d - 0.12) / 0.38) ** 2 * 0.7
    spine = [(-0.2, 0.62), (-0.16, 0.8), (-0.06, 1.08), (0.04, 1.15), (0.12, 0.95), (0.2, 0.66), (0.3, 0.45), (0.4, 0.27), (0.49, 0.08)]  # how far back, how thick

    def body(t, v):
        k = min(int(t * (len(spine) - 1)), len(spine) - 2)
        part = t * (len(spine) - 1) - k
        y, thick = (spine[k][n] + (spine[k + 1][n] - spine[k][n]) * part for n in (0, 1))
        a = 2 * math.pi * v
        return bend(y * d) + r * thick * math.sin(a) * 1.15, y * d, max(0.012, 0.44 * h + r * thick * (-math.cos(a)) * 0.82 - 0.1 * h * max(0, y) * 2)
    skin(b, body, 26, 16, hide, d * 0.72, 2 * math.pi * r, back=False)
    for s in (-1, 1):  # the ridges on its back
        for n in range(17):
            y = -0.17 + 0.038 * n
            thick = next(a[1] + (c[1] - a[1]) * (y - a[0]) / (c[0] - a[0]) for a, c in zip(spine, spine[1:]) if a[0] <= y <= c[0] + 1e-6)
            z = 0.44 * h + 0.78 * r * thick - 0.2 * h * max(0, y)
            x = bend(y * d) + s * (0.3 * r * thick if y < 0.25 else 0.0)
            b.cone((x, y * d, z - 0.01), (x, y * d + 0.02, z + 0.035 + 0.02 * thick), 0.024, hide, sides=4)
    for up, tilt in ((1, -17), (-1, 7)):  # two jaws
        with b.put((0, -0.185 * d, 0.46 * h + 0.012 * up), (tilt, 0, 0)):
            rows = ((0.0, 0.64, 0.55), (0.3, 0.6, 0.5), (0.6, 0.42, 0.3), (0.9, 0.38, 0.26), (1.0, 0.25, 0.16))
            long = 0.3 * d

            def half(t, v, rows=rows, up=up, long=long):
                k = min(int(t * 4), 3)
                part = 4 * t - k
                y, wide, tall = (rows[k][n] + (rows[k + 1][n] - rows[k][n]) * part for n in range(3))
                a = math.pi * v
                return r * wide * 1.35 * math.cos(a), -y * long, up * r * tall * math.sin(a)
            skin(b, half, 12, 9, hide if up > 0 else pale, long, math.pi * r)
            flat = [(r * wide * 1.33 * s, -y * long) for s, order in ((1, 1), (-1, -1)) for y, wide, _ in rows[::order]]
            field = b.field(2 * r, long, mouth)
            for p, q in zip(flat, flat[1:] + flat[:1]):
                b.face(field, [((*spot, 0.001 * up), (0, 0, -up), (spot[0] + r, spot[1] + long)) for spot in ((0, -0.4 * long), p, q)])
            for s in (-1, 1):
                for n in range(9):
                    t = 0.18 + 0.09 * n
                    wide = next(a[1] + (c[1] - a[1]) * (t - a[0]) / (c[0] - a[0]) for a, c in zip(rows, rows[1:]) if a[0] <= t <= c[0])
                    b.cone((s * r * wide * 1.26, -t * long, 0), (s * r * wide * 1.24, -t * long, -up * 0.045), 0.011, b.trim, sides=4)
            if up > 0:
                for s in (-1, 1):
                    b.ball(0.033, hide, (s * 0.55 * r, -0.1 * long, 0.56 * r), sides=9)
                    b.ball(0.02, b.look("yellow glass"), (s * 0.68 * r, -0.115 * long, 0.6 * r), sides=8)
                    b.ball(0.012, dark, (s * 0.2 * r, -0.97 * long, 0.2 * r), sides=6)
    for y, s, way in ((-0.1, 1, -1), (-0.1, -1, -1), (0.1, 1, 1), (0.1, -1, 1)):
        x = bend(y * d)
        hip, knee, foot = (x + s * 0.13 * w, y * d, 0.42 * h), (x + s * 0.3 * w, y * d + 0.05 * way, 0.36 * h), (x + s * 0.33 * w, y * d - 0.05, 0.05)
        b.rod([hip, knee], 0.11, hide, sides=9)
        b.ball(0.055, hide, knee, sides=8)
        b.rod([knee, foot], 0.085, hide, sides=8)
        for n in (-1, 0, 1):
            b.cone((foot[0] + n * 0.022, foot[1], 0.03), (foot[0] + n * 0.05 + s * 0.02, foot[1] - 0.11, 0.008), 0.022, hide, sides=5)
