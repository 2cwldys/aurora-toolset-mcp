"""Hair and beards for heads of the game: what there is stands in HAIR and BEARDS, a new one is one more entry. Each is a function that gets the measures of a head (Skull) and gives surfaces.
They follow the head they grow on, whatever its race. growths.py understands the words and makes the head; limbs.py paints and joins."""
import functools
import math
import random
from typing import Callable, NamedTuple

import glb
import limbs
from limbs import add, grain, through

unit = glb.unit


# how high the nose is on heads of the game whose fringe or bun stands out farther than it, in meters. Without this a patch sat in the hair above the forehead
NOSES = {"pfa0_head004": 0.021, "pfa0_head008": 0.021, "pme0_head012": 0.023, "pfe0_head001": 0.026, "pfe0_head002": 0.027, "pfg0_head002": 0.038, "pfg0_head004": 0.036, "pfh0_head010": 0.027,
         "pfo0_head004": 0.084, "pfo0_head005": 0.084}


class Skull:
    """Where things are on a head: x to the right, y to the front, z up. faces: [(spot, spot, spot)] without old hair, see limbs.surface; name: of the head, for NOSES"""
    def __init__(self, faces, name=""):
        self.faces = faces
        spots = [p for face in faces for p in face]
        self.top = max(p[2] for p in spots)
        front = max(p[1] for p in spots)
        self.chin = min((p[2] for p in spots if abs(p[0]) < 0.03 and p[1] > 0.45 * front), default=min(p[2] for p in spots))
        high, crown = self.top - self.chin, max((p[2] for p in spots if abs(p[0]) < 0.045 and p[1] > 0), default=self.top)
        low, up = (NOSES[name] - 0.002, NOSES[name] + 0.002) if name in NOSES else (self.chin + 0.22 * high, self.chin + 0.6 * high)
        high = (crown if self.top - crown > 0.03 else self.top) - self.chin  # the rods in a bun and the tip of a hat are no part of the skull
        self.nose = max((p for p in spots if abs(p[0]) < 0.02 and low < p[2] < up), key=lambda p: p[1], default=(0.0, front, self.chin + 0.4 * high))
        self.mouth = self.nose[2] - 0.45 * (self.nose[2] - self.chin)
        self.eyes = self.nose[2] + 0.13 * high
        self.level = (self.chin + high - self.eyes) / max(0.01, self.top - self.eyes)  # the height of the skull itself for on(): 1, or less under rods and hats
        wide = 0.9 * max(abs(p[0]) for p in spots)
        ears = [math.degrees(math.atan2(abs(p[0]), p[1] - 0.25 * self.nose[1])) for p in spots if self.mouth < p[2] < self.eyes + 0.1 * high and abs(p[0]) > wide]
        self.ear = min(104.0, max(74.0, min(ears, default=90.0) - 5))  # degrees from the front, where whiskers end: right before the ear
        above = [p for p in spots if p[2] > self.eyes]
        self.middle = 0.0, (min(p[1] for p in above) + max(p[1] for p in above)) / 2, self.eyes + 0.2 * (self.top - self.eyes)
        self.size = high / 0.235  # 1 is a man
        self.haired = False  # whether hair grows above the ears. A beard runs into it, and gets thin on a bald head

    @functools.lru_cache(maxsize=4096)
    def far(self, start, way):
        axis = 2 if not way[2] else 0 if not way[0] else None
        return limbs.one_ray(self.slices(axis), start, way) if axis is not None and start != self.middle else limbs.farthest(self.seen_from(start), way)

    @functools.lru_cache(maxsize=2)
    def slices(self, axis):
        return limbs.slices(self.faces, axis)

    @functools.lru_cache(maxsize=16)
    def seen_from(self, start):
        return limbs.seen_from(self.faces, start)

    def on(self, turn, height, out=0.0):
        """A place on the head. turn: degrees, 0 is the front, 90 the right side, 180 behind; height: 0 at the eyes, 1 on top; out: how far above the skin"""
        x, y, z = self.middle
        a, goal, tilt = math.radians(turn), self.eyes + height * (self.top - self.eyes), 0.0
        flat = math.sin(a), math.cos(a)

        def ray(tilt):
            way = unit((flat[0] * math.cos(tilt), flat[1] * math.cos(tilt), math.sin(tilt)))
            return way, self.far((x, y, z), tuple(round(v, 4) for v in way)) or 0.09 * self.size
        for _ in range(4):  # the ray that ends at that height
            way, r = ray(tilt)
            tilt = max(-1.35, min(1.5, tilt + math.atan2(goal - (z + way[2] * r), max(0.03, r * math.cos(tilt)))))
        way, r = ray(tilt)
        return tuple(p + q * (r + out) for p, q in zip((x, y, z), way))


    def lowest(self, turn, height):
        """The height, or the one above it where the neck is still as wide as further up. Below that is its end: a corner of the hair would lie under the neck and stick out as a strand"""
        wide = lambda height: math.dist(self.on(turn, height)[:2], self.middle[:2])
        if height > -0.3 or not (usual := wide(-0.3)):
            return height
        return next((h for h in (height + 0.02 * n for n in range(30)) if h < -0.3 and wide(h) > 0.72 * usual), -0.3)

    def cover(self, rows, least, still=lambda k, n: False):
        """The same net with its corners pushed out until no edge of the head looks through between them. still: which corners stay, for ears look out of the hair"""
        away = lambda spot: math.dist(spot, self.middle)
        rows = [list(row) for row in rows]
        for _ in range(2):
            push = {}
            for k in range(len(rows) - 1):
                for n in range(len(rows[0]) - 1):
                    for corners in (((k, n), (k, n + 1)), ((k, n), (k + 1, n)), ((k, n), (k + 1, n + 1)), ((k + 1, n), (k, n + 1))):
                        a, b = (rows[i][j] for i, j in corners)
                        spot = tuple((p + q) / 2 for p, q in zip(a, b))
                        far = self.far(self.middle, tuple(round(v, 4) for v in unit(limbs.less(spot, self.middle)))) or 0
                        if (more := far + least - away(spot)) > 0:
                            for corner in (c for c in corners if not still(*c)):
                                push[corner] = max(push.get(corner, 0), min(more, 0.012 * self.size))
            wide = len(rows[0]) - 1
            for (k, n), more in push.items():
                for n in {n, wide - n} if n in (0, wide) else {n}:  # where it closes both ends stay together
                    rows[k][n] = add(rows[k][n], unit(limbs.less(rows[k][n], self.middle)), more)
        return rows


