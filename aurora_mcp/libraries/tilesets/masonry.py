"""Buildings for a new tileset, from words and without Blender: a cottage, a tower, a temple, a tent. They are made of flat faces in meters, standing on z = 0 with the front to -y, and where somebody goes in there is
a real hole, for the game hangs its own door there. What they are made of is handed in, so a hut of ice and a hut of reed are the same few lines."""
import contextlib
import math
from typing import Callable, NamedTuple

import glb

DOOR, TALL, DEEP = 1.0, 3.0, 1.4  # half as wide, as high and as deep as the hole for a door of the game
OUT = 0.09                        # so far beams stand out of a wall
SIDES = "NESWTB"


class Stuff(NamedTuple):
    """What a face is made of"""
    name: str
    picture: object          # an RGBA image, or None for a plain color
    meters: float = 2.5      # how much one of it covers
    color: tuple = (1, 1, 1, 1)
    shines: bool = False


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(v):
    long = dot(v, v) ** 0.5
    return tuple(c / long for c in v) if long > 1e-9 else (0.0, 0.0, 1.0)


def facing(points):
    """Where a flat face looks to, also if its first corners lie in a line"""
    out = (0.0, 0.0, 0.0)
    for a, b in zip(points, points[1:] + points[:1]):
        out = tuple(o + c for o, c in zip(out, cross(a, b)))
    return unit(out)


