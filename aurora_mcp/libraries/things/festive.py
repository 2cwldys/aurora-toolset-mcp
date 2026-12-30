"""More ready-made shapes, in the way of recipes.py: what a feast, a farm, a stage and a sick village need and the palette of the game doesn't have. A pumpkin, a scarecrow,
a maypole with its ribbons, a curtain, a wedding cake, a toy horse, bundles of herbs, a cross painted on a door, a winch with gears, a sledge and a wig on its stand."""
import math
import random

from recipes import shape


# ---- the farm ----
@shape("pumpkin", "pumpkins?|gourds?|squash(es)?|jack[- ]?o['’]?[- ]?lanterns?", (0.6, 0.6, 0.5), "orange wax", "dark green wax", "", "nature", top=None, unit=0.6)
def pumpkin(b, w, d, h):
    ribs, r, tall = 10, w / 2, h * 0.86
    dent = lambda x, y: 1 - 0.2 * (1 - abs(math.sin(ribs / 2 * math.atan2(y, x)))) ** 1.5 if x or y else 1.0
    profile = [(0.0, 0.07 * tall), (0.3 * r, 0.02 * tall), (0.62 * r, 0.03 * tall), (0.88 * r, 0.2 * tall), (r, 0.45 * tall), (0.94 * r, 0.68 * tall), (0.74 * r, 0.88 * tall), (0.42 * r, 0.99 * tall), (0.16 * r, 0.96 * tall), (0.0, 0.9 * tall)]
    with b.bent(lambda x, y, z: (x * dent(x, y), y * dent(x, y), z)):
        b.turned(profile, b.main, sides=ribs * 4, squash=d / w)
    stem = [(0, 0, 0.88 * tall), (0.02 * w, 0, tall * 1.02), (0.09 * w, 0.02 * w, h)]
    b.rod(stem, 0.1 * w, b.trim, sides=6)
    for n in range(5):  # where the stem spreads out
        a = 2 * math.pi * n / 5
        b.rod([(0, 0, tall * 0.985), (0.13 * w * math.cos(a), 0.13 * w * math.sin(a), tall * 0.985)], 0.045 * w, b.trim, sides=4)


@shape("scarecrow", "scare ?crows?|straw (men|man)", (1.6, 0.5, 2.1), "old brown cloth", "straw", "", "nature", top=None)
def scarecrow(b, w, d, h):
    wood, sack, straw, chance = b.look("old oak"), b.look("beige linen"), b.look("straw"), random.Random(4)
    arms, neck, waist = 0.68 * h, 0.76 * h, 0.42 * h
    b.rod([(0, 0.03, -0.05), (0, 0.03, 0.9 * h)], 0.075, wood, sides=7)
    b.rod([(-w * 0.5, 0.02, arms), (w * 0.5, 0.02, arms)], 0.06, wood, sides=7)
    with b.rough(0.02, 0.22, 3):  # the shirt, stuffed with straw
        b.turned([(0.15, waist - 0.1), (0.2, waist), (0.17, waist + 0.12), (0.21, arms - 0.12), (0.2, arms + 0.03), (0.07, neck)], b.main, sides=12, squash=0.66)
        for s in (-1, 1):
            with b.put((s * 0.12, 0.01, arms), axes=b.towards((s, 0, -0.06))):
                b.turned([(0.085, 0), (0.1, 0.1), (0.075, w * 0.22), (0.095, w * 0.3)], b.main, sides=9)
    b.ring(0.185, 0.03, b.look("canvas"), (0, 0, waist + 0.06), many=12, sides=5)
    for s in (-1, 1):  # straw comes out of the sleeves and of the hem
        for n in range(9):
            a, long = 2 * math.pi * n / 9, chance.uniform(0.12, 0.22)
            start = (s * (0.1 + w * 0.29), 0.01 + 0.04 * math.cos(a), arms - 0.02 + 0.04 * math.sin(a))
            b.rod([start, (start[0] + s * long, start[1] + 0.09 * math.cos(a), start[2] - 0.05 + 0.08 * math.sin(a))], 0.014, straw, sides=3)
    for n in range(16):
        a, long = 2 * math.pi * n / 16, chance.uniform(0.12, 0.26)
        b.rod([(0.13 * math.cos(a), 0.09 * math.sin(a), waist - 0.07), (0.2 * math.cos(a), 0.14 * math.sin(a), waist - 0.07 - long)], 0.016, straw, sides=3)
    face = neck + 0.13
    with b.rough(0.012, 0.15, 5):
        b.ball(0.135, sack, (0, 0, face), tall=1.12, sides=12)
    b.ring(0.07, 0.025, b.look("canvas"), (0, 0, neck + 0.0), many=10, sides=5)
    for s in (-1, 1):
        b.ball(0.02, b.look("jet"), (s * 0.05, -0.122, face + 0.03), sides=6)
    b.rod([(-0.06, -0.118, face - 0.045), (-0.02, -0.132, face - 0.06), (0.02, -0.132, face - 0.06), (0.06, -0.118, face - 0.045)], 0.009, b.look("jet"), sides=4)
    hat = face + 0.075
    b.turned([(0.115, 0.012), (0.27, -0.02), (0.275, -0.008), (0.13, 0.03), (0.115, 0.07), (0.07, 0.19), (0.0, 0.21)], b.trim, (0, 0, hat), sides=14)


