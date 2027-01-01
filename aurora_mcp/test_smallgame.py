"""A small made-up game, as files: a keep over a cave that can be built, furniture for it, and people with what they wear and hold. So whole wishes are played on any computer, also on GitHub, where no game is:
for results that are kept (kept.py, "world: test_smallgame.world"), and for how long they take (workflow_harness/speed.py). Everything in it is a box or a number that somebody made up."""
import contextlib
import array
import colorsys
import functools
import io
import itertools
import json
import math
import random
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff
from nwn.types import FileMagic
from PIL import Image

import aurora_mcp
import furniture
import gamemodels
import gamesounds
import gear
import glb
import hakbox
import loadpane
import modelbox
import modeltext
import moves
import outside
import paintbox
import paper
import skeletons
import tilebook
import walk
import wavebox
import whole
from module_check import load_gff, packed
from terrain import Tileset

CORNERS, SIDES, HIGH = ("TopLeft", "TopRight", "BottomRight", "BottomLeft"), ("Top", "Right", "Bottom", "Left"), 3.4  # of the walls, in meters
QUARTERS = (0, 5), (5, 5), (5, 0), (0, 0)  # the southwest corner of the quarter that belongs to each corner
SIZES = {"long table": (5.2, 1.5, 0.9), "table": (2.2, 1.2, 0.9), "round table": (1.6, 1.6, 0.9), "side table": (1.4, 0.7, 0.9), "bench": (2.4, 0.5, 0.5), "pew": (2.6, 0.7, 1), "throne": (1.3, 1.1, 2.3), "chair": (0.6, 0.6, 1.1),
         "stool": (0.5, 0.5, 0.5), "rug": (3, 2, 0.02), "round rug": (5, 5, 0.02), "runner": (2, 5.6, 0.02), "fireplace": (2.6, 1, 2.6), "bed": (1.2, 2.2, 0.8), "large bed": (2, 2.4, 1.6), "desk": (1.8, 0.9, 0.9),
         "bar": (4.4, 1, 1.1), "statue": (1, 1, 2.6), "plate": (0.3, 0.3, 0.05), "cup": (0.1, 0.1, 0.15), "candle": (0.1, 0.1, 0.3), "chest": (1, 0.6, 0.7), "bookcase": (1.5, 0.5, 2.2)}


# ---- its ground --------------------------------------------------------------------------------
def ground(corners, edges):
    """Where one can walk on a tile, {(column, row)} of its 10 x 10 squares: quarters of floor, and passages that meet in the middle"""
    free = {(x + a, y + b) for what, (x, y) in zip(corners, QUARTERS) if what == "Floor" for a in range(5) for b in range(5)}
    ways = [[(x, y) for x in (4, 5) for y in range(4, 10)], [(x, y) for x in range(4, 10) for y in (4, 5)], [(x, y) for x in (4, 5) for y in range(6)], [(x, y) for x in range(6) for y in (4, 5)]]
    return free.union(*(way for way, what in zip(ways, edges) if what))


def tiles():
    """[(corners, edges, doors, name of the building)]: each way in which rock, floor and water meet, with every passage through the rock"""
    out, known = [], set()
    for corners in itertools.product(("Wall", "Floor", "Water"), repeat=4):
        rock = [side for side in range(4) if corners[side] == corners[(side + 1) % 4] == "Wall"]
        for those in (some for many in range(len(rock) + 1) for some in itertools.combinations(rock, many)):
            edges = tuple("Corridor" if side in those else "" for side in range(4))
            if not {(corners[n:] + corners[:n], edges[n:] + edges[:n]) for n in range(4)} & known:
                known.add((corners, edges))
                out.append((corners, edges, (), ""))
    end = ("Wall",) * 4, ("Corridor", "", "", "")
    return out + [(*end, ((0, -4),), "Exit 1"), (*end, ((0, -4),), "Stairs Down 1"), (*end, (), "Storage Room 1")]


def mesh(name, faces, picture, on="keep", at=(0, 0, 0), bones=None):
    """A part of a model as text. faces: [three corners]. on, at: what it hangs on, and where. bones: {corner: the one that it follows}"""
    spots = [spot for corners in faces for spot in corners]
    return "\n".join([f"node {'skin' if bones else 'trimesh'} {name}", f"  parent {on}", "  position %g %g %g" % at, "  orientation 0 0 0 0", f"  bitmap {picture}", "  render 1", "  ambient 1 1 1", "  diffuse 1 1 1", f"  verts {len(spots)}",
                      *("    %g %g %g" % spot for spot in spots), f"  tverts {len(spots)}", *("    %g %g 0" % (x / 2 + y / 7, z / 2 + y / 3) for x, y, z in spots), *([f"  weights {len(spots)}", *(f"    {bones[spot]} 1" for spot in spots)] if bones else []), f"  faces {len(faces)}",
                      *(f"    {3 * n} {3 * n + 1} {3 * n + 2} 1 {3 * n} {3 * n + 1} {3 * n + 2} 1" for n in range(len(faces))), "endnode"])


def model(name, *parts, root="keep"):
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} NULL", "classification TILE", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {root}", "  parent NULL", "endnode", *parts, f"endmodelgeom {name}", f"donemodel {name}", ""]).encode()


def square(a, b, c, d):
    return [(a, b, c), (a, c, d)]


def box(wide, deep, high, low=0.0):
    x, y, z = wide / 2, deep / 2, low + high
    ring = [(-x, -y), (x, -y), (x, y), (-x, y)]
    return [*square(*((*one, z) for one in ring)), *(face for a, b in zip(ring, ring[1:] + ring[:1]) for face in square((*a, low), (*b, low), (*b, z), (*a, z)))]


def listed(code, name, terrains, crossers, every, inside=1):
    """{name: bytes} of a tileset's list and of its palette. every: as tiles() gives them, the model of each is CODE_NUMBER"""
    text = [f"[GENERAL]\nName={code.upper()}\nInterior={inside}\nDefault={terrains[0]}\nBorder={terrains[0]}\nFloor=Floor\nUnlocalizedName={name}\nHasHeightTransition=0\nTransition=5",
            f"[TERRAIN TYPES]\nCount={len(terrains)}", *(f"[TERRAIN{n}]\nName={one}" for n, one in enumerate(terrains)), f"[CROSSER TYPES]\nCount={len(crossers)}", *(f"[CROSSER{n}]\nName={one}" for n, one in enumerate(crossers)),
            "[PRIMARY RULES]\nCount=0", f"[TILES]\nCount={len(every)}"]
    for n, (corners, edges, doors, _) in enumerate(every):
        text += [f"[TILE{n}]\nModel={code}_{n}\nDoors={len(doors)}", *(f"{corner}={what}\n{corner}Height=0" for corner, what in zip(CORNERS, corners)), *(f"{side}={what}" for side, what in zip(SIDES, edges)),
                 *(f"[TILE{n}DOOR{k}]\nType=0\nX={x}\nY={y}\nZ=0\nOrientation=0" for k, (x, y) in enumerate(doors))]
    groups = [(one, n) for n, (*_, one) in enumerate(every) if one]
    text += [f"[GROUPS]\nCount={len(groups)}", *(f"[GROUP{k}]\nName={one}\nRows=1\nColumns=1\nTile0={n}" for k, (one, n) in enumerate(groups))]
    folder = lambda number, title, its: gff.Struct(0, NAME=gff.CExoString(title), ID=gff.Byte(number), LIST=gff.List([gff.Struct(0, NAME=gff.CExoString(said), RESREF=gff.ResRef(one)) for one, said in its]))
    shelves = [folder(1, "Features", [(f"{code}_{n}", one) for one, n in groups]), folder(2, "Groups", []), folder(3, "Terrain", [(one.lower(), one) for one in (*terrains, *crossers)])]
    return {f"{code}.set": "\n".join(text).encode(), f"{code}palstd.itp": packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List(shelves)), FileMagic(b"ITP "))}


def squares(some, z):
    """Triangles of these of its 10 x 10 squares"""
    return [face for x, y in sorted(some) for face in square((x - 5, y - 5, z), (x - 4, y - 5, z), (x - 4, y - 4, z), (x - 5, y - 4, z))]


def walked(name, free, rest):
    """Its walk map: on the squares that are free one can walk, on the rest not"""
    spots, faces = [], []
    for some, kind in ((free, 0), (rest, 1)):
        for x, y in sorted(some):
            faces += [f"  {len(spots)} {len(spots) + 1} {len(spots) + 2} 1 0 0 0 {kind}", f"  {len(spots)} {len(spots) + 2} {len(spots) + 3} 1 0 0 0 {kind}"]
            spots += [(x - 5, y - 5), (x - 4, y - 5), (x - 4, y - 4), (x - 5, y - 4)]
    return "\n".join([f"beginwalkmeshgeom {name}", "node aabb walk", f"  parent {name}", "  position 0 0 0", "  orientation 0 0 0 0", f"  verts {len(spots)}", *(f"  {x} {y} 0" for x, y in spots),
                      f"  faces {len(faces)}", *faces, "endnode", f"endwalkmeshgeom {name}", ""]).encode()


def littered():
    """{name: bytes} for a hak: the same tileset, but its open floor has a second look, with a block of stone on it"""
    usual, now = tileset(), tileset([(("Floor",) * 4, ("",) * 4, (), "")])
    return {name: data for name, data in now.items() if usual.get(name) != data}


def lit():
    """{name: bytes} for a hak: the same tileset, but where it has floor all over a tile has two main lights, a lamp and a wheel that turns, and light has its colors"""
    parts = [f"node light {{0}}{end}\n  parent keep\n  position {x} 0 {z}\n  radius {radius}\n  color 0 0 0\nendnode" for end, x, z, radius in (("ml1", -2, 3, 14), ("ml2", 2, 3, 14), ("sl1", 3, 1.5, 7))]
    turns = "newanim animloop01 {0}\n  length 2\n  transtime 0.25\n  animroot keep\n  node dummy keep\n    parent NULL\n  endnode\ndoneanim animloop01 {0}"
    out = {"lightcolor.2da": light_colors(), "fx_flame01.mdl": model("fx_flame01", mesh("flame", box(0.1, 0.1, 0.3), "keep_wood"))}
    for n, (corners, edges, _, _) in enumerate(tiles()):
        if set(corners) == {"Floor"} and not any(edges):
            name = f"tkeep_{n}"
            text = tileset()[f"{name}.mdl"].decode()
            out[f"{name}.mdl"] = text.replace(f"endmodelgeom {name}", "\n".join([*(part.format(name) for part in parts), f"endmodelgeom {name}", turns.format(name)])).encode()
    return out


def tileset(more=()):
    """{name: bytes} of the tileset tkeep: its list, and each tile as it is seen and as one walks on it. more: tiles that stand behind the usual ones, each with a block of stone on it"""
    usual, files = tiles(), {}
    every = [*usual, *more]
    for n, (corners, edges, _, _) in enumerate(every):
        stone = {(4, 4), (5, 4), (4, 5), (5, 5)} if n >= len(usual) else set()
        free = ground(corners, edges) - stone
        wet = {(x + a, y + b) for what, (x, y) in zip(corners, QUARTERS) if what == "Water" for a in range(5) for b in range(5)} - free - stone
        walls = [face for x, y in sorted(free | wet) for dx, dy, a, b in ((1, 0, (1, 1), (1, 0)), (-1, 0, (0, 0), (0, 1)), (0, 1, (0, 1), (1, 1)), (0, -1, (1, 0), (0, 0))) if 0 <= x + dx < 10 and 0 <= y + dy < 10 and (x + dx, y + dy) not in free | wet
                 for face in square((x + a[0] - 5, y + a[1] - 5, 0), (x + b[0] - 5, y + b[1] - 5, 0), (x + b[0] - 5, y + b[1] - 5, HIGH), (x + a[0] - 5, y + a[1] - 5, HIGH))]
        rock = {(x, y) for x in range(10) for y in range(10)} - free - wet - stone
        files[f"tkeep_{n}.mdl"] = model(f"tkeep_{n}", *(mesh(part, faces, picture) for part, faces, picture in (("floor", squares(free, 0), "keep_floor"), ("water", squares(wet, -0.2), "keep_water"), ("walls", walls, "keep_wall"), ("rock", squares(rock, HIGH), "keep_black"), ("stone", box(2, 2, 1.2) if stone else [], "keep_wall")) if faces))
        files[f"tkeep_{n}.wok"] = walked(f"tkeep_{n}", free, wet | rock | stone)
    return files | listed("tkeep", "Keep", ("Wall", "Floor", "Water"), ("Corridor",), every)


