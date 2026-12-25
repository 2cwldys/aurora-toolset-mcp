"""ENGINE. Which of the wearer's colors (skin, hair, metal 1 and 2, cloth 1 and 2, leather 1 and 2, tattoo 1 and 2) each part of a picture takes: by the name of its material, else by what it
looks like. So a model that came with a picture of its own can be dyed in the toolset like the game's own armor. Knows nothing about what is modeled."""
import colorsys
import re

from PIL import Image, ImageChops, ImageDraw

import colors as chart
import glb
import modelbox

FAMILIES = ("metal", "cloth", "leather")
WORDS = (  # what a material may be called, and its layer. What is said first counts
    ("metal2", r"trims?|edg(?:e|es|ing)|borders?|rims?|gold\w*|brass|bronze|copper|rivets?|studs?|buckles?|ornaments?|filigree|emblem"), ("leather1", r"straps?|belts?|leather|hides?|gloves?|boots?|harness|suede"),
    ("cloth1", r"cloths?|fabric|silk|linen|velvet|wool|robes?|tabard|cape|tunic|padding|quilt\w*|lining|sash|ribbon"), ("metal1", r"metal|steel|iron|silver|plates?|armou?r|chain\w*|mail|scales?|lames?"),
    ("hair", r"hair|fur|feathers?|mane"), ("skin", r"skin|body|flesh"), ("tattoo1", r"tattoos?"))
LEAST = 0.02  # of the picture: less than that is no layer of its own


