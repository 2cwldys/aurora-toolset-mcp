"""Faces of our own: a head that is no head of the game, made from measures. Each part of the face is one number of Face, 0 is usual, 1 is much of it and -1 little. So a sentence sets some of them, and a slider would set one.
One surface says how far the skin lies from the middle of the head, for each direction and height. The model takes its corners from it, and the picture its light and shadow, much finer: so both always fit.
As in the game one half is painted, and both sides use it. The skin is painted in the dye of the skin, brows and lashes in that of the hair: every skin of the game and of a race of one's own works.
    head(Face(), size) -> (the picture's layers, glb.Part), see also heads.py for what grows on it"""
import bisect
import functools
import math
import random
from typing import NamedTuple

SIDE = 256  # of the picture
HIGH = 0.235  # meters from the chin to the crown, for a man


class Face(NamedTuple):
    woman: float = 0.0  # 0 to 1: a smaller jaw, no brow ridge, fuller lips
    age: float = 0.0  # 0 to 1: wrinkles, hollow cheeks
    wide: float = 0.0  # the whole head
    long: float = 0.0  # from the eyes to the chin
    forehead: float = 0.0  # how high
    slope: float = 0.0  # how far the forehead lies back
    brow: float = 0.0  # the ridge above the eyes
    deep: float = 0.0  # how deep the eyes lie
    eyes: float = 0.0  # their size
    apart: float = 0.0  # how far from each other
    slant: float = 0.0  # their outer corners go up
    bones: float = 0.0  # the cheekbones
    hollow: float = 0.0  # the cheeks below them; full ones are negative
    nose: float = 0.0  # its length
    bridge: float = 0.0  # 1 is a hook, -1 is turned up
    nostrils: float = 0.0  # how wide
    lips: float = 0.0  # how full
    mouth: float = 0.0  # how wide
    jaw: float = 0.0  # how wide
    chin: float = 0.0  # how far it stands out
    square: float = 0.0  # a square chin; a pointed one is negative
    muzzle: float = 0.0  # 0 to 1: nose and mouth stand out as a snout
    ears: float = 0.0  # their size
    point: float = 0.0  # 0 to 1: how pointed they are
    brows: float = 0.0  # how thick the eyebrows are. -1: none
    frown: float = 0.0  # their inner ends go down; up when negative
    open: float = 0.0  # the eyes are wide open; narrow when negative
    smile: float = 0.0  # the corners of the mouth go up; down when negative
    lower: float = 0.0  # how long the chin is, from the mouth down
    freckles: float = 0.0  # 0 to 1
    rough: float = 0.0  # 0 to 1: skin of wind and weather
    dark: float = 0.0  # painted eyes and lips
    stubble: float = 0.0  # 0 to 1: a beard of three days
    soft: float = 0.0  # 1: round and soft, no bone is to be seen; -1: all corners and edges
    child: float = 0.0  # 0 to 1: large eyes low on the face, a high round forehead, full cheeks, a small nose, hardly any jaw. Measured on the two children of the game


def through(stops, t):
    """A curve through (place, value) without any bend, or the light would show a ring there"""
    if t <= stops[0][0]:
        return stops[0][1]
    for n, ((a, p), (b, q)) in enumerate(zip(stops, stops[1:])):
        if t <= b:
            s, step = (t - a) / (b - a), b - a
            into = (q - stops[n - 1][1]) / (b - stops[n - 1][0]) if n else (q - p) / step
            out = (stops[n + 2][1] - p) / (stops[n + 2][0] - a) if n + 2 < len(stops) else (q - p) / step * 1.6
            return p * (1 + 2 * s) * (1 - s) ** 2 + q * s * s * (3 - 2 * s) + step * (into * s * (1 - s) ** 2 - out * s * s * (1 - s))
    return stops[-1][1]


class Curve:
    """The same curve as through(), for one that is asked a thousand times: what its pieces need is worked out once"""
    def __init__(self, stops):
        self.at, self.first, self.last, self.pieces = [a for a, _ in stops], stops[0], stops[-1], []
        for n, ((a, p), (b, q)) in enumerate(zip(stops, stops[1:])):
            step = b - a
            self.pieces.append((a, step, p, q, (q - stops[n - 1][1]) / (b - stops[n - 1][0]) if n else (q - p) / step, (stops[n + 2][1] - p) / (stops[n + 2][0] - a) if n + 2 < len(stops) else (q - p) / step * 1.6))

    def __call__(self, t):
        if t <= self.first[0] or t > self.last[0]:
            return (self.first if t <= self.first[0] else self.last)[1]
        a, step, p, q, into, out = self.pieces[bisect.bisect_left(self.at, t) - 1]
        s = (t - a) / step
        return p * (1 + 2 * s) * (1 - s) ** 2 + q * s * s * (3 - 2 * s) + step * (into * s * (1 - s) ** 2 - out * s * s * (1 - s))


def even(x):
    """From 0 to 1 without a bend at either end"""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def hill(x, wide):
    return math.exp(-(x / wide) ** 2)


# as far from the middle as with people of the game, measured on a dozen of its heads: flat in front from the brow to the chin, narrower from the cheekbones down, a crown that isn't pointed
FRONT = ((0.0, 0.385), (0.05, 0.425), (0.1, 0.438), (0.17, 0.424), (0.23, 0.438), (0.32, 0.44), (0.42, 0.43), (0.52, 0.415), (0.6, 0.422), (0.68, 0.448), (0.76, 0.438), (0.83, 0.395), (0.9, 0.325), (0.95, 0.24), (0.98, 0.155), (0.993, 0.085), (1.0, 0.0))
SIDES = ((0.0, 0.125), (0.06, 0.185), (0.13, 0.232), (0.22, 0.262), (0.34, 0.281), (0.46, 0.296), (0.58, 0.302), (0.7, 0.302), (0.8, 0.29), (0.88, 0.252), (0.94, 0.19), (0.98, 0.11), (0.993, 0.06), (1.0, 0.0))
BACK = ((0.0, 0.2), (0.15, 0.27), (0.3, 0.37), (0.45, 0.435), (0.6, 0.468), (0.72, 0.47), (0.82, 0.42), (0.9, 0.34), (0.95, 0.255), (0.98, 0.165), (0.993, 0.09), (1.0, 0.0))
LID = 0.012


