"""The lights and the movements of single tiles, which other toolsets call Tile Properties: two main lights, two small ones for its lamps and fires, and up to three things that move by themselves, such as the
sails of a windmill. "Hall > tile 3, 4" counts from the southwest, from 0, as shape_terrain does. Whole rooms get their light from words there. A tileset claims all of them for each of its tiles, so what a tile
really has is read in its model: where nothing would shine or move, nobody is asked. Engine."""
import functools
import re

from nwn import gff

import moods
import terrain
import tilebook
from creatures import plain
from module_check import load_gff, packed

SPOT = re.compile(r"tiles?\s+\(?(\d+)\s*,\s*(\d+)\)?(?:\s*(?:to|-|–)\s*\(?(\d+)\s*,\s*(\d+)\)?)?", re.I)
MAIN, SMALL, MOVES = ("Main Light 1", "Main Light 2"), ("Source Light 1", "Source Light 2"), ("Loop 1", "Loop 2", "Loop 3")
FIELDS = {**dict(zip(MAIN, ("MainLight1", "MainLight2"))), **dict(zip(SMALL, ("SrcLight1", "SrcLight2"))), **dict(zip(MOVES, ("AnimLoop1", "AnimLoop2", "AnimLoop3")))}
INSIDE = {**dict(zip((*MAIN, *SMALL), ("ml1", "ml2", "sl1", "sl2"))), **dict(zip(MOVES, ("animloop01", "animloop02", "animloop03")))}  # how the parts of a model end, and what its movements are called
LIKE = {"lamp": SMALL, "smalllight": SMALL, "movement": MOVES, "animloop": MOVES, "animationloop": MOVES, "animation": MOVES}
HUES = ("white", "yellow", "green", "aqua", "blue", "purple", "red", "orange")


class Outside(ValueError):
    """The area isn't as large as that"""


def box(what):
    """ "tile 3, 4" or "tiles 3, 4 to 6, 5" -> (3, 4, 6, 5), or None if it is no tile"""
    if not (found := SPOT.fullmatch(what.strip())):
        return None
    x1, y1, x2, y2 = (int(n) for n in (*found.groups()[:2], found[3] or found[1], found[4] or found[2]))
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def called(its):
    """The same in words"""
    x1, y1, x2, y2 = its
    return f"tile {x1}, {y1}" if (x1, y1) == (x2, y2) else f"tiles {x1}, {y1} to {x2}, {y2}"


@functools.lru_cache(maxsize=4)
def chart(haks=()):
    """The colors of main lights, as other toolsets show them -> ([#rrggbb], [their names])"""
    names = [" ".join(re.findall(r"[A-Z]?[a-z]+|\d+", str(row.get("LABEL") or n))).lower() for n, row in enumerate(moods.table("lightcolor", haks))]
    return moods.chart(haks), ["none", *names[1:]]


def small(haks=()):
    """The same for lamps and fires. They have only two of each color: every second one"""
    shades = chart(haks)[0][::2][:2 * len(HUES)]
    return shades, ["none", "white", *(f"{dark}{hue}" for hue in HUES[1:] for dark in ("dark ", ""))][:len(shades)]


def row_of(name, value, haks):
    """The number of a color: by its name, its number, or in words such as "dim red" or "torchlight" """
    names = (small if name in SMALL else chart)(haks)[1]
    said = " ".join(str(value).strip().lower().replace("_", " ").split())
    if re.fullmatch(r"\d+(\.0)?", said):
        if int(float(said)) < len(names):
            return int(float(said))
        raise ValueError(f"{name} is a number from 0 to {len(names) - 1}, or a color: {', '.join(names)}. Nothing was changed.")
    if said in ("", "none", "off", "no", "false", "black"):
        return 0
    if said in names:
        return names.index(said)
    try:
        return moods.lights(said)[2 if name in SMALL else 0][0]
    except ValueError:
        raise ValueError(f"{name} has no color {value!r}. There are: {', '.join(names)}. Nothing was changed.") from None


def within(model, haks):
    """Which of these the model of a tile has"""
    try:
        data = terrain.found_file(f"{model}.mdl", haks)[0].lower()
    except ValueError:  # a tile whose model is missing is a hole
        return frozenset()
    return frozenset(name for name, part in INSIDE.items() if re.search(rb"%s(?![a-z0-9])" % part.encode(), data))


