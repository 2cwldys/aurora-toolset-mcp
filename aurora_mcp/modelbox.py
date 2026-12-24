"""New things for the game from 3D models (.glb): models, pictures, walk maps, table rows and blueprints, all for a hak of our own."""
import functools
import io
import math
import re
import struct

from nwn import gff
from nwn.gff import CExoLocString
from nwn.types import Gender, GenderedLanguage, Language

import glb
import hakbox
from terrain import found_file
from tilebook import base as game
from tilemix import dds

MOST = 20000  # triangles
STEP = 1.8  # m: what hangs higher than this is no obstacle


def short(name, most=13):  # its pictures get _1, _2 behind it, and 16 is the most the game takes
    if not re.fullmatch(rf"[a-z][a-z0-9_]{{1,{most - 1}}}", name):
        raise ValueError(f"code: {name!r} can't be used. 2 to {most} small letters, digits and _, beginning with a letter, such as {'my_' + 'thing'[:most - 3]!r}")
    return name


def opened(path, height=None, up=2):
    """The parts of a .glb, as tall as wanted, and what to say about it"""
    parts, said = glb.read(path), []
    low, high = glb.box(parts)
    tall = high[up] - low[up]
    if tall < 1e-4 or max(b - a for a, b in zip(low, high)) < 1e-4:
        if height:
            raise ValueError("The model is flat, so a height can't be given. Scale it in Blender.")
    if height:
        parts = [p.moved(lambda q: tuple(c * height / tall for c in q)) for p in parts]
        low, high = glb.box(parts)
    many = sum(len(p.faces) for p in parts)
    if many > MOST:
        raise ValueError(f"The model has {many} triangles. The game's own have 100 to 2000; more than {MOST} are refused. Use Blender's Decimate, and paint details.")
    if many > 5000:
        said.append(f"It has {many} triangles, a lot for this game: use it once or twice in an area, not dozens of times.")
    said.insert(0, "Size {:.2f} x {:.2f} x {:.2f} m (wide, deep, tall), {} triangles.".format(*(b - a for a, b in zip(low, high)), many))
    return together(parts), said


def together(parts):
    """One part for each material"""
    out = {}
    for p in parts:
        if (whole := out.get(id(p.material))) is None:
            whole = out[id(p.material)] = glb.Part(p.material, [], [], [], [])
        at = len(whole.spots)
        whole.spots += p.spots
        whole.normals += p.normals
        whole.laid += p.laid
        whole.faces += [tuple(n + at for n in f) for f in p.faces]
    return list(out.values())


def pictures(parts, name):
    """[the picture's name for each part], {file: bytes}"""
    names, files = [], {}
    for n, part in enumerate(parts):
        names.append(name if n == 0 else f"{name}_{n}")
        files[f"{names[-1]}.dds"] = dds(part.material.image())
    return names, files


def smooth(part):
    """[the smoothing group of each face]: faces that share a spot and its normal are one surface; surfaces that touch get different groups"""
    root = list(range(len(part.faces)))

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n
    near = lambda v: tuple(round(c, 4) for c in v)
    first, touching = {}, {}
    for n, face in enumerate(part.faces):
        for c in face:
            key = near(part.spots[c]), tuple(round(v, 1) for v in part.normals[c])
            root[top(n)] = top(first.setdefault(key, n))
    for n, face in enumerate(part.faces):
        for c in face:
            touching.setdefault(near(part.spots[c]), set()).add(top(n))
    beside = {}
    for group in touching.values():
        for n in group:
            beside.setdefault(n, set()).update(group - {n})
    chosen = {}
    for n in sorted(beside, key=lambda n: -len(beside[n])):
        taken = {chosen.get(m) for m in beside[n]}
        chosen[n] = next((g for g in range(32) if g not in taken), 0)
    return [1 << chosen[top(n)] for n in range(len(part.faces))]


def rows(table):
    """-> its different rows, and for each old number the new one"""
    kept, at = {}, []
    for row in table:
        at.append(kept.setdefault(" ".join(f"{v:.5f}".rstrip("0").rstrip(".") for v in row), len(kept)))
    return list(kept), at