HAIRLINE = ((0, 0.6), (26, 0.63), (45, 0.5), (62, 0.4), (76, 0.02), (88, 0.12), (104, 0.24), (124, -0.02), (145, -0.38), (180, -0.52))  # (degrees from the front, height)


SWEPT = ((0, 0.66), (20, 0.7), (40, 0.62), (60, 0.44), (76, 0.02), (88, 0.12), (104, 0.24), (124, -0.02), (145, -0.42), (180, -0.6))
PULLED = ((0, 0.6), (22, 0.63), (42, 0.52), (60, 0.38), (76, 0.02), (88, 0.12), (104, 0.24), (124, 0.02), (145, -0.34), (180, -0.5))
PARTED = ((0, 0.62), (24, 0.52), (42, 0.38), (60, 0.2), (76, -0.12), (92, -0.16), (110, -0.22), (145, -0.48), (180, -0.6))
TOUSLED = ((0, 0.5), (26, 0.46), (45, 0.36), (62, 0.24), (76, -0.04), (92, 0.0), (110, -0.1), (145, -0.45), (180, -0.6))
OPEN = ((0, 0.74), (16, 0.68), (34, 0.54), (52, 0.36), (70, 0.1), (88, 0.12), (104, 0.24), (124, -0.02), (145, -0.38), (180, -0.52))  # it falls to both sides
FRINGE = ((0, 0.27), (30, 0.25), (48, 0.2), (62, 0.08), (76, 0.02), (88, 0.12), (104, 0.24), (124, -0.02), (145, -0.38), (180, -0.52))


# ---- paint ------------------------------------------------------------------------------------------------------------
def strands(seed=3, many=52):
    """Hair that runs along v: strands that lie in locks, dark between two of them, and that bend a little"""
    fine, lock, shine, bend = grain(seed, many, 7), grain(seed + 1, 15, 4), grain(seed + 2, 5, 4), grain(seed + 3, 4, 3)

    def paint(u, v):
        u += 0.022 * bend(u, v)
        one = lock(u, v)
        return 108 + 44 * fine(u, v) + 26 * one - 34 * max(0, -one - 0.25) + 26 * shine(u, v) * math.sin(math.pi * v) - 26 * max(0, 1 - v / 0.1), "hair"
    return paint


def plaited(knots, seed=5):
    """A braid: strands that go over each other"""
    fine = grain(seed, 40, 30)

    def paint(u, v):
        x = abs(2 * (u * 2 % 1) - 1)
        wave = (v * knots + 0.5 * x) % 1
        return 142 - 92 * max(0, 1 - min(wave, 1 - wave) / 0.16) + 22 * fine(u, v) + 14 * math.sin(math.pi * wave) - 20 * x, "hair"
    return paint


def dark(u, v):
    return 34 + 20 * math.sin(math.pi * v), "hair"


def bare(u, v):
    """Where hair is parted: the skin in the shadow between the two sides"""
    side = abs(2 * u - 1)
    return (22, "hair") if side > 0.62 - 0.2 * v else (96 - 56 * side ** 2 - 34 * v, "skin")


STEPS = (0.0, 0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98, 1.0)
# How light hair is at each of STEPS where nothing else grows beside it. In the middle of the 52 heads of the game that have some it is 10, 20, 29, 44, 70, 105, 147. A little calmer here, for ours is all strands.
# White hair of the game is one flat white from 90 on, so what is painted lighter has no strands any more
USUAL = (6, 15, 24, 32, 44, 63, 88, 120, 170)


def shades(light, numbers):
    """How light the hair of a picture is at each of STEPS, or None if there is none to speak of"""
    many = light.histogram(numbers.point([255 if n == limbs.DYE["hair"] else 0 for n in range(256)]))
    if (whole := sum(many)) < 0.02 * light.width * light.height:
        return None
    out, seen, value = [], 0, 0
    for step in STEPS:
        while value < 255 and seen + many[value] <= step * whole:
            seen += many[value]
            value += 1
        out.append(value)
    return out


def as_light_as(pieces, goal):
    """New hair gets the light and the dark strands of the hair beside it, and a braid as much as what it hangs from. goal: shades() of that"""
    for (light, numbers), (left, low, wide, high) in [((sheet.light, sheet.numbers), field) for sheet, _ in pieces for name, field in sheet.fields.items() if name != "band"]:
        place = left, light.height - low - high, left + wide, light.height - low
        its, whose = light.crop(place), numbers.crop(place)
        if not (now := shades(its, whose)):
            continue
        stops = [(a, b) for n, (a, b) in enumerate(zip(now, goal)) if not n or a > now[n - 1]]

        def new(v):
            (a, x), (b, y) = next(((p, q) for p, q in zip(stops, stops[1:]) if v <= q[0]), (stops[-1], stops[-1]))
            return round(x + (y - x) * min(1, max(0, (v - a) / max(1, b - a))))
        light.paste(its.point([new(v) for v in range(256)]), place, whose.point([255 if n == limbs.DYE["hair"] else 0 for n in range(256)]))
    return pieces