# ---- the feast ----
@shape("maypole", "may ?poles?|ribbon poles?|(poles?|posts?) with (\\w+ )?(\\w+ )?ribbons?|festival poles?", (3.0, 3.0, 4.6), "pine", "green leaves", "", "structures", top=None)  # the ribbons hang above every step, so only the pole is in the way
def maypole(b, w, d, h):
    colors = [b.trim, *(b.look(one.name) for one in b.others)] if b.trim.stuff.kind == "cloth" else [b.look(f"{color} cloth") for color in ("red", "yellow", "blue", "green", "white", "orange")]
    b.turned([(0.16, 0), (0.17, 0.06), (0.09, 0.12), (0.075, 0.3 * h), (0.055, 0.97 * h), (0, 0.985 * h)], b.main, sides=10)
    leaves = b.look("green grass")
    for z, r in ((0.93 * h, 0.3), (0.82 * h, 0.2)):
        with b.rough(0.03, 0.14, 2):
            b.ring(r, 0.1, leaves, (0, 0, z), many=18, sides=6)
        for way in ((r, 0), (0, r)):  # two sticks through the pole hold the wreath
            b.rod([(-way[0], -way[1], z), (way[0], way[1], z)], 0.03, b.main, sides=5)
        for n in range(8):
            a = 2 * math.pi * (n + 0.5) / 8
            b.ball(0.035, colors[n % len(colors)], (r * 1.12 * math.cos(a), r * 1.12 * math.sin(a), z + 0.03), sides=6)
    many, wide = 12, 0.13
    for n in range(many):  # each hangs in a bow from the wreath to where a dancer would hold it
        a, look = 2 * math.pi * n / many, colors[n % len(colors)]
        out, side = (math.cos(a), math.sin(a)), (-math.sin(a) * wide / 2, math.cos(a) * wide / 2)
        path = [(0.3 + (w / 2 - 0.3) * t, 0.925 * h + (1.15 - 0.925 * h) * t - 0.42 * math.sin(math.pi * t)) for t in (k / 7 for k in range(8))]
        for (r1, z1), (r2, z2) in zip(path, path[1:]):
            long, low = math.dist((r1, z1), (r2, z2)), ((r1, z1), (r2, z2))
            across = (z1 - z2) / long, (r2 - r1) / long  # the way its upper side looks: outwards and up
            for s in (1, -1):
                four = [(r * out[0] + k * side[0], r * out[1] + k * side[1], z) for (r, z), k in ((low[0], -s), (low[0], s), (low[1], s), (low[1], -s))]
                b.quad(b.field(wide, long, look), [(p, (-s * -across[0] * out[0], -s * -across[0] * out[1], s * across[1]), uv) for p, uv in zip(four, ((0, 0), (wide, 0), (wide, long), (0, long)))])


@shape("cake", "(?:wedding |birthday |feast )?cakes?|(?:tall|tiered|layer) cakes?", (0.6, 0.6, 0.75), "white wax", "pink wax", "", "vessels", top=None, solid=False)
def cake(b, w, d, h):
    b.turned([(0.42 * w, 0), (0.5 * w, 0.02 * h), (0.5 * w, 0.04 * h), (0, 0.04 * h)], b.look("silver"), sides=20)
    z, tiers = 0.04 * h, ((0.44, 0.3), (0.31, 0.27), (0.18, 0.22))
    for n, (r, tall) in enumerate(tiers):
        r, tall = r * w, tall * h
        b.turned([(r, 0), (r, tall * 0.9), (r * 0.95, tall), (0, tall)], b.main, (0, 0, z), sides=20)
        many = max(6, round(2 * math.pi * r / (0.15 * w)))
        for k in range(many):  # cream around the foot, and what runs down from the edge
            a = 2 * math.pi * k / many
            b.ball(0.04 * w, b.trim if k % 2 else b.main, (r * math.cos(a), r * math.sin(a), z + 0.02 * h), sides=5)
            b.ball(0.03 * w, b.trim, (r * 0.96 * math.cos(a), r * 0.96 * math.sin(a), z + tall), sides=5)
        z += tall
    for k in range(6):  # a flower on top
        a = 2 * math.pi * k / 6
        b.ball(0.035 * w, b.look("red wax"), (0.045 * w * math.cos(a), 0.045 * w * math.sin(a), z + 0.03 * h), sides=6)
    b.ball(0.035 * w, b.look("yellow wax"), (0, 0, z + 0.05 * h), sides=6)


