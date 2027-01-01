"""What is worth stealing, in the way of recipes.py: a sword that stands on its point, a dagger, a skull, a mask, a dragon's egg, a scepter, an amulet and a shield, each fit for a pedestal. And who watches over it:
a suit of armor and a dragon of stone. "A sword on a pedestal" was no shape at all, and "two suits of armor" were two statues of a god"""
import math

from recipes import shape
from statues import MORE, between, in_plate, limb, pedestal, said, sleeve

END = r"(?= *$| (?:on|in|at|by|under|beside|near|before|behind|upon|that|which|with)\b)"  # "a skull cap" and "the mask maker" are something else
SMALL = {"top": None, "solid": False}


def cushion(b, w, d, h, look):
    """-> how high its middle lies"""
    with b.bent(lambda x, y, z: (x, y, z * (1 - 0.5 * max(abs(2 * x / w), abs(2 * y / d)) ** 3) + 0.25 * h * max(abs(2 * x / w), abs(2 * y / d)) ** 3)):
        for n in range(3):
            b.block(w * (0.93 + 0.07 * (n == 1)), d * (0.93 + 0.07 * (n == 1)), h / 3, look, (0, 0, n * h / 3), edge=0.16 * h)
    for x in (-1, 1):
        for y in (-1, 1):
            b.ball(0.16 * h, b.look("gold"), (0.49 * x * w, 0.49 * y * d, 0.42 * h), sides=7)
    return 0.92 * h


def blade(b, long, high, wide, steel):
    """An edge on both sides and a ridge between them, its point below"""
    for turn in (0, 180):
        with b.put((0, 0, 0), (0, 0, turn)):
            for t in (-1, 1):
                way, half, thick = (0.35 * t, -1, 0), 0.5 * wide, 0.16 * wide
                field = b.field(half, long, steel)
                b.quad(field, [((0, -thick, 0.1 * long), way, (0, 0.1 * long)), ((0.8 * t * half, 0, 0.1 * long), way, (half, 0.1 * long)), ((t * half, 0, high), way, (half, long)), ((0, -thick, high), way, (0, long))][::t])
                b.face(field, [((0, -thick, 0.1 * long), way, (0, 0.1 * long)), ((0, 0, 0), way, (0, 0)), ((0.8 * t * half, 0, 0.1 * long), way, (half, 0.1 * long))][::t])


def standing_blade(b, w, h, broad, much):
    """Its point stands in a stone, its hilt above. much: how much of it is hilt"""
    low, gold, grip = (1 - much) * h, b.trim, b.look("dark red leather")
    with b.put((0, 0, 0)):
        blade(b, low, low, broad, b.main)
        b.block(0.62 * w, 0.045 * h, 0.03 * h, gold, (0, 0, low - 0.004 * h), edge=0.006 * h)
        for s in (-1, 1):
            b.ball(0.027 * h, gold, (s * 0.36 * w, 0, low + 0.018 * h), sides=9)
            b.rod([(s * 0.2 * w, 0, low + 0.012 * h), (s * 0.37 * w, 0, low + 0.018 * h)], 0.03 * h, gold, sides=8)
        top = h - 0.034 * h
        b.turned([(0.014 * h, low + 0.02 * h), (0.019 * h, low + 0.35 * (top - low)), (0.013 * h, top - 0.02 * h)], grip, sides=10)
        for n in range(6):
            b.ring(0.0165 * h, 0.006 * h, gold, (0, 0, low + 0.045 * h + n * 0.13 * (top - low)), many=10, sides=4)
        b.ball(0.033 * h, gold, (0, 0, top), sides=12)
        b.ball(0.017 * h, b.look("red glass"), (0, -0.024 * h, top), sides=8)
        b.ball(0.02 * h, b.look("red glass"), (0, -0.02 * h, low + 0.012 * h), sides=8)


@shape("sword", rf"(?:(?:magic|old|ancient|holy|cursed|royal|legendary|golden|silver|rusty|knight's|king's|hero's|long|broad|great|bastard) ?)*(?:swords?|blades?){END}", (0.3, 0.1, 1.15), "steel", "gold", "", "valuables", **SMALL)
def sword(b, w, d, h):
    standing_blade(b, w, h, 0.17 * w, 0.24)


