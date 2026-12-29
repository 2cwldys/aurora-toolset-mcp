"""A new look for the pictures of the game's windows, from words such as "dark oak with silver edges and green light". Each picture is taken apart by its colors: the golden edges and signs are the metal,
what is nearly black is the ground, what is blue is the light. Each part gets its new color for itself, so the shapes stay the game's. Green and red stay: they say how somebody is"""
import re
from typing import NamedTuple

from PIL import Image, ImageChops, ImageStat

import colors
import gamepictures

METALS = {"gold": "d8a83c", "brass": "c9a552", "bronze": "b07a3e", "copper": "c4683a", "silver": "c4ccd6", "steel": "9fb0c0", "iron": "8a8f96", "platinum": "dcdfe2", "rose gold": "d99a86",
          "bone": "d8ceb0", "ivory": "e6dcc0", "jade": "5fae86", "obsidian": "6a6878", "crystal": "a8d8ec", "mithril": "b4d0e4", "adamantine": "7c8a80", "wood": "8c6238", "stone": "9a958a"}
EDGES = r"edges?|edged|frames?|framed|borders?|bordered|rims?|trims?|trimmed|metals?|signs?|lines?"
LETTERS = r"letters?|lettering|texts?|words?|writing|captions?|fonts?|titles?"
LIGHTS = r"lights?|glows?|glowing|shine|shining|highlights?|magic"
GROUND = r"ground|backgrounds?|panels?|surfaces?|inside|behind"
DARKEST, LIGHTEST = 16, 34  # of 255: so dark is the ground. The game writes on it in white, and those letters can't be changed
ROUGH, CALM = 0.35, 0.09  # a picture is laid under letters so quietly that they can be read: its dots are at most so far from their mean
READABLE = 140  # of 255: letters are at least as bright
WARM, COLD = (7, 40), (128, 186)  # hues of 255: gold and bronze, blue
PALE = 46  # of 255: a dot with less color than that is gray
SMALL = 40  # dots: a picture with a shorter side holds lines and shades that are drawn out over a whole window, so there is no room for the grain of a wood


class Look(NamedTuple):
    """Colors as (red, green, blue), or None: as the game has it. grain: the name of a picture of the game that the ground shows, or nothing. letters: the color of the words on its buttons and titles"""
    metal: tuple | None = None
    ground: tuple | None = None
    light: tuple | None = None
    grain: str = ""
    letters: tuple | None = None


def color_of(words, kinds=()):
    """The color of "dark green", "silver" or "#304050", or None"""
    for name in sorted(kinds, key=len, reverse=True):
        if re.search(rf"\b{name}\b", words):
            shade = 0.72 if re.search(r"\b(?:dark|old|black(?:ened)?|tarnished)\b", words) else 1.2 if re.search(r"\b(?:bright|light|pale|polished)\b", words) else 1.0
            return tuple(min(255, round(one * shade)) for one in bytes.fromhex(kinds[name]))
    found = colors.meant(words)
    return tuple(colors.rgb(found)) if found else None


def heard(words):
    """The Look that is meant, and what of the words says nothing to us -> (Look, [words]). What stands before "edges" or "light" belongs to them, all else is the ground"""
    metal = ground = light = letters = None
    grain, unknown = "", []
    for part in re.split(r"\s*(?:,|;|\band\b|\bwith\b|\bin\b|\bon\b)\s*", " ".join(words.lower().split())):
        if not (bare := re.sub(rf"\b(?:{EDGES}|{LIGHTS}|{GROUND}|{LETTERS}|the|a|an|of|made)\b", " ", part).strip()):
            continue
        if re.search(rf"\b(?:{LETTERS})\b", part):
            letters = color_of(bare, METALS)
            unknown += [part] if letters is None else []
        elif re.search(rf"\b(?:{EDGES})\b", part):
            metal = color_of(bare, METALS)
            unknown += [part] if metal is None else []
        elif re.search(rf"\b(?:{LIGHTS})\b", part) and not re.search(rf"\b(?:{GROUND})\b", part):
            light = color_of(bare)
            unknown += [part] if light is None else []
        else:
            grain, ground = stuff(bare)
            if ground is None and color_of(bare, METALS) and metal is None:
                metal = color_of(bare, METALS)
            unknown += [part] if ground is None and metal is None else []
    return Look(metal, ground, light, grain, letters and readable(letters)), unknown


def stuff(words):
    """(the picture of the game that shows it, its color), such as for "dark oak planks" or "green leather". A color alone has no picture"""
    color, asked = color_of(words), [one for one in gamepictures.stems(words) if one not in colors.NAMED and one not in SHADES]
    like = next((LIKE[one] for one in re.findall(r"[a-z]+", words) if one in LIKE), None)
    if like:
        color, asked = color or tuple(bytes.fromhex(like[1])), [like[0]] if like[0] else []
    kinds = {kind for one in asked for kind in (one, *gamepictures.stems(gamepictures.ALSO.get(one, ""))) if kind in KINDS}
    among = [one for one in gamepictures.swatches().values() if one.kind in kinds and one.seen and one.again and one.clear < 0.03 and not one.same]
    found = gamepictures.found(" ".join(asked), among, 1) if among else []
    if not found:
        return "", color
    return found[0].name, color or mean(gamepictures.opened(found[0].name))


