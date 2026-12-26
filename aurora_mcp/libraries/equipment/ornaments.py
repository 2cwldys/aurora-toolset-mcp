"""What a single piece of an outfit can have that a whole suit has not: claws on the gauntlets, spurs on the boots, small wings at the ankles, bottles on the belt. On the body they sit on the piece of the armor that one
sees in its place, and in the inventory on the thing itself. And the things that are nothing but a picture there: gauntlets as they lie, rings and amulets.
One more is an entry in one of the tables, with a maker that gives [(Grids, Relief, what shines)] as those of armorforms.py do. outfits.py understands the words"""
import functools
import math
import random
from typing import Callable, NamedTuple

from PIL import Image, ImageDraw, ImageFilter

import armorforms as forms
import shells
from relief import Relief


class Extra(NamedTuple):
    words: str
    name: str      # as it is told
    sits: dict[str, Callable]  # {part of the body: maker(body, look)}


def rim_of(body, part):
    """((x0, x1), (y0, y1), (z0, z1)) of a part, and how large the body is for the man that all sizes here are for"""
    return *body.extent(part), forms.size_of(body)


# ---- gauntlets and gloves ----------------------------------------------------------------------------------------------------------
def claws(body, look):
    """Four blades that go on from the knuckles of the fist. The hand of the game is closed, so none can grow out of the fingertips"""
    (x0, x1), (y0, y1), (z0, z1), big = rim_of(body, "handr")
    at = lambda f: y0 + (y1 - y0) * f
    blades = [shells.cone((x1 - 0.013 * big, at(f), z0 + (z1 - z0) * 0.4), (x1 - 0.045 * big, at(f) + (f - 0.5) * 0.02 * big, z0 - 0.095 * big), 0.016 * big, 6, (0.016 * big, 0, 0), 5, 0.62) for f in (0.14, 0.39, 0.63, 0.87)]
    bar = shells.tube([(x1 - 0.006 * big, at(f), z0 + (z1 - z0) * 0.4) for f in (0.0, 0.3, 0.7, 1.0)], [0.012 * big] * 4, 6, (0, 0, 1))
    return [(blades, forms.thorn_paint("metal2" if "colored" in look.more.get("gloves", ()) else "metal1"), None), (bar, forms.thorn_paint("metal2"), None)]


def knuckles(body, look):
    (x0, x1), (y0, y1), (z0, z1), big = rim_of(body, "handr")
    out = [shells.cone((x1 - 0.008 * big, y0 + (y1 - y0) * f, z0 + (z1 - z0) * 0.42), (x1 + 0.038 * big, y0 + (y1 - y0) * f, z0 + (z1 - z0) * 0.36), 0.011 * big, 6) for f in (0.14, 0.39, 0.63, 0.87)]
    return [(out, forms.thorn_paint(), None)]


def fur_at(part, f, high, soft="leather2"):
    """soft: the dye that it takes on things of leather, for there most of them has the other one"""
    def make(body, look):
        grid, r, shine = forms.fur_edge(body, part, f, high * forms.size_of(body), look)
        if look.cover("main")[1].dye == "leather1":
            r.dyes.paste(shells.DYE[soft], (0, 0, *r.size))
        return [(grid, r, shine)]
    return make


# ---- boots -------------------------------------------------------------------------------------------------------------------------
@functools.lru_cache
def star_paint():
    r = Relief(64, 64, (0.05, 0.05), "metal2", 128, 1.0)
    forms.polished(r, r.band(0, 1))
    return r.put(r.rounds([(0.5, 0.5)], 0.006), "metal1", 60, 0.003, 150, 1.0).put(r.rounds([(0.5, 0.5)], 0.0022), None, -90, 0.001, 20, 0.2, 0)