class Surface:
    """The skin of a face. All lengths are shares of the height of the head"""
    def __init__(self, face):
        f = self.face = face
        self.sides = 1 + 0.17 * f.wide - 0.03 * f.woman + 0.15 * f.child
        self.bony = max(0.0, 1 - 0.8 * f.soft - 0.5 * f.woman - f.child)  # how much of the bones is to be seen
        self.eye_at = 0.121 + 0.02 * f.apart + 0.01 * f.wide + 0.018 * f.child  # to the side
        self.eye_wide = 0.052 * (1 + 0.24 * f.eyes + 0.24 * max(f.woman, f.child) + 0.5 * f.child)
        self.lips = 1 + 0.5 * f.lips + 0.5 * f.woman - 0.3 * f.age
        self.wide_mouth = 0.094 * (1 + 0.25 * f.mouth - 0.06 * f.woman - 0.16 * f.child)
        self.eye, self.mouth = 0.56 - 0.005 * f.woman, 0.218 + 0.028 * f.lower - 0.01 * f.woman  # heights, 0 is the chin and 1 the crown
        self.nose_low = 0.344 + 0.014 * f.lower - 0.028 * f.nose + 0.004 * f.woman + 0.022 * f.child

    def brow(self, run):
        """How high over the middle of the eye its line is, from the inner end (0) to the outer one (1). That of a child lies level: with a low inner end it looks cross"""
        f = self.face
        arch = (0.011 + 0.01 * f.woman) * math.sin(math.pi * min(1.0, run * 1.15)) - 0.01 * run + (0.006 + 0.008 * f.woman) * f.child * (1 - run) ** 1.5
        return 0.043 + 0.009 * f.woman + 0.024 * f.child - 0.006 * f.brow + arch + (0.024 - 0.01 * f.woman) * f.frown * (run - 0.45)

    def lip(self, x):
        """How much higher or lower the line between the lips lies there"""
        return (0.02 * self.face.smile - 0.004 + 0.007 * self.face.woman) * min(1.4, (x / self.wide_mouth) ** 2) + 0.0035 * hill(x, 0.016) * -1 + 0.002 * hill(x - 0.03, 0.016)

    def height(self, turn, t):
        """The real height for a row: the lower edge rises from the chin to the ear"""
        rise = 0.215 * max(0.0, min(1.0, (abs(turn) - 26) / 64)) ** 1.15 * (1 - 0.2 * max(0.0, (abs(turn) - 110) / 70))
        t = rise + t * (1 - rise)
        longer, tall, s = 1 + 0.1 * self.face.long - 0.11 * self.face.child, 1 + 0.08 * self.face.forehead + 0.14 * self.face.child, (t - self.eye + 0.12) / 0.24
        return longer * t + (tall - longer) * 0.24 * (0.0 if s <= 0 else s ** 3 - s ** 4 / 2 if s < 1 else s - 0.5)  # both meet without a crease

    def far(self, turn, t, fine=False):
        """How far the skin is from the middle. fine: with all that is only painted, for a picture"""
        f, a = self.face, math.radians(turn)
        real = self.raw_height(turn, t)
        s, c = abs(math.sin(a)), math.cos(a)
        front, side, back = through(FRONT, real), through(SIDES, real) * self.sides, through(BACK, real)
        low = 1.25 * max(0.0, 1 - real / 0.6) ** 1.7
        side *= 1 + low * (0.2 * f.jaw - 0.2 * max(f.woman, f.child) + 0.1 * f.square) + (0.045 + 0.05 * f.square) * self.bony * hill(real - 0.16, 0.11)  # the corner of the jaw
        front -= 0.09 * f.slope * max(0.0, real - 0.6) / 0.3 if real > 0.6 else 0
        front += 0.018 * f.child * hill(real - 0.8, 0.1)  # a round forehead
        n = 2.1 + (0.45 * f.square + 0.12 * f.jaw - 0.15 * f.woman + 0.25 * self.bony) * low + (0.2 + 0.3 * self.bony) * hill(real - 0.6, 0.2)
        depth = front if c > 0 else back
        if side <= 1e-6 or depth <= 1e-6:
            return 0.0
        r = ((s / side) ** n + (abs(c) / depth) ** n) ** (-1 / n)
        if turn < 100 and 0 < real < 0.85:
            r += self.bumps(r * s, real, c, fine) * even((100 - turn) / 45)
        return r

    def raw_height(self, turn, t):
        rise = 0.215 * max(0.0, min(1.0, (abs(turn) - 26) / 64)) ** 1.15 * (1 - 0.2 * max(0.0, (abs(turn) - 110) / 70))
        return rise + t * (1 - rise)

    def bumps(self, x, z, c, fine):
        """What makes a face of an egg. x: to the side, z: how high"""
        f, out = self.face, 0.0
        # brow and eyes
        out += (0.013 + 0.008 * self.bony + 0.023 * f.brow - 0.009 * max(f.woman, 1.3 * f.child)) * hill(z - self.eye - 0.066 - 0.012 * hill(x - 0.13, 0.06), 0.03) * (1 - hill(x, 0.03) * 0.35) * even((0.28 - x) / 0.12)
        dx, dz = x - self.eye_at, z - self.eye - 0.35 * f.slant * (x - self.eye_at)
        out -= (0.034 + 0.03 * f.deep + 0.01 * f.age) * hill(dx, 0.075) * hill(dz - 0.004, 0.05)
        ball = 1 - (dx / (self.eye_wide * 1.05)) ** 2 - (dz / (self.eye_wide * 0.72)) ** 2
        out += 0.02 * math.sqrt(ball) if ball > 0 else 0
        # nose
        top, low = self.eye + 0.055, self.nose_low
        if low - 0.055 < z < top + 0.05:
            down = max(0.0, min(1.0, (top - z) / (top - low)))
            ridge = (0.022 + 0.09 * down ** 1.2 * (1 - 0.13 * max(0.0, down - 0.86) / 0.14) + 0.045 * f.bridge * math.sin(math.pi * min(1, down * 1.35)) - 0.022 * max(0, -f.bridge) * math.sin(math.pi * down)) * (1 + 0.3 * f.nose) * (1 - 0.48 * f.child) * (1 - 0.22 * f.woman)
            fall = max(0.0, 1 - ((low - z) / 0.042) ** 1.6) if z < low else 1.0 if z < top else (1 - (z - top) / 0.05) ** 2
            thick = (0.026 + 0.017 * down) * (1 + 0.4 * f.nostrils * down - 0.2 * f.woman)
            out += ridge * fall * hill(x, thick * 1.35)
            out += 0.028 * (1 + 0.42 * f.nostrils) * (1 - 0.3 * f.child) * hill(x - 0.044 * (1 + 0.38 * f.nostrils), 0.02) * hill(z - low - 0.018, 0.024)
        # cheeks and temples
        out += (0.007 + 0.008 * self.bony + 0.013 * f.bones + 0.002 * f.woman) * hill(x - 0.225, 0.06) * hill(z - self.eye + 0.095 - 0.25 * (x - 0.2), 0.055) * even((c - 0.08) / 0.5)
        out -= (0.005 + 0.009 * self.bony + 0.024 * f.hollow + 0.01 * f.age - 0.03 * f.child) * hill(x - 0.19, 0.07) * hill(z - 0.29, 0.115) * even((c - 0.05) / 0.5)
        out -= (0.004 + 0.014 * self.bony + 0.01 * f.age) * hill(x - 0.31, 0.05) * hill(z - self.eye - 0.11, 0.09)
        # mouth and chin
        out += 0.17 * f.muzzle * hill(x, 0.15) * hill(z - 0.285, 0.14)
        out += 0.012 * hill(x, 0.12) * hill(z - self.mouth - 0.02, 0.06)
        across, line = max(0.0, 1 - (x / self.wide_mouth) ** 2), self.mouth + self.lip(x)
        arch = 0.004 * hill(x - 0.022, 0.018) - 0.003 * hill(x, 0.01)
        full = self.lips ** 0.5
        out += 0.019 * self.lips * across ** 0.5 * (hill(z - line - 0.016 * full - arch, 0.0135 * full) + 1.15 * hill(z - line + 0.02 * full, 0.0165 * full))
        out -= (0.017 if fine else 0.006) * min(1.0, across * 4) * hill(z - line, 0.0045)
        out -= (0.009 - 0.004 * f.woman) * hill(x, 0.075) * hill(z - self.mouth + 0.072, 0.022)
        out += (0.014 + 0.05 * f.chin) * hill(x, 0.065 + 0.04 * max(0, f.square) - 0.02 * max(0, -f.square)) * hill(z - 0.085, 0.055)
        if fine:
            out += self.lines(x, z) * even((c - 0.4) / 0.3)  # to the side x grows no more, and the folds would run on to the ear
        return out

    def beard(self, x, z, turn):
        """Where a beard would grow: above 0 inside"""
        edge = self.mouth + 0.035 + 0.62 * max(0.0, x - 0.11) ** 1.05 + (0.055 if x < 0.1 else 0.0) * max(0.0, 1 - x / 0.1) ** 0.3
        lips = 0.045 - math.hypot(x * 0.42, z - self.mouth + 0.004) if x < 0.11 else -1
        return min(edge - z, -lips if lips > 0 else 1.0)

    def lines(self, x, z):
        """What is painted only: the folds of the skin"""
        f, out = self.face, 0.0
        old, man = f.age, 1 - f.woman
        fold = 0.052 + 0.5 * max(0.0, self.nose_low + 0.02 - z) ** 0.9
        if self.mouth - 0.03 < z < self.nose_low + 0.03:  # from the nose to the corner of the mouth
            out -= (0.0035 + 0.011 * old + 0.002 * man) * (1 - 0.8 * f.child) * hill(x - fold, 0.011) * min(1.0, (self.nose_low + 0.03 - z) / 0.03)
        dx, dz = x - self.eye_at, z - self.eye - 0.35 * f.slant * (x - self.eye_at)
        lid = self.eye_wide * 0.5 * max(0.0, 1 - (dx / (self.eye_wide * 1.25)) ** 2) ** 0.6
        out -= 0.009 * hill(dz - lid - 0.012, 0.005) * (abs(dx) < self.eye_wide * 1.3)  # above the lid
        out -= (0.003 + 0.007 * old) * (1 - 0.7 * f.child) * hill(dz + lid + 0.016, 0.006) * hill(dx, self.eye_wide * 1.1)  # below the eye
        if old:
            for n, high in enumerate((0.71, 0.75, 0.79)):  # the forehead
                out -= 0.0045 * old * hill(z - high - 0.008 * math.cos(x * 22 + n), 0.0045) * max(0.0, 1 - x / 0.2)
            out -= 0.006 * old * hill(x - 0.024, 0.006) * hill(z - self.eye - 0.09, 0.03)  # between the brows
            for up in (-0.014, 0.0, 0.015):  # beside the eyes
                out -= 0.004 * old * hill(dz - up - up * (dx - self.eye_wide) * 12, 0.0035) * hill(dx - self.eye_wide * 1.55, 0.022)
        return out

    def skin(self, turns, rows):
        """[[place(turn, t, True) for turn in turns] for t in rows], for a picture with 65,536 dots: what a whole row or column shares is worked out once, and a hill that is far away is not climbed"""
        f, exp, sqrt, pi, out = self.face, math.exp, math.sqrt, math.pi, []
        columns = []
        for turn in turns:
            a = math.radians(turn)
            rise = self.raw_height(turn, 0.0)
            columns.append((turn, math.sin(a), abs(math.sin(a)), math.cos(a), rise, even((100 - turn) / 45) if turn < 100 else 0.0, even((math.cos(a) - 0.08) / 0.5), even((math.cos(a) - 0.05) / 0.5), even((math.cos(a) - 0.4) / 0.3)))
        front_of, side_of, back_of = Curve(FRONT), Curve(SIDES), Curve(BACK)
        jaw, corner = 0.2 * f.jaw - 0.2 * max(f.woman, f.child) + 0.1 * f.square, (0.045 + 0.05 * f.square) * self.bony
        blunt, skull, longer, tall = 0.45 * f.square + 0.12 * f.jaw - 0.15 * f.woman + 0.25 * self.bony, 0.2 + 0.3 * self.bony, 1 + 0.1 * f.long - 0.11 * f.child, 1 + 0.08 * f.forehead + 0.14 * f.child
        ridges, sockets, ball_wide, ball_high = 0.013 + 0.008 * self.bony + 0.023 * f.brow - 0.009 * max(f.woman, 1.3 * f.child), 0.034 + 0.03 * f.deep + 0.01 * f.age, self.eye_wide * 1.05, self.eye_wide * 0.72
        top, low_nose, nose, wing = self.eye + 0.055, self.nose_low, (1 + 0.3 * f.nose) * (1 - 0.48 * f.child) * (1 - 0.22 * f.woman), 0.044 * (1 + 0.38 * f.nostrils)
        wings, cheek = 0.028 * (1 + 0.42 * f.nostrils) * (1 - 0.3 * f.child), 0.007 + 0.008 * self.bony + 0.013 * f.bones + 0.002 * f.woman
        hollow, temple = 0.005 + 0.009 * self.bony + 0.024 * f.hollow + 0.01 * f.age - 0.03 * f.child, 0.004 + 0.014 * self.bony + 0.01 * f.age
        full, cleft, chin, chin_wide = self.lips ** 0.5, 0.009 - 0.004 * f.woman, 0.014 + 0.05 * f.chin, 0.065 + 0.04 * max(0, f.square) - 0.02 * max(0, -f.square)

        def shared(real):
            """What every direction of one height has in common: how wide and deep the head is, how blunt its corners are, and all hills that only go up and down"""
            low = 1.25 * max(0.0, 1 - real / 0.6) ** 1.7
            front, side = front_of(real), side_of(real) * self.sides * (1 + low * jaw + corner * hill(real - 0.16, 0.11))
            front -= 0.09 * f.slope * max(0.0, real - 0.6) / 0.3 if real > 0.6 else 0
            front += 0.018 * f.child * hill(real - 0.8, 0.1)
            z = real
            down = max(0.0, min(1.0, (top - z) / (top - low_nose)))
            ridge = (0.022 + 0.09 * down ** 1.2 * (1 - 0.13 * max(0.0, down - 0.86) / 0.14) + 0.045 * f.bridge * math.sin(pi * min(1, down * 1.35)) - 0.022 * max(0, -f.bridge) * math.sin(pi * down)) * nose
            fall = 0.0 if not low_nose - 0.055 < z < top + 0.05 else max(0.0, 1 - ((low_nose - z) / 0.042) ** 1.6) if z < low_nose else 1.0 if z < top else (1 - (z - top) / 0.05) ** 2
            return (side, front, back_of(real), 2.1 + blunt * low + skull * hill(real - 0.6, 0.2), ridge * fall, (0.026 + 0.017 * down) * (1 + 0.4 * f.nostrils * down - 0.2 * f.woman) * 1.35,
                    wings * hill(z - low_nose - 0.018, 0.024) if fall or low_nose - 0.055 < z < top + 0.05 else 0.0, hollow * hill(z - 0.29, 0.115), temple * hill(z - self.eye - 0.11, 0.09), 0.17 * f.muzzle * hill(z - 0.285, 0.14),
                    0.012 * hill(z - self.mouth - 0.02, 0.06), cleft * hill(z - self.mouth + 0.072, 0.022), chin * hill(z - 0.085, 0.055))

        for t in rows:
            line, kept = [], (None, None)
            for turn, sine, s, c, rise, goes, cheeks, hollows_, folds in columns:
                z = rise + t * (1 - rise)
                if kept[0] != z:  # in front all directions have the same height
                    kept = z, shared(z)
                side, front, back, n, ridge, thick, wing_high, hollow_high, temple_high, muzzle_high, mouth_high, cleft_high, chin_high = kept[1]
                depth, r = front if c > 0 else back, 0.0
                if side > 1e-6 and depth > 1e-6:
                    r = ((s / side) ** n + (abs(c) / depth) ** n) ** (-1 / n)
                    if goes and 0 < z < 0.85:
                        x, up = r * s, 0.0
                        # brow and eyes, see bumps() for all of this
                        if abs(z - self.eye - 0.066) < 0.16 and x < 0.28:
                            q = (z - self.eye - 0.066 - 0.012 * exp(-((x - 0.13) / 0.06) ** 2)) / 0.03
                            up += ridges * exp(-q * q) * (1 - exp(-(x / 0.03) ** 2) * 0.35) * even((0.28 - x) / 0.12)
                        dx = x - self.eye_at
                        dz = z - self.eye - 0.35 * f.slant * dx
                        if abs(dz) < 0.25:
                            up -= sockets * exp(-(dx / 0.075) ** 2) * exp(-((dz - 0.004) / 0.05) ** 2)
                            ball = 1 - (dx / ball_wide) ** 2 - (dz / ball_high) ** 2
                            up += 0.02 * sqrt(ball) if ball > 0 else 0
                        if ridge:
                            up += ridge * exp(-(x / thick) ** 2)
                        if wing_high:
                            up += wing_high * exp(-((x - wing) / 0.02) ** 2)
                        if cheeks:
                            up += cheek * exp(-((x - 0.225) / 0.06) ** 2) * exp(-((z - self.eye + 0.095 - 0.25 * (x - 0.2)) / 0.055) ** 2) * cheeks
                        if hollows_:
                            up -= hollow_high * exp(-((x - 0.19) / 0.07) ** 2) * hollows_
                        up -= temple_high * exp(-((x - 0.31) / 0.05) ** 2)
                        up += muzzle_high * exp(-(x / 0.15) ** 2)
                        up += mouth_high * exp(-(x / 0.12) ** 2)
                        wide = max(0.0, 1 - (x / self.wide_mouth) ** 2)
                        if wide and abs(z - self.mouth) < 0.2:
                            lips = self.mouth + self.lip(x)
                            arch = 0.004 * exp(-((x - 0.022) / 0.018) ** 2) - 0.003 * exp(-(x / 0.01) ** 2)
                            up += 0.019 * self.lips * wide ** 0.5 * (exp(-((z - lips - 0.016 * full - arch) / (0.0135 * full)) ** 2) + 1.15 * exp(-((z - lips + 0.02 * full) / (0.0165 * full)) ** 2))
                            up -= 0.017 * min(1.0, wide * 4) * exp(-((z - lips) / 0.0045) ** 2)
                        up -= cleft_high * exp(-(x / 0.075) ** 2)
                        up += chin_high * exp(-(x / chin_wide) ** 2)
                        if folds:
                            up += self.lines(x, z) * folds
                        r += up * goes
                v = (z - self.eye + 0.12) / 0.24
                line.append((sine * r, c * r, longer * z + (tall - longer) * 0.24 * (0.0 if v <= 0 else v ** 3 - v ** 4 / 2 if v < 1 else v - 0.5)))
            out.append(line)
        return out

    def place(self, turn, t, fine=False):
        """-> (x to the right, y to the front, z up), 0 is the chin and the middle of the head"""
        a, r = math.radians(turn), self.far(turn, t, fine)
        return math.sin(a) * r, math.cos(a) * r, self.height(turn, t)