class Building:
    """Faces, sorted by what they are made of. stuff: {"wall", "roof", "base", "beam", "window", "dark": Stuff}; flat: its houses have flat roofs with a low wall around them; framed: beams stand
    out of their walls"""
    def __init__(self, stuff, flat=False, framed=True):
        self.stuff, self.by, self.place, self.flat, self.framed, self.eaves = stuff, {}, lambda p: p, flat, framed, 0.0

    @contextlib.contextmanager
    def turned(self, x=0.0, y=0.0):
        """What is built in here stands a quarter turn to the left, around x, y"""
        before, self.place = self.place, lambda p: (x - p[1], y + p[0], p[2])
        yield
        self.place = before

    def face(self, points, what):
        """A flat face with no corner that goes in, counterclockwise as one looks at it"""
        points = [tuple(map(float, self.place(p))) for p in points]
        normal, made = facing(points), self.stuff[what]
        along = (1.0, 0.0, 0.0) if abs(normal[2]) > 0.999 else unit(cross((0, 0, 1), normal))
        up = cross(normal, along)
        spots, normals, laid, faces = self.by.setdefault(what, ([], [], [], []))
        first = len(spots)
        spots += points
        normals += [normal] * len(points)
        laid += [(dot(p, along) / made.meters, dot(p, up) / made.meters) for p in points]
        faces += [(first, first + n, first + n + 1) for n in range(1, len(points) - 1)]

    def box(self, x0, y0, z0, x1, y1, z1, what, without=""):
        """without: the sides that nobody sees, of N E S W T B"""
        corners = {"S": ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), "N": ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
                   "E": ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), "W": ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
                   "T": ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), "B": ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))}
        for side in SIDES:
            if side not in without:
                self.face(corners[side], what)

    def drum(self, x, y, z0, low, z1, high, what, sides=12, top=True, bottom=False, turn=0.0, without=()):
        """A round body, or a pointed one with high = 0. without: the numbers of its sides that stay open"""
        ring = lambda r, z: [(x + r * math.cos(turn + math.tau * n / sides), y + r * math.sin(turn + math.tau * n / sides), z) for n in range(sides)]
        under, over = ring(low, z0), ring(high, z1)
        for n in (n for n in range(sides) if n not in without):
            m = (n + 1) % sides
            self.face([under[n], under[m], (x, y, z1)] if high < 1e-6 else [under[n], under[m], over[m], over[n]], what)
        if top and high > 1e-6:
            self.face(over, what)
        if bottom:
            self.face(under[::-1], what)

    def hole(self, y, what="beam", x=0.0):
        """What lies behind the hole for a door in a front at y: two sides, a ceiling and a dark back"""
        left, right, back = x - DOOR, x + DOOR, y + DEEP
        self.face([(left, y, 0), (left, back, 0), (left, back, TALL), (left, y, TALL)], what)
        self.face([(right, back, 0), (right, y, 0), (right, y, TALL), (right, back, TALL)], what)
        self.face([(left, back, TALL), (right, back, TALL), (right, y, TALL), (left, y, TALL)], what)
        self.face([(left, back, 0), (right, back, 0), (right, back, TALL), (left, back, TALL)], "dark")

    def front(self, x0, x1, y, z1, what, z0=0.0):
        """A front with the hole for a door in its middle"""
        for a, b in ((x0, -DOOR), (DOOR, x1)):
            self.face([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], what)
            if z0:
                self.box(a - (OUT if a < -DOOR else 0), y - OUT, 0, b + (OUT if b > DOOR else 0), y, z0, "base", "NB")
        self.face([(-DOOR, y, TALL), (DOOR, y, TALL), (DOOR, y, z1), (-DOOR, y, z1)], what)
        self.hole(y)

    def window(self, side, at, along, z, wide=0.9, high=1.0):
        """A window in the wall on the side S, N, E or W, whose face lies at `at`: a frame, a pane that shines at night, and a cross in it"""
        sign = 1 if side in "NE" else -1

        def piece(a0, a1, z0, z1, out, what, flat=False):
            low, high_ = sorted((at, at + sign * out))
            if flat:
                spot = at + sign * out
                corners = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
                points = [(a, spot, h) if side in "NS" else (spot, a, h) for a, h in corners]
                self.face(points if side in "SE" else points[::-1], what)
            elif side in "NS":
                self.box(a0, low, z0, a1, high_, z1, what, "S" if side == "N" else "N")
            else:
                self.box(low, a0, z0, high_, a1, z1, what, "W" if side == "E" else "E")
        w, h, t = wide / 2, high / 2, 0.12
        piece(along - w - t, along - w, z - h - t, z + h + t, OUT, "beam")
        piece(along + w, along + w + t, z - h - t, z + h + t, OUT, "beam")
        piece(along - w, along + w, z + h, z + h + t, OUT, "beam")
        piece(along - w - t, along + w + t, z - h - t, z - h, 1.8 * OUT, "beam")
        piece(along - w, along + w, z - h, z + h, 0.02, "window", True)
        piece(along - 0.03, along + 0.03, z - h, z + h, 0.05, "beam")
        piece(along - w, along + w, z - 0.03, z + 0.03, 0.05, "beam")

    def gable(self, x, y, eaves, ridge, over=0.5, side=0.4, thick=0.22, at=0.0, what="roof"):
        """A roof of two thick slabs over a house 2x wide and 2y deep, with its ridge from left to right. at: where its middle lies, from front to back"""
        if self.flat:
            self.box(-x - OUT, at - y - OUT, eaves, x + OUT, at + y + OUT, eaves + 0.2, "beam", "B")
            self.face([(-x, at - y, eaves + 0.21), (x, at - y, eaves + 0.21), (x, at + y, eaves + 0.21), (-x, at + y, eaves + 0.21)], what)
            for x0, y0, x1, y1 in ((-x, -y, x, -y + 0.3), (-x, y - 0.3, x, y), (-x, -y + 0.3, -x + 0.3, y - 0.3), (x - 0.3, -y + 0.3, x, y - 0.3)):
                self.box(x0, at + y0, eaves + 0.2, x1, at + y1, eaves + 0.85, "wall", "B")
            return
        slope = (ridge - eaves) / y
        low, wide, reach = ridge - slope * (y + over), x + side, y + over
        for s in (-1, 1):
            turned = (lambda points: points) if s < 0 else (lambda points: points[::-1])
            edge = at + s * reach
            self.face(turned([(-wide, edge, low + thick), (wide, edge, low + thick), (wide, at, ridge + thick), (-wide, at, ridge + thick)]), what)
            self.face(turned([(-wide, at, ridge), (wide, at, ridge), (wide, edge, low), (-wide, edge, low)]), "beam")
            self.face(turned([(-wide, edge, low), (wide, edge, low), (wide, edge, low + thick), (-wide, edge, low + thick)]), "beam")
            for gx in (-wide, wide):
                end = [(gx, at, ridge), (gx, edge, low), (gx, edge, low + thick), (gx, at, ridge + thick)]
                self.face(end if (s < 0) == (gx < 0) else end[::-1], "beam")

    def walls(self, x, y, eaves, ridge, base=0.5, framed=True, windows=1, door=True):
        """A house with gables: a foot of stone, walls, beams that stand out of them, and windows"""
        self.eaves, ridge, framed = eaves, eaves if self.flat else ridge, framed and self.framed
        if door:
            self.front(-x, x, -y, eaves, "wall", base)
        else:
            self.face([(-x, -y, base), (x, -y, base), (x, -y, eaves), (-x, -y, eaves)], "wall")
            self.box(-x - OUT, -y - OUT, 0, x + OUT, -y, base, "base", "NB")
        self.face([(x, y, base), (-x, y, base), (-x, y, eaves), (x, y, eaves)], "wall")
        self.box(-x - OUT, y, 0, x + OUT, y + OUT, base, "base", "SB")
        for s in (-1, 1):
            self.face([(s * x, -s * y, base), (s * x, s * y, base), (s * x, s * y, eaves), *(() if self.flat else ((s * x, 0, ridge),)), (s * x, -s * y, eaves)], "wall")
            low, high = sorted((s * x, s * (x + OUT)))
            hidden = "W" if s > 0 else "E"
            self.box(low, -y - OUT, 0, high, y + OUT, base, "base", "B" + hidden)
            if framed:
                w = 0.22
                for py, top in ((-y, eaves), (y - w, eaves), (-w / 2, ridge - 0.25)):
                    self.box(low, py, base, high, py + w, top, "beam", "B" + hidden)
                self.box(low, -y, eaves - w, high, y, eaves, "beam", hidden)
        if framed:
            w = 0.22
            for px in (-x, *((-DOOR - w, DOOR) if door else ()), x - w):
                self.box(px, -y - OUT, base if abs(px) > 2 or not door else 0, px + w, -y, eaves, "beam", "NB")
            for px in (-x, -w / 2, x - w):
                self.box(px, y, base, px + w, y + OUT, eaves, "beam", "SB")
            self.box(-x, -y - OUT, TALL, x, -y, TALL + w, "beam", "N")
            self.box(-x, y, eaves - w, x, y + OUT, eaves, "beam", "S")
        for floor in range(windows):
            z = base + 1.45 + 2.9 * floor
            for px in (-1, 1):
                if x - DOOR > 1.9:
                    self.window("S", -y, px * (x + DOOR) / 2, z)
                    self.window("N", y, px * x / 2, z)
            for s, name in ((-1, "W"), (1, "E")):
                for py in (-y / 2, y / 2):
                    if y > 2.4:
                        self.window(name, s * x, py, z)
        if windows > 1:
            self.window("S", -y, 0, base + 1.45 + 2.9)

    def chimney(self, x, y, z0, z1, wide=0.45):
        if self.flat:
            z0, z1 = self.eaves + 0.2, self.eaves + 1.6
        self.box(x - wide, y - wide, z0, x + wide, y + wide, z1, "base", "BT")
        self.box(x - wide - 0.1, y - wide - 0.1, z1, x + wide + 0.1, y + wide + 0.1, z1 + 0.2, "base")
        self.face([(x - 0.2, y - 0.2, z1 + 0.21), (x + 0.2, y - 0.2, z1 + 0.21), (x + 0.2, y + 0.2, z1 + 0.21), (x - 0.2, y + 0.2, z1 + 0.21)], "dark")

    def crown(self, x, y, r, z, sides=8, turn=0.0, what="wall", wall=0.4):
        """Battlements around a round top: a wall to the breast, and a tooth on each side"""
        at = lambda n, radius, h: (x + radius * math.cos(turn + math.tau * n / sides), y + radius * math.sin(turn + math.tau * n / sides), h)
        for n in range(sides):
            a, b, c, d = at(n, r, z), at(n + 1, r, z), at(n, r - wall, z), at(n + 1, r - wall, z)
            up = lambda p, h: (p[0], p[1], z + h)
            self.face([a, b, up(b, 0.7), up(a, 0.7)], what)
            self.face([d, c, up(c, 0.7), up(d, 0.7)], what)
            self.face([up(a, 0.7), up(b, 0.7), up(d, 0.7), up(c, 0.7)], what)
            mix = lambda p, q, t, h: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h)
            o0, o1, i0, i1 = ((p, q, t) for p, q, t in ((a, b, 0.25), (a, b, 0.75), (c, d, 0.25), (c, d, 0.75)))
            for p, q in ((o0, o1), (o1, i1), (i1, i0), (i0, o0)):
                self.face([mix(*p, 0.7), mix(*q, 0.7), mix(*q, 1.4), mix(*p, 1.4)], what)
            self.face([mix(*o0, 1.4), mix(*o1, 1.4), mix(*i1, 1.4), mix(*i0, 1.4)], what)

    def parts(self):
        out = []
        for what, (spots, normals, laid, faces) in self.by.items():
            made = self.stuff[what]
            out.append(glb.Part(glb.Material(made.name, made.color, made.picture, made.shines), spots, normals, laid, faces, "building"))
        return out