def mesh(part, name, parent, bitmap, more=()):
    """One node of a model as text"""
    keys, corner = {}, []
    for spot, normal in zip(part.spots, part.normals):  # corners stay apart where the surface has an edge
        corner.append(keys.setdefault((tuple(round(v, 5) for v in spot), tuple(round(v, 1) for v in normal)), len(keys)))
    laid, picture = rows(part.laid)
    light = "1 1 1" if part.material.shines else "0 0 0"
    clear = part.material.image().getchannel("A").getextrema()[0] < 250
    out = [f"node trimesh {name}", f"  parent {parent}", "  position 0 0 0", "  orientation 0 0 0 0", "  ambient 1 1 1", "  diffuse 1 1 1",
           "  specular 0 0 0", "  shininess 1", f"  selfillumcolor {light}", "  render 1", "  shadow 1", *(["  transparencyhint 1"] if clear else []),
           f"  bitmap {bitmap}", *more, f"  verts {len(keys)}", *("    " + " ".join(f"{v:.5f}" for v in spot) for spot, _ in keys),
           f"  tverts {len(laid)}", *(f"    {row} 0" for row in laid)]
    faces = [(tuple(corner[c] for c in f), g, tuple(picture[c] for c in f)) for f, g in zip(part.faces, smooth(part)) if len({corner[c] for c in f}) == 3]
    return "\n".join([*out, f"  faces {len(faces)}", *("    {} {} {}  {}  {} {} {}  1".format(*a, g, *t) for a, g, t in faces), "endnode"])


def dummy(name, parent, spot):
    return f"node dummy {name}\n  parent {parent}\n  position " + " ".join(f"{v:.4f}" for v in spot) + "\n  orientation 0 0 0 0\nendnode"


def model(name, nodes, kind="CHARACTER", over="NULL"):
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} {over}", f"classification {kind}", "setanimationscale 1", f"beginmodelgeom {name}",
                      f"node dummy {name}\n  parent NULL\nendnode", *nodes, f"endmodelgeom {name}", f"donemodel {name}", ""]).encode("ascii")


# ---- placeables ------------------------------------------------------------------
def hull(spots):
    """The polygon around some spots, against the clock"""
    spots = sorted(set((round(x, 3), round(y, 3)) for x, y in spots))
    if len(spots) < 3:
        return spots
    sides = []
    for way in (spots, spots[::-1]):
        side = []
        for p in way:
            while len(side) > 1 and (side[-1][0] - side[-2][0]) * (p[1] - side[-2][1]) - (side[-1][1] - side[-2][1]) * (p[0] - side[-2][0]) <= 1e-9:
                side.pop()
            side.append(p)
        sides += side[:-1]
    return sides


def feet(parts, highest=STEP):
    """The ground a thing stands on: a polygon for each part that is apart from the others below the height of a person. An arch can be walked through."""
    pieces, spot_of = [], {}
    root = []

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n
    for part in parts:
        for face in part.faces:
            corners, low = [part.spots[c] for c in face], []
            for a, b in zip(corners, corners[1:] + corners[:1]):  # only what is low
                if a[2] < highest:
                    low.append(a)
                if (a[2] < highest) != (b[2] < highest):
                    t = (highest - a[2]) / (b[2] - a[2])
                    low.append(tuple(p + t * (q - p) for p, q in zip(a, b)))
            if low:
                n = len(root)
                root.append(n)
                pieces.append([p[:2] for p in low])
                for p in low:
                    root[top(n)] = top(spot_of.setdefault(tuple(round(v, 3) for v in p), n))
    groups = {}
    for n, spots in enumerate(pieces):
        groups.setdefault(top(n), []).extend(spots)
    areas = [(hull(spots)) for spots in groups.values()]
    box = lambda s: (min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s))
    again = True
    while again:  # what overlaps or almost touches becomes one
        again = False
        for i in range(len(areas)):
            for j in range(i + 1, len(areas)):
                a, b = box(areas[i]), box(areas[j])
                if a[0] < b[2] + 0.1 and b[0] < a[2] + 0.1 and a[1] < b[3] + 0.1 and b[1] < a[3] + 0.1:
                    areas[i] = hull(areas[i] + areas.pop(j))
                    again = True
                    break
            if again:
                break
    size = lambda s: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(s, s[1:] + s[:1]))) / 2
    return [a for a in areas if len(a) > 2 and size(a) > 0.0025]


