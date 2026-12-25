"""Whole heads that are no human's: the rings of a head from its neck to the tip of its snout stand in HEADS, and what sits on it. A new one is one more entry. All of it is painted in the colors
of its wearer: hide in that of the skin, horn, spikes and teeth in that of the hair, eyes in the first one of the tattoos. races.py puts them on a body."""
import math
from typing import NamedTuple

import glb
import limbs
from bodyforms import scale
from hairforms import normals
from limbs import add, grain, through

SIDES = 20


class Ring(NamedTuple):
    """One cut through a head, across the way it goes. In meters for a man; 0, 0, 0 is where head and neck meet"""
    y: float  # to the front
    z: float  # up
    wide: float  # half of it
    up: float  # from the middle to the top
    down: float  # and to the bottom
    square: float = 2.0  # 2 is round, 4 nearly a box
    lean: float = 0.0  # degrees: 0 cuts a snout that goes forward, 90 a neck that goes up


class Head(NamedTuple):
    title: str
    rings: tuple  # of Ring, from the neck to the tip
    mouth: tuple  # (from, to): where along the rings it is open, 0 to 1
    lip: float  # how high the mouth lies: 0 is the bottom, 0.5 the top
    eye: tuple  # (along, around: 0.5 is the top), its size
    size: float
    nose: tuple  # (along, around) of a nostril
    brow: float = 0.014  # how far it stands out over the eyes
    teeth: int = 7  # on each side
    scales: tuple = (13, 30)  # around, along
    crest: str = ""  # a key of CRESTS


def spikes(head, put):
    """Down the middle of the skull, and two small ones over each eye, which show from the front, too"""
    for n in range(7):
        t = 0.07 + n * 0.058
        put(t, 0.5, 0.036 + 0.03 * math.sin(math.pi * (n + 0.5) / 7), 0.0105, (0, -0.65, 1.0), 0.45)
    for side in (-1, 1):
        put(0.415, 0.5 + side * 0.105, 0.034, 0.0075, (0.35 * side, -0.7, 0.8), 0.7)
        put(0.36, 0.5 + side * 0.13, 0.026, 0.0065, (0.55 * side, -0.8, 0.6), 0.7)


def horns(head, put):
    """Two that go back from the brow, and small ones behind the jaw"""
    for side in (-1, 1):
        put(0.36, 0.5 + side * 0.13, 0.085, 0.012, (0.25 * side, -1, 0.45), 1.0)
        put(0.3, 0.5 + side * 0.24, 0.034, 0.008, (0.7 * side, -1, 0.1), 1.0)
        put(0.28, 0.5 + side * 0.33, 0.026, 0.007, (0.8 * side, -0.8, -0.3), 1.0)


def fan(head, put):
    """A frill on both sides"""
    for side in (-1, 1):
        for n in range(5):
            put(0.27, 0.5 + side * (0.09 + 0.062 * n), 0.082 - 0.009 * abs(n - 1.5), 0.0065, (side * (0.35 + 0.2 * n), -0.75, 0.75 - 0.4 * n), 1.0)
        put.web([(0.27, 0.5 + side * (0.09 + 0.062 * n), 0.07 - 0.009 * abs(n - 1.5), (side * (0.35 + 0.2 * n), -0.75, 0.75 - 0.4 * n)) for n in range(5)])


CRESTS = {"spikes": spikes, "horns": horns, "fan": fan}

SNOUT = (Ring(-0.03, -0.075, 0.062, 0.062, 0.062, lean=80), Ring(-0.028, -0.03, 0.058, 0.066, 0.058, lean=66), Ring(-0.012, 0.022, 0.07, 0.086, 0.062, 2.0, 38), Ring(0.018, 0.05, 0.085, 0.083, 0.066, 2.0, 14),
         Ring(0.054, 0.053, 0.083, 0.075, 0.062, 2.0, 4), Ring(0.09, 0.045, 0.064, 0.053, 0.054, 2.2), Ring(0.124, 0.034, 0.05, 0.037, 0.045, 2.4, -4), Ring(0.16, 0.024, 0.042, 0.031, 0.037, 2.5, -6),
         Ring(0.196, 0.016, 0.037, 0.029, 0.031, 2.5, -6), Ring(0.228, 0.011, 0.033, 0.028, 0.026, 2.4, -6), Ring(0.25, 0.008, 0.021, 0.019, 0.018, 2.2, -6))