# ---- the buildings ----------------------------------------------------------------------------------------------------
def cottage(b):
    b.walls(3.9, 3.2, 3.6, 6.9)
    b.gable(3.9, 3.2, 3.6, 6.9)
    b.chimney(2.3, 1.2, 4.6, 7.9)


def inn(b):
    b.walls(8.2, 4.1, 6.5, 10.4, windows=2)
    if b.framed:
        b.box(-8.2, -4.1 - OUT, 3.35, 8.2, -4.1, 3.6, "beam", "N")
    b.gable(8.2, 4.1, 6.5, 10.4)
    for x in (-5.6, 5.6):
        b.chimney(x, 1.4, 7.6, 11.6)
    b.box(2.0, -4.9, 3.9, 2.14, -4.1, 4.04, "beam")  # the arm that its sign hangs on
    b.box(2.03, -4.85, 3.05, 2.11, -4.25, 3.75, "beam")


def barn(b):
    b.walls(6.4, 4.0, 3.7, 8.0, base=0.3, windows=0)
    b.gable(6.4, 4.0, 3.7, 8.0)


def hut(b):
    """Round, with a pointed roof that hangs far down. Its front is a flat porch for the door"""
    b.drum(0, 0.5, 0, 3.0, 3.5, 3.0, "wall", 12, top=False, turn=math.pi / 12, without=(7, 8, 9))  # the porch is where these three sides would be
    edge, back = 3.0 * math.cos(math.radians(45)), 0.5 - 3.0 * math.sin(math.radians(45))
    b.front(-1.45, 1.45, -3.15, 3.5, "wall")
    for s in (-1, 1):
        ring = [(s * 1.45, -3.15, 0), (s * 1.45, back, 0), (s * 1.45, back, 3.5), (s * 1.45, -3.15, 3.5)]
        beside = [(s * 1.45, back, 0), (s * edge, back, 0), (s * edge, back, 3.5), (s * 1.45, back, 3.5)]
        b.face(beside if s > 0 else beside[::-1], "wall")
        b.face(ring if s > 0 else ring[::-1], "wall")
        slab = [(0, -3.6, 4.5), (s * 1.95, -3.6, 3.3), (s * 1.95, 0, 3.3), (0, 0, 4.5)]
        b.face(slab if s < 0 else slab[::-1], "roof")
        b.face(slab[::-1] if s < 0 else slab, "beam")
    b.face([(-1.45, -3.15, 3.5), (1.45, -3.15, 3.5), (0, -3.15, 4.4)], "wall")
    b.drum(0, 0.5, 3.1, 3.75, 6.9, 0, "roof", 12, turn=math.pi / 12)
    b.drum(0, 0.5, 3.09, 3.75, 3.1, 2.8, "beam", 12, top=False, turn=math.pi / 12)


