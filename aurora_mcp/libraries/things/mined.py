"""What a druid's grove, a mine and a smithy are known by, in the way of recipes.py: rough standing stones, a cart full of ore with its rails, and crossed swords and axes that hang on a wall.
Weapons "on the wall" were not heard at all, and a cart full of ore was a hay cart beside a lump of ore"""
import math
import random
import re

import demands
from demands import Demand
from recipes import shape

ORE = r"(?: (?:that is )?(?:(?:half )?full of|filled with|loaded with|with|of) (?:(?:gold|silver|iron|copper|mithral|glittering|raw|precious) )?(?:ores?|coal|gold|silver|rocks?|stones?|gems|crystals))"
A_CART = r"(?:mine|mining|ore|coal|miner'?s?|dwarven) ?(?:carts?|wagons?|trolleys?)"
ON_RAILS = r"(?: (?:that stands |standing )?on (?:(?:a piece of |some |its |the |old |rusty )*)(?:rails|tracks?))"
OLD = r"(?:(?:old|rusty|crossed|ancient|notched|fine|dwarven|elven|sharp|heavy|war|battle|steel|iron) )*"
ON_A_WALL = r"(?: (?:(?:that )?(?:hang(?:s|ing)?|hung) )?(?:on|from) (?:the |a |its |every |all )*walls?)"
SAID = (  # maker.DROWNED: the longer ways to say it. None of them has the name itself in it
    (rf"(?:(?:{A_CART}|carts?|wagons?){ORE}|{A_CART}){ON_RAILS}", "railed ore cart"),
    (rf"(?:{A_CART}|carts?|wagons?){ORE}", "ore cart"),
    (rf"{OLD}(?:swords?|weapons|blades){ON_A_WALL}", "crossed swords"), (rf"{OLD}(?:axes|axe){ON_A_WALL}", "crossed axes"))


