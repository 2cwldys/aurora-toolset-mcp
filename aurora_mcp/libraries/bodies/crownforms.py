"""Crowns for heads: what there is stands in CROWNS, a new one is one more entry: a ring around the head that follows its measures, whatever its race, with a height all around, tips and stones.
growths.py understands the words and makes the head they sit on; limbs.py paints and joins. A helmet would take the whole head away, a crown on a head of its own doesn't."""
import math
from typing import Callable, NamedTuple

import limbs
from hairforms import Lock, Skull

STONES = {"ruby": (190, 22, 34), "sapphire": (34, 70, 196), "emerald": (24, 140, 66), "pearl": (226, 222, 212), "onyx": (30, 28, 34)}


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


def tips(many, high, low, front=0.0, sharp=1.0):
    """So many points all around, the first in front. front: how much higher that one is"""
    def at(turn):
        t = abs((turn * many / 360 + 0.5) % 1 - 0.5) * 2  # 0 on a tip, 1 between two
        return low + (high - low) * (1 - t) ** sharp + front * max(0.0, 1 - abs(turn) / 24)
    return at


def bow(high, low, wide=95):
    """Highest in front and only a ring behind"""
    return lambda turn: low + (high - low) * max(0.0, math.cos(math.radians(min(90.0, abs(turn) / wide * 90)))) ** 1.6 * (0.86 + 0.14 * math.cos(math.radians(turn * 18)))


CROWNS = {
    "spiked": Crown("a spiked crown", r"spik(?:ed|y)|thorn(?:s|ed|y)?|jagged|dark lord'?s?|evil|tall", tips(10, 0.095, 0.02, 0.012, 1.7), 0.018, 0.16, metal="steel", stones=(("onyx", (0,), 0.0085, 0.0),), many=80),
    "tiara": Crown("a tiara", r"tiaras?", bow(0.05, 0.008), 0.008, 0.04, metal="silver", stones=(("sapphire", (0,), 0.007, 0.45), ("pearl", (-40, -20, 20, 40), 0.0042, 0.95))),
    "diadem": Crown("a diadem", r"diadems?", bow(0.034, 0.015, 60), 0.015, 0.02, stones=(("ruby", (0,), 0.0085, 0.3),)),
    "circlet": Crown("a circlet", r"circlets?|headbands? of metal|coronets?", lambda turn: 0.011 + 0.011 * max(0.0, 1 - abs(turn) / 16), 0.011, 0.0, stones=(("sapphire", (0,), 0.0065, 0.3),)),
    "crown": Crown("a crown", r"crown(?:s|ed)?", tips(8, 0.062, 0.03), 0.02, 0.1, stones=(("ruby", (0, 90, 180, -90), 0.0075, 0.0), ("sapphire", (45, 135, -135, -45), 0.0065, 0.0), ("pearl", tuple(range(-180, 180, 45)), 0.0055, 1.0))),
}


def beaten(u, v):
    """Metal: bright streaks up and down, dark along both edges"""
    return 128 + 34 * math.sin(u * math.tau * 8) * math.sin(u * math.tau * 3 + 1) - 62 * max(0, 1 - v / 0.1) - 30 * max(0, 1 - (1 - v) / 0.08) + 30 * max(0, 1 - abs(v - 0.42) / 0.05), "skin"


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
    metal = Lock.on(limbs.Sheet(256, 64, tint), beaten)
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
    for _, part in out:
        part.soft = None  # nothing of it swings
    return out