def tower(b, roofed=False):
    """Eight sides with a flat front, and battlements or a pointed roof"""
    r, high, turn = 3.5, 10.5, math.pi / 8
    flat = r * math.cos(math.pi / 8)
    half = r * math.sin(math.pi / 8)
    ring = lambda radius, z: [(radius * math.cos(turn + math.tau * n / 8), radius * math.sin(turn + math.tau * n / 8), z) for n in range(8)]
    low, top = ring(r, 0), ring(r, high)
    for n in range(8):
        if n != 5:
            b.face([low[n], low[(n + 1) % 8], top[(n + 1) % 8], top[n]], "wall")
    b.front(-half, half, -flat, high, "wall")
    for z, out in ((4.2, 0.12), (7.6, 0.12)):
        b.drum(0, 0, z, r + out, z + 0.25, r + out, "base", 8, bottom=True, turn=turn)
    b.window("S", -flat, 0, 6.0, 0.5, 1.1)
    b.window("E", flat, 0, 6.0, 0.5, 1.1)
    b.window("W", -flat, 0, 6.0, 0.5, 1.1)
    b.drum(0, 0, high, r, high + 0.7, r + 0.5, "base", 8, turn=turn)
    if roofed:
        b.drum(0, 0, high + 0.7, r + 0.25, high + 2.6, r + 0.25, "wall", 8, turn=turn)
        b.drum(0, 0, high + 2.3, r + 0.9, high + 7.4, 0, "roof", 8, bottom=True, turn=turn)
    else:
        b.crown(0, 0, r + 0.5, high + 0.7, turn=turn)


