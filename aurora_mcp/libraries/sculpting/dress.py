"""What a thing of the game is made of, and how it gets another material without losing what its makers painted. A chest of the game is wood with iron bands and a lock: "black iron" means the wood, and bands and lock stay
what one sees them by. The picture of the original stays under the new material, so its joints, rivets and cracks are still there."""
import colorsys
import functools
import math
import re
import statistics
from typing import NamedTuple

from PIL import Image, ImageChops, ImageStat

import gamepictures
import glb
import paintbox

# pictures of the game that hold several materials side by side: (left, low, right, high) of 0 to 1, as the models count them, and what lies there. A new such picture is one more row
SIDE_BY_SIDE = {
    "plc_rck": (((0, 0, 0.485, 1), "stone"), ((0.485, 0, 0.562, 1), "band"), ((0.562, 0.5, 0.635, 0.6), "lock"), ((0.562, 0, 1, 0.53), "brass"), ((0.562, 0.53, 1, 1), "wood")),
    "plc_rugdmtlbrk": (((0, 0.48, 1, 0.53), "cloth"), ((0, 0, 1, 0.48), "metal"), ((0, 0.53, 1, 0.71), "bark"), ((0, 0.71, 0.55, 1), "straw"), ((0.55, 0.71, 1, 1), "cloth")),
    "plc_crpsbksrp": (((0, 0.72, 1, 1), "books"), ((0, 0, 1, 0.72), "creature")),
    "plc_drow": (((0, 0, 1, 0.6), "metal"), ((0, 0.6, 1, 1), "cloth")),
    "tin01_flood": (((0, 0, 1, 0.5), "food"), ((0, 0.5, 0.53, 0.73), "metal"), ((0.53, 0.5, 1, 0.73), "rope"), ((0, 0.73, 1, 1), "cloth"))}
OF_ONE = {"plc_wood256": "wood", "plc_creats": "wood", "tno01_birch01": "bark", "tm_candle01": "wax", "tno01_rough06": "stone", "plc_shrine01": "stone"}  # what the list of pictures calls otherwise
KIND = {"rock": "stone", "brick": "stone", "plaster": "stone", "statue": "stone", "hide": "leather", "furniture": "wood", "door": "wood", "crate": "wood", "barrel": "wood", "wheel": "wood", "roof": "wood", "fence": "wood",
        "grate": "metal", "chain": "metal", "lamp": "metal", "flag": "cloth", "rune": "stone"}
FITTINGS = {"band": "metal", "lock": "metal", "brass": "metal", "metal": "metal", "bark": "wood", "wax": "cloth", "rope": "straw"}  # which of paintbox's kinds such a part is of
NEVER = {"dark", "leaves", "food", "water", "lava", "creature", "books"}  # a hole that is painted black stays a hole
NAMES = {"bands": ("band",), "band": ("band",), "straps": ("band",), "lock": ("lock",), "fittings": ("band", "lock", "brass", "metal"), "trim": ("band", "brass", "metal"), "metal": ("band", "brass", "metal", "lock"), "iron": ("band", "metal"),
         "brass": ("brass",), "wood": ("wood",), "boards": ("wood",), "stone": ("stone",), "cloth": ("cloth",), "leather": ("leather",)}  # what a step may call it
CALLED = {"band": "bands", "lock": "lock", "brass": "brass", "metal": "fittings", "dark": "holes"}
SOLID = r"\b(?:pillar|column|pedestal|plinth|obelisk)s?\b"  # what goes up to a ceiling is black on top, and nobody would like that where one sees it
LOUD = r"\b(?:bright|vivid|loud|glowing|shining|strong|garish|pure)\b"


class Kind(NamedTuple):
    """One material of a thing. code: how it is called on the way through Blender"""
    code: str
    kind: str          # "wood", "band", "stone" ...
    source: glb.Material
    region: tuple      # (left, low, right, high) of its picture, that is this material
    color: tuple
    area: float        # square meters of it
    meters: tuple      # what one picture covers, across and up

    @property
    def stuff(self):
        return FITTINGS.get(self.kind, self.kind if self.kind in paintbox.KINDS else "other")

    def cut(self):
        """Its part of the picture alone"""
        page = self.source.picture.convert("RGB")
        left, low, right, high = self.region
        return page.crop((round(left * page.width), round((1 - high) * page.height), max(round(right * page.width), round(left * page.width) + 2), max(round((1 - low) * page.height), round((1 - high) * page.height) + 2)))


