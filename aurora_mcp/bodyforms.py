"""LIBRARY clothes. The tails, wings and horns that can be made: how each is bent, how thick it is, what sits on it, how it is painted, and its words. A new one is one more entry in
TAILS, WINGS or HORNS, and nothing else. limbs.py builds them, and knows none of this."""
import math
import random
from typing import Any, Callable, NamedTuple

import limbs
from glb import unit
from limbs import add, grain, heading, through

SEVEN = 7  # bones of a tail


# ---- how a surface is painted: (u around, 0.5 is the back; v from the root to the tip) -> (light, dye) -----------------
def skin(seed=1, folds=70, dark=30, scales=0.0):
    """Skin with folds, lighter at the belly. scales: how clear they are"""
    soft, fine = grain(seed, 6, 26), grain(seed + 1, 40, 150)

    def paint(u, v):
        belly = 0.5 + 0.5 * math.cos(2 * math.pi * u)
        light = 134 + 26 * belly ** 2 - 20 * (1 - belly) ** 3 + 10 * soft(u, v) + 7 * fine(u, v) - dark * v ** 2 - 26 * max(0, 1 - v / 0.05)
        light += (5 if scales else 9) * (1 - 0.6 * v) * (0.25 - abs(math.sin(folds * v + 1.6 * soft(u, v))) ** 5)
        if scales:
            light += scales * (scale(u, v, 12, 46) * (1 - 0.75 * belly ** 2) + scale(0.25, v, 1, 40) * 0.8 * belly ** 2)
        return light, "skin"
    return paint


def scale(u, v, across, along):
    """About -1 in the groove between two scales, up to 1 on their upper edge"""
    y = v * along
    row = math.floor(y)
    off = math.hypot(((u * across + 0.5 * (row % 2)) % 1 - 0.5) * 1.7, y - row - 0.25)
    return 0.9 - 1.6 * abs(off - 0.35) if off < 0.72 else -1.2


def fur(seed=2, tip=0.0, bands=0, base="hair"):
    """Hair in strands and tufts. tip: how light the end is; bands: dark rings"""
    long, fine, tuft = grain(seed, 34, 26), grain(seed + 1, 70, 60), grain(seed + 2, 9, 15)

    def paint(u, v):
        belly = 0.5 + 0.5 * math.cos(2 * math.pi * u)
        shift = v + 0.02 * long(u, v)
        light = 96 + 30 * long(u, v) + 20 * fine(u, v) + 16 * tuft(u, shift) + 22 * belly
        row = (shift * 12 + 0.5 * tuft(u, 0.4)) % 1  # tufts lie over each other: dark under each edge
        light += 14 * row - 20 * max(0, 1 - row / 0.16)
        if bands:
            light -= 46 * max(0, math.sin(shift * math.pi * 2 * bands)) ** 0.6 * (1 - 0.6 * belly)
        if tip and shift > 0.74 + 0.05 * long(u, v):
            light = light * 0.5 + tip
        return light, base
    return paint


def horny(seed=5, rings=0, base=105):
    """What a spade, a spike or a ridge is made of: lighter at its edges, darker at its root"""
    soft, fine = grain(seed, 5, 9), grain(seed + 1, 24, 60)

    def paint(u, v):
        edge = abs(2 * u - 1)
        light = base + 34 * edge ** 3 + 22 * v + 12 * soft(u, v) + 9 * fine(u, v * 0.3) - 18 * max(0, 1 - edge / 0.12) - 34 * max(0, 1 - v / 0.12)
        return light + (12 * math.sin(v * rings * 2 * math.pi) if rings else 0), "hair"
    return paint


# ---- what sits on a tail: each takes (limb, thick, chance, look) -------------------------------------------------------
def spade(limb, thick, chance, look):
    limb.leaf("end", [(0, 0.012), (0.08, 0.034), (0.17, 0.074), (0.3, 0.079), (0.52, 0.054), (0.78, 0.023), (1, 0.001)], 0.019, 0.955, 1.17, bend=0.22)


def fork(limb, thick, chance, look):
    """Two points that spread"""
    way, right, up = limb.frame(0.97)
    root, held = limb.spot(0.97), limb.held(0.97)
    for side in (-1, 1):
        knee = add(add(root, way, 0.07), right, side * 0.072)
        limb.cone("end", add(root, right, side * 0.006), add(add(knee, way, 0.125), right, side * 0.012), 0.018, held, 8, knee, 0.8, 5)


