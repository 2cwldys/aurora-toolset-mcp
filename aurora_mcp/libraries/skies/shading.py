"""Pictures of numbers that one can reckon with as with numbers: a sky has millions of dots, and Python would go through them one by one"""
import functools
import operator
import random

from PIL import Image, ImageMath

LINEAR, CUBIC, NEAREST = Image.Resampling.BILINEAR, Image.Resampling.BICUBIC, Image.Resampling.NEAREST


class Field:
    def __init__(self, picture):
        self.picture = picture if picture.mode == "F" else picture.convert("F")

    def joined(self, other, how):
        if isinstance(other, Field):
            return Field(ImageMath.lambda_eval(lambda known: how(known["one"], known["other"]), one=self.picture, other=other.picture))
        return Field(ImageMath.lambda_eval(lambda known: how(known["one"], float(other)), one=self.picture))

    def line(self, times, more):
        """times * self + more, in one go"""
        return Field(self.picture.point(lambda v: v * times + more))

    def __add__(self, other):
        return self.joined(other, operator.add) if isinstance(other, Field) else self.line(1.0, float(other))

    def __mul__(self, other):
        return self.joined(other, operator.mul) if isinstance(other, Field) else self.line(float(other), 0.0)

    __radd__, __rmul__ = __add__, __mul__

    def __sub__(self, other):
        return self.joined(other, operator.sub) if isinstance(other, Field) else self.line(1.0, -float(other))

    def __rsub__(self, other):
        return self.line(-1.0, float(other))

    def __truediv__(self, other):
        return self.joined(other, operator.truediv) if isinstance(other, Field) else self.line(1.0 / other, 0.0)

    def __rtruediv__(self, other):
        return self.joined(other, lambda one, more: more / one)

    def __pow__(self, other):
        return self.joined(other, operator.pow)

    def __rpow__(self, other):
        return self.joined(other, lambda one, more: more ** one)

    def kept(self, low=0.0, high=1.0):
        """What is lower or higher becomes the end"""
        return Field(ImageMath.lambda_eval(lambda known: known["min"](known["max"](known["one"], float(low)), float(high)), one=self.picture))

    def larger(self, other):
        return self.joined(other, ImageMath.imagemath_max)

    def eased(self, low, high):
        """0 up to low, 1 from high on (which may be the lower one), soft between them"""
        share = self.line(1.0 / (high - low), -low / (high - low)).kept()
        return share * share * share.line(-2.0, 3.0)

    def sized(self, size, how=CUBIC):
        return self if self.picture.size == (size, size) else Field(self.picture.resize((size, size), how))

    def gray(self):
        """As a picture, from 0 to 255"""
        return self.kept(0, 255).picture.convert("L")


def flat(size, value=0.0):
    return Field(Image.new("F", (size, size) if isinstance(size, int) else size, float(value)))


def dots(wide, high, seed):
    """Dots from 0 to 1"""
    return Field(Image.frombytes("L", (wide, high), random.Random(seed).randbytes(wide * high)).convert("F").point(lambda v: v * (1 / 255) + 0.0))


@functools.lru_cache(32)
def woolly(seed, cells=32, size=512):
    """Soft noise that goes on over its edges, twice as wide and as high as one tile of it"""
    one, edge = dots(cells, cells, seed).picture, 3
    wide = Image.new("F", (cells + 2 * edge,) * 2)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            wide.paste(one, (edge + x * cells, edge + y * cells))
    one = wide.resize((size, size), CUBIC, box=(edge, edge, edge + cells, edge + cells))
    out = Image.new("F", (2 * size, 2 * size))
    for n in range(4):
        out.paste(one, (n % 2 * size, n // 2 * size))
    return out


def cloudy(size, seed, cells=4, octaves=6, fade=0.5):
    """A square of clouds from 0 to 1, for the ground of a moon or the bands of a planet"""
    out, strong, all_of = flat(size), 1.0, 0.0
    for n in range(octaves):
        here = min(cells * 2 ** n, size)
        out, all_of, strong = out + Field(dots(here + 3, here + 3, f"{seed} {n}").picture.resize((size, size), CUBIC, box=(1, 1, here + 1, here + 1))) * strong, all_of + strong, strong * fade
    return out / all_of


def mixed(one, other, share):
    """A color between two others"""
    return tuple(a + (b - a) * share for a, b in zip(one, other))