@shape("flower arch", "(?:rose|flower|floral|wedding|ivy|vine|blossom) ?(?:arch(es)?|arbou?rs?|bowers?|trellis(es)?)|pergolas?|arch(es)? (?:of|with|covered in|full of) (?:\\w+ )?(?:roses|flowers|vines|ivy|blossoms|leaves)", (2.7, 0.7, 2.9), "white pine", "red wax", "", "structures", top=None)
def flower_arch(b, w, d, h):
    r, leaves, chance = w / 2 - 0.12, b.look("green leaves"), random.Random(7)
    spring = h - 0.12 - r
    path = [(-r, 0.0), (-r, spring * 0.5), (-r, spring), *((-r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / 12 for k in range(1, 12))), (r, spring), (r, spring * 0.5), (r, 0.0)]
    for y in (-d / 2 + 0.05, d / 2 - 0.05):  # two bows of wood, and what joins them
        b.rod([(x, y, z) for x, z in path], 0.075, b.main, sides=6)
    for k in range(9):
        for x in (-r, r):
            b.rod([(x, -d / 2 + 0.05, spring * (k + 0.5) / 9), (x, d / 2 - 0.05, spring * (k + 0.5) / 9)], 0.035, b.main, sides=4)
    for k in range(1, 12):
        a = math.pi * k / 12
        b.rod([(-r * math.cos(a), -d / 2 + 0.05, spring + r * math.sin(a)), (-r * math.cos(a), d / 2 - 0.05, spring + r * math.sin(a))], 0.035, b.main, sides=4)
    dense = [one for k in range(len(path) - 1) for one in (path[k], tuple((a + b_) / 2 for a, b_ in zip(path[k], path[k + 1])))] + [path[-1]]
    with b.rough(0.1, 0.13, 6):  # the green that has grown over it, denser at the foot and over the top
        for y, thick in ((-d / 2 + 0.08, 0.27), (0.0, 0.24), (d / 2 - 0.08, 0.27)):
            b.rod([(x, y, z) for x, z in dense], thick, leaves, sides=8)
        for x in (-r, r):
            b.ball(0.26, leaves, (x, 0, 0.12), tall=0.8, sides=9)
    petals = [b.trim, b.trim, b.look("pink wax"), b.look("white wax")]
    lengths = [0.0]
    for one, two in zip(path, path[1:]):
        lengths.append(lengths[-1] + math.dist(one, two))
    many = 44
    for n in range(many):  # the roses sit where one sees them: before, behind and on the outside
        at = lengths[-1] * (n + chance.uniform(0.2, 0.8)) / many
        k = max(i for i, long in enumerate(lengths[:-1]) if long <= at)
        t = (at - lengths[k]) / (lengths[k + 1] - lengths[k])
        x, z = (path[k][i] + (path[k + 1][i] - path[k][i]) * t for i in (0, 1))
        side, out, size = (-1, 1)[n % 2], chance.uniform(-0.07, 0.12), chance.uniform(0.065, 0.1)
        up = (x / r, max(0.0, z - spring) / r) if z > spring else (math.copysign(1, x), 0.0)
        with b.put((x + up[0] * out, side * (d / 2 + 0.03), max(0.1, z + up[1] * out)), axes=b.towards((up[0] * out * 4, side, up[1] * out * 4 + 0.25))):  # an open cup of petals, and the bud in it
            look = petals[chance.randrange(4)]
            b.turned([(0.2 * size, -0.3 * size), (0.75 * size, 0.0), (size, 0.45 * size), (0.86 * size, 0.55 * size), (0.55 * size, 0.2 * size)], look, sides=7)
            b.turned([(0.5 * size, 0.1 * size), (0.52 * size, 0.6 * size), (0.2 * size, 0.78 * size), (0.0, 0.7 * size)], look, sides=6)