@shape("dagger", rf"(?:(?:magic|old|ancient|cursed|golden|silver|sacrificial|ritual|curved|jewel(?:l)?ed) )*(?:daggers?|kni(?:fe|ves)){END}", (0.17, 0.07, 0.45), "steel", "gold", "", "valuables", **SMALL)
def dagger(b, w, d, h):
    standing_blade(b, w, h, 0.2 * w, 0.36)


@shape("skull", rf"(?:(?:human|old|ancient|cursed|golden|crystal|silver|yellowed|glowing) )*skulls?{END}", (0.2, 0.26, 0.24), "bone", "jet", "", "valuables", **SMALL)
def skull(b, w, d, h):
    bone, dark = b.main, b.look("jet")
    near = lambda v, middle, wide: math.exp(-((v - middle) / wide) ** 2)
    rows = [(0.3, 0, -0.06, 0.3, 0.3), (0.38, 0, -0.03, 0.36, 0.4), (0.5, 0, 0.02, 0.42, 0.46), (0.64, 0, 0.04, 0.48, 0.5), (0.8, 0, 0.05, 0.45, 0.47), (0.92, 0, 0.05, 0.31, 0.33), (1.0, 0, 0.05, 0.03, 0.03)]

    def dents(a, z):
        u, v = math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2)), z / h
        eyes = sum(near(u, s * 0.42, 0.2) for s in (-1, 1)) * near(v, 0.55, 0.085)
        return -0.3 * eyes - 0.2 * near(u, 0, 0.11) * near(v, 0.415, 0.05) + 0.09 * near(u, 0, 0.9) * near(v, 0.655, 0.04) + 0.07 * sum(near(u, s * 0.72, 0.2) for s in (-1, 1)) * near(v, 0.43, 0.05) - 0.09 * sum(near(u, s * 1.35, 0.3) for s in (-1, 1)) * near(v, 0.55, 0.14)
    sleeve(b, [(z * h, x * w, y * d, rx * w, ry * d) for z, x, y, rx, ry in rows], bone, sides=32, many=18, folds=dents)
    for s in (-1, 1):  # no light falls into them
        b.ball(0.108 * w, dark, (s * 0.18 * w, -0.335 * d, 0.545 * h), sides=14, tall=1.0)
        limb(b, [((s * 0.35 * w, 0.0, 0.42 * h), 0.06 * w), ((s * 0.34 * w, -0.06 * d, 0.2 * h), 0.075 * w), ((s * 0.22 * w, -0.3 * d, 0.1 * h), 0.085 * w), ((0, -0.375 * d, 0.1 * h), 0.095 * w)], bone, sides=10)  # the jaw
        limb(b, [((s * 0.3 * w, -0.27 * d, 0.43 * h), 0.035 * w), ((s * 0.42 * w, -0.1 * d, 0.45 * h), 0.028 * w), ((s * 0.43 * w, 0.06 * d, 0.47 * h), 0.03 * w)], bone, sides=7)  # its cheek
    b.cone((0, -0.42 * d, 0.37 * h), (0, -0.345 * d, 0.47 * h), 0.055 * w, dark, sides=5)
    for row, z, much in ((0, 0.255, 1.0), (1, 0.168, 0.97)):  # teeth, above and below
        for n in range(8):
            a = math.radians(-58 + 116 * (n + 0.5) / 8)
            b.block(0.062 * w, 0.05 * w, 0.085 * h, bone, (0.25 * much * w * math.sin(a), (-0.14 - 0.275 * much * math.cos(a)) * d, z * h), (0, 0, math.degrees(a)), edge=0.014 * w)
    b.block(0.36 * w, 0.24 * d, 0.12 * h, dark, (0, -0.21 * d, 0.17 * h), edge=0)


