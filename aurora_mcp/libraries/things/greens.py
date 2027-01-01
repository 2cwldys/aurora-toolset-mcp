"""What grows low or far from the woods: bushes, ferns, reeds, grass, wheat, flowers, palms, cacti and bamboo, in the way of grown.py. Stems are bodies, leaves are pictures of the game with gaps"""
import math
import random
import re

import glb
import paintbox
from grown import ALONE, BLOOM, GREEN, HANGING, NOT, add, boughs, leaves_of, limb, trunk, tuft
from recipes import shape
from shapebox import Leaves

paintbox.MORE.append(paintbox.Paints((paintbox.Material(r"palm bark", "ttf02_bark21", "wood", (128, 108, 84), 1.1, "", 1.2, True), paintbox.Material(r"cactus skin", "tcm02_wood03", "earth", (86, 122, 70), 1.0, "", 1.0, True),
                                      paintbox.Material(r"bamboo stalks?", "tcm02_wood03", "wood", (132, 146, 72), 1.15, "", 1.0, True), paintbox.Material(r"reed stalks?", "tcm02_wood03", "wood", (110, 116, 62), 1.0, "", 1.0, True))))
FROND, FERN = Leaves("tcm02_fern01", 1.1, None, (0.08, 0.03, 0.38, 0.99)), Leaves("tcm02_fern01", 1.0, (66, 92, 38), (0.08, 0.03, 0.38, 0.99))
REEDS, GRASS, WHEAT = Leaves("tcm02_reeds01", 1.25, (104, 116, 58)), Leaves("tno01_bush03", 1.05, (94, 108, 50), (0.2, 0.0, 0.8, 0.47)), Leaves("tts02_bushes01", 1.15, None, (0.0, 0.0, 0.24, 1.0))
# Flowers in their own colors: (words, their picture)
FLOWERS = ((r"white|silver|pale|snow\w*", Leaves("tcn01_flower02", 1.1, None, (0.03, 0.52, 0.47, 1.0))), (r"pink|purple|violet|lilac|magenta|ros[ey]", Leaves("tcn01_flower02", 1.15, None, (0.53, 0.51, 1.0, 1.0))),
           (r"yellow|gold(?:en)?|sun\w*", Leaves("tcn01_flower02", 1.25, None, (0.52, 0.02, 0.98, 0.5))), (r"blue|azure|indigo", Leaves("tcm02_flowers01", 1.0, None, (0.05, 0.0, 0.88, 0.46))),
           (r"red|orange|scarlet|crimson|poppies|poppy", Leaves("tcm02_flowers01", 1.0, None, (0.05, 0.49, 0.88, 0.93))))


def upright(b, leaves, spot, wide, high, turn, chance, lean=0.12, many=2):
    """Blades that stand together: surfaces across each other, each leans a little"""
    for k in range(many):
        a = turn + math.pi * k / many
        across, tip = (math.cos(a) * wide / 2, math.sin(a) * wide / 2, 0.0), (chance.uniform(-lean, lean) * high, chance.uniform(-lean, lean) * high, high)
        b.leaf(leaves, [add(spot, across, -1.0), add(spot, across), add(add(spot, tip), across), add(add(spot, tip), across, -1.0)], (0.3 * math.cos(a), 0.3 * math.sin(a), 1.0))


def frond(b, leaves, start, turn, long, wide, rise, drop, steps=4, twist=0.0):
    """A leaf on a stem that goes up and bends down by its own weight. rise, drop: how high its middle and how low its tip lie, against its length"""
    out, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn) * wide / 2, math.cos(turn) * wide / 2, math.sin(twist) * wide / 2)
    way = [add(start, (out[0] * long * t, out[1] * long * t, long * (4 * rise * t * (1 - t) - drop * t * t))) for t in (k / steps for k in range(steps + 1))]
    for k in range(steps):
        b.leaf(leaves, [add(way[k], across, -1.0), add(way[k], across), add(way[k + 1], across), add(way[k + 1], across, -1.0)], (0.5 * out[0], 0.5 * out[1], 0.9), (k / steps, (k + 1) / steps))