class Lock:
    """What grows on a head: one picture and one surface; soft tells how much each corner swings"""
    def __init__(self, *paints):
        self.sheet, self.part = limbs.Sheet(96 + 32 * len(paints), 256), glb.Part(None, [], [], [], [])
        self.sheet.field("hair", 96, strands())
        self.over, self.laid = [], None  # the surfaces of cap(), see limbs.seen_from, and how its strands run
        for name, paint in paints:
            self.sheet.field(name, 32, paint)
        self.part.soft = []

    @classmethod
    def on(cls, sheet, paint):
        """Something that is no hair: all of it on this limbs.Sheet, painted with paint, as the field "all" """
        out = cls()
        out.sheet = sheet
        sheet.field("all", sheet.size[0], paint)
        return out

    def grid(self, rows, field="hair", soft=lambda t, n: 0.0, both=False, spread=1.0, laid=None):
        """rows: from the root on, each from left to right as seen from outside; spread: how often the picture lies on it from left to right; laid(spot) -> (that far across, that far along the strands), if they run another
        way than the rows"""
        first, out, wide, faces, places = len(self.part.spots), self.part, len(rows[0]), [], []
        for k, row in enumerate(rows):
            for n, spot in enumerate(row):
                u, v = laid(spot) if laid else (n / (wide - 1) * spread, k / (len(rows) - 1))
                out.spots.append(spot)
                places.append((u, v))
                out.soft.append(min(1.0, max(0.0, soft(k / (len(rows) - 1), n / (wide - 1)))))
        for k in range(len(rows) - 1):
            for n in range(wide - 1):
                a, b, c, d = first + k * wide + n, first + k * wide + n + 1, first + (k + 1) * wide + n + 1, first + (k + 1) * wide + n
                faces += [f for f in ((a, c, b), (a, d, c)) if len({out.spots[i] for i in f}) == 3]
        out.normals += normals(out.spots[first:], [tuple(i - first for i in f) for f in faces])
        taken, whole = {}, set()
        for place, face in enumerate(faces):  # each surface lies on the picture in one piece: over its edge all strands of the picture would be squeezed into one place
            many = [places[n - first][0] for n in face]
            back = math.floor(min(many) + 1e-6) + max(0.0, max(many) - math.floor(min(many) + 1e-6) - 1)
            for corner, n in enumerate(face):
                spot = n, round(back, 4)
                if spot not in taken:
                    if n not in whole:
                        whole.add(n)
                        taken[spot] = n
                    else:
                        taken[spot] = len(out.spots)
                        out.spots.append(out.spots[n])
                        out.normals.append(out.normals[n])
                        out.soft.append(out.soft[n])
                        places.append(places[n - first])
                    places[taken[spot] - first] = places[n - first][0], places[n - first][1], back
            faces[place] = tuple(taken[n, round(back, 4)] for n in face)
        out.laid += [self.sheet.at(field, min(1.0, max(0.0, u - (back[0] if back else 0))) if back else u % 1, v) for u, v, *back in places]
        out.faces += faces
        if both:  # seen from inside, too
            many = len(out.spots) - first
            out.spots += [tuple(p - 0.003 * q for p, q in zip(spot, normal)) for spot, normal in zip(out.spots[first:], out.normals[first:])]
            out.normals += [tuple(-v for v in n) for n in out.normals[first:]]
            out.laid += out.laid[first:]
            out.soft += out.soft[first:]
            out.faces += [(a + many, c + many, b + many) for a, b, c in faces]
        return self

    def tube(self, path, thick, field="hair", soft=lambda t: 0.0, rings=10, sides=7, bump=None):
        """path: its joints; thick: [(part of the length, (half its width, half its height))]"""
        one = limbs.Limb(path, ())
        one.onto(self.sheet)
        one.tube(thick, field, rings, sides, bump=bump)
        one.closed(1.0, field, through(thick, 1.0)[1], through(thick, 1.0), sides)
        first, part = len(self.part.spots), one.part
        self.part.spots += part.spots
        self.part.normals += part.normals
        self.part.laid += part.laid
        self.part.faces += [tuple(n + first for n in f) for f in part.faces]
        rows = [n / rings for n in range(rings + 1) for _ in range(sides + 1)]
        self.part.soft += [min(1.0, max(0.0, soft(t))) for t in rows + [1.0] * (len(part.spots) - len(rows))]
        return self

    def done(self):
        if any(self.part.soft):
            self.part.sway = 8, 3, 0.03
        else:
            self.part.soft = None
        return [(self.sheet, self.part)]


def normals(spots, faces):
    out, same = [[0.0] * 3 for _ in spots], {}
    for n, spot in enumerate(spots):
        same.setdefault(tuple(round(v, 5) for v in spot), []).append(n)
    for a, b, c in faces:
        flat = limbs.cross(limbs.less(spots[b], spots[a]), limbs.less(spots[c], spots[a]))
        for n in (a, b, c):
            out[n] = [x + y for x, y in zip(out[n], flat)]
    for group in same.values():  # a surface that closes has no seam
        whole = [sum(out[n][k] for n in group) for k in range(3)]
        for n in group:
            out[n] = whole
    return [unit(tuple(n)) if any(abs(v) > 1e-14 for v in n) else (0.0, 0.0, 1.0) for n in out]


# ---- hair -------------------------------------------------------------------------------------------------------------
class Style(NamedTuple):
    title: str
    words: str
    make: Callable  # (Skull, how long: 1 is usual) -> [(limbs.Sheet, glb.Part)]
    bald: bool = False  # it needs a head without any hair
    sided: bool = False  # make takes a third word: 1 for the right side, -1 for the left one
    roots: Callable = None  # (Skull, degrees from the front, height) -> how much of the skin has short hair there, 0 to 1
    tag: str = ""  # how a Folk calls it, if the game has heads with just that: they are taken before one is made


def combed(skull, way, at=0.0, long_=-0.03):
    """How strands run over a head, for Lock.grid. way: "back" from the forehead to the nape, "round" from the crown to all sides, or "down" from a parting that ends at the crown; at: how far to the right the parting is;
    long_: how far below the chin they end"""
    size, (_, y, z) = skull.size, skull.middle

    def laid(spot):
        a, b, c = spot[0] - at * size, spot[1] - y, spot[2] - z
        if way == "back":  # around a line from the nose to the nape: to each side as far as it is around it
            low = c + 0.05 * size
            return 3 + 4.4 * math.atan2(spot[0], low) / math.pi, min(1.0, max(0.0, math.acos(min(1, max(-1, b / max(1e-6, math.hypot(a, b, low))))) / 2.7 - 0.08))
        down = min(1.0, math.sqrt(max(0.0, skull.top + 0.03 * size - spot[2]) / (skull.top + 0.03 * size - skull.chin + long_ * size)))
        if way == "round":
            return 9 + 1.8 * math.atan2(a, b + 0.01 * size), down
        if b > 0:  # before the crown to both sides over the forehead, and straight down from the ears on
            return 9 + 1.8 * math.atan2(b, max(c, 0.0) + 0.06 * size), down
        return 9 - 1.8 * math.atan2(-b, abs(a) + 1e-6), down
    return laid