def spurs(body, look):
    """A band around the heel, a neck, and a wheel with points, held by a strap over the instep"""
    (x0, x1), (y0, y1), (z0, z1), big = rim_of(body, "footr")
    high, middle = z0 + (z1 - z0) * 0.42, body.cut("footr", z0 + (z1 - z0) * 0.42)[0]
    heel = (body.cut("footr", high)[0][0] + 0.004 * big, y0 - 0.012 * big, high)
    band = shells.around(body, "footr", [(high - 0.013 * big, 0.014 * big), (high - 0.009 * big, 0.02 * big), (high + 0.009 * big, 0.02 * big), (high + 0.013 * big, 0.014 * big)], 10, span=(-0.24, 0.24), middle=(heel[0], y0 + 0.05 * big), back=True)
    r = Relief(64, 32, band.real, "metal2", 124, 1.0)
    forms.polished(r, r.band(0, 1))
    hub = (heel[0], heel[1] - 0.052 * big, high + 0.012 * big)
    neck = shells.tube([(heel[0], heel[1] + 0.008 * big, high), (heel[0], heel[1] - 0.026 * big, high + 0.004 * big), hub], [0.009 * big, 0.006 * big, 0.005 * big], 6, (1, 0, 0))
    wheel = shells.cut_out([forms.star(8, 1.0, 0.42)], lambda x, y, d: (hub[0] + d, hub[1] - x * 0.026 * big, hub[2] + y * 0.026 * big), 0.005 * big)
    strap = shells.around(body, "footr", [(y0 + (y1 - y0) * f, off * big) for f, off in ((0.3, 0.012), (0.315, 0.02), (0.385, 0.02), (0.4, 0.012))], 12, 1)
    s = Relief(128, 32, strap.real, "leather1", 104, 0.1)
    forms.wrinkled(s, s.band(0, 1))
    return [(band, r, None), (neck, forms.thorn_paint(), None), (wheel, star_paint(), None), (strap, s, None)]


def ankle_wings(body, look):
    (x0, x1), (y0, y1), (z0, z1), big = rim_of(body, "shinr")
    low = z0 + (z1 - z0) * 0.1
    (mx, my), far = body.ring("shinr", low + 0.03 * big, 12)
    side = mx + shells.between(far, 0.25) + 0.014 * big
    return [forms.wings(lambda s, up, back: (side + (0.03 * up ** 1.5 + 0.03 * back) * big, my + (0.022 - 0.125 * back) * big, low + 0.15 * up * big), 0.07 * big, (1,))]


def toe_spike(body, look):
    (x0, x1), (y0, y1), (z0, z1), big = rim_of(body, "footr")
    x, z = (x0 + x1) / 2, z0 + (z1 - z0) * 0.22
    return [([shells.cone((x, y1 - 0.004 * big, z), (x, y1 + 0.05 * big, z + 0.028 * big), 0.014 * big, 6)], forms.thorn_paint(), None)]


# ---- belts -------------------------------------------------------------------------------------------------------------------------
def on_belt(body, look, places, down=0.0):
    """[(spot, way out)] on the outside of the belt, at these parts of the way around"""
    big = forms.size_of(body)
    low, high = body.extent("belt")[2]
    z, out = low + (high - low) * 0.53 - down * big, []
    (mx, my), ring = body.ring("belt", low + (high - low) * 0.53, 18)
    for u in places:
        x, y = shells.way(u)
        far = shells.between(ring, u) + 0.024 * big
        out.append(((mx + x * far, my + y * far, z), (x, y)))
    return out, big


def bottles(body, look):
    """Small bottles in loops of leather"""
    spots, big = on_belt(body, look, (0.31, 0.36, 0.41), 0.008)
    glass, corks, loops = [], [], []
    for (x, y, z), (a, b) in spots:
        x, y = x + a * 0.012 * big, y + b * 0.012 * big
        up = lambda h, r: [(x + r * big * c, y + r * big * s, z + h * big) for c, s in ((math.cos(-forms.TAU * n / 8), math.sin(-forms.TAU * n / 8)) for n in range(8))]
        glass.append(shells.Grid([up(h, r) for h, r in ((-0.05, 0.001), (-0.05, 0.013), (-0.042, 0.017), (-0.006, 0.017), (0.006, 0.008), (0.02, 0.008))]))
        corks.append(shells.Grid([up(h, r) for h, r in ((0.019, 0.0095), (0.031, 0.0095), (0.031, 0.001))]))
        loops.append(shells.Grid([up(h, r) for h, r in ((-0.03, 0.0175), (-0.028, 0.0205), (-0.016, 0.0205), (-0.014, 0.0175))]))
    g = Relief(32, 64, (0.1, 0.07), "cloth2", 150, 0.9)
    g.shade(g.band(0.62, 1), 45).shade(g.line([(0.3, 0.1), (0.3, 0.7)], 0.008), 90).shade(g.band(0, 0.12), -60)
    c, s = Relief(16, 16, (0.06, 0.02), "leather1", 140, 0.0), Relief(32, 16, (0.12, 0.02), "leather1", 96, 0.1)
    return [(glass, g, None), (corks, c, None), (loops, s, None)]