@shape("mask", rf"(?:(?:golden|silver|death|ancient|old|cursed|tribal|burial|bronze|jade|wooden) )*masks?{END}", (0.24, 0.16, 0.4), "gold", "dark wood", "", "valuables", **SMALL)
def mask(b, w, d, h):
    """On a small stand, its eyes empty"""
    dark = b.look("jet")
    b.block(0.66 * w, 0.8 * d, 0.05 * h, b.trim, (0, 0.06 * d, 0), edge=0.01)
    b.rod([(0, 0.2 * d, 0.04 * h), (0, 0.2 * d, 0.68 * h), (0, 0.1 * d, 0.76 * h), (0, -0.24 * d, 0.78 * h)], 0.06 * w, b.trim, sides=8)  # it holds the mask behind the forehead, where nobody sees it through the eyes
    near = lambda v, middle, wide: math.exp(-((v - middle) / wide) ** 2)
    high, low = 0.84 * h, 0.15 * h

    def face(x, y, z):
        u, v = 2 * x / w, (z - low) / high
        out = 0.62 * d * math.sqrt(max(0.0, 1 - 0.86 * u * u - 0.5 * (2 * v - 1.02) ** 2))
        out += 0.3 * d * near(u, 0, 0.12) * max(0.0, min(1.0, (0.64 - v) / 0.24)) * (1 if v > 0.38 else near(v, 0.38, 0.035))
        out += 0.1 * d * (near(v, 0.65, 0.03) * near(abs(u), 0.38, 0.28) + near(u, 0, 0.3) * (near(v, 0.245, 0.02) + near(v, 0.3, 0.018)))
        return x, y + 0.3 * d - out, z
    wide = [(0.0, 0.16), (0.07, 0.33), (0.18, 0.5), (0.32, 0.63), (0.48, 0.73), (0.64, 0.78), (0.8, 0.74), (0.92, 0.58), (1.0, 0.3)]
    with b.bent(face):
        field, back, many = b.field(w, high, b.main), b.field(w, high, b.trim), 14
        rows = [(v, between(wide, v)[0]) for v in (n / 20 for n in range(21))]
        spot = lambda n, k: (rows[n][1] * (2 * k / many - 1) * w / 2 * 1.25, 0.0, low + rows[n][0] * high)
        for n in range(20):
            for k in range(many):
                four = [spot(n, k), spot(n, k + 1), spot(n + 1, k + 1), spot(n + 1, k)]
                b.quad(field, [(p, (0.9 * p[0] / w, -1, 0.5 * (p[2] - low - 0.5 * high) / high), (p[0] + w / 2, p[2] - low)) for p in four])
                b.quad(back, [((p[0], 0.05 * d, p[2]), (0, 1, 0), (p[0] + w / 2, p[2] - low)) for p in four[::-1]])
    for s in (-1, 1):
        x, y, z = face(s * 0.19 * w, 0, low + 0.57 * high)
        with b.put((x, y - 0.002, z), (0, 0, s * 20)):
            with b.put((0, 0, 0), (90, 0, 0)):
                b.turned([(0.1 * w, -0.01 * d), (0.1 * w, 0.03 * d)], dark, sides=14, squash=0.5, high=dark)
    x, y, z = face(0, 0, low + 0.272 * high)
    with b.put((x, y - 0.05 * d, z), (90, 0, 0)):
        b.turned([(0.13 * w, -0.03 * d), (0.13 * w, 0.03 * d)], dark, sides=14, squash=0.2, high=dark)
    for n in range(7):  # rays above its brow
        a = math.radians(-54 + 18 * n)
        x, y, z = face(0.33 * w * math.sin(a), 0, low + (0.72 + 0.2 * math.cos(a)) * high)
        b.ball(0.03 * w, b.look("red glass") if n == 3 else b.main, (x, y, z), sides=7)