def cap(lock, skull, thick=0.008, stops=HAIRLINE, rows=6, many=28, part=0.0, full=0.0, tufts=0.0, comb=None, at=0.0, long_=-0.03, seed=7):
    """Hair on the head, from the hairline to the crown. part: how deep it is parted; at: how far to the right that is; full: how much higher it stands above than at the sides; tufts: how uneven it is, 1 is a lot; comb, long_: see combed()"""
    size, out, chance = skull.size, [], random.Random(seed)
    uneven = [[chance.uniform(-1, 1) for _ in range(many)] for _ in range(rows + 2)]
    ends = [skull.lowest(turn, through(stops, abs(turn)) - 0.07 * tufts) for turn in (180 - 360 * n / many for n in range(many + 1))]
    for k in range(rows + 1):
        t, row = k / rows, []
        for n in range(many + 1):
            turn, bit = 180 - 360 * n / many, tufts * uneven[k][n % many]
            low = through(stops, abs(turn)) + (0.07 * bit if not k and not 66 < abs(turn) < 112 else 0)
            low = max(low, ends[n])
            high = low + (0.985 - low) * math.sin(math.pi / 2 * t) ** 0.9
            up = 0.0015 + thick * min(1.0, 2.6 * t) ** 0.7 + min(1.0, 3 * t) * (full * math.sin(math.pi / 2 * min(1.0, max(0.0, high / 0.8))) + 0.0045 * bit)
            spot = skull.on(turn, high, up * size)
            if part and spot[2] > skull.middle[2] and spot[1] > skull.middle[1] - 0.03 * size:
                down = part * min(1.0, 2 * t) * max(0.0, 1 - abs(spot[0] - at * size) / (0.016 * size))
                spot = add(spot, unit(limbs.less(spot, skull.middle)), -down * size)
            row.append(spot)
        out.append(row)
    out = skull.cover(out, 0.001 * size, lambda k, n: k < 2 and 70 < abs(180 - 360 * n / many) < 125)
    top = tuple(sum(p[c] for p in out[-1][:-1]) / many for c in range(3))
    out.append([(top[0], top[1], top[2] + 0.002 * size)] * (many + 1))
    lock.over = limbs.seen_from([face for a, b in zip(out, out[1:]) for n in range(many) for face in ((a[n], b[n], a[n + 1]), (a[n + 1], b[n], b[n + 1]))], skull.middle)  # split as grid() splits them
    lock.laid = combed(skull, comb, at, long_) if comb else None
    return lock.grid([row[::-1] for row in out], spread=3.0, laid=lock.laid)


def scalp(lock, skull, stops, at=0.0, wide=0.0068, ends=74):
    """The line of a parting, on top of cap(): the furrow alone shows only from above. lock: with the paint "bare"; at: as in cap(); ends: at how many degrees above the forehead it is gone"""
    size, (x, y, z), rows, many = skull.size, skull.middle, [], 14

    def on_top(across, up):
        far = 0.1 * size
        for _ in range(3):  # so far to the side, however far away the hair is there
            way = unit((across - x, math.cos(up) * far, math.sin(up) * far))
            far = limbs.farthest(lock.over, way) or skull.far(skull.middle, tuple(round(v, 4) for v in way)) or far  # the skin, before the hair begins
        return add(skull.middle, way, far + 0.0007 * size)
    turn = math.degrees(math.asin(min(1, abs(at) * size / math.dist(skull.on(0, stops[0][1]), skull.middle))))
    edge = skull.on(turn, through(stops, turn))
    first = math.atan2(edge[2] - z, edge[1] - y) - 0.012
    for k in range(many + 1):
        t = k / many
        half = 0.5 * wide * size * (1 - 0.75 * t ** 2)
        middle = at * size + 0.0012 * size * math.sin(9 * t + 1)  # nobody parts hair with a ruler
        rows.append([on_top(middle + half * side, first + (math.radians(ends) - first) * t) for side in (-1, 0, 1)])
    return lock.grid(rows, "bare")


def curtain(lock, skull, long_, first=74, thick=0.012, wave=0.0, many=22, taper=0.25):
    """Hair that hangs down over the ears and the back. long_: how far below the chin; first: degrees from the front where it begins"""
    size, rows, down = skull.size, [], 9
    starts = [first + (360 - 2 * first) * n / many for n in range(many + 1)]

    def above(turn, high):
        """A place right above the hair that is there already"""
        spot = skull.on(turn, high, (thick + 0.002) * size)
        way = unit(limbs.less(spot, skull.middle))
        return add(skull.middle, way, max(math.dist(spot, skull.middle), (limbs.farthest(lock.over, way) or 0) + 0.002 * size))
    edge = []
    for turn in starts:  # it comes out of the hair above it, so nobody sees where it begins
        way = unit(limbs.less(skull.on(turn, 0.62), skull.middle))
        edge.append(add(skull.middle, way, (limbs.farthest(lock.over, way) or math.dist(skull.on(turn, 0.62), skull.middle)) - 0.0005 * size))
    wide = []
    for turn in starts:  # as far out as the ears
        spots = [above(turn, high) for high in (0.4, 0.25, 0.1, -0.05, -0.2)]
        far = max(math.hypot(p[0], p[1] - skull.middle[1]) for p in spots)
        wide.append((far * math.sin(math.radians(turn)), skull.middle[1] + far * math.cos(math.radians(turn)), spots[0][2]))
    low = skull.chin - long_ * size
    for k in range(down + 1):
        t, row = k / down, []
        for n, turn in enumerate(starts):
            a, b = edge[n], wide[n]
            if t < 0.22:
                row.append(tuple(p + (q - p) * t / 0.22 for p, q in zip(a, b)))
                continue
            s = (t - 0.22) / 0.78
            end = low + taper * abs(2 * n / many - 1) ** 2.5 * (b[2] - low)  # shorter in front
            x, y = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            out = (0.004 * math.sin(n * 2.4 + 1) + wave * 0.007 * math.sin(s * 13 + n * 1.3)) * size
            back = 0.03 * size * max(0.0, -y) * math.sin(min(1.0, s * 1.3) * math.pi / 2)  # over the shoulder blades
            row.append((b[0] * (1 - 0.1 * s) + x * out, b[1] * (1 - 0.05 * s) + y * out - back, b[2] + (end - b[2]) * s))
        rows.append(row)
    return lock.grid([row[::-1] for row in rows], soft=lambda t, n: 0.85 * max(0.0, t - 0.35) / 0.65, both=True, spread=3.0, laid=lock.laid)