def wizard_tower(b):
    tower(b, True)


def chapel(b):
    """A nave with a steep roof and tall windows, and a square tower with a spire, in whose front the door is"""
    with b.turned(0, 2.4):
        b.walls(5.8, 3.5, 4.6, 8.4, windows=0, door=False, framed=False)
        for x in (-3.6, -1.2, 1.2, 3.6):
            b.window("S", -3.5, x, 2.7, 0.8, 2.0)
            b.window("N", 3.5, x, 2.7, 0.8, 2.0)
        b.gable(5.8, 3.5, 4.6, 8.4)
    r, y0, y1, high = 2.2, -7.4, -3.2, 10.6
    b.face([(r, y0, 0), (r, y1, 0), (r, y1, high), (r, y0, high)], "wall")
    b.face([(-r, y1, 0), (-r, y0, 0), (-r, y0, high), (-r, y1, high)], "wall")
    b.face([(r, y1, 4.0), (-r, y1, 4.0), (-r, y1, high), (r, y1, high)], "wall")
    b.front(-r, r, y0, high, "wall", 0.5)
    for z in (4.6, 7.4):
        b.box(-r - 0.12, y0 - 0.12, z, r + 0.12, y1 + 0.12, z + 0.22, "base")
    middle = (y0 + y1) / 2
    b.window("S", y0, 0, 9.0, 0.9, 1.3)
    b.window("W", -r, middle, 9.0, 0.9, 1.3)
    b.window("E", r, middle, 9.0, 0.9, 1.3)
    b.window("S", y0, 0, 6.1, 0.7, 1.2)
    b.drum(0, middle, high, (r + 0.35) * 2 ** 0.5, high + 5.2, 0, "roof", 4, bottom=True, turn=math.pi / 4)