@shape("dragon egg", rf"(?:(?:golden|red|green|blue|black|white|huge|giant|large|petrified|glowing) )*(?:dragon'?s? ?|wyvern'?s? ?|griffi?n'?s? ?|phoenix ?|monster'?s? ?)eggs?{END}", (0.5, 0.5, 0.52), "dark red glass", "straw", "", "valuables", **SMALL)
def dragon_egg(b, w, d, h):
    """Covered with scales, in a nest"""
    nest = b.trim
    for n, (far, z) in enumerate(((0.37, 0.06), (0.4, 0.13), (0.37, 0.2), (0.3, 0.06))):
        b.ring(far * w, 0.15 * w, nest, (0, 0, z * h), (3 * (-1) ** n, 2 * (n % 3 - 1), 20 * n), many=18, sides=7)
    for n in range(22):
        a = n * 2.4
        b.rod([(0.34 * w * math.cos(a), 0.34 * w * math.sin(a), (0.12 + 0.03 * (n % 4)) * h), (0.47 * w * math.cos(a + 0.55), 0.47 * w * math.sin(a + 0.55), (0.2 + 0.04 * (n % 3)) * h)], 0.022 * w, nest, sides=4)
    half = lambda t: 0.33 * w * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)) * (1.1 - 0.3 * t)
    b.turned([(half(n / 14) if 0 < n < 14 else 0.0, (0.1 + 0.9 * n / 14) * h) for n in range(15)], b.main, sides=22)
    for row in range(2, 14):
        t = row / 14.5
        r, z = half(t), (0.1 + 0.9 * t) * h
        many = max(5, round(2 * math.pi * r / (0.105 * w)))
        for n in range(many):
            a = 2 * math.pi * (n + 0.5 * (row % 2)) / many
            tilt = math.degrees(math.atan2(half(t + 0.02) - half(t - 0.02), 0.036 * h))
            with b.put((r * math.cos(a), r * math.sin(a), z), (0, 0, math.degrees(a) + 90)):
                with b.put((0, 0, 0), (tilt - 7, 0, 0)):
                    b.plate([(-0.056 * w, 0.015 * w), (-0.035 * w, -0.03 * w), (0, -0.055 * w), (0.035 * w, -0.03 * w), (0.056 * w, 0.015 * w), (0.04 * w, 0.06 * w), (-0.04 * w, 0.06 * w)], 0.012 * w, b.main, rim=b.main, back=False)


@shape("scepter", rf"(?:(?:golden|silver|royal|king's|queen's|ancient|jewel(?:l)?ed) )*(?:scepters?|sceptres?){END}", (0.66, 0.34, 0.24), "gold", "red velvet", "", "valuables", **SMALL)
def scepter(b, w, d, h):
    z = cushion(b, 0.9 * w, d, 0.55 * h, b.trim) + 0.02 * h
    with b.put((-0.47 * w, 0, z + 0.06 * h), (0, 90, 0)):
        rows = [(0, 0), (0.03, 0.012), (0.034, 0.03), (0.016, 0.06), (0.018, 0.2), (0.014, 0.42), (0.018, 0.62), (0.026, 0.64), (0.018, 0.67), (0.036, 0.72), (0.045, 0.75), (0.02, 0.77)]
        b.turned([(r * w, t * w) for r, t in rows], b.main, sides=14)
        b.ball(0.06 * w, b.look("red glass"), (0, 0, 0.825 * w), sides=14)
        for n in range(4):
            a = math.pi * n / 2
            c, s = math.cos(a), math.sin(a)
            b.rod([(0.03 * w * c, 0.03 * w * s, 0.76 * w), (0.07 * w * c, 0.07 * w * s, 0.81 * w), (0.055 * w * c, 0.055 * w * s, 0.87 * w), (0, 0, 0.9 * w)], 0.014 * w, b.main, sides=5)
        b.ball(0.02 * w, b.main, (0, 0, 0.915 * w), sides=8)


@shape("amulet", rf"(?:(?:golden|silver|magic|ancient|old|cursed|holy|jewel(?:l)?ed|precious) )*(?:amulets?|necklaces?|medallions?|talismans?|pendants?){END}", (0.34, 0.34, 0.16), "gold", "dark blue velvet", "", "valuables", **SMALL)
def amulet(b, w, d, h):
    z = cushion(b, w, d, 0.62 * h, b.trim)
    path = [(0.27 * w * math.sin(a) * (1 - 0.25 * math.cos(a)), 0.03 * d + 0.25 * d * math.cos(a)) for a in (2 * math.pi * n / 30 for n in range(30))]
    for n, (x, y) in enumerate(path):
        b.ball((0.017 if n % 2 else 0.011) * w, b.main, (x, y, z + 0.02 * h), sides=7)
    with b.put((0, -0.25 * d, z + 0.02 * h), (-4, 0, 0)):
        b.turned([(0.1 * w, 0), (0.115 * w, 0.06 * h), (0.095 * w, 0.14 * h), (0.07 * w, 0.14 * h)], b.main, sides=18, low=b.main, high=b.main)
        b.ball(0.066 * w, b.look("green glass"), (0, 0, 0.13 * h), sides=14, tall=0.6)
        for n in range(8):
            a = math.pi * n / 4
            b.ball(0.016 * w, b.main, (0.09 * w * math.cos(a), 0.09 * w * math.sin(a), 0.15 * h), sides=6)