# ---- the model --------------------------------------------------------------------------------------------------------
TURNS = (0, 4.5, 9, 14, 20, 27, 35, 45, 57, 70, 84, 100, 120, 145, 180)
ROWS = (0, 0.05, 0.1, 0.16, 0.2, 0.225, 0.25, 0.27, 0.3, 0.355, 0.385, 0.43, 0.49, 0.53, 0.57, 0.61, 0.65, 0.7, 0.77, 0.84, 0.9, 0.95, 0.98, 1.0)


MIDDLE = 5 / 256  # the middle of the face lies a little inside of the picture. At its very edge the other edge shines through, as a dark line from the forehead to the chin


def across(turn):
    """Where a direction lies on the picture, 0 to 1: the front gets most of it"""
    turn = min(180.0, abs(turn))
    return MIDDLE + (0.6192 - MIDDLE) * (turn / 90) ** 0.8 if turn <= 90 else 0.6192 + 0.36 * (turn - 90) / 90


def turned(u):
    """The other way round: the direction of a place on the picture"""
    return 90 * (max(0.0, u - MIDDLE) / (0.6192 - MIDDLE)) ** 1.25 if u <= 0.6192 else min(180.0, 90 + (u - 0.6192) / 0.36 * 90)


def upward(t):
    return 0.17 + 0.81 * t  # below that lies the ear


