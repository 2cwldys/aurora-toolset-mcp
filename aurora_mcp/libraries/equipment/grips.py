"""What the right hand holds, if its model comes from Blender: which base item the words mean, how large the game's own are, the hand around the grip as a guide, and whether a hand can hold what comes back. And the
brush for all that the game doesn't dye, weapons and shields: each material is painted as what it is called, "dark iron", "bronze", "brown leather", with edges that are worn"""
import functools
import math
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import doll
import glb
import modelbook
import modelbox
import paintbox
import wardrobe

LAID = lambda q: (q[2], q[0], q[1])  # from the way it lies in its file to how it is modeled: upright, its flat side to the front. A shield: its outside to the front
MEANT = {  # what people call a weapon that baseitems.2da knows under another name
    "greatsword": r"claymore|zweih[aä]nder|two[- ]?hand(?:ed|er)(?: sword)?|great sword", "handaxe": r"hatchet|tomahawk", "warhammer": r"hammer|maul|mallet|sledge\w*", "greataxe": r"two[- ]?handed axe|great axe",
    "battleaxe": r"axe", "scimitar": r"sabre|saber|cutlass|falchion", "dagger": r"knife|dirk|stiletto|poniard", "longsword": r"sword|blade", "heavyflail": r"heavy flail", "lightflail": r"flail", "halberd": r"halberd|glaive|pole ?axe|polearm|bill",
    "shortspear": r"spear|pike|javelin", "quarterstaff": r"staff|stave|pole", "lightmace": r"mace", "club": r"cudgel|baseball bat", "heavycrossbow": r"heavy crossbow", "lightcrossbow": r"crossbow|arbalest", "longbow": r"bow", "magicwand": r"wand", "magicrod": r"rod|sceptre|scepter"}
READY = {"steel": (0.35, 0.36, 0.39), "bronze": (0.36, 0.17, 0.06), "dark wood": (0.09, 0.045, 0.02), "brown leather": (0.16, 0.07, 0.03), "glowing blue light": (0.05, 0.35, 1.0)}  # materials that lie ready in a start
DOTS = 900  # of a picture for each meter, at most
SHARP = math.cos(math.radians(32))  # edges with less than that are round


def base_of(words, haks=()):
    """The label of baseitems.2da for the weapon that words mean, "warhammer" for "a dwarven war hammer with runes", "" if they mean none"""
    head = re.split(r"[,;]|\b(?:with|of|that|which|after|like|from|in|on|for)\b", str(words).lower())[0]
    joined = re.sub(r"[^a-z]", "", head)
    found = max((label for label in weapons(haks) if label in joined), key=len, default="")
    return found or next((label for label, said in MEANT.items() if label in weapons(haks) and re.search(rf"\b(?:{said})s?\b", head)), "")


@functools.lru_cache(4)
def weapons(haks=()):
    """{label: (its number, its item class)} of what one fights with, no arrows and no claws"""
    return {str(row["label"]).lower(): (number, str(row["ItemClass"]).lower()) for number, row in wardrobe.base_items(haks).items() if re.match(r"w(?!am)", str(row.get("ItemClass") or "").lower())
            and row["label"] and re.fullmatch(r"[a-zA-Z]+", row["label"]) and row["label"] != "DELETED" and str(row["ModelType"]) in "02"}


def upright(item, haks=(), find=None):
    """[Part] of a weapon or a shield as one models it, the grip at the origin"""
    return [p.moved(modelbox.FACING, modelbox.FACING).moved(LAID, LAID) for name in doll.models_of(item, haks) for p in modelbox.of_game(name, find)]


@functools.lru_cache(16)
def usual(label, haks=()):
    """[Part] of the game's plain one"""
    code = modelbox.plain_items().get(weapons(haks)[label][0])
    return upright(wardrobe.blueprint(code, {}, ()), haks) if code else []


def limits(label, haks=()):
    """((left, front, low), (right, back, high)) of the room that the game's own take, with some more: the longest of them is as long as this"""
    low, high = glb.box(usual(label, haks)) if usual(label, haks) else ((-0.1, -0.04, -0.15), (0.1, 0.04, 0.8))
    _, longest = modelbook.held(weapons(haks)[label][1]) or (0, high[2] - low[2])
    return (min(low[0], -0.08) - 0.04, low[1] - 0.03, low[2] - 0.05), (max(high[0], 0.08) + 0.04, high[1] + 0.03, max(high[2], low[2] + longest) + 0.02)