@shape("shield", rf"(?:(?:magic|old|ancient|holy|royal|golden|silver|knight's|king's|hero's|heraldic) )*shields?{END}", (0.62, 0.34, 0.86), "dark blue leather", "steel", "", "valuables", **SMALL)
def shield(b, w, d, h):
    """Leaning on a low stand, a cross on it"""
    wood = b.look("dark wood")
    for s in (-1, 1):
        b.beam((s * 0.2 * w, -0.42 * d, 0.02 * h), (s * 0.2 * w, 0.46 * d, 0.02 * h), 0.045, 0.045, wood)
        b.beam((s * 0.2 * w, 0.4 * d, 0.02 * h), (s * 0.13 * w, 0.16 * d, 0.62 * h), 0.04, 0.04, wood)
        b.block(0.05, 0.03, 0.08 * h, wood, (s * 0.2 * w, -0.4 * d, 0.03 * h), edge=0.004)
    b.beam((-0.16 * w, 0.2 * d, 0.5 * h), (0.16 * w, 0.2 * d, 0.5 * h), 0.035, 0.035, wood)
    edge = [(0, 0.0), (0.2, 0.13), (0.36, 0.31), (0.46, 0.52), (0.49, 0.75), (0.48, 1.0), (0.24, 0.97), (0, 1.0), (-0.24, 0.97), (-0.48, 1.0), (-0.49, 0.75), (-0.46, 0.52), (-0.36, 0.31), (-0.2, 0.13)]
    grown = lambda much: [(x * w * much, (0.5 + (z - 0.5) * much) * 0.9 * h) for x, z in edge]
    with b.put((0, -0.3 * d, 0.05 * h), (-17, 0, 0)):
        b.plate(grown(1.0), 0.05 * d, b.trim, rim=b.trim)
        b.plate(grown(0.93), 0.11 * d, b.main, rim=b.trim)
        for x0, x1, z0, z1 in ((-0.055, 0.055, 0.09, 0.93), (-0.43, -0.055, 0.58, 0.69), (0.055, 0.43, 0.58, 0.69)):
            b.plate([(x0 * w, z0 * 0.9 * h), (x1 * w, z0 * 0.9 * h), (x1 * w, z1 * 0.9 * h), (x0 * w, z1 * 0.9 * h)], 0.16 * d, b.trim, rim=b.trim)
        b.turned([(0.0, -0.16 * d), (0.08 * w, -0.13 * d), (0.11 * w, -0.05 * d)][::-1], b.trim, (0, -0.03 * d, 0.57 * h), (90, 0, 0), sides=16)


@shape("suit of armor", r"(?:(?:old|empty|rusty|black|silver|golden|haunted|dented|polished|ancient|knight's|full) )*(?:suits? of (?:(?!of\b|and\b)[a-z]+ ){0,2}armou?r|armou?r suits?|armou?r stands?|plate armou?rs?)", (0.85, 0.72, 2.0), "steel", "brass", "", "structures", top=None)
def suit_of_armor(b, w, d, h):
    """The knight of statues.py in real steel, on a low block of wood, with nobody in it"""
    low = 0.045 * h
    b.block(w, d, low, b.look("dark wood"), edge=0.01)
    in_plate(b, h - low, (0, 0.06 * d, low), cape=False)