def spikes(limb, thick, chance, look):
    """Along its back, smaller to the tip, and a crown of them at the end"""
    many = 9
    for n in range(many):
        t = 0.1 + 0.78 * n / (many - 1)
        (way, right, up), r, high = limb.frame(t), through(thick, t), 0.062 * math.sin(math.pi * (0.22 + 0.62 * n / (many - 1)))
        root = add(limb.spot(t), up, r[1] * 0.55)
        limb.cone("end", root, add(add(root, up, high + r[1] * 0.45), way, high * 0.75), 0.0135, limb.held(t), 6, add(root, up, high * 0.75), 0.8, 2)
    for turn in (0.0, 0.27, 0.5, 0.73):
        way, right, up = limb.frame(0.93)
        out = add(tuple(v * math.sin(2 * math.pi * turn) for v in right), up, math.cos(2 * math.pi * turn))
        root = add(limb.spot(0.93), out, 0.006)
        limb.cone("end", root, add(add(root, out, 0.06), way, 0.05), 0.0125, limb.held(0.93), 6, add(root, out, 0.045), 0.8, 2)
    limb.cone("end", limb.spot(0.97), limb.spot(1.09), 0.0135, limb.held(1.0), 6)


def ridge(limb, thick, chance, look):
    """Plates of bone on its back, one over the other"""
    many = 14
    for n in range(many):
        t = 0.05 + 0.88 * n / (many - 1)
        (way, right, up), r, big = limb.frame(t), through(thick, t), 0.052 * math.sin(math.pi * (0.25 + 0.6 * n / (many - 1)))
        root, held = add(limb.spot(t), up, r[1] * 0.6), limb.held(t)
        tip = add(add(root, up, big + r[1] * 0.4), way, big * 0.9)
        for side in (-1, 1):
            out = add(tuple(side * v for v in right), up, 0.5)
            a, b, c, top = (limb.corner(spot, out, limb.sheet.at("end", *laid), held) for spot, laid in (
                (add(root, way, -big * 0.75), (0.5, 0)), (add(add(root, right, side * (r[0] * 0.5 + 0.004)), way, big * 0.1), (0.5 + side * 0.5, 0.2)), (add(root, way, big * 0.7), (0.5, 0.45)), (tip, (0.5, 1))))
            limb.face(a, b, top)
            limb.face(b, c, top)
    limb.cone("end", limb.spot(0.96), limb.spot(1.07), 0.013, limb.held(1.0), 6)


def shaggy(limb, thick, chance, look):
    """Tufts that stand off all around, so that its outline is of hair"""
    for n in range(look["tufts"]):
        t, turn = 0.06 + 0.9 * (n + chance.random() * 0.7) / look["tufts"], (n * 0.382 + chance.uniform(-0.06, 0.06)) % 1
        (way, right, up), (w, h), x, y = limb.frame(t), through(thick, t), -math.sin(2 * math.pi * turn), -math.cos(2 * math.pi * turn)
        out = add(tuple(v * x for v in right), up, y)
        root = add(add(limb.spot(t), right, x * w * 0.62), up, y * h * 0.62)
        long = look["long"] * chance.uniform(0.8, 1.2) * (0.6 + 0.4 * min(1, w / 0.05))
        tip = add(add(root, way, long), out, w * 0.42 + long * look["off"])
        limb.cone("end", root, tip, w * 0.36 + 0.004, limb.held(min(1, t + 0.04)), 5, add(add(root, way, long * 0.35), out, w * 0.5 + 0.004), 0.45, 2, (0.1, 0.9))


class Tail(NamedTuple):
    title: str  # in the answers
    words: str
    long: float  # m, for somebody as tall as a human
    curve: tuple  # for each bone, degrees down and to the right
    thick: tuple  # (part of the length, (half its width, half its height))
    paint: Callable
    on_it: Callable | None = None
    end: Callable = horny()  # how what sits on it is painted
    tip: bool = True  # whether that can have a color of its own
    alive: float = 7.0  # degrees it moves by itself
    stiff: tuple = (0.5, 0.12)
    look: dict[str, Any] = {}
    rings: int = 18


HANG = ((34, 0), (56, 4), (72, 8), (76, 8), (60, 1), (22, -10), (-34, -20))
CLOSE = ((80, 0), (92, 2), (94, 3), (92, 3), (88, 0), (80, -5), (62, -10))  # under a cloak
slim = lambda root, tip: ((0, (root * 1.25, root * 1.2)), (0.1, (root, root * 0.95)), (0.5, ((root + tip) / 2,) * 2), (0.94, (tip, tip)), (1, (tip * 0.8, tip * 0.8)))

