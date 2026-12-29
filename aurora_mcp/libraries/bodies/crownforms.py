"""Crowns for heads: what there is stands in CROWNS, a new one is one more entry: a ring around the head that follows its measures, whatever its race, with a height all around, tips and stones.
growths.py understands the words and makes the head they sit on; limbs.py paints and joins. A helmet would take the whole head away, a crown on a head of its own doesn't."""
import math
import random
from typing import Callable, NamedTuple

import limbs
from hairforms import Lock, Skull

LEAF, TWIG = (74, 122, 50), (92, 70, 40)
STONES = {"ruby": (190, 22, 34), "sapphire": (34, 70, 196), "emerald": (24, 140, 66), "pearl": (226, 222, 212), "onyx": (30, 28, 34)}


class Bloom(NamedTuple):
    petals: tuple  # (red, green, blue)
    heart: tuple
    many: int = 5  # petals
    wide: float = 0.013  # meters from its middle to the tip of a petal, for a man


class Crown(NamedTuple):
    title: str
    words: str
    high: Callable  # (degrees from the front, -180 to 180) -> how high it stands there in meters, for a man
    band: float = 0.016  # the height of the ring itself
    out: float = 0.08  # how far it leans outside: a part of its height
    seat: float = 0.46  # where it sits in front: 0 at the eyes, 1 on top of the head
    metal: str = "gold"
    stones: tuple = ()  # (a key of STONES, (degrees from the front ...), size in meters, how high: 0 on the ring, 1 on the tip)
    many: int = 64  # columns
    bloom: tuple = ()  # what flowers on it, in turn: then it is a wreath of leaves
    leaf: float = 0.024  # how long a leaf of a wreath is


def tips(many, high, low, front=0.0, sharp=1.0):
    """So many points all around, the first in front. front: how much higher that one is"""
    def at(turn):
        t = abs((turn * many / 360 + 0.5) % 1 - 0.5) * 2  # 0 on a tip, 1 between two
        return low + (high - low) * (1 - t) ** sharp + front * max(0.0, 1 - abs(turn) / 24)
    return at


def bow(high, low, wide=95):
    """Highest in front and only a ring behind"""
    return lambda turn: low + (high - low) * max(0.0, math.cos(math.radians(min(90.0, abs(turn) / wide * 90)))) ** 1.6 * (0.86 + 0.14 * math.cos(math.radians(turn * 18)))


DAISY, ROSE, VIOLET = Bloom((234, 232, 226), (226, 172, 44), 11, 0.019), Bloom((176, 26, 42), (112, 10, 26), 6, 0.019), Bloom((112, 78, 178), (232, 206, 92), 5, 0.016)


def wreath(title, words, *bloom, leaf=0.024):
    return Crown(title, words, lambda turn: 0.007, 0.007, 0.0, 0.5, "leaf", bloom=bloom, leaf=leaf)


CROWNS = {
    "daisies": wreath("a wreath of daisies", r"dais(?:y|ies)|chamomiles?|camomiles?|marguerites?", DAISY),
    "roses": wreath("a wreath of roses", r"roses?|poppy|poppies|carnations?", ROSE),
    "violets": wreath("a wreath of violets", r"violets?|bluebells?|cornflowers?|lavender|forget-me-nots?", VIOLET),
    "sunflowers": wreath("a wreath of sunflowers", r"sunflowers?|marigolds?|buttercups?|dandelions?", Bloom((230, 176, 36), (92, 56, 24), 13, 0.022)),
    "flowers": wreath("a wreath of flowers", r"(?:wild ?)?flowers?|flowery|blossoms?|blooms?", DAISY, ROSE, VIOLET),
    "laurel": wreath("a wreath of leaves", r"laurels?|leaves|leafy|oak|ivy|olive|bay|holly|mistletoe", leaf=0.036),
    "spiked": Crown("a spiked crown", r"spik(?:ed|y)|thorn(?:s|ed|y)?|jagged|dark lord'?s?|evil|tall", tips(10, 0.095, 0.02, 0.012, 1.7), 0.018, 0.16, metal="steel", stones=(("onyx", (0,), 0.0085, 0.0),), many=80),
    "tiara": Crown("a tiara", r"tiaras?", bow(0.05, 0.008), 0.008, 0.04, metal="silver", stones=(("sapphire", (0,), 0.007, 0.45), ("pearl", (-40, -20, 20, 40), 0.0042, 0.95))),
    "diadem": Crown("a diadem", r"diadems?", bow(0.034, 0.015, 60), 0.015, 0.02, stones=(("ruby", (0,), 0.0085, 0.3),)),
    "circlet": Crown("a circlet", r"circlets?|headbands? of metal|coronets?", lambda turn: 0.011 + 0.011 * max(0.0, 1 - abs(turn) / 16), 0.011, 0.0, stones=(("sapphire", (0,), 0.0065, 0.3),)),
    "crown": Crown("a crown", r"crown(?:s|ed)?", tips(8, 0.062, 0.03), 0.02, 0.1, stones=(("ruby", (0, 90, 180, -90), 0.0075, 0.0), ("sapphire", (45, 135, -135, -45), 0.0065, 0.0), ("pearl", tuple(range(-180, 180, 45)), 0.0055, 1.0))),
}