LIKE = {"parchment": ("plaster", "b09a6a"), "paper": ("plaster", "b8a884"), "vellum": ("plaster", "b8a47c"), "leather": ("hide", "6a4428"), "velvet": ("", "6a1c34"), "silk": ("", "8a7a9a"),
        "night": ("", "141c38"), "blood": ("", "7a1414"), "bone": ("plaster", "b8ac90"), "ash": ("plaster", "6a6664")}  # {what people say: (a kind of picture, its color)}, where no picture of the game is called so
KINDS = {"wood", "stone", "metal", "cloth", "hide", "brick", "rock", "plaster", "ground", "leaves", "ice", "roof"}
SHADES = {"dark", "light", "deep", "pale", "bright", "old", "very", "midnight"}  # they speak of the color, and the color is given to any picture


def mean(picture):
    return tuple(round(one) for one in ImageStat.Stat(picture.convert("RGB")).mean)


def dark(color, most=LIGHTEST):
    """The same color, so dark that white letters stand out on it"""
    bright = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    if bright > most:
        color, bright = [one * most / bright for one in color], most
    most = max(1.0, max(color) / (2.1 * max(bright, 8)))  # a red as dark as that is still a glaring one: some gray in it, and one looks at the letters again
    return tuple(round(bright + (one - bright) / most) for one in color)


def readable(color, least=READABLE):
    """The same color, bright enough for letters: they stand on a ground that is nearly black"""
    bright = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    if bright >= least:
        return tuple(color)
    share = (least - bright) / (255 - bright)
    return tuple(round(one + (255 - one) * share) for one in color)


def ramp(color):
    """[768 numbers for Image.point]: how a metal of this color looks where the game's gold is dark, middling and bright"""
    out = []
    for one in color:
        out += [round(min(255, one * (n / 150) ** 1.08 if n <= 150 else one + (255 - one) * ((n - 150) / 105) * 0.75)) for n in range(256)]
    return out


def between(channel, least, most, soft=6):
    """Where a channel lies between two values, as a mask with soft ends"""
    return channel.point([round(255 * max(0.0, min(1.0, (n - least) / soft + 1, (most - n) / soft + 1))) for n in range(256)])


def grained(look, size):
    """The ground: the picture laid out over it, as dark as letters need it, or one color"""
    base = dark(look.ground)
    if not look.grain or min(size) < SMALL:
        return Image.new("RGB", size, base)
    tile = gamepictures.opened(look.grain).convert("RGB")
    rough = ImageStat.Stat(tile.convert("L")).stddev[0] / max(1, sum(mean(tile)) / 3)  # how far its dots are from their mean
    side = (128 if rough > ROUGH else 256) / max(tile.size)  # one piece of wall is as large as four buttons side by side, and a coarse weave finer than that
    tile = tile.resize((max(8, round(tile.width * side)), max(8, round(tile.height * side))))
    was = max(1, sum(mean(tile)) / 3)
    lit = tile.convert("L").point([round(255 * min(1.0, max(0.0, 0.5 + min(0.4, CALM / max(rough, 0.01)) * (n - was) / was))) for n in range(256)])  # how bright each dot is beside the others
    page = Image.new("L", size)
    for x in range(0, size[0], tile.width):
        for y in range(0, size[1], tile.height):
            page.paste(lit, (x, y))
    return Image.merge("RGB", [page.point([round(min(255, 2 * n / 255 * one)) for n in range(256)]) for one in base])


def dressed(picture, look):
    """The picture with its new look. How see-through each dot is stays as it is"""
    whole, plain = picture.convert("RGBA"), picture.convert("RGB")
    hue, rich, _ = plain.convert("HSV").split()
    lit = ImageChops.lighter(ImageChops.lighter(*plain.split()[:2]), plain.split()[2])  # the brightest of the three: gold and silver of the same brightness stay as bright
    colored, gray = rich.point([min(255, max(0, (n - PALE) * 8)) for n in range(256)]), rich.point([255 - min(255, max(0, (n - PALE) * 8)) for n in range(256)])
    new = plain
    if look.metal:
        golden = ImageChops.lighter(ImageChops.multiply(between(hue, *WARM), colored), gray)
        new = Image.composite(Image.merge("RGB", [lit] * 3).point(ramp(look.metal)), new, golden)
    if look.light:
        new = Image.composite(Image.merge("RGB", [lit] * 3).point(ramp(look.light)), new, ImageChops.multiply(between(hue, *COLD), colored))
    if look.ground:
        deep = lit.point([round(255 * max(0.0, min(1.0, (DARKEST + 30 - n) / 30))) for n in range(256)])
        new = Image.composite(ImageChops.add(new, grained(look, plain.size)), new, deep)
    new.putalpha(whole.getchannel("A"))
    return new