EAR = (0.02, 0.01, 0.17, 0.15)  # on the picture: left, below, wide, high


def ear(face):
    """-> (spots, laid, faces) of the right one, 0 is where it sits on the head, y to the front. A shell: its rim stands away from the head, and the hollow lies between"""
    big, long_ = 1 + 0.35 * face.ears - 0.1 * face.woman, face.point
    wide, high = 0.075 * big * (1 - 0.15 * long_), 0.135 * big
    rim, spots, laid = 14, [], []
    for ring, (share, out) in enumerate(((1.0, 0.0), (1.0, 0.05), (0.72, 0.034), (0.3, 0.012))):  # at the head, the rim, the hollow, its middle
        for n in range(rim):
            a = 2 * math.pi * n / rim
            y, z = math.sin(a) * wide * share, math.cos(a) * high * share
            narrow = 1 - 0.32 * max(0.0, -math.cos(a))  # the lobe
            tip = max(0.0, math.cos(a)) ** 3 * long_ * share
            away = out * big * (1 - 0.55 * max(0.0, math.sin(a))) * (1 - 0.7 * abs(math.cos(a)) ** 2.5)  # seen from the front it is round, too
            spots.append((away + 0.045 * tip, y * narrow - 0.1 * tip * (1 + big) * 0.6 - 0.018 * z / high, z + 0.17 * tip * big))
            laid.append((EAR[0] + EAR[2] * (0.5 - 0.5 * math.sin(a) * share), EAR[1] + EAR[3] * (0.5 + 0.5 * math.cos(a) * share)))
    faces = []
    for ring in range(3):
        for n in range(rim):
            a, b = ring * rim + n, ring * rim + (n + 1) % rim
            faces += [(a, b, b + rim), (a, b + rim, a + rim)]
    middle = len(spots)
    spots.append((0.01 * big, 0.006, 0.0))
    laid.append((EAR[0] + EAR[2] / 2, EAR[1] + EAR[3] / 2))
    faces += [(3 * rim + n, 3 * rim + (n + 1) % rim, middle) for n in range(rim)]
    return spots, laid, faces