# ---- its furniture --------------------------------------------------------------------------------
THING = dict(Comment=gff.CExoString(""), Description=whole.words(""), Conversation=gff.ResRef(""), Faction=gff.Dword(1), Hardness=gff.Byte(5), HP=gff.Short(15), CurrentHP=gff.Short(15), PortraitId=gff.Word(0),
             **{name: gff.Byte(0) for name in ("AnimationState", "BodyBag", "Fort", "HasInventory", "Interruptable", "Lockable", "Locked", "Plot", "Ref", "Type", "Useable", "Will")},
             **{name: gff.ResRef("") for name in ("OnClick", "OnClosed", "OnDamaged", "OnDeath", "OnHeartbeat", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnSpellCastAt", "OnUnlock", "OnUsed", "OnUserDefined")})


UNSEEN = "plc_invisobj"
ADDED = "plc_freetorch",  # what the engine came to know after results were kept: it stands behind all others, for rows are known by their number (a statue became a well)


def pieces():
    """{name: bytes}: each piece that the engine knows by its name, as a box, and what nobody sees, for a bench has a seat for each person"""
    codes, files = [*sorted({*furniture.ROLE_OF} - {*ADDED}), UNSEEN, *ADDED], {}
    for n, code in enumerate(codes):
        role = furniture.ROLE_OF.get(code, "")
        hangs = 1.7 if role in ("banner", "great banner", "painting", "trophy", "shield", "torch") else 0.0
        files |= paper.prints("placeable", {code: code}, Appearance=gff.Dword(n), Static=gff.Byte(1), **THING)
        files[f"{code}.mdl"] = model(code, mesh("box", box(*SIZES.get(role, (0.9, 0.7, 1.0)), hangs), "keep_wood")) if role else model(code)
    rows = "".join(f"{n} {code} **** {code} **** 0 0 0\r\n" for n, code in enumerate(codes))
    palette = {name: data for name, data in paper.prints("placeable", {code: code for code in codes}).items() if name.endswith(".itp")}
    return files | palette | {"placeables.2da": f"2DA V2.0\r\n\r\n Label StrRef ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ\r\n{rows}".encode()}


def picture(color, side=64, seed=0):
    """A little rough, as a real one is"""
    page, luck = Image.new("RGB", (side // 4, side // 4)), random.Random(seed)
    page.putdata([tuple(max(0, min(255, part + luck.randint(-14, 14))) for part in color) for _ in range(page.width * page.height)])
    return as_file(page.resize((side, side), Image.Resampling.BICUBIC))


def as_file(page):
    out = io.BytesIO()
    page.save(out, "TGA")
    return out.getvalue()


def pictures():
    """{name: bytes}: one for the ground, the walls and each material that the engine knows, and the charts of all dyes: 16 hues in each row, darker from row to row"""
    files = {f"keep_{name}.tga": picture(color) for name, color in {"floor": (130, 110, 90), "wall": (140, 130, 120), "water": (40, 90, 150), "wood": (110, 60, 30)}.items()} | {"keep_black.tga": as_file(Image.new("RGB", (8, 8)))}
    for n, (_, name, _, color, *_) in enumerate((*paintbox.STUFF, *(row for row in paintbox.known().stuff if row[1] not in {one[1] for one in paintbox.STUFF}))):
        files.setdefault(f"{name}.tga", picture(color or (120, 110, 100), seed=n))
    page = Image.new("RGBA", (256, 176))
    page.putdata([(*(round(255 * part * (0.4 + 0.6 * x / 255)) for part in colorsys.hsv_to_rgb(n % 16 / 16, 0.85, 1 - n // 16 / 13)), 255) for n in range(176) for x in range(256)])
    return files | {f"pal_{name}.tga": as_file(page) for name in sorted({*modelbox.PALETTES})}


def tables():
    light = "2DA V2.0\r\n\r\n RED GREEN BLUE TOOLSETRED TOOLSETGREEN TOOLSETBLUE\r\n" + "".join(f"{n}" + f" {n / 31:.2f}" * 6 + "\r\n" for n in range(32))
    names = ["LABEL", "DAYNIGHT", *(f"{sky}_{part}_{c}" for sky in ("LIGHT", "DARK") for part in ("AMB", "DIFF", "FOG") for c in ("RED", "GREEN", "BLUE")), "LIGHT_SHADOWS", "DARK_SHADOWS", "LIGHT_FOG", "DARK_FOG", "WIND", "SNOW", "RAIN", "LIGHTNING", "SHADOW_ALPHA",
             *(f"{kind}_COLOR{k}" for kind in ("MAIN1", "MAIN2", "SECONDARY") for k in range(1, 5))]
    row = lambda n: [f"Scheme{n}", "night" if n > 11 else "cycle", *["0.2"] * 18, "0", "0", "0", "3", "1", "0", "0", "0", "0.5", *(str(n if k == 1 else 0) for _ in range(3) for k in range(1, 5))]
    return {"keep_door.mdl": model("keep_door", mesh("leaf", box(2, 0.2, 2.8), "keep_wood")), "genericdoors.2da": table("Label StrRef ModelName BlockSight VisibleModel", "Wooden 1 keep_door 1 1"), "surfacemat.2da": b"2DA V2.0\r\n\r\n Label Walk\r\n0 Stone 1\r\n1 Rock 0\r\n", "lightcolor.2da": light.encode(),
            "environment.2da": ("2DA V2.0\r\n\r\n " + " ".join(names) + "\r\n" + "".join(f"{n} {' '.join(row(n))}\r\n" for n in range(26))).encode(),
            **{f"{name}.2da": (f"2DA V2.0\r\n\r\n Description Resource DisplayName\r\n" + "".join(f"{n} **** {name}_{n} {name}_{n}\r\n" for n in range(100))).encode() for name in ("ambientsound", "ambientmusic")}}


# ---- its weapons --------------------------------------------------------------------------------
GLOWS = ("Acid", "acid"), ("Cold", "frost"), ("Electrical", "elect"), ("Fire", "fire"), ("Sonic", "sonic"), ("Holy", "holy"), ("Evil", "neg")
PAINTS = {"steel": (150, 152, 160, 90), "gold": (205, 160, 50, 200), "copper": (170, 96, 60, 200), "dark": (60, 60, 66, 120), "wrap": (96, 60, 36, 255), "wood": (124, 84, 44, 255), "red": (190, 20, 24, 200), "white": (225, 225, 220, 255)}
# the parts of each kind, as boxes: (what it is of, how wide, from where to where along the weapon, how thick). x goes through the blade, y along the weapon, z across the blade
SWORD = lambda long, wide: {"t": (("steel", wide, 0, long, 0.02), ("trim", 0.2, 0, 0.03, 0.03)), "m": (("wrap", 0.03, -0.16, 0, 0.03),), "b": (("trim", 0.05, -0.2, -0.16, 0.05),)}
AXE = lambda wide: {"t": (("steel", wide, 0, 0.2, 0.02), ("trim", 0.05, 0.05, 0.1, 0.04)), "m": (("wood", 0.03, -0.6, 0, 0.03),), "b": (("steel", 0.04, -0.66, -0.6, 0.04),)}
STAFF = lambda wide: {"t": (("trim", wide, 0.6, 0.8, wide),), "m": (("wood", 0.04, -0.6, 0.6, 0.04),), "b": (("steel", 0.05, -0.7, -0.6, 0.05),)}
ARMS = {"wswls": (SWORD(0.8, 0.06), SWORD(0.85, 0.1)), "wswdg": (SWORD(0.3, 0.04), SWORD(0.35, 0.06)), "waxbt": (AXE(0.3), AXE(0.6)), "wdbqs": (STAFF(0.08), STAFF(0.14))}


def painted(spots, field):
    """[(corner, where it lies on the sheet)] for the corners of a box: all of them within one field"""
    (x0, y0, x1, y1), low, high = gear.FIELDS[field], [min(v) for v in zip(*spots)], [max(v) for v in zip(*spots)]
    share = lambda v, a, b: (v - a) / (b - a) if b > a else 0.5
    return [(spot, ((x0 + 4 + (x1 - x0 - 8) * share(spot[2], low[2], high[2])) / 256, 1 - (y1 - 4 - (y1 - y0 - 8) * share(spot[1], low[1], high[1])) / 256)) for spot in spots]


def forged(name, boxes, trim):
    """A part of a weapon as a model"""
    spots, faces = [], []
    for what, wide, begin, end, thick in boxes:
        shape = [corner for face in box(thick, end - begin, wide, -wide / 2) for corner in face]
        faces += [(len(spots) + n, len(spots) + n + 1, len(spots) + n + 2) for n in range(0, len(shape), 3)]
        spots += painted([(x, y + (begin + end) / 2, z) for x, y, z in shape], trim if what == "trim" else what)
    rows = "\n".join(["node trimesh blade", f"  parent {name}", "  position 0 0 0", "  orientation 0 0 0 0", f"  bitmap {gear.SHEET}", "  render 1", "  ambient 1 1 1", "  diffuse 1 1 1", "  selfillumcolor 0 0 0", f"  verts {len(spots)}",
                      *("    %g %g %g" % spot for spot, _ in spots), f"  tverts {len(spots)}", *("    %.4f %.4f 0" % laid for _, laid in spots), f"  faces {len(faces)}", *(f"    {a} {b} {c} 1 {a} {b} {c} 1" for a, b, c in faces), "endnode"])
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} NULL", "classification ITEM", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {name}", "  parent NULL", "endnode", rows, f"endmodelgeom {name}", f"donemodel {name}", ""]).encode()


def drawn(part, trim):
    """The picture of a part in the inventory"""
    page = Image.new("RGBA", (32, 64))
    for what, (x0, y0, x1, y1) in {"t": (("steel", (12, 4, 20, 40)), ("trim", (8, 38, 24, 42))), "m": (("wrap", (14, 42, 18, 56)),), "b": (("trim", (13, 56, 19, 61)),)}[part]:
        page.paste((*PAINTS[trim if what == "trim" else what][:3], 255), (x0, y0, x1, y1))
    return as_file(page)


def arms():
    """{name: bytes}: swords, daggers, axes and staves of two shapes each, plain and with golden fittings, a shield, and what burns or shines around them"""
    sheet = Image.new("RGBA", (256, 256), (128, 128, 128, 255))
    for field, (a, b, c, d) in gear.FIELDS.items():
        sheet.paste(PAINTS.get(field, (128, 128, 128, 255)), (a, b, c, d))
    files = {f"{gear.SHEET}.tga": as_file(sheet), "keep_shield.tga": picture((90, 100, 140), 128, 5), "ashlw_011.mdl": model("ashlw_011", mesh("front", box(0.6, 0.04, 1.0, -0.5), "keep_shield")), "iashlw_011.tga": as_file(Image.new("RGBA", (64, 96), (90, 100, 140, 255)))}
    for kind, shapes in ARMS.items():
        for shape, parts in enumerate(shapes, 1):
            for (part, boxes), (color, trim) in itertools.product(parts.items(), ((1, "steel"), (2, "gold"))):
                name = f"{kind}_{part}_{shape:02}{color}"
                files |= {f"{name}.mdl": forged(name, boxes, trim), f"i{name}.tga": drawn(part, trim)}
        for _, ending in GLOWS:
            name = f"{kind}_fx{ending}"
            files[f"{name}.mdl"] = "\n".join([f"newmodel {name}", f"setsupermodel {name} NULL", "classification EFFECT", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {name}", "  parent NULL", "endnode", "node emitter sparks", f"  parent {name}",
                                              "  position 0 0.4 0", "  orientation 0 0 0 0", "  colorstart 0.9 0.5 0.1", "  colorend 0.6 0.1 0", "  sizestart 0.1", "  sizeend 0.3", "  mass 0", "  birthrate 20", f"  texture {'fxpa_flame00' if ending == 'fire' else 'fxpa_flare'}",
                                              "endnode", f"endmodelgeom {name}", f"donemodel {name}", ""]).encode()
    return files | {f"{name}.tga": picture(color, 32, 9) for name, color in {"fxpa_flame00": (220, 130, 40), "fxpa_flare": (240, 240, 240), "fxpa_lightning2": (150, 170, 250)}.items()}


# ---- its sounds ---------------------------------------------------------------------------------
HEARD = {"al_cv_firecamp1": (90, 1.6), "al_wt_draft1": (60, 1.6), "as_an_crow1": (900, 0.3), "as_an_crow2": (800, 0.4), "as_an_owl1": (400, 0.5), "as_cv_bell1": (520, 0.9), "as_dr_woodlgop1": (150, 0.4),
         "as_hr_x2ghost1": (260, 0.8), "as_hr_x2ghost2": (240, 0.9)}  # a tone, seconds
PLAYED = {"animalcriesday": ("Animal Cries, Day", "as_an_crow1", "as_an_owl1"), "crowcaws": ("Crow Caws", "as_an_crow1", "as_an_crow2"), "campfire": ("Campfire", "al_cv_firecamp1"),
          "whispers": ("Whispers", "as_hr_x2ghost1", "as_hr_x2ghost2")}


def sounds():
    """{name: bytes}: short tones under names as the game has them. Those that begin with al_ go on evenly, the others die away"""
    rate, files = 8000, {}
    for name, (hz, long) in HEARD.items():
        many = round(long * rate)
        files[f"{name}.wav"] = wavebox.written(wavebox.Sound(rate, array.array("h", (round(9000 * math.sin(2 * math.pi * hz * n / rate) * (1 if name.startswith("al_") else 1 - n / many)) for n in range(many)))))
    for code, (_, *plays) in PLAYED.items():
        files |= paper.prints("sound", {code: code}, Active=gff.Byte(1), Continuous=gff.Byte(1), Elevation=gff.Float(1.5), Hours=gff.Dword(0), Interval=gff.Dword(9000), IntervalVrtn=gff.Dword(3000), Looping=gff.Byte(0),
                              MaxDistance=gff.Float(15), MinDistance=gff.Float(1.5), PitchVariation=gff.Float(0), Positional=gff.Byte(1), Priority=gff.Byte(20), Random=gff.Byte(1), RandomPosition=gff.Byte(0),
                              RandomRangeX=gff.Float(0), RandomRangeY=gff.Float(0), Sounds=gff.List([gff.Struct(0, Sound=gff.ResRef(one)) for one in plays]), Times=gff.Byte(3), Volume=gff.Byte(127), VolumeVrtn=gff.Byte(0),
                              PaletteID=gff.Byte(13), Comment=gff.CExoString(""))
    listed = {name: data for name, data in paper.prints("sound", {code: title for code, (title, *_) in PLAYED.items()}).items() if name.endswith(".itp")}
    return files | listed | {"visualeffects.2da": table("Label SoundImpact SoundDuration SoundCessastion", "VFX_NONE **** **** ****", "VFX_DUR_BELL as_cv_bell1 **** ****")}


# ---- its scripts --------------------------------------------------------------------------------
# What scripts can call, by the kind of what they get for it, each with the kinds of what it takes. What has a = can be left out
FUNCTIONS = {
    "itemproperty": "GetFirstItemProperty(object) GetNextItemProperty(object)",
    "sqlquery": "SqlPrepareQueryCampaign(string,string)",
    "void": "ExportSingleCharacter(object) NuiDestroy(object,int) NuiSetBind(object,int,string,json) NuiSetUserData(object,int,json) SetLocalJson(object,string,json) SetScriptParam(string,string) "
        "PlayAnimation(int,float=1.0,float=0.0) SetPCChatMessage(string='') "
        "RemoveFromParty(object) SetPCDislike(object,object) SetPCLike(object,object) "
        "ActionStartConversation(object,string='',int=FALSE,int=TRUE) EnterTargetingMode(object,int=OBJECT_TYPE_ALL,int=MOUSECURSOR_MAGIC,int=MOUSECURSOR_NOMAGIC) SetCalendar(int,int,int) "
        "SetTime(int,int,int,int) SqlBindObject(sqlquery,string,object,int=FALSE) SqlBindString(sqlquery,string,string) WriteTimestampedLogEntry(string) "
        "ActionCloseDoor(object,int=FALSE) SetCommandable(int,object=OBJECT_SELF) ActionDoCommand(action) ActionMoveToLocation(location,int=FALSE) ActionMoveToObject(object,int=FALSE,float=1.0f) ActionPlayAnimation(int,float=1.0,float=0.0) ActionSit(object) "
        "ApplyEffectAtLocation(int,effect,location,float=0.0f) ApplyEffectToObject(int,effect,object,float=0.0f) AssignCommand(object,action) ClearAllActions(int=FALSE,object=OBJECT_SELF) "
        "DelayCommand(float,action) DeleteLocalInt(object,string) DestroyObject(object,float=0.0f) ExecuteScript(string,object=OBJECT_SELF) FloatingTextStringOnCreature(string,object,int=TRUE,int=TRUE) "
        "JumpToLocation(location) JumpToObject(object,int=1) PlaySound(string) PlayVoiceChat(int,object=OBJECT_SELF) RemoveEffect(object,effect) SetFacing(float,object=OBJECT_SELF) "
        "SetFacingPoint(vector,object=OBJECT_SELF) SetLocalInt(object,string,int) SetLocalLocation(object,string,location) SetLocalObject(object,string,object) SetLocalString(object,string,string) "
        "SignalEvent(object,event) SoundObjectPlay(object) SpeakString(string,int=TALKVOLUME_TALK) "
        "ActionAttack(object,int=FALSE) ActionForceFollowObject(object,float=0.0f) ActionMoveAwayFromObject(object,int=FALSE,float=40.0f) DeleteLocalObject(object,string) "
        "OpenStore(object,object,int=0,int=0) SetCampaignInt(string,string,int,object=OBJECT_INVALID) SetIsTemporaryEnemy(object,object=OBJECT_SELF,int=FALSE,float=180.0f) "
        "SetItemStackSize(object,int) ChangeToStandardFaction(object,int) SpeakOneLinerConversation(string='',object=OBJECT_INVALID) "
        "BlackScreen(object) FadeFromBlack(object,float=0.01f) PostString(object,string,int=0,int=0,int=SCREEN_ANCHOR_TOP_LEFT,float=10.0f,int=2147418367,int=2147418367,int=0,string='') "
        "SendMessageToPC(object,string) ActionOpenDoor(object,int=FALSE) AddHenchman(object,object=OBJECT_SELF) AddJournalQuestEntry(string,int,object,int=TRUE,int=FALSE,int=FALSE) "
        "FadeToBlack(object,float=0.01f) GiveGoldToCreature(object,int) GiveXPToCreature(object,int) RemoveHenchman(object,object=OBJECT_SELF) SetLocked(object,int) "
        "SetMapPinEnabled(object,int) SetMaxHenchmen(int) SetPlotFlag(object,int) StartNewModule(string) SetCampaignString(string,string,string,object=OBJECT_INVALID) "
        "DeleteLocalString(object,string) PopUpDeathGUIPanel(object,int=TRUE,int=TRUE,int=0,string='') SetName(object,string='') SetXP(object,int) TakeGoldFromCreature(int,object,int=FALSE) "
        "RemoveJournalQuestEntry(string,object,int=TRUE,int=FALSE) SetSoundset(object,int) SetCustomToken(int,string) SetDroppableFlag(object,int)",
    "int": "GetEffectDurationType(effect) GetSoundset(object) "
        "DestroyArea(object) GetCurrentHitPoints(object=OBJECT_SELF) GetGoldPieceValue(object) GetHasInventory(object) GetIdentified(object) GetIsDMPossessed(object) "
        "GetIsItemPropertyValid(itemproperty) GetItemCursedFlag(object) GetItemPropertyCostTable(itemproperty) GetItemPropertyCostTableValue(itemproperty) GetItemPropertySubType(itemproperty) "
        "GetItemPropertyType(itemproperty) SqlGetInt(sqlquery,int) SqlStep(sqlquery) d20(int=1) "
        "GetAbilityScore(object,int,int=FALSE) GetIsSkillSuccessful(object,int,int) GetSkillRank(int,object=OBJECT_SELF,int=FALSE) d100(int=1) GetEffectType(effect,int=FALSE) GetGold(object=OBJECT_SELF) GetLastSpell() GetMaxHitPoints(object=OBJECT_SELF) GetXP(object) "
        "BeginConversation(string='',object=OBJECT_INVALID) FindSubString(string,string,int=0) FloatToInt(float) GetAbilityModifier(int,object=OBJECT_SELF) GetCalendarDay() GetCalendarMonth() GetCalendarYear() GetCasterLevel(object) "
        "GetCommandable(object=OBJECT_SELF) GetCurrentAction(object=OBJECT_SELF) GetGender(object) GetHasFeat(int,object=OBJECT_SELF,int=FALSE) GetHitDice(object) GetIsDead(object) GetIsDusk() "
        "GetIsEffectValid(effect) GetIsInCombat(object=OBJECT_SELF) GetIsNight() GetIsObjectValid(object) GetIsPC(object) GetIsReactionTypeFriendly(object,object=OBJECT_SELF) GetLastRestEventType() "
        "GetLevelByClass(int,object=OBJECT_SELF) GetListenPatternNumber() GetLocalInt(object,string) GetMetaMagicFeat() GetObjectType(object) GetRacialType(object) "
        "GetReflexAdjustedDamage(int,object,int,int=SAVING_THROW_TYPE_NONE,object=OBJECT_SELF) GetSpellSaveDC() GetStringLength(string) GetTimeHour() GetTimeMinute() GetTimeSecond() "
        "IsInConversation(object) Random(int) "
        "GetAlignmentGoodEvil(object) GetAlignmentLawChaos(object) GetBaseItemType(object) GetCampaignInt(string,string,object=OBJECT_INVALID) GetClassByPosition(int,object=OBJECT_SELF) "
        "GetCurrentlyRunningEvent(int=TRUE) GetInventoryDisturbType(object=OBJECT_SELF) GetIsDM(object) GetIsEnemy(object,object=OBJECT_SELF) GetIsFriend(object,object=OBJECT_SELF) "
        "GetItemStackSize(object) GetLastPerceptionSeen() GetLastPerceptionVanished() GetLastSpellHarmful() GetObjectHeard(object,object=OBJECT_SELF) GetObjectSeen(object,object=OBJECT_SELF) GetPlotFlag(object=OBJECT_SELF) "
        "GetWeather(object) HashString(string) StringToInt(string) GetIsDawn() GetIsDay() GetIsEncounterCreature(object=OBJECT_SELF) "
        "GetFactionEqual(object,object=OBJECT_SELF) NuiCreate(object,json,string='',string='') NuiGetEventWindow() JsonGetInt(json) JsonGetLength(json) JsonGetType(json) GetMaxHenchmen() SetEventScript(object,int,string)",
    "object": "GetPCChatSpeaker() NuiGetEventPlayer() "
        "GetEffectCreator(effect) "
        "CreateArea(string,string='',string='') GetFirstArea() GetFirstObjectInArea(object=OBJECT_INVALID,int=OBJECT_TYPE_ALL) GetLastPlayerToSelectTarget() GetNextArea() "
        "GetNextObjectInArea(object=OBJECT_INVALID,int=OBJECT_TYPE_ALL) GetTargetingModeSelectedObject() SqlGetObject(sqlquery,int,location,object=OBJECT_INVALID,int=FALSE) "
        "GetItemPossessedBy(object,string) GetLastUnlocked(object=OBJECT_SELF) GetItemActivated() GetItemActivatedTarget() GetItemActivator() GetItemPossessor(object,int=FALSE) GetLastPlayerDied() GetModuleItemLost() GetObjectByUUID(string) "
        "CreateItemOnObject(string,object=OBJECT_SELF,int=1,string='') GetArea(object) GetAreaOfEffectCreator(object=OBJECT_SELF) GetAttackTarget(object=OBJECT_SELF) GetClickingObject() "
        "GetEnteringObject() GetFirstInPersistentObject(object=OBJECT_SELF,int=OBJECT_TYPE_CREATURE,int=PERSISTENT_ZONE_ACTIVE) GetFirstItemInInventory(object=OBJECT_SELF) "
        "GetFirstObjectInShape(int,float,location,int=FALSE,int=OBJECT_TYPE_CREATURE,vector=[0.0,0.0,0.0]) GetLastPCRested() GetLastRespawnButtonPresser() GetLastUsedBy() GetLocalObject(object,string) "
        "GetNearestCreature(int,int,object=OBJECT_SELF,int=1,int=-1,int=-1,int=-1,int=-1) GetNearestObjectByTag(string,object=OBJECT_SELF,int=1) "
        "GetNextInPersistentObject(object=OBJECT_SELF,int=OBJECT_TYPE_CREATURE,int=PERSISTENT_ZONE_ACTIVE) "
        "GetNextObjectInShape(int,float,location,int=FALSE,int=OBJECT_TYPE_CREATURE,vector=[0.0,0.0,0.0]) GetObjectByTag(string,int=0) GetPCLevellingUp() GetSittingCreature(object) "
        "GetSpellTargetObject() "
        "GetAreaFromLocation(location) GetInventoryDisturbItem(object=OBJECT_SELF) GetItemInSlot(int,object=OBJECT_SELF) GetLastAttacker(object=OBJECT_SELF) "
        "GetLastDamager(object=OBJECT_SELF) GetLastDisturbed(object=OBJECT_SELF) GetLastKiller() GetLastOpenedBy(object=OBJECT_SELF) GetLastPerceived() GetLastSpeaker() GetLastSpellCaster() GetPCSpeaker() "
        "GetNearestObject(int=OBJECT_TYPE_ALL,object=OBJECT_SELF,int=1) GetNextItemInInventory(object=OBJECT_SELF) CreateObject(int,string,location,int=FALSE,string='') "
        "GetExitingObject() GetFirstPC() GetMaster(object=OBJECT_SELF) GetNextPC() GetFirstFactionMember(object,int=TRUE) GetHenchman(object=OBJECT_SELF,int=1) GetModule() "
        "GetModuleItemAcquired() GetModuleItemAcquiredBy() GetNextFactionMember(object,int=TRUE) GetWaypointByTag(string)",
    "json": "JsonArrayGet(json,int) JsonObjectDel(json,string) JsonObjectGet(json,string,string='') JsonObjectKeys(json) NuiGetBind(object,int,string) NuiGetUserData(object,int) JsonArray() JsonArrayInsert(json,json,int=-1) JsonObjectSet(json,string,json) JsonParse(string) JsonString(string)",
    "effect": "EffectCutsceneImmobilize() "
        "EffectACDecrease(int,int=AC_DODGE_BONUS,int=AC_VS_DAMAGE_TYPE_ALL) EffectACIncrease(int,int=AC_DODGE_BONUS,int=AC_VS_DAMAGE_TYPE_ALL) EffectAbilityDecrease(int,int) "
        "EffectAbilityIncrease(int,int) EffectAreaOfEffect(int,string='',string='',string='') EffectAttackDecrease(int,int=ATTACK_BONUS_MISC) EffectAttackIncrease(int,int=ATTACK_BONUS_MISC) "
        "EffectBeam(int,object,int,int=FALSE,float=1.0f,vector=[0.0,0.0,0.0],vector=[0.0,0.0,0.0]) EffectBlindness() EffectCharmed() EffectConcealment(int,int=MISS_CHANCE_TYPE_NORMAL) EffectConfused() "
        "EffectCurse(int=1,int=1,int=1,int=1,int=1,int=1) EffectDamage(int,int=DAMAGE_TYPE_MAGICAL,int=DAMAGE_POWER_NORMAL) EffectDamageImmunityDecrease(int,int) EffectDamageImmunityIncrease(int,int) "
        "EffectDamageIncrease(int,int=DAMAGE_TYPE_MAGICAL) EffectDamageReduction(int,int,int=0,int=FALSE) EffectDamageResistance(int,int,int=0,int=FALSE) EffectDamageShield(int,int,int) EffectDazed() "
        "EffectDeaf() EffectDeath(int=FALSE,int=TRUE) EffectDisease(int) EffectDominated() EffectEntangle() EffectFrightened() EffectHaste() EffectHeal(int) EffectImmunity(int) EffectInvisibility(int) "
        "EffectKnockdown() EffectLinkEffects(effect,effect) EffectModifyAttacks(int) EffectMovementSpeedDecrease(int) EffectMovementSpeedIncrease(int) EffectNegativeLevel(int,int=FALSE) EffectParalyze() "
        "EffectPetrify() EffectPoison(int) EffectRegenerate(int,float) EffectResurrection() EffectSavingThrowDecrease(int,int,int=SAVING_THROW_TYPE_ALL) "
        "EffectSavingThrowIncrease(int,int,int=SAVING_THROW_TYPE_ALL) EffectSilence() EffectSleep() EffectSlow() EffectSpellResistanceIncrease(int) EffectStunned() "
        "EffectSummonCreature(string,int=VFX_NONE,float=0.0f,int=0,int=VFX_IMP_UNSUMMON,object=OBJECT_INVALID) EffectTemporaryHitpoints(int) EffectTrueSeeing() EffectUltravision() "
        "EffectVisualEffect(int,int=FALSE,float=1.0f,vector=[0.0,0.0,0.0],vector=[0.0,0.0,0.0]) GetFirstEffect(object) GetNextEffect(object) SupernaturalEffect(effect) TagEffect(effect,string)",
    "event": "EventSpellCastAt(object,int,int=TRUE)",
    "string": "GetPCChatMessage() JsonGetString(json) NuiGetEventElement() NuiGetEventType() NuiGetWindowId(object,int) ResManGetFileContents(string,int,int=0) "
        "FloatToString(float,int=18,int=9) GetResRef(object) GetStringByStrRef(int,int=GENDER_MALE) SqlGetError(sqlquery) SqlGetString(sqlquery,int) "
        "Get2DAString(string,string,int) GetEffectTag(effect) GetLocalString(object,string) GetStringLeft(string,int) GetStringLowerCase(string) GetStringRight(string,int) GetStringUpperCase(string) "
        "GetSubString(string,int,int) IntToString(int) "
        "GetName(object,int=FALSE) GetObjectUUID(object) GetSubRace(object) GetTag(object) IntToHexString(int) ObjectToString(object) GetScriptParam(string) GetEventScript(object,int) "
        "GetCampaignString(string,string,object=OBJECT_INVALID) GetModuleName() GetPCPublicCDKey(object,int=FALSE)",
    "float": "GetGroundHeight(location) JsonGetFloat(json) cos(float) sin(float) "
        "GetDistanceBetweenLocations(location,location) GetDistanceToObject(object,object=OBJECT_SELF) GetFacing(object) GetFacingFromLocation(location) GetLocalFloat(object,string) HoursToSeconds(int) "
        "IntToFloat(int) RoundsToSeconds(int) "
        "SetObjectVisualTransform(object,int,float,int=OBJECT_VISUAL_TRANSFORM_LERP_NONE,float=0.0,int=TRUE,int=OBJECT_VISUAL_TRANSFORM_DATA_SCOPE_BASE,int=OBJECT_VISUAL_TRANSFORM_BEHAVIOR_DEFAULT,int=0) "
        "TurnsToSeconds(int) "
        "GetDistanceBetween(object,object) StringToFloat(string)",
    "location": "GetStartingLocation() GetLocalLocation(object,string) GetLocation(object) GetSpellTargetLocation() Location(object,vector,float)",
    "vector": "GetPosition(object) GetPositionFromLocation(location) Vector(float=0.0f,float=0.0f,float=0.0f)"}
NUMBERS = ("VFX_DUR_GLOW_LIGHT_BLUE=408 EVENT_SCRIPT_PLACEABLE_ON_CLOSED=9000 EVENT_SCRIPT_PLACEABLE_ON_INVENTORYDISTURBED=9005 "
           "CREATURE_TYPE_RACIAL_TYPE=0 SPELLABILITY_TURN_UNDEAD=308 VFX_FNF_SMOKE_PUFF=263 VFX_IMP_DUST_EXPLOSION=460 "
           "VFX_IMP_MAGICAL_VISION=141 CAMERA_TRANSITION_TYPE_SNAP=0 "
           "DAMAGE_POWER_ENERGY=6 EVENT_SCRIPT_DOOR_ON_FAIL_TO_OPEN=10014 EVENT_SCRIPT_MODULE_ON_MODULE_LOAD=3002 EVENT_SCRIPT_MODULE_ON_PLAYER_TARGET=3018 MOUSECURSOR_MAGIC=29 MOUSECURSOR_NOMAGIC=31 "
           "SKILL_BLUFF=23 SKILL_PERFORM=11 "
           "ABILITY_CHARISMA=5 ACTION_MOVETOPOINT=0 AC_DEFLECTION_BONUS=4 AC_DODGE_BONUS=0 AC_NATURAL_BONUS=1 AC_VS_DAMAGE_TYPE_ALL=4103 ANIMATION_FIREFORGET_BOW=105 ANIMATION_FIREFORGET_DODGE_DUCK=115 "
           "ANIMATION_FIREFORGET_DODGE_SIDE=114 ANIMATION_FIREFORGET_DRINK=113 ANIMATION_FIREFORGET_GREETING=107 ANIMATION_FIREFORGET_HEAD_TURN_LEFT=100 ANIMATION_FIREFORGET_PAUSE_BORED=103 "
           "ANIMATION_FIREFORGET_PAUSE_SCRATCH_HEAD=102 ANIMATION_FIREFORGET_READ=112 ANIMATION_FIREFORGET_SALUTE=104 ANIMATION_FIREFORGET_SPASM=116 ANIMATION_FIREFORGET_TAUNT=108 "
           "ANIMATION_FIREFORGET_VICTORY1=109 ANIMATION_FIREFORGET_VICTORY2=110 ANIMATION_FIREFORGET_VICTORY3=111 ANIMATION_LOOPING_DEAD_BACK=17 ANIMATION_LOOPING_GET_LOW=12 ANIMATION_LOOPING_GET_MID=13 "
           "ANIMATION_LOOPING_LISTEN=2 ANIMATION_LOOPING_MEDITATE=3 ANIMATION_LOOPING_PAUSE_DRUNK=15 "
           "ANIMATION_LOOPING_SIT_CROSS=7 ANIMATION_LOOPING_TALK_FORCEFUL=10 ANIMATION_LOOPING_TALK_LAUGHING=11 ANIMATION_LOOPING_TALK_NORMAL=8 "
           "ANIMATION_LOOPING_TALK_PLEADING=9 ANIMATION_LOOPING_WORSHIP=4 ATTACK_BONUS_MISC=0 BODY_NODE_HAND=0 CREATURE_TYPE_PLAYER_CHAR=1 DAMAGE_BONUS_1d6=7 DAMAGE_BONUS_2=2 DAMAGE_BONUS_4=4 "
           "DAMAGE_POWER_NORMAL=0 DAMAGE_POWER_PLUS_THREE=3 DAMAGE_TYPE_ACID=16 DAMAGE_TYPE_COLD=32 DAMAGE_TYPE_DIVINE=64 DAMAGE_TYPE_ELECTRICAL=128 DAMAGE_TYPE_FIRE=256 DAMAGE_TYPE_MAGICAL=8 "
           "DAMAGE_TYPE_NEGATIVE=512 DAMAGE_TYPE_POSITIVE=1024 DISEASE_SLIMY_DOOM=9 DURATION_TYPE_INSTANT=0 DURATION_TYPE_PERMANENT=2 DURATION_TYPE_TEMPORARY=1 FALSE=0 GENDER_FEMALE=1 "
           "INVISIBILITY_TYPE_NORMAL=1 METAMAGIC_EMPOWER=1 METAMAGIC_EXTEND=2 METAMAGIC_MAXIMIZE=4 METAMAGIC_NONE=0 MISS_CHANCE_TYPE_NORMAL=0 OBJECT_TYPE_CREATURE=1 OBJECT_TYPE_DOOR=8 "
           "OBJECT_TYPE_PLACEABLE=64 OBJECT_TYPE_STORE=128 OBJECT_TYPE_WAYPOINT=32 OBJECT_VISUAL_TRANSFORM_BEHAVIOR_DEFAULT=0 OBJECT_VISUAL_TRANSFORM_DATA_SCOPE_BASE=0 OBJECT_VISUAL_TRANSFORM_LERP_NONE=0 "
           "OBJECT_VISUAL_TRANSFORM_SCALE=10 OBJECT_VISUAL_TRANSFORM_TRANSLATE_Z=33 PERSISTENT_ZONE_ACTIVE=0 PLAYER_CHAR_IS_PC=1 RACIAL_TYPE_ANIMAL=8 RACIAL_TYPE_UNDEAD=24 REST_EVENTTYPE_REST_FINISHED=2 SAVING_THROW_ALL=0 "
           "SAVING_THROW_TYPE_ALL=0 SAVING_THROW_TYPE_COLD=12 SAVING_THROW_TYPE_ELECTRICITY=8 SAVING_THROW_TYPE_FIRE=7 SAVING_THROW_TYPE_NONE=0 SAVING_THROW_TYPE_POSITIVE=9 SAVING_THROW_WILL=3 "
           "SHAPE_SPELLCONE=3 SHAPE_SPELLCYLINDER=0 SHAPE_SPHERE=4 TALKVOLUME_TALK=0 TRUE=1 VFX_DUR_GHOST_TRANSPARENT=424 VFX_FNF_DISPEL=19 VFX_IMP_DISPEL=52 VFX_IMP_HEALING_S=69 VFX_IMP_SLEEP=94 VFX_IMP_SUNSTRIKE=98 "
           "VFX_IMP_UNSUMMON=99 VFX_NONE=-1 VOICE_CHAT_CHEER=44 VOICE_CHAT_HELLO=34 VOICE_CHAT_LAUGH=42 "
           "ACTION_FOLLOW=35 ALIGNMENT_CHAOTIC=3 ALIGNMENT_EVIL=5 ALIGNMENT_GOOD=4 ALIGNMENT_LAWFUL=2 BASE_ITEM_TORCH=15 CLASS_TYPE_INVALID=255 CREATURE_TYPE_IS_ALIVE=4 "
           "EVENT_SCRIPT_CREATURE_ON_DAMAGED=5004 EVENT_SCRIPT_CREATURE_ON_DEATH=5010 EVENT_SCRIPT_CREATURE_ON_DIALOGUE=5007 EVENT_SCRIPT_CREATURE_ON_DISTURBED=5005 "
           "EVENT_SCRIPT_PLACEABLE_ON_OPEN=9008 EVENT_SCRIPT_CREATURE_ON_END_COMBATROUND=5006 EVENT_SCRIPT_CREATURE_ON_HEARTBEAT=5000 EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED=5003 EVENT_SCRIPT_CREATURE_ON_NOTICE=5001 "
           "EVENT_SCRIPT_CREATURE_ON_SPELLCASTAT=5002 GENDER_MALE=0 INVENTORY_DISTURB_TYPE_ADDED=0 INVENTORY_SLOT_RIGHTHAND=4 OBJECT_TYPE_ITEM=2 TALKVOLUME_SILENT_TALK=3 WEATHER_RAIN=1 WEATHER_CLEAR=0 "
           "WEATHER_SNOW=2 OBJECT_TYPE_ALL=32767 "
           "BASE_ITEM_GREATAXE=18 BASE_ITEM_GREATSWORD=13 BASE_ITEM_HALBERD=10 BASE_ITEM_HEAVYFLAIL=35 BASE_ITEM_QUARTERSTAFF=50 BASE_ITEM_SCYTHE=55 BASE_ITEM_SHORTSPEAR=58 BASE_ITEM_TRIDENT=95 VOICE_CHAT_GATTACK1=11 "
           "ACTION_INVALID=65535 ANIMATION_PLACEABLE_ACTIVATE=200 ANIMATION_PLACEABLE_DEACTIVATE=201 CREATURE_TYPE_REPUTATION=3 EVENT_SCRIPT_TRIGGER_ON_HEARTBEAT=7000 EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER=7001 OBJECT_TYPE_ENCOUNTER=256 OBJECT_TYPE_TRIGGER=4 REPUTATION_TYPE_ENEMY=1 "
           "STANDARD_FACTION_HOSTILE=0 EVENT_SCRIPT_AREA_ON_ENTER=4002 EVENT_SCRIPT_AREA_ON_EXIT=4003 EVENT_SCRIPT_DOOR_ON_DEATH=10003 EVENT_SCRIPT_DOOR_ON_OPEN=10000 "
           "JSON_TYPE_NULL=0 JSON_TYPE_OBJECT=1 JSON_TYPE_STRING=3 JSON_TYPE_FLOAT=5 RESTYPE_JUI=2083 "
           "EVENT_SCRIPT_PLACEABLE_ON_DEATH=9002 EVENT_SCRIPT_PLACEABLE_ON_USED=9012 EVENT_SCRIPT_TRIGGER_ON_OBJECT_EXIT=7002 SCREEN_ANCHOR_CENTER=4 SCREEN_ANCHOR_TOP_LEFT=0 "
           "FADE_SPEED_SLOW=0.003f FADE_SPEED_FAST=0.017f FADE_SPEED_MEDIUM=0.01f WEATHER_USE_AREA_SETTINGS=-1 EVENT_SCRIPT_CREATURE_ON_BLOCKED_BY_DOOR=5012 EVENT_SCRIPT_MODULE_ON_ACQUIRE_ITEM=3007 EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER=3004 "
           "EFFECT_TYPE_ABILITY_DECREASE=39 EFFECT_TYPE_CURSE=33 EFFECT_TYPE_DISEASE=32 EFFECT_TYPE_NEGATIVELEVEL=61 EFFECT_TYPE_POISON=31 EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM=3006 "
           "EVENT_SCRIPT_MODULE_ON_CLIENT_EXIT=3005 EVENT_SCRIPT_MODULE_ON_LOSE_ITEM=3008 EVENT_SCRIPT_MODULE_ON_PLAYER_DEATH=3009 EVENT_SCRIPT_MODULE_ON_RESPAWN_BUTTON_PRESSED=3011 "
           "EVENT_SCRIPT_PLACEABLE_ON_SPELLCASTAT=9009 SPELL_RAISE_DEAD=142 SPELL_RESURRECTION=153 VFX_DUR_CUTSCENE_INVISIBILITY=355 VFX_IMP_RAISE_DEAD=90 "
           "ABILITY_CONSTITUTION=2 ABILITY_DEXTERITY=1 ABILITY_INTELLIGENCE=3 ABILITY_STRENGTH=0 ABILITY_WISDOM=4 ALIGNMENT_NEUTRAL=1 VFX_FNF_FIREBALL=22 VFX_FNF_LOS_EVIL_10=185 VFX_FNF_SCREEN_SHAKE=286 "
           "VFX_FNF_STRIKE_HOLY=184 VFX_FNF_SUMMON_MONSTER_1=33 VFX_IMP_HEALING_M=68 VFX_IMP_LIGHTNING_M=74 VFX_IMP_MAGBLUE=76 "
           "EVENT_SCRIPT_MODULE_ON_PLAYER_CANCEL_CUTSCENE=3014 SCREEN_ANCHOR_BOTTOM_LEFT=2 STANDARD_FACTION_COMMONER=1 "
           "ANIMATION_PLACEABLE_CLOSE=203 ANIMATION_PLACEABLE_OPEN=202 EFFECT_TYPE_CUTSCENEIMMOBILIZE=84 EVENT_SCRIPT_MODULE_ON_HEARTBEAT=3000 EVENT_SCRIPT_MODULE_ON_PLAYER_CHAT=3017 OBJECT_TYPE_AREA_OF_EFFECT=16 "
           "STANDARD_FACTION_DEFENDER=3 TALKVOLUME_PARTY=5 TALKVOLUME_SHOUT=2 TALKVOLUME_SILENT_SHOUT=4 TALKVOLUME_WHISPER=1 VFX_IMP_HEALING_L=67")

CHAIR = """// Whoever uses this chair sits down on it
void main()
{
    object oChair = OBJECT_SELF;
    AssignCommand(GetLastUsedBy(), ActionSit(oChair));
}
"""


LATER = [("void", "SetTransitionTarget(object,object) SetWeather(object,int)"), ("object", "GetTransitionTarget(object)"),
         ("void", "ActionInteractObject(object) SetCameraFacing(float,float=-1.0,float=-1.0,int=0) SetCameraLimits(object,float=-1.0,float=-1.0,float=-1.0,float=-1.0) SetCutsceneMode(object,int=TRUE,int=FALSE) SqlBindFloat(sqlquery,string,float) SqlBindInt(sqlquery,string,int)"),
         ("int", "GetPlayerBuildVersionMajor(object) GetPlayerBuildVersionMinor(object)"), ("void", 'ReplaceObjectAnimation(object,string,string="") SetDescription(object,string="",int=TRUE)'),
         ("void", "ActionForceMoveToLocation(location,int=FALSE,float=30.0) AttachCamera(object,object,int=FALSE) DeleteLocalLocation(object,string) MusicBackgroundPlay(object) MusicBackgroundStop(object) MusicBattlePlay(object) MusicBattleStop(object) "
                  "RestoreCameraFacing() SetCameraHeight(object,float=0.0) SetCutsceneCameraMoveRate(object,float) StopFade(object) StoreCameraFacing()"),
         ("object", 'CopyObject(object,location,object=OBJECT_INVALID,string="",int=FALSE) GetLastPCToCancelCutscene()'), ("effect", "EffectCutsceneGhost() EffectEthereal()"), ("int", "GetPlayerDeviceProperty(object,string)"), ("float", "VectorMagnitude(vector)"),
         ("void", "SetIsDestroyable(int,int=TRUE,int=FALSE,object=OBJECT_SELF)"), ("int", "GetDamageDealtByType(int) GetAppearanceType(object)"), ("location", "GetItemActivatedTargetLocation()"),
         ("void", "ActionGiveItem(object,object) SetLockKeyRequired(object,int=TRUE)"), ("int", "GetIsPossessedFamiliar(object) GetLockKeyRequired(object)"),
         ("void", "SetLocalFloat(object,string,float)"), ("void", "ActionWait(float) PrintString(string) SqlResetQuery(sqlquery,int=FALSE)"), ("object", "GetLastHostileActor(object=OBJECT_SELF)"),
         ("int", "GetIsOpen(object) GetIsResting(object=OBJECT_SELF) GetIsTrapped(object) GetLocked(object) GetPCChatVolume() GetTrapBaseType(object) GetUseableFlag(object=OBJECT_SELF) GetIsAreaInterior(object=OBJECT_INVALID)"), ("void", "ClearPersonalReputation(object,object=OBJECT_SELF) SetIsTemporaryNeutral(object,object=OBJECT_SELF,int=FALSE,float=180.0)"),
         ("void", "SetCurrentHitPoints(object,int) SetIsTemporaryFriend(object,object=OBJECT_SELF,int=FALSE,float=180.0)"), ("float", "VectorToAngle(vector)"),
         ("void", "SetUseableFlag(object,int)")]  # what came afterwards stands behind all others, for the place is the number: in a script that is there already each number would be another function


def functions():
    """{"nwscript.nss": bytes}: what makes the compiler understand the scripts of this game, which are those that our tools write"""
    kinds, rows = ("effect", "event", "location", "talent", "itemproperty", "sqlquery", "cassowary", "json"), []
    names = [name for _, those in [*FUNCTIONS.items(), *LATER] for name in re.findall(r"(\w+)\(", those)]
    assert len({*names}) == len(names), f"twice in FUNCTIONS, and the compiler then knows none of those after it: {[name for name in {*names} if names.count(name) > 1]}"
    for kind, those in [*FUNCTIONS.items(), *LATER]:
        for name, takes in re.findall(r"(\w+)\((.*?)\)", those):
            what = [re.sub(r"^(\w+)", rf"\1 x{n}", one) for n, one in enumerate(re.split(r",(?![^\[]*\])", takes)) if one]
            rows.append(f"{kind} {name}({', '.join(what)});".replace("''", '""'))
    return {"nwscript.nss": "\n".join([f"#define ENGINE_NUM_STRUCTURES {len(kinds)}", *(f"#define ENGINE_STRUCTURE_{n} {kind}" for n, kind in enumerate(kinds)), *(f"{'float' if '.' in one else 'int'} {one};" for one in NUMBERS.split()), "", *rows, ""]).encode()}


# ---- its people ---------------------------------------------------------------------------------
CLASSES = {"Fighter": (10, "a1", "0x00", "0x1", 1), "Rogue": (6, "a2", "0x00", "0x0", 1), "Wizard": (4, "a2", "0x00", "0x0", 1), "Commoner": (4, "a2", "0x00", "0x0", 0), "Cleric": (8, "a2", "0x00", "0x0", 1), "Ranger": (10, "a1", "0x00", "0x0", 1),
           "Bard": (6, "a2", "0x02", "0x1", 1)}
KINDS = ("battleaxe WAxBt 2 0x1C030 **** 3", "longsword WSwLs 2 0x1C030 **** 3", "armor **** 3 0x00002 **** ****", "largeshield AShLw 0 0x00020 7 ****", "helmet helm 1 0x00001 **** ****", "dagger WSwDg 2 0x1C030 **** 1",
         "quarterstaff WDbQs 2 0x1C010 **** 4", "cloak cloak 1 0x00040 **** ****", "gem it_gem 0 0x00000 **** ****")
GOODS = {"nw_waxbt001": ("Battleaxe", 0), "nw_wswls001": ("Longsword", 1), "nw_aarcl007": ("Full Plate", 2, 2), "nw_aarcl004": ("Chainmail", 2, 4), "nw_aarcl001": ("Leather Armor", 2, 5), "nw_cloth012": ("Conjurer's Robe", 2, 3), "nw_cloth003": ("Noble Outfit", 2, 3),
         "nw_cloth022": ("Commoner's Outfit", 2, 3), "nw_cloth001": ("Commoner's Tunic", 2, 3), "nw_cloth013": ("Jester's Outfit", 2, 3), "nw_ashlw001": ("Large Shield", 3), "nw_arhe001": ("Pot Helmet", 4), "nw_wswdg001": ("Dagger", 5), "nw_wdbqs001": ("Quarterstaff", 6),
         "nw_maarcl055": ("Cloak of Shelter", 7)}
# the looks of a part of the body: which colors each has, a stripe for every word, and how well it protects as a chest: bare skin, plate, cloth, chain and leather
LOOKS = {1: ("skin", 0), 2: ("metal1 metal1 metal2 leather1", 8), 3: ("cloth1 cloth1 cloth2 leather2", 0), 4: ("metal1 cloth1 metal2 cloth2", 5), 5: ("leather1 leather1 leather2 cloth1", 2)}
# what plain clothes are put together from, as the game has it: the numbers of the pieces, and which colors they take
PLAIN = {"chest": {9: "cloth2 cloth2 leather1", 39: "cloth1 cloth1 cloth2", 50: "cloth2 cloth2 metal1"}, "pelvis": {2: "cloth1 cloth2", 26: "cloth1 cloth2", 63: "cloth1"}, "leg": {4: "cloth1", 8: "cloth1 cloth2", 63: "cloth1"},
         "shin": {3: "cloth1", 9: "cloth2", 16: "leather2 leather2 leather1", 63: "leather2"}, "foot": {6: "cloth1 cloth2"}, "bicep": {4: "leather1", 8: "metal1 cloth2"}, "fore": {4: "leather1 leather1 metal1", 8: "metal1 cloth2"},
         "hand": {2: "leather1 skin"}, "robe": {6: "cloth1 cloth2 leather1 metal1", 20: "leather1 leather1 leather1 leather2", 38: "leather1"}}
RACES = {"h": 1.0, "e": 0.95, "d": 0.75, "g": 0.6, "a": 0.65, "o": 1.1}  # how tall they are, for a human
CUTS = 16  # rows of the table of cloaks
HIDDEN = {f"HIDE{part}": part not in ("FOOTR", "FOOTL", "NECK", "HANDR", "HANDL", "HEAD") for part in "FOOTR FOOTL SHINR SHINL LEGR LEGL PELVIS CHEST BELT NECK FORER FOREL BICEPR BICEPL SHOR SHOL HANDR HANDL HEAD".split()}  # whether a robe does
VOICES = {1001: "Human, Male, Guard, Gruff", 1002: "Human, Female, Pleasant", 1003: "Dwarf, Male, Veteran", 1004: "Human, Male, Noble, Older", 1005: "Animal, Wolf"}


def table(head, *rows):
    return ("2DA V2.0\r\n\r\n " + head + "\r\n" + "".join(f"{n} {row}\r\n" for n, row in enumerate(rows))).encode()


def rules():
    """The tables that say who somebody can be"""
    feats = ("Armor", "Sneak", "Dodge", "Scribe", "Later", "Cleave")
    return {f"{name}.2da": data for name, data in {
        "classes": table("Label Name HitDie AttackBonusTable FeatsTable SkillsTable SkillPointBase SpellGainTable PlayerClass Str Dex Con Wis Int Cha AlignRestrict AlignRstrctType InvertRestrict PreReqTable MaxLevel Arcane SpellcastingAbil",
                         *(f"{name} 1 {die} {hits} cls_feat cls_skill 2 **** {player} 13 12 12 10 10 10 {never} {kind} 0 **** 0 **** ****" for name, (die, hits, never, kind, player) in CLASSES.items())),
        "a1": table("BAB", *map(str, range(1, 61))), "a2": table("BAB", *(str((n + 1) * 3 // 4) for n in range(60))), "cls_feat": table("FeatLabel FeatIndex List GrantedOnLevel", "Armor 0 3 1"), "cls_skill": table("SkillLabel SkillIndex ClassSkill", "Hide 0 1", "Ride 1 0"),
        "skills": table("Label Name", "Hide 1", "Ride 1"), "feat": table("LABEL FEAT", *(f"{name} 1" for name in feats)), "racialtypes": table("Label Name IntAdjust", *(f"{name} 1 0" for name in ("Dwarf", "Elf", "Gnome", "Halfling", "HalfElf", "HalfOrc", "Human", "Aberration", "Animal"))),
        "appearance": table("LABEL STRING_REF NAME RACE ENVMAP MODELTYPE SIZECATEGORY WEAPONSCALE WING_TAIL_SCALE HELMET_SCALE_M HELMET_SCALE_F CREPERSPACE HEIGHT PORTRAIT RACIALTYPE WALKDIST RUNDIST", *(f"{name} **** a {letter} default P 3 1 1 1 1 0.5 2 **** 6 1.6 3.2" for name, letter in
                            (("Dwarf", "D"), ("Elf", "E"), ("Gnome", "G"), ("Halfling", "A"), ("Half_Elf", "H"), ("Half_Orc", "O"), ("Human", "H"))), "Dog_Wolf **** Wolf_Dog c_wolf **** S 3 1 1 1 1 0.4 1 po_wolf_ 8 1.2 3.6"),
        "phenotype": table("Label Name DefaultPhenoType", "Normal **** ****", "**** **** ****", "Large **** 0"), "wingmodel": table("LABEL MODEL", "(None) ****", "Demon c_wingsdm"), "tailmodel": table("LABEL MODEL", "(None) ****", "Devil c_tail"),
        "portraits": table("BaseResRef Sex", "**** 4", "hu_m_01_ 0", "hu_m_09_ 0", "hu_f_20_ 1", "dw_m_02_ 0", "wolf_ 4"), "soundset": table("LABEL RESREF STRREF GENDER TYPE", "none **** **** 0 0", "a a 1001 0 3", "b b 1002 1 3", "c c 1003 0 3", "d d 1004 0 3", "Wolf c_wolf 1005 0 4"),
        "baseitems": table("label Name ItemClass ModelType EquipableSlots WeaponWield WeaponSize ReqFeat0 ReqFeat1 ReqFeat2 ReqFeat3 ReqFeat4 InvSlotWidth InvSlotHeight", *(f"{row.split()[0]} 1 {' '.join(row.split()[1:])} **** **** **** **** **** 1 2" for row in KINDS)),
        "iprp_visualfx": table("Label Name ModelSuffix", *(f"{name} 1 {ending}" for name, ending in GLOWS)),
        **{f"parts_{name}": table("COSTMODIFIER ACBONUS", *(f"0 {ac if name == 'chest' else 0:.2f}" for ac in (0, *(ac for _, ac in LOOKS.values()))), *["0 ****"] * 195) for name in sorted({name for _, name, _ in modelbox.BODY.values()})},
        "parts_robe": table(f"COSTMODIFIER ACBONUS {' '.join(HIDDEN)}", *(f"0 0.00 {' '.join(str(int(n > 2 and those)) for those in HIDDEN.values())}" for n in range(5)), *[f"0 ****{' ****' * len(HIDDEN)}"] * 196),  # as in the game there is a row for each number, also for those that nothing has
        "cloakmodel": table("LABEL MODEL TEXTURE ICON HIDEWING HIDETAIL HIDESHOL HIDESHOR ENVMAP", "**** 0 0 0 0 0 0 0 ****", *(f"Cut{n} 1 {n} {n} 1 0 1 1 default" for n in range(1, CUTS + 1))), "spells": table("Label Name Wiz_Sorc", "Cone_of_Acid 5 ****")}.items()}


# their joints: what each hangs on, and where. The one that hangs on nothing hangs on the body itself
JOINTS = {"rootdummy": ("", 0, 0, 0.9), "torso_g": ("rootdummy", 0, 0, 0.2), "neck_g": ("torso_g", 0, 0, 0.4), "head_g": ("neck_g", 0, 0, 0.1), "belt_g": ("rootdummy", 0, 0, 0.1), "pelvis_g": ("rootdummy", 0, 0, 0), "wings": ("torso_g", 0, -0.1, 0.3),
          "tail": ("pelvis_g", 0, -0.1, 0),
          **{f"{side}{joint}": (on.format(side), x * way, 0, z) for side, way in (("r", 1), ("l", -1)) for joint, on, x, z in (
              ("shoulder_g", "torso_g", 0.2, 0.35), ("bicep_g", "{}shoulder_g", 0, -0.05), ("forearm_g", "{}bicep_g", 0, -0.25), ("forearm", "{}forearm_g", 0, 0), ("hand_g", "{}forearm_g", 0, -0.25), ("hand", "{}hand_g", 0, 0),
              ("thigh_g", "pelvis_g", 0.1, -0.05), ("shin_g", "{}thigh_g", 0, -0.4), ("foot_g", "{}shin_g", 0, -0.4))}}
# those of a cloak: three rows of four down the back, and what holds them at the shoulders
HANGS = {"rootdummy": JOINTS["rootdummy"], "torso_g": JOINTS["torso_g"], "cloak_g": ("torso_g", 0, -0.1, 0.4), "cloak_shl": ("cloak_g", -0.1, 0, 0.05), "cloak_shr": ("cloak_g", 0.1, 0, 0.05), "cl1_fg": ("cloak_g", -0.22, 0, 0.03), "cr1_fg": ("cloak_g", 0.22, 0, 0.03),
         **{f"c{side}{n}_g": ("cloak_g", *first) if n == 1 else (f"c{side}{n - 1}_g", *then) for side, first, then in (("l", (-0.22, 0, 0), (-0.02, -0.02, -0.35)), ("m", (0, -0.05, -0.05), (0, -0.02, -0.35)), ("r", (0.22, 0, 0), (0.02, -0.02, -0.35))) for n in (1, 2, 3, 4)}}


@functools.cache
def striped(words):
    """A picture that takes the colors of whoever wears it: a stripe of two dots for each word, from below, again and again"""
    numbers, light = Image.new("L", (64, 64)), Image.new("L", (64, 64))
    numbers.putdata([modelbox.DYES.index(words.split()[(63 - y) // 2 % len(words.split())]) for y in range(64) for _ in range(64)])
    light.putdata([110 + 40 * ((x // 4 + y // 4) % 2) for y in range(64) for x in range(64)])
    return modelbox.plt(light, numbers)


def bones(joints, name, tall):
    return [f"node dummy {joint}\n  parent {above or name}\n  position {x * tall:g} {y * tall:g} {z * tall:g}\n  orientation 0 0 0 0\nendnode" for joint, (above, x, y, z) in joints.items()]


def cloak(name, tall):
    """The cloth of all cloaks, on its bones: a sheet from the shoulders down"""
    at = {}
    for joint, (above, *place) in HANGS.items():
        at[joint] = tuple(round(a + b * tall, 4) for a, b in zip(at.get(above, (0, 0, 0)), place))
    rows = [("cloak_shl", "cloak_g", "cloak_shr"), *(tuple(f"c{side}{n}_g" for side in "lmr") for n in (1, 2, 3, 4))]
    faces = [face for high, low in zip(rows, rows[1:]) for a, b, c, d in ((high[0], low[0], low[1], high[1]), (high[1], low[1], low[2], high[2])) for face in square(at[a], at[b], at[c], at[d])]
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} {name[:4]}", "classification CHARACTER", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {name}", "  parent NULL", "endnode", *bones(HANGS, name, tall),
                      mesh("cloth", faces, "cloak_001", name, bones={at[joint]: joint for row in rows for joint in row}), f"endmodelgeom {name}", f"donemodel {name}", ""]).encode()


def body():
    """{name: bytes}: men and women of all races, slim and heavy, of parts, each a box at its joint, who stand and breathe, with a helmet and cloaks. As in the game all races take the pictures of the humans, and whoever is heavy has the clothes of the slim ones"""
    files = {"helm_011.mdl": model("helm_011", mesh("helm", box(0.2, 0.22, 0.26), "helm_011")), "helm_011.plt": striped("metal1 metal1 metal2 leather1"), "ihelm_011.plt": striped("metal1 metal2")}
    files |= {f"cloak_{number:03}.plt": striped("cloth1 cloth1 cloth2 leather1 leather2 metal1 metal2") for number in range(1, CUTS + 1)}
    for sex, (race, tall), heavy in itertools.product("mf", RACES.items(), (0, 2)):
        name, human, wide = f"p{sex}{race}{heavy}", f"p{sex}h0", tall * (1.3 if heavy else 1)
        moves = [f"newanim {move} {name}\n  length 2\n  transtime 0.25\n  animroot {name}\n  node dummy {name}\n    parent NULL\n  endnode\n  node dummy torso_g\n    parent {name}\n    positionkey 2\n      0 0 0 {0.2 * tall:g}\n      1 0 0 {0.21 * tall:g}\n  endnode\ndoneanim {move} {name}"
                 for move in ("pause1", "walk", "sit", "tlknorm", "tlklaugh", "tlkplead", "listen", "victoryfr", "drink", "read", "getmid", "getlow", "meditate", "worship", "deadbck", "sitcrossps")]
        files[f"{name}.mdl"] = "\n".join([f"newmodel {name}", f"setsupermodel {name} NULL", "classification CHARACTER", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {name}", "  parent NULL", "endnode", *bones(JOINTS, name, tall), f"endmodelgeom {name}", *moves, f"donemodel {name}", ""]).encode()
        files[f"{name}_cloak_001.mdl"] = cloak(f"{name}_cloak_001", tall)
        looks = {**{f"{part}{number:03}": (box(0.2 * wide, 0.15 * wide, 0.25 * tall, -0.1 * tall), LOOKS[number][0]) for part in modelbox.BODY for number in (LOOKS if part == "chest" else (1, 2, 3)) if number == 1 or not heavy},
                 **{f"head{number:03}": (box(0.18 * tall, 0.2 * tall, 0.25 * tall), "skin skin skin hair") for number in range(1, 2 if heavy else 26)},
                 **{f"robe{number:03}": (box(0.4 * tall, 0.3 * tall, 1.2 * tall, 0.1 * tall), LOOKS[3][0]) for number in (() if heavy else (3, 4))}}
        looks |= {} if heavy else {f"{part}{number:03}": (box(*(tall * size for size in ((0.4, 0.3, 1.2, 0.1) if part == "robe" else (0.2, 0.15, 0.25, -0.1)))), words)
                                   for part in (*modelbox.BODY, "robe") for number, words in PLAIN.get(re.sub(r"(?<=leg|hin|oot|cep|ore|and)[lr]$", "", part), {}).items()}
        files |= {f"{name}_{look}.mdl": model(f"{name}_{look}", mesh(look, faces, f"{human}_{look}")) for look, (faces, _) in looks.items()}
        files |= {f"{name}_{look}.plt": striped(words) for look, (_, words) in looks.items()} if name == human else {}
    return files


def people():
    files = rules() | body()
    for code, (name, kind, *torso) in GOODS.items():
        robe = {"ArmorPart_Robe": gff.Byte(3)} if "Robe" in name else {}
        worn = {**({"ArmorPart_Torso": gff.Byte(*torso)} if torso else {}), **robe, **{f"{layer}Color": gff.Byte(4) for layer in ("Leather1", "Leather2", "Cloth1", "Cloth2", "Metal1", "Metal2")}} if kind in (2, 4, 7) else {}
        worn |= {"ModelPart2": gff.Byte(11), "ModelPart3": gff.Byte(11)} if KINDS[kind].split()[2] == "2" else {}
        files |= paper.prints("item", {code: name}, BaseItem=gff.Int(kind), ModelPart1=gff.Byte(11), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(1), Subtype=gff.Word(0), CostTable=gff.Byte(2), CostValue=gff.Word(1), Param1=gff.Byte(255), ChanceAppear=gff.Byte(100))] if kind == 7 else []), Comment=gff.CExoString(""), **worn)
    files |= {name: data for name, data in paper.prints("item", {code: one[0] for code, one in GOODS.items()}).items() if name.endswith(".itp")}
    look = dict(Appearance_Type=gff.Word(6), Race=gff.Byte(6), Appearance_Head=gff.Byte(1), LastName=whole.words(""), Subrace=gff.CExoString(""), Comment=gff.CExoString(""), LawfulChaotic=gff.Byte(50), GoodEvil=gff.Byte(50), **{ability: gff.Byte(10) for ability in ("Str", "Dex", "Con", "Int", "Wis", "Cha")},
                FactionID=gff.Word(2), ClassList=gff.List([gff.Struct(2, Class=gff.Int(3), ClassLevel=gff.Short(1))]), FeatList=gff.List([gff.Struct(1, Feat=gff.Word(0))]), SkillList=gff.List([gff.Struct(0, Rank=gff.Byte(0))] * 2),
                Equip_ItemList=gff.List([]), PaletteID=gff.Byte(3), SpecAbilityList=gff.List([]))
    for code, name, sex in (("nw_commale", "Commoner", 0), ("nw_comfemale", "Commoner", 1)):
        files |= paper.prints("creature", {code: name}, Gender=gff.Byte(sex), **look)
    files |= paper.prints("creature", {"nw_wolf": "Wolf"}, **look | dict(Appearance_Type=gff.Word(7), Race=gff.Byte(8), PortraitId=gff.Word(5), SoundSetFile=gff.Word(5), Gender=gff.Byte(4)))
    return files | {name: data for name, data in paper.prints("creature", {"nw_commale": "Commoner", "nw_comfemale": "Commoner", "nw_wolf": "Wolf"}).items() if name.endswith(".itp")}


# ---- its beast ----------------------------------------------------------------------------------
# its bones, each a box: what it hangs on, where, how wide, deep and high, and where the box begins
WOLF = {"body": ("c_wolf", (0, 0, 0.55), (0.3, 0.9, 0.3, -0.15)), "neck": ("body", (0, 0.45, 0.1), (0.16, 0.2, 0.25, 0)), "head": ("neck", (0, 0.15, 0.2), (0.2, 0.36, 0.2, -0.05)), "tail": ("body", (0, -0.6, 0.05), (0.08, 0.3, 0.08, -0.04)),
        **{f"{end}{side}leg": ("body", (0.1 * way, y, -0.1), (0.1, 0.12, 0.45, -0.45)) for end, y in (("f", 0.35), ("h", -0.35)) for side, way in (("l", -1), ("r", 1))}}
# its movements: seconds, which bone turns by how much (around the axis from left to right, in the middle of it), and when a bite hits
MOVES = {"cpause1": (2, "head", 0.1), "cwalk": (1, "flleg", 0.4), "crun": (0.6, "flleg", 0.8), "ccloseh": (1, "neck", -0.5, "hit"), "ca1slashl": (1, "body", -0.3, "hit"), "cdamagel": (0.5, "neck", 0.4), "ckdbck": (1, "body", 1.2), "cdead": (1, "body", 1.5)}


def beast():
    """{name: bytes}: a wolf of boxes who stands, runs and bites, for whoever makes another one on its bones"""
    tree = [f"  node dummy {bone}\n    parent {on}\n  endnode" for bone, (on, *_) in WOLF.items()]
    turned = lambda bone, long, much: f"  node dummy {bone}\n    parent {WOLF[bone][0]}\n    orientationkey 3\n      0 1 0 0 0\n      {long / 2:g} 1 0 0 {much}\n      {long} 1 0 0 0\n  endnode"
    films = ["\n".join([f"newanim {name} c_wolf", f"  length {long}", "  transtime 0.25", "  animroot c_wolf", *(f"  event {long / 2:g} {event}" for event in events), "  node dummy c_wolf\n    parent NULL\n  endnode",
                        *(turned(bone, long, much) if one == bone else row for one, row in zip(WOLF, tree)), f"doneanim {name} c_wolf"]) for name, (long, bone, much, *events) in MOVES.items()]
    whole_ = "\n".join(["newmodel c_wolf", "setsupermodel c_wolf NULL", "classification CHARACTER", "setanimationscale 1", "beginmodelgeom c_wolf", "node dummy c_wolf", "  parent NULL", "endnode",
                        *(mesh(bone, box(*size), "c_wolf", on, at) for bone, (on, at, size) in WOLF.items()), "endmodelgeom c_wolf", *films, "donemodel c_wolf", ""])
    return {"c_wolf.mdl": whole_.encode(), "c_wolf.tga": picture((120, 112, 104), 64, 7), "c_wolf.ssf": gamesounds.write_set({n: (f"c_wolf_{name}", 0xFFFFFFFF) for when, name in (("attack", "atk1"), ("battlecry", "bat1"), ("hurt", "hit1"), ("death", "dead")) for n in gamesounds.KINDS[when]}),
            **{f"po_wolf_{letter}.tga": picture((120, 112, 104), side, 7) for letter, side in zip("hlmst", (256, 128, 64, 32, 16))}}


# ---- its programs --------------------------------------------------------------------------------
def upscaled(command):
    """Stands in for upscaler/upscale.py: a plain enlargement"""
    job = json.loads(Path(command[-1]).read_text("utf-8"))
    for old, new in job["pictures"]:
        with Image.open(old) as page:
            page.resize((page.width * job["times"], page.height * job["times"]), Image.Resampling.BICUBIC).save(new)
    return "\n".join(json.dumps({"done": new, "share": 1}) for _, new in job["pictures"])


def laid(command):
    """Stands in for nwntilemaker/tools/tileforge.js: a tile of open ground, and one for each building of the design, a box as large as its model with a door in its front"""
    program, doing, what = outside.seen(command[1]), command[2], command[3]
    if doing == "save":
        asked = json.loads(outside.seen(what).read_text("utf-8"))
        if not asked["design"].get("name"):
            raise ValueError("A new tileset needs a name.")  # so says the real one
        hak = re.sub(r"\W+", "_", asked["design"]["name"].lower())
        folder = program.parents[1] / "tilesets" / f"ztf01_{hak}"
        (folder / "art").mkdir(parents=True)
        for name, source in asked["files"].items():
            shutil.copyfile(outside.seen(source), folder / name)
        (folder / "tileset.json").write_text(json.dumps(asked["design"]), "utf-8")
        return json.dumps({"id": folder.name, "prefix": "ztf01", "hak": hak})
    folder, = (program.parents[1] / "tilesets").glob(f"{what}_*")
    if doing == "build":
        every, files = [(("Floor",) * 4, ("",) * 4, (), "")], {"ztf01_floor.tga": picture((204, 160, 104), 32, 5), "ztf01_wall.tga": picture((150, 130, 110), 32, 6)}
        for number, one in enumerate([None, *json.loads((folder / "tileset.json").read_text("utf-8"))["features"]]):
            name, walls, stands = f"ztf01_{number}", [], set()
            if one:
                low, high = glb.box(glb.read(folder / one["parts"][0]["file"]))
                walls, stands = box(high[0] - low[0], high[1] - low[1], high[2]), {(x, y) for x in range(10) for y in range(10) if low[0] <= x - 4.5 <= high[0] and low[1] <= y - 4.5 <= high[1]}
                every.append((*every[0][:2], *(((), "") if one.get("strewn") else (((0, low[1]),), one["name"]))))
            files[f"{name}.mdl"] = b"# Made by nwntilemaker\n" + model(name, *(mesh(f"{name}_{part}", faces, f"ztf01_{part}", name) for part, faces in (("floor", squares({(x, y) for x in range(10) for y in range(10)}, 0)), ("wall", walls)) if faces), root=name)
            files[f"{name}.wok"] = walked(name, {(x, y) for x in range(10) for y in range(10)} - stands, stands)
        (program.parents[1] / "export").mkdir(exist_ok=True)
        with (program.parents[1] / "export" / f"{folder.name.removeprefix('ztf01_')}.hak").open("wb") as handle, erf.Writer(handle, FileMagic(b"HAK ")) as out:
            for name, data in sorted((files | listed("ztf01", "Red Desert", ("Floor",), (), every, 0)).items()):
                out.add_file_data(name, data)
        (folder / "out").mkdir()
        for view, color in (("feature01a", (150, 130, 110)), ("demo_layout", (204, 160, 104))):
            Image.new("RGB", (320, 200), color).save(folder / "out" / f"preview_{view}.jpg", "JPEG")
    return f"ok   {folder.name} (1 checks)"


def tower():
    """What somebody modeled in Blender, for the tile maker: a .glb of a plain tower with a color and no picture"""
    corners = [spot for face in box(4, 4, 8) for spot in face]
    faces = [(n, n + 1, n + 2) for n in range(0, len(corners), 3)]
    with tempfile.TemporaryDirectory() as folder:
        glb.write(path := Path(folder) / "tower.glb", [glb.Part(glb.Material("tower_stone", (0.6, 0.5, 0.4, 1), None, False), corners, modelbox.normals_of(corners, faces), [(x / 2 + y / 2, z / 2) for x, y, z in corners], faces, "tower")])
        return path.read_bytes()


def waiting():
    """What players see while an area loads: the table of such pictures, one for any keep, and one that only comes where somebody chose it"""
    return {"loadscreens.2da": table("Label ScriptingName BMPResRef TileSet StrRef", "Random **** **** **** ****", "UserDefined **** **** **** ****", "Keep01 AREA_TRANSITION_KEEP_01 LS_TKEEP_01 TKEEP ****",
                                     "Ship01 AREA_TRANSITION_SHIP_01 LS_SHIP_01 **** ****"),
            **{f"ls_{name}.tga": modelbox.tga(loadpane.folded(loadpane.framed(Image.open(io.BytesIO(picture(color, 128, n)))))) for n, (name, color) in enumerate({"tkeep_01": (120, 104, 82), "ship_01": (60, 92, 120)}.items())}}


TAVERN = """# A tavern with people in it

A *cosy* room with **three** tables, `a well`, 2 < 3 & a [harbor](Ships-and-harbors#boats), [the updates](Patch-notes) and [the game](https://nwn.wiki/x/1).

<div align="center">

<img src="images/toolset_show.webp" alt="A room" width="60%" onerror="alert(1)">

</div>

## Say it like this

| You say | What you get |
|---|---|
| *"A tavern with a cook"* | Somebody behind `a \\| b` |

## Step by step

1. First this:
   - a small thing
   - and another
2. Then `make_person(who="a cook", area="Village")`, and look.

```python
review_area(area="Village")
```

> Mind the fire.

<script>document.title = "bad"</script><a href="javascript:alert(1)">no</a>

<details>
<summary><b>More</b></summary>

`place("Village", [...])` is no whole call.

</details>
"""


@contextlib.contextmanager
def few_pages():
    """The search bar with a list of two pages, which can be read, too. Not with those there are: the tests of the code do without them, see study.files"""
    import findindex
    book = {"A-tavern-with-people-in-it": {"title": "A tavern with people in it", "text": TAVERN, "calls": {'make_person(who="a cook", area="Village")': ["make_person", {"who": "a cook", "area": "Village"}],
                                                                                                          'review_area(area="Village")': ["review_area", {"area": "Village"}]}},
            "Ships-and-harbors": {"title": "Ships and harbors", "text": "# Ships and harbors\n\n" + "What floats.\n\n" * 60 + "## Boats\n\nSmall ones.\n", "calls": {}}}
    pages = [["A tavern with people in it", "A-tavern-with-people-in-it", "A room, people and a talk", "inn", ""], ["Ships and harbors", "Ships-and-harbors", "What floats", "boat", ""]]
    with mock.patch.object(findindex, "index", return_value={"wiki": findindex.WIKI, "stop": ["a", "the"], "same": [], "pages": pages}), \
            mock.patch.object(findindex, "of_now", return_value=json.dumps(book)), mock.patch.object(findindex, "state", return_value="few"):
        yield


CALLED = {90001: "sir", 90002: "madam", 90003: "Sir", 90004: "Madam", 90005: "evening", 90006: "morning"}


def filled_in():
    """What the game fills into a text by itself"""
    return {"stringtokens.2da": table("Token ActionCode Default StrRef1 StrRef2 StrRef3 StrRef4 Category", "FirstName 3 -1 -1 -1 -1 -1 0", "Sir/Madam 1 -1 90003 90004 -1 -1 0", "sir/madam 1 -1 90001 90002 -1 -1 0",
                                      "quarterday 18 -1 90005 90006 90006 90005 1", "GameTime 16 -1 -1 -1 -1 -1 1", "StartAction 19 -1 -1 -1 -1 -1 1")}


@functools.cache
def world():
    """All of it, for paper.opened"""
    return paper.World(tileset() | pieces() | pictures() | tables() | paper.prints("door", {"nw_door_normal": "Door"}) | arms() | sounds() | functions() | people() | beast() | waiting() | filled_in(), VOICES | CALLED, programs={"texture upscaler": (("upscaler/model", "upscaler/packages"), upscaled), "tile maker": (("node", "nwntilemaker/node_modules/zod"), laid)},
                       beside={"submodules/NWNEEGameData/nwscript/game/keep_chair.nss": CHAIR.encode(), "workspace/tower.glb": tower()})


def light_colors():
    """lightcolor.2da: the lights have colors and names, four of each hue as in the game"""
    hues = ("White", 1, 1, 1), ("Yellow", 1, 1, 0), ("Green", 0, 1, 0), ("Aqua", 0, 1, 1), ("Blue", 0, 0, 1), ("Purple", 1, 0, 1), ("Red", 1, 0, 0), ("Orange", 1, 0.5, 0)
    lights = [(f"{kind}{hue}", *(f"{much * max(one, pale):g}" for one in color)) for hue, *color in hues for kind, much, pale in (("PaleDark", 1, 0.5), ("Dark", 1, 0), ("Pale", 2, 0.5), ("", 2, 0))]
    return table("LABEL RED GREEN BLUE TOOLSETRED TOOLSETGREEN TOOLSETBLUE", *(" ".join([*one, *(f"{float(much) / 2:g}" for much in one[1:])]) for one in lights))


def with_lids():
    """The same, and a lid can be heard, and the lights have colors and names"""
    return world().with_files({
        "placeableobjsnds.2da": table("Label Opened Closed Destroyed Used Locked ArmorType", "none **** **** **** **** **** wood", "chest_large a b c **** d wood", "lever a b c d **** wood"),
        "lightcolor.2da": light_colors()})


def with_castles():
    """The same, and "Castle Hall" says what kind of place it is"""
    return world().with_files({"tic01.set": world().files["tkeep.set"]})


def training():
    """The same, and fighters choose feats when they learn: which ones are recommended, which are allowed, and one that only comes much later"""
    small = world()
    heads, *rows = small.files["classes.2da"].decode().split("\r\n")[2:-1]
    wider = [f"{row} {'cls_gift packs' if n == 0 else '**** ****'}".replace(" cls_feat ", " cls_fight " if n == 0 else " cls_feat ") for n, row in enumerate(rows)]
    return small.with_files({
        "classes.2da": "\r\n".join(["2DA V2.0", "", f"{heads} BonusFeatsTable Package", *(line.replace(" packs", " 0") for line in wider), ""]).encode(),
        "packages.2da": table("Label ClassID FeatPref2DA", "Fighter 0 packfeats"), "packfeats.2da": table("FeatIndex Label", "5 Epic_Skin", "7 Cleave", "6 Power", "8 Strong", "2 Dodge", "9 Focus"), "cls_gift.2da": table("Bonus", *(str(n % 2) for n in range(60))),
        "cls_fight.2da": table("FeatLabel FeatIndex List GrantedOnLevel", "Armor 0 3 1", "Focus 9 2 -1", "Power 6 1 -1", "Trained 10 3 4"),
        "feat.2da": table("LABEL FEAT ALLCLASSESCANUSE MINSTR PREREQFEAT1 PreReqEpic", "Armor 1 0 **** **** 0", "Sneak 1 0 **** **** 0", "Dodge 1 1 **** **** 0", "Scribe 1 0 **** **** 0", "Later 1 0 **** **** 0", "Epic_Skin 1 1 **** **** 1",
                          "Power 1 1 13 **** 0", "Cleave 1 1 **** 6 0", "Strong 1 1 25 **** 0", "Focus 1 0 **** **** 0", "Trained 1 0 **** **** 0")})


class Small(unittest.TestCase):
    """What has no shape or no name here would only be missing in a result, and nobody would know why"""
    def test_each_tile_is_seen_and_walked_on(self):
        files, book = world().files, Tileset(world().files["tkeep.set"])
        self.assertEqual(len(book.models), len(tiles()))
        for n, (corners, edges, doors, name) in enumerate(tiles()):
            seen, on = gamemodels.meshes(files[f"{book.models[n]}.mdl"]), walk.triangles(files[f"{book.models[n]}.wok"].decode())
            free = ground(corners, edges)
            self.assertEqual((sum(what == "keep_floor" for what, _ in seen), sum(kind == "0" for _, kind in on), len(on)), (2 * len(free), 2 * len(free), 200), (corners, edges))
            self.assertTrue(all(abs(v) <= 5 for _, spots in seen for (x, y, _), _ in spots for v in (x, y)))
            square_at = lambda x, y: (math.floor(x + 5), math.floor(y + 5))
            middle = lambda spots: [sum(spot[k] for spot, _ in spots) / 3 for k in (0, 1)]
            rock = {square_at(*middle(spots)) for what, spots in seen if what == "keep_black"}
            for spots in (spots for what, spots in seen if what == "keep_wall"):  # a wall is seen from the room, as in the game: the page finds out by that whether one stands between the eye and somebody
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (spot for spot, _ in spots)
                x, y = (by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
                self.assertNotIn(square_at(*(at + way / math.hypot(x, y) / 2 for at, way in zip(middle(spots), (x, y)))), rock, (corners, edges))

    def test_each_piece_has_its_box_its_row_and_its_place_in_the_list(self):
        files = world().files
        rows, listed = hakbox.Table(files["placeables.2da"]), {str(one["RESREF"]) for one in load_gff(files["placeablepalstd.itp"])[0]["MAIN"]}
        self.assertEqual(listed, {*furniture.ROLE_OF, UNSEEN})
        self.assertEqual(rows.rows[227][rows.column("ModelName")], UNSEEN, "a new piece belongs into ADDED, or all kept results move")
        for code, role in furniture.ROLE_OF.items():
            spots = [spot for _, corners in gamemodels.meshes(files[f"{code}.mdl"]) for spot, _ in corners]
            self.assertEqual(rows.rows[int(load_gff(files[f"{code}.utp"])[0]["Appearance"])][rows.column("ModelName")], code)
            self.assertGreaterEqual(min(z for *_, z in spots), 0)
            if role in SIZES:
                self.assertEqual([round(max(v) - min(v), 2) for v in zip(*spots)], [*SIZES[role]], code)

    def test_a_sentence_reads_no_tileset_that_it_does_not_name(self):
        """The real game has three dozen, and each sentence for a preview used to read them all, to find out whether it is the name of one: three seconds, every time"""
        read, real = [], tilebook.read
        with mock.patch.object(tilebook, "read", lambda name, *given: read.append(name) or real(name, *given)), paper.opened(world(), looks_first=True) as module:
            tilebook._load.cache_clear()
            module.call("preview", what="a black wooden box")
            self.assertEqual(read, [])
            title = tilebook.title("tkeep")
            self.assertIn(title, module.call("preview", what=title.lower())[0])
            self.assertEqual({*read}, {"tkeep"})

    def test_a_name_that_nobody_knows_is_no_thing_to_make(self):
        """preview("The Salt Lantern") drew a lantern when no area was called so (yet), and the user's yes made it"""
        with paper.opened(world(), looks_first=True) as module:
            module.call("new_area", name="Old Keep", tileset="tkeep", width=4, height=4)
            before = aurora_mcp.open_wish().steps[:]
            for what in ("The Salt Chest", "Salt Chest", "The Salt Chest > way in", "The Drunken Guard"):
                with self.assertRaisesRegex(Exception, "No area is called 'The Salt Chest'|No area is called 'Salt Chest'|No area is called 'The Drunken Guard'") as error:
                    module.call("preview", what=what)
                self.assertIn("There are: Old Keep (oldkeep)", str(error.exception))
            self.assertEqual(aurora_mcp.open_wish().steps, before)
            module.call("preview", what="The Old Keep")
            self.assertIn("oldkeep", module.scenes[-1])
            module.call("preview", what="a black wooden box")  # says what it is
            self.assertEqual(len(aurora_mcp.open_wish().steps), len(before) + 1)

    def test_a_game_like_it_leaves_it_as_it_is(self):
        """It is made only once for all tests. One that put its own tables in there changed what came out in the next"""
        before = dict(world().files)
        self.assertNotEqual(training().files["feat.2da"], before["feat.2da"])
        self.assertIn("tic01.set", with_castles().files)
        self.assertEqual(world().files, before)

    def test_somebody_is_whole(self):
        """Each part of a body that the engine asks for hangs at a joint that is there. Whoever is no human wears the pictures of the humans, and a cloak hangs on bones that the body has a place for"""
        files = world().files
        nodes = lambda name: {node.name.lower(): node for node in modeltext.read(files[f"{name}.mdl"]).nodes}
        for body in modelbox.BODIES:
            joints = nodes(body)
            self.assertLessEqual({joint for joint, *_ in modelbox.BODY.values()} | {"head_g", "lhand", "rhand", "lforearm", "wings", "tail"}, {*joints})
            self.assertFalse([part for part in (*modelbox.BODY, "head") if f"{body}_{part}001.mdl" not in files])
            pictures = {str(node.values["bitmap"][0]) for part in modelbox.BODY for node in nodes(f"{body}_{part}001").values() if node.kind == "trimesh"}
            self.assertEqual({(name[:4], f"{name}.plt" in files) for name in pictures}, {(f"p{body[1]}h0", True)})
            cloak = nodes(f"{body}_cloak_001")
            cloth, = (node for node in cloak.values() if node.kind == "skin")
            self.assertLessEqual({bone for weights in cloth.tables["weights"] for bone in weights[::2]}, {*cloak})

    def test_every_script_of_ours_compiles_with_its_functions(self):
        """Whoever writes a script that calls something new adds the function above, or no kept result with that script can be made on GitHub"""
        every = [*Path(paper.__file__).parent.glob("libraries/**/*.nss")]
        shared = {path.name: path.read_bytes() for path in every if path.stem.endswith("_inc")}  # what several scripts of a library have in common: it does nothing by itself, and those that name it are compiled with it
        ours = [path for path in every if path.name not in shared and path.stem not in ("au_dm", "au_dm_sql")]  # those two are parts of one script, and test_dmlive compiles it with what lies between them
        self.assertGreater(len(ours), 3)
        self.assertFalse([name for name in shared if not any(f'#include "{name[:-4]}"' in path.read_text("cp1252") for path in ours)])
        with paper.opened(world().with_files(shared)) as module:
            for path in ours:
                said, lines, _ = module.compiled(path.stem, path.read_text("cp1252"))
                self.assertIn("0 Errors", said, f"{path.name}: {lines}. Does it use something of the game for the first time? Then add that to NUMBERS or FUNCTIONS above")
                self.assertEqual(module.files()[f"{path.stem}.ncs"][:8], b"NCS V1.0")

    def test_the_cause_that_is_named_first_is_the_real_one(self):
        """The compiler has one name for a function that doesn't exist and a missing ; in the line above. The answer began with the ;, and a small model does the first thing that it reads"""
        with paper.opened(world()) as module:
            for line, first in (("int n = GetHitDic(OBJECT_SELF);", "a function in this line that doesn't exist"), ("int n = OBJECT_TYPE_CREATUR;", "a name that is declared nowhere")):
                said = "\n".join(map(str, module.call("make_script", name="wrong", code=f"void main()\n{{\n    {line}\n}}\n")))
                self.assertIn(f"Likely cause: {first}", said)

    def test_the_beast_can_lend_its_bones_and_movements(self):
        with paper.opened(world()):
            table = hakbox.Table(world().files["appearance.2da"])
            row = skeletons.found(table, "Wolf")
            self.assertEqual((skeletons.looks(table)[row], skeletons.blueprints()[row]), (("Dog_Wolf", "c_wolf"), "nw_wolf"))
            bones, _, _ = skeletons.skeleton("c_wolf")
            self.assertEqual([bone.name for bone in bones], ["c_wolf", *WOLF])
            spots = [spot for bone in bones for spot in bone.spots]
            self.assertEqual([round(max(v) - min(v), 2) for v in zip(*spots)], [0.3, 1.53, 1.0])  # it stands on the ground, and is as large as a wolf
            self.assertAlmostEqual(min(z for *_, z in spots), 0)
            self.assertEqual({name: (move.long, [event for _, event in move.events], [*move.turns]) for name, move in moves.of_donor("c_wolf").items()}, {name: (long, events, [bone]) for name, (long, bone, _, *events) in MOVES.items()})

    def test_each_weapon_can_be_seen_held_and_painted(self):
        """What the engine reads of a weapon: the models and pictures of its parts, and which field of the sheet each of them shows"""
        files = world().files
        for code, (name, kind, *_) in GOODS.items():
            sort, shape = KINDS[kind].split()[1:3]
            for part in {"2": "tmb", "0": " "}.get(shape, ""):
                stem = f"{sort.lower()}_{part}_011".replace("_ _", "_")
                self.assertTrue({f"{stem}.mdl", f"i{stem}.tga"} <= files.keys(), (name, stem))
        with paper.opened(world()):
            for stem, fields in (("wswls_t_011", {"steel"}), ("wswls_t_012", {"steel", "gold"}), ("wswls_m_021", {"wrap"}), ("waxbt_t_022", {"steel", "gold"}), ("wdbqs_m_011", {"wood"}), ("wdbqs_t_012", {"gold"})):
                self.assertEqual({*gear.shares(stem)}, fields, stem)


if __name__ == "__main__":
    unittest.main()
