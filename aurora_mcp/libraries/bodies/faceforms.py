"""Changes to the faces of heads of the game: scars, ears, tusks, noses, an eye patch, war paint. What there is stands in the tables at the end, a new one is one more entry.
A Style (see hairforms.py) grows something, a Shape moves what is there, a Paint colors the skin. heads.py understands the words and makes the head."""
import math
from typing import Callable, NamedTuple

import glb
import limbs
from hairforms import Lock, Style, chinned
from limbs import add, grain

unit = glb.unit


class Shape(NamedTuple):
    title: str
    words: str
    tag = ""
    move: Callable  # (Skull, spot, how much) -> spot


class Paint(NamedTuple):
    title: str
    words: str
    tag = ""
    where: Callable  # (degrees from the front, height) -> 0 to 1, how much of it is there; the same on both sides, for many heads of the game share one half of their picture


def face(skull, turn, height, out=0.0):
    """A place on the face. turn: degrees, 90 is the right side; height: 0 at the mouth, 1 at the eyes"""
    return chinned(skull, turn, skull.mouth + height * (skull.eyes - skull.mouth), out * skull.size) or add(skull.nose, (0, -0.01, 0))


# ---- scars -----------------------------------------------------------------------------------------------------------
def healed(u, v):
    x = abs(2 * u - 1)
    return (205 if x < 0.42 else 52) + 14 * math.sin(v * 40), "skin"


def scar(*lines, wide=0.0042):
    """lines: [((degrees, height), (degrees, height))] for the left side of the face"""
    def make(skull, much, side=-1):
        lock = Lock(("scar", healed))
        for (a, b), (c, d) in lines:
            rows, many = [], 9
            for k in range(many + 1):
                t = k / many
                turn, high = a + (c - a) * t + 1.6 * math.sin(t * 9), b + (d - b) * t
                spot, along = face(skull, side * turn, high), unit((side * (c - a) * 0.0016, 0, (d - b) * 0.06))
                half = wide * much * skull.size * (0.25 + 0.75 * math.sin(math.pi * min(1, max(0, 0.08 + 0.84 * t))))
                row = []
                for n in (-1, 0, 1):
                    x, z = spot[0] + n * half * along[2], spot[2] - n * half * along[0]
                    far = limbs.outermost(skull.faces, (x, 0.0, z), (0.0, 1.0, 0.0))
                    row.append((x, (far if far is not None else spot[1]) + (0.0018 if n == 0 else 0.0011) * skull.size, z))
                rows.append(row)
            lock.grid(rows, "scar", both=False)
        return lock.done()
    return make


SCARS = {
    "eye": Style("a scar over the {side} eye", r"eye(?:brow)?s?", scar(((19, 2.0), (25, 0.3))), sided=True),
    "cheek": Style("a scar on the {side} cheek", r"cheek", scar(((43, 0.8), (22, 0.05))), sided=True),
    "nose": Style("a scar across the nose", r"nose", scar(((34, 0.62), (-30, 0.86))), sided=True),
    "mouth": Style("a scar over the lips", r"mouth|lips?", scar(((15, 0.42), (9, -0.55))), sided=True),
    "chin": Style("a scar on the chin", r"chin|jaw", scar(((30, -0.1), (6, -0.75))), sided=True),
    "forehead": Style("a scar on the forehead", r"forehead|brow", scar(((24, 2.0), (-6, 1.65))), sided=True),
    "claws": Style("three scars of claws on the {side} side of the face", r"claws?|scratch\w*|beasts?|three|many|several", scar(((21, 0.75), (13, -0.25)), ((30, 0.8), (21, -0.4)), ((39, 0.7), (29, -0.4)), wide=0.0036), sided=True),
}


# ---- ears --------------------------------------------------------------------------------------------------------------
def shell(seed=4):
    fine = grain(seed, 20, 6)
    return lambda u, v: (158 + 26 * fine(u, v) - 70 * max(0, 1 - abs(u - 0.25) / 0.16) * math.sin(math.pi * min(1, v * 1.15)), "skin")