def walk_map(name, areas, low, high):
    """The .pwk: where nobody can walk, and where to stand to use it"""
    base, middle = f"{name}_pwk", (low[0] + high[0]) / 2
    spots, faces = [], []
    for area in areas:
        at = len(spots)
        spots += area
        faces += [(at, at + i, at + i + 1) for i in range(1, len(area) - 1)]
    ground = [] if not faces else ["\n".join([
        f"node trimesh {name}_wg", f"  parent {base}", "  position 0 0 0", "  orientation 0 0 0 0", "  bitmap NULL", f"  verts {len(spots)}",
        *(f"    {x:.3f} {y:.3f} 0.0" for x, y in spots), f"  faces {len(faces)}", *(f"    {a} {b} {c}  1  0 0 0  7" for a, b, c in faces), "endnode"])]
    return "\n".join([f"node dummy {base}\n  parent NULL\nendnode", *ground, dummy(f"{name[-3:]}_pwk_use01", base, (middle, low[1] - 0.45, 0)),
                      dummy(f"{name[-3:]}_pwk_use02", base, (middle, high[1] + 0.45, 0)), ""]).encode("ascii")


def placeable(code, title, path, height=None, solid=True, use="static", haks=(), table=None, cells=None):
    """-> ({file: bytes}, [what to say], [parts])"""
    code = short(code)
    parts, said = opened(path, height)
    low, high = glb.box(parts)
    if not (low[0] - 0.05 <= 0 <= high[0] + 0.05 and low[1] - 0.05 <= 0 <= high[1] + 0.05):
        parts = [p.moved(lambda q: (q[0] - (low[0] + high[0]) / 2, q[1] - (low[1] + high[1]) / 2, q[2])) for p in parts]
        low, high = glb.box(parts)
        said.append("Its origin was outside of it, so it was moved to the middle.")
    if abs(low[2]) > 0.02:
        said.append(f"Its lowest spot is {abs(low[2]):.2f} m {'above' if low[2] > 0 else 'under'} the ground, as it was modeled.")
    names, files = pictures(parts, code)
    middle, tall = ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2), high[2]
    nodes = [mesh(p, f"{code}_g{n}", code, bitmap) for n, (p, bitmap) in enumerate(zip(parts, names))]
    nodes += [dummy(f"{code}_{what}", code, spot) for what, spot in (
        ("hand", (middle[0], low[1], tall * 0.5)), ("head", (*middle, tall)), ("head_hit", (*middle, tall * 0.8)), ("impact", (*middle, tall * 0.5)),
        ("ground", (0, 0, 0)))]
    files[f"{code}.mdl"] = model(code, nodes)
    areas = feet(parts) if solid else []
    files[f"{code}.pwk"] = walk_map(code, areas, low, high)
    said.append(f"People walk around {'it' if len(areas) == 1 else f'its {len(areas)} separate parts, and between them where there is room'}." if areas else
                "People walk through it: it has no walk map." if not solid else "Nothing of it is in the way of people.")
    table = table or hakbox.read_table("placeables", haks)[0]
    row = put_row(table, "ModelName", code, {"Label": title.replace('"', "'"), "StrRef": None, "ModelName": code, "SoundAppType": 0, "ShadowSize": 1,
                                             "BodyBag": 0, "LowGore": None, "Static": 1, **(cells or {})})
    files["placeables.2da"] = table.data()
    say = {"static": (1, 0, 0), "usable": (0, 1, 0), "container": (0, 1, 1)}[use]
    files[f"{code}.utp"] = blueprint("utp", code, title, {"Appearance": row, "Static": say[0], "Useable": say[1], "HasInventory": say[2], "PortraitId": 0},
                                     "x3_plc_alchem1", "LocName")
    said.append(f"placeables.2da row {row}, blueprint {code}, {use}.")
    return files, said, parts


# ---- what is worn: one picture for all of it, named like the model ------------------
DYES = ("skin", "hair", "metal1", "metal2", "cloth1", "cloth2", "leather1", "leather2", "tattoo1", "tattoo2")  # as a .plt numbers them
PALETTES = ("skin01", "hair01", "armor01", "armor02", "cloth01", "cloth01", "leath01", "leath01", "tattoo01", "tattoo01")


def dye(material):
    """The number of the player's color a material stands for, by its name, or None"""
    name = re.sub(r"[ _.]", "", material.name.lower())
    return next((n for n, d in enumerate(DYES) if name.startswith(d)), None)