@shape("toy horse", "(?:wooden |carved |painted )?(?:toys?|toy horses?|rocking horses?|hobby horses?)|horse on wheels", (0.2, 0.42, 0.42), "pine", "red", "", "tools", top=None, solid=False)
def toy_horse(b, w, d, h):
    body, look = 0.5 * h, b.main
    b.block(w * 0.62, d * 0.86, 0.035 * h, b.look("oak"), (0, 0, 0.13 * h), edge=0.004)
    for x in (-1, 1):
        for y in (-1, 1):
            with b.put((x * w * 0.37, y * d * 0.3, 0.12 * h), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
                b.turned([(0.0, -0.012), (0.11 * h, -0.012), (0.12 * h, 0), (0.11 * h, 0.012), (0.0, 0.012)], b.look("red wood"), sides=12, smooth=False)
            b.rod([(x * w * 0.17, y * d * 0.24, 0.16 * h), (x * w * 0.15, y * d * 0.2, body)], 0.06 * h, look, sides=7)
    with b.put((0, d * 0.27, body + 0.02 * h), axes=b.towards((0, -1, 0))):
        b.turned([(0, 0), (0.1 * h, 0.03 * d), (0.13 * h, 0.14 * d), (0.115 * h, 0.3 * d), (0.13 * h, 0.44 * d), (0.09 * h, 0.54 * d), (0, 0.57 * d)], look, sides=10)
    b.rod([(0, -d * 0.2, body + 0.04 * h), (0, -d * 0.29, body + 0.26 * h), (0, -d * 0.31, body + 0.33 * h)], 0.15 * h, look, sides=8)
    with b.put((0, -d * 0.27, body + 0.38 * h), axes=b.towards((0, -1, -0.5))):
        b.turned([(0, -0.03 * d), (0.075 * h, 0), (0.08 * h, 0.07 * d), (0.05 * h, 0.19 * d), (0.055 * h, 0.23 * d), (0, 0.255 * d)], look, sides=9)
    dark = b.look("dark brown wool")
    for s in (-1, 1):
        b.cone((s * 0.035 * h, -d * 0.25, body + 0.43 * h), (s * 0.045 * h, -d * 0.24, body + 0.52 * h), 0.022 * h, look, 5)
        b.ball(0.012 * h, b.look("jet"), (s * 0.07 * h, -d * 0.33, body + 0.385 * h), sides=6)
    b.rod([(0, -d * 0.24, body + 0.46 * h), (0, -d * 0.18, body + 0.3 * h), (0, -d * 0.12, body + 0.14 * h)], 0.055 * h, dark, sides=5)
    b.rod([(0, d * 0.28, body + 0.08 * h), (0, d * 0.38, body), (0, d * 0.4, body - 0.2 * h)], 0.05 * h, dark, sides=5)
    b.block(0.27 * h, 0.2 * d, 0.03 * h, b.look("red cloth"), (0, 0.02 * d, body + 0.135 * h), edge=0.004)


# ---- the stage ----
@shape("torn curtain", "(?:torn|tattered|ragged|shredded|moth[- ]eaten|ripped) (?:curtains?|drapes|draperies)", (3.6, 0.3, 3.0), "old dark red velvet", "gold", "", "signs", top=None, free=True)
def torn_curtain(b, w, d, h):
    curtain(b, w, d, h, torn=0.34)


@shape("painted scenery", "(?:painted|stage|wooden) (?:forests?|woods?|trees?|scener(y|ies)|landscapes?|backdrops?)|backdrops?|stage ?sets?|scenery", (4.2, 0.9, 3.0), "pine", "green wool", "", "signs", top=None)
def painted_scenery(b, w, d, h):
    """Flat trees sawn from boards, one behind the other, each with a prop at its back, as a stage has them"""
    greens = [b.look("dark green linen"), b.look("green linen"), b.look("olive linen")]
    trunk, chance = b.look("brown linen"), random.Random(5)
    for row, (many, y, tall) in enumerate(((4, d / 2 - 0.12, 1.0), (3, -d / 2 + 0.12, 0.78))):
        b.block(w * (0.98 if row == 0 else 0.86), 0.09, 0.07, b.main, (0, y + 0.05, 0), edge=0.006)
        for n in range(many):
            x = w * (0.94 if row == 0 else 0.82) * ((n + 0.5) / many - 0.5)
            top, broad, look = h * tall * chance.uniform(0.86, 1.0), w * 0.94 / many * chance.uniform(1.0, 1.18), greens[(n + row) % 3]
            b.block(0.13 * broad, 0.025, 0.24 * top, trunk, (x, y, 0), edge=0.002)
            low, steps = 0.18 * top, 4
            outline = []
            for side in (1, -1):  # a fir: four skirts, each smaller than the one below it
                edge = []
                for k in range(steps):
                    z, wide = low + (top - low) * k / steps, broad / 2 * (1 - k / (steps + 0.6))
                    edge += [(side * wide, z), (side * wide * 0.52, low + (top - low) * (k + 0.92) / steps)]
                outline += edge[:-1] + [(0.0, top)] if side == 1 else [*reversed(edge[:-1])]
            b.plate(outline, 0.03, look, (x, y, 0))
            b.rod([(x, y + 0.03, 0.62 * top), (x, y + (0.42 if row == 0 else 0.3), 0.03)], 0.045, b.main, sides=4)


@shape("curtain", "(?:stage |theater |theatre |heavy )?(?:curtains?|drapes|draperies)", (3.6, 0.3, 3.0), "dark red velvet", "gold", "", "signs", top=None, free=True)
def curtain(b, w, d, h, torn=0.0):
    """torn: how much of its height is gone in the worst places"""
    wood, chance = b.look("dark oak"), random.Random(b.seed)
    for s in (-1, 1):
        b.turned([(0.13, 0), (0.14, 0.05), (0.06, 0.1), (0.045, 0.2), (0.045, h * 0.97), (0.065, h * 0.98), (0.0, h)], wood, (s * w / 2, 0, 0), sides=10)
    b.rod([(-w / 2, 0, h * 0.95), (w / 2, 0, h * 0.95)], 0.05, b.trim, sides=8)
    half, gap = w * 0.44, w * 0.06
    for s in (-1, 1):
        ends = [chance.choice((0.1, 0.35, 0.8, 1.0)) * torn * h for _ in range(17)]
        b.cloth(half, h * 0.93 - 0.05, b.main, (s * (gap / 2 + half / 2), 0, h * 0.94), end=lambda x, ends=ends: ends[round((x + 1) * 8)], sway=0.085, many=16)
        for n in range(7):
            b.ring(0.045, 0.012, b.trim, (s * (gap / 2 + half * (n + 0.5) / 7), 0, h * 0.95), (0, 90, 0), many=10, sides=4)


@shape("wig", "wigs?|hair ?pieces?|toupees?", (0.3, 0.3, 0.5), "gray wool", "oak", "", "tools", top=None, solid=False)
def wig(b, w, d, h):
    b.turned([(0.4 * w, 0), (0.42 * w, 0.05 * h), (0.1 * w, 0.1 * h), (0.09 * w, 0.4 * h)], b.trim, sides=12)
    b.ball(0.3 * w, b.look("pine"), (0, 0, 0.62 * h), tall=1.2, sides=12)
    with b.rough(0.012, 0.06, 6):
        b.ball(0.37 * w, b.main, (0, 0.03 * w, 0.68 * h), tall=1.22, sides=14, part=(0.42, 1.0))
        for s in (-1, 1):
            for n in range(3):  # its rolls at the sides
                with b.put((s * 0.34 * w, (0.1 * n - 0.06) * w, (0.62 - 0.11 * n) * h), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0))):
                    b.turned([(0, -0.16 * w), (0.085 * w, -0.13 * w), (0.09 * w, 0.13 * w), (0, 0.16 * w)], b.main, sides=8)
        b.rod([(0, 0.34 * w, 0.72 * h), (0, 0.44 * w, 0.5 * h), (0, 0.4 * w, 0.26 * h)], 0.15 * w, b.main, sides=7)