TAILS = {
    "spade": Tail("smooth with a spade", r"spade\w*|devil\w*|demon\w*|fiend\w*|infernal|point(?:ed|y)|arrow\w*|barbed|heart\w*|smooth|tiefling\w*", 0.98, HANG, slim(0.036, 0.0125), skin(), spade),
    "whip": Tail("a thin whip", r"whip\w*|thin|slender|slim|rat\w*|lash\w*|skinny", 1.12, ((30, 0), (52, 5), (70, 10), (76, 9), (60, 0), (25, -14), (-14, -22)), slim(0.029, 0.004), skin(11, 95, 42), alive=10, stiff=(0.42, 0.07)),
    "forked": Tail("forked", r"fork\w*|split|two[- ](?:tip|point|prong)\w*|cleft", 0.98, HANG, slim(0.036, 0.0135), skin(21), fork),
    "spiked": Tail("spiked", r"spik\w*|thorn\w*|spin(?:y|es?|ed)|prickl\w*|studded", 0.95, HANG, slim(0.042, 0.015), skin(31), spikes, horny(33, base=120)),
    "ridged": Tail("with a bony ridge", r"ridg\w*|bon[ey]\w*|plated?|armou?red|crest\w*|skelet\w*|finn?(?:s|ed)?", 0.98, HANG, slim(0.044, 0.014), skin(41, 60, 26, 9), ridge, horny(43, 3, 125)),
    "scaled": Tail("thick and scaled", r"thick|scal\w*|lizard\w*|reptil\w*|drag\w*|crocodile\w*|heavy|fat|muscular|kobold\w*", 1.0, ((36, 0), (47, 3), (54, 7), (54, 8), (46, 3), (32, -6), (14, -14)),
                   ((0, (0.098, 0.092)), (0.12, (0.084, 0.08)), (0.35, (0.062, 0.058)), (0.7, (0.03, 0.028)), (0.95, (0.0095, 0.009)), (1, (0.005, 0.005))), skin(51, 40, 34, 24), alive=4.5, stiff=(0.62, 0.2)),
    "short": Tail("short", r"stub\w*|stump\w*|bob(?:bed|tail)?|nub\w*|cropped|docked|vestigial|short", 0.34, ((28, 0), (42, 2), (52, 4), (52, 4), (40, 2), (20, 0), (0, -3)), slim(0.035, 0.009), skin(61, 32, 24), alive=5,
                  stiff=(0.6, 0.35), rings=12),
    "cat": Tail("a cat's", r"cat\w*|feline|tabaxi\w*|panther\w*|tiger\w*|lion\w*|leopard\w*|kitt\w*", 0.98, ((44, 0), (62, 4), (66, 8), (46, 8), (8, 2), (-34, -6), (-62, -12)),
                ((0, (0.034, 0.034)), (0.1, (0.031, 0.031)), (0.6, (0.029, 0.029)), (0.92, (0.027, 0.027)), (1, (0.02, 0.02))), fur(71, 0, 7), shaggy, fur(73), False, 11, (0.45, 0.1), {"tufts": 34, "long": 0.075, "off": 0.03, "round": 0.03}),
    "fox": Tail("a fox's", r"fox\w*|bushy|fluffy|kitsune\w*|squirrel\w*|vulpine|furry|fur|hairy", 0.86, ((38, 0), (56, 3), (62, 6), (55, 6), (40, 2), (20, -4), (4, -8)),
                ((0, (0.03, 0.03)), (0.12, (0.046, 0.046)), (0.42, (0.082, 0.08)), (0.68, (0.088, 0.086)), (0.88, (0.05, 0.05)), (1, (0.012, 0.012))), fur(81, 128), shaggy, fur(83), False, 8, (0.5, 0.16),
                {"tufts": 62, "long": 0.13, "off": 0.1, "round": 0.05}),
    "wolf": Tail("a wolf's", r"wol[fv]\w*|dog\w*|hound\w*|canine|worg\w*|jackal\w*|beast\w*|animal\w*", 0.72, ((52, 0), (68, 2), (76, 4), (74, 4), (66, 1), (54, -3), (40, -5)),
                 ((0, (0.032, 0.032)), (0.15, (0.043, 0.043)), (0.5, (0.063, 0.062)), (0.78, (0.052, 0.052)), (0.95, (0.021, 0.021)), (1, (0.008, 0.008))), fur(91), shaggy, fur(93), False, 7, (0.5, 0.18),
                 {"tufts": 54, "long": 0.12, "off": 0.12, "round": 0.04}),
}