def pyramid(b):
    """Steps of large blocks with a stair in front, and a shrine on top. Nobody lives in it, so it has no door"""
    steps, high, half, back = 5, 1.7, 8.2, 1.4
    for n in range(steps):
        r = half - n * back
        b.box(-r, -r, n * high, r, r, (n + 1) * high, "wall", "B")
        b.box(-r - 0.08, -r - 0.08, (n + 1) * high - 0.3, r + 0.08, r + 0.08, (n + 1) * high + 0.03, "base")
    for n in range(4 * steps):  # the stair: it begins before the lowest step, and each of its own is a block that reaches into the pyramid
        y = -half + (n - 3) * back / 4
        b.box(-1.5, y, max(0.0, (n - 4) * high / 4), 1.5, y + back + 0.1, (n + 1) * high / 4, "base", "BN")
    top = steps * high
    for x in (-1, 1):
        for y in (-0.9, 0.9):
            b.box(x * 1.1 - 0.25, y - 0.25, top, x * 1.1 + 0.25, y + 0.25, top + 2.2, "base", "BT")
    b.box(-1.7, -1.5, top + 2.2, 1.7, 1.5, top + 2.7, "wall")


def temple(b):
    """Columns all around a closed hall, on three steps, under a flat gable"""
    for n in range(3):
        b.box(-8.6 + 0.35 * n, -8.6 + 0.35 * n, 0.0, 8.6 - 0.35 * n, 8.6 - 0.35 * n, 0.2 * (n + 1), "base", "B")
    for x in range(6):
        for y in range(6):
            if x in (0, 5) or y in (0, 5):
                px, py = -7.2 + 2.88 * x, -7.2 + 2.88 * y
                b.drum(px, py, 0.6, 0.52, 5.6, 0.42, "wall", 10, top=False)
                b.box(px - 0.6, py - 0.6, 0.6, px + 0.6, py + 0.6, 0.85, "base", "B")
                b.box(px - 0.6, py - 0.6, 5.6, px + 0.6, py + 0.6, 5.9, "base", "T")
    b.box(-5.2, -5.2, 0.6, 5.2, 5.2, 5.9, "wall", "BT")
    b.box(-7.9, -7.9, 5.9, 7.9, 7.9, 6.7, "base")
    for s in (-1, 1):
        b.face([(-s * 7.9, s * 7.9, 6.7), (0, s * 7.9, 9.4), (s * 7.9, s * 7.9, 6.7)], "wall")
        slab = [(s * 8.4, -8.4, 6.6), (s * 8.4, 8.4, 6.6), (0, 8.4, 9.6), (0, -8.4, 9.6)]
        b.face(slab if s > 0 else slab[::-1], "roof")
        b.face([(x, y, z - 0.15) for x, y, z in (slab[::-1] if s > 0 else slab)], "beam")


def tent(b):
    """A tent of cloth over a ridge pole, open in front, with pegs"""
    for s in (-1, 1):
        for out, inner in ((True, 0.0), (False, 0.04)):
            slab = [(s * 2.6, -3.0, 0), (s * 2.6, 3.0, 0), (0, 3.0, 3.1), (0, -3.0, 3.1)]
            points = slab if (s > 0) == out else slab[::-1]
            b.face([(x - s * inner, y, max(0, z - inner)) for x, y, z in points], "roof")
        flap = [(s * 2.6, -3.0, 0), (0, -3.0, 3.1), (s * 1.5, -3.25, 0)]
        b.face(flap if s > 0 else flap[::-1], "roof")
        b.face(flap[::-1] if s > 0 else flap, "roof")
    b.face([(2.6, 3.0, 0), (-2.6, 3.0, 0), (0, 3.0, 3.1)], "roof")
    b.face([(-2.6, 2.98, 0), (2.6, 2.98, 0), (0, 2.98, 3.1)], "roof")
    for y in (-3.05, 3.05):
        b.drum(0, y, 0, 0.07, 3.45, 0.06, "beam", 6)