def net(surface):
    """-> (spots, laid, faces) of both halves, seen from outside. laid: the place on the picture, 0 to 1, from below"""
    spots, laid, faces, at = [], [], [], {}
    for side in (1, -1):
        for k, t in enumerate(ROWS):
            for n, turn in enumerate(TURNS):
                if (side, k, n) in at:
                    continue
                x, y, z = surface.place(turn, t)
                at[side, k, n] = len(spots)
                if n in (0, len(TURNS) - 1):  # the middle belongs to both
                    at[-side, k, n] = len(spots)
                spots.append((side * x, y, z))
                laid.append((across(turn), upward(t)))
        for k in range(len(ROWS) - 1):
            for n in range(len(TURNS) - 1):
                a, b, c, d = at[side, k, n], at[side, k, n + 1], at[side, k + 1, n + 1], at[side, k + 1, n]
                for one in ((a, b, c), (a, c, d)):
                    if len({spots[i] for i in one}) == 3:
                        faces.append(one[::-1] if side > 0 else one)
        under = [[at[side, 0, n] for n in range(len(TURNS))]]
        for inwards, up in ((0.66, 0.012), (0.3, 0.05)):  # from below nobody looks into the head
            row = []
            for n, turn in enumerate(TURNS):
                x, y, z = spots[at[side, 0, n]]
                row.append(len(spots))
                spots.append((x * inwards, y * inwards - 0.03 * (1 - inwards), z + up))
                laid.append((across(turn), upward(0.0) - 0.012))
            under.append(row)
        for above, below in zip(under, under[1:]):
            for n in range(len(TURNS) - 1):
                for one in ((above[n], above[n + 1], below[n + 1]), (above[n], below[n + 1], below[n])):
                    faces.append(one if side > 0 else one[::-1])
        x, y, z = surface.place(95, 0.36)
        first = len(spots)
        its, where, those = ear(surface.face)
        spots += [(side * (x - 0.012 + p), y + 0.01 + q, z + r) for p, q, r in its]
        laid += where
        faces += [tuple(first + i for i in (one[::-1] if side > 0 else one)) for one in those]
    return spots, laid, faces