@shape("dragon statue", said("dragon") + r"|(?:(?<=stone )|(?<=marble )|(?<=bronze )|(?<=granite ))(?:dragons?|wyverns?|drakes?)", (2.0, 1.75, 2.9), "dark stone", "", "", **MORE)
def dragon(b, w, d, h):
    """It crouches on its pedestal, its wings half open, and looks down at whoever comes"""
    z = pedestal(b, 0.54 * w, 0.72 * d, 0.2 * h)
    H = h - z
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    with b.put((0, 0.02 * d, z)):
        limb(b, r([((0, 0.25, 0.14), 0.1), ((0, 0.17, 0.2), 0.13), ((0, 0.04, 0.27), 0.14), ((0, -0.08, 0.36), 0.125), ((0, -0.12, 0.47), 0.08), ((0, -0.085, 0.59), 0.06), ((0, -0.06, 0.7), 0.052), ((0, -0.1, 0.79), 0.05)]), sides=18, steps=3)  # body and neck
        tail = [((0, 0.24, 0.12), 0.085), ((0.1, 0.3, 0.07), 0.062), ((0.23, 0.24, 0.045), 0.047), ((0.27, 0.08, 0.038), 0.036), ((0.255, -0.08, 0.032), 0.027), ((0.2, -0.2, 0.026), 0.018), ((0.13, -0.265, 0.024), 0.01)]
        limb(b, r(tail), sides=10, steps=3)
        with b.put(m(0.1, -0.285, 0.018), (0, 0, 118)):  # the tip of it
            b.plate([(-0.03 * H, 0), (0, -0.018 * H), (0.055 * H, 0), (0, 0.018 * H)], 0.014 * H, b.main, turn=(-90, 0, 0), rim=b.main)
        for s in (-1, 1):
            b.ball(0.105 * H, b.main, m(s * 0.12, 0.16, 0.13), sides=14, tall=1.15)  # its haunches
            limb(b, r([((s * 0.15, 0.1, 0.13), 0.06), ((s * 0.165, 0.17, 0.055), 0.035), ((s * 0.165, 0.03, 0.03), 0.032)]), sides=10)
            limb(b, r([((s * 0.09, -0.07, 0.34), 0.062), ((s * 0.135, -0.05, 0.2), 0.042), ((s * 0.115, -0.15, 0.07), 0.03), ((s * 0.115, -0.18, 0.028), 0.032)]), sides=10)
            for x, y in ((0.165, 0.0), (0.115, -0.2)):  # claws
                for n in range(3):
                    a = s * 0.0 + (n - 1) * 0.45
                    limb(b, r([((s * x + 0.018 * (n - 1), y, 0.026), 0.017), ((s * x + 0.05 * math.sin(a), y - 0.05 * math.cos(a), 0.024), 0.013)]), sides=6, steps=1)
                    b.cone(m(s * x + 0.052 * math.sin(a), y - 0.052 * math.cos(a), 0.024), m(s * x + 0.085 * math.sin(a), y - 0.085 * math.cos(a), 0.004), 0.011 * H, b.trim, sides=5)
            # a wing: an arm, a hand and four long fingers with skin between them
            shoulder, elbow, wrist = (s * 0.08, 0.02, 0.41), (s * 0.2, 0.13, 0.6), (s * 0.235, 0.0, 0.84)
            limb(b, r([(shoulder, 0.042), (elbow, 0.028), (wrist, 0.022)]), sides=9)
            b.cone(m(*wrist), m(wrist[0] + s * 0.005, wrist[1] - 0.04, wrist[2] + 0.07), 0.018 * H, b.trim, sides=6)
            tips = [(s * 0.37, 0.12, 0.96), (s * 0.425, 0.24, 0.72), (s * 0.37, 0.33, 0.5), (s * 0.24, 0.34, 0.34)]
            bends = [tuple(0.5 * (a + c) + e for a, c, e in zip(wrist, tip, (s * 0.03, 0.0, 0.035))) for tip in tips]
            for tip, mid in zip(tips, bends):
                limb(b, r([(wrist, 0.014), (mid, 0.011), (tip, 0.005)]), sides=6)
            ribs = [[wrist, mid, tip] for tip, mid in zip(tips, bends)] + [[elbow, (s * 0.14, 0.18, 0.44), (s * 0.06, 0.2, 0.3)]]
            for one, other in zip(ribs, ribs[1:]):
                curve = lambda rib, t: tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * (2 * q - 0.5 * (p + v)) + t * t * v for p, q, v in zip(*rib))
                spot = lambda u, t: tuple((p * (1 - u) + q * u) for p, q in zip(curve(one, t * (1 - 0.3 * math.sin(math.pi * u))), curve(other, t * (1 - 0.3 * math.sin(math.pi * u)))))
                fields = b.field(0.3 * H, 0.5 * H, b.plain), b.field(0.3 * H, 0.5 * H, b.plain)
                for i in range(4):
                    for k in range(5):
                        four = [spot(i / 4, k / 5), spot((i + 1) / 4, k / 5), spot((i + 1) / 4, (k + 1) / 5), spot(i / 4, (k + 1) / 5)]
                        uv = [(0.3 * H * u / 4, 0.1 * H * v) for u, v in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
                        e, f = ([q - p for p, q in zip(four[0], four[n])] for n in (2, 1)) if k == 0 else ([q - p for p, q in zip(four[3 * n], four[2 if n else 1])] if n else [q - p for p, q in zip(four[0], four[3])] for n in (0, 1))
                        way = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
                        size = math.sqrt(sum(v * v for v in way)) or 1.0
                        way = tuple(v / size for v in way)
                        for side, field in zip((1, -1), fields):
                            b.quad(field, [(m(*p), tuple(side * v for v in way), q) for p, q in list(zip(four, uv))[::side]])
        for n in range(13):  # thorns along its back
            t = n / 12
            path = [(0.0, 0.3, 0.2), (0.17, 0.17, 0.33), (0.34, 0.05, 0.41), (0.5, -0.035, 0.49), (0.66, -0.02, 0.6), (0.83, -0.014, 0.72), (1.0, -0.055, 0.8)]
            y, q = between(path, t)
            y1, q1 = between(path, min(1.0, t + 0.04))
            y0, q0 = between(path, max(0.0, t - 0.04))
            long = math.hypot(y1 - y0, q1 - q0)
            out = ((q1 - q0) / long, -(y1 - y0) / long)
            big = 0.03 + 0.035 * math.sin(math.pi * min(1.0, 0.25 + 0.75 * t))
            b.cone(m(0, y - 0.012 * out[0], q - 0.012 * out[1]), m(0, y + big * out[0] + 0.02, q + big * out[1] + 0.012), 0.017 * H, b.trim, sides=4)
        with b.put(m(0, -0.12, 0.825), (20, 0, 0)):  # its head looks down
            with b.put((0, 0, 0), (90, 0, 0)):
                sleeve(b, [m(*row) for row in ((-0.07, 0, 0.0, 0.03, 0.03), (-0.03, 0, 0.0, 0.066, 0.052), (0.03, 0, 0.006, 0.07, 0.056), (0.09, 0, 0.002, 0.05, 0.036), (0.16, 0, 0.002, 0.038, 0.026), (0.2, 0, 0.004, 0.036, 0.026), (0.222, 0, 0.002, 0.014, 0.012))], sides=18, many=14)
                sleeve(b, [m(*row) for row in ((-0.03, 0, -0.03, 0.03, 0.02), (0.03, 0, -0.045, 0.052, 0.02), (0.1, 0, -0.062, 0.036, 0.016), (0.17, 0, -0.078, 0.028, 0.014), (0.195, 0, -0.082, 0.01, 0.006))], sides=12, many=8)  # the lower jaw: its mouth is open
            for s in (-1, 1):
                b.ball(0.014 * H, b.look("glowing red glass"), m(s * 0.046, -0.072, 0.034), sides=8)
                limb(b, r([((s * 0.02, -0.115, 0.045), 0.012), ((s * 0.052, -0.08, 0.055), 0.015), ((s * 0.072, -0.02, 0.05), 0.012)]), sides=7)  # brows
                b.ball(0.012 * H, b.main, m(s * 0.02, -0.2, 0.03), sides=7)
                limb(b, r([((s * 0.045, 0.02, 0.045), 0.02), ((s * 0.075, 0.1, 0.085), 0.015), ((s * 0.07, 0.17, 0.155), 0.004)]), b.trim, sides=7)  # horns
                limb(b, r([((s * 0.065, 0.005, 0.0), 0.014), ((s * 0.105, 0.06, 0.005), 0.009), ((s * 0.115, 0.105, 0.03), 0.003)]), b.trim, sides=6)
                for n in range(5):  # teeth
                    y = -0.205 + 0.03 * n
                    b.cone(m(s * (0.026 + 0.004 * n), y, -0.014), m(s * (0.024 + 0.004 * n), y, -0.042), 0.0065 * H, b.look("bone"), sides=4)