def pulled(lock, skull):
    """Hair that is held together behind the head: tight, and away from the face"""
    return cap(lock, skull, 0.005, PULLED, 7, full=0.006, tufts=0.25, comb="back")


def cropped(skull, much):
    return cap(Lock(), skull, 0.004 * much, full=0.007 * much, tufts=0.5, comb="back").done()


def swept(skull, much):
    """Combed back, high above the forehead"""
    return cap(Lock(), skull, 0.006, SWEPT, 7, full=0.017 * much, tufts=0.6, comb="back").done()


def parted(skull, much, at=0.028):
    """A parting on one side, and over the ears"""
    return scalp(cap(Lock(("bare", bare)), skull, 0.009, PARTED, 7, 32, 0.009, 0.013 * much, 0.6, "down", at), skull, PARTED, at).done()


def tousled(skull, much):
    return cap(Lock(), skull, 0.008, TOUSLED, 6, 26, full=0.016 * much, tufts=2.4, comb="back").done()


def long(skull, much, wave=0.0):
    return curtain(scalp(cap(Lock(("bare", bare)), skull, 0.010, OPEN, 7, 32, 0.008, 0.010, 0.4, "down", 0.0, 0.1 * much + 0.02), skull, OPEN), skull, 0.1 * much + 0.02, wave=wave).done()


def bob(skull, much):
    end = -0.035 + 0.03 * (much - 1)
    return curtain(cap(Lock(), skull, 0.010, FRINGE, 7, 32, full=0.010, tufts=0.5, comb="round", long_=end), skull, end, 62, 0.014, taper=0.0).done()


def fringed(skull, much):
    return curtain(cap(Lock(), skull, 0.010, FRINGE, 7, 32, full=0.010, tufts=0.5, comb="round", long_=0.1 * much + 0.02), skull, 0.1 * much + 0.02, 68).done()


def ponytail(skull, much):
    size, lock = skull.size, pulled(Lock(("band", dark)), skull)
    root = skull.on(180, 0.74, 0.004)
    path = [root] + [add(root, spot, size) for spot in ((0, -0.035, 0.012), (0, -0.066, -0.02), (0, -0.075, -0.09 * much), (0, -0.066, -0.2 * much))]
    lock.tube(path, ((0, (0.013 * size,) * 2), (0.12, (0.012 * size,) * 2), (0.4, (0.024 * size, 0.017 * size)), (0.8, (0.017 * size, 0.012 * size)), (1, (0.003, 0.003))), soft=lambda t: (t - 0.2) * 1.2, rings=9)
    return lock.tube([add(root, (0, -0.012, 0.004), size), add(root, (0, -0.028, 0.010), size)], ((0, (0.0155 * size,) * 2), (1, (0.0155 * size,) * 2)), "band", rings=2).done()


def braid(skull, much, sides=(0,)):
    size, lock = skull.size, pulled(Lock(("braid", plaited(11)), ("band", dark)), skull)
    for side in sides:
        root = skull.on(180 - 62 * side, 0.02 if side else 0.25)
        ways = ((0.012 * side, -0.02, -0.02), (0.029 * side, -0.024, -0.1 * much), (0.03 * side, 0.05, -0.27 * much)) if side else ((0, -0.03, -0.01), (0, -0.051, -0.1 * much), (0, -0.045, -0.27 * much))
        path = [root] + [add(root, way, size) for way in ways]
        end = path[-1]
        lock.tube(path, ((0, (0.014 * size,) * 2), (0.2, (0.019 * size, 0.015 * size)), (0.85, (0.012 * size, 0.01 * size)), (1, (0.009 * size,) * 2)), "braid", lambda t: (t - 0.15) * 1.1, 22, 6,
                  lambda t, u: 1 + 0.16 * math.sin(t * 11 * 2 * math.pi))
        lock.tube([end, add(end, (0, 0, -0.012), size), add(end, (0, 0, -0.045), size)], ((0, (0.011 * size,) * 2), (0.25, (0.009 * size,) * 2), (0.5, (0.013 * size,) * 2), (1, (0.002,) * 2)), soft=lambda t: 0.95, rings=4, sides=6)
    return lock.done()


def bun(skull, much):
    size, lock = skull.size, pulled(Lock(("braid", plaited(5))), skull)
    root = skull.on(180, 0.62, -0.006)
    way, ball = unit(limbs.less(root, skull.middle)), 0.037 * size * much ** 0.5
    return lock.tube([root, add(root, way, ball * 0.8), add(root, way, ball * 1.55)], ((0, (ball * 0.6,) * 2), (0.45, (ball,) * 2), (0.85, (ball * 0.78,) * 2), (1, (ball * 0.45,) * 2)), "braid", rings=6, sides=9).done()


def topknot(skull, much):
    size, lock = skull.size, cap(Lock(("band", dark)), skull, 0.004, ((0, 0.9), (180, 0.55)), 3, 16)
    root = skull.on(180, 0.93, -0.004)
    path = [root] + [add(root, spot, size) for spot in ((0, -0.012, 0.035), (0, -0.05, 0.045), (0, -0.085, -0.02), (0, -0.095, -0.12 * much))]
    lock.tube(path, ((0, (0.014 * size,) * 2), (0.15, (0.011 * size,) * 2), (0.5, (0.019 * size, 0.014 * size)), (1, (0.003, 0.003))), soft=lambda t: (t - 0.3) * 1.2, rings=9)
    return lock.tube([add(root, (0, 0, 0.012), size), add(root, (0, -0.006, 0.03), size)], ((0, (0.0145 * size,) * 2), (1, (0.0145 * size,) * 2)), "band", rings=2).done()