def ring_chain(body, look):
    """Chains that hang in two bows from the belt"""
    out = []
    for first, last, deep in ((0.56, 0.72, 0.075), (0.58, 0.7, 0.045)):
        spots, big = on_belt(body, look, [first + (last - first) * k / 10 for k in range(11)])
        out.append(shells.tube([(x + a * 0.006 * big, y + b * 0.006 * big, z - 0.012 * big - deep * big * (1 - ((k - 5) / 5) ** 2)) for k, ((x, y, z), (a, b)) in enumerate(spots)], [0.0062 * big] * 11, 6, (0.3, 0.9, 0.2)))
    return [(out, links(26), None)]


@functools.lru_cache
def links(many, dye="metal1"):
    """The paint of a chain: light and dark from link to link"""
    r = Relief(32, 128, (0.03, 0.3), dye, 130, 1.0)
    for n in range(many):
        r.put(r.rounds([(0.25 + 0.5 * (n % 2), (n + 0.5) / many)], 0.0075, 0.9), None, 60, 0.002, 160, 1.0, 1.0, 0.005)
    return r.shade(r.band(0, 1), 10)


EXTRAS = {  # {thing: {name: Extra}}. Those of the suit itself, such as runes and studs, stand in armory.ORNAMENTS
    "gloves": {"claws": Extra(r"claws?|clawed|talons?|taloned|blades?|bladed", "claws", {"hand": claws}), "spikes": Extra(r"spik(?:es?|ed|y)|thorn(?:s|ed|y)?|knuckle[- ]?dusters?", "spikes", {"hand": knuckles}),
               "fur": Extra(r"furs?|furry|fur[- ]lined|fur[- ]trimmed|pelts?", "fur at the cuff", {"hand": fur_at("handr", 1.02, 0.02)})},
    "boots": {"spurs": Extra(r"spurs?|spurred", "spurs", {"foot": spurs}), "wings": Extra(r"wings?|winged", "small wings at the ankles", {"shin": ankle_wings}),
              "spikes": Extra(r"spik(?:es?|ed|y)|thorn(?:s|ed|y)?", "spikes", {"foot": toe_spike}), "fur": Extra(r"furs?|furry|fur[- ]lined|fur[- ]trimmed|pelts?", "fur at the top", {"shin": fur_at("shinr", 0.76, 0.021, "leather1")})},
    "belt": {"pouches": Extra(r"pouch(?:es)?|bags?|purses?|pockets?", "pouches", {}), "bottles": Extra(r"bottles?|vials?|potions?|flasks?|phials?|elixirs?", "small bottles", {"belt": bottles}),
             "chains": Extra(r"chains?", "chains", {"belt": ring_chain})},
}


def added(body, part, look):
    """What a part gets besides, from what was said of the things that one sees in its place"""
    return [layer for thing, names in look.more.items() for name in sorted(names) if name in EXTRAS.get(thing, ()) and part in EXTRAS[thing][name].sits for layer in EXTRAS[thing][name].sits[part](body, look)]


forms.ADDED.append(added)