HEADS = {
    "lizard": Head("the head of a lizard", SNOUT, (0.5, 0.985), 0.245, (0.43, 0.335), 0.0155, (0.93, 0.43), crest="spikes"),
    "horned lizard": Head("the head of a lizard with horns", SNOUT, (0.5, 0.985), 0.245, (0.43, 0.335), 0.0155, (0.93, 0.43), brow=0.018, crest="horns"),
    "frilled lizard": Head("the head of a lizard with a frill", SNOUT, (0.5, 0.985), 0.245, (0.43, 0.335), 0.0155, (0.93, 0.43), crest="fan"),
    "smooth lizard": Head("the head of a lizard without spikes", SNOUT, (0.5, 0.985), 0.245, (0.43, 0.335), 0.0155, (0.93, 0.43)),
}


def near(a, b, wide):
    return math.exp(-((a - b) / wide) ** 2)


class Built:
    """A head as a surface: self.spot(t, u) is a place on it, t from the neck to the tip, u around it from the throat (0) over its right cheek and the top (0.5)"""
    def __init__(self, head, slim=1.0):
        self.head, self.slim = head, slim
        self.stops = [[(n / (len(head.rings) - 1), v) for n, v in enumerate(row)] for row in zip(*head.rings)]

    def spot(self, t, u, out=0.0):
        head = self.head
        y, z, wide, up, down, square, lean = (through(row, t) for row in self.stops)
        a = 2 * math.pi * u
        x, h = -math.sin(a), -math.cos(a)
        x, h = (math.copysign(abs(v) ** (2 / square), v) for v in (x, h))
        side = min(u, 1 - u)
        more = 1 - 0.13 * near(side, head.lip, 0.028) * min(1, max(0, (t - head.mouth[0] + 0.03) / 0.05))  # the mouth
        ridge = head.brow * near(t, head.eye[0] + 0.005, 0.07) * near(side, head.eye[1] + 0.065, 0.04) - 0.006 * near(t, head.eye[0], 0.045) * near(side, head.eye[1], 0.045)
        bump = 0.0045 * near(t, head.nose[0], 0.025) * near(side, head.nose[1], 0.035)
        jaw = 0.006 * near(t, head.mouth[0] - 0.05, 0.06) * near(side, 0.2, 0.06)
        far = out + ridge + bump + jaw
        across, high = x * wide * more * self.slim, h * (up if h > 0 else down) * more
        long = math.hypot(across, high) or 1
        across, high = across + across / long * far, high + high / long * far
        b = math.radians(lean)
        return across, y - math.sin(b) * high, z + math.cos(b) * high


def hide(head, seed=4):
    soft, fine = grain(seed, 7, 9), grain(seed + 1, 60, 60)
    around, along = head.scales

    def paint(u, v):
        side, belly = min(u, 1 - u), max(0.0, 1 - min(u, 1 - u) / 0.2)
        light = 136 + 30 * belly + 14 * soft(u, v) + 7 * fine(u, v) - 40 * near(side, 0.5, 0.1)
        light += 17 * max(-0.75, scale(u, v, around * 2, along * 1.6) if v > 0.45 else scale(u, v, around * 1.5, along * 1.25)) * (1 - 0.6 * belly)
        light += 12 * belly * scale(0.25, v, 1, along * 0.9)
        light -= 78 * near(side, head.lip, 0.011) * min(1, max(0, (v - head.mouth[0]) / 0.02))
        light += 16 * near(side, head.lip + 0.035, 0.016) * min(1, max(0, (v - head.mouth[0]) / 0.03))
        light -= 105 * near(v, head.nose[0], 0.009) * near(side, head.nose[1], 0.017)
        light -= 72 * near(v, head.eye[0], 0.036) * near(side, head.eye[1], 0.036)
        return light, "skin"
    return paint


def eye(u, v):
    """u around, v from its edge to its middle; the slit goes up and down"""
    a, r = 2 * math.pi * u, 1 - v
    x, y = math.cos(a) * r, math.sin(a) * r
    slit = math.exp(-(x / (0.13 * max(0.05, 1 - (y / 0.85) ** 2))) ** 2) if abs(y) < 0.85 else 0
    light = 175 + 40 * v - 90 * max(0, r - 0.8) / 0.2
    return (light - 200 * slit) + 70 * max(0, 1 - math.hypot(x - 0.35, y - 0.4) / 0.2), "tattoo1"


def horny(u, v):
    return 96 + 90 * v + 14 * math.sin(v * 40) * (1 - v) - 30 * max(0, 1 - v / 0.15), "hair"


def web_(u, v):
    return 150 - 60 * v + 40 * abs(math.sin(u * math.pi * 4)) - 40 * max(0, (v - 0.85) / 0.15), "tattoo1"


def tooth(u, v):
    return 236 - 60 * max(0, 1 - v / 0.3), "hair"


