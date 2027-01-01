"""What lies about on the ground of a new tileset: patches of earth, tufts of grass, pebbles. Each floor tile would look like the next one without it. The toolset deals tiles that fit equally well at random,
so a few more looks of the plain floor are enough. Nobody places them, and nobody bumps into them"""
import math
import random
import re
from typing import NamedTuple

import glb
import maker
from PIL import Image

LOOKS = 3       # so many more of the plain floor. One in four stays plain
DOTS = 512      # of the picture of a patch, from side to side
HIGH = 0.015    # m: so far it lies over the ground, a little more than a road, for it ends before one
PLAIN = re.compile(r"\b(?:plain|bare|clean|even|swept|empty) (?:ground|floors?|grass|sand|snow)\b|\bwithout (?:any )?(?:patches|tufts|pebbles)\b", re.I)


class Strewn(NamedTuple):
    patch: str     # of what the patches are, in the words of landwords.GROUNDS
    things: tuple  # what else lies there: (words for make_thing, how many at most)


ON = {"Grass": Strewn("dirt", (("tall grass 0.9 m wide 0.8 m deep 0.4 m high", 7), ("a boulder 0.35 m wide", 2))), "Leaves": Strewn("dirt", (("a fern 0.9 m wide 0.9 m deep", 4), ("a boulder 0.4 m wide", 2))),
      "Sand": Strewn("gravel", (("a sandstone boulder 0.35 m wide", 3),)), "Snow": Strewn("trampled snow", (("a boulder 0.4 m wide", 2),)), "Dirt": Strewn("gravel", (("tall dry grass 0.8 m wide 0.7 m deep 0.35 m high", 4), ("a boulder 0.35 m wide", 3))),
      "Mud": Strewn("dirt", (("tall grass 0.9 m wide 0.8 m deep 0.5 m high", 6),)), "ash": Strewn("gravel", (("a black boulder 0.4 m wide", 5),)), "cave": Strewn("dirt", (("a boulder 0.35 m wide", 4),))}


def noise(side, chance, cells):
    """Soft hills, 0 to 255"""
    page = Image.new("L", (cells + 1, cells + 1))
    page.putdata([chance.randrange(256) for _ in range((cells + 1) ** 2)])
    return page.resize((side, side), Image.Resampling.BICUBIC)


def blot(page, meters, wide, seed):
    """A patch of a ground with an edge that goes along its own stones, as an RGBA picture. page: a picture that covers `meters`; wide: of the patch"""
    chance, half = random.Random(seed), DOTS // 2
    large = max(1, round(DOTS * meters / wide))
    tile, out = page.convert("RGB").resize((large, large), Image.Resampling.LANCZOS), Image.new("RGB", (DOTS, DOTS))
    shift = chance.randrange(large), chance.randrange(large)
    for x in range(-shift[0], DOTS, large):
        for y in range(-shift[1], DOTS, large):
            out.paste(tile, (x, y))
    rough, fine, light = (one.load() for one in (noise(DOTS, chance, 4), noise(DOTS, chance, 24), out.convert("L")))
    clear = Image.new("L", (DOTS, DOTS))
    spots = clear.load()
    for y in range(DOTS):
        for x in range(DOTS):
            far = math.hypot(x - half, y - half) / half
            if far < 0.97 and 0.62 + 0.55 * (rough[x, y] - 128) / 128 + 0.22 * (fine[x, y] - 128) / 128 + 0.3 * (light[x, y] - 128) / 128 > far:
                spots[x, y] = 255
    out.putalpha(clear)
    return out


def flat(picture, x, y, wide, high, name):
    """A piece of ground that lies there"""
    corners = [(x + a * wide / 2, y + b * wide / 2, high) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return glb.Part(glb.Material(name, (1, 1, 1, 1), picture, False), corners, [(0.0, 0.0, 1.0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], name)


def looks(step, surface):
    """More looks of the floor: [the parts of one tile]. step: what it sounds like when somebody walks on it, for that tells one ground from another; surface(words): the picture of a ground with its size in meters"""
    strewn, out, known = ON.get(step), [], {}
    if not strewn:
        return []
    page = surface(strewn.patch)
    for n in range(LOOKS):
        chance, parts = random.Random(31 * n + len(step)), []
        for k in range(1 + n % 2):
            wide = chance.uniform(3.4, 6.2) / (1 + 0.5 * (n % 2))
            far = 4.8 - 0.5 * wide
            parts.append(flat(blot(page.picture, page.meters, wide, 7 * n + k), chance.uniform(-far, far), chance.uniform(-far, far), wide, HIGH + 0.004 * k, f"patch{n}{k}"))
        for words, most in strewn.things:
            if words not in known:
                known[words] = maker.made(words, code="strewn", seed=5)[0]
            for k in range(chance.randint(1, most)):
                x, y, a, size = chance.uniform(-4.2, 4.2), chance.uniform(-4.2, 4.2), chance.uniform(0, 6.28), chance.uniform(0.6, 1.15)
                turn = lambda p, c=math.cos(a), s=math.sin(a): (c * p[0] - s * p[1], s * p[0] + c * p[1], p[2])
                for part in known[words]:
                    parts.append(part.moved(lambda p, x=x, y=y, size=size, turn=turn: (x + size * turn(p)[0], y + size * turn(p)[1], size * p[2]), turn))
                    parts[-1].name = f"{re.sub('[^a-z]', '', words)[:12]}{k}"
        out.append(parts)
    return out