# ---- things that are only a picture ------------------------------------------------------------------------------------------------
def gauntlets(look):
    """One of the pair as it lies in the inventory, the fingers to the right. Seen from the front, and flat, for its picture is two squares wide and one high"""
    more, hard = look.more.get("gloves", ()), forms.KINDS[look.kind].glove == "metal1" and look.covers.get("glove") != "glove"
    first, other = ("metal1", "metal2") if hard else ("leather1", "leather2") if look.cover("main")[1].dye == "leather1" else ("leather2", "leather1")
    spot, paint = lambda u, z, d=0.0: (-u, d, z), forms.polished if hard else forms.wrinkled
    tone, gloss, out = 118 if hard else 116, 1.0 if hard else 0.1, []

    def layer(grids, wide, high, real, dye=first, light=tone, trims=(), seams=()):
        r = Relief(wide, high, real, dye, light, 1.0 if dye.startswith("metal") else 0.1, seed=look.seed)
        (forms.polished if dye.startswith("metal") else forms.wrinkled)(r, r.band(0, 1))
        for low, up in trims:
            r.put(r.band(low, up), other, 55, 0.002, 140, gloss, 1.0, 0.006)
        for v in seams:
            r.put(r.band(v, v + 0.03), None, -70, 0.001, 50, None, 0)
        out.append((grids, r, None))
        return r
    flare = 0.066 if hard else 0.056
    cuff = shells.tube([spot(u, 0.0) for u in (-0.152, -0.146, -0.1, -0.05, -0.026)], [flare * 0.94, flare, 0.05, 0.041, 0.04], 14, (0, 1, 0), 0.55)
    r = layer(cuff, 128, 64, cuff.real, trims=((0.12, 0.2), (0.86, 0.93)), seams=(0.55,))
    if "scrolls" in look.extras or "runes" in look.extras:
        r.put(forms.scrolls(r, [(0.5, 0.42, 1), (0.5, 0.42, -1)], 0.05, 0.006), other, 45, 0.002, 150, 1.0, 0.7, 0.005)
    palm = shells.tube([spot(u, 0.0) for u in (-0.03, 0.0, 0.035, 0.066)], [0.041, 0.046, 0.05, 0.045], 12, (0, 1, 0), 0.5)
    layer(palm, 64, 64, palm.real, trims=((0.88, 0.99),) if hard else ())
    if hard:
        layer(shells.plate((-0.012, 0.024, 0.0), (0.034, 0.034), 0.008, (0.0, 1.0)), 64, 64, (0.07, 0.07), trims=((0.0, 0.12), (0.88, 1.0)))
    fingers, tips = [], []
    for z, end, lean in ((0.034, 0.128, 0.004), (0.0115, 0.146, 0.001), (-0.0115, 0.142, -0.003), (-0.034, 0.124, -0.008)):
        fingers.append(shells.tube([spot(0.058, z), spot(0.09, z + lean * 0.6), spot(end - 0.012, z + lean * 1.4), spot(end, z + lean * 1.6)], [0.0118, 0.0122, 0.0108, 0.0058], 8))
        tips.append((end, z + lean * 1.6))
    fingers.append(shells.tube([spot(-0.012, 0.036, 0.008), spot(0.024, 0.064, 0.012), spot(0.052, 0.079, 0.01), spot(0.066, 0.083, 0.008)], [0.0135, 0.0138, 0.0115, 0.006], 8))
    tips.append((0.066, 0.083))
    layer(fingers, 32, 64, (0.075, 0.09), light=tone + 8, seams=(0.36, 0.62))
    if "claws" in more:
        out.append(([shells.cone(spot(u - 0.012, z, 0.003), spot(u + 0.052, z - 0.012, 0.0), 0.0088, 6, (0, 0, 0.007), 5, 0.6) for u, z in tips], forms.thorn_paint("metal2" if hard or "colored" in more else "metal1"), None))
    if "spikes" in more:
        out.append(([shells.cone(spot(0.04, z, 0.018), spot(0.09, z + 0.027, 0.05), 0.0135, 6) for z in (0.034, 0.011, -0.012, -0.035)], forms.thorn_paint("metal2" if hard else "metal1"), None))
    if "fur" in more:
        chance = random.Random(4)
        ragged = shells.tube([spot(u, 0.0) for u in (-0.176, -0.17, -0.15, -0.13, -0.124)], [flare * 0.9, flare * 1.14, flare * 1.22, flare * 1.08, flare * 0.8], 20, (0, 1, 0), 0.6)
        ragged = shells.Grid([[(x + chance.uniform(-0.006, 0.006), y, z * chance.uniform(0.92, 1.08)) for x, y, z in row] for row in ragged.rows])
        f = Relief(128, 32, ragged.real, "leather2" if first != "leather2" else "leather1", 126, 0.0)
        forms.COVERS["fur"].paint(f, f.band(0, 1))
        out.append((ragged, f, None))
    return out