def having(tiles, tileset, haks):
    """{number of a tile: which of these it has} for those that are asked for"""
    models = tilebook.load(tileset, list(haks)).models
    return {n: within(models.get(n, ""), tuple(haks)) for n in {int(tile["Tile_ID"]) for _, tile in tiles}}


def those(are, its):
    """[(its place in the list, the tile)] of this box"""
    wide, high = int(are["Width"]), int(are["Height"])
    x1, y1, x2, y2 = its
    if x2 >= wide or y2 >= high:
        raise Outside(f"There is no {called((x2, y2, x2, y2))}: the area has {wide} x {high} tiles, counted from 0 in the southwest. Nothing was changed.")
    return [(y * wide + x, are["Tile_List"][y * wide + x]) for y in range(y1, y2 + 1) for x in range(x1, x2 + 1)]


def meant(label):
    """The setting of this name, or None"""
    said = plain(label)
    said = said.removeprefix("tile_").removesuffix("color")
    if exact := next((name for name in FIELDS if said in (plain(name), FIELDS[name].lower())), None):
        return exact
    kind, n = re.fullmatch(r"(.*?)(\d?)", said).groups()
    return next((names[int(n or 1) - 1] for word, names in LIKE.items() if kind == word and int(n or 1) <= len(names)), None)


def changed(data, its, values, haks):
    """Other lights and movements for these tiles -> (the file of the area, [what to say], [what to look at])"""
    root, form = load_gff(data)
    has = having(tiles := those(root, its), str(root["Tileset"]).lower(), haks)
    wanted, told, more = {}, [], []
    for label, value in values.items():
        if not (name := meant(label)):
            raise ValueError(f"A tile has no {label!r}. It has: {', '.join(FIELDS)}. What stands on it is a thing of its own, and its ground is changed with shape_terrain. Nothing was changed.")
        wanted[name] = row_of(name, value, haks) if name not in MOVES else int(str(value).strip().lower() in ("true", "yes", "on", "1", "1.0"))
    for name, row in wanted.items():
        able = [n for n, tile in tiles if name in has.get(int(tile["Tile_ID"]), ())]
        if not able:
            raise ValueError(f"{called(its).capitalize()} {'has' if len(tiles) == 1 else 'have'} no {spoken(name)}: that comes with the tile, and another one may have it. Nothing was changed.")
        for n in able:
            root["Tile_List"][n] = gff.Struct(root["Tile_List"][n].struct_id, **{**root["Tile_List"][n], f"Tile_{FIELDS[name]}": gff.Byte(row)})
        told.append(f"{name}: {('on' if row else 'off') if name in MOVES else (small if name in SMALL else chart)(haks)[1][row]}")
        if len(able) < len(tiles):
            more.append(f"LOOK: {len(tiles) - len(able)} of these {len(tiles)} tiles {'has' if len(tiles) - len(able) == 1 else 'have'} no {spoken(name)}, so nothing changed there")
    return packed(root, form), [f"{called(its)}, {', '.join(told)}"], more


def spoken(name):
    n = ("first", "second", "third")[int(name[-1]) - 1]
    return f"{n} main light" if name in MAIN else f"{n} light for lamps or fires" if name in SMALL else f"{n} part that moves"


def now(are, its, haks):
    """What a window asks for -> ([(setting, what it is, whether that differs among them)] of those that one of them has, what to say about them)"""
    tiles, tileset = those(are, its), str(are["Tileset"]).lower()
    has, land = having(tiles, tileset, haks), tilebook.load(tileset, list(haks))
    rows = []
    for name, field in FIELDS.items():
        if values := [int(tile.get(f"Tile_{field}", 0)) for _, tile in tiles if name in has.get(int(tile["Tile_ID"]), ())]:
            rows.append((name, bool(values[0]) if name in MOVES else values[0], len({*values}) > 1))
    if len(tiles) > 1:
        return rows, f"{len(tiles)} tiles. What is set here goes to each that has it."
    tile = tiles[0][1]
    ground = ", ".join(dict.fromkeys(one for one, _ in land.tiles.get(int(tile["Tile_ID"]), ()) if one)) or "nothing"
    return rows, f"{land.models.get(int(tile['Tile_ID']), '?')}, tile {int(tile['Tile_ID'])} of its tileset. Its ground: {ground}."