def built(form, slim=1.0, size=1.0):
    """-> [(limbs.Sheet, glb.Part)]: one picture, one surface. slim: how wide it is, less for women"""
    head = HEADS[form]
    one, sheet = Built(head, slim), limbs.Sheet(256, 256)  # every head has one of its own in the hak
    for name, wide, paint in (("hide", 140, hide(head)), ("horn", 24, horny), ("eye", 28, eye), ("tooth", 12, tooth), ("web", 20, web_)):
        sheet.field(name, wide, paint)
    limb = limbs.Limb([(0, 0, 0), (0, 0.1, 0)], ())
    limb.onto(sheet)
    part, many = limb.part, 30

    def surface(rows, field, vs, away=None):
        first, wide = len(part.spots), len(rows[0])
        faces = [f for k in range(len(rows) - 1) for n in range(wide - 1) for f in ((k * wide + n, k * wide + n + 1, (k + 1) * wide + n + 1), (k * wide + n, (k + 1) * wide + n + 1, (k + 1) * wide + n))]
        spots = [p for row in rows for p in row]
        ways = normals(spots, [f for f in faces if len({spots[k] for k in f}) == 3])
        if away and sum(sum((p - q) * w for p, q, w in zip(spot, away, way)) for spot, way in zip(spots, ways)) < 0:
            ways = [tuple(-v for v in way) for way in ways]
        for n, (spot, way) in enumerate(zip(spots, ways)):
            limb.corner(spot, way, sheet.at(field, n % wide / (wide - 1), vs[n // wide]), {})
        for f in faces:
            limb.face(*(first + k for k in f))

    ts = [n / many for n in range(many + 1)]
    rows = [[one.spot(t, n / SIDES) for n in range(SIDES + 1)] for t in ts]
    tip = tuple(sum(p[k] for p in rows[-1][:-1]) / SIDES for k in range(3))
    surface([*rows, [add(tip, (0, 1, 0), 0.006)] * (SIDES + 1)], "hide", [*(0.985 * t for t in ts), 1.0], (0, 0.05, 0.03))

    def away_from(t, u):
        return glb.unit(limbs.less(one.spot(t, u, 0.01), one.spot(t, u)))

    def put(t, u, long, radius, way, flat):
        """A spike or a horn that leaves the head at (t, u)"""
        root = one.spot(t, u, -0.006)
        way = glb.unit(way)
        end = add(root, way, long)
        limb.cone("horn", root, end, radius, {}, 7, add(add(root, way, long * 0.55), away_from(t, u), long * 0.16), flat, 3)

    def web(ribs):
        """Skin between spikes that stand side by side: [(t, u, how far out it reaches, which way)]"""
        ends = [(one.spot(t, u, -0.004), add(one.spot(t, u, -0.004), glb.unit(way), long)) for t, u, long, way in ribs]
        rows = [[], [], []]
        for n, rib in enumerate(ends):
            between = tuple(tuple((p + q) / 2 for p, q in zip(a, b)) for a, b in zip(rib, ends[n + 1])) if n + 1 < len(ends) else None
            for (root, end), much in ((rib, 1.0), *([(between, 0.8)] if between else [])):  # it hangs in between
                for k, row in enumerate(rows):
                    row.append(tuple(a + (b - a) * much * k / 2 for a, b in zip(root, end)))
        for away in ((0, 1, 0), (0, -1, 0)):  # seen from both sides
            middle = rows[1][len(rows[1]) // 2]
            surface([[add(p, away, 0.0008) for p in row] for row in rows], "web", (0.0, 0.5, 1.0), add(middle, away, -1))
    put.web = web
    for side in (0, 1):
        t, u = head.eye
        u = 1 - u if side else u
        way, middle = away_from(t, u), one.spot(t, u, -head.size * 0.42)
        right = glb.unit(limbs.cross((0, 0, 1), way))
        up = limbs.cross(way, right)
        net = [[add(add(add(middle, right, math.cos(a) * r * head.size), up, math.sin(a) * r * head.size), way, math.sqrt(max(0, 1 - r * r)) * head.size) for a in (2 * math.pi * n / 12 for n in range(13))] for r in (1, 0.8, 0.45, 0.02)]
        surface(net, "eye", [1 - r for r in (1, 0.8, 0.45, 0.02)], add(middle, way, -head.size))
        for n in range(head.teeth):
            s = head.mouth[0] + 0.09 + (head.mouth[1] - head.mouth[0] - 0.13) * n / max(1, head.teeth - 1)
            for low in (0, 1):
                s2 = s + low * 0.02
                at = head.lip + (0.016 if low == 0 else -0.016)
                root = one.spot(s2, 1 - at if side else at, -0.0015)
                long = (0.0085 if n % 3 else 0.012) * (1 if low == 0 else 0.7)
                limb.cone("tooth", root, add(root, (0, 0, -1 if low == 0 else 1), long), 0.0026, {}, 4)
    if head.crest:
        CRESTS[head.crest](head, put)
    part.links, part.soft = [], None
    part.spots = [tuple(v * size for v in p) for p in part.spots]
    return [(sheet, part)]