def held(parts):
    """["LOOK: ..."] if a hand can't hold it at the origin. ValueError if there is nothing"""
    near = [spot for p in parts for face in p.faces for spot in crossing([p.spots[corner] for corner in face], -0.04, 0.04)]
    low, high = glb.box(parts)
    if not near or max(abs(low[k] + high[k]) / 2 for k in (0, 1)) > 0.6:
        raise ValueError(f"The hand holds it at the origin, and there it has nothing: it goes from {low[2]:.2f} to {high[2]:.2f} m, around {(low[0] + high[0]) / 2:.2f}, {(low[1] + high[1]) / 2:.2f}. Stand it upright with the grip at 0, 0, 0. "
                         "Nothing was made")
    (left, front), (right, back) = ([f(spot[k] for spot in near) for k in (0, 1)] for f in (min, max))
    thick = max(right - left, back - front)
    return ([f"LOOK: at the grip it is {100 * thick:.0f} cm thick, and a hand closes around 3 to 5"] if thick > 0.075 else []) + (
        [f"LOOK: the grip lies {100 * math.hypot((left + right) / 2, (front + back) / 2):.0f} cm beside the hand: its middle belongs to x 0 and y 0"] if math.hypot((left + right) / 2, (front + back) / 2) > 0.02 else [])


def crossing(spots, low, high):
    """The corners of a triangle between two heights, and where its edges cross them"""
    out = [p for p in spots if low <= p[2] <= high]
    for a, b in zip(spots, spots[1:] + spots[:1]):
        out += [tuple(p + (q - p) * (z - a[2]) / (b[2] - a[2]) for p, q in zip(a, b)) for z in (low, high) if min(a[2], b[2]) < z < max(a[2], b[2])]
    return out


# ---- the brush ---------------------------------------------------------------------------------------------------------------------------------------
def words_of(material):
    return re.sub(r"\s+", " ", re.sub(r"\.\d+$", "", material.name.lower()).replace("_", " ")).strip()


def is_light(material):
    return material.shines or bool(re.search(r"\b(?:glow\w*|shining|light)$|^(?:glowing|shining)\b", words_of(material)))


def made_of(material, main=""):
    """-> (paintbox.Stuff, the patterns on it, what these are made of, whether its name is known). The name says what it is, and Blender says the color, unless nobody chose one there. main: another color said since"""
    words, _, marks = words_of(material).partition(" with ")
    rgb = shown(material)
    named = paintbox.is_look(words)
    color = "" if material.color is None or named and max(rgb) - min(rgb) < 4 and 222 < rgb[0] < 236 else "#{:02x}{:02x}{:02x} ".format(*rgb)  # 0.8 is the gray of a new material
    kind = paintbox.color_in(words)[1].strip() if named else ""
    text = f"{main} {kind}" if main else f"{color}{kind}" if color else words
    stuff = paintbox.stuff(text.strip() if kind else f"{text.strip()} metal")
    try:
        patterns = tuple(paintbox.patterns_in(marks)) if marks else ()
    except ValueError:
        named, patterns = False, ()
    trim = paintbox.TRIMS.get(stuff.kind)
    fine = paintbox.Stuff(stuff.name, stuff.picture, max(0.2, stuff.meters * 0.3), stuff.kind, stuff.grain, False, stuff.wear, stuff.over, stuff.busy)  # one looks at a weapon from nearer than at a wall
    return fine, patterns, paintbox.stuff(trim) if trim and patterns else None, named


def shown(material):
    """(red, green, blue) of a material that is only a color, as one sees it"""
    return tuple(round(255 * (12.92 * v if v <= 0.00313 else 1.055 * min(1.0, v) ** (1 / 2.4) - 0.055)) for v in material.color[:3])


def lamp(material):
    """The material of what shines at night, in its full color"""
    rgb = shown(material) if material.color is not None and max(shown(material)) - min(shown(material)) > 25 else paintbox.color_in(words_of(material))[0] or (255, 226, 160)
    return glb.Material(words_of(material), (*(min(1.0, (v / max(rgb)) ** 2.2) for v in rgb), 1.0), None, True)


