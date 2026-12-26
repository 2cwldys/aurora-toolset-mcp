"""What hangs in a sky, each drawn as somebody sees it who looks at it: moons, planets, a dark sun, a comet. -> (its light, what of the sky it hides or None)"""
import colorsys
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from dome import way
from shading import CUBIC, LINEAR, NEAREST, Field, cloudy, dots, flat, mixed

SHARP = Image.Resampling.LANCZOS
RINGS = 2.35  # how far the rings of a planet reach, in halves of its width


def square(size, reach=1.0):
    """The two directions of a square picture as fields, from -reach to reach. y goes up"""
    line = Image.new("F", (2, 1))
    line.putdata([-reach, reach])
    x = Field(line.resize((size, 1), LINEAR, box=(0.5, 0, 1.5, 1)).resize((size, size), NEAREST))
    return x, Field(x.picture.transpose(Image.Transpose.ROTATE_90))


def small(bands, size):
    """Drawn twice as large, so that its edge is soft"""
    return Image.merge("RGB", [shape(band, size) for band in bands])


def shape(field, size):
    return field.gray().resize((size, size), SHARP)


def light_of(phase):
    """Where the light on a disc comes from (to the right, up, to us). phase: 1 is full, 0.5 half, 0.15 a crescent, and below 0 the left side is lit"""
    turn = math.acos(max(-1.0, min(1.0, 2 * abs(phase) - 1)))
    side = math.sin(turn) * (1 if phase >= 0 else -1)
    return side * 0.95, abs(side) * 0.31, math.cos(turn)


def moon(size, color, phase, seed):
    n, rng = size * 2, random.Random(f"{seed} moon")
    x, y = square(n, 1.03)
    far = x * x + y * y
    front = (1.0 - far).kept() ** 0.5
    hills = Image.new("L", (n, n), 128)
    pen = ImageDraw.Draw(hills)
    for _ in range(150):
        a, d, wide = rng.uniform(0, 2 * math.pi), rng.random() ** 0.5 * 0.97, (0.012 + 0.07 * rng.random() ** 5) * n / 2
        cx, cy = (0.5 + d * math.cos(a) / 2.06) * n, (0.5 + d * math.sin(a) / 2.06) * n
        for reach, high in ((1.25, 168), (1, 96)):  # a wall around a hollow
            pen.ellipse((cx - wide * reach, cy - wide * reach, cx + wide * reach, cy + wide * reach), fill=high)
    hills, step = hills.filter(ImageFilter.GaussianBlur(n / 500)), max(1, round(n / 220))
    slope = Field(ImageChops.offset(hills, step, step)) - Field(ImageChops.offset(hills, -step, -step))
    right, up, ahead = light_of(phase)
    light = (x * right + y * up + front * ahead).kept() ** 0.62
    ground = (1.0 - cloudy(n, f"{seed} seas", 3, 6).eased(0.5, 0.6) * 0.42) * (cloudy(n, f"{seed} dust", 24, 4) * 0.5 + 0.75) * (slope * 0.004 + 1.0)
    edge = (1.0 - far).eased(0.0, 0.03)
    return small([light * ground * edge * (front * 0.25 + 0.78) * c for c in color], size), shape(edge * 255.0, size)


def shifted(color, hue, light):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in color))
    return tuple(255 * c for c in colorsys.hsv_to_rgb((h + hue) % 1, s, max(0, min(1, v * light))))