def well(b):
    b.drum(0, 0, 0, 1.15, 0.95, 1.1, "base", 12, top=False)
    ring = lambda r, z: [(r * math.cos(math.tau * n / 12), r * math.sin(math.tau * n / 12), z) for n in range(12)]
    out, inside, deep = ring(1.18, 0.95), ring(0.8, 0.95), ring(0.8, 0.25)
    for n in range(12):
        m = (n + 1) % 12
        b.face([out[n], out[m], inside[m], inside[n]], "base")
        b.face([inside[n], inside[m], deep[m], deep[n]], "base")
    b.face(deep, "dark")
    for x in (-1, 1):
        b.box(x * 1.0 - 0.08, -0.08, 0.9, x * 1.0 + 0.08, 0.08, 2.5, "beam", "B")
    b.box(-1.0, -0.06, 1.9, 1.0, 0.06, 2.02, "beam")
    b.gable(1.0, 0.8, 2.3, 3.1, 0.2, 0.25, 0.1)


def obelisk(b):
    b.box(-1.3, -1.3, 0, 1.3, 1.3, 0.4, "base", "B")
    b.box(-1.0, -1.0, 0.4, 1.0, 1.0, 0.9, "base", "B")
    b.drum(0, 0, 0.9, 0.95, 7.2, 0.62, "wall", 4, top=False, turn=math.pi / 4)
    b.drum(0, 0, 7.2, 0.62, 8.0, 0, "base", 4, turn=math.pi / 4)


def columns(b):
    """Old columns in a ring, some of them broken, one of them fallen"""
    for n, high in enumerate((5.2, 5.2, 2.1, 4.1, 5.2, 1.2, 3.0)):
        x, y = 3.4 * math.cos(math.tau * n / 8), 3.4 * math.sin(math.tau * n / 8)
        b.box(x - 0.62, y - 0.62, 0, x + 0.62, y + 0.62, 0.35, "base", "B")
        b.drum(x, y, 0.35, 0.5, high, 0.43, "wall", 10)
        if high > 5:
            b.box(x - 0.6, y - 0.6, high, x + 0.6, y + 0.6, high + 0.35, "base")


def ruin(b):
    """What is left of a house: walls that break off in steps, without a roof"""
    def broken(x0, y0, x1, y1, heights):
        many = len(heights)
        for n, z in enumerate(heights):
            if z:
                a, c = (x0 + (x1 - x0) * n / many, x0 + (x1 - x0) * (n + 1) / many), (y0 + (y1 - y0) * n / many, y0 + (y1 - y0) * (n + 1) / many)
                wide = 0.3
                (ax, bx), (ay, by) = (a, (y0 - wide, y0 + wide)) if y0 == y1 else ((x0 - wide, x0 + wide), c)
                b.box(ax, ay, 0, bx, by, z, "wall", "B")
    broken(-4.0, 3.6, 4.0, 3.6, (4.2, 3.9, 3.1, 2.4, 2.9, 3.6, 3.8, 2.2))
    broken(-4.0, -3.3, -4.0, 3.3, (1.1, 1.9, 2.6, 2.3, 3.4, 4.1))
    broken(4.0, -3.3, 4.0, 3.3, (0.5, 0.9, 0.0, 1.4, 1.7, 2.1))
    broken(-4.0, -3.6, 4.0, -3.6, (1.3, 0.8, 0.4, 0.0, 0.0, 0.6, 1.0, 0.7))