def in_color(asked):
    """The flowers whose own color is nearest to what somebody said. Nobody said one: the red ones"""
    return next((its for words, its in FLOWERS if re.search(rf"\b(?:{words})\b", asked)), FLOWERS[-1][1])


def strewn(many, w, d, chance, loose=0.14):
    """Places all over an ellipse, as evenly as seeds in a flower"""
    for k in range(many):
        r, a = math.sqrt((k + 0.5) / many), 2.39996 * k
        yield (0.5 * w * r * math.cos(a) + chance.uniform(-loose, loose) * w / math.sqrt(many), 0.5 * d * r * math.sin(a) + chance.uniform(-loose, loose) * d / math.sqrt(many), 0.0), r


@shape("palm tree", rf"(?:coconut |date |desert |tropical )?palm ?trees?{NOT}|(?:coconut |date )?palms?{ALONE}", (5.6, 5.6, 7.5), "palm bark", "", "", "nature", top=None)
def palm(b, w, d, h):
    """A trunk in a bow without a bough, and all its leaves at the top"""
    chance, leaves = random.Random(6), leaves_of(b, FROND)
    bow = lambda t: (0.13 * w * (t ** 1.7 - 0.55 * t), 0.03 * w * math.sin(3 * t), 0.82 * h * t)
    trunk(b, [bow(t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], 0.068 * w, chance, 7, 0.66)
    top = bow(1.0)
    for row, (many, long, rise, drop) in enumerate(((7, 0.47, 0.13, 0.62), (7, 0.5, 0.21, 0.26), (5, 0.4, 0.24, -0.22))):
        for k in range(many):
            a = 2 * math.pi * (k + 0.37 * row + chance.uniform(-0.15, 0.15)) / many
            frond(b, leaves, add(top, (0, 0, 0.012 * h * row)), a, long * w * chance.uniform(0.9, 1.04), 0.17 * w, rise, drop, 5, chance.uniform(-0.3, 0.3))
    nut = b.look("dark brown wood")
    for k in range(4):
        with b.put(name="boughs"):
            b.ball(0.019 * w, nut, add(top, (0.036 * w * math.cos(1.6 * k), 0.036 * w * math.sin(1.6 * k), -0.03 * w)), sides=8)


@shape("cactus", r"(?:(?:saguaro|desert|prickly|spiny) )?(?:cactus(?:es)?|cacti|saguaros?)(?! ?(?:flowers?|juice|wine|spines?|needles?)\b)", (1.5, 0.7, 2.6), "cactus skin", "", "", "nature", top=None)
def cactus(b, w, d, h):
    """A ribbed column with two arms that bend up"""
    ribs = lambda k, t: 1 + 0.07 * math.cos(9 * t)
    thick = 0.27 * w

    def column(points, wide):
        """Its end is a dome"""
        last, way = points[-1], glb.unit(add(points[-1], points[-2], -1.0))
        dome = [(add(last, way, 0.5 * wide * s), wide * c) for s, c in ((0.38, 0.92), (0.7, 0.71), (0.92, 0.39), (1.0, 0.02))]
        limb(b, [*points, *(p for p, _ in dome)], [wide] * len(points) + [much for _, much in dome], 27, ribs)
    column([(0, 0, 0), (0, 0, 0.25 * h), (0, 0, 0.5 * h), (0, 0, 0.75 * h), (0, 0, h - 0.5 * thick)], thick)
    for side, low, high in ((1, 0.34, 0.8), (-1, 0.48, 0.72)):
        out, r = 0.5 * w - 0.33 * thick, 0.66 * thick
        bend = [(side * (out - r_ * (1 - math.sin(a))), 0.0, low * h + r_ * (1 - math.cos(a))) for r_ in (0.1 * w,) for a in (0.0, 0.4, 0.8, 1.2, math.pi / 2)]
        column([(side * 0.3 * thick, 0, low * h), *bend, (side * out, 0, (low + high) / 2 * h), (side * out, 0, high * h - 0.5 * r)], r)


@shape("bush", r"(?:(?:berry|rose|thorn|flowering|blooming|green|leafy|low|small|dense|wild|holly|juniper|lilac|raspberry|blackberry|blueberry) ?)*(?:bush(?:es)?|shrubs?|shrubbery)(?! ?(?:craft|men|man)\b)", (1.6, 1.5, 1.2), "tree bark", "", "", "nature", top=None)
def bush(b, w, d, h):
    """Many thin boughs from one root, and leaves down to the ground"""
    chance, bloom = random.Random(7), leaves_of(b, BLOOM, True)
    leaves = GREEN if bloom else leaves_of(b, GREEN)
    size, middle = 0.36 * w, (0.0, 0.0, 0.4 * h)
    for k in range(6):
        a = 2 * math.pi * k / 6 + chance.uniform(-0.3, 0.3)
        boughs(b, (0.008 * w * math.cos(a), 0.008 * w * math.sin(a), 0.0), (math.cos(a), math.sin(a) * d / w, 1.3), 0.26 * w, 0.03 * w, chance, 1)
    spots = []
    for k in range(34):
        z = 1 - 1.55 * (k + 0.5) / 34
        a, r = 2.39996 * k, math.sqrt(max(0.0, 1 - z * z))
        spots.append((0.33 * w * r * math.cos(a), 0.33 * d * r * math.sin(a), max(0.3 * h, middle[2] + 0.38 * h * z)))
    for spot in spots:
        tuft(b, leaves, spot, size * chance.uniform(0.8, 1.0), chance, middle)
        if bloom and chance.random() < 0.6:
            tuft(b, bloom, add(spot, glb.unit(add(spot, middle, -1.0)), 0.06 * w), 0.45 * size, chance, middle, 1)


@shape("fern", rf"(?:(?:green|forest|large|giant|wild) )*(?:ferns?|bracken)(?! ?(?:trees?)\b)", (1.3, 1.3, 0.7), "reed stalks", "", "", "nature", top=None, solid=False)
def fern(b, w, d, h):
    chance, leaves = random.Random(4), leaves_of(b, FERN)
    for many, long, rise, drop in ((8, 0.5, 0.5, 0.05), (7, 0.44, 0.62, -0.45), (4, 0.26, 0.5, -1.2)):
        for k in range(many):
            a = 2 * math.pi * (k + chance.uniform(-0.25, 0.25)) / many + many
            much = min(1.0, 1.25 * h / w)
            frond(b, leaves, (0, 0, 0), a, long * w * chance.uniform(0.85, 1.0), 0.17 * w, rise * much, drop * much, 4, chance.uniform(-0.4, 0.4))


@shape("reeds", r"(?:(?:tall|green|dry|river|swamp|marsh|thick) )*(?:reeds?|cattails?|bulrush(?:es)?|rushes|sedges?)(?! ?(?:roofs?|baskets?|mats?|huts?|pipes?|flutes?|pens?|boats?|hats?)\b)", (1.8, 1.3, 1.9), "reed stalks", "", "", "nature", top=None, solid=False)
def reeds(b, w, d, h):
    """Blades in tufts, and between them the brown heads of cattails on their stalks"""
    chance, leaves, brown = random.Random(11), leaves_of(b, REEDS), b.look("dark brown felt")
    size = min(0.55 * h, 0.5 * w)
    for spot, r in strewn(9, 0.66 * w, 0.64 * d, chance):
        upright(b, leaves, spot, size * chance.uniform(0.9, 1.15), h * (0.96 - 0.2 * r) * chance.uniform(0.85, 1.0), chance.uniform(0, 3), chance)
    for spot, r in strewn(7, 0.62 * w, 0.6 * d, chance, 0.4):
        tall, thick = h * chance.uniform(0.74, 0.92), 0.008 * h
        tip = add(spot, (chance.uniform(-0.07, 0.07) * h, chance.uniform(-0.07, 0.07) * h, tall))
        with b.put(name="boughs"):
            limb(b, [spot, add(spot, add(tip, spot, -1.0), 0.5), tip], [thick, thick, 0.7 * thick], 5)
            way = glb.unit(add(tip, spot, -1.0))
            head = [add(tip, way, -0.1 * h * t) for t in (1.0, 0.9, 0.5, 0.1, 0.0)]
            own, b.main = b.main, brown
            limb(b, head, [0.3 * thick, 2.9 * thick, 3.2 * thick, 2.9 * thick, 0.3 * thick], 8)
            b.main = own


@shape("tall grass", r"(?:(?:tall|high|long|dry|wild|dead|withered|savanna) )+grass(?:es)?(?! ?(?:lands?|hoppers?|snakes?)\b)|(?:tufts?|clumps?|patch(?:es)?) of (?:\w+ )?grass|grass tufts?", (1.8, 1.6, 0.75), "reed stalks", "", "", "nature", top=None, solid=False)
def tall_grass(b, w, d, h):
    chance, leaves = random.Random(2), leaves_of(b, GRASS)
    for spot, r in strewn(13, 0.74 * w, 0.72 * d, chance):
        upright(b, leaves, spot, 0.42 * w * chance.uniform(0.85, 1.1), h * (0.98 - 0.3 * r) * chance.uniform(0.85, 1.0), chance.uniform(0, 3), chance)


@shape("wheat", r"(?:(?:ripe|golden|tall|standing) )*(?:wheat|barley|rye|grain field|wheat field|corn field)(?! ?(?:sheaf|sheaves|flour|beer|bread|sacks?|bags?|bread)\b)", (2.0, 2.0, 1.1), "straw", "", "", "nature", top=None, solid=False)
def wheat(b, w, d, h):
    """A piece of a field: in rows, so that several side by side go on"""
    chance, leaves = random.Random(3), leaves_of(b, WHEAT)
    across, deep = max(3, round(w / 0.34)), max(3, round(d / 0.34))
    for i in range(across):
        for k in range(deep):
            spot = ((i + 0.5 + chance.uniform(-0.2, 0.2)) / across * (w - 0.3) - (w - 0.3) / 2, (k + 0.5 + chance.uniform(-0.2, 0.2)) / deep * (d - 0.3) - (d - 0.3) / 2, 0.0)
            upright(b, leaves, spot, 0.3 * h, h * chance.uniform(0.82, 1.0), chance.uniform(0, 3), chance, 0.08)


@shape("flowers", r"(?:(?:wild|red|orange|white|blue|yellow|golden|pink|purple|violet|colou?rful|bright|spring|summer|meadow) )*(?:flowers?|wildflowers|blossoms|daisies|poppies|violets|roses|lilacs|sunflowers|flower ?beds?)(?! ?(?:arch(?:es)?|pots?|vases?|crowns?|garlands?|bouquets?|wreaths?|stalls?|baskets?|boxes|girls?|sellers?)\b)",
       (1.4, 1.2, 0.45), "reed stalks", "", "", "nature", top=None, solid=False)
def flowers(b, w, d, h):
    chance, leaves = random.Random(5), in_color(b.trim.stuff.name if b.trim is not None else "")
    for spot, r in strewn(12, 0.74 * w, 0.72 * d, chance):
        upright(b, leaves, spot, 0.34 * w * chance.uniform(0.85, 1.1), h * (1.0 - 0.3 * r) * chance.uniform(0.85, 1.0), chance.uniform(0, 3), chance)
        b.leaf(leaves, [add(spot, (x * 0.16 * w, y * 0.16 * w, h * (0.62 - 0.2 * r))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, 0, 1))  # seen from above


@shape("bamboo", r"(?:(?:green|tall|giant) )*bamboos?(?: (?:trees?|grove|thicket|stalks?|plants?))?(?! ?(?:fences?|huts?|poles?|sticks?|chairs?|tables?|mats?|flutes?|walls?|cages?)\b)", (2.2, 2.0, 5.5), "bamboo stalks", "", "", "nature", top=None)
def bamboo(b, w, d, h):
    """Stalks with knots, and leaves from the middle up"""
    chance, leaves = random.Random(9), leaves_of(b, GREEN._replace(color=(92, 118, 46)))
    for spot, r in strewn(9, 0.5 * w, 0.5 * d, chance):
        tall, thick = h * chance.uniform(0.74, 0.98), 0.03 * w * chance.uniform(0.8, 1.15)
        tip = add(spot, (spot[0] * 0.5 + chance.uniform(-0.06, 0.06) * h, spot[1] * 0.5 + chance.uniform(-0.06, 0.06) * h, tall))
        points, wide, knots = [], [], 9
        at = lambda t: add(spot, (((tip[0] - spot[0]) * t ** 1.8), ((tip[1] - spot[1]) * t ** 1.8), tall * t))
        for k in range(knots):
            for t, much in ((0.0, 1.22), (0.09, 1.0), (0.91, 1.0)):
                points.append(at((k + t) / knots))
                wide.append(thick * much * (1 - 0.6 * (k + t) / knots))
        limb(b, [*points, tip], [*wide, 0.2 * thick], 6)
        for k in range(8):  # thin twigs to all sides, with a few leaves at the end of each
            t, a = 0.4 + 0.58 * (k + chance.random()) / 8, 2.39996 * k + 3 * r
            far = 0.17 * w * (1.15 - t)
            end = add(at(t), (far * math.cos(a), far * math.sin(a), 0.5 * far))
            with b.put(name="boughs"):
                limb(b, [at(t), end], [0.22 * thick, 0.1 * thick], 3)
            tuft(b, leaves, end, 0.2 * w * (1.3 - 0.5 * t), chance, at(t), 2, 1.6)


@shape("garden bed", r"(?:(?:raised|wooden|small|large|old|tended) )*(?:(?:herb|vegetable|garden|cabbage|kitchen|salad) ?(?:garden )?(?:beds?|patch(?:es)?|plots?)|beds? (?:of|with) (?:\w+ )?(?:herbs|vegetables|cabbages|salad|plants)|raised beds?)(?! ?(?:rooms?|linen|sheets?)\b)",
       (1.3, 2.6, 0.62), "old oak", "dark brown soil", "planks", "nature", top=None, free=True)
def garden_bed(b, w, d, h):
    """Four boards around dark earth, and rows in it: heads of cabbage, herbs and young shoots by turns"""
    chance, soil, high = random.Random(13), b.look("dark brown soil"), min(0.3, 0.45 * h)
    for side in (-1, 1):
        b.block(0.05, d - 0.02, high, b.main, (side * (w / 2 - 0.045), 0, 0), without=("bottom",))
        b.block(w - 0.14, 0.05, high, b.main, (0, side * (d / 2 - 0.035), 0), without=("bottom",))
        for end in (-1, 1):
            b.block(0.08, 0.08, high + 0.05, b.plain, (side * (w / 2 - 0.1), end * (d / 2 - 0.1), 0), without=("bottom",))
    b.block(w - 0.12, d - 0.1, 0.72 * high, soil, without=("bottom",))
    rows, across = max(3, round((d - 0.3) / 0.38)), max(2, round((w - 0.2) / 0.34))
    for k in range(rows):
        y = -(d - 0.3) / 2 + (d - 0.3) * (k + 0.5) / rows
        b.rod([(-(w - 0.22) / 2, y, 0.72 * high), ((w - 0.22) / 2, y, 0.72 * high)], 0.15, soil, sides=8)  # the earth heaped up along the row
        for n in range(across):
            spot = (-(w - 0.26) / 2 + (w - 0.26) * (n + 0.5) / across + chance.uniform(-0.03, 0.03), y + chance.uniform(-0.03, 0.03), 0.72 * high + 0.05)
            if k % 3 == 0:  # a head of cabbage: leaves that open around its heart
                b.ball(0.085, b.look("hedge leaves"), add(spot, (0, 0, 0.07)), sides=10)
                for turn in range(7):
                    frond(b, FERN._replace(color=(96, 124, 62)), add(spot, (0, 0, 0.02)), 2 * math.pi * turn / 7 + k, 0.17, 0.15, 0.75, -0.35, 3)
            elif k % 3 == 1:
                upright(b, FERN, spot, 0.3, (h - high) * chance.uniform(0.9, 1.15), chance.uniform(0, 3), chance, 0.2, 3)
            else:
                tuft(b, GREEN, add(spot, (0, 0, 0.11)), 0.27, chance, add(spot, (0, 0, -0.1)), 3)


@shape("ivy pillar", r"(?:ivy|vine|creeper)[- ](?:covered |clad |grown |wrapped )(?:(?:stone|old|marble|broken) )*(?:pillars?|columns?)|(?:(?:stone|old|marble) )*(?:pillars?|columns?) (?:covered|overgrown|wrapped|entwined) (?:with|in|by) (?:\w+ )?(?:ivy|vines?|creepers?)|(?:overgrown) (?:(?:stone|old|marble) )*(?:pillars?|columns?)",
       (1.1, 1.1, 3.6), "old stone", "", "", "structures", top=None)
def ivy_pillar(b, w, d, h):
    """A pillar around which ivy winds up from the ground, and hangs down from its head"""
    chance, r, foot = random.Random(17), 0.3 * w, 0.12 * w
    b.block(0.84 * w, 0.84 * w, foot, b.main, without=("bottom",))
    b.turned([(1.25 * r, foot), (1.25 * r, foot + 0.06 * w), (r, foot + 0.15 * w), (0.9 * r, h - 0.3 * w), (1.2 * r, h - 0.16 * w)], b.main)
    b.block(0.78 * w, 0.78 * w, 0.16 * w, b.main, (0, 0, h - 0.16 * w))
    for stem, (start, rounds, top) in enumerate(((0.0, 1.5, 0.95), (2.2, -1.1, 0.78), (4.1, 0.9, 0.9))):
        at = lambda t, out=1.06: (out * r * math.cos(start + 2 * math.pi * rounds * t), out * r * math.sin(start + 2 * math.pi * rounds * t), foot + 0.1 * w + (top * h - foot) * t)
        way = [at(0, 1.9)[:2] + (0.0,), at(0, 1.35), *(at(k / 22) for k in range(1, 23))]
        limb(b, way, [0.055 * w * (1 - 0.7 * k / len(way)) for k in range(len(way))], 5)
        for k in range(20):
            t = (k + chance.random()) / 20
            spot = at(t, 1.16)
            tuft(b, GREEN, spot, 0.34 * w * (1.1 - 0.4 * t) * chance.uniform(0.85, 1.2), chance, (0, 0, spot[2]), 2, 1.2)
    for k in range(7):  # from its head
        a = 2 * math.pi * k / 7 + chance.uniform(-0.3, 0.3)
        out, wide, long = (math.cos(a), math.sin(a)), 0.34 * w, h * chance.uniform(0.14, 0.34)
        across = (-out[1] * wide / 2, out[0] * wide / 2, 0.0)
        high, low = (out[0] * 0.43 * w, out[1] * 0.43 * w, h - 0.02 * w), (out[0] * 0.46 * w, out[1] * 0.46 * w, h - 0.02 * w - long)
        b.leaf(HANGING, [add(low, across, -1.0), add(low, across), add(high, across), add(high, across, -1.0)], (out[0], out[1], 0.3))