def beaten(u, v):
    """Metal: bright streaks up and down, dark along both edges"""
    return 128 + 34 * math.sin(u * math.tau * 8) * math.sin(u * math.tau * 3 + 1) - 62 * max(0, 1 - v / 0.1) - 30 * max(0, 1 - (1 - v) / 0.08) + 30 * max(0, 1 - abs(v - 0.42) / 0.05), "skin"


def green(u, v):
    """A leaf: a light vein in its middle, dark at the stalk"""
    return 118 + 40 * v - 46 * abs(u - 0.5) + 34 * max(0, 1 - abs(u - 0.5) / 0.08), "skin"


def petals(many):
    return lambda u, v: (96 + 62 * abs(math.sin(math.pi * u * many)) ** 0.7 - 34 * max(0, v - 0.55), "skin")


def cut(u, v):
    """A stone: light above, dark below"""
    return 70 + 120 * max(0.0, 1 - math.hypot(u - 0.35, v - 0.72) / 0.45) + 45 * v, "skin"


def ring(skull, seat):
    """(the way around a head: turn -> its place (x, y, z) on an even oval that nothing of the head looks through, how large it is: 1 is a man)"""
    seat = max(seat, 1 - 0.085 / (skull.top - skull.eyes))  # a big beard makes the eyes seem lower than they are
    low, high = 0.8 * seat, seat  # it sits a little lower behind
    spots = {turn: skull.on(turn, low + (high - low) * (1 + math.cos(math.radians(turn))) / 2) for turn in range(-180, 180, 12)}
    front, back = spots[0], spots[-180]
    middle, deep = (front[1] + back[1]) / 2, (front[1] - back[1]) / 2
    wide = max(abs(spots[turn][0]) for turn in (-96, -84, 84, 96) if turn in spots)
    more = max(1.0, *(math.hypot(x / wide, (y - middle) / deep) for turn, (x, y, z) in spots.items() if not 70 < abs(turn) < 125)) * (1 + 0.004 * skull.size / wide)
    tall = lambda turn: back[2] + (front[2] - back[2]) * (1 + math.cos(math.radians(turn))) / 2

    def at(turn, out=0.0, up=0.0):
        a = math.radians(turn)
        return math.sin(a) * (wide * more + out), middle + math.cos(a) * (deep * more + out), tall(turn) + up
    return at, min(1.35, max(0.7, wide * more / 0.1))


