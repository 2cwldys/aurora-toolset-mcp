"""The ground behind a painted weapon or shield: one strong color that nothing on it has, and that is taken away again. So its outline is exact, no shadow lies under it, and light steel is never taken
for the ground. What is kept, and what the user sees, has a see-through ground over a light gray"""
import re
from functools import reduce
from typing import NamedTuple

import carved
from PIL import Image, ImageChops, ImageFilter, ImageMath, ImageStat

DARK = 0.56  # what is darker than so much of the ground is no ground
LIGHT = (206, 207, 210)  # what is seen where nothing is
WORDS = "Solid plain bright {0} background like a {0} screen, one flat color without any gradient or shadow, soft even neutral light, nothing else in the picture, no text."


class Ground(NamedTuple):
    name: str
    color: tuple
    has: str  # words of what has a color like it


GROUNDS = (Ground("green", (64, 214, 64), r"green\w*|emeralds?|jade\w*|malachite|olive|lime|lea(?:f|ves|fy)|vines?|ivy|moss\w*|grass\w*|poison\w*|venom\w*|acid\w*|snakes?|serpents?|frogs?|lizards?|turtles?|verdigris|patina|teal|turquoise"),
           Ground("magenta", (226, 48, 226), r"magenta|pink|purple|violet|lilac|mauve|fuchsia|plum|amethysts?|orchids?|roses?|drow|dark el(?:f|ves|ven)|red\w*|crimson|scarlet|rub(?:y|ies)|blood\w*|garnets?"),
           Ground("blue", (40, 80, 236), r"blue\w*|sapphires?|azure|cobalt|navy|indigo|ice|icy|frost\w*|frozen|water\w*|sea|lapis\w*|cyan|teal|turquoise"))


def ground_for(words):
    """The first ground whose color nothing in these words has, or None: then a plain gray one is asked for"""
    return next((one for one in GROUNDS if not re.search(rf"\b(?:{one.has})\b", words, re.I)), None)


def framed(picture):
    """The spots along its edge"""
    page = Image.new("L", picture.size, 255)
    near = max(2, min(picture.size) // 50)
    page.paste(0, (near, near, picture.width - near, picture.height - near))
    return page


def cleared(picture, ground):
    """-> the picture with a see-through ground, or None if it isn't the ground that was asked for: some painters do what they like"""
    rgb = picture.convert("RGB")
    key = ImageStat.Stat(rgb, framed(rgb)).median
    strong = [n for n in range(3) if ground.color[n] > 128]
    bands = rgb.split()
    spill = lambda some: ImageChops.subtract(reduce(ImageChops.darker, [some[n] for n in strong]), reduce(ImageChops.lighter, [some[n] for n in range(3) if n not in strong]))
    usual = min(key[n] for n in strong) - max(key[n] for n in range(3) if n not in strong)
    if usual < 50:
        return None
    much, full = spill(bands), usual / max(key)
    bright = carved.strongest(rgb)
    like = ImageMath.lambda_eval(lambda own: own["convert"](own["min"](own["float"](own["much"]) * 255 / own["max"](own["float"](own["bright"]), 40) / full, 255), "L"), much=much, bright=bright)
    lit = lambda dark: bright.point(lambda v: round(255 * min(1.0, max(0.0, (v / max(key) - dark) / 0.12))))
    inside = ImageChops.multiply(like, lit(DARK))  # iron that mirrors the ground has its hue, but it is darker than the ground
    like = ImageChops.lighter(inside, ImageChops.multiply(lit(DARK - 0.2), like.point(lambda v: min(255, max(0, (v - 205) * 8)))))  # which has its full hue in the shadow under the thing, too
    like, inside = (one.filter(ImageFilter.MedianFilter(3)) for one in (like, inside))
    times = max(1, max(rgb.size) // carved.LONG)
    small = like.resize((rgb.width // times, rgb.height // times), Image.Resampling.BOX)
    beside = carved.flooded(small.point(lambda v: 255 * (v > 150)))
    if beside.histogram()[255] < 0.15 * small.width * small.height:
        return None
    holes = ImageChops.subtract(inside.resize(small.size, Image.Resampling.BOX).point(lambda v: 255 * (v > 215)), beside.filter(ImageFilter.MaxFilter(3)))  # one looks through it there, as between an axe and its shaft
    free = ImageChops.lighter(beside, holes.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))).filter(ImageFilter.MaxFilter(5)).resize(rgb.size, Image.Resampling.BILINEAR).point(lambda v: 255 * (v > 10))
    clear = like.point(lambda v: round(255 * (1 - min(1.0, max(0.0, (v / 255 - 0.22) / 0.55)))))
    near = free.filter(ImageFilter.MaxFilter(9))
    out = Image.merge("RGB", [ImageChops.subtract(band, much) if n in strong else band for n, band in enumerate(bands)])  # its light on the edge of the thing
    mirrored = ImageChops.multiply(ImageChops.invert(lit(DARK)), much.point(lambda v: 255 * (v > 6)))  # and what it mirrors of the ground, darkly, is no color of its own
    out = Image.composite(out, rgb, ImageChops.lighter(near, mirrored))
    alpha = Image.composite(clear, Image.new("L", rgb.size, 255), free)
    return seen_on_light(out, alpha)


def seen_on_light(rgb, alpha):
    """RGBA. Where nothing is, it is light gray and not black, for whoever looks at it without its outline"""
    out = Image.composite(rgb.convert("RGB"), Image.new("RGB", rgb.size, LIGHT), alpha).convert("RGBA")
    out.putalpha(alpha)
    return out


def before(picture, color):
    """The picture on a plain ground again, as the painter gets it"""
    whole = picture.convert("RGBA")
    page = Image.new("RGB", whole.size, color)
    page.paste(whole, mask=whole.getchannel("A"))
    return page