# ---- the picture ------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=8)
def painted(face):
    """-> (light, dye) as two lists of rows from above, SIDE x SIDE. dye: 0 is skin, 1 is hair, see modelbox.DYES"""
    surface, step = Surface(face), 1 / SIDE
    turns = [turned((n + 0.5) * step) for n in range(SIDE)]
    rows = [min(0.985, max(0.0, ((k + 0.5) * step - 0.17) / 0.81)) for k in range(SIDE)]  # from below
    spots = surface.skin(turns, rows)
    light, dye, edge = [[0.0] * SIDE for _ in rows], [[0] * SIDE for _ in rows], round(MIDDLE * SIDE)
    aside = [1 - 0.24 * even((turn - 34) / 60) for turn in turns]  # the front of a face is lit, its sides aren't: that gives it edges
    for k in range(SIDE):
        its, lit = spots[k], light[k]
        for n, ((px, py, pz), (qx, qy, qz), (ux, uy, uz), (dx, dy, dz)) in enumerate(zip([*its[1:], its[-1]], [its[0], *its], spots[min(SIDE - 1, k + 1)], spots[max(0, k - 1)])):
            ax, ay, az, bx, by, bz = px - qx, py - qy, pz - qz, ux - dx, uy - dy, uz - dz
            nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
            size = -math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0  # to the outside: the other way round the light would come from below
            nx, ny, nz = 0.0 if n <= edge else nx / size, ny / size, nz / size
            sun = max(0.2, 0.4 + 0.3 * (ny if ny > 0 else 0.0) + (0.42 if nz > 0 else 0.3) * nz + 0.06 * abs(nx)) * aside[n]
            shine = 0.1 * nx + 0.8 * ny + 0.58 * nz
            lit[n] = 34 + 150 * sun + (20 * shine ** 12 if shine > 0 else 0.0)
    first, last = next(k for k, t in enumerate(rows) if t > 0) + 1, next(k for k, t in enumerate(rows) if t >= 0.985) - 2
    for k in range(SIDE):  # where the rows meet in one point there is no direction
        if k < first or k > last:
            light[k] = [v * (0.7 if k < first else 1) for v in light[first if k < first else last]]
        light[k][:edge] = [light[k][edge]] * edge
    hollows(light, spots, surface, rows)
    graded(light, face)
    features(surface, light, dye, turns, rows, spots)
    shell(light)
    return light, dye


def shell(light):
    """The ear on the picture: a light rim, and the hollow with its folds"""
    left, low, wide, high = (int(v * SIDE) for v in EAR)
    for k in range(max(0, low - 2), low + high + 2):
        for n in range(max(0, left - 2), left + wide + 2):
            u, v = 2 * (n - left) / wide - 1, 2 * (k - low) / high - 1
            r = math.hypot(u, v)
            tone = 122 - 66 * hill(r - 0.45, 0.24) - 44 * hill(math.hypot(u + 0.25, v + 0.12), 0.24) + 30 * hill(r - 0.88, 0.1) + 24 * hill(math.hypot(u - 0.02, v - 0.2) - 0.42, 0.07) * (v > 0)
            light[k][n] = max(20.0, min(215.0, tone + 14 * v))


TONES = (2, 10, 25, 50, 75, 90, 98)  # of 100 dots of skin so many are darker than
MAN, WOMAN = (56, 80, 98, 131, 156, 177, 196), (70, 94, 114, 128, 146, 167, 184)  # this, on the heads of the game. There 2 and 10 are darker, for brows, lashes and nostrils: those are painted later here


def graded(light, face):
    """Light and shadow as strong as on the heads of the game: a skin that is dark and even makes one face look like the other"""
    from PIL import Image, ImageFilter
    page = Image.new("F", (SIDE, SIDE))
    page.putdata([v for row in light for v in row])
    byte = page.convert("L")
    wide = [byte.filter(ImageFilter.GaussianBlur(r)).tobytes() for r in (5, 14)]
    for k, row in enumerate(light):
        for n, v in enumerate(row):
            at = k * SIDE + n
            row[n] = v + 0.25 * (v - wide[0][at]) + 0.15 * (v - wide[1][at])
    seen = sorted(v for k in range(int(0.18 * SIDE), int(0.93 * SIDE)) for v in light[k][:int(0.63 * SIDE)])
    stops = [(seen[int(len(seen) * share / 100)], a + (b - a) * max(face.woman, face.child)) for share, a, b in zip(TONES, MAN, WOMAN)]
    stops = [(stops[0][0] - 60, 4.0), *stops, (stops[-1][0] + 60, 226.0)]
    for row in light:
        for n, v in enumerate(row):
            for (a, p), (b, q) in zip(stops, stops[1:]):
                if v <= b or b == stops[-1][0]:
                    row[n] = max(2.0, min(248.0, p + (q - p) * (v - a) / max(1e-6, b - a)))
                    break
    page.putdata([v for row in light for v in row])
    dots = page.convert("L").filter(ImageFilter.GaussianBlur(1.6)).tobytes()
    for k, row in enumerate(light):  # skin has no edges: with them a face looks cut from stone
        row[:] = [0.25 * v + 0.75 * dots[k * SIDE + n] for n, v in enumerate(row)]


def hollows(light, spots, surface, rows):
    """What lies deeper than what is around it gets less light"""
    far, front = [[math.hypot(x, y) for x, y, _ in row] for row in spots], [even((85 - n) / 30) for n in range(SIDE)]
    for wide, much in ((3, 620), (8, 520), (18, 170)):
        for k in range(SIDE):
            lip = 0.75 * hill(rows[k] - (surface.mouth + surface.nose_low) / 2 + 0.005, 0.055)  # or everybody would have a moustache
            its, crown, lit = far[k], min(1.0, (SIDE - k) / 60), light[k]  # towards the crown all lines meet, and that is no hollow
            around = zip(far[max(0, k - wide)], far[min(SIDE - 1, k + wide)], its[wide:0:-1] + its, its[wide:] + its[-1:] * wide, its, front)
            for n, (below, above, left, right, own, much_lip) in enumerate(around):
                deep = much * ((below + above + left + right) / 4 - own)
                lit[n] -= (-18.0 if deep < -18.0 else 30.0 if deep > 30.0 else deep) * (1 - lip * much_lip) * crown