def by_name(name):
    """The layer that the name of a material means: metal1, "Gold trim.001", "strap", or None"""
    if (number := modelbox.dye(glb.Material(name, (1, 1, 1, 1), None, False))) is not None:
        return modelbox.DYES[number]
    words = re.sub(r"[^a-z]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).lower())
    return next((layer for layer, said in WORDS if re.search(rf"\b(?:{said})\b", words)), None)


def by_look(rgb):
    """metal, cloth or leather, by a color"""
    hue, much, light = colorsys.rgb_to_hsv(*(v / 255 for v in rgb))
    if much < 0.16 or 0.09 < hue < 0.17 and much > 0.35 and light > 0.62 or 0.5 < hue < 0.7 and much < 0.28:  # gray, golden, bluish steel
        return "metal"
    return "leather" if 0.02 < hue < 0.13 and much < 0.8 and light < 0.72 else "cloth"


def patches(picture, most=6):
    """[((red, green, blue), a mask)] of the few colors a picture is made of, the largest first. What is clear is in none"""
    there = picture.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    few = picture.convert("RGB").quantize(most, dither=Image.Dither.NONE)
    palette, out, which = few.getpalette(), [], Image.frombytes("L", few.size, few.tobytes())
    for n in range(most):
        mask = ImageChops.multiply(which.point(lambda v, n=n: 255 if v == n else 0), there)
        if many := mask.histogram()[255]:
            out.append((many, tuple(palette[3 * n:3 * n + 3]), mask))
    return [(rgb, mask) for _, rgb, mask in sorted(out, key=lambda one: -one[0])]


def far(a, b):
    return sum((p - q) ** 2 for p, q in zip(chart.lab(a), chart.lab(b))) ** 0.5


def layered(parts):
    """The parts with materials that know their layers -> ({layer: number on its chart that comes nearest to how it looked}, [what to say])"""
    found, unnamed, seen = {}, [], {}  # found: {layer: [(how much, color)]}
    materials = list({id(p.material): p.material for p in parts}.values())
    for material in materials:
        picture = material.image(256).convert("RGBA")
        if layer := by_name(material.name):
            mask = picture.getchannel("A").point(lambda v: 255 if v > 127 else 0)
            unnamed.append((material, [(layer, mean(picture, mask), mask)], picture))
        else:
            unnamed.append((material, [(None, rgb, mask) for rgb, mask in patches(picture)], picture))
    total = sum(p.width * p.height for _, _, p in unnamed)
    for _, some, _ in unnamed:
        for layer, rgb, mask in some:
            if layer:
                found.setdefault(layer, []).append((mask.histogram()[255], rgb))
    loose = sorted(((mask.histogram()[255], rgb) for _, some, _ in unnamed for layer, rgb, mask in some if not layer), key=lambda one: -one[0])
    for many, rgb in loose:
        family = by_look(rgb)
        mine = [layer for layer in found if layer.startswith(family)]
        near = min(mine, key=lambda layer: far(rgb, found[layer][0][1]), default=None)
        free = next((f"{family}{n}" for n in (1, 2) if f"{family}{n}" not in found), None)
        if near and (not free or many < LEAST * total or far(rgb, found[near][0][1]) < 0.12):
            seen[rgb] = near
        else:
            seen[rgb] = free
        found.setdefault(seen[rgb], []).append((many, rgb))
    said, first = [], {layer: max(some)[1] for layer, some in found.items()}
    for material, some, picture in unnamed:
        numbers, light, gray = Image.new("L", picture.size), Image.new("L", picture.size, 125), picture.convert("L")
        for layer, rgb, mask in some:
            layer = layer or seen[rgb]
            middle = mean(gray.convert("RGB"), mask)[0]
            dark = by_name(material.name) and middle < 30  # a slit or a hole stays dark in every color
            numbers.paste(modelbox.DYES.index(layer), mask=mask)
            light.paste(gray if dark else gray.point(lambda v, m=middle: round(min(235, max(20, 125 + (v - m) * 1.4)))), mask=mask)  # the color comes from the wearer: only light and dark stay
        said.append(f"{material.name}: {', '.join(used(numbers, picture)) or 'nothing'}")
        material.picture, material.color, material.numbers = Image.merge("RGBA", (light, light, light, picture.getchannel("A").point(lambda v: 255 if v > 127 else 0))), (1, 1, 1, 1), numbers
    return {layer: chart.nearest(spoken(layer), chart.lab(rgb)) for layer, rgb in first.items() if layer in modelbox.DYES[2:8]}, ["What takes which of the wearer's colors: " + "; ".join(dict.fromkeys(said))]


def spoken(layer):
    """ "Metal 1" of metal1: as the toolset and the charts call it"""
    return f"{layer[:-1].title()} {layer[-1]}" if layer[-1].isdigit() else layer.title()


def mean(picture, mask):
    many = mask.histogram()[255] or 1
    return tuple(round(sum(v * n for v, n in enumerate(band.histogram(mask))) / many) for band in picture.convert("RGB").split())


def used(numbers, picture=None):
    """["metal 1", "leather 1"]: the layers of a picture, the one with the most of it first. picture: what is clear there doesn't count"""
    mask = picture.getchannel("A").point(lambda v: 255 if v > 127 else 0) if picture else None
    many = numbers.histogram(mask)
    return [spoken(modelbox.DYES[n]).lower() for n in sorted(range(len(modelbox.DYES)), key=lambda n: -many[n]) if many[n] > max(3, 0.002 * sum(many))]


def on_model(part):
    """{layer: how much of the surface that is seen of it} of a Part whose material knows its layers. What lies on the picture but on no triangle doesn't count"""
    numbers = part.material.numbers
    mask, (wide, high) = Image.new("L", numbers.size), numbers.size
    draw = ImageDraw.Draw(mask)
    for face in part.faces:
        draw.polygon([(part.laid[n][0] * wide, (1 - part.laid[n][1]) * high) for n in face], fill=255)
    if part.material.picture.mode == "RGBA":
        mask = ImageChops.multiply(mask, part.material.picture.getchannel("A"))
    many = numbers.histogram(mask)
    return {modelbox.DYES[n]: many[n] / sum(many) for n in range(len(modelbox.DYES)) if many[n]} if sum(many) else {}
