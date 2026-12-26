"""Paints a sky: from what heaven.py understood of a sentence to one round picture for each time of the day, see dome.py"""
import colorsys
import functools
import math
import random
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw

import horizon
import moons
from dome import BELOW, Dome, way
from heaven import SUNS
from shading import CUBIC, Field, cloudy, dots, flat, mixed, woolly

DRAWN = 1  # another number for skies that are painted another way: those that are kept on this computer are painted anew then

HEIGHTS = (0.0, 0.07, 0.2, 0.48, 1.0)  # how far up (the sine) the colors of a sky stand: horizon, low, middle, high, top


class Hour(NamedTuple):
    """A time of the day. sun: where its light comes from, see SUNS. near, away: the colors from the horizon to the top, on the side of the light and across from it.
    wide, close: the glow around the light: its color, how strong, how many degrees. cloud: in the shade, half lit, in the light. mist: what lies on the ground. ground: how much of its color
    the land has. stars: how well one sees them, pale: how well one sees a moon. light, around: the light of an area under it"""
    sun: tuple
    near: tuple
    away: tuple
    wide: tuple
    close: tuple
    cloud: tuple
    mist: tuple
    ground: tuple
    stars: float
    pale: float
    light: tuple
    around: tuple


HOURS = {
    "dawn": Hour(SUNS["dawn"], ((255, 214, 160), (250, 178, 138), (206, 150, 160), (124, 130, 176), (58, 84, 140)), ((178, 160, 178), (150, 142, 176), (112, 122, 170), (74, 96, 152), (44, 70, 126)),
                 ((255, 210, 160), 0.45, 34), ((255, 236, 190), 0.8, 8), ((108, 100, 138), (226, 150, 150), (255, 220, 180)), (150, 132, 142), (0.62, 0.52, 0.58), 0.12, 0.75, (214, 162, 124), (66, 62, 84)),
    "day": Hour(SUNS["day"], ((206, 222, 232), (168, 200, 226), (112, 162, 212), (66, 124, 194), (36, 88, 164)), ((196, 214, 226), (152, 188, 218), (96, 148, 204), (56, 112, 184), (32, 82, 156)),
                ((255, 250, 235), 0.16, 30), ((255, 253, 245), 0.6, 6), ((146, 160, 182), (220, 228, 237), (255, 255, 252)), (158, 178, 192), (0.92, 0.94, 0.9), 0.0, 0.5, (255, 250, 240), (58, 64, 96)),
    "dusk": Hour(SUNS["dusk"], ((255, 172, 84), (236, 104, 52), (160, 62, 74), (72, 42, 88), (24, 20, 52)), ((110, 74, 104), (98, 60, 98), (66, 48, 92), (38, 34, 74), (18, 18, 46)),
                 ((255, 170, 100), 0.45, 32), ((255, 220, 160), 0.8, 8), ((58, 36, 66), (186, 72, 70), (255, 168, 104)), (104, 62, 72), (0.36, 0.23, 0.32), 0.45, 0.9, (206, 122, 80), (62, 50, 74)),
    "night": Hour(SUNS["night"], ((50, 64, 90), (35, 47, 76), (21, 31, 58), (11, 17, 38), (5, 8, 20)), ((33, 43, 65), (23, 32, 54), (14, 22, 42), (8, 12, 28), (4, 6, 16)),
                  ((120, 140, 190), 0.1, 34), ((190, 205, 240), 0.16, 10), ((13, 17, 31), (36, 44, 68), (108, 120, 152)), (22, 28, 44), (0.13, 0.16, 0.25), 1.0, 1.0, (92, 103, 156), (22, 26, 44))}