def bracer(body, look):
    """One of the pair as it lies there: the forearm of the armor, turned on its side"""
    lie = lambda spot: (-spot[2], spot[1], spot[0])
    out = []
    for grids, *more in forms.with_more("fore", forms.limb("fore")(body, look), body, look):
        out.append((shells.turned(grids, lie), *more))
    return out


STONES = {  # {name: (words, (red, green, blue))}
    "ruby": (r"rub(?:y|ies)", (208, 16, 40)), "emerald": (r"emeralds?", (12, 160, 72)), "sapphire": (r"sapphires?", (28, 76, 224)), "diamond": (r"diamonds?|brilliants?", (222, 238, 252)), "amethyst": (r"amethysts?", (150, 56, 206)),
    "topaz": (r"topaz(?:es)?|citrines?", (246, 184, 36)), "opal": (r"opals?", (196, 228, 222)), "pearl": (r"pearls?", (238, 232, 220)), "onyx": (r"onyx|jet", (44, 40, 56)), "amber": (r"ambers?", (232, 138, 24)),
    "jade": (r"jade", (84, 178, 120)), "garnet": (r"garnets?|bloodstones?|carnelians?", (150, 18, 34)), "moonstone": (r"moonstones?", (190, 208, 244)), "turquoise": (r"turquoises?", (44, 190, 190)),
    "aquamarine": (r"aquamarines?", (104, 208, 226)), "crystal": (r"crystals?|quartz", (206, 226, 246)), "glass": (r"glass", (176, 206, 210)),
}
STONE = r"gems?|gemstones?|jewels?|stones?|cabochons?"  # with a color before it: "a blue gem"


@functools.lru_cache
def gem_picture(color):
    """A cut stone from the front: deep at its rim, bright where the light goes in, a white spark, and its color comes back on the other side"""
    size, light, dark = 64, tuple(min(255, round(c + (255 - c) * 0.42)) for c in color), tuple(round(c * 0.3) for c in color)
    page = Image.new("RGB", (size, size), dark)
    for y in range(size):
        for x in range(size):
            a, b = x / 31.5 - 1, 1 - y / 31.5
            far, turn = math.hypot(a, b), math.atan2(b, a)
            facet = 0.12 * math.cos(8 * turn) * (far > 0.5)
            up = 0.55 - 0.42 * (a * 0.6 - b * 0.8) * (1 if far > 0.5 else -0.55) - 0.3 * max(0, far - 0.75) / 0.25 + facet
            one, other, t = (dark, color, up / 0.5) if up < 0.5 else (color, light, (up - 0.5) / 0.5)
            page.putpixel((x, y), tuple(round(p + (q - p) * min(1, max(0, t))) for p, q in zip(one, other)))
    pen = ImageDraw.Draw(page)
    pen.ellipse((19, 13, 30, 22), fill=(255, 255, 255))
    return page.filter(ImageFilter.GaussianBlur(0.8)).convert("RGBA")