def gear(b, radius, thick, teeth, look):
    """A cogwheel that lies in x and y, its middle at 0, 0, 0"""
    rim, step = [], 2 * math.pi / teeth
    for n in range(teeth):
        for off, r in ((-0.3, 0.86), (-0.16, 1.0), (0.16, 1.0), (0.3, 0.86)):
            rim.append((radius * r * math.cos(step * (n + off)), radius * r * math.sin(step * (n + off))))
    with b.put((0, 0, 0), (90, 0, 0)):  # plates stand upright by themselves
        b.plate(rim, thick, look, rim=look)
    b.turned([(0.0, -thick * 1.1), (0.2 * radius, -thick * 1.1), (0.2 * radius, thick * 1.1), (0.0, thick * 1.1)], b.look("black metal"), sides=10, smooth=False)


@shape("winch", "winch(es)?|windlass(es)?|(stage |strange |old |gear |dwarven )?(machines?|machinery|contraptions?|gearworks?|clockworks?)|cog ?wheels?|gears?", (1.7, 1.1, 1.7), "oak", "bronze", "", "tools", top=None)
def winch(b, w, d, h):
    high, wood = 0.6 * h, b.plain
    for s in (-1, 1):
        x = s * w * 0.34
        b.block(0.12, d, 0.11, wood, (x, 0, 0), without=("bottom",))
        for y in (-1, 1):
            b.beam((x, y * d * 0.42, 0.08), (x, y * 0.035, high + 0.14), 0.1, look=wood)
    b.rod([(-w * 0.5, 0, high), (w * 0.5, 0, high)], 0.07, b.look("black metal"), sides=8)
    with b.put((0, 0, high), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):  # the drum with its rope
        b.turned([(0.16, -w * 0.28), (0.24, -w * 0.28), (0.24, -w * 0.25), (0.14, -w * 0.25), (0.14, w * 0.25), (0.24, w * 0.25), (0.24, w * 0.28), (0.16, w * 0.28)], b.main, sides=14, low=wood, high=wood)
    for n in range(13):
        b.ring(0.165, 0.04, b.look("burlap"), (-w * 0.2 + n * 0.037, 0, high), (0, 90, 0), many=14, sides=5)
    b.rod([(-w * 0.2, -0.165, high), (-w * 0.2, -0.165, 0.04), (-w * 0.12, -0.3, 0.02), (w * 0.04, -0.33, 0.02)], 0.035, b.look("burlap"), sides=5)
    for x, y, z, r, teeth in ((w * 0.43, 0, high, 0.36 * h, 18), (w * 0.43, -0.36 * h - 0.13 * h, high - 0.1 * h, 0.17 * h, 9)):
        with b.put((x, y, z), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
            gear(b, r, 0.06, teeth, b.trim)
    b.rod([(w * 0.3, -0.49 * h, high - 0.1 * h), (w * 0.5, -0.49 * h, high - 0.1 * h)], 0.05, b.look("black metal"), sides=7)
    b.block(0.1, 0.1, high - 0.1 * h, wood, (w * 0.32, -0.49 * h, 0), without=("bottom",))
    b.rod([(-w * 0.5, 0, high), (-w * 0.5, -0.05, high + 0.34), (-w * 0.62, -0.05, high + 0.34)], 0.045, b.look("black metal"), sides=6)  # the crank


# ---- the sick village, the snow ----
@shape("herbs", "(?:(?:bundles?|bunch(es)?) of )?(?:dried |fresh |hanging |healing |medicinal )?herbs|herb (?:bundles?|racks?)", (1.4, 0.3, 1.7), "green grass", "oak", "", "nature", top=None, solid=False)
def herbs(b, w, d, h):
    chance = random.Random(9)
    for s in (-1, 1):
        for y in (-1, 1):
            b.rod([(s * w * 0.46, y * d * 0.5, 0), (s * w * 0.46, -y * 0.03, h)], 0.045, b.trim, sides=6)
    b.rod([(-w * 0.5, 0, h * 0.95), (w * 0.5, 0, h * 0.95)], 0.045, b.trim, sides=6)
    many = max(4, round(w / 0.22))
    for n in range(many):  # each hangs with its heads down
        x, long = w * 0.8 * ((n + 0.5) / many - 0.5), chance.uniform(0.34, 0.52)
        look = b.look(("green grass", "dark green grass", "straw", "olive grass", "purple grass")[n % 5]) if b.main.stuff.name == "green grass" else b.main
        top = h * 0.95 - 0.06
        b.rod([(x, 0, h * 0.95), (x, 0, top - 0.08)], 0.012, b.look("canvas"), sides=4)
        with b.rough(0.018, 0.07, n):
            b.turned([(0.0, -long), (0.05, -long * 0.94), (0.085, -long * 0.7), (0.06, -long * 0.38), (0.022, -0.1), (0.035, 0.0), (0, 0.02)], look, (x, 0, top - 0.03), sides=8)
        b.ring(0.026, 0.014, b.look("canvas"), (x, 0, top - 0.125), many=8, sides=4)


@shape("painted cross", "(?:(?:red|white|black|yellow|painted|chalk|plague|bloody) )cross(es)?|(?:cross(es)?) (?:painted )?on (?:the |its |their |each |every |a )?doors?", (0.8, 0.04, 1.0), "red", "", "", "signs", top=None, solid=False)
def painted_cross(b, w, d, h):
    t, chance = 0.075 * w, random.Random(5)
    ragged = lambda long: [(-t * chance.uniform(0.8, 1.1), -long / 2), (t * chance.uniform(0.8, 1.1), -long / 2 - 0.02), (t * 1.15, -long * 0.2), (t * 0.95, long * 0.15), (t * chance.uniform(0.7, 1.1), long / 2), (-t * 0.8, long / 2 + 0.015),
                           (-t * 1.1, long * 0.2), (-t * 0.9, -long * 0.25)]
    for turn, y in ((35, 0.0), (-37, 0.004)):
        with b.put((0, y - d / 4, h / 2), (0, turn, 0)):
            b.plate(ragged(math.hypot(w * 0.8, h * 0.85)), d / 2, b.main, rim=b.plain)
    for x, long in ((-0.2, 0.16), (0.24, 0.22), (0.02, 0.12)):  # where it ran down
        b.block(0.018 * w + 0.008, d / 2, long * h, b.plain, (x * w, -d / 4, h * 0.5 - abs(x) * h * 1.0 - long * h * 0.9), edge=0)


@shape("sledge", "sled(ge)?s?|sleighs?|toboggans?", (0.9, 2.1, 0.75), "oak", "iron", "planks", "tools", top=0.55)
def sledge(b, w, d, h):
    deck = 0.42 * h
    for s in (-1, 1):
        x = s * w * 0.42
        front = [(x, -d * 0.5 + r[0], r[1]) for r in ((0.13, 0.86 * h), (0.02, 0.72 * h), (0.0, 0.5 * h), (0.09, 0.2 * h), (0.26, 0.05 * h))]
        path = [*front, (x, d * 0.5, 0.04 * h)]
        b.rod(path, 0.075, b.plain, sides=6)
        b.rod([(p[0], p[1], p[2] - 0.034) for p in path[3:]], 0.03, b.trim, sides=5)
        for y in (-0.16, 0.12, 0.4):
            b.block(0.06, 0.06, deck - 0.03, b.plain, (x, y * d, 0.05), without=("bottom", "top"))
        b.rod([(x, -d * 0.2, deck + 0.22), (x, d * 0.46, deck + 0.22)], 0.045, b.plain, sides=6)
        for y in (-0.18, 0.12, 0.44):
            b.rod([(x, y * d, deck), (x, y * d, deck + 0.22)], 0.04, b.plain, sides=5)
    b.block(w * 0.95, d * 0.74, 0.045, b.main, (0, d * 0.11, deck - 0.02), edge=0.005)
    b.rod([(-w * 0.42, -d * 0.5 + 0.13, 0.84 * h), (w * 0.42, -d * 0.5 + 0.13, 0.84 * h)], 0.05, b.plain, sides=6)
    b.rod([(-w * 0.3, -d * 0.5 + 0.1, 0.84 * h), (-0.05, -d * 0.66, 0.3 * h), (0.05, -d * 0.68, 0.28 * h), (w * 0.3, -d * 0.5 + 0.1, 0.84 * h)], 0.02, b.look("burlap"), sides=4)


# ---- what lies on a table where somebody plays, and where sailors and thieves sleep ----
@shape("coin stacks", "(?:(?:stacks?|handfuls?|a few|some|little piles?) (?:of )?)(?:gold(?:en)? |silver |copper |stolen )?coins|coin stacks?|counted (?:coins|money)", (0.34, 0.26, 0.09), "gold", "silver", "", "vessels", top=None, solid=False)
def coin_stacks(b, w, d, h):
    chance, r, thick = random.Random(7), 0.021, 0.008

    def coin(x, y, z, look, lean=(0, 0, 0)):
        b.turned([(r * 0.92, 0), (r, thick * 0.2), (r, thick * 0.75), (r * 0.86, thick * 0.95), (r * 0.8, thick * 0.8), (0, thick * 0.8)], look, (x, y, z), lean, sides=9)
    spots = [(-0.3, -0.18), (-0.12, 0.2), (0.06, -0.1), (0.24, 0.14), (0.34, -0.22), (-0.36, 0.24), (0.1, 0.34)]
    for n, (u, v) in enumerate(spots):  # each a little crooked, as somebody counts them
        x, y, many = u * w, v * d, max(2, int(h / thick * (1.0, 0.75, 0.55, 0.85, 0.35, 0.3, 0.45)[n]))
        look, rim = b.trim if n in (3, 5) else b.main, []
        for k in range(many - 1):  # one body with a groove between two coins
            rim += [(r * 0.88, k * thick), (r, k * thick + thick * 0.3), (r, k * thick + thick * 0.8)]
        b.turned(rim + [(0, (many - 1) * thick)], look, (x, y, 0), sides=9)
        coin(x + chance.uniform(-0.004, 0.004), y + chance.uniform(-0.004, 0.004), (many - 1) * thick, look)
    for n in range(9):  # and some that lie around them
        a = 2 * math.pi * n / 9 + chance.uniform(-0.2, 0.2)
        coin(0.46 * w * math.cos(a), 0.46 * d * math.sin(a), 0, b.trim if n % 4 == 1 else b.main)


@shape("playing cards", "(?:playing |tarot |marked )?cards|(?:decks?|packs?|games?) of cards|card ?games?", (0.56, 0.44, 0.03), "white wax", "dark red wool", "", "vessels", top=None, solid=False)
def playing_cards(b, w, d, h):
    long, wide, thin = 0.105, 0.07, 0.0025
    red, black, chance = b.look("red paint"), b.look("jet"), random.Random(3)

    def laid(look, spots, z):  # flat, seen from above
        left, low = min(x for x, _ in spots), min(y for _, y in spots)
        b.quad(b.field(max(x for x, _ in spots) - left, max(y for _, y in spots) - low, look), [((x, y, z), (0, 0, 1), (x - left, y - low)) for x, y in spots])

    def card(x, y, z, turn, shown=None):
        a = math.radians(turn)
        at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
        b.block(wide, long, thin, b.main, (x, y, z), (0, 0, turn), edge=0)
        top = z + thin + 0.0006
        if shown is None:  # its back, with a white rim
            laid(b.trim, [at(p * wide * 0.42, q * long * 0.44) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], top)
            return
        look, many = (red, black)[shown % 2], 1 + shown % 4
        for k in range(many):
            u, v = (0, 0) if many == 1 else ((-1) ** k * wide * 0.17, (k - (many - 1) / 2) * long * 0.24)
            size = 0.017 if many == 1 else 0.011
            laid(look, [at(u + p * size, v + q * size * 1.35) for p, q in ((0, -1), (1, 0), (0, 1), (-1, 0))], top)
    for k in range(8):  # what is left of the deck, a little crooked
        card(chance.uniform(-0.002, 0.002), chance.uniform(-0.002, 0.002), k * thin, chance.uniform(-3, 3))
    card(0.1, 0.01, 0, 12, 2)
    card(0.125, 0.03, thin, 34, 5)
    for n, (u, v) in enumerate(((-0.36, -0.3), (0.34, 0.32), (0.3, -0.34), (-0.34, 0.3))):  # a hand of each who plays, spread out
        way = math.degrees(math.atan2(v * d, u * w)) - 90
        for k in range(4):
            lean = (k - 1.5) * 15
            a = math.radians(way + lean + 90)
            card(u * w * 0.8 + 0.055 * math.cos(a), v * d * 0.8 + 0.055 * math.sin(a), k * thin, way + lean, None if n != 1 else k + 3)


@shape("dice", "dice|die|dice ?cups?|games? of dice", (0.3, 0.22, 0.12), "white wax", "brown leather", "", "vessels", top=None, solid=False)
def dice(b, w, d, h):
    side, black = 0.034, b.look("jet")
    b.turned([(0.034, 0), (0.036, 0.004), (0.043, 0.11), (0.036, 0.11), (0.03, 0.012), (0, 0.012)], b.trim, (-0.28 * w, 0.12 * d, 0), sides=12)
    pips = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
    for (u, v), turn, shown in (((0.06, -0.2), 20, 6), ((0.3, 0.1), 61, 5), ((0.12, 0.3), -14, 3)):
        with b.put((u * w, v * d, 0), (0, 0, turn)):
            b.block(side, side, side, b.main, edge=0.003)
            half = side / 2 - 0.0016  # they sit in it, and don't stand on it
            for faces, number in ((lambda p, q: (p, q, side - 0.0016), shown), (lambda p, q: (p, -half, side / 2 + q), 7 - shown if shown != 3 else 2), (lambda p, q: (half, p, side / 2 + q), 1 if shown != 6 else 4)):
                for p, q in pips[number]:
                    b.ball(0.0034, black, faces(p * side * 0.27, q * side * 0.27), sides=5)


@shape("hammock", "(?:hanging |canvas |sailors?['’]? )?hammocks?", (2.9, 0.95, 1.5), "beige linen", "old oak", "", "furniture", top=None)
def hammock(b, w, d, h):
    rope, x = b.look("canvas"), w / 2 - 0.1
    for s in (-1, 1):  # two posts, each on a cross of beams and with a strut
        b.beam((s * x, 0, 0), (s * x, 0, h), 0.11, 0.11, b.trim)
        b.beam((s * x, -d * 0.42, 0.05), (s * x, d * 0.42, 0.05), 0.1, 0.1, b.trim)
        b.beam((s * (x - 0.42), 0, 0.05), (s * x, 0, 0.62), 0.07, 0.07, b.trim)
        b.ring(0.075, 0.022, rope, (s * x, 0, h - 0.17), many=10, sides=5)
    ends, low, high, many, across = w / 2 - 0.55, 0.52, h - 0.34, 14, 8
    sag = lambda t: low + (high - low) * abs(t) ** 2.1
    broad = lambda t: d * (0.46 - 0.3 * abs(t) ** 3)

    def spot(t, v):  # the cloth hangs through, and its rims stand up around who lies in it
        return (t * ends, v * broad(t), sag(t) + 0.2 * v * v * (1 - 0.55 * abs(t)))
    field = b.field(2 * ends, d, b.main)
    for i in range(many):
        for k in range(across):
            t1, t2, v1, v2 = (-1 + 2 * i / many), (-1 + 2 * (i + 1) / many), (-1 + 2 * k / across), (-1 + 2 * (k + 1) / across)
            four = [spot(t1, v1), spot(t2, v1), spot(t2, v2), spot(t1, v2)]
            uv = [((t + 1) * ends, (v + 1) * d / 2) for t, v in ((t1, v1), (t2, v1), (t2, v2), (t1, v2))]
            e1, e2 = [four[1][n] - four[0][n] for n in range(3)], [four[3][n] - four[0][n] for n in range(3)]
            up = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            size = math.hypot(*up) or 1
            up = tuple(value / size for value in up)
            b.quad(field, [(p, up, c) for p, c in zip(four, uv)])
            b.quad(field, [((p[0], p[1], p[2] - 0.012), tuple(-value for value in up), c) for p, c in reversed([*zip(four, uv)])])
    for s in (-1, 1):  # the cords that hold it
        for k in range(5):
            b.rod([(s * x, 0, h - 0.17), spot(s, -1 + k / 2)], 0.012, rope, sides=4)
    with b.rough(0.015, 0.2, 2):  # a pillow and a blanket that somebody has thrown off
        b.ball(0.16, b.look("white wool"), (-ends * 0.56, 0, sag(0.56) + 0.09), tall=0.45, sides=10)
        b.ball(0.24, b.look("dark green wool"), (ends * 0.45, 0.02, sag(0.45) + 0.06), tall=0.32, sides=10)
