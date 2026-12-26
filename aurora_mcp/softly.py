"""Pictures with soft colors for the game's own .dds. Its DXT1 has only 32 steps for red and blue and 64 for green, and what usually writes it rounds each piece of 4 x 4 dots to them: a night sky gets
stripes of brown, green and blue. Here such a piece mixes its two colors so that they come out right together, and they lie in it as the light goes. For gamepictures.dds"""
import array
import functools
import io
import random

from PIL import Image, ImageChops, ImageMath

STEPS = 16  # parts of one of those steps that are told apart
ORDER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)  # which dots of a piece change first
SOFT = 9  # a piece whose dots differ by less is soft. All others stay as they are written usually
SLOPES = (0.3, 0.9)  # how much lighter it gets from one dot to the next: a little, much
WAYS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))  # to the right, down to the right, down ..
LOOKS = 4 + len(WAYS) * len(SLOPES)  # the first four have no slope


def word(share, turned, look, span):
    """Which of its colors each dot of a piece gets. share: how much of the second one, turned: that is written as the first, span: how much lighter the second one is"""
    code, out = (1, 3, 2, 0) if turned else (0, 2, 3, 1), 0
    (dx, dy), slope = (WAYS[(look - 4) % 8], 3 * SLOPES[(look - 4) // 8] / span) if look > 3 and span else ((0, 0), 0)
    for dot in range(16):
        x, y = dot % 4, dot // 4
        a, b = (3 - x if look & 1 else x), (3 - y if look & 2 else y)
        here = 3 * share + slope * (dx * (x - 1.5) + dy * (y - 1.5)) / (1.4 if dx and dy else 1)
        out |= code[max(0, min(3, int(max(0, here) + (ORDER[b * 4 + a] + 0.5) / 16)))] << 2 * dot
    return out


@functools.lru_cache(1)
def mixtures():
    """For each remainder of red, green and blue, and each look: a piece as a number of 64 bits, to which twice the color below is added"""
    ways, light = ((0, 1), (1, 0), (0, 0), (1, 1)), (8.2 * 0.3, 4 * 0.59, 8.2 * 0.11)  # one step up at its other end, at this one, nowhere, at both
    miss = [[min((abs(a + (b - a) * n / 48 - rest / STEPS), k) for k, (a, b) in enumerate(ways)) for n in range(49)] for rest in range(STEPS)]
    words, out = functools.lru_cache(None)(word), []
    for number in range(STEPS ** 3):
        rests = number % STEPS, number // STEPS % STEPS, number // STEPS ** 2
        n = min(range(49), key=lambda n: 8 * miss[rests[0]][n][0] + 6 * miss[rests[1]][n][0] + 5 * miss[rests[2]][n][0])
        ends = [ways[miss[rest][n][1]] for rest in rests]
        a, b = (ends[0][k] << 11 | ends[1][k] << 5 | ends[2][k] for k in (0, 1))
        span = round(sum((end[1] - end[0]) * strong for end, strong in zip(ends, light)), 1)
        out += [max(a, b) | min(a, b) << 16 | (words(n / 48, a < b, look, span) if a != b else 0) << 32 for look in range(LOOKS)]
    return out


def corner(picture, every, x, y):
    """One dot of each piece"""
    return picture.transform((picture.width // every, picture.height // every), Image.Transform.AFFINE, (every, 0, x + 0.5 - every / 2, 0, every, y + 0.5 - every / 2), Image.Resampling.NEAREST)


def ends(picture, how):
    """The highest or the lowest of each piece"""
    for x, y in ((1, 0), (2, 0), (0, 1), (0, 2)):
        picture = how(picture, ImageChops.offset(picture, -x, -y))
    return corner(picture, 4, 0, 0)


def looks(picture):
    """How each piece looks: which way it gets lighter, or a number for one of those that don't"""
    half = picture.convert("L").convert("F").reduce(2)
    four = dict(zip("abcd", (corner(half, 2, x, y) for x, y in ((0, 0), (1, 0), (0, 1), (1, 1)))))
    size = four["a"].size
    dice = Image.frombytes("L", size, random.Random(5).randbytes(size[0] * size[1])).convert("I")  # so that no pattern repeats

    def look(k):
        x, y = (k["b"] + k["d"] - k["a"] - k["c"]) / 4, (k["c"] + k["d"] - k["a"] - k["b"]) / 4
        far, high = abs(x), abs(y)
        over, down, both = high <= far * 0.41, far < high * 0.41, (high > far * 0.41) * (far >= high * 0.41)
        way = over * (x < 0) * 4 + down * (2 + (y < 0) * 4) + both * ((x > 0) * (y > 0) * 1 + (x <= 0) * (y > 0) * 3 + (x <= 0) * (y <= 0) * 5 + (x > 0) * (y <= 0) * 7)
        steep = k["max"](far, high)
        return k["int"]((steep < 0.12) * (k["n"] % 4) + (steep >= 0.12) * (4 + way + (steep > 0.6) * 8))
    return ImageMath.lambda_eval(look, n=dice, **four)


def packed(picture):
    """An RGB picture, its sides by four, as DXT1"""
    file = io.BytesIO()
    picture.save(file, "DDS", pixel_format="DXT1")
    usual = array.array("Q", file.getvalue()[128:])
    red, green, blue = ImageChops.subtract(ends(picture, ImageChops.lighter), ends(picture, ImageChops.darker)).split()
    rough = ImageChops.lighter(ImageChops.lighter(red, green), blue).tobytes()
    level = {name: ImageMath.lambda_eval(lambda k: k["int"](k["min"](k["one"] * (most * STEPS / 255) + 0.5, most * STEPS - 1.0)), one=one.convert("F").reduce(4)) for name, one, most in zip("rgb", picture.split(), (31, 63, 31))}
    which = ImageMath.lambda_eval(lambda k: (k["r"] % STEPS + k["g"] % STEPS * STEPS + k["b"] % STEPS * STEPS ** 2) * LOOKS + k["n"], n=looks(picture), **level)
    below = ImageMath.lambda_eval(lambda k: k["r"] / STEPS * 2048 + k["g"] / STEPS * 32 + k["b"] / STEPS, **level)
    table = mixtures()
    return array.array("Q", [table[n] + 65537 * low if soft < SOFT else own
                             for n, low, soft, own in zip(memoryview(which.tobytes()).cast("i"), memoryview(below.tobytes()).cast("i"), rough, usual)]).tobytes()