def grown(kind, at, size, tint):
    """A wreath: [(sheet, part)] of its leaves and of what flowers between them. tint: the color that was asked for, or None"""
    leaves, chance = Lock.on(limbs.Sheet(32, 64, LEAF if kind.bloom or not tint else tint), green), random.Random(kind.title)
    for ring, (side, away) in enumerate(((1, 0.62), (-1, 0.5), (1, 0.15))):  # they point along the wreath, upwards and downwards from it
        for n in range(26):
            turn, long = (n + ring / 3) * 360 / 26 - 180, kind.leaf * size * chance.uniform(0.82, 1.15)
            lift = side * math.radians(chance.uniform(16, 44)) if away < 0.6 or side > 0 else -0.4
            middle, a = at(turn, 0.002 * size, 0.0), math.radians(turn)
            ahead, out = (math.cos(a) * math.cos(lift), -math.sin(a) * math.cos(lift), math.sin(lift)), (math.sin(a), math.cos(a), 0.0)
            across = (-math.cos(a) * math.sin(lift), math.sin(a) * math.sin(lift), math.cos(lift))
            put = lambda x, y, z: tuple(m + p * x + q * y + r * z for m, p, q, r in zip(middle, across, ahead, out))
            wide = long * 0.24
            leaves.grid([[put(side_ * wide * w, long * far, away * long * far * (1 - 0.35 * far) + 0.0035 * size - 0.12 * long * abs(side_) * w) for side_ in (-1, 0, 1)] for far, w in ((0.0, 0.2), (0.35, 1.0), (0.7, 0.75), (1.0, 0.04))], "all", both=True)
    out = [(leaves.sheet, leaves.part)]
    for k, bloom in enumerate(kind.bloom):
        crowned, heart = Lock.on(limbs.Sheet(128, 32, tint or bloom.petals), petals(bloom.many)), Lock.on(limbs.Sheet(32, 32, bloom.heart), cut)
        for n in range(k, 14, len(kind.bloom)):
            turn, wide, spin = n * 360 / 14 - 180 + chance.uniform(-4, 4), bloom.wide * size * chance.uniform(0.85, 1.12), chance.uniform(0, math.tau)
            middle, a, up = at(turn, 0.011 * size, chance.uniform(-0.003, 0.006) * size), math.radians(turn), math.radians(24)
            right, ahead = (math.cos(a), -math.sin(a), 0.0), (math.sin(a) * math.cos(up), math.cos(a) * math.cos(up), math.sin(up))
            high = (-math.sin(a) * math.sin(up), -math.cos(a) * math.sin(up), math.cos(up))
            put = lambda x, y, z: tuple(m + p * x + q * y + r * z for m, p, q, r in zip(middle, right, high, ahead))
            turns = [math.tau * i / (bloom.many * 4) for i in range(bloom.many * 4 + 1)]
            edge = lambda t: 1 - 0.34 * abs(math.cos(t * bloom.many / 2)) ** 3
            crowned.grid([[put(math.sin(t + spin) * wide * r * (edge(t) if r > 0.5 else 1), math.cos(t + spin) * wide * r * (edge(t) if r > 0.5 else 1), z * wide) for t in turns] for r, z in ((1.0, 0.16), (0.6, 0.02), (0.05, -0.12))], "all", both=True)
            heart.grid([[put(math.sin(t) * wide * r, math.cos(t) * wide * r, z * wide) for t in (math.tau * i / 8 for i in range(9))] for r, z in ((0.3, -0.04), (0.22, 0.14), (0.02, 0.2))], "all", both=True)
        out += [(crowned.sheet, crowned.part), (heart.sheet, heart.part)]
    return out


def crown(form, faces, tint=None, much=1.0, brow=None):
    """-> [(limbs.Sheet, glb.Part)] for a head. faces: its surface, see limbs.surface; tint: the color of its metal; much: how high it is;
    brow: (how far to the front its skull goes, how high its eyes and its top are) for a head that isn't a human's"""
    if brow:
        faces = [face for face in faces if all(p[1] <= brow[0] for p in face)]
    kind, skull = CROWNS[form], Skull(faces)
    if brow:
        skull.eyes, skull.top = brow[1:]
        skull.middle = 0.0, brow[0] * 0.35, skull.eyes
    (at, size), out = ring(skull, kind.seat), []
    metal = Lock.on(limbs.Sheet(256, 64, TWIG if kind.metal == "leaf" else tint), beaten)
    turns = [-180 + 360 * n / kind.many for n in range(kind.many + 1)]
    tall = lambda turn: max(kind.band, kind.high(turn if turn < 180 else -180) * (much if kind.high(0) > 0.03 else 1)) * size
    rows = []
    for t in (0.0, 0.5, 1.0):
        rows.append([at(turn, 0.0015 * size + kind.out * up, up - 0.004 * size) for turn in turns for up in (kind.band * size * t * 2 if t <= 0.5 else tall(turn),)])
    metal.grid(rows, "all", both=True)
    out.append((metal.sheet, metal.part))
    for name in dict.fromkeys(stone[0] for stone in kind.stones):
        one = Lock.on(limbs.Sheet(32, 32, STONES[name]), cut)
        for _, places, wide, where in (stone for stone in kind.stones if stone[0] == name):
            for turn in places:
                up = kind.band * size / 2 if not where else tall(turn) * where
                middle, side, away = at(turn, 0.0015 * size + kind.out * up, up - 0.004 * size), math.radians(turn), wide * size
                put = lambda x, y, z: (middle[0] + math.cos(side) * x + math.sin(side) * y, middle[1] - math.sin(side) * x + math.cos(side) * y, middle[2] + z)
                net = [[put(math.cos(a) * r * away, math.sqrt(max(0.0, 1 - r * r)) * away * (0.55 if not where or where < 1 else 1) * way, math.sin(a) * r * away) for a in (math.tau * n / 8 for n in range(9))]
                       for r, way in ((1.0, 1), (0.72, 1), (0.02, 1))]
                if where >= 1:  # it is seen from behind, too
                    net = [[put(math.cos(a) * r * away, -math.sqrt(max(0.0, 1 - r * r)) * away, math.sin(a) * r * away) for a in (math.tau * n / 8 for n in range(9))] for r in (0.02, 0.72)] + net
                one.grid(net, "all")
        out.append((one.sheet, one.part))
    if kind.metal == "leaf":
        out += grown(kind, at, size, tint if tint != LEAF else None)
    for _, part in out:
        part.soft = None  # nothing of it swings
    return out