def soft(x, edge):
    """0 outside, 1 inside, and in between a short way: a picture of 256 dots has no sharp lines"""
    return even(x / edge + 0.5)


def cloud(seed, cell):
    """Soft patches of light and dark, -2 to 2, each about so many dots wide: skin is nowhere even"""
    from PIL import Image
    chance, wide = random.Random(seed), SIDE // cell + 2
    page = Image.new("F", (wide, wide))
    page.putdata([chance.gauss(0, 1) for _ in range(wide * wide)])
    dots = [*page.resize((SIDE, SIDE), Image.Resampling.BICUBIC).getdata()]
    return [dots[k * SIDE:(k + 1) * SIDE] for k in range(SIDE)]


def features(surface, light, dye, turns, rows, spots):
    """Eyes, brows, lips, stubble and what is rough. As in the game an eye is narrow and lies in the shadow of its lid: a round white one with a dark rim stares like a doll's"""
    f, chance, half = surface.face, random.Random(3), surface.eye_wide
    young = max(f.woman, f.child)  # as fine as a woman's
    patches, clouds = cloud(5, 3), cloud(7, 10)
    front = [(n, turn, surface.raw_height(turn, 0.0)) for n, turn in enumerate(turns) if turn <= 80]
    for k, t in enumerate(rows):
        for n, turn, rise in front:
            z, tone = rise + t * (1 - rise), light[k][n]
            x = spots[k][n][0]
            dx, dz = x - surface.eye_at, z - surface.eye - 0.35 * f.slant * (x - surface.eye_at)
            e = dx / half
            # below the nose and the lower lip a soft shadow: the light from above alone paints a black bar there, like a moustache
            if tone < 100 and surface.mouth - 0.25 < z < surface.nose_low + 0.2:
                tone += (100 - tone) * min(1.0, 0.8 * hill(x, 0.07) * hill(z - surface.nose_low + 0.022, 0.024) + 0.6 * hill(x, 0.09) * hill(z - surface.mouth + 0.05, 0.024))
            by_the_eye = -0.25 < dz < 0.25  # further away none of this is to be seen, and most dots are
            if by_the_eye:  # the socket: dark beside the nose and below the brow
                tone *= 1 - (0.22 + 0.14 * f.deep) * hill(dx + 0.052, 0.03) * hill(dz - 0.012, 0.03) - (0.16 + 0.12 * f.deep) * hill(dx, 0.075) * hill(dz - 0.03, 0.018)
            if by_the_eye and abs(e) < 1.4:
                over = half * (0.36 + 0.09 * f.eyes + (0.12 - 0.05 * f.woman) * f.open + 0.08 * young + 0.07 * f.child) * max(0.0, 1 - (0.9 * e + 0.1) ** 2) ** 0.65 * (1 - 0.15 * f.age)
                under = -half * (0.22 + 0.05 * f.open + 0.06 * f.child) * max(0.0, 1 - (0.92 * e - 0.08) ** 2) ** 0.8
                inside = soft(over - dz, 0.008) * soft(dz - under, 0.009) * soft(1.0 - abs(e), 0.16)
                iris = math.hypot(dx + 0.001, dz - 0.0045) / (half * (0.4 + 0.05 * f.child))
                ball = (166 + 14 * f.woman - 62 * e * e) * (1 - 0.5 * hill(over - dz, 0.012))  # in the shadow of the lid
                ball += (36 - ball) * soft(1 - iris, 0.4)  # nearly black, as in the game: a light one with a rim stares
                ball += (13 - ball) * soft(0.5 - iris, 0.3)
                ball += (190 - ball) * 0.85 * soft(0.005 - math.hypot(dx + 0.007, dz - 0.0105), 0.005)
                tone += (ball - tone) * inside
                tone += (26 - tone) * min(1.0, (0.92 - 0.27 * f.child) * hill(dz - over - 0.0005, 0.0062 + 0.0028 * f.dark + 0.0022 * f.woman) * soft(1.12 - abs(e), 0.3))  # the upper lashes
                tone *= 1 - (0.16 + 0.3 * f.dark + 0.1 * f.woman) * hill(dz - under + 0.001, 0.0055) * soft(1.0 - abs(e), 0.4)
                tone *= 1 - (0.2 + 0.16 * f.age) * hill(dz - over - 0.0165, 0.006) * soft(1.15 - abs(e), 0.4)  # the fold of the lid
                tone *= 1 - 0.42 * f.dark * hill(dz - over - 0.008, 0.012) * soft(1.15 - abs(e), 0.3)
            ends = 1.62 - 0.24 * f.woman + 0.1 * f.brows - 0.45 * f.child  # one that goes on to the temple is a line drawn on
            first = -1.4 + 0.35 * f.child
            if by_the_eye and f.brows > -1 and first < e < ends and turn < 56:
                run = (e - first) / (ends - first)
                thick = (0.0165 - 0.0078 * young) * (1 + 0.5 * f.brows) * (1.05 - 0.68 * run ** 1.5) * min(1.0, 0.45 + run * 4) * (0.02 + even((56 - turn) / 14))
                line = surface.brow(run)
                near = abs(dz - line) / thick
                if near < 1.6:  # soft, or they look glued on
                    hairs = 0.88 + 0.12 * math.sin(x * 330 - dz * (200 + 500 * run)) + 0.1 * chance.gauss(0, 1)
                    tone *= 1 - soft(1.0 - near, 1.1) * min(0.86, (0.8 - 0.1 * f.woman - 0.28 * f.child) * hairs)
            # nostrils: small, and nothing below them
            if abs(z - surface.nose_low + 0.004) < 0.011:
                hole = math.hypot((x - 0.024 * (1 + 0.42 * f.nostrils)) / 0.0145, (z - surface.nose_low + 0.004) / 0.0075)
                tone += (24 - tone) * (0.85 - 0.3 * f.child) * soft(1 - hole, 0.8)
            # lips
            wide = 1 - (x / surface.wide_mouth) ** 2
            if wide > 0 and abs(z - surface.mouth) < 0.25:
                full = surface.lips ** 0.5
                over = (0.022 + 0.006 * hill(x - 0.022, 0.014) - 0.004 * hill(x, 0.008)) * full * wide ** 0.8
                under = 0.03 * full * wide ** 0.7
                dm = z - surface.mouth - surface.lip(x)
                tone *= 1 - (0.22 + 0.16 * f.woman * (1 - f.child) + 0.26 * f.dark) * soft(over - dm, 0.01) * soft(dm, 0.008)
                tone *= 1 - (0.1 + 0.18 * f.woman * (1 - f.child) + 0.28 * f.dark) * soft(-dm, 0.008) * soft(dm + under, 0.012)
                tone += 11 * hill(dm + 0.55 * under, 0.007) * hill(x, 0.045)
                tone += (30 - tone) * (0.6 + 0.2 * hill(x - surface.wide_mouth * 0.9, 0.014)) * hill(dm, 0.0042) * soft(wide, 0.3)
            if f.stubble > 0:
                grows = soft(surface.beard(x, z, turn), 0.11) * even((80 - turn) / 22)
                if grows > 0:
                    tone *= 1 - f.stubble * grows * max(0.05, 0.27 + 0.16 * patches[k][n] + 0.09 * chance.gauss(0, 1))
            light[k][n] = tone
    rough = [[chance.gauss(0, 1) for _ in range(SIDE)] for _ in rows]
    for k in range(SIDE):
        for n in range(SIDE):
            near = sum(rough[(k + i) % SIDE][(n + j) % SIDE] for i in (0, 1) for j in (0, 1))
            light[k][n] += ((1.0 + 1.0 * f.age + 1.5 * f.rough) * near + 2.6 * patches[k][n] + 3.4 * clouds[k][n]) * (1 - 0.6 * young)
    for _ in range(int(260 * f.freckles)):  # over the nose and the cheeks
        n, k = int(abs(chance.gauss(0.09, 0.09)) * SIDE), int((0.17 + 0.81 * chance.gauss(surface.eye - 0.12, 0.055)) * SIDE)
        if 0 < n < SIDE - 1 and 0 < k < SIDE - 1:
            light[k][n] *= 0.8
            light[k][n + 1] *= 0.9
    for _ in range(int(150 * f.rough)):  # patches the sun and the frost left
        n, k, r, by = chance.randrange(SIDE), chance.randrange(60, SIDE), chance.randrange(3, 9), chance.uniform(-0.07, 0.07)
        for i in range(max(0, k - r), min(SIDE, k + r)):
            for j in range(max(0, n - r), min(SIDE, n + r)):
                light[i][j] *= 1 + by * max(0.0, 1 - math.hypot(i - k, j - n) / r)