def painted(parts, lay, main=""):
    """[Part]: all that is only a color on one picture, painted as what it is called; each light, and what has a picture of its own, stay apart. lay: forge.flattened. main: a new color for what most of it is made of"""
    out, groups = [], {}
    for part in parts:
        if is_light(part.material):
            out.append(part.like(part.spots, part.normals, part.laid, part.faces, None, lamp(part.material)))
        elif part.material.picture is not None:
            out.append(part)
        else:
            groups.setdefault(words_of(part.material), []).append(part)
    if not groups:
        return out
    area = lambda part: sum(math.dist(part.spots[a], part.spots[b]) * math.dist(part.spots[a], part.spots[c]) for a, b, c in part.faces)
    most = max(groups, key=lambda name: sum(map(area, groups[name])))
    flat = {name: lay(some) for name, some in groups.items()}
    scale = min(DOTS, math.sqrt(512 * 512 * 0.7 / sum(w * h for _, (w, h) in flat.values())))
    tiles = []
    for n, (name, (whole, (wide, high))) in enumerate(flat.items()):
        stuff, patterns, trim, _ = made_of(groups[name][0].material, main if name == most else "")
        page = paintbox.painted(max(wide, 8 / scale), max(high, 8 / scale), scale, stuff, patterns, trim, unit=0.06, seed=n + 2, edges=(False,) * 4)[0].convert("RGB")
        tiles.append((whole, worn(page, whole, scale, paintbox.KINDS[stuff.kind][2])))
    return [on_one_page(tiles), *out]


def worn(page, whole, scale, much):
    """The picture with light along the edges that stick out, where hands and stones have been, and shadow in the corners. That is what makes the game's own weapons look painted"""
    light, dark = Image.new("L", page.size), Image.new("L", page.size)
    pens = ImageDraw.Draw(light), ImageDraw.Draw(dark)
    wide = max(2, round(scale * 0.004))
    for spots, outward in sharp(whole):
        pens[0 if outward else 1].line([(u * page.width, (1 - v) * page.height) for u, v in spots], fill=255, width=wide if outward else wide * 2)
    rough = paintbox.clouds(page.size, seed=11).point(lambda v: min(255, max(60, round((v - 70) * 2.2))))
    bright = ImageChops.multiply(light.filter(ImageFilter.GaussianBlur(wide * 0.35)), rough).point(lambda v: round(v * min(1.0, 0.35 + much)))
    page = Image.composite(page.point(lambda v: min(255, round(v * 1.5 + 34))), page, bright)
    return Image.composite(page.point(lambda v: round(v * 0.4)), page, dark.filter(ImageFilter.GaussianBlur(wide * 1.2)))


def sharp(whole):
    """[((place on the picture, place on the picture), whether it sticks out)] of the edges where a surface turns"""
    near, beside = lambda p: tuple(round(v, 4) for v in p), {}
    ways, middles = [], []
    for n, face in enumerate(whole.faces):
        a, b, c = (whole.spots[corner] for corner in face)
        u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
        ways.append(glb.unit((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])))
        middles.append([sum(row) / 3 for row in zip(a, b, c)])
        for one, two in zip(face, face[1:] + face[:1]):
            beside.setdefault(frozenset((near(whole.spots[one]), near(whole.spots[two]))), []).append((n, one, two))
    out = []
    for some in beside.values():
        for n, one, two in some:
            others = [m for m, *_ in some if m != n]
            turned = [m for m in others if sum(p * q for p, q in zip(ways[n], ways[m])) < SHARP]
            if turned or not others:
                out.append(((whole.laid[one], whole.laid[two]), not others or sum(p * (b - a) for p, a, b in zip(ways[n], middles[n], middles[turned[0]])) < 0))
    return out


def on_one_page(tiles):
    """[(Part laid from 0 to 1 on its own picture, that picture)] -> one Part on one picture, the tallest first"""
    gap, order = 4, sorted(tiles, key=lambda one: -one[1].height)
    wide = next(n for n in (64, 128, 256, 512, 1024, 2048) if n >= max(page.width for _, page in tiles) + gap and n * n >= 0.8 * sum((page.width + gap) * (page.height + gap) for _, page in tiles))
    x = y = row = 0
    places = []
    for _, page in order:
        if x + page.width + gap > wide:
            x, y, row = 0, y + row, 0
        places.append((x + gap // 2, y + gap // 2))
        x, row = x + page.width + gap, max(row, page.height + gap)
    high = next(n for n in (32, 64, 128, 256, 512, 1024, 2048, 4096) if n >= y + row)
    sheet, whole = Image.new("RGB", (wide, high), (90, 88, 86)), None
    for (part, page), (left, top) in zip(order, places):
        sheet.paste(page.resize((page.width + gap, page.height + gap)), (left - gap // 2, top - gap // 2))  # its edges go on around it, or what lies beside it would shine through from far away
        sheet.paste(page, (left, top))
        whole = whole or glb.Part(glb.Material("painted", (1, 1, 1, 1), sheet, False), [], [], [], [], part.name)
        first = len(whole.spots)
        whole.spots += part.spots
        whole.normals += part.normals
        whole.laid += [((left + u * page.width) / wide, 1 - (top + (1 - v) * page.height) / high) for u, v in part.laid]
        whole.faces += [tuple(first + corner for corner in face) for face in part.faces]
    return whole