def gem(color, place, wide, high=None, deep=None, sides=8):
    """A stone as a glb.Part of its own, for it takes no dye. place(x, y, d) -> the spot x to the right, y up and d to the front of its middle, in meters"""
    high, deep = high or wide, deep or wide * 0.55
    rows = [(1.0, 0.0), (0.98, 0.35), (0.62, 0.88), (0.0, 1.0)]
    spots, laid, faces = [], [], []
    for far, out in rows:
        for n in range(sides):
            a = forms.TAU * (n + 0.5) / sides
            spots.append(place(math.cos(a) * far * wide, math.sin(a) * far * high, out * deep))
            laid.append(((math.cos(a) * far * 0.96 + 1) / 2, (math.sin(a) * far * 0.96 + 1) / 2))
    for k in range(len(rows) - 1):
        for n in range(sides):
            a, b, c, d = k * sides + n, k * sides + (n + 1) % sides, (k + 1) * sides + (n + 1) % sides, (k + 1) * sides + n
            faces += [(a, b, c), (a, c, d)] if rows[k + 1][0] else [(a, b, c)]
    return shells.glb.Part(shells.glb.Material("gem", (1, 1, 1, 1), gem_picture(tuple(color)), False), spots, shells.modelbox.normals_of(spots, faces), laid, faces)


def ball(place, r, sides=8, rows=4):
    """A Grid of a bead"""
    return shells.Grid([[place(math.cos(-forms.TAU * n / sides) * math.cos(a) * r, math.sin(-forms.TAU * n / sides) * math.cos(a) * r, math.sin(a) * r) for n in range(sides)] for a in (math.pi * (k / rows - 0.5) for k in range(rows + 1))])


def medal(name, half, dye="metal2", ground="metal1"):
    """The paint of a sign that is cut out: all of it stands high, its own lines on it"""
    r = Relief(128, 128, (2 * half, 2 * half), dye, 122, 1.0)
    forms.polished(r, r.band(0, 1))
    forms.sign(r, name, 0.5, 0.5, half, dye, None, 150, 1.0)
    return r


def up_of(name):
    return [shape for what, _, shapes in forms.SIGNS[name][1] if what == "up" for shape in shapes]


def ring(look):
    """-> (layers, stones): a finger ring as its picture shows it, with a stone, or with a sign on a plate as a seal, or plain"""
    mark, stone, more = look.signs.get("ring"), look.stones.get("ring"), look.more.get("ring", ())
    turned = lambda x, y, z: (x, y * 0.72 + z * 0.69, z * 0.72 - y * 0.69)  # its top leans to whoever looks, so that one sees the stone, and through it
    rows, thick = [], (0.0027, 0.0017)
    for n in range(25):
        a = forms.TAU * n / 24
        wide = 1 + 0.7 * max(0.0, math.sin(a)) ** 3 * bool(mark or stone or "seal" in more)  # broader where the stone sits
        rows.append([turned((0.0105 + thick[1] * x) * math.cos(a), thick[0] * wide * y, (0.0105 + thick[1] * x) * math.sin(a)) for x, y in (shells.way(k / 8) for k in range(8))])
    band = shells.Grid(rows)
    r = Relief(64, 64, band.real, "metal2", 92, 1.0)
    forms.polished(r, r.band(0, 1))
    if "spikes" in look.extras or "runes" in look.extras or "scrolls" in look.extras:
        for n in range(12):
            r.put(r.line([(0.42, (n + 0.2) / 12), (0.58, (n + 0.6) / 12)], 0.0012), None, -90, 0.0004, 40, None, 0)
    front = lambda x, y, d: turned(-x, -y, 0.0122 + d)  # on its top, x to the right and y away from whoever looks
    layers, stones = [(band, r, None)], []
    if mark or "seal" in more:
        seat = shells.cut_out([forms.oval(0, 0, 1.0)], lambda x, y, d: front(x * 0.0088, y * 0.0088, d + 0.001), 0.0026)
        s = Relief(64, 64, (0.018, 0.018), "metal2", 78, 1.0)
        forms.polished(s, s.band(0, 1))
        s.shade(s.band(0, 1), -40)
        s.put(s.line(forms.oval(0.5, 0.5, 0.47), 0.0016, True), None, 60, 0.0005, 150, 1.0)
        layers += [(seat, s, None), *([(shells.cut_out(up_of(mark[0]), lambda x, y, d: front(x * 0.0074, y * 0.0074, d + 0.0034), 0.001), medal(mark[0], 0.0074), None)] if mark else [])]
    elif stone:
        seat = shells.cut_out([forms.oval(0, 0, 1.0)], lambda x, y, d: front(x * 0.0086, y * 0.0086, d + 0.0006), 0.003)
        s = Relief(32, 32, (0.015, 0.015), "metal2", 110, 1.0)
        layers.append((seat, forms.polished(s, s.band(0, 1)) or s, None))
        stones.append(gem(stone, lambda x, y, d: front(x, y, d + 0.0018), 0.0074, 0.0074, 0.005))
    return layers, stones