class Form(NamedTuple):
    """One kind of building. size: its tiles; doors: whether the game hangs a door in it; solid: nobody walks where it stands. Otherwise blocks says where not: [(x, y, wide, deep)]; flat: its roof
    may be flat; roofed: whether it has one at all"""
    name: str
    words: str
    make: Callable
    size: tuple = (1, 1)
    doors: bool = True
    solid: bool = True
    blocks: tuple = ()
    flat: bool = False
    roofed: bool = True


RING = tuple((3.4 * math.cos(math.tau * n / 8), 3.4 * math.sin(math.tau * n / 8), 1.3, 1.3) for n in range(7))
WALLS = ((0, 3.6, 8.6, 0.8), (-4.0, 0, 0.8, 7.4), (4.0, -2.0, 0.8, 2.4), (4.0, 1.7, 0.8, 3.2), (-2.5, -3.6, 3.2, 0.8), (2.6, -3.6, 3.0, 0.8))
# The first whose words fit is taken, so what says more stands before what says less. One more building is one more function and one more line here
FORMS = (
    Form("Wizard Tower", r"(?:wizard|mage|sorcerer|witch)(?:'?s)?'? towers?|(?:pointed|roofed) towers?", wizard_tower),
    Form("Tower", r"(?:watch|guard|round|stone|bell)? ?-?towers?|watchtowers?|keeps?", tower, roofed=False),
    Form("Inn", r"inns?|taverns?|pubs?|ale ?houses?|guild ?halls?|town halls?|manors?|mead ?halls?|long ?houses?", inn, (2, 1), flat=True),
    Form("Barn", r"barns?|stables?|granar(?:y|ies)|ware ?houses?|workshops?|smith(?:y|ies)|forges?|mills?", barn, (2, 1), flat=True),
    Form("Hut", r"(?:round )?huts?|igloos?|yurts?|hovels?|round ?houses?", hut),
    Form("Chapel", r"chapels?|church(?:es)?|monaster(?:y|ies)|abbeys?|cathedrals?", chapel, (1, 2)),
    Form("Temple", r"temples?|sanctuar(?:y|ies)|pantheons?", temple, (2, 2), False),
    Form("Pyramid", r"(?:step(?:ped)? )?pyramids?|ziggurats?", pyramid, (2, 2), False, roofed=False),
    Form("Tent", r"tents?|pavilions?|camps?", tent, (1, 1), False, False, ((-1.3, 0.2, 2.2, 5.4), (1.3, 0.2, 2.2, 5.4))),
    Form("Well", r"wells?", well, (1, 1), False),
    Form("Obelisk", r"obelisks?|monoliths?|standing stones?|menhirs?", obelisk, (1, 1), False, roofed=False),
    Form("Columns", r"(?:broken |fallen |old )?(?:columns?|pillars?)|stone circles?", columns, (1, 1), False, False, RING, roofed=False),
    Form("Ruin", r"(?:ruined|burnt|collapsed|destroyed) (?:houses?|cottages?|buildings?|walls?)|ruins?", ruin, (1, 1), False, False, WALLS, roofed=False),
    Form("House", r"houses?|cottages?|cabins?|homes?|farm ?houses?|dwellings?|shops?|lodges?|buildings?|shacks?", cottage, flat=True),
)


def built(form, stuff, path, flat=False, framed=True):
    """Writes the building as a .glb -> how many triangles it has"""
    b = Building(stuff, flat, framed)
    form.make(b)
    parts = b.parts()
    glb.write(path, parts)
    return sum(len(p.faces) for p in parts)


def feature(form, file, name=""):
    """What the design of a tileset says of it"""
    out = {"name": name or form.name, "size": list(form.size), "parts": [{"shape": "model", "file": file, "solid": form.solid},
                                                                       *({"shape": "blocker", "x": round(x, 2), "y": round(y, 2), "width": w, "depth": d} for x, y, w, d in form.blocks)]}
    return {**out, "doors": [{"part": 0, "side": "S"}]} if form.doors else out
