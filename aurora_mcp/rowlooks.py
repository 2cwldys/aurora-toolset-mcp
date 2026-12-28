"""How the row of a table looks, for whoever chooses one from a long list: a portrait, what players see while an area loads, or the creature, placeable, door or waypoint itself. A name such as
"plc_a07" tells nobody anything. Engine"""
import barelooks
import loadpane
import scenes
from gamepictures import read_picture

PORTRAIT = 25 / 16  # of its width: so high is what the game shows of it, the rest of the file is empty
SIZES = "lhms"      # of a portrait, the best for a small picture first
WHOLE = {"appearance": ("creature", "utc", ""), "placeables": ("placeable", "utp", ""), "genericdoors": ("door", "utd", ""), "doortypes": ("door", "utd", "t")}  # {table: (what it is, its ending, what a look of it begins with)}
MODELS = {"waypoint": "RESREF", "wingmodel": "MODEL", "tailmodel": "MODEL"}  # {table: the column with the file that is all of it}
TABLES = {"portraits", "loadscreens", "bodybag", *WHOLE, *MODELS}


def piece(on, table, number):
    """scenes.Piece of a row, or ValueError if there is nothing to be seen of it. on: a scenes.Stage"""
    if table == "bodybag":  # what is left of somebody: one of the placeables
        table, number = "placeables", int(on.row(table, number).get("APPEARANCE") or 0)
    if table in WHOLE:
        kind, ending, sign = WHOLE[table]
        look = f"look:{sign}{number}"
        return getattr(on, kind)(barelooks.fields(f"{look}.{ending}", on.haks), barelooks.called(*of(kind, look, on.haks)))
    cells = on.row(table, number)
    if table in MODELS:
        return on.any((cells.get(MODELS[table]) or "").lower())
    name = str(cells.get({"portraits": "BASERESREF", "loadscreens": "BMPRESREF"}[table]) or "").lower()
    files = [f"po_{name}{size}" for size in SIZES] if table == "portraits" else [name]
    file = next((file for one in files for ending in ("dds", "tga") if name and on.pictures.find(file := f"{one}.{ending}")), None)
    if not file:
        raise ValueError(f"There is no picture of row {number} of {table}.2da")
    picture = read_picture(on.pictures.find(file), file)
    if table == "loadscreens":
        return on.card_of(loadpane.unfolded(picture), file)
    return on.card_of(picture.crop((0, 0, picture.width, min(picture.height, round(picture.width * PORTRAIT)))), file)


def of(kind, look, haks):
    table, _, row = barelooks.meant_by(kind, look, haks)
    return table, row


def keyed(code):
    """("portraits", 12) of "portraits/12" """
    table, _, number = code.partition("/")
    if table not in TABLES or not number.isdigit():
        raise ValueError(f"There is nothing to see of {code}")
    return table, int(number)