def path_of(form, size=1.0, close=False):
    kind, spots = TAILS[form], [(0.0, 0.045, 0.02)]
    for down, side in CLOSE if close else kind.curve:
        spots.append(add(spots[-1], heading(down, side), kind.long * (0.86 if close else 1) / SEVEN))
    return [tuple(v * size for v in p) for p in spots]


def thick_of(form, close=False):
    """How thick it is: under a cloak a thick one lies flat, or it would come through the cloth"""
    return tuple((t, (min(across, 0.07), min(high, 0.036))) for t, (across, high) in TAILS[form].thick) if close else TAILS[form].thick


def tail(form, size=1.0, tip="hair", tint=None, own=None, close=False, dye=""):
    """-> limbs.Limb. size: of somebody smaller; tip: the dye of what sits on it, or tint: a color of its own; own, dye: a color for all else; close: it hangs near the legs, under a cloak"""
    kind, sheet, thick = TAILS[form], limbs.Sheet(128, 512, own), thick_of(form, close)
    sheet.field("back", 128, (lambda u, v: (kind.paint(u, v)[0], dye)) if dye not in ("", "skin") else kind.paint)
    grown = limbs.Limb(path_of(form, 1.0, close), [f"tailb{n + 1}" for n in range(SEVEN)])
    grown.onto(sheet)
    grown.tube(thick, "back", kind.rings, 10)
    grown.closed(1.0, "back", kind.look.get("round", thick[-1][1][0]), thick[-1][1])
    if kind.on_it:
        more = limbs.Sheet(64, 128, tint if kind.tip else own)
        more.field("end", 64, (lambda u, v: (kind.end(u, v)[0], tip)) if kind.tip else kind.end)
        grown.onto(more)
        kind.on_it(grown, thick, random.Random(form), kind.look)
    return grown.sized(size)


# ---- wings: those of the game, in another color -----------------------------------------------------------------------------
class Wings(NamedTuple):
    title: str
    words: str
    model: str  # of the game
    label: str  # how the game's table calls them
    dye: str  # whose color they take if none is said, "" is the game's own look
    middle: int = 128  # how bright they are, and how far that goes
    wide: int = 44


WINGS = {
    "dragon": Wings("a dragon's wings", r"drag\w*|scal\w*|wyvern\w*|draconic", "c_wingdra", "Dragon", "skin"),
    "bat": Wings("a bat's wings", r"bats?|vampir\w*|membran\w*", "c_wingbat", "Bat", "skin"),
    "demon": Wings("leathery wings", r"dem\w+|devil\w*|fiend\w*|leather\w*|infernal|succubus|incubus|tiefling\w*", "c_wingsdm", "Demon", "skin", 138, 40),
    "angel": Wings("feathered wings", r"ange\w+|feather\w*|holy|celestial|swan|dove", "c_wingsan", "Angel", "", 150, 50),
    "bird": Wings("a bird's wings", r"birds?|raven|crow|eagle|falcon|owl|hawk", "c_wingbird", "Bird", "", 120, 55),
    "butterfly": Wings("a butterfly's wings", r"butterfly|fairy|pixie|insect|gossamer|moth", "c_wingbut", "Butterfly", "", 120, 55),
}


# ---- horns ----------------------------------------------------------------------------------------------------------------------
class Horn(NamedTuple):
    title: str
    words: str
    root: tuple  # from the middle of the head to where it grows out: to the side, to the front, up
    path: Callable  # (part of the length) -> the way it goes there: to the side, to the front, up
    long: float  # m
    thick: tuple  # (part of the length, half its width)
    rings: int = 9  # grooves around it
    broken: float = 0.0  # where the left one is broken off


def turning(start, turns, out=0.35, close=0.0):
    """A way that curls backwards and down beside the head: from start degrees (90 is up), so many times around. close: how much tighter to the end"""
    def way(t):
        a = math.radians(start) + 2 * math.pi * turns * (t + close * t * t)
        return out, math.cos(a), math.sin(a)
    return way