def planet(size, color, phase, seed, ring=False):
    """A great ball of clouds in stripes. ring: the picture is RINGS times as large then"""
    rng, reach = random.Random(f"{seed} planet"), RINGS + 0.05 if ring else 1.03
    n = round(size * 2 * reach / 1.03)
    x, y = square(n, reach)
    a = math.radians(rng.uniform(12, 28) * rng.choice((-1, 1)))
    along, across = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
    far = x * x + y * y
    front, stripes = (1.0 - far).kept() ** 0.5, flat(n)
    for k, (cells, strong) in enumerate(((7, 0.5), (15, 0.3), (31, 0.2))):
        stripes = stripes + Field(dots(4, cells + 3, f"{seed} stripes {k}").picture.resize((n, n), CUBIC, box=(1, 1, 2.2, cells + 1))) * strong
    stripes = Field(stripes.picture.rotate(math.degrees(a), CUBIC)) + (cloudy(n, f"{seed} storm", 6, 5) - 0.5) * 0.3
    pale, dark = mixed(shifted(color, 0.03, 1.2), (255, 246, 226), 0.35), shifted(color, -0.03, 0.62)
    share = stripes.eased(0.3, 0.7)
    right, up, ahead = light_of(phase)
    light = (x * right + y * up + front * ahead).kept() ** 0.75 * (front * 0.45 + 0.6)
    mask = (1.0 - far).eased(0.0, 0.03 * reach)
    bands = [(share * (p - d) + d) * light * mask for p, d in zip(pale, dark)]
    if ring:
        around, low = (along * along + (across / 0.26) * (across / 0.26)) ** 0.5, 1.32
        lines, table = [rng.uniform(0.25, 1.0) for _ in range(40)], []
        for v in range(256):
            here = v / 255 * 2.6
            table.append(round(255 * min(1, (here - low) * 9, (RINGS - here) * 7) * lines[int((here - low) / (RINGS - low) * 39.99)]) if low < here < RINGS else 0)
        band = Field((around / 2.6 * 255.0).gray().point(table).filter(ImageFilter.GaussianBlur(n / 700))) / 255
        seen = band * (1.0 - across.eased(-0.004, 0.004) * mask) * 0.85  # half of it is behind the planet
        bands = [own + (c * 0.92 - own) * seen for own, c in zip(bands, mixed(pale, (236, 226, 206), 0.4))]
        mask = mask.larger(seen)
    whole = round(size * reach / 1.03)
    return small(bands, whole), shape(mask * 255.0, whole)


def dark_sun(size, seed, color):
    """An eclipse: a black disc with what shines around it. The picture is four times as large as the disc"""
    n, rng = size * 4, random.Random(f"{seed} rays")
    x, y = square(n, 4.0)
    far, rays = (x * x + y * y + 0.0001) ** 0.5, Image.new("L", (n, n))
    pen = ImageDraw.Draw(rays)
    for _ in range(90):
        a, long = rng.uniform(0, 2 * math.pi), rng.uniform(1.3, 3.4)
        pen.line((n / 2, n / 2, n / 2 + math.cos(a) * long * n / 8, n / 2 + math.sin(a) * long * n / 8), fill=rng.randrange(60, 200), width=max(1, n // 160))
    rays, around = Field(rays.filter(ImageFilter.GaussianBlur(n / 70))) / 255, (far - 0.98).kept(0, 9)
    crown = (1.0 / (around * around * 9 + around * 3 + 1.0)) * (rays * 1.3 + 0.55) * (4.0 - far).eased(0.0, 1.6)
    disc = 1.0 - far.eased(0.97, 1.01)
    lit = (crown * (1.0 - disc)).kept()
    return Image.merge("RGB", [(lit * c).gray() for c in color]), (disc * 255.0).gray()


def comet(size, color, seed):
    """Its head in the middle of the picture, its tail up to the right"""
    x, y = square(size)
    along, across = (x + y) * 0.7071, (y - x) * 0.7071
    wide = (along * 0.16 + 0.012).kept(0.012, 9)
    bend = (across + along * along * 0.16) / wide
    tail = (1.0 / (bend * bend * 1.6 + 1.0)) ** 2 * (1.0 - along).kept() ** 2.2 * along.eased(-0.01, 0.03) * (cloudy(size, f"{seed} tail", 12, 4) * 0.6 + 0.7)
    far = x * x + y * y
    head = 1.0 / (far * 1600 + 1.0) + 1.0 / (far * 160 + 1.0) * 0.35
    lit = (tail * 0.75 + head).kept() * (1.0 - far).eased(0.0, 0.25)
    return Image.merge("RGB", [(lit * c + (lit - 0.75).kept() * 4 * (255 - c)).gray() for c in color]), None


def hung(dome, there, light, mask):
    """A picture of something at its place in the sky, its top up -> (the light, the mask or None), as large as the sky. there: (degrees from north, degrees up)"""
    x, y = dome.at(way(*there))

    def put(one):
        one = one.transpose(Image.Transpose.FLIP_LEFT_RIGHT).rotate(180 - there[0], CUBIC, expand=True)  # the sky is painted as seen from above it
        page = Image.new(one.mode, (dome.size, dome.size))
        page.paste(one, (round(x - one.width / 2), round(y - one.height / 2)))
        return page
    return put(light), mask and put(mask)