LIKE = {"pmh": 22, "pfh": 24, "pmd": 1, "pfd": 1, "pme": 18, "pfe": 6, "pmo": 13, "pfo": 10, "pmg": 12, "pfg": 9, "pma": 2, "pfa": 1}  # the heads of the game whose place and size ours take


UNDER_HAIR, SHORT, WIDER = 0.935, 0.89, 1.03  # so high is a skull if the head with its hair is 1, and so high its face: the eyes of the game lie in the middle


def settled(z, eye):
    """How high a place of a Surface lies on a head that is 1 high with its hair: ours grows on top of the skull. eye: how high the eyes are on the Surface"""
    return SHORT * z + (UNDER_HAIR - SHORT) * max(0.0, (z - eye) / (1 - eye)) ** 1.4


# ---- the files ---------------------------------------------------------------------------------------------------------
def files(face, name, like, paint=None):
    """{file: bytes} of a head that sits on the neck of the head like (a hairforms.Skull of a head of the game for that body), as large as that, so that hair, helmets and armor fit. paint: (light, dye) of skins.py instead of ours"""
    import glb
    import hairforms
    import modelbox
    spots, laid, faces = net(Surface(face))
    high = like.top - like.chin
    above = [p for one in like.faces for p in one if p[2] > like.eyes]
    front, back = max(p[1] for p in above), min(p[1] for p in above)
    ours = max(y for _, y, z in spots if z > 0.6) - min(y for _, y, z in spots if z > 0.6)
    deep, middle = min(1.08, max(0.86, (front - back) / high / ours)) * high, (front + back) / 2 + 0.016 * high
    eye = Surface(face).eye
    placed = [(x * high * WIDER, middle + y * deep, like.chin + settled(z, eye) * high) for x, y, z in spots]
    part = glb.Part(glb.Material(name, (1, 1, 1, 1), None, False), placed, hairforms.normals(placed, faces), laid, faces)
    return {f"{name}.mdl": modelbox.model(name, [modelbox.mesh(part, f"{name}g", name, name)]), f"{name}.plt": sheet(*(paint or painted(face)))}


def sheet(light, dye):
    """The paint of a face as a picture that takes the colors of skin and hair"""
    import modelbox
    from PIL import Image
    pages = [Image.new("L", (SIDE, SIDE)) for _ in range(2)]
    pages[0].putdata([round(v) for row in reversed(light) for v in row])
    pages[1].putdata([modelbox.DYES.index("hair" if v else "skin") for row in reversed(dye) for v in row])
    return modelbox.plt(*pages)


TRAITS = ("wide", "long", "forehead", "slope", "brow", "deep", "eyes", "apart", "slant", "bones", "hollow", "nose", "bridge", "nostrils", "lips", "mouth", "jaw", "chin", "square", "ears", "brows", "frown", "open", "smile", "lower")


def varied(face, seed, much=1.0, asked=()):
    """The same kind of person as somebody of their own. One remembers a face by a few things that stand out, so seven of them are strong, and the rest differs a little. asked: {measure: how much}, which stay as they are"""
    chance = random.Random(f"face {seed}")
    asked = dict(asked)
    gentle = {"jaw", "brow", "square", "nose", "nostrils", "chin", "slope", "frown", "deep"}
    strong = set(chance.sample(TRAITS, 7))  # drawn for all, also for what is asked for: else other lips would bring another jaw along
    by = {name: round((chance.choice((-1, 1)) * chance.uniform(0.65, 1.0) if name in strong else chance.uniform(-0.25, 0.25)) * much * (1 - 0.6 * face.woman if name in gentle else 1), 2) for name in TRAITS}
    return face._replace(**{name: round(max(-1.2, min(1.2, getattr(face, name) + much)), 2) for name, much in by.items()} | asked)