HORNS = {
    "ram": Horn("ram horns", r"ram\w*|curl\w*|spiral\w*|sheep\w*|goat\w*|coil\w*|twisted", (0.62, 0.22, 0.74), turning(100, 1.12, 0.26, 0.25), 0.44, ((0, 0.03), (0.3, 0.027), (0.75, 0.016), (1, 0.003)), 15),
    "straight": Horn("straight horns", r"straight|pointed|spik\w*|sharp|upright|unicorn\w*", (0.5, 0.42, 0.78), lambda t: (0.34, 0.16, 1.0), 0.2, ((0, 0.021), (0.5, 0.0135), (1, 0.0015)), 6),
    "swept": Horn("horns swept back", r"swept(?:[- ]back)?|back(?:ward)?s?|long|curved|devil\w*|demon\w*|drag\w*|gazelle|antelope", (0.52, 0.4, 0.76), lambda t: (0.3 - 0.25 * t, 0.25 - 2.1 * t + 0.5 * t * t, 0.85 - 0.15 * t), 0.33,
                  ((0, 0.024), (0.5, 0.0165), (1, 0.002)), 10),
    "bull": Horn("bull horns", r"bulls?|ox|minotaur\w*|cow|buffalo|wide", (0.78, 0.18, 0.62), lambda t: (1.0 - 0.95 * t, 0.15 + 0.35 * t, 0.12 + 1.3 * t), 0.3, ((0, 0.029), (0.5, 0.02), (1, 0.002)), 5),
    "stubs": Horn("small stubs of horns", r"stub\w*|small|short|little|tiny|bud\w*|nub\w*|bumps?", (0.5, 0.5, 0.74), lambda t: (0.25, 0.3 - 0.3 * t, 1.0), 0.062, ((0, 0.017), (0.5, 0.0125), (1, 0.003)), 3),
    "broken": Horn("horns of which one is broken", r"broken|snapped|chipped|damaged|cracked", (0.52, 0.4, 0.76), lambda t: (0.3 - 0.25 * t, 0.25 - 2.1 * t + 0.5 * t * t, 0.85 - 0.15 * t), 0.33,
                   ((0, 0.024), (0.5, 0.0165), (1, 0.002)), 10, 0.36),
}


def grooved(rings, dye, seed=7):
    """Horn: grooves around it, dark at the root, worn and light at the tip"""
    soft, fine = grain(seed, 7, 8), grain(seed + 1, 40, 14)

    def paint(u, v):
        wave = (v * rings + 0.12 * soft(u, v)) % 1
        light = 120 + 34 * v ** 2 + 13 * soft(u, v) + 10 * fine(u, v) - 38 * max(0, 1 - v / 0.14) + (1 - 0.7 * v) * (15 * wave - 30 * max(0, 1 - wave / 0.2))
        return light + 10 * math.cos(2 * math.pi * u), dye
    return paint


def horns(form, faces, dye="skin", tint=None, much=1.0):
    """-> [(limbs.Sheet, glb.Part)] for a head. faces: its surface, see limbs.surface"""
    kind, sheet = HORNS[form], limbs.Sheet(64, 256, tint)
    sheet.field("horn", 64, grooved(kind.rings, dye))
    spots = [p for face in faces for p in face]
    top, skull = max(p[2] for p in spots), [min(p[2] for p in spots) + 0.4 * (max(p[2] for p in spots) - min(p[2] for p in spots))]
    above = [p for p in spots if p[2] > skull[0]]
    middle = tuple((min(p[k] for p in above) + max(p[k] for p in above)) / 2 for k in (0, 1)) + (skull[0] + 0.3 * (top - skull[0]),)
    size = min(1.25, max(0.7, (max(p[0] for p in above) - min(p[0] for p in above)) / 0.2)) * much
    both = None
    for side in (1, -1):
        way = unit((kind.root[0] * side, *kind.root[1:]))
        far = limbs.outermost(faces, middle, way) or 0.09
        path, steps = [add(middle, way, far - 0.016 * size)], 12
        for n in range(steps):
            x, y, z = kind.path((n + 0.5) / steps)
            path.append(add(path[-1], unit((x * side, y, z)), kind.long * size / steps))
        end = kind.broken if side < 0 and kind.broken else 1.0
        one, thick = limbs.Limb(path, ()), [(t, (r * size, r * size)) for t, r in kind.thick]
        one.onto(sheet)
        one.tube(thick, "horn", max(4, round((22 if form == "ram" else 12 if kind.long > 0.1 else 5) * end)), 8, 0.0, end, field_to=end)
        one.closed(end, "horn", 0.004 * size, through(thick, end), 8)
        if both:
            first = len(both.spots)
            both.spots += one.part.spots
            both.normals += one.part.normals
            both.laid += one.part.laid
            both.faces += [tuple(n + first for n in face) for face in one.part.faces]
        else:
            both = one.part
    return [(sheet, both)]
