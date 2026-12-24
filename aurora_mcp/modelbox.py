"""New things for the game from 3D models (.glb): models, pictures, walk maps, table rows and blueprints, all for a hak of our own."""
import functools
import io
import math
import re

from nwn import gff
from nwn.gff import CExoLocString
from nwn.types import Gender, GenderedLanguage, Language

import glb
import hakbox
from terrain import found_file
from tilemix import dds

MOST = 20000  # triangles
STEP = 1.8  # m: what hangs higher than this is no obstacle


def short(name, most=16):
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
        names.append(name if n == 0 else f"{name}_{n}" if len(name) < 14 else f"{name[:13]}_{n}")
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


def sheet(parts, views=((30, 20), (-150, 20), (0, 0), (90, 0)), side=300):
    """How it looks, from several sides"""
    from PIL import Image
    page = Image.new("RGB", (side * len(views), side), "#20242e")
    for n, view in enumerate(views):
        page.paste(glb.draw(parts, (side - 8, side - 8), glb.angle(*view), back="#343a48"), (side * n + 4, 4))
    return page
