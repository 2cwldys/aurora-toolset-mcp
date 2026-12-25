"""How the game's weapons and shields are painted: all metal and leather comes from one sheet of fields. What color one sees on a part follows from it. Engine."""
import functools
import math
from collections import Counter

from PIL import ImageStat

import modeltext
from gamepictures import read_picture
from terrain import found_file

SHEET = "w_metal_tex"
FIELDS = {"steel": (0, 0, 64, 128), "gold": (64, 0, 128, 128), "copper": (128, 0, 192, 128), "dark": (192, 0, 256, 128), "wrap": (0, 128, 64, 192), "wood": (64, 128, 128, 192),
          "iron": (128, 128, 192, 192), "red": (192, 128, 224, 160), "green": (224, 128, 256, 160), "blue": (192, 160, 224, 192), "yellow": (224, 160, 256, 192),
          "steel ring": (0, 192, 32, 224), "gold ring": (32, 192, 64, 224), "copper ring": (64, 192, 96, 224), "white": (0, 224, 96, 256), "marble": (96, 192, 128, 256),
          "black marble": (128, 192, 160, 256), "braid": (160, 192, 192, 256), "brown wood": (192, 192, 224, 256), "orange wood": (224, 192, 256, 256)}  # of 256 x 256, from its upper left


@functools.lru_cache(4)
def opened(name, haks=()):
    """A picture of the haks or the game"""
    for ending in ("tga", "dds"):
        try:
            return read_picture(found_file(f"{name}.{ending}", haks)[0], f"{name}.{ending}")
        except ValueError:
            continue
    raise ValueError(f"There is no picture {name}")


def field_of(u, v):
    x, y = u % 1 * 256, (1 - v % 1) * 256
    return next((name for name, (a, b, c, d) in FIELDS.items() if a <= x < c and b <= y < d), "steel")


def size_of(a, b, c):
    u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
    return math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2


def faces_of(node):
    """[(the field of the sheet, its size)] of each face of a node"""
    spots, laid, out = node.tables["verts"], node.tables.get("tverts") or [[0.1, 0.9, 0]], []
    for face in node.tables["faces"]:
        middle = [sum(float(laid[int(n)][i]) for n in face[4:7]) / 3 for i in (0, 1)]
        out.append((field_of(*middle), size_of(*([float(v) for v in spots[int(n)][:3]] for n in face[:3]))))
    return out


def painted_nodes(model):
    return [n for n in model.nodes if n.kind in ("trimesh", "skin", "danglymesh") and n.tables.get("faces") and str((n.values.get("bitmap") or [""])[0]).lower() not in ("", "null")]


@functools.cache
def shares(file, haks=()):
    """{field or picture: how much of the model it covers} of a part of a weapon"""
    out = Counter()
    for node in painted_nodes(modeltext.read(found_file(f"{file}.mdl", haks)[0])):
        if node.values.get("render", [1])[0] == 0:
            continue
        picture = str(node.values["bitmap"][0]).lower()
        for field, size in faces_of(node):
            out[field if picture == SHEET else picture] += size
    whole = sum(out.values()) or 1
    return {name: size / whole for name, size in out.items()}


def there(name, haks=()):
    try:
        return bool(found_file(name, haks))
    except ValueError:
        return False


@functools.cache
def color_of(file, haks=()):
    """(red, green, blue) of what one sees most on a part of a weapon, or None if it has no model"""
    if not there(f"{file}.mdl", haks) or not (has := shares(file, haks)):
        return None
    most = max(has, key=has.get)
    if most not in FIELDS and not (there(f"{most}.tga", haks) or there(f"{most}.dds", haks)):
        return None
    *color, mirror = ImageStat.Stat(opened(SHEET, haks).resize((256, 256)).crop(FIELDS[most]) if most in FIELDS else opened(most, haks).convert("RGBA")).mean
    mirror = mirror if most in FIELDS else 255
    return tuple(round(c * mirror / 255 + sky * (1 - mirror / 255)) for c, sky in zip(color, (180, 186, 200)))