def mohawk(skull, much):
    """A comb from the forehead to the nape"""
    size, lock, many, middle = skull.size, Lock(), 17, skull.middle
    way = lambda t: (0, 0.66 + 0.36 * math.sin(t * math.pi / 0.9)) if t < 0.45 else (180, 0.98 - 1.3 * ((t - 0.45) / 0.55) ** 1.35)
    spots = [skull.on(*way(n / (many - 1)), -0.003) for n in range(many)]
    for side in (1, -1):
        rows = []
        for up in (0.0, 0.3, 0.7, 1.0):
            row = []
            for n, spot in enumerate(spots):
                t = n / (many - 1)
                high = 0.066 * size * much * (0.45 + 0.55 * math.sin(math.pi * min(1, 0.12 + t * 1.02))) * (1 - 0.22 * (n % 2)) * (1 - 0.5 * max(0, t - 0.75) / 0.25)
                out = unit((0.0, 0.75 * (spot[1] - middle[1]), spot[2] - middle[2]))
                wide = 0.019 * size * (1 - up) ** 0.6 * math.sin(math.pi * (0.04 + 0.92 * t)) ** 0.5
                row.append((side * wide, spot[1] + out[1] * high * up - 0.012 * size * up * up, spot[2] + out[2] * high * up))
            rows.append(row)
        lock.grid(rows if side > 0 else [row[::-1] for row in rows], spread=2.0)
    return lock.done()


def dreadlocks(skull, much):
    size, lock = skull.size, cap(Lock(("lock", plaited(26, 9))), skull, 0.009)
    for ring, (height, many, long_) in enumerate(((0.66, 16, 0.17), (0.4, 19, 0.2), (0.05, 14, 0.13))):
        for n in range(many):
            turn = (78, 80, 100)[ring] + (204, 200, 160)[ring] * n / (many - 1)
            root = skull.on(turn, height, 0.004)
            x, y, bit = math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0.5 + 0.5 * math.sin(n * 5.3 + ring)
            fall = (long_ + 0.04 * bit) * size * much + (root[2] - skull.eyes) * 0.6
            path = [root, add(root, (x * 0.02, y * 0.02, -0.004), size), add(root, (x * 0.03 * size, y * 0.03 * size, -fall * 0.45)), add(root, (x * (0.02 + 0.012 * bit) * size, y * (0.034 + 0.01 * bit) * size, -fall))]
            lock.tube(path, ((0, (0.0098 * size,) * 2), (0.8, (0.0088 * size,) * 2), (1, (0.005 * size,) * 2)), "lock", lambda t: (t - 0.25) * 0.9, 4, 4)
    return lock.done()


HAIR = {
    "ponytail": Style("a ponytail", r"pony ?tail(?:ed)?", ponytail, tag="ponytail"),
    "twin braids": Style("two braids", r"(?:two|twin|pair of|double) (?:[\w-]+ ){0,2}?(?:braids|plaits|pig ?tails)|pig ?tails", lambda skull, much: braid(skull, much, (1, -1))),
    "braid": Style("a braid", r"braid(?:s|ed)?(?: hair)?|plait(?:s|ed)?(?: hair)?", braid),
    "mohawk": Style("a mohawk", r"mohawk|mohican|iroquois", mohawk, True, tag="mohawk"),
    "topknot": Style("a topknot", r"top ?knot|samurai (?:hair|knot)|scalp ?lock", topknot, True, tag="topknot"),
    "bun": Style("a bun", r"(?:hair )?bun|chignon|knot of hair", bun, tag="bun"),
    "dreadlocks": Style("dreadlocks", r"dread ?locks|dreads|matted locks", dreadlocks, tag="dreadlocks"),
    "swept": Style("hair combed back", r"(?:slicked|combed|swept|brushed) back|slick(?:ed)? hair", swept),
    "parted": Style("parted hair", r"(?:side |middle |center |neatly )?part(?:ed|ing)(?: hair)?", parted),
    "tousled": Style("tousled hair", r"(?:tousled|messy|unkempt|ruffled|shaggy|spiky|windswept|disheveled|wild)(?: \w+){0,2} hair", tousled),
    "bob": Style("a bob cut", r"bob(?: cut)|bobbed(?: hair)?|(?:chin|jaw) length(?: hair)?|page ?boy(?: cut)?|hair in a bob", bob),
    "fringe": Style("bangs", r"bangs|(?:hair (?:\w+ )?)?fringe", fringed),
    "wavy": Style("long wavy hair", r"(?:long )?(?:wavy|curly|flowing)(?: hair)?", lambda skull, much: long(skull, much, 1.0), tag="curly"),
    "long": Style("long hair", r"(?:very )?long(?: straight| loose| open)?(?: hair)?|shoulder[- ]length(?: hair)?|waist[- ]length(?: hair)?", long, tag="long"),
    "cropped": Style("cropped hair", r"cropped(?: hair)?|crew ?cut|buzz ?cut", cropped, tag="short"),
}


# ---- beards ------------------------------------------------------------------------------------------------------------
def chinned(skull, turn, z, out):
    """A place on the lower face: the ray goes level from the middle of the jaw"""
    a, start = math.radians(turn), (0.0, skull.nose[1] * 0.25, z)
    way = tuple(round(v, 4) for v in (math.sin(a), math.cos(a), 0.0))
    r = skull.far(start, way)
    return None if r is None else tuple(p + q * (r + out) for p, q in zip(start, way))