def region_of(picture, laid):
    """(region, kind) of a triangle by where it lies on the picture"""
    u, v = (sum(p[i] for p in laid) / 3 % 1 for i in (0, 1))
    for box, kind in SIDE_BY_SIDE.get(picture, ()):
        if box[0] <= u <= box[2] and box[1] <= v <= box[3]:
            return box, kind
    swatch = gamepictures.swatches().get(picture)
    kind = OF_ONE.get(picture) or ("books" if "book" in picture else "") or (KIND.get(swatch.kind, swatch.kind) if swatch else "")
    return (0, 0, 1, 1), kind


def regions(part):
    """[(region, kind)] of its faces. Two triangles that make one flat side lie on one material: the lid of a pedestal was half of brass and half of silver"""
    picture = part.material.name.lower()
    found = [region_of(picture, [part.laid[i] for i in face]) for face in part.faces]
    if picture not in SIDE_BY_SIDE:
        return found
    sides, out = {}, [*found]
    for n, face in enumerate(part.faces):
        spots = [(tuple(round(v, 3) for v in part.spots[i]), tuple(round(v, 3) for v in part.laid[i])) for i in face]
        for a in range(3):
            sides.setdefault(frozenset((spots[a], spots[a - 1])), []).append(n)
    for both in sides.values():
        if len(both) == 2 and found[both[0]] != found[both[1]] and level(part, *both):
            large = max(both, key=lambda n: measured([(part, part.faces[n])])[0])
            for n in both:
                out[n] = found[large]
    return out


def level(part, one, two):
    ways = []
    for face in (part.faces[one], part.faces[two]):
        a, b, c = (part.spots[i] for i in face)
        ab, ac = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(a, c)]
        way = ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0]
        long = math.hypot(*way) or 1.0
        ways.append([v / long for v in way])
    return sum(a * b for a, b in zip(*ways)) > 0.99


def told_apart(parts, first=0):
    """-> (the parts, each of one material, whose name is that of its Kind; {code: Kind}). What brings no picture stays as it is"""
    groups, out = {}, []  # {(picture, region): [kind, material, [(part, faces)]]}
    for part in parts:
        if part.material.picture is None:
            out.append(part)
            continue
        for face, (box, kind) in zip(part.faces, regions(part)):
            group = groups.setdefault((part.material.name, id(part.material), box), [kind, part.material, {}])
            group[2].setdefault(id(part), (part, []))[1].append(face)
    kinds = {}
    for n, ((name, _, box), (kind, source, some)) in enumerate(groups.items(), first):
        rows = [(part, face) for part, faces in some.values() for face in faces]
        area, meters = measured(rows)
        kinds[f"own{n}"] = one = Kind(f"own{n}", kind, source, box, (), area, meters)
        color = tuple(ImageStat.Stat(one.cut().resize((32, 32), Image.Resampling.BOX)).mean)
        kinds[one.code] = one = one._replace(color=color, kind="dark" if max(color) < 14 else kind or by_color(color))
        material = source.like(Image.new("RGB", (4, 4), tuple(round(v) for v in color)))  # Blender only carries it along
        material.name = one.code
        for part, faces in some.values():
            new = part.like(part.spots, part.normals, part.laid, faces, material=material)
            out.append(new)
    return out, kinds


def by_color(color):
    """What a picture is of that nobody wrote anything about"""
    word = gamepictures.color_words(color)
    return "wood" if "brown" in word or word == "orange" else "leaves" if "green" in word else "stone"