ECLIPSED = HOURS["night"]._replace(sun=(340, 16), near=((240, 158, 92), (150, 98, 92), (58, 50, 82), (22, 24, 50), (10, 12, 28)), away=((226, 146, 88), (136, 90, 90), (52, 46, 78), (20, 22, 48), (10, 12, 28)), wide=((150, 160, 210), 0.12, 30),
                                   close=((200, 206, 235), 0.22, 9), cloud=((16, 15, 26), (52, 40, 58), (176, 120, 100)), mist=(62, 46, 54), ground=(0.16, 0.14, 0.17), stars=0.7, light=(120, 104, 120), around=(38, 34, 52))
LANDS = {"hills": (96, 122, 72), "forest": (56, 84, 50), "mountains": (118, 112, 108), "snow": (222, 230, 240), "desert": (206, 168, 112), "sea": (30, 74, 100), "town": (110, 104, 100), "volcano": (92, 72, 66), "moor": (86, 90, 62), "plain": (118, 124, 78), "village": (96, 122, 72), "castle": (92, 112, 72)}


def tinted(color, wish, strong):
    """A color moved to the one that is wished. What is bright goes a little to its yellow side, as all that glows does"""
    if not wish:
        return color
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in wish))
    mean = sum(color) / 3
    if s < 0.2 or v < 0.12:  # black, gray, white
        return mixed(color, (mean * (0.3 if v < 0.3 else 1.0 if v < 0.8 else 1.25),) * 3, min(1.0, strong * 1.25)) if v < 0.8 else mixed(color, tuple(c * 0.35 + 165 for c in color), strong * 0.8)
    own = colorsys.rgb_to_hsv(*(max(0, min(255, c)) / 255 for c in color))
    warm = 0.055 * max(0.0, own[2] - 0.45) if h < 0.12 or h > 0.9 else 0
    out = colorsys.hsv_to_rgb((h + warm) % 1, max(own[1], s * 0.95 * strong), min(1.0, own[2]))
    return mixed(color, tuple(255 * c for c in out), strong)


def dulled(color, share, light):
    """Without the sun: gray, and so much darker"""
    mean = sum(color) / 3
    return mixed(color, (mean * light * 0.94, mean * light, mean * light * 1.07), share)