def bearded(lock, skull, long_, wide=78, thick=0.013, point=1.4, many=18):
    """Hair on cheeks and chin that hangs down. long_: how far below the chin; wide: degrees to each side; point: how much it narrows"""
    size, face, rows = skull.size, skull.nose[2] - skull.chin, []
    turns = [wide - 2 * wide * n / many for n in range(many + 1)]
    cheek = lambda turn: skull.mouth + face * (-0.12 + (0.72 * min(1, abs(turn) / 62) ** 1.6 if wide > 50 else 0.15 * abs(turn) / wide))
    jaw = lambda turn: skull.chin + 0.004 + 0.55 * face * min(1, abs(turn) / 80) ** 2
    for k in range(5):  # on the skin
        t, row = k / 4, []
        for turn in turns:
            up = (0.001 + thick * min(1, 2.2 * t) ** 0.8 * (1 - 0.5 * abs(turn) / wide)) * size
            row.append(chinned(skull, turn, cheek(turn) + (jaw(turn) - cheek(turn)) * t, up) or (row[-1] if row else skull.nose))
        rows.append(row)
    for k in range(1, 6):  # below it
        t, row = k / 5, []
        for n, (turn, spot) in enumerate(zip(turns, rows[4])):
            much = max(0.0, math.cos(math.radians(90 * turn / (wide * 1.05)))) ** point
            row.append((spot[0] * (1 - 0.4 * t * point), spot[1] - 0.012 * size * t * (1 - much) - 0.1 * long_ * size * t * t * much,
                        spot[2] - (long_ * much + 0.004) * size * t - 0.003 * size * (n % 2) * t))
        rows.append(row)
    return lock.grid([row[::-1] for row in rows], soft=lambda t, n: 0.6 * max(0.0, t - 0.55) / 0.45 * min(1.0, long_ / 0.08), both=True, spread=2.0)


def cheek_line(skull, turn):
    """How high a full beard grows there: below the lip in the middle, up to the corners of the mouth, in a hollow curve over the cheek and as whiskers up to the ear"""
    a, face = min(skull.ear, abs(turn)), skull.nose[2] - skull.chin
    rise = min(1.0, max(0.0, (a - 9) / 15))
    high = skull.eyes - skull.mouth - 0.1 * face
    return skull.mouth + face * (-0.14 + 0.2 * rise * rise * (3 - 2 * rise)) + high * (1.0 if skull.haired else 0.5) * (max(0.0, a - 26) / (skull.ear - 26)) ** (2.6 if skull.haired else 1.9)


def jaw_line(skull, turns):
    """Where the jaw of this head ends below, for each of these degrees: a level ray that goes in below it meets the neck, and that is nearer"""
    face, out = skull.nose[2] - skull.chin, []
    for turn in turns:
        a, start = math.radians(turn), skull.nose[1] * 0.25
        way, best, low = (round(math.sin(a), 4), round(math.cos(a), 4), 0.0), 0.0, skull.mouth
        for k in range(26):
            z = skull.mouth + face * (0.3 - 0.04 * k)
            if z < skull.chin + 0.003 or (r := skull.far((0.0, start, z), way)) is None or r < 0.86 * best:
                break
            best, low = max(best, r), z
        out.append(low + face * (0.01 + 0.4 * max(0.0, (abs(turn) - 60) / (skull.ear - 60)) ** 1.6))  # it gets narrow towards the ear
    real = out
    for _ in range(3):  # one corner of the head more or less makes no step in the beard. But never below the jaw
        out = [max(low, (out[max(0, n - 1)] + 2 * low_ + out[min(len(out) - 1, n + 1)]) / 4) for n, (low, low_) in enumerate(zip(real, out))]
    return out


def stubble(skull, turn, z):
    """How much of the skin has short hair where a full beard begins, 0 to 1: so nobody sees where it was put on"""
    a, face, above = abs(turn), skull.nose[2] - skull.chin, z - cheek_line(skull, turn)
    behind = max(0.0, 1 - max(0.0, a - skull.ear) / 7)
    if a < 24 and -0.13 * face < z - skull.mouth < 0.1 * face:  # the lips
        return 0.0
    lip = 0.9 * max(0.0, 1 - (a / 30) ** 2) * min(1.0, max(0.0, (skull.nose[2] - 0.1 * face - z) / (0.12 * face))) if z > skull.mouth else 0.0
    side = max(0.0, (a - 50) / (skull.ear - 50))  # the whiskers: up into the hair, or thinner and thinner up to where hair would begin
    if skull.haired and above > 0 and side > 0.75 and z < skull.eyes + 0.25 * (skull.top - skull.eyes):
        return behind * 0.9
    return behind * max(lip, 1.0 if above < 0 else max(0.0, 1 - above / (face * (0.2 + (0 if skull.haired else 0.5) * side * side))) ** 1.3)


NECK = 0.07  # so far below the jaw, for a man


def under(lock, skull, jaw, low, soft=0.0):
    """The other side of a beard, from its lower end back to the throat: nobody sees a bare chin from below. jaw, low: its rows at the jaw and at its end"""
    middle, size, rows = skull.nose[1] * 0.25, skull.size, []
    for k in range(5):
        t, row = k / 4, []
        for spot, end in zip(jaw, low):
            x, y, z = (p + (q - p) * t for p, q in zip(end, (spot[0] * 0.4, middle + (spot[1] - middle) * 0.4, spot[2] - 0.012 * size)))
            skin = skull.mouth - (skull.far((round(x, 4), round(y, 4), skull.mouth), (0.0, 0.0, -1.0)) or 0.0)
            row.append((x, y, min(z, skin - 0.004 * size) if k and spot[2] - skin < NECK * size else z))  # much lower it is the neck
        rows.append(row)
    return lock.grid([row[::-1] for row in rows], soft=lambda t, n: soft * (1 - t), both=True, spread=3.0)