def measured(rows):
    """(square meters, (meters that the picture covers across, and up)) of triangles"""
    area, wide, high = 0.0, [], []
    for part, face in rows:
        (a, b, c), (p, q, r) = ([part.spots[i] for i in face], [part.laid[i] for i in face])
        ab, ac = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(a, c)]
        cross = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
        area += (large := math.hypot(*cross) / 2)
        u1, v1, u2, v2 = q[0] - p[0], q[1] - p[1], r[0] - p[0], r[1] - p[1]
        flat = u1 * v2 - u2 * v1
        if abs(flat) > 1e-7 and large > 1e-6:
            wide.append(math.hypot(*((v2 * x - v1 * y) / flat for x, y in zip(ab, ac))))
            high.append(math.hypot(*((u1 * y - u2 * x) / flat for x, y in zip(ab, ac))))
    size = lambda some: min(20.0, max(0.05, statistics.median(some))) if some else 1.0
    return area, (size(wide), size(high))


def told(kinds):
    """ "wood, bands, lock" """
    return ", ".join(dict.fromkeys(CALLED.get(one.kind, one.kind) for one in sorted(kinds.values(), key=lambda one: -one.area)))


def main_of(kinds, within=None, wanted=""):
    """[codes] of what a thing is mostly made of, and [codes] of what is put on that. within: {code: square meters} of one piece; wanted: of which of paintbox's kinds the new one is: bricks go to the stone of an oven and not to its pipe"""
    areas = {}
    for code, one in kinds.items():
        if one.kind not in NEVER and (within is None or code in within):
            areas[one.kind] = areas.get(one.kind, 0.0) + (one.area if within is None else within[code])
    if not areas:
        return [], [code for code, one in kinds.items() if one.kind == "dark"]
    main = max(areas, key=lambda kind: areas[kind] * (0.4 if kind in ("band", "lock") else 1.0))
    if areas.get(wanted, 0) > 0.15 * sum(areas.values()) and (wanted == "stone" or FITTINGS.get(main) == wanted):
        main = wanted
    elif wanted == "metal" and areas.get("metal", 0) > 0.15 * sum(areas.values()):  # a cauldron of black iron stands on stones, and they stay stones
        main = "metal"
    return [code for code, one in kinds.items() if one.kind == main], [code for code, one in kinds.items() if one.kind != main]


@functools.lru_cache
def usual(kind):
    """(how colorful, how light) the game's own pictures of a kind are at the most, 0 to 1: measured over all of them"""
    those = [colorsys.rgb_to_hsv(*(v / 255 for v in s.color)) for s in gamepictures.swatches().values() if s.kind in ({kind} | {"stone": {"rock"}}.get(kind, set()))]
    if len(those) < 12:
        return None
    much, bright = sorted(c[1] for c in those), sorted(c[2] for c in those)
    at = lambda row, share: row[round(share * (len(row) - 1))]
    return at(much, 0.95) * 1.15, at(bright, 0.97)


def natural(words):
    """The material that somebody means, in a color that such a thing has in the game: "red brick" is brick and no lipstick. "Bright" red stays bright, and cloth, leather and glass are dyed as anybody likes"""
    stuff = paintbox.stuff(words)
    text = re.sub(r"[-_]+", " ", words.lower())
    kind = "brick" if re.search(r"\bbricks?\b", text) else stuff.kind
    if kind not in ("brick", "stone", "wood", "metal") or stuff.glows or re.search(LOUD, text) or "#" in text or not (limits := usual(kind)):
        return stuff
    named = paintbox.color_in(text)[0]
    if any((found := pattern.search(text)) and paintbox.color_in(found[0])[0] for pattern, *_ in paintbox.known().stuff):  # "black iron" is a material of its own, and no iron that somebody painted
        named = None
    color = stuff.mean
    if named and (plain := paintbox.color_in(text)[1]) and paintbox.materials_in(plain):
        own = paintbox.stuff(plain).mean
        color = [0.5 * a + 0.5 * b for a, b in zip(color, own)]
    hue, much, bright = colorsys.rgb_to_hsv(*(v / 255 for v in color))
    new = colorsys.hsv_to_rgb(hue, min(much, limits[0]), min(bright, limits[1]))
    new = tuple(255 * v for v in new)
    if math.dist(new, stuff.mean) < 4:
        return stuff
    return paintbox.Stuff(stuff.name, paintbox.tinted(stuff.picture, new, 1.0), stuff.meters, stuff.kind, stuff.grain, stuff.glows, stuff.wear, stuff.over, stuff.busy)