def one_sheet(parts, size=256):
    """All materials on one picture. -> (a Part with it, for a .plt also a picture of the numbers of the dyes, else None)
    What is repeated on the model is repeated on the sheet, so that every corner of the model finds its place."""
    from PIL import Image
    dyes = [dye(p.material) for p in parts]
    if any(d is not None for d in dyes) and None in dyes:
        raise ValueError("Some materials have the name of a player color and some don't: " + ", ".join(p.material.name for p in parts)
                         + f". It is all or none, because the game keeps both apart. Player colors: {', '.join(DYES)}")
    spans = []
    for p in parts:
        (u0, v0), (u1, v1) = (tuple(f(c[i] for c in p.laid) for i in (0, 1)) for f in (min, max))
        u0, v0 = math.floor(u0 * 64) / 64, math.floor(v0 * 64) / 64
        spans.append((u0, v0, max(u1 - u0, 1 / 64), max(v1 - v0, 1 / 64)))
    area = lambda p: sum(math.dist(p.spots[a], p.spots[b]) * math.dist(p.spots[a], p.spots[c]) for a, b, c in p.faces) ** 0.5
    order, room = sorted(range(len(parts)), key=lambda n: -area(parts[n])), {}

    def share(which, x, y, w, h):
        if len(which) == 1:
            room[which[0]] = x, y, w, h
            return
        whole, half, first = sum(area(parts[n]) for n in which), 0, []
        for n in which[:-1]:
            if first and half + area(parts[n]) / 2 > whole / 2:
                break
            first.append(n)
            half += area(parts[n])
        cut = min(0.85, max(0.15, half / whole))
        if w >= h:
            share(first, x, y, max(4, round(w * cut)), h)
            share(which[len(first):], x + max(4, round(w * cut)), y, w - max(4, round(w * cut)), h)
        else:
            share(first, x, y, w, max(4, round(h * cut)))
            share(which[len(first):], x, y + max(4, round(h * cut)), w, h - max(4, round(h * cut)))
    share(order, 0, 0, size, size)
    page, numbers, whole = Image.new("RGBA", (size, size), (128, 128, 128, 255)), Image.new("L", (size, size)), glb.Part(None, [], [], [], [])
    for n, p in enumerate(parts):
        (x, y, w, h), (u0, v0, du, dv), image = room[n], spans[n], p.material.image(256)
        across, down = max(2, round(du * image.width)), max(2, round(dv * image.height))
        scale = min(1, 1024 / max(across, down))
        tile = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))))
        cloth = Image.new("RGBA", (max(2, round(across * scale)), max(2, round(down * scale))))
        left, top = -round(u0 % 1 * tile.width), -round((1 - (v0 + dv)) % 1 * tile.height)
        for i in range(left, cloth.width, tile.width):
            for j in range(top, cloth.height, tile.height):
                cloth.paste(tile, (i, j))
        page.paste(cloth.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        if dyes[n] is not None:
            numbers.paste(dyes[n], (x, y, x + w, y + h))
        at = len(whole.spots)
        whole.spots += p.spots
        whole.normals += p.normals
        whole.laid += [((x + 1 + (u - u0) / du * (w - 2)) / size, 1 - (y + h - 1 - (v - v0) / dv * (h - 2)) / size) for u, v in p.laid]
        whole.faces += [tuple(i + at for i in f) for f in p.faces]
    whole.material = glb.Material("sheet", (1, 1, 1, 1), page, False)
    if None in dyes:
        return whole, None
    gray = page.convert("L")
    for n, p in enumerate(parts):  # the color itself comes from the player: here only light and dark, around the middle of the palette
        x, y, w, h = room[n]
        piece = gray.crop((x, y, x + w, y + h))
        mean = sum(piece.histogram()[v] * v for v in range(256)) / (w * h)
        gray.paste(piece.point(lambda v: round(min(235, max(20, 125 + (v - mean) * 1.4)))), (x, y))
    whole.material.picture = Image.merge("RGBA", (gray, gray, gray, Image.new("L", gray.size, 255)))
    return whole, numbers


def plt(light, numbers, clear=None):
    """A picture that takes the player's colors, as a .plt: light and dark, and the number of the color. clear: 0 where nothing is"""
    from PIL import Image
    rows = [i.convert("L").transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() for i in (light, numbers, clear or Image.new("L", light.size, 1))]
    out = bytearray()
    for v, n, there in zip(*rows):
        out += bytes((min(v, 254), n)) if there else b"\xff\0"
    return b"PLT V1  " + struct.pack("<4I", 10, 0, *light.size) + bytes(out)


def worn(parts, name, size=256):
    """For what is worn: -> (a Part with one picture, {the picture's file: bytes}, the numbers of the colors or None)"""
    whole, numbers = one_sheet(parts, size)
    picture = whole.material.picture
    return whole, {f"{name}.dds": dds(picture)} if numbers is None else {f"{name}.plt": plt(picture, numbers)}, numbers


def in_colors(whole, numbers, colors):
    """The same Part as somebody with these colors wears it"""
    if numbers is None:
        return whole
    return glb.Part(glb.Material("dyed", (1, 1, 1, 1), dyed(whole.material.picture, numbers, colors), False), whole.spots, whole.normals, whole.laid, whole.faces)


@functools.lru_cache
def palette_row(number, color):
    """The 256 shades of one of the player's colors"""
    from PIL import Image
    page = Image.open(io.BytesIO(found_file(f"pal_{PALETTES[number]}.tga")[0])).convert("RGB")
    return [page.getpixel((x, min(color, page.height - 1))) for x in range(256)]


def dyed(light, numbers, colors):
    """How it looks in these colors: {dye: number of the color}"""
    from PIL import Image
    out, rows = Image.new("RGBA", light.size), {}
    dots = []
    for v, n in zip(light.convert("L").tobytes(), numbers.tobytes()):
        if n not in rows:
            rows[n] = palette_row(n, colors.get(DYES[n], 0))
        dots.append((*rows[n][v], 255))
    out.putdata(dots)
    return out


# ---- items -----------------------------------------------------------------------
SLOT = 32  # pixels of one square of the inventory
UPRIGHT = lambda p: (p[1], p[2], p[0])  # in the hand: the blade along y, its flat side to x
FACING = lambda p: (-p[0], -p[1], p[2])  # on the body: people look to +y


def taken(hak, haks):
    """The names of all files the module has: the game's, those of its haks and of ours"""
    names = set(game())
    for one in {hak, *haks}:
        names |= set(hakbox.files_of(hakbox.hak_path(one), missing=()))
    return names


def field(data, name):
    """(value, how many entries if it is a list) of one simple field of a blueprint, without reading the rest: there are thousands to look at"""
    _, _, fields, many, labels, count, _, _, _, _, lists = struct.unpack_from("<11I", data, 8)
    at = data.find(name.encode().ljust(16, b"\0"), labels, labels + 16 * count)
    if at < 0:
        return None, 0
    label = (at - labels) // 16
    for n in range(many):
        kind, which, value = struct.unpack_from("<3I", data, fields + 12 * n)
        if which == label:
            return value, struct.unpack_from("<I", data, lists + value)[0] if kind == 15 else 0
    return None, 0


@functools.lru_cache
def plain_items():
    """{number of a base item: a plain blueprint of the game with it}"""
    out = {}
    for name in sorted(n for n in game() if n.endswith(".uti") and n.startswith("nw_") and not n.startswith("nw_hen_")):
        data = game()[name]
        kind, magic = field(data, "BaseItem")[0], field(data, "PropertiesList")[1]
        if kind is not None and (kind not in out or magic < out[kind][0]):
            out[kind] = magic, name[:-4]
    return {kind: name for kind, (_, name) in out.items()}


def color_icon(whole, numbers, size, view):
    """An icon that takes the player's colors, as a .plt"""
    from PIL import Image, ImageChops, ImageFilter
    inner, drawn = (size[0] - 4, size[1] - 4), []
    flat = Image.merge("RGBA", (numbers.point(lambda v: v * 25),) * 3 + (Image.new("L", numbers.size, 255),))
    for picture, shines in ((whole.material.picture, False), (flat, True)):
        part = glb.Part(glb.Material("x", (1, 1, 1, 1), picture, shines), whole.spots, whole.normals, whole.laid, whole.faces)
        page = Image.new("RGBA", size)
        page.paste(glb.draw([part], inner, glb.angle(*view), margin=0, soft=not shines), (2, 2))
        drawn.append(page)
    solid = drawn[0].getchannel("A").point(lambda v: 255 if v > 100 else 0)
    solid = ImageChops.multiply(solid, drawn[1].getchannel("A").point(lambda v: 255 if v else 0))
    edge = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    light, which = drawn[0].convert("L"), drawn[1].getchannel("R").point(lambda v: round(v / 25))
    light.paste(8, mask=edge)
    which.paste(2, mask=edge)
    return plt(light, which, ImageChops.add(solid, edge))


def icon(parts, size, view):
    """The picture in the inventory: the model on nothing, with a dark line around it as the game's have"""
    from PIL import Image, ImageChops, ImageFilter
    small = glb.draw(parts, (size[0] - 4, size[1] - 4), glb.angle(*view), margin=0)
    page = Image.new("RGBA", size)
    page.paste(small, (2, 2))
    solid = page.getchannel("A").point(lambda v: 255 if v > 100 else 0)
    edge = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    out = Image.new("RGBA", size)
    out.paste((12, 10, 14, 255), mask=edge)
    out.paste(page.convert("RGB"), mask=solid)
    return out


def tga(picture):
    out = io.BytesIO()
    picture.save(out, "TGA")
    return out.getvalue()


def checked_colors(colors):
    """{"metal1": 3, ...}: numbers of the game's palettes"""
    for name, value in (colors or {}).items():
        if name not in DYES[2:8] or not 0 <= int(value) <= 175:
            raise ValueError(f"colors: {name}={value} can't be used. Names: {', '.join(DYES[2:8])}, each 0 to 175, as in the color window of the toolset")
    return {name: int(value) for name, value in (colors or {}).items()}


def color_fields(colors):
    return {f"{name[:-1].capitalize()}{name[-1]}Color": gff.Byte(colors.get(name, 0)) for name in DYES[2:8]}


def base_item(table, wanted):
    """The row of a base item by its label, such as longsword, or its number"""
    at = table.column("label")
    rows = [n for n, r in enumerate(table.rows) if str(n) == str(wanted).strip() or (r[at] or "").lower() == str(wanted).lower().replace(" ", "")]
    if not rows or not table.rows[rows[-1]][table.column("ItemClass")]:
        raise ValueError(f"There is no base item {wanted!r}. There are: " + ", ".join(sorted({r[at] for r in table.rows if r[at] and r[table.column('ItemClass')]})))
    return rows[-1]


def item(code, title, path, base, hak, haks=(), height=None, view=None, about=None, colors=None, table=None):
    """-> ({file: bytes}, [what to say], [parts], its icon)"""
    code = short(code)
    table = table or hakbox.read_table("baseitems", haks)[0]
    row = base_item(table, base)
    cell = lambda name: table.rows[row][table.column(name)]
    kind, made_as, slots = cell("ItemClass").lower(), int(cell("ModelType") or 0), (int(cell("InvSlotWidth")), int(cell("InvSlotHeight")))
    if made_as == 3:
        raise ValueError("Armor is made of parts of the body, which these tools can't make yet")
    if kind == "cloak":
        raise ValueError("Cloaks move with the body in a way these tools can't make yet")
    parts, said = opened(path, height)
    weapon, on_body = kind.startswith("w"), kind == "helm"
    held = weapon or kind.startswith("ashi") or kind in ("ashsw", "ashlw", "ashto") or kind.startswith("it_torch")
    names, exists = taken(hak, haks), None
    mine = hakbox.hak_path(hak)
    if f"{code}.uti" in hakbox.files_of(mine, missing=()):
        before = gff.read(io.BytesIO(hakbox.contents(mine)[f"{code}.uti"]))[0]
        exists = before["ModelPart1"] if before["BaseItem"] == row else None
    letters = ("_b", "_m", "_t") if made_as == 2 else ("",)
    free = lambda n: not any(f"{pre}{kind}{part}_{n:03}.{end}" in names for part in letters for pre in ("", "i") for end in ("mdl", "tga", "dds", "plt"))
    numbers = [shape * 10 + 1 for shape in range(1, 26)] if made_as == 2 else [*range(max(1, int(cell("MinRange") or 0)), 256)]  # as the toolset counts
    number = exists or next((n for n in numbers if free(n)), None)
    if not number:
        raise ValueError(f"All numbers for the look of a {base} are taken")
    colors, numbers = checked_colors(colors), None
    if on_body:
        whole, files, numbers = worn(parts, f"{kind}_{number:03}")
        parts, pics = [whole], [f"{kind}_{number:03}"]
    else:
        pics, files = pictures(parts, code)
    turned = [p.moved(change, change) for p in parts] if (change := UPRIGHT if held else FACING if on_body else None) else parts
    low, high = glb.box(parts)
    if held and not low[2] <= 0.05 <= high[2]:
        said.append(f"The hand holds it at the origin, but the model goes from {low[2]:.2f} to {high[2]:.2f} m: move the grip to 0 in Blender.")
    if not held and not on_body and abs(low[2]) > 0.01:
        turned = [p.moved(lambda q: (q[0], q[1], q[2] - low[2])) for p in turned]  # it lies on the ground
    look = view or ((0, 0) if held else (25, 15))
    seen = [in_colors(parts[0], numbers, colors)] if on_body else parts
    shown = icon(seen, (slots[0] * SLOT, slots[1] * SLOT), look)
    from PIL import Image
    nothing = tga(Image.new("RGBA", shown.size))
    lies = weapon or made_as != 2  # potions and boots have no model of their own, only an icon
    for part in letters:
        name = f"{kind}{part}_{number:03}"
        full = part in ("", "_m")  # all of it is the middle part, the other two are empty
        if numbers is None:
            files[f"i{name}.tga"] = tga(shown) if full else nothing
        else:
            files[f"i{name}.plt"] = color_icon(parts[0], numbers, shown.size, look)
        if lies:
            files[f"{name}.mdl"] = model(name, [mesh(p, f"{name}_g{n}", name, bitmap) for n, (p, bitmap) in enumerate(zip(turned, pics))] if full else [],
                                         "ITEM" if numbers is None else "CHARACTER")
    if not lies:
        files = {n: data for n, data in files.items() if n.endswith(".tga")}
    values = {"BaseItem": gff.Int(row), "ModelPart1": gff.Byte(number), "Identified": gff.Byte(1), "AddCost": gff.Dword(0), "PropertiesList": gff.List([])}
    if made_as == 2:
        values |= {"ModelPart2": gff.Byte(number), "ModelPart3": gff.Byte(number)}
    if made_as == 1:
        values |= color_fields(colors)
    files[f"{code}.uti"] = blueprint("uti", code, title, values, plain_items().get(row) or next(iter(plain_items().values())), "LocalizedName", about)
    said += [f"A {cell('label')} (base item {row}), look {number}, {slots[0]} x {slots[1]} squares in the inventory, blueprint {code}.",
             "On the ground it is the same model." if lies else f"On the ground it looks like every {cell('label')}: the game has only icons for those."]
    if numbers is not None:
        said.append("It takes the colors of the item: they are chosen in its properties in the toolset, or with colors here.")
    return files, said, seen, shown


def put_row(table, key, code, cells):
    """Changes the row of an earlier version of this thing, or adds one. -> its number"""
    at = table.column(key)
    row = next((n for n in range(len(table.rows) - 1, -1, -1) if (table.rows[n][at] or "").lower() == code), "new")
    there = {c.lower() for c in table.columns}
    hakbox.change_table(table, [{"row": row, "set": {k: v for k, v in cells.items() if k.lower() in there}}])
    return len(table.rows) - 1 if row == "new" else row


@functools.lru_cache
def original_blueprint(file):
    return found_file(file)[0]


def blueprint(ending, code, title, values, like, name_field, about=None):
    """A blueprint made from one of the game's, as bytes. Every value keeps the kind the game wants."""
    fields, kind = gff.read(io.BytesIO(original_blueprint(f"{like}.{ending}")))
    said = lambda text: CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): text})
    values = {"TemplateResRef": code, "Tag": code.upper(), name_field: said(title), "Comment": "", **values}
    for field in ("Description", "DescIdentified"):
        if field in fields:
            fields[field] = said(about or "")
    for field, value in values.items():
        fields[field] = type(fields[field])(value) if field in fields and not isinstance(value, (list, CExoLocString)) else value
    out = io.BytesIO()
    gff.write(out, fields, kind)
    return out.getvalue()


def sheet(parts, views=((30, 20), (-150, 20), (0, 0), (90, 0)), side=300, icon=None):
    """How it looks, from several sides"""
    from PIL import Image
    page = Image.new("RGB", (side * (len(views) + bool(icon)), side), "#20242e")
    if icon:  # as in the inventory, twice as large
        size = icon.width * 2, icon.height * 2
        page.paste("#4a3f33", (side * len(views) + 4, 4, side * len(views) + side - 4, side - 4))
        page.paste(icon.resize(size, Image.Resampling.NEAREST), (side * len(views) + (side - size[0]) // 2, (side - size[1]) // 2), icon.resize(size, Image.Resampling.NEAREST))
    for n, view in enumerate(views):
        page.paste(glb.draw(parts, (side - 8, side - 8), glb.angle(*view), back="#343a48"), (side * n + 4, 4))
    return page