def eared(long_, up, back=0.55, wide=0.021):
    def make(skull, much):
        lock, size = Lock(("ear", shell())), skull.size
        for s in (1, -1):
            root = skull.on(s * 92, -0.02, -0.006)
            way = unit((s * 1.0, -back, up))
            path = [root, add(root, way, long_ * 0.5 * much * size), add(root, unit((s * 0.8, -back * 1.5, up * 1.25)), long_ * much * size)]
            lock.tube(path, ((0, (0.006 * size, wide * 0.8 * size)), (0.3, (0.006 * size, wide * size)), (0.75, (0.004 * size, wide * 0.5 * size)), (1, (0.001, 0.0015))), "ear", rings=7, sides=8)
        return lock.done()
    return make


def furred(skull, much):
    """Ears of a beast, on top of the head"""
    fur = grain(8, 34, 9)
    lock, size = Lock(("fur", lambda u, v: (112 + 44 * fur(u, v) - (70 if abs(u - 0.25) < 0.13 and v < 0.75 else 0), "hair"))), skull.size
    for s in (1, -1):
        root = skull.on(s * 58, 0.72, -0.008)
        lock.tube([root, add(root, (s * 0.012, 0.0, 0.035 * much), size), add(root, (s * 0.022, -0.006, 0.075 * much), size)],
                  ((0, (0.031 * size, 0.011 * size)), (0.35, (0.027 * size, 0.009 * size)), (1, (0.0015, 0.0015))), "fur", rings=6, sides=8)
    return lock.done()


EARS = {
    "long": Style("long pointed ears", r"(?:very )?long|elf|elven|elfin|goblin", eared(0.1, 0.55)),
    "pointed": Style("pointed ears", r"point(?:ed|y)|sharp", eared(0.062, 0.75), tag="ears"),
    "beast": Style("the ears of a beast on top of the head", r"cat|feline|wolf|fox|dog|beast|animal|furry|bear|hound", furred),
}


# ---- teeth -------------------------------------------------------------------------------------------------------------
def ivory(u, v):
    return 200 + 50 * min(1, v * 2.2), "skin"


def teeth(turn, height, long_, thick, up, curl=0.3):
    def make(skull, much):
        lock, size = Lock(("tooth", ivory)), skull.size
        for s in (1, -1):
            root = add(face(skull, s * turn, height), (0, -0.004, 0))
            path = [root, add(root, (s * 0.12 * long_, 0.4 * long_, up * 0.5 * long_), size * much), add(root, (s * curl * long_, 0.35 * long_, up * long_), size * much)]
            lock.tube(path, ((0, (thick * size,) * 2), (0.5, (thick * 0.75 * size,) * 2), (1, (0.0006,) * 2)), "tooth", rings=5, sides=6)
        return lock.done()
    return make


TEETH = {
    "tusks": Style("tusks", r"tusk(?:s|ed)?", teeth(17, -0.16, 0.036, 0.0062, 1)),
    "fangs": Style("fangs", r"fang(?:s|ed)?|vampire teeth", teeth(11, 0.06, 0.013, 0.003, -1, 0.0), tag="fangs"),
}


# ---- noses --------------------------------------------------------------------------------------------------------------
def near(skull, spot, high=0.03, wide=0.026):
    """0 to 1: how much a place belongs to the nose"""
    x, y, z = (p - q for p, q in zip(spot, skull.nose))
    s = skull.size
    return max(0, 1 - abs(x) / (wide * s)) ** 0.5 * max(0, 1 - max(0, abs(z - 0.006 * s) - 0.012 * s) / (high * s)) * max(0, min(1, 1 + y / (0.035 * s)))


def broken(skull, spot, much):
    z = (spot[2] - skull.nose[2]) / skull.size
    return add(spot, ((0.021 if z < 0.012 else -0.012) * near(skull, spot) * much * skull.size, 0, 0))


def big(skull, spot, much):
    m, (x, y, z) = near(skull, spot), (p - q for p, q in zip(spot, skull.nose))
    return spot[0] + 0.45 * x * m * much, spot[1] + 0.014 * m * much * skull.size, spot[2] - 0.006 * m * much * skull.size