class Page:
    """The sky while it is painted: red, green and blue as fields from 0 to 255"""
    def __init__(self, size):
        self.dome, self.half = domes(size), domes(size // 2)
        self.bands = [flat(size) for _ in range(3)]

    def ground(self, away, near, turn):
        dome, (east, north, _) = self.dome, way(turn, 0)
        steps = [dome.up.eased(a, b) for a, b in zip(HEIGHTS, HEIGHTS[1:])]
        side = ((dome.east * east + dome.north * north) * 0.5 + 0.5) ** 1.5

        def column(rows, c):
            out = rows[0][c]
            for step, low, high in zip(steps, rows, rows[1:]):
                out = step * (high[c] - low[c]) + out
            return out
        self.bands = [(lambda one, other: one + (other - one) * side)(column(away, c), column(near, c)) for c in range(3)]

    def over(self, color, share):
        """A color over it. share: a field from 0 to 1. color: three numbers or three fields"""
        self.bands = [own + ((c - own) if isinstance(c, Field) else (own * -1.0 + float(c))) * share for own, c in zip(self.bands, color)]

    def lit(self, color, share):
        """More light, which never gets brighter than white. color: three numbers, or three fields"""
        self.bands = [own + (255.0 - own) * share * (c / 255) for own, c in zip(self.bands, color)]

    def picture(self, seed):
        """Fine dots hide the steps between its colors, for a sky at night has only some twenty of them"""
        size, out = self.dome.size, []
        for n, own in enumerate(self.bands):
            tile, grain = dots(256, 256, f"{seed} {n}").picture, Image.new("F", (size, size))
            for k in range((size // 256 + 1) ** 2):
                grain.paste(tile, (k % (size // 256 + 1) * 256, k // (size // 256 + 1) * 256))
            out.append((own + Field(grain)).kept(0, 255).picture.convert("L"))
        return Image.merge("RGB", out)


@functools.lru_cache(4)
def domes(size):
    return Dome(size)


# ---- clouds -----------------------------------------------------------------------------------------------------------------
FAR = 40  # how many times higher than the clouds the ground curves: with less they would come down to the horizon sooner


def above(east, north, up):
    """Where a way that one looks meets the clouds, which lie 1 above the ground"""
    up = max(up, -0.02)
    long = math.sqrt((FAR * up) ** 2 + 2 * FAR + 1) - FAR * up
    return east * long, north * long


def apart(up, dome):
    """How far two dots next to each other lie from each other among the clouds there"""
    a = math.asin(max(-0.02, min(1, up)))
    far = lambda a: (math.sqrt((FAR * math.sin(a)) ** 2 + 2 * FAR + 1) - FAR * math.sin(a)) * math.cos(a)
    return max(abs(far(a) - far(a + 0.002)) / 0.002, far(a), 1) / dome.scale(up)


def clouds(dome, seed, base=0.7, octaves=8, stretch=1.0, turn=0.0, warp=0.4, fade=0.56, off=(0.0, 0.0)):
    """How thick clouds are, as a field around 0.5. base: how many there are over one's head, stretch: how much longer than wide, turn: which way they are drawn, off: seen from beside it"""
    out, all_of, strong = flat(dome.size), 0.0, 1.0
    slow, cos, sin = woolly(f"{seed} way", 16), math.cos(math.radians(turn)), math.sin(math.radians(turn))

    @functools.lru_cache(None)
    def spot(there):
        x, y = above(*there)
        x, y = x + off[0], y + off[1]
        a, b = (slow.getpixel((int(x * 14 + 99 + k) % 512, int(y * 14 + 77 + k) % 512)) - 0.5 for k in (0, 211))  # so they bend
        x, y = x + 2 * warp * a, y + 2 * warp * b
        return (x * cos - y * sin), (x * sin + y * cos) / stretch
    pieces = [(box, *zip(*map(spot, four))) for box, four in dome.pieces(low=-0.02)]
    for n in range(octaves):
        times, rows, cells = base * 2 ** n * 16, [], lambda up: base * 2 ** n * apart(up, dome)
        for box, xs, ys in pieces:
            a, b = min(xs) * times, min(ys) * times
            if max(xs) * times - a < 500 and max(ys) * times - b < 500:  # else it is finer there than anybody could see
                a, b = a // 512 * 512, b // 512 * 512
                rows.append((box, [v for x, y in zip(xs, ys) for v in (x * times - a, y * times - b)]))
        level = Field(dome.laid(woolly(f"{seed} {n}"), rows, how=CUBIC, empty=0.5)) - 0.5
        if cells(0) > 0.22:  # what is finer than the picture would only flicker there
            low, high = (next((k / 200 for k in range(-4, 201) if cells(k / 200) < least), 1) for least in (0.5, 0.22))
            level = level * dome.up.eased(low, max(high, low + 0.02))
        out, all_of, strong = out + level * strong, all_of + strong, strong * fade
    return out * (1.6 / all_of) + 0.5


# how much of the sky they cover, how large they are, how long they are drawn, how soft their edges are, how much one sees through them
KINDS = {"few": (0.26, 1.0, 1.3, 0.2, 0.95), "broken": (0.46, 0.65, 1.6, 0.2, 0.95), "many": (0.7, 0.6, 1.4, 0.22, 0.97), "small": (0.4, 1.9, 1.1, 0.16, 0.95), "veil": (0.55, 0.5, 5.0, 0.5, 0.5)}


def clouded(page, kind, colors, sun, seed, clear=(), cover=None):
    """Clouds with their light and their shade. clear: [(where, how wide)] of what nobody wants to see hidden"""
    dome, half = page.dome, page.half
    much, base, stretch, soft, thick = KINDS[kind]
    much, turn = much if cover is None else cover, random.Random(f"{seed} wind").uniform(0, 180)
    fine = 5 if kind == "veil" else 8  # a veil has no edges
    body, other = clouds(half, seed, base, fine, stretch, turn), clouds(half, seed, base, fine - 2, stretch, turn, off=(sun[0] * 0.12, sun[1] * 0.12))
    low = 0.66 - 0.42 * much
    share = body.eased(low, low + soft) * half.up.eased(-0.01, 0.1) * thick
    light = (((body - other) * 3.4 + 0.5).kept() * 0.9 + (1.0 - body.eased(low + 0.06, low + 0.42)) * 0.35 + half.glow(sun, 55) * 0.3 - 0.25).kept().sized(dome.size)
    for there, wide in clear:
        share = share * (1.0 - half.glow(way(*there), wide * 0.75) * 0.92)
    page.over(shaded(light, colors), share.sized(dome.size))


def shaded(light, colors):
    """Three colors from the shade to the light"""
    a, b = (light * 2).kept(), (light * 2 - 1).kept()
    return [a * (m - s) + s + b * (l - m) for s, m, l in zip(*colors)]


def covered(page, colors, gap, sun, seed, wild=0.0, clear=()):
    """A sky that is all clouds. gap: the color of the light under them, at the horizon. wild: 0 is a dull day, 1 a storm"""
    dome, half = page.dome, page.half
    turn = random.Random(f"{seed} wind").uniform(0, 180)
    body = clouds(half, seed, 0.5, 8, 1.3, turn, warp=0.4 + 0.5 * wild, fade=0.56 + 0.05 * wild)
    other = clouds(half, seed, 0.5, 6, 1.3, turn, warp=0.4 + 0.5 * wild, fade=0.56 + 0.05 * wild, off=(sun[0] * 0.14 + 0.02, sun[1] * 0.14))
    relief = ((body - other) * (2.4 + 2.2 * wild) + 0.5).kept()
    light = (body.eased(0.22, 0.8) * 0.6 + relief * 0.55 - 0.1).kept()
    share = half.up.eased(-0.02, 0.05 + 0.1 * wild)
    for there, wide in clear:
        share = share * (1.0 - half.glow(way(*there), wide * 0.75) * 0.92)
    page.over(gap, 1.0 - dome.up.eased(0.02, 0.2))
    page.over([band.sized(dome.size) for band in shaded(light, colors)], share.sized(dome.size))
    if wild:  # torn, dark ones below them
        torn = clouds(half, f"{seed} torn", 0.9, 8, 1.8, turn, 0.7, 0.62)
        page.over(mixed(colors[0], (0, 0, 0), 0.25), (torn.eased(0.52, 0.72) * half.up.eased(0.03, 0.2) * 0.75 * wild).sized(dome.size))


# ---- stars ------------------------------------------------------------------------------------------------------------------
def stars(dome, many, seed, color=None, belt=None):
    """A picture of stars on black. many: 1 is a clear night far from any town. belt: the pole of the milky way, near which there are many more"""
    rng, page, big = random.Random(f"{seed} stars"), Image.new("RGB", (dome.size, dome.size)), []
    pen, unit = ImageDraw.Draw(page), dome.size / 2048

    def star(there, light):
        tint = rng.random()
        its = color or ((255, 214, 170) if tint < 0.15 else (170, 200, 255) if tint > 0.7 else (255, 250, 240))
        light *= min(1, 0.25 + there[2] * 3)
        its, (x, y) = tuple(round(c * light) for c in its), dome.at(there)
        if light > 0.7:
            big.append((x, y, light, its))
        else:
            pen.point((round(x), round(y)), its)
    for _ in range(int(5200 * many)):
        star(way(rng.uniform(0, 360), math.degrees(math.asin(rng.random() ** 0.9))), min(1.0, 0.13 / max(0.04, rng.random()) ** 0.62))
    if belt:
        east = unit_(cross(belt, (0.3, 0.2, 0.9)))
        north = cross(belt, east)
        for _ in range(int(9000 * many)):
            a, b = rng.uniform(0, 2 * math.pi), rng.gauss(0, 0.13)
            there = unit_(tuple(math.cos(a) * e + math.sin(a) * n + b * p for e, n, p in zip(east, north, belt)))
            if there[2] > 0:
                star(there, 0.08 + 0.26 * rng.random() ** 2)
    for x, y, light, its in big:
        side = max(3, int((0.9 + 1.5 * (light - 0.62)) * max(0.7, unit) * 5) | 1)
        spark = Image.radial_gradient("L").resize((side, side), CUBIC).point([round(255 * max(0, 1 - v / 180) ** 2.6) for v in range(256)])
        at = round(x - side / 2), round(y - side / 2)
        box = (*at, at[0] + side, at[1] + side)
        page.paste(ImageChops.add(page.crop(box), Image.merge("RGB", [spark.point([min(255, v * c // 210) for v in range(256)]) for c in its])), at)
    return page


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit_(v):
    long = math.sqrt(sum(c * c for c in v)) or 1
    return tuple(c / long for c in v)


def milky(page, belt, seed, share, color=None):
    """The milky way, or a cloud of stars in a color"""
    half = page.half
    from_it = half.near(belt)
    fog = cloudy(half.size, f"{seed} belt", 9, 7, 0.6)
    band = 2.718281828 ** (from_it * from_it * -28.0)
    core = half.near(unit_(cross(belt, (0.35, 0.1, 0.93)))) * 0.5 + 0.5
    dust = (2.718281828 ** (from_it * from_it * -220.0)) * cloudy(half.size, f"{seed} dust", 14, 6, 0.62).eased(0.42, 0.62)
    light = (band * (fog.eased(0.25, 0.8) * 0.8 + 0.12) * (core ** 3 * 0.9 + 0.35) * (1.0 - dust * 0.8)).kept()
    light = light * half.up.eased(0.0, 0.35) * share
    warm = color or (236, 214, 200)
    cold = tuple(c * 0.75 for c in color) if color else (150, 170, 226)
    page.lit([(core ** 4 * (w - c) + c).sized(page.dome.size) for w, c in zip(warm, cold)], light.sized(page.dome.size) * 0.62)


# ---- the whole --------------------------------------------------------------------------------------------------------------
def painted(sky, time, size=2048):
    """-> (the picture, its Hour with the colors of this sky). sky: heaven.Sky"""
    now, seed = colored(sky, time), sky.seed
    dull = DULL.get(sky.clouds, 0.0)
    page, sun, rng = Page(size), way(*now.sun), random.Random(f"{seed} places")
    dome, suns = page.dome, any(one.kind == "sun" for one in sky.bodies)
    page.ground(now.away, now.near, now.sun[0])
    page.lit(now.wide[0], dome.glow(sun, now.wide[2]) * now.wide[1])
    page.lit(now.close[0], dome.glow(sun, now.close[2]) * now.close[1])
    if not dull and not sky.eclipse and not suns and time != "night":  # the sun itself: far up, or half behind the land
        page.lit((255, 254, 246), dome.glow(sun, 1.7)) if time == "day" else page.lit((255, 240, 205), disc(dome, sun, 3.5) * 0.9)
    hanging, clear, hidden = [], [], flat(size, 1.0)
    for n, one in enumerate(sky.bodies):
        there, own = sky.place(one, time), f"{seed} {n}"
        clear.append((there, one.wide * (0.6 if one.kind == "comet" else 1.7 if one.ring else 2 if one.kind == "sun" else 1)))
        if one.kind == "sun":
            page.lit(one.color, dome.glow(way(*there), one.wide * 5) * 0.5)
            page.lit(mixed(one.color, (255, 255, 255), 0.7), disc(dome, way(*there), one.wide))
            continue
        wide = max(9, round(math.radians(one.wide) * dome.scale(math.sin(math.radians(there[1])))))
        light, mask = moons.hung(dome, there, *(moons.moon(wide, one.color, one.phase, own) if one.kind == "moon" else moons.planet(wide, one.color, one.phase, own, one.ring) if one.kind == "planet" else
                                                moons.dark_sun(wide, own, one.color) if one.kind == "eclipse" else moons.comet(wide, one.color, own)))
        hanging.append((one, there, light, mask))
        hidden = hidden * (1.0 - Field(mask) / 255) if mask else hidden
    if (seen := min(1.0, now.stars * sky.stars)) > 0.02:
        belt = unit_(way(sky.best(time) - 90 + rng.uniform(-12, 12), rng.uniform(18, 40)))  # so the milky way rises where one looks
        if sky.milky:
            milky(page, belt, seed, seen, sky.milky if sky.milky is not True else None)
        there = hidden * dome.up.eased(0.0, 0.5) * seen
        page.bands = [own + Field(band) * there for own, band in zip(page.bands, stars(dome, min(2.0, sky.stars), seed, sky.star_color, belt if sky.milky else None).split())]
    if sky.curtains and now.stars > 0.1:
        light, height = (Field(strip.laid(one.picture)).sized(size) for strip in [horizon.Strip(page.half, 62)] for one in horizon.curtains(strip, seed))
        low, high = sky.curtains if len(sky.curtains) > 1 else (sky.curtains[0], mixed(sky.curtains[0], (120, 60, 200), 0.6))
        page.lit([height * (b - a) + a for a, b in zip(low, high)], (light * (1.15 * min(1, now.stars * 1.4))).kept())
    for one, there, light, mask in hanging:
        if one.kind != "comet":
            page.lit(one.color, dome.glow(way(*there), one.wide * (5 if one.kind == "eclipse" else 1.2)) * 0.24 * now.pale)
        if one.kind == "eclipse":
            page.over((4, 4, 8), Field(mask) / 255)
        elif mask and time == "night":  # its dark side hides what is behind it
            page.over(tuple(c * 0.75 for c in now.near[3]), Field(mask) / 255 * 0.6)
        page.lit([Field(band) for band in light.split()], flat(size, min(1.0, now.stars * 1.6) if one.kind == "comet" else now.pale))
    if sky.meteors and now.stars > 0.1:
        page.bands = [own + Field(band) * min(1.0, now.stars * 1.5) for own, band in zip(page.bands, falling(dome, sky.meteors, seed).split())]
    haze, strip = mixed(now.near[0], now.away[0], 0.5), horizon.Strip(dome)
    if dull:
        wild = {"storm": 1.0, "rain": 0.45, "ash": 0.7}.get(sky.clouds, 0.0)
        # what light still comes through: more on a dull day than in a storm
        levels = (0.32, 0.6, 1.08) if wild == 1 else (0.42, 0.62, 0.9) if wild else (0.66, 0.8, 0.98) if sky.clouds == "overcast" else (0.78, 0.9, 1.04)
        base = dulled(mixed(HOURS[time].near[1], HOURS[time].away[1], 0.5), 0.9, 0.8)
        base = tinted(base, sky.cloud_color or sky.color or ((110, 84, 70) if sky.clouds == "ash" else None), max(0.7, sky.strong) * 0.85)
        covered(page, [tuple(c * k for c in base) for k in levels], mixed(haze, now.near[0], 0.5), sun, seed, wild, clear)
    elif sky.clouds:
        clouded(page, sky.clouds, now.cloud, sun, seed, clear)
        if sky.clouds in ("few", "broken"):  # thin ones high above them
            clouded(page, "veil", now.cloud, sun, f"{seed} high", clear, 0.3)
    if sky.lightning:
        turns = [sky.best(time) - rng.uniform(9, 16), sky.best(time) + rng.uniform(12, 26), sky.best(time) + rng.uniform(120, 240)]
        for turn in turns:
            page.lit((188, 190, 236), dome.glow(way(turn, 16), 13) * 0.5)
        page.lit((236, 236, 255), Field(strip.laid(horizon.flash(strip, seed, turns).picture)))
    if sky.clouds in ("storm", "rain", "snow"):
        veil = Field(strip.laid(horizon.rain(strip, seed, 0.6).picture))
        page.over(mixed(haze, (230, 234, 240), 0.5) if sky.clouds == "snow" else mixed(haze, now.mist, 0.4), veil * 0.55)
    if sky.rainbow:
        rainbow(page, now.sun[0])
    landed(page, strip, sky, now, time, haze, seed)
    if sky.foggy:
        page.over(now.mist, (1.0 - dome.up.eased(-0.02, 0.3)) * 0.85)
    return page.picture(seed), now


DULL = {"storm": 0.95, "overcast": 0.85, "rain": 0.9, "snow": 0.85, "ash": 0.8}  # skies that are all clouds, and how gray they make the day


def colored(sky, time):
    """The Hour as this sky has it: grayer under clouds, and in the color that is wished"""
    now, dull = ECLIPSED if sky.eclipse else HOURS[time], DULL.get(sky.clouds, 0.0)
    if sky.light != 1:
        lit = lambda color: tuple(min(255, c * sky.light) for c in color)
        now = now._replace(near=tuple(map(lit, now.near)), away=tuple(map(lit, now.away)), cloud=tuple(map(lit, now.cloud)), mist=lit(now.mist), light=lit(now.light), around=lit(now.around), ground=tuple(c * sky.light for c in now.ground))
    if dull:
        now = now._replace(near=tuple(dulled(c, dull, k) for c, k in zip(now.near, (0.62, 0.54, 0.46, 0.44, 0.5))), away=tuple(dulled(c, dull, k) for c, k in zip(now.away, (0.6, 0.52, 0.45, 0.44, 0.5))),
                           mist=dulled(now.mist, dull, 0.6), ground=tuple(c * (1 - 0.42 * dull) for c in now.ground), light=dulled(now.light, dull, 0.6), around=dulled(now.around, dull, 0.95),
                           wide=(now.wide[0], now.wide[1] * (1 - dull), now.wide[2]), close=(now.close[0], now.close[1] * (1 - dull), now.close[2]), stars=now.stars * (1 - dull))
    if sky.color:
        paint = lambda c, k=1.0: tinted(c, sky.color, min(1.0, sky.strong * k))
        now = now._replace(near=tuple(map(paint, now.near)), away=tuple(paint(c, 0.88) for c in now.away), cloud=tuple(paint(c, 0.85) for c in now.cloud), mist=paint(now.mist, 0.85), wide=(paint(now.wide[0], 0.7), *now.wide[1:]),
                           light=paint(now.light, 0.45), around=paint(now.around, 0.5))
    if sky.cloud_color:
        now = now._replace(cloud=tuple(tinted(c, sky.cloud_color, 0.72) for c in now.cloud))
    return now


def disc(dome, there, wide):
    """1 on a round spot so many degrees wide"""
    return (dome.near(there) - math.cos(math.radians(wide / 2))).eased(0.0, 0.00015)


GLOW = {"night": 0.75, "dusk": 0.5, "dawn": 0.3}  # how many windows are lit


def landed(page, strip, sky, now, time, haze, seed):
    """The land before it, and the mist at its feet, which is all that one sees further down"""
    hue = lambda kind: tuple(c * k for c, k in zip(sky.land_color or LANDS[kind], now.ground))
    white = lambda color: tuple(min(255, c * k * (1.7 if time == "night" else 1)) for c, k in zip(color, now.ground))  # snow is the one thing that one still sees then
    kind, mist, dome = sky.land, now.mist, page.dome
    if kind == "sea":
        shining = [(sky.place(one, time)[0], one.color, 0.8) for one in sky.bodies if one.kind in ("moon", "sun")][:1] if time == "night" else [(now.sun[0], now.close[0], 1.0)] if time != "day" else []
        horizon.sea(strip, seed, hue("sea"), haze, shining[0] if shining and sky.clouds not in DULL else None)
        mist = tuple(c * 0.9 for c in hue("sea"))
    elif kind == "mountains":
        horizon.mountains(strip, seed, hue(kind), haze, mist, white((236, 242, 250)) if sky.snowy else None)
        horizon.hills(strip, seed, hue("snow" if sky.snowy else "forest"), haze, mist, not sky.snowy, 3.0)
    elif kind == "desert":
        horizon.dunes(strip, seed, hue(kind), haze, mist)
    elif kind in ("town", "village"):
        horizon.town(strip, seed, white((214, 224, 236)) if sky.snowy else hue("hills"), haze, mist, GLOW.get(time, 0.0), sky.heart, kind == "village")
    elif kind == "castle":
        horizon.castle(strip, seed, white((214, 224, 236)) if sky.snowy else hue(kind), haze, mist, GLOW.get(time, 0.0) * 0.8, sky.heart)
    elif kind == "volcano":
        top = horizon.volcano(strip, seed, hue(kind), haze, mist, sky.heart)
        page.lit((255, 110, 40), dome.glow(way(sky.heart, top + 1), 9) * 0.65)
    elif kind:
        horizon.hills(strip, seed, white((214, 224, 236)) if sky.snowy else hue(kind), haze, mist, kind in ("hills", "forest"), 1.6 if kind == "plain" else 6.0)
    if kind:
        *bands, share = strip.laid().split()
        page.over([Field(band) for band in bands], Field(share) / 255)
    page.over(mist, 1.0 - (dome.up.eased(math.sin(math.radians(-BELOW * 0.92)), math.sin(math.radians(-BELOW * 0.55))) if kind else dome.up.eased(-0.06, 0.06)))


def falling(dome, many, seed):
    """Falling stars, all from one place in the sky"""
    rng, page = random.Random(f"{seed} falling"), Image.new("RGB", (dome.size, dome.size))
    pen, heart = ImageDraw.Draw(page), way(rng.uniform(0, 360), 62)
    for _ in range(many):
        there = way(rng.uniform(0, 360), rng.uniform(9, 50))
        along = unit_(tuple(a - b * sum(p * q for p, q in zip(there, heart)) for a, b in zip(there, heart)))
        long, light = rng.uniform(0.07, 0.26), rng.uniform(0.5, 1.0)
        spots = [dome.at(unit_(tuple(p + q * long * k / 24 for p, q in zip(there, along)))) for k in range(25)]
        for k, (a, b) in enumerate(zip(spots, spots[1:])):
            pen.line((*a, *b), fill=tuple(round(c * light * (k / 24) ** 1.6) for c in (225, 235, 255)), width=max(1, round(dome.size / 1400 * (0.6 + k / 24))))
    return page


def rainbow(page, turn):
    """Across from the sun, 42 degrees around a spot under the horizon. The sun stands higher than one takes for true, for so all of the bow is where players look. turn: of the sun"""
    dome = page.dome
    near = dome.near(way(turn + 180, -19))
    for middle, wide, strong, turned in ((41.6, 2.0, 0.42, False), (51.5, 3.0, 0.13, True)):
        low, high = math.cos(math.radians(middle + wide / 2)), math.cos(math.radians(middle - wide / 2))
        at = (near - low) / (high - low)
        for n, color in enumerate(((255, 60, 40), (255, 160, 40), (250, 240, 70), (70, 220, 90), (60, 130, 255), (140, 70, 230))):
            k = (5 - n if turned else n) / 5
            page.lit(color, 2.718281828 ** ((at - k) * (at - k) * -22.0) * dome.up.eased(0.0, 0.12) * strong)
    page.lit((255, 255, 255), (near - math.cos(math.radians(41))).eased(0.0, 0.03) * dome.up.eased(0.0, 0.1) * 0.07)
