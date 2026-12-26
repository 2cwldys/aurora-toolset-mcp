"""What stands on the horizon of a sky, and the curtains of light and the rain above it: drawn as a strip that goes once around, then laid onto the dome"""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from dome import BELOW
from shading import CUBIC, LINEAR, NEAREST, Field, dots, flat, mixed

BLUR = ImageFilter.GaussianBlur


class Strip:
    """high: how many degrees over the horizon it reaches"""
    def __init__(self, dome, high=20):
        self.dome, self.top = dome, high
        self.wide, self.scale = round(2 * math.pi * dome.round), dome.round * math.radians(1)  # dots around, and for a degree upwards
        self.high, self.edge = round((high + BELOW) * self.scale), self.wide // 8
        self.size = self.wide, self.high
        self.picture = Image.new("RGBA", self.size)

    def y(self, up):
        return (self.top - up) * self.scale

    def x(self, turn):
        return turn % 360 / 360 * self.wide

    def upwards(self, how):
        """A field of what how(degrees up) says"""
        line = Image.new("F", (1, self.high))
        line.putdata([float(how(self.top - (y + 0.5) / self.scale)) for y in range(self.high)])
        return Field(line.resize(self.size, NEAREST))

    def around(self, seed, cells):
        """A field that changes only around, and ends as it begins"""
        one = dots(cells + 6, 1, seed).picture
        one.paste(one.crop((0, 0, 6, 1)), (cells, 0))
        return Field(one.resize((self.wide, 1), CUBIC, box=(3, 0, cells + 3, 1)).resize(self.size, NEAREST))

    def grain(self, seed, wide, tall, octaves=4, fade=0.6):
        """Rough ground around 0.5: how many degrees one of its spots is wide and tall"""
        out, all_of, strong = flat(self.size), 0.0, 1.0
        for n in range(octaves):
            a, b = max(4, round(360 / wide * 2 ** n)), max(2, round((self.top + BELOW) / tall * 2 ** n))
            one = dots(a + 6, b + 6, f"{seed} {n}").picture
            one.paste(one.crop((0, 0, 6, b + 6)), (a, 0))
            out, all_of, strong = out + Field(one.resize(self.size, CUBIC, box=(3, 3, a + 3, b + 3))) * strong, all_of + strong, strong * fade
        return out / all_of

    @functools.cached_property
    def rows(self):
        """Where each piece of the sky lies in the strip, whose ends stand at both sides of it once more"""
        out, full = [], 2 * math.pi
        for box, four in self.dome.pieces(high=math.sin(math.radians(self.top)), least=16):
            turns = [math.atan2(east, north) for east, north, _ in four]
            turns = [turn + full * round((turns[0] - turn) / full) for turn in turns]
            more = full * (min(turns) < -0.7)
            out.append((box, [v for turn, one in zip(turns, four) for v in ((turn + more) / full * self.wide + self.edge, max(0.0, min(self.high - 1.0, self.y(math.degrees(math.asin(max(-1.0, min(1.0, one[2]))))))))]))
        return out

    def laid(self, picture=None):
        """-> the strip as a picture of the whole sky"""
        picture = picture or self.picture
        page, many = Image.new(picture.mode, (self.wide + 2 * self.edge, self.high)), len(picture.getbands())
        page.paste(picture, (self.edge, 0))
        page.paste(picture.crop((self.wide - self.edge, 0, self.wide, self.high)), (0, 0))
        page.paste(picture.crop((0, 0, self.edge, self.high)), (self.edge + self.wide, 0))
        return self.dome.laid(page, self.rows, empty=(0,) * many if many > 1 else 0)

    def put(self, bands, mask):
        """Colors over what is there. bands: three fields"""
        self.picture.paste(Image.merge("RGB", [band.gray() for band in bands]), (0, 0), mask)
        self.picture.putalpha(ImageChops.lighter(self.picture.getchannel("A"), mask))