def hooked(skull, spot, much):
    m, z = near(skull, spot), (spot[2] - skull.nose[2]) / skull.size
    return add(spot, (0, (0.013 if z > 0.006 else 0.002) * m * much * skull.size, (-0.013 if z < 0.012 else 0) * m * much * skull.size))


NOSES = {
    "broken": Shape("a broken nose", r"(?:broken|crooked|bent) nose", broken),
    "hooked": Shape("a hooked nose", r"(?:hook(?:ed)?|hawk|aquiline|roman|beaked) nose|witch'?s? nose", hooked),
    "big": Shape("a big nose", r"(?:big|large|huge|bulbous|long|fat|enormous) nose", big),
}


# ---- eyes --------------------------------------------------------------------------------------------------------------
def patched(skull, much, side=-1):
    size, black = skull.size, lambda u, v: (4 + 10 * math.sin(math.pi * u) ** 2, "skin")  # nearly black on everybody. The darkest hair of somebody blond is light brown
    lock = Lock(("patch", black))
    middle = face(skull, side * 25, 1.0)
    rows, many = [], 10
    for r, up in ((0.0245, 0.0035), (0.018, 0.0095), (0.009, 0.0125), (0.0, 0.0135)):
        row = []
        for n in range(many + 1):
            a = -2 * math.pi * n / many
            x, z = middle[0] + r * size * math.sin(a), middle[2] + r * size * math.cos(a) * 0.9
            far = limbs.outermost(skull.faces, (x, 0.0, z), (0.0, 1.0, 0.0)) or middle[1]
            row.append((x, max(far, middle[1] - 0.008 * size) + up * size, z))
        rows.append(row)
    lock.grid(rows, "patch")
    band = [[], []]
    for n in range(25):
        turn = side * (30 + 360 * n / 24)
        high = 0.1 + 0.5 * abs(math.sin(math.radians(turn - side * 30) / 2))
        for k, z in enumerate((high + 0.045, high - 0.045)):
            band[k].append(skull.on(turn, z * skull.level, 0.0035 * size))
    band = skull.cover(band, 0.0025 * size)  # a brow or a lock looks through a straight line, and the band was in pieces
    lock.grid(band if side < 0 else [row[::-1] for row in band], "patch", both=False)
    return lock.done()


EYES = {"patch": Style("a patch over the {side} eye", r"eye ?patch|patch over (?:the|his|her|one|an|its) (?:left |right )?eye|one[- ]eyed", patched, sided=True, tag="eyepatch")}


# ---- war paint --------------------------------------------------------------------------------------------------------
def soft(x, edge=0.1):
    return max(0.0, min(1.0, 0.5 + x / edge))


PAINTS = {
    "stripes": Paint("stripes of war paint on the cheeks", r"stripe[sd]?|lines|cheeks?", lambda turn, high: max(soft(0.075 - abs(high - 0.72 + 0.27 * n - 0.006 * (turn - 35))) for n in range(3)) * soft((turn - 21) / 20) * soft((62 - turn) / 20)),
    "tears": Paint("war paint that runs down from the eyes", r"tears|running|down from|drops|bloody", lambda turn, high: soft(4.5 - abs(turn - 25), 2.0) * soft(1.25 - high) * soft(high + 0.35)),
    "chin": Paint("war paint on the chin", r"chin|mouth|jaw|lower", lambda turn, high: soft(0.12 - high) * soft((60 - turn) / 20)),
    "skull": Paint("a skull painted on the face", r"skull|death|bones?", lambda turn, high: max(soft((13 - math.hypot(turn - 25, (high - 0.98) * 26)) / 20), soft((5.5 - math.hypot(turn, (high - 0.55) * 22)) / 10),
                                                                                                                       soft(0.13 - abs(high)) * soft((30 - turn) / 20) * (0.35 if turn % 6 < 1.6 else 1))),
    "band": Paint("a band of war paint over the eyes", r"band|mask|over (?:the|his|her) eyes|war ?paint(?:ed)?|painted face", lambda turn, high: soft(0.3 - abs(high - 1.02)) * soft((85 - turn) / 20)),
}