def light(color):
    return 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]


def dyed(one, target, strong=1.0):
    """The original's own picture in another color, with all that is painted in it"""
    gray, middle = one.source.picture.convert("L"), max(8.0, light(one.color))
    return Image.merge("RGB", [gray.point(lambda v, c=c: round(min(255, max(0, c * (1 + (v / middle - 1) * strong))))) for c in target])


def dressed(one, stuff, size=512):
    """The picture of the original with another material on it"""
    page = one.source.picture
    size = max(256, min(size, page.width)), max(256, min(size, page.height))
    if one.stuff == stuff.kind:
        out = dyed(one, stuff.mean, {"wood": 0.95, "stone": 0.9}.get(stuff.kind, 0.8)).resize(size, Image.Resampling.LANCZOS)
    else:
        many = [max(1, round(meters / stuff.meters)) for meters in one.meters]
        tile = stuff.picture.convert("RGB").resize((max(8, round(size[0] / many[0])), max(8, round(size[1] / many[1]))), Image.Resampling.LANCZOS)
        out = paintbox.spread(tile, size)
        deep = {"metal": 0.75, "polished": 0.35, "stone": 0.5}.get(stuff.kind, 0.6)
        gray, middle = page.convert("L").resize(size, Image.Resampling.BICUBIC), max(8.0, light(one.color))
        relief = gray.point(lambda v: round(min(255, max(30, 128 * (1 + deep * (v / middle - 1))))))
        out = ImageChops.multiply(out, Image.merge("RGB", [relief] * 3)).point(lambda v: min(255, v * 2))
    for name in stuff.over:  # moss, rust and snow lie where it is deep, and in spots
        gray, middle = page.convert("L").resize(size, Image.Resampling.BICUBIC), max(8.0, light(one.color))
        where = ImageChops.lighter(gray.point(lambda v: min(255, max(0, round((0.75 - v / middle) * 500)))), paintbox.clouds(size).point(lambda v: min(255, max(0, (v - 140) * 5))))
        color = paintbox.spread(paintbox.stuff("moss").picture.convert("RGB").resize((size[0] // 3, size[1] // 3)), size) if name == "mossy" else Image.new("RGB", size, paintbox.known().over[name][1])
        out = Image.composite(Image.blend(out, color, 0.8), out, where)
    return out


def striped(one, stuff, other, wide=0.35):
    """The original's picture in two colors that take turns, each stripe about so many meters wide"""
    first, second = dressed(one, stuff), dressed(one, other)
    many = max(1, round(one.meters[0] / (2 * wide)))
    mask, step = Image.new("L", first.size, 0), first.width / many
    for n in range(many):
        mask.paste(255, (round((n + 0.5) * step), 0, round((n + 1) * step), first.height))
    return Image.composite(second, first, mask)


def beside(one, stuff):
    """A part that keeps its own material, so that one still sees it beside the new one: bands on black iron are lighter, a lock on iron is of brass"""
    if one.kind in NEVER:
        return one.source.picture.convert("RGB")
    if one.stuff != "metal" or stuff.kind != "metal":
        close = abs(light(one.color) - light(stuff.mean)) < 16 and max(abs(a - b) for a, b in zip(one.color, stuff.mean)) < 24
        return dyed(one, tuple(min(235, v * (1.6 if light(stuff.mean) < 110 else 0.6)) for v in one.color)) if close else one.source.picture.convert("RGB")
    if one.kind == "lock":
        return dyed(one, (158, 126, 62) if stuff.mean[0] - stuff.mean[2] < 50 else (96, 100, 106))
    own, new = light(one.color), light(stuff.mean)
    wanted = max(own, min(170, new * 1.9)) if new < 105 else min(own, new * 0.55)
    return dyed(one, tuple(min(240, v * wanted / max(own, 1)) for v in one.color))