def amulet(look):
    """-> (layers, stones): a chain or a cord with what hangs on it: a sign cut out of metal, a stone in its setting, a round plate; or beads all along"""
    mark, stone, more, layers, stones = look.signs.get("amulet"), look.stones.get("amulet"), look.more.get("amulet", ()), [], []
    spot = lambda x, z, d=0.0: (-x, d, z)
    side = [(0.0345 * math.sin(math.pi * s) ** 0.72, 0.078 + 0.12 * s) for s in (k / 12 for k in range(13))]
    line = [spot(x, z) for x, z in side] + [spot(-x, z) for x, z in reversed(side[1:-1])] + [spot(*side[0])]
    if "beads" in more:
        side = [(0.037 * math.sin(math.pi * s) ** 0.62, 0.014 + 0.176 * s) for s in (k / 14 for k in range(15))]
        color = stone or (238, 232, 220)
        for n, (x, z) in enumerate([*side, *((-x, z) for x, z in reversed(side[1:-1]))]):
            size = 0.0062 + 0.0036 * max(0, 1 - (z - 0.014) / 0.09)
            stones.append(gem(color, lambda a, b, d, x=x, z=z: spot(x + a, z + b, d), size, size, size * 0.8))
        return [(shells.tube([spot(x, z) for x, z in side] + [spot(-x, z) for x, z in reversed(side)], [0.0016] * 30, 5, (0, 1, 0)), Relief(16, 32, (0.01, 0.4), "leather1", 90, 0.1), None)], stones
    cord = "cord" in more
    layers.append((shells.tube(line, [0.0036 if cord else 0.0044] * len(line), 6, (0, 1, 0)), Relief(16, 32, (0.02, 0.3), "leather1", 122, 0.1) if cord else links(34, "metal2"), None))
    middle, half = 0.0385, 0.0385
    if mark:
        layers.append((shells.cut_out(up_of(mark[0]), lambda x, y, d: spot(x * half, middle + y * half, d), 0.006), medal(mark[0], half), None))
        if stone:
            stones.append(gem(stone, lambda x, y, d: spot(x, middle + y, d + 0.003), 0.0118))
    elif stone:
        frame = shells.cut_out([forms.oval(0, 0, 0.8, 1.0)], lambda x, y, d: spot(x * half * 0.86, middle + y * half * 0.94, d), 0.007)
        s = Relief(64, 64, (0.07, 0.08), "metal2", 116, 1.0)
        forms.polished(s, s.band(0, 1))
        s.put(s.rounds([(0.5 + 0.36 * math.cos(a), 0.5 + 0.45 * math.sin(a)) for a in (forms.TAU * n / 12 for n in range(12))], 0.0036), None, 80, 0.0015, 160, 1.0)
        layers.append((frame, s, None))
        stones.append(gem(stone, lambda x, y, d: spot(x, middle + y, d + 0.0035), 0.0185, 0.0258))
    else:
        disc = shells.cut_out([forms.oval(0, 0, 0.94)], lambda x, y, d: spot(x * half, middle + y * half, d), 0.006)
        s = Relief(64, 64, (0.077, 0.077), "metal2", 118, 1.0)
        forms.polished(s, s.band(0, 1))
        s.put(s.line(forms.oval(0.5, 0.5, 0.42), 0.005, True), None, 70, 0.0016, 155, 1.0).put(s.area([(0.5 + x * 0.26, 0.5 + y * 0.26) for x, y in forms.star(4, 1.0, 0.3)]), None, 80, 0.002, 160, 1.0)
        layers.append((disc, s, None))
    return layers, stones