def rooted(lock, skull, long_, thick=0.014, round_=0.55, narrow=0.1, tufts=0.005, many=24, to=()):
    """A beard that grows out of the face: flat where it begins, along the jaw of this head, fullest at the chin. long_: how far below the chin; round_: small is a round end, 1.5 a point; tufts: how uneven it ends;
    to: the places where braids begin, it is combed together there"""
    size, ear, rows, chance = skull.size, skull.ear, [], random.Random(11)
    ear -= 0 if skull.haired else 9  # there is only stubble right before the ear then
    turns = [ear - 2 * ear * n / many for n in range(many + 1)]
    uneven = [chance.random() for _ in turns]
    face, jaw = skull.nose[2] - skull.chin, jaw_line(skull, turns)
    for k in range(7):  # on the skin
        t, row = k / 6, []
        for n, turn in enumerate(turns):
            grown = min(1.0, 1.35 * t)
            up = (0.0008 + thick * grown * grown * (3 - 2 * grown) * (1 - 0.75 * (turn / ear) ** 2)) * size
            top = cheek_line(skull, turn) + (uneven[n] - 0.5) * 0.05 * face
            row.append(chinned(skull, turn, top + (min(jaw[n], top - 0.02 * face) - top) * t, up) or (row[-1] if row else skull.nose))
        rows.append(row)
    for k in range(1, 7):  # below it
        t, row = k / 6, []
        for n, (turn, spot) in enumerate(zip(turns, rows[6])):
            much = max(0.0, math.cos(math.radians(90 * turn / (ear * 1.04)))) ** round_
            a, full_ = math.radians(turn), 0.35 * thick * size * math.sin(math.pi * min(1, 1.3 * t)) * much
            here = (spot[0] * (1 - narrow * t * t) + math.sin(a) * full_, spot[1] + math.cos(a) * full_ - size * t * t * (0.014 * (1 - much) + 0.1 * long_ * much + 0.008),
                    spot[2] - size * t * (long_ * much + 0.004) - size * tufts * t * t * uneven[n] * (0.4 + much))
            if to:
                goal, pull = min(to, key=lambda place: abs(place[0] - spot[0])), 0.9 * min(1.0, 1.25 * much) * t ** 1.2
                here = tuple(p + (q - p) * pull for p, q in zip(here, goal))
            row.append(here)
        rows.append(row)
    swing = 0.6 * min(1.0, long_ / 0.08)
    lock.grid([row[::-1] for row in rows], soft=lambda t, n: swing * max(0.0, t - 0.6) / 0.4, both=True, spread=3.0)
    return under(lock, skull, rows[6], rows[-1], swing)


def whiskers(lock, skull, long_=0.05, curl=0.0, thick=0.0085):
    """A moustache: half of it to each side. curl: its ends go up"""
    size, z = skull.size, skull.mouth + 0.42 * (skull.nose[2] - skull.mouth)
    for side in (1, -1):
        at = lambda turn, z_, out: chinned(skull, side * turn, z_, out * size) or add(skull.nose, (side * 0.02, -0.01, 0))
        path = [at(1, z + 0.001, 0.001), at(14, z - 0.002, 0.005), at(27, z - 0.012 * size, 0.004)]
        path.append(add(path[-1], (side * (0.014 + 0.012 * curl), -0.004, -long_ * (1 - curl)), size))
        if curl:
            path.append(add(path[-1], (side * 0.012, -0.002, 0.024 * curl), size))
        lock.tube(path, ((0, (thick * 0.75 * size,) * 2), (0.3, (thick * size, thick * 0.9 * size)), (0.7, (thick * 0.62 * size,) * 2), (1, (0.0012,) * 2)), rings=8, sides=6)
    return lock


def full(skull, much):
    return whiskers(rooted(Lock(), skull, 0.03 * much), skull, 0.02).done()


def flowing(skull, much):
    return whiskers(rooted(Lock(), skull, 0.16 * much, 0.015, 1.05, 0.4, 0.02), skull, 0.045).done()


def braided_beard(skull, much, sides=(0,)):
    size = skull.size
    roots = [add(chinned(skull, 24 * side, skull.chin + 0.01, 0.0) or skull.nose, (0, 0.0, -0.056 * size)) for side in sides]
    lock = whiskers(rooted(Lock(("braid", plaited(8)), ("band", dark)), skull, 0.036, 0.016, to=roots), skull, 0.045)
    for side, root in zip(sides, roots):
        end, slim = add(root, (0.012 * side, 0.034, -0.15 * much), size), 0.72 if side else 1.0  # before the collar of an armor, not in it
        lock.tube([root, add(root, (0.004 * side, 0.03, -0.045 * much), size), end], ((0, (0.025 * size * slim, 0.019 * size * slim)), (0.3, (0.019 * size * slim, 0.015 * size * slim)), (1, (0.009 * size * slim,) * 2)), "braid",
                  lambda t: (t - 0.1) * 0.8, 18, 8, lambda t, u: 1 + 0.15 * math.sin(t * 8 * 2 * math.pi))
        lock.tube([end, add(end, (0, 0, -0.012), size)], ((0, (0.0115 * size * slim,) * 2), (1, (0.0115 * size * slim,) * 2)), "band", lambda t: 0.75, 2, 6)
        lock.tube([add(end, (0, 0, -0.01), size), add(end, (0, 0, -0.045), size)], ((0, (0.008 * size,) * 2), (0.4, (0.013 * size * slim,) * 2), (1, (0.002,) * 2)), soft=lambda t: 0.85, rings=4, sides=6)
    return lock.done()


def goatee(skull, much):
    return whiskers(bearded(Lock(), skull, 0.045 * much, 30, 0.008, 1.2, 10), skull, 0.03, thick=0.006).done()


BEARDS = {
    "forked": Style("a forked beard in two braids", r"fork(?:ed)?|(?:two|twin|double)[- ]braid(?:s|ed)?|split", lambda skull, much: braided_beard(skull, much, (1, -1)), roots=stubble),
    "braided": Style("a braided beard", r"braid(?:s|ed)?|plait(?:s|ed)?", braided_beard, roots=stubble, tag="beard braids"),
    "goatee": Style("a goatee", r"goatee|chin", goatee, tag="goatee"),
    "handlebar": Style("a handlebar moustache", r"handlebar|curled|twirled|waxed", lambda skull, much: whiskers(Lock(), skull, 0.0, 1.0).done()),
    "moustache": Style("a moustache", r"moustached?|mustached?|whiskers", lambda skull, much: whiskers(Lock(), skull, 0.05 * much, thick=0.0095).done(), tag="moustache"),
    "long": Style("a long beard", r"long|flowing|great|huge|big|wizard(?:'s|ly)?", flowing, roots=stubble),
    "full": Style("a full beard", r"full|bushy|thick|short|trimmed|beard(?:ed)?", full, roots=stubble, tag="beard"),
}
