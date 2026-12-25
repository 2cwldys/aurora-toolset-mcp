"""Shows the game's pictures that fit some words, or those that a tileset uses, on one numbered sheet"""
import functools
import math

from PIL import Image, ImageDraw

import gamemodels
import gamepictures
from gamepictures import Swatch
from terrain import found_file


@functools.lru_cache(maxsize=16)
def used_by(tileset):
    """{picture: (m2, m until it repeats)} of all tiles of a tileset, the most used first"""
    shapes = []
    for model in set(tileset.models.values()):
        try:
            shapes += gamemodels.meshes(found_file(f"{model}.mdl", tileset.haks)[0])
        except (ValueError, IndexError):
            continue
    rows = gamemodels.measured(shapes)
    return {name: (row["size"], row["scale"]) for name, row in sorted(rows.items(), key=lambda r: -r[1]["size"]) if name and name != "null" and "black" not in name}


@functools.lru_cache(maxsize=16)
def of_tileset(tileset):
    """[Swatch] of what a tileset uses, the most used first, also of one in a hak that the list doesn't know"""
    known, out = gamepictures.swatches(), []
    for name, (_, meters) in used_by(tileset).items():
        if name in known:
            out.append(known[name])
        else:
            try:
                picture = gamepictures.opened(name, tileset.haks)
            except (ValueError, OSError):
                continue
            out.append(Swatch(name, gamepictures.kind_of(name), "~" + gamepictures.plain(name), round(meters, 2), "again", gamepictures.mean(picture), gamepictures.clear_part(picture), f"{picture.width} x {picture.height}", ""))
    return out


def sheet(rows, haks=(), side=168, across=6):
    """All of them with number and name. What is see-through shows a checkered ground"""
    down = math.ceil(len(rows) / across)
    page = Image.new("RGB", (across * side, down * (side + 16)), "#20242e")
    pen, checks = ImageDraw.Draw(page), Image.new("RGB", (side - 6, side - 6), "#8a8f9c")
    for x in range(0, side, 12):
        for y in range(0, side, 12):
            if (x + y) // 12 % 2:
                checks.paste("#5b606c", (x, y, x + 12, y + 12))
    for n, row in enumerate(rows):
        x, y = n % across * side, n // across * (side + 16)
        picture = gamepictures.opened(row.name, haks).resize((side - 6, side - 6), Image.Resampling.LANCZOS)
        page.paste(checks, (x + 3, y + 16))
        page.paste(picture, (x + 3, y + 16), picture)
        pen.text((x + 4, y + 3), f"{n + 1} {row.name}", fill="white")
    return page