# ---- lines that go once around ---------------------------------------------------------------------------------------------
def waves(strip, seed, low, top, first=3, rough=1.0, most=400, sharp=False):
    """[(x, how high the land is there in degrees)], which ends as it begins. sharp: with peaks"""
    rng, rows, k, step = random.Random(f"{seed}"), [], first, 2 if strip.scale > 10 else 1
    while k < most:
        rows.append((k + rng.randrange(k // 3 + 1), rng.uniform(0, 2 * math.pi), 1 / k ** rough))
        k = math.ceil(k * 1.45)
    wave = (lambda v: 1 - 2 * abs(math.sin(v))) if sharp else math.sin
    xs = range(0, strip.wide + step, step)
    out = [sum(wave(2 * math.pi * k * x / strip.wide + off) * strong for k, off, strong in rows) for x in xs]
    least, largest = min(out), max(out)
    return [(x, low + (v - least) / (largest - least) * (top - low)) for x, v in zip(xs, out)]


def with_firs(strip, line, seed, tall):
    """The same with the tops of firs on it"""
    rng, out, x, step = random.Random(f"{seed} firs"), [], 0.0, line[1][0] - line[0][0]
    while x < strip.wide:
        base, high = line[min(len(line) - 1, round(x / step))][1] - 0.15, tall * rng.uniform(0.35, 1.0)
        wide = strip.scale * (0.25 + high * rng.uniform(0.28, 0.45))
        out += [(x + wide * a, base + high * b) for a, b in ((0, 0), (0.28, 0.4), (0.22, 0.4), (0.5, 1), (0.78, 0.4), (0.72, 0.4), (1, 0))]
        x += wide * rng.uniform(0.45, 0.9)
    return [(min(strip.wide, x), up) for x, up in out]


def with_roofs(strip, seed, low, top, heart, towers=0.16):
    """The outline of a town: houses, towers, spires, and higher around its heart (in degrees) -> (the line, [(x, y, x, y)] of its windows)"""
    rng, out, panes, x = random.Random(f"{seed} roofs"), [], [], 0.0
    while x < strip.wide:
        near = 0.3 + 0.7 * max(0, math.cos(2 * math.pi * x / strip.wide - math.radians(heart))) ** 5
        tower = rng.random() < towers
        high = low + (top - low) * near * (rng.uniform(0.6, 1.0) if tower else rng.uniform(0.16, 0.42))
        wide = strip.scale * (rng.uniform(0.5, 1.0) if tower else rng.uniform(0.9, 2.2))
        roof = rng.uniform(1.0, 2.4) * near if tower else rng.uniform(0.25, 0.8)
        if tower and rng.random() < 0.3:
            out += [(x, low), *battlements(x, wide, high), (x + wide, low)]
        else:
            out += [(x, low), (x, high), (x + wide / 2, high + roof), (x + wide, high), (x + wide, low)]
        for _ in range(rng.randrange(2, 7)):
            panes.append(pane(strip, x + wide * rng.uniform(0.15, 0.8), rng.uniform(low, high - 0.1)))
        x += wide * rng.uniform(0.7, 1.1)
    return [(min(strip.wide, x), up) for x, up in out], panes


def battlements(x, wide, high, many=7):
    return [(x + wide / many * (n + k), high + 0.3 * (n % 2 == 0)) for n in range(many) for k in (0, 1)]


def pane(strip, x, up):
    return x, strip.y(up), x + max(1, strip.scale * 0.08), strip.y(up) + max(1, strip.scale * 0.13)


def under(strip, line):
    """The mask of all that lies under a line"""
    mask = Image.new("L", (strip.wide * 2, strip.high * 2))
    ImageDraw.Draw(mask).polygon([(0, 2 * strip.high), *((2 * x, 2 * strip.y(up)) for x, up in line), (2 * strip.wide, 2 * strip.high)], fill=255)
    return mask.resize(strip.size, LINEAR)


# ---- the land ---------------------------------------------------------------------------------------------------------------
def painted(strip, mask, color, foot, up=(-BELOW * 0.7, 1.0), grain=None):
    """Lays one row of land over what stands behind it: its color above, and the mist at its foot"""
    share = strip.upwards(lambda v: max(0, min(1, (v - up[0]) / (up[1] - up[0]))) ** 1.2)
    bands = [share * (c - f) + f for c, f in zip(color, foot)]
    strip.put([band * ((grain - 0.5) * share * 1.1 + 1.0) for band in bands] if grain else bands, mask)


def hills(strip, seed, hue, haze, mist, firs=True, high=5.0):
    far, near = waves(strip, f"{seed} far", high * 0.3, high, 4, 1.15), waves(strip, f"{seed} near", 0.3, high * 0.62, 5, 1.1)
    front = waves(strip, f"{seed} front", -1.2, 1.1, 6, 1.2)
    painted(strip, under(strip, far), mixed(hue, haze, 0.48), mist, (-3, high * 0.7), strip.grain(f"{seed} a", 9, 3))
    painted(strip, under(strip, near), mixed(hue, haze, 0.24), mist, (-4, high * 0.5), strip.grain(f"{seed} b", 7, 3))
    painted(strip, under(strip, with_firs(strip, front, seed, 1.1) if firs else front), mixed(mixed(hue, (0, 0, 0), 0.35), haze, 0.08), mist, (-5, 0.6), strip.grain(f"{seed} c", 4, 2))


def mountains(strip, seed, hue, haze, mist, snow=None, high=13.0):
    """Peaks behind each other. snow: its color, or None"""
    for n, (top, low, far) in enumerate(((high, high * 0.35, 0.62), (high * 0.62, high * 0.12, 0.36))):
        mask, step = under(strip, waves(strip, f"{seed} peaks {n}", low, top, 5 + 2 * n, 0.95, sharp=True)), round(strip.scale * 0.8)
        soft, ridges = mask.filter(BLUR(strip.scale * 0.8)), strip.grain(f"{seed} ridges {n}", 5, 9, 6, 0.75)
        slope = Field(ImageChops.offset(soft, step, 0)) - Field(ImageChops.offset(soft, -step, 0))  # what is higher to its left is in the shade
        light = ((ridges - Field(moved(ridges.picture, round(strip.scale * 0.35), round(strip.scale * 0.2)))) * 5.0 + slope / 260 + 0.5).kept()
        rock = [light * (c * 0.75) + c * 0.5 for c in mixed(hue, haze, far)]
        if snow:
            white = (strip.upwards(lambda v: (v - low) / (top - low)) + (ridges - 0.5) * 1.1).eased(0.18, 0.42)
            rock = [r + (light * (c * 0.45) + c * 0.55 - r) * white for r, c in zip(rock, mixed(snow, haze, far * 0.7))]
        share = strip.upwards(lambda v: max(0, min(1, (v + 3) / (top * 0.45 + 3))) ** 1.1)
        strip.put([share * (r - f) + f for r, f in zip(rock, mist)], mask)


def moved(picture, x, y):
    """Moved to the right and down, and what falls over its edge comes in on the other side"""
    out = Image.new("F", picture.size)
    for a in (0, -picture.width):
        for b in (0, -picture.height):
            out.paste(picture, (x + a, y + b))
    return out


def dunes(strip, seed, hue, haze, mist):
    for n, (top, low, far) in enumerate(((4.2, 1.6, 0.5), (2.6, 0.2, 0.25), (1.0, -1.6, 0.05))):
        mask = under(strip, waves(strip, f"{seed} dunes {n}", low, top, 5 + n, 1.5, 40, sharp=True))
        painted(strip, mask, mixed(hue, haze, far), mist, (-3 - n, top * 0.8), strip.grain(f"{seed} sand {n}", 22, 1.2, 3))


def sea(strip, seed, hue, haze, light=None):
    """Water up to the horizon. light: (where, color, how strong) of the sun or the moon that glitters in it"""
    mask = Image.new("L", strip.size)
    ImageDraw.Draw(mask).rectangle((0, strip.y(0.0), strip.wide, strip.high), fill=255)
    share, swell = strip.upwards(lambda v: max(0, min(1, -v / 5)) ** 0.7), strip.grain(f"{seed} swell", 6, 0.5, 4, 0.7)
    bands = [(share * (deep - h) + h) * ((swell - 0.5) * share * 0.9 + 1.0) for h, deep in zip(mixed(hue, haze, 0.55), hue)]
    if light:
        turn, color, strong = light
        rng, page = random.Random(f"{seed} glitter"), Image.new("L", strip.size)
        pen = ImageDraw.Draw(page)
        for _ in range(int(900 * strong)):
            down = rng.random() ** 0.8 * 5.6
            x, y, wide = strip.x(turn + rng.gauss(0, 1.6 + down * 0.9)), strip.y(-down), strip.scale * (0.12 + 0.13 * down) * rng.uniform(0.4, 1.4)
            pen.line((x - wide, y, x + wide, y), fill=round(255 * rng.uniform(0.35, 1.0)), width=max(1, round(strip.scale * 0.035 * (1 + down * 0.3))))
        glint = Field(page.filter(BLUR(strip.scale / 40))) / 255 * min(1.0, strong)
        bands = [band + (c - band) * glint for band, c in zip(bands, color)]
    strip.put(bands, mask)


def lit(strip, panes, share, seed):
    """Light behind so many of the windows"""
    pen, rng = ImageDraw.Draw(strip.picture), random.Random(f"{seed} panes")
    for box in panes:
        if rng.random() < share:
            pen.rectangle(box, fill=(255, rng.randrange(170, 215), rng.randrange(80, 130), 255))


def town(strip, seed, hue, haze, mist, glow=0.0, heart=0.0, small=False):
    """Roofs and towers. glow: how many of its windows are lit, heart: where it is highest, in degrees, small: a village"""
    hills(strip, seed, hue, haze, mist, small, 3.4)
    dark = max(18, min(70, sum(haze) / 3 * 0.28))
    line, panes = with_roofs(strip, seed, 0.4, 5.0, heart, 0.03) if small else with_roofs(strip, seed, 0.6, 9.0, heart)
    painted(strip, under(strip, line), mixed((dark * 1.15, dark, dark * 1.1), haze, 0.4), mist, (-3.5, 1.2))
    if not small:
        line, more = with_roofs(strip, f"{seed} near", -0.4, 5.2, heart + 8)
        painted(strip, under(strip, line), mixed((dark * 0.8, dark * 0.7, dark * 0.8), haze, 0.12), mist, (-5, 0.6))
        panes += more
    lit(strip, panes, glow, seed)


def at_one_place(strip, line, turn):
    """The mask of something that stands only there. line: [(degrees to the right of it, degrees up)]"""
    mask = Image.new("L", strip.size)
    for off in (-360, 0, 360):
        ImageDraw.Draw(mask).polygon([((turn % 360 + a + off) / 360 * strip.wide, strip.y(up)) for a, up in line], fill=255)
    return mask


def castle(strip, seed, hue, haze, mist, glow, turn):
    """Walls and towers on a hill"""
    hills(strip, seed, hue, haze, mist, True, 3.4)
    rng, dark = random.Random(f"{seed} castle"), max(16, min(64, sum(haze) / 3 * 0.25))
    hill = [(-22, -4), *((a, 3.6 * math.exp(-(a / 9.5) ** 2) + rng.uniform(-0.12, 0.12) - 0.4) for a in [n / 2 for n in range(-40, 41)]), (22, -4)]
    painted(strip, at_one_place(strip, hill, turn), mixed(mixed(hue, (0, 0, 0), 0.3), haze, 0.25), mist, (-4, 2), strip.grain(f"{seed} hill", 4, 2))
    line, panes = [(-6.4, 0), *battlements(-6.4, 12.8, 5.0, 31), (6.4, 0)], []
    keep = [(at, wide, high, rng.random() < 0.7) for at, wide, high in ((-6.6, 1.5, 7.0), (-3.4, 1.2, 8.4), (-1.6, 3.4, 9.6), (0.2, 1.1, 13.2), (2.6, 1.3, 8.0), (5.3, 1.6, 7.4))]
    towers = [[(at, 0), *([(at - 0.15, high), (at + wide / 2, high + wide * rng.uniform(1.3, 1.9)), (at + wide + 0.15, high)] if roof and wide < 3 else battlements(at, wide, high)), (at + wide, 0)] for at, wide, high, roof in keep]
    mask = at_one_place(strip, line, turn)
    for tower in towers:
        mask = ImageChops.lighter(mask, at_one_place(strip, tower, turn))
    painted(strip, mask, mixed((dark, dark * 0.92, dark * 1.02), haze, 0.22), mist, (-2, 4))
    for at, wide, high, _ in keep:
        panes += [pane(strip, strip.x(turn + at + wide * rng.uniform(0.2, 0.7)), rng.uniform(5.2, high - 0.4)) for _ in range(4)]
    lit(strip, panes, glow, seed)


def volcano(strip, seed, hue, haze, mist, turn):
    """-> how high its top is, for the glow above it"""
    rng, wide, tall = random.Random(f"{seed} volcano"), 17, 12.5
    line = [(-1.3, -4), (-1, 0.4), (-0.55, tall * 0.2), (-0.27, tall * 0.55), (-0.1, tall), (-0.04, tall * 0.965), (0.05, tall * 0.97), (0.11, tall * 1.01), (0.3, tall * 0.52), (0.6, tall * 0.17), (1, 0.4), (1.3, -4)]
    fine = [((a + (c - a) * n / 8) * wide, b + (d - b) * n / 8 + rng.uniform(-0.12, 0.12)) for (a, b), (c, d) in zip(line, line[1:]) for n in range(8)]
    mask = at_one_place(strip, fine, turn)
    painted(strip, mask, mixed(mixed(hue, (20, 14, 14), 0.6), haze, 0.22), mist, (-3, 6), strip.grain(f"{seed} rock", 3, 6, 5, 0.7))
    page = Image.new("L", strip.size)
    pen = ImageDraw.Draw(page)
    for start in (-0.05, 0.02, 0.08):  # what runs down
        x, up, lean = strip.x(turn) + wide * strip.scale * start, tall * 0.98, rng.uniform(-0.5, 0.5) + start * 8
        for n in range(34):
            to, down = x + lean * strip.scale * 0.45 + rng.uniform(-0.25, 0.25) * strip.scale, up - rng.uniform(0.2, 0.42)
            pen.line((x, strip.y(up), to, strip.y(down)), fill=round(255 * (1 - n / 34) ** 0.5), width=max(1, round(strip.scale * 0.2 * (1 - n / 50))))
            x, up, lean = to, down, lean * 1.04
    fire = (Field(page.filter(BLUR(strip.scale / 14))) / 255 + Field(page.filter(BLUR(strip.scale * 0.5))) / 255 * 0.8).kept() * (Field(mask) / 255)
    strip.put([Field(own) + (c - Field(own)) * fire for own, c in zip(strip.picture.split()[:3], (255, 122, 36))], mask)
    hills(strip, seed, hue, haze, mist, False, 2.6)
    return tall


# ---- light and rain ---------------------------------------------------------------------------------------------------------
def curtains(strip, seed, many=4):
    """Northern lights -> (how bright, how far up in the light) as two fields"""
    rng, light, height = random.Random(f"{seed} curtains"), flat(strip.size), flat(strip.size)
    for n in range(many):
        foot, tall = rng.uniform(5, 13) + 5 * n, rng.uniform(11, 20)
        rays = strip.around(f"{seed} rays {n}", 420) * 0.5 + strip.around(f"{seed} fine {n}", 1300) * 0.25 + strip.around(f"{seed} broad {n}", 60) * 0.5
        there = strip.around(f"{seed} there {n}", 7).eased(0.4, 0.75)
        fade = strip.upwards(lambda v: (0 if v < foot - 1.5 else ((v - foot + 1.5) / 1.5) ** 2 if v < foot else math.exp(-(v - foot) / tall * 2.2)) * max(0, min(1, (strip.top - v) / 12)))
        up = strip.upwards(lambda v: max(0, min(1, (v - foot) / tall)))
        folds = [(rng.randrange(*many_), rng.uniform(0, 6.28), rng.uniform(*deep)) for many_, deep in (((2, 5), (2.5, 5)), ((5, 11), (1, 2.5)), ((14, 26), (0.3, 0.8)))]
        at = lambda x: sum(math.sin(2 * math.pi * k * x / strip.wide + off) * strong for k, off, strong in folds) * strip.scale
        xs = [*range(0, strip.wide, max(4, strip.wide // 360)), strip.wide]
        rows = [((x, 0, end, strip.high), (x, at(x), x, strip.high + at(x), end, strip.high + at(end), end, at(end))) for x, end in zip(xs, xs[1:])]
        one, up = (Field(field.picture.transform(strip.size, Image.Transform.MESH, rows, LINEAR, fillcolor=0.0)) for field in (rays * there * fade, up))
        light, height = light.larger(one), height.larger(up)
    return light, height


def flash(strip, seed, turns):
    """Lightning at these places -> how bright, as a field"""
    page = Image.new("L", strip.size)
    pen, rng = ImageDraw.Draw(page), random.Random(f"{seed} flash")

    def bolt(x, up, low, wide, light, lean):
        while up > low:
            step = rng.uniform(0.25, 0.8)
            to, down = x + (lean + rng.gauss(0, 0.75)) * step * strip.scale, up - step
            pen.line((x, strip.y(up), to, strip.y(down)), fill=light, width=max(1, round(wide)))
            if rng.random() < 0.13 and light > 130:
                bolt(to, down, max(low, down - rng.uniform(2, 6)), wide * 0.55, int(light * 0.65), rng.choice((-1, 1)) * rng.uniform(0.5, 1.2))
            x, up, lean = to, down, lean * 0.92
    for turn in turns:
        bolt(strip.x(turn), rng.uniform(17, 20), -0.5, strip.scale * 0.13, 255, rng.uniform(-0.3, 0.3))
    near, far = (Field(page.filter(BLUR(strip.scale * wide))) / 255 for wide in (0.05, 0.6))
    return (near * 1.3 + far * 1.6).kept()


def rain(strip, seed, cover=0.5):
    """Veils of rain far away -> how thick, as a field"""
    veils = strip.around(f"{seed} veils", 14).eased(0.72 - 0.4 * cover, 0.95 - 0.3 * cover)
    streaks = strip.around(f"{seed} streaks", 900) * 0.4 + strip.around(f"{seed} stripes", 160) * 0.4 + 0.3
    one, slant = veils * streaks * strip.upwards(lambda v: max(0, min(1, (17 - v) / 9)) * max(0, min(1, v + 1))), strip.scale * 5
    return Field(one.picture.transform(strip.size, Image.Transform.AFFINE, (1, slant / strip.high, -slant / 2, 0, 1, 0), LINEAR, fillcolor=0.0))