STONES = re.compile(rf"(?<![\w'’-])(?:(?:{demands.FIRST}|{demands.NUMBER.pattern})\s+)?(?:(?:old|ancient|mossy|tall|great|rough|dark)\s+)*(?P<noun>standing\s+stones?|menhirs?|megaliths?|rune\s?stones?)"
                    r"\s+(?:that\s+)?(?:softly\s+|faintly\s+)?(?:glow|shine|pulse|glimmer|shimmer)s?(?:\s+(?:softly|faintly|brightly|(?:in\s+)?(?P<color>blue|green|red|white|yellow|purple|violet|orange|golden)))*(?:\s+in the dark)?(?![\w'’-])", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE: "standing stones glow": it is their runes that do"""
    return [Demand(hit[0], "thing", many := max(2 if hit["noun"].lower().endswith("s") else 1, demands.number(hit[0], hit["noun"].lower())), start=hit.start(),
                   how=f'make_thing(what="{f"{many} standing stones" if many > 1 else "a standing stone"} with glowing {hit["color"].lower() + " " if hit["color"] else ""}runes", area="AREA")') for hit in STONES.finditer(wish)]


ON_THEM = re.compile(rf"(?<![\w'’-])(?P<cart>(?:an?|the|one|old|rusty|heavy)\s+(?:(?:an?|old|rusty|heavy|small|broken)\s+)*(?:(?:{A_CART}|carts?|wagons?){ORE}|{A_CART}))(?P<does>\s+(?:(?:stands?|waits?|rests?|sits?|is)\s+)?on\s+(?:them|(?:the\s+|its\s+|some\s+|old\s+|rusty\s+)*(?:rails|tracks?)))(?![\w'’-])", re.I)


def on_rails(wish, so_far=()):
    """demands.WHOLE: "rails lead into the dark, and a cart full of ore stands on them": it stood beside them"""
    return [Demand(hit[0], "thing", start=hit.start(), how='make_thing(what="an ore cart on rails", area="AREA")') for hit in ON_THEM.finditer(wish) if "them" not in hit["does"].lower().split() or re.search(r"\b(?:rails|tracks?)\b", wish[:hit.start()], re.I)]


def checks(demand, files, areas):
    """demands.CHECKS: whether as many stand there. That they glow was said to whoever made them"""
    name = "standing stone" if STONES.fullmatch(demand.words) else "railed ore cart" if ON_THEM.fullmatch(demand.words) else ""
    if demand.kind != "thing" or demand.about or not name:
        return None
    import wished
    have = sum(one == name for one in wished.shapes_made(files, [area for area in areas if f"{area}.git" in files]))
    return (demands.THERE, "") if have >= demand.many else (demands.MISSING, f"{have} of {demand.many} there", True)


@shape("standing stone", "(?:(?:rough|old|ancient|mossy|tall|great|druid'?s?) )*(?:standing stones?|menhirs?|megaliths?|rune ?stones?)", (1.25, 0.6, 2.9), "stone", "moss", "runes", "structures", top=None, unit=1.1)
def standing_stone(b, w, d, h):
    """A slab as it came out of the ground, leaning a little: its runes stand on the two broad sides, and moss grows on its foot"""
    outline = [(-0.46, -0.06), (0.47, -0.06), (0.5, 0.2), (0.43, 0.52), (0.44, 0.75), (0.3, 0.93), (0.06, 1.0), (-0.2, 0.95), (-0.4, 0.8), (-0.44, 0.55), (-0.5, 0.28)]
    smaller = lambda much: [(x * w * much, (z - 0.45) * h * (1 - 0.35 * (1 - much)) + 0.45 * h) for x, z in outline]
    with b.put((0, 0, 0), (-2.5, 2, 0)):
        b.plate(smaller(1.0), 0.62 * d, b.plain, rim=b.plain)
        b.plate(smaller(0.9), 0.84 * d, b.main, rim=b.plain)
        b.plate(smaller(0.8), d, b.main, rim=b.plain)
    chance = random.Random(3)
    for n in range(9):
        a = 2 * math.pi * n / 9
        b.ball(chance.uniform(0.09, 0.17), b.trim, (0.5 * w * math.cos(a), 0.62 * d * math.sin(a), 0.0), tall=0.55, sides=7)


def sword(b, long, steel, grip, gold):
    """Its point looks up, its middle lies at the zero, its broad side to the room"""
    blade = 0.74 * long
    low = -0.5 * long + 0.24 * long
    b.plate([(-0.032, low), (0.032, low), (0.026, low + 0.86 * blade), (0, low + blade), (-0.026, low + 0.86 * blade)], 0.012, steel)
    b.plate([(-0.009, low), (0.009, low), (0.006, low + 0.7 * blade), (-0.006, low + 0.7 * blade)], 0.018, steel)
    b.block(0.24, 0.035, 0.032, gold, (0, 0, low - 0.03), edge=0.006)
    b.rod([(0, 0, low - 0.02), (0, 0, low - 0.17 * long)], 0.032, grip, sides=8)
    b.ball(0.032, gold, (0, 0, low - 0.19 * long), sides=8)


def axe(b, long, steel, grip, gold):
    b.rod([(0, 0, -0.5 * long), (0, 0, 0.5 * long)], 0.036, grip, sides=8)
    for side in (-1, 1):
        b.plate([(side * x, 0.5 * long - 0.17 + z) for x, z in ((0.0, -0.045), (0.07, -0.05), (0.2, -0.14), (0.235, 0.0), (0.2, 0.14), (0.07, 0.05), (0.0, 0.045))][::side], 0.022, steel)
    b.block(0.075, 0.06, 0.11, gold, (0, 0, 0.5 * long - 0.225), edge=0.006)
    b.cone((0, 0, 0.5 * long - 0.02), (0, 0, 0.5 * long + 0.08), 0.025, steel)


def on_a_plaque(b, w, d, h, weapon):
    """Two of them crossed on a small shield of wood, as high as eyes look"""
    wood, steel = b.plain, b.look("steel")
    middle, back = 0.8 * h, 0.5 * d
    shield = [(-0.2, 0.19), (-0.235, 0.02), (-0.17, -0.17), (0, -0.3), (0.17, -0.17), (0.235, 0.02), (0.2, 0.19), (0, 0.235)]
    b.plate(shield, 0.03, wood, (0, back - 0.018, middle))
    b.plate([(0.86 * x, 0.86 * z) for x, z in shield], 0.045, b.look("dark red leather"), (0, back - 0.026, middle))
    for side in (-1, 1):
        with b.put((0, back - (0.06 if side < 0 else 0.082), middle), (0, side * 42, 0)):
            weapon(b, 1.06 * w, steel, b.look("dark brown leather"), b.trim)
    b.ball(0.035, b.trim, (0, back - 0.1, middle), sides=10)


@shape("crossed swords", "crossed (?:swords|blades|weapons)|wall (?:swords?|weapons?)", (1.1, 0.16, 2.35), "dark oak", "brass", "", "furniture", top=None, solid=False)
def crossed_swords(b, w, d, h):
    on_a_plaque(b, w, d, h, sword)


@shape("crossed axes", "crossed (?:battle ?|war ?)?axes|wall axes?", (1.1, 0.16, 2.35), "dark oak", "brass", "", "furniture", top=None, solid=False)
def crossed_axes(b, w, d, h):
    on_a_plaque(b, w, d, h, axe)


GAUGE = 0.66  # how far the rails are from each other, against the width of the cart


def track(b, wide, long, wood, iron, z=0.0):
    """Two rails on their sleepers"""
    chance, many = random.Random(9), max(2, round(long / 0.62))
    for n in range(many):
        y = (n + 0.5) / many * long - long / 2
        b.block(1.55 * wide * chance.uniform(0.94, 1.05), 0.17, 0.075, wood, (chance.uniform(-0.03, 0.03), y, z), (0, 0, chance.uniform(-4, 4)), edge=0.008)
    for side in (-1, 1):
        x = side * wide / 2
        b.block(0.085, long, 0.014, iron, (x, 0, z + 0.07), edge=0.002)
        b.block(0.03, long, 0.05, iron, (x, 0, z + 0.08), edge=0.002)
        b.block(0.05, long, 0.02, iron, (x, 0, z + 0.125), edge=0.003)
    return z + 0.145


def hollow(b, w0, d0, w1, d1, low, top, look):
    """A box that is open above and gets wider there: boards outside and inside, and a floor"""
    for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        for side, less in ((1, 0.0), (-1, 0.045)):
            a, e = (w0 if sy else d0) / 2 - less, (w1 if sy else d1) / 2 - less
            at = lambda along, out, z: (along, sy * (out - less), z) if sy else (sx * (out - less), along, z)
            out0, out1 = (d0 if sy else w0) / 2, (d1 if sy else w1) / 2
            four = [at(-a, out0, low), at(a, out0, low), at(e, out1, top), at(-e, out1, top)]
            turned = (sy < 0 or sx > 0) == (side > 0)
            way = (side * sx, side * sy, -0.25 * side)
            uv = [(e - a, 0), (e + a, 0), (2 * e, top - low), (0, top - low)]
            pairs = list(zip(four, uv))
            b.quad(b.field(2 * e, top - low, look), [(spot, way, its) for spot, its in (pairs if turned else pairs[::-1])])
    b.block(w0, d0, 0.05, b.plain, (0, 0, low), edge=0)


def a_mine_cart(b, w, d, h, ore=False, z=0.0):
    """A box of boards that gets wider above, held by iron, on four small wheels. Its ore rises over the rim, with metal in it"""
    wood, iron, wheel = b.main, b.trim, 0.17
    low, top = 0.32 * h, 0.8 * h
    with b.put((0, 0, z)):
        for y in (-0.27 * d, 0.27 * d):
            b.rod([(-0.5 * GAUGE * w - 0.05, y, wheel), (0.5 * GAUGE * w + 0.05, y, wheel)], 0.05, iron, sides=8)
            for side in (-1, 1):
                x = side * GAUGE * w / 2
                b.turned([(0, -0.03), (wheel, -0.03), (wheel, 0.03), (0, 0.03)], iron, (x, y, wheel), (0, 90, 0), sides=14)
                b.turned([(0, 0), (wheel + 0.035, 0), (wheel + 0.035, 0.014), (0, 0.014)], iron, (x - side * 0.045, y, wheel), (0, 90, 0), sides=14)
        for side in (-1, 1):
            b.block(0.08, 0.82 * d, 0.1, b.plain, (side * 0.24 * w, 0, low - 0.09), edge=0.008)
            for y in (-0.27 * d, 0.27 * d):  # what holds the axle
                b.block(0.05, 0.1, low - 0.08 - wheel + 0.04, iron, (side * 0.24 * w, y, wheel - 0.04), edge=0.006)
        b.tapered((0.66 * w, 0.72 * d), (0.9 * w, 0.92 * d), top - low, wood, (0, 0, low), top=b.look("black wood"), bottom=b.plain) if ore else hollow(b, 0.66 * w, 0.72 * d, 0.9 * w, 0.92 * d, low, top, wood)
        rim = [(-0.46 * w, -0.47 * d, top), (0.46 * w, -0.47 * d, top), (0.46 * w, 0.47 * d, top), (-0.46 * w, 0.47 * d, top)]
        for start, end in zip(rim, rim[1:] + rim[:1]):
            b.beam(start, end, 0.07, 0.09, iron)
        for sx in (-1, 1):
            for y in (-0.3, 0.0, 0.3):
                b.beam((sx * 0.338 * w, 0.8 * y * d, low), (sx * 0.458 * w, y * d, top), 0.06, 0.025, iron)
            for x in (-0.3, 0.3):
                b.beam((0.75 * x * w, sx * 0.368 * d, low), (x * w, sx * 0.468 * d, top), 0.06, 0.025, iron)
            b.block(0.05, 0.1, 0.03, iron, (0, sx * 0.375 * d, low + 0.045), edge=0.006)  # the eye through which the ring goes
            b.ring(0.06, 0.018, iron, (0, sx * (0.375 * d + 0.03), low + 0.03), (60 * sx, 0, 0), many=10)
        if not ore:
            return
        chance, rock, gold = random.Random(12), b.look("dark stone"), b.look("gold")
        with b.rough(0.06, 0.25, 8):
            b.turned([(0.47 * w, top - 0.03), (0.38 * w, top + 0.1 * h), (0.2 * w, top + 0.18 * h), (0, top + 0.2 * h)], rock, sides=14, squash=0.98 * d / w, low=rock)
        for n in range(30):
            a, far = 2.4 * n, math.sqrt((n + 0.5) / 30)
            x, y = 0.4 * w * far * math.cos(a), 0.41 * d * far * math.sin(a)
            size = chance.uniform(0.07, 0.15)
            with b.put((x, y, top + 0.19 * h * (1 - far ** 2) + 0.01), (chance.uniform(-40, 40), chance.uniform(-40, 40), chance.uniform(0, 180))):
                b.ball(size, gold if n % 4 == 1 else b.look("gray stone") if n % 4 == 3 else rock, sides=6, tall=0.8)


@shape("rails", r"(?:(?:old|rusty|mine|ore|cart|iron|a piece of) )*(?:rails|tracks|railway)(?: for (?:a )?(?:mine )?carts?)?", (1.05, 4.0, 0.15), "old oak", "iron", "", "structures", top=None, solid=False, free=True)
def rails(b, w, d, h):
    track(b, 0.64 * w, d, b.main, b.trim)


@shape("mine cart", r"(?:mine|mining|coal|miner'?s?) ?(?:carts?|wagons?|trolleys?)", (1.1, 1.6, 1.15), "old oak", "iron", "planks", "tools", top=None)
def mine_cart(b, w, d, h):
    a_mine_cart(b, w, d, h)


@shape("ore cart", "ore carts?", (1.1, 1.6, 1.3), "old oak", "iron", "planks", "tools", top=None)
def ore_cart(b, w, d, h):
    a_mine_cart(b, w, d, h, ore=True)


@shape("railed ore cart", "railed ore carts?", (1.2, 4.4, 1.45), "old oak", "iron", "planks", "tools", top=None)
def railed_ore_cart(b, w, d, h):
    wide = 0.92 * w
    a_mine_cart(b, wide, 1.6, 0.9 * h, ore=True, z=track(b, GAUGE * wide, d, b.look("dark oak"), b.trim) - 0.008)
