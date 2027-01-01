"""Rooms that furnish themselves: a recipe for each kind of room, in the style that the words ask for."""
import collections
import itertools
import math
import random
import re
import zlib

import furniture
import leftright
import madeof
import openair
import space
import whereto
import worlds
from arrange import SIDES, Layout, cells


def dining_hall(a):
    """The high table with the throne before the head wall, long tables on both sides of a runner, a fire, banners. In a small one a single long table"""
    f, great = a.frame, a.frame.broad > 12.5
    royal = a.style in ("royal", "dark", "drow", "dwarf")
    a.hang("great banner" if royal else "trophy", ("head",), 1, near=(f.long, 0))
    a.hang("banner", ("head",), 2, apart=2.4, near=(f.long, 0))
    a.at_wall("fireplace", ("left", "right"), 2 if great else 1, before=1.2, near=None if great else (f.long / 2, 0))
    long = a.piece("long table", 0)
    row = max(long.wide, long.deep)
    if great:
        for u in (f.long - 3.6, f.long - 4.6):
            if a.table(u, 0, "right", sides=(-1,), head="throne" if royal else "armchair", rug="rug"):
                break
        stage = 6.5 if f.long > 24 else 0  # open floor before the high table, for a dance
        rows, first, last = [side * (4.3 + 4.9 * n) for n in range(max(1, int((f.broad / 2 - 4.3 - 2.3) / 4.9) + 1)) for side in (-1, 1)], 3.0, f.long - 7.2 - stage
        if stage:
            a.rug(f.long - 6.6 - stage / 2, 0, "round rug")
    else:
        rows, first, last = [0], 2.6, f.long - 2.2
    many = max(1, min(int((last - first + 0.3) / row), 3))
    for v in rows:
        for n in range(many):
            u = (first + last) / 2 + (n - (many - 1) / 2) * row
            if not great or all(a.fits_table(u, side) for side in (v, -v)):  # on both sides or on none
                a.table(u, v, chair="bench" if great or not a.formal else "chair", ends=(1,) if not great and n == many - 1 else (), rug=None if great else "rug")
    if great:
        for n in range(int((last - 0.4) / 5.6)):
            a.rug(3.2 + 5.59 * n, 0, "runner")
    for v in (-1, 1):
        a.stand("standing light", *f.at(f.long - 3.4, v * (row / 2 + 1.1)))
        if great:
            a.stand("standing light", *f.at(last + 0.8, v * 2.3))
            a.stand("standing light", *f.at(first - 0.7, v * 2.3))
    grand(a)
    a.at_wall("sideboard", ("left", "right"), 4, apart=5, before=0.9)
    lit(a)


def throne_room(a):
    """The throne at the end of a long runner, fires and statues on both sides"""
    f = a.frame
    a.hang("great banner", ("head",), 1, near=(f.long, 0))
    a.hang("banner", ("head",), 4, apart=2.4, near=(f.long, 0))
    a.rug(f.long - 3.4, 0)
    a.key("throne", f.long - 2.0, 0, a.facing("back"))
    for v in (-1, 1):
        a.stand("standing light", *f.at(f.long - 2.0, v * 2.3))
        a.stand("statue", *f.at(f.long - 1.6, v * 4.2), a.facing("back"))
        for n in range(max(1, int((f.long - 9) / 5.6))):
            a.stand("brazier", *f.at(4.0 + 5.6 * n, v * 3.1))
    for n in range(int((f.long - 7.2) / 5.6)):
        a.rug(3.2 + 5.59 * n, 0, "runner")
    a.at_wall("bench", ("left", "right"), 6, apart=4)
    grand(a)
    lit(a)


def courtroom(a):
    """The high table of the judge before the wall, room for the accused, and benches for those who watch"""
    f = a.frame
    a.hang("great banner", ("head",), 1, near=(f.long, 0))
    number = min(range(4), key=lambda n: max(a.piece("long table", n).wide, a.piece("long table", n).deep))
    seat = "armchair" if furniture.ROLE_OF.get(a.piece("armchair", 0).code) == "armchair" else "chair"  # that of a rich hall is a small throne, and a judge takes no throne
    table, chair = a.piece("long table", number), a.piece(seat, 0)
    long, deep = max(table.wide, table.deep), min(table.wide, table.deep)
    turn, u, v = a.facing("back"), f.long - 2.2 - deep / 2, 0.0
    behind = deep / 2 + 0.3 + chair.deep / 2
    those = lambda at_u, at_v: a.free(cells(*f.at(at_u + behind, at_v), chair.wide, chair.deep, turn)) and a.stand("long table", *f.at(at_u, at_v), turn + 90 * (table.deep > table.wide), number=number)
    if high := a.surely(lambda: next(filter(None, (those(*spot) for spot in a.around(u, v, far=5))), None)):
        u, v = f.of(high.x, high.y)
        for aside in (0, -1.3, 1.3) if long > 3.4 else (0,):
            a.surely(lambda: a.stand(seat, *f.at(u + behind, v + aside), turn, number=0))
        for along in (-0.8, 0.8):
            a.on(high, "candle", along)
        a.on(high, "open book")
    for side in (-1, 1):
        a.stand("standing light", *f.at(u, v + side * (long / 2 + 0.9)))
    if f.broad > 7 and (desk := a.key("desk", u - 2.6, v + long / 2, a.facing("right"))):  # of the scribe
        a.seat(desk)
        a.on(desk, "open book")
    a.key("lectern", u - 3.2, v - long / 2 + 0.4, a.facing("ahead"))  # where the witnesses stand
    a.rows("bench", 1.8, u - 4.8, 1.8, aisle=1.0, front="ahead", across=1 if f.broad < 15 else 2)
    a.hang("banner", ("left", "right"), 4, apart=4)
    lit(a, 6)


def grand(a):
    """What a hall of standing has at its walls"""
    great = a.style in ("royal", "rich", "holy", "dark", "drow", "dwarf", "elf")
    if great:
        a.at_wall("statue", ("entry", "head"), 4, apart=3)
    a.corner("plant")
    if great:
        a.at_wall("statue", ("left", "right"), 4, apart=5)
    a.hang("banner", ("left", "right"), 8 if great else 4, apart=4.5)


def lit(a, many=12):
    """Torches between everything else, where the walls are dark"""
    a.hang("torch", many=min(many, 2 + 2 * len(a.room.tiles)), apart=4.5)


def kitchen(a):
    """Stove and cauldron, a table to work at, stores along the walls"""
    f = a.frame
    a.at_wall("stove", ("head", "left", "right"), 1, before=1.0, near=(f.long, 0))
    a.stand("cauldron", *f.at(f.long * 0.72, -f.broad * 0.25)) if f.broad > 6 else None
    for v in ((-2.4, 2.4) if f.broad > 11 else (0,)):
        a.table(f.long * 0.4, v, role="table", chair="stool", sides=(), rug=None)
    a.at_wall("sideboard", many=2)
    a.at_wall("side table", many=1, before=0.8)
    a.heap(["keg", "barrel", "keg"], 3)
    a.heap(["sacks", "sacks", "crate"], 3)
    a.heap(["pots", "pots"], 3)
    a.at_wall("firewood", near=(f.long, 0))
    a.at_wall("meat", before=0.8)
    a.at_wall("barrel", many=2)
    lit(a, 4)


def bedroom(a, many=1):
    """A bed with its head to the wall, what belongs beside it, a wardrobe, a chest, a desk"""
    f = a.frame
    beds = a.at_wall("large bed" if many == 1 else "bed", ("head", "left", "right"), many, before=1.0, near=(f.long, 0) if many == 1 else None, apart=3)
    for bed in beds:
        cos, sin = math.cos(math.radians(bed.turn)), math.sin(math.radians(bed.turn))
        for side in (-1, 1):
            far = side * (bed.piece.wide / 2 + 0.55), bed.piece.deep / 2 - 0.45
            a.stand("night table", bed.x + far[0] * cos - far[1] * sin, bed.y + far[0] * sin + far[1] * cos, bed.turn)
        a.stand("chest", bed.x + (bed.piece.deep / 2 + 0.7) * sin, bed.y - (bed.piece.deep / 2 + 0.7) * cos, bed.turn)
        if many == 1:
            x, y = f.of(bed.x + 1.2 * sin, bed.y - 1.2 * cos)
            a.rug(x, y, "rug", "right" if abs(sin) > 0.7 and f.ahead[0] == 0 or abs(cos) > 0.7 and f.ahead[1] == 0 else "ahead")
    a.at_wall("wardrobe", many=1 + (len(beds) > 2))
    if desks := a.at_wall("desk", many=1, before=1.2):
        a.seat(desks[0])
        a.on(desks[0], "candle", 0.6)
    a.at_wall("mirror") if a.formal else None
    a.at_wall("drawers")
    if a.style in ("royal", "rich") and f.long > 7:
        a.at_wall("couch", before=1.0)
        a.at_wall("fireplace", before=1.2)
    a.corner("plant", 2)
    a.hang("painting", many=3, apart=3)
    lit(a, 3)


def guest_room(a):
    """Several beds"""
    bedroom(a, 4)


def library(a):
    """Shelves along the walls and across the room, tables to read at"""
    f = a.frame
    a.at_wall("bookcase", many=10, before=0.9)
    if f.broad > 11 and f.long > 12:
        a.rows("bookcase", f.long * 0.55, f.long - 2.5, 3.2, aisle=1.6, across=2)
    for v in ((-3.2, 3.2) if f.broad > 11 else (0,)):
        if table := a.table(f.long * 0.27, v, role="table", chair="chair", setting=False, rug="rug" if f.broad < 11 or a.formal else None):
            for n, role in enumerate(("open book", "candle", "books")):
                a.on(table[0], role, (n - 1) * 0.7)
    a.stand("lectern", *f.at(f.long * 0.5, 0), a.facing("back"))
    a.at_wall("globe") or a.stand("globe", *f.at(f.long * 0.5, f.broad * 0.4))
    a.loose("books", 2, 0.2)
    a.hang("painting", many=2, apart=4)
    a.stand("standing light", *f.at(f.long * 0.42, -1.6))
    a.stand("standing light", *f.at(f.long * 0.42, 1.6))
    lit(a, 6)


def study(a):
    """A desk that looks to the door, books behind it"""
    f = a.frame
    a.rug(f.long * 0.62, 0)
    if desk := a.key("desk", f.long * 0.62, 0, a.facing("back")):
        a.seat(desk, "armchair" if a.formal else "chair", 1)
        for v in (-0.7, 0.7) if a.takes("chair") else ():
            piece = a.piece("chair", 0)
            a.put(piece, *f.at(f.long * 0.62 - desk.piece.deep / 2 - 1.0, v), a.facing("ahead"), "chair") if a.takes("chair") else None
        a.on(desk, "candle", 0.7, 0.2)
        a.on(desk, "open book", -0.3)
    a.at_wall("bookcase", ("head", "left", "right"), 4, before=0.8)
    a.at_wall("globe", ("head", "left", "right"))
    a.at_wall("drawers")
    a.at_wall("couch", before=1.0) if a.formal else None
    a.hang("wall map", many=1)
    a.hang("painting", many=3, apart=3)
    a.corner("plant", 2)
    lit(a, 3)


def barracks(a):
    """Bunks along the walls with a chest each, a table in the middle, arms at hand"""
    f = a.frame
    for bunk in a.at_wall("bunk", ("left", "right"), 10, before=0.9, apart=2.2):
        sin, cos = math.sin(math.radians(bunk.turn)), math.cos(math.radians(bunk.turn))
        a.stand("chest", bunk.x + (bunk.piece.deep / 2 + 0.45) * sin, bunk.y - (bunk.piece.deep / 2 + 0.45) * cos, bunk.turn)
    a.surely(lambda: a.table(f.long * 0.5, 0, role="long table", chair="bench"))
    a.at_wall("weapon rack", ("head", "entry", "left", "right"), 2)
    a.at_wall("shield rack", ("head", "entry", "left", "right"))
    a.corner("barrel", 2)
    a.hang("banner", many=2, apart=6)
    a.hang("shield", many=4, apart=4)
    lit(a, 6)


def armory(a):
    """Racks for everything that cuts, and dummies to try it on"""
    f = a.frame
    a.at_wall("weapon rack", many=4)
    a.at_wall("shield rack", many=2)
    a.at_wall("lances", many=2)
    for v in (-1, 1):
        a.stand("dummy", *f.at(f.long * 0.6, v * 1.8), a.facing("back"))
    a.at_wall("chest", many=2)
    a.at_wall("target", ("head",), before=3)
    a.heap(["crate", "crate", "barrel"], 4)
    a.hang("shield", many=8, apart=2.6)
    lit(a, 6)


def smithy(a):
    """The forge at the wall, the anvil before it, water to quench"""
    f = a.frame
    for forge in a.at_wall("forge", ("head", "left", "right"), before=2.2, near=(f.long, 0)):
        sin, cos = math.sin(math.radians(forge.turn)), math.cos(math.radians(forge.turn))
        far = forge.piece.deep / 2
        a.surely(lambda: a.stand("anvil", forge.x + (far + 1.5) * sin, forge.y - (far + 1.5) * cos, forge.turn))
        a.stand("trough", forge.x + (far + 0.6) * sin + 1.7 * cos, forge.y - (far + 0.6) * cos + 1.7 * sin, forge.turn)
    a.at_wall("firewood", near=(f.long, 2))
    a.at_wall("weapon rack", many=2)
    a.at_wall("side table", before=0.8)
    a.at_wall("shield rack")
    a.heap(["crate", "barrel", "sacks"], 4)
    a.stand("sawhorse", *f.at(f.long * 0.4, f.broad * 0.3), 30)
    a.at_wall("barrel")
    lit(a, 4)


def temple(a):
    """The altar at the end of the aisle between the pews"""
    f = a.frame
    a.hang("great banner" if a.style == "royal" else "banner", ("head",), 3, apart=2.4, near=(f.long, 0))
    a.at_wall("great statue" if f.long > 14 else "statue", ("head",), before=0.3, near=(f.long, 0))
    a.rug(f.long - 5.2, 0)
    altar = a.key("altar", f.long - 4.6, 0, a.facing("back"))
    for v in (-1, 1):
        a.stand("standing light", *f.at(f.long - 4.6, v * 2.2))
        a.stand("flowers", *f.at(f.long - 3.4, v * 3.2)) if a.style != "dark" else a.stand("brazier", *f.at(f.long - 3.4, v * 3.4))
    for n in range(int((f.long - 8.2) / 5.6)):
        a.rug(3.2 + 5.59 * n, 0, "runner")
    a.rows("pew", 3.4, f.long - 8.4, 1.7, aisle=2.1, front="ahead", across=1 if f.broad < 20 else 2)
    a.stand("lectern", *f.at(f.long - 6.6, 2.2), a.facing("back"))
    if altar:
        a.on(altar, "candle", -0.55)
        a.on(altar, "candle", 0.55)
    grand(a)
    lit(a, 6)


def classroom(a):
    """Benches in rows before the teacher's desk, a map to point at, books"""
    f = a.frame
    a.hang("wall map", ("head",), 1, near=(f.long, 0))
    if desk := a.key("desk", f.long - 2.4, 0, a.facing("back")):
        a.on(desk, "open book", -0.4)
        a.on(desk, "candle", 0.5)
    a.stand("globe", *f.at(f.long - 2.4, min(2.8, f.broad * 0.35)))
    if (rows := a.in_rows.get("desk")) and (those := set_in_rows(a, "desk", *rows)):  # they sit at desks
        a.rowed["desk"] = len(those)
    else:
        a.rows("bench", 2.6, f.long - 4.6, 1.8, aisle=1.4, front="ahead", across=1 if f.broad < 15 else 2)
    a.at_wall("bookcase", ("left", "right"), 2)
    a.corner("plant", 2)
    a.hang("painting", many=2, apart=4)
    lit(a, 5)


def theater(a):
    """Rows of seats before a stage of carpets between lights, with what the actors need"""
    f = a.frame
    a.hang("great banner", ("head",), 3, apart=2.4, near=(f.long, 0))
    a.rug(f.long - 3.2, 0, along="right") if f.broad > 7 else None
    for v in (-1, 1):
        a.stand("standing light", *f.at(f.long - 5.0, v * 2.8))
    a.stand("harp", *f.at(f.long - 2.2, -2.2), a.facing("back"))
    a.stand("stool", *f.at(f.long - 2.2, -3.1), a.facing("back"))
    a.stand("armchair", *f.at(f.long - 2.6, 2.0), a.facing("back"))
    a.rows("pew", 2.8, f.long - 6.6, 1.8, aisle=1.8, front="ahead", across=1 if f.broad < 17 else 2)
    a.at_wall("statue", ("left", "right"), 2)
    grand(a)
    lit(a, 6)


def dressing_room(a):
    """Where actors put on their costumes: a mirror over a table with candles for each, wardrobes, chests full of old clothes"""
    f = a.frame
    for table in a.at_wall("side table", ("left", "right"), 2, before=1.2, apart=3):
        a.seat(table, "stool")
        a.on(table, "candle", 0.4)
    a.hang("mirror", ("left", "right", "head"), 2, apart=3)
    a.at_wall("wardrobe", many=2)
    a.at_wall("chest", many=2, before=0.8)
    a.rug(f.long * 0.5, 0, "rug") if f.broad > 7 else None
    a.stand("couch", *f.at(f.long * 0.5, 0), a.facing("back")) if a.style in ("royal", "rich") and f.broad > 7 else None
    lit(a, 3)


def crypt(a):
    """The dead in rows, the one that counts at the end"""
    f = a.frame
    a.key("tomb" if f.broad > 9 else "coffin", f.long - 2.4, 0, a.facing("back"))
    for v in (-1, 1):
        a.stand("standing light", *f.at(f.long - 2.4, v * 2.6))
    if f.long > 7:
        a.rows("coffin", 3.2, f.long - 5.6, 3.4, aisle=1.5, front="back", across=2 if f.broad > 13 else 1)
    a.at_wall("statue", many=2, apart=3)
    a.at_wall("urn", many=5, before=0.3)
    a.corner("bones", 2)
    a.loose("bones", 3, 0.2)
    a.loose("skulls", 1, 0.2)
    lit(a, 5)


def prison(a):
    """Where the guards sit, and what waits for those who don't talk"""
    f = a.frame
    a.round(f.long * 0.3, 0, 3, chair="stool")
    a.at_wall("weapon rack", ("entry", "left", "right"))
    a.at_wall("cage", ("head", "left", "right"), 2, before=0.8)
    a.at_wall("torture", ("head", "left", "right"), before=0.8)
    a.heap(["hay", "hay"], 2)
    a.at_wall("barrel")
    a.loose("bones", 2, 0.2)
    lit(a, 5)


def treasury(a):
    """More than one can carry: the best on a pedestal, chests in rows and at the walls, gold in heaps between them"""
    f = a.frame
    a.key("pedestal", f.long * 0.6, 0, a.facing("back"))
    a.at_wall("chest", many=5, before=0.6)
    if f.broad > 7:
        a.rows("chest", 2.8, f.long - 1.5, 3.2, aisle=2.0, front="back", across=1 if f.broad < 13 else 2)
    a.loose("treasure", 4, 0.1, 0.5, (f.long * 0.6, 0, 4))
    a.loose("treasure", int(f.long * f.broad / 30), 0.2, 0.4)
    a.at_wall("statue", many=4, apart=3)
    a.at_wall("shield rack")
    a.corner("urn", 4)
    a.hang("painting", many=3, apart=3)
    lit(a, 5)


def laboratory(a):
    """Tables with glass and powders, a globe of light, books, and something in the cauldron"""
    f = a.frame
    a.key("orb", f.long * 0.62, 0)
    a.at_wall("alchemy", many=3, before=0.9)
    a.at_wall("bookcase", many=3, before=0.8)
    a.at_wall("glass", many=2, apart=1.2)
    a.stand("cauldron", *f.at(f.long * 0.3, f.broad * 0.28)) if f.broad > 7 else None
    a.stand("telescope", *f.at(f.long * 0.8, -f.broad * 0.32), 40)
    if desks := a.at_wall("desk", before=1.2):
        a.seat(desks[0])
        a.on(desks[0], "crystal ball", 0.5)
        a.on(desks[0], "open book", -0.3)
    a.at_wall("globe")
    a.loose("books", 2, 0.2)
    a.corner("urn", 2)
    lit(a, 5)


def storage(a):
    """Heaps of goods along the walls, and rows of them in a large one"""
    f = a.frame
    for roles in (["crate", "crate", "crate", "barrel"], ["barrel", "barrel", "keg"], ["sacks", "sacks", "crate"], ["crate", "pots", "sacks"], ["barrels", "barrel"], ["pots", "pots"]):
        a.heap(roles, 5 if f.long * f.broad > 90 else 3)
    if f.broad > 10 and f.long > 10:
        a.rows("barrels", f.long * 0.35, f.long * 0.75, 3.2, aisle=1.6, across=2)
    a.at_wall("chest", many=2)
    a.at_wall("wheelbarrow", before=0.3)
    a.at_wall("drawers")
    lit(a, 4)


def brewery(a):
    """The vats in the middle, where one walks around them, the fire under it all, and what is ready in barrels along the walls"""
    f = a.frame
    for forge in a.at_wall("forge", ("head", "left", "right"), before=1.8, near=(f.long, 0)):
        a.at_wall("firewood", near=f.of(forge.x, forge.y))
    a.rows("vat", f.long * 0.3, f.long * 0.72, 3.6, aisle=1.4, across=2) if f.broad > 8 else a.at_wall("vat", many=2, before=1.2)
    a.at_wall("side table", before=0.9)
    for roles in (["barrel", "barrel", "keg"], ["barrel", "keg"], ["sacks", "sacks", "crate"]):
        a.heap(roles, 5 if f.long * f.broad > 90 else 3)
    lit(a, 4)


def bathhouse(a):
    """Its middle stays free for the water: benches to rest on along the walls, a table with a jug, plants in all corners, statues, and where one leaves one's clothes"""
    f = a.frame
    a.at_wall("statue", ("head",), 2, apart=3)
    a.at_wall("bench", ("left", "right"), 4, apart=2.4)
    a.at_wall("wardrobe", ("foot", "left", "right"), 1, near=(0, 0))
    if table := a.at_wall("side table", ("left", "right"), 1, before=1.0):
        a.on(table[0], "bottle", -0.3)
        a.on(table[0], "candle", 0.4)
    a.corner("plant", 4)
    a.hang("painting", many=2, apart=4)
    lit(a, 6)


def tavern(a):
    """The bar with kegs behind it, round tables all over the room, a fire, a corner for music"""
    f = a.frame
    if bar := a.key("bar", f.long - 2.6, 0, a.facing("back")):
        a.seats(bar, "stool", 4)
        for n, role in enumerate(("cup", "bottle", "cup", "candle")):
            a.on(bar, role, (n - 1.5) * 1.0, 0.2)
    a.at_wall("keg", ("head",), 3, before=0.2, near=(f.long, 0))
    a.at_wall("sideboard", ("head",), before=0.2)
    a.at_wall("fireplace", ("left", "right"), before=1.5, near=(f.long * 0.5, 0))
    across, along = max(1, int((f.broad - 0.8) / 4.6)), max(1, int((f.long - 7.0) / 4.4))
    most, spots = 4 + len(a.room.tiles) // 2 - a.own_tables(), [(n, k) for n in range(along) for k in range(across)]  # with those of the tileset, and there is still floor to dance and to fight on
    for n, k in spots if most >= len(spots) else a.deal.sample(spots, len(spots)):
        shift = a.deal.uniform(-0.35, 0.35), a.deal.uniform(-0.35, 0.35)
        if most > 0 and a.round(2.6 + (f.long - 7.6) * (n + 0.5) / along + shift[0], (k - (across - 1) / 2) * f.broad / across + shift[1], a.deal.choice((3, 4, 4)), chair="stool" if a.style in ("plain", "poor", "wild") else "chair"):
            most -= 1
    a.corner("barrel", 2)
    if stool := a.corner("stool", 1):
        a.stand("lute", stool[0].x, stool[0].y - 0.9, 40)
    a.heap(["barrel", "keg", "crate"], 3)
    a.hang("trophy", many=5, apart=3)
    a.hang("dartboard", many=1)
    lit(a, 6)


def shop(a):
    """The counter before the back wall, goods on shelves and tables, more in crates"""
    f = a.frame
    if counter := a.key("counter", f.long - 2.7, 0, a.facing("back")):
        a.on(counter, "scales", -0.6)
        a.on(counter, "candle", 0.8)
    a.at_wall("bookcase", ("head",), 2, before=0.2, near=(f.long, 0))
    a.at_wall("chest", ("head",), before=0.2)
    a.at_wall("sideboard", ("left", "right"), 2, before=0.8)
    for v in (-1, 1):
        if table := a.stand("side table", *f.at(f.long * 0.4, v * f.broad * 0.22), a.facing("back")):
            for n, role in enumerate(a.deal.sample(("cloth", "pots", "bottle", "books", "cup", "food"), 3)):
                a.on(table, role, (n - 1) * 0.65) if role not in ("cloth", "pots") else None
    a.at_wall("cloth", many=2)
    a.heap(["crate", "barrel", "pots"], 4)
    a.heap(["crate", "sacks"], 3)
    a.at_wall("weapon rack", ("left", "right", "entry"))
    a.rug(f.long * 0.4, 0) if f.broad > 7 else None
    a.hang("shield", many=3, apart=3)
    lit(a, 4)


def market(a):
    """Outdoors: tables with goods in two rows, with a way between them, and what isn't sold yet behind them"""
    f = a.frame
    goods = ("food", "bottle", "flowers", "books", "cup", "scales")  # no fish: those of the game hang on a rack as tall as a man
    spots = [(f.long * u, v * (2.6 + far)) for far in (0, 3.5, 7, 10.5) for u in (0.5, 0.3, 0.7, 0.15, 0.85) for v in (-1, 1)]  # houses and a well stand on a square, too
    many = 0
    for u, v in spots:
        if many < 6 and (table := a.stand("side table", *f.at(u, v), a.facing("left" if v < 0 else "right"), more=0.6)):
            many += 1
            for n, role in enumerate(a.deal.sample(goods, 2)):
                a.on(table, role, (n - 0.5) * 0.7)
            a.stand(a.deal.choice(("crate", "barrel", "sacks", "pots")), *f.at(u + 1.6, v + math.copysign(1.4, v)))


def council(a):
    """One table for all who have a say, and the map on the wall"""
    f = a.frame
    row = max(a.piece("long table", 0)[1][3:5])
    many = 2 if f.long > 2 * row + 6 else 1
    for n in range(many):
        a.surely(lambda: a.table(f.long / 2 + (n - (many - 1) / 2) * row, 0, ends=(1,) if n == many - 1 else (), rug="rug"))
    a.hang("wall map", ("head",), 1, near=(f.long, 0))
    a.at_wall("bookcase", ("left", "right"), 2)
    a.at_wall("fireplace", ("left", "right"), before=1.2)
    grand(a)
    lit(a, 6)


def entrance(a):
    """What receives those who come in"""
    f = a.frame
    for n in range(max(1, int((f.long - 1) / 5.6))):
        a.rug(3.2 + 5.59 * n, 0, "runner")
    a.at_wall("statue", ("left", "right"), 4, apart=4)
    a.at_wall("bench", ("left", "right"), 2)
    a.at_wall("side table", ("head",), near=(f.long, 0))
    grand(a)
    a.hang("painting", many=4, apart=3)
    lit(a, 6)


def living_room(a):
    """The fire with seats before it, a table for the family, what is needed every day"""
    f = a.frame
    for fire in a.at_wall("fireplace", ("head", "left", "right"), before=2.6, near=(f.long, 0)):
        sin, cos = math.sin(math.radians(fire.turn)), math.cos(math.radians(fire.turn))
        at = lambda far, side: (fire.x + (fire.piece.deep / 2 + far) * sin + side * cos, fire.y - (fire.piece.deep / 2 + far) * cos + side * sin)
        a.rug(*f.of(*at(2.2, 0)), "rug", "right" if abs(cos) > 0.7 else "ahead")
        a.stand("couch", *at(3.6, 0), fire.turn + 180)
        a.stand("armchair", *at(2.0, 2.4), fire.turn - 90) if a.formal else a.stand("stool", *at(1.8, 2.0), fire.turn - 90)
        a.at_wall("firewood", near=f.of(*at(0, 1.8)))
    a.round(f.long * 0.3, -f.broad * 0.22, 4) or a.round(f.long * 0.35, f.broad * 0.2, 4) or a.round(f.long * 0.3, 0, 3)
    a.at_wall("bookcase")
    a.at_wall("sideboard")
    a.at_wall("chest")
    a.at_wall("drawers")
    a.corner("plant", 2)
    a.hang("painting", many=3, apart=3)
    lit(a, 3)


def workshop(a):
    f = a.frame
    a.at_wall("side table", many=2, before=0.9)
    a.stand("sawhorse", *f.at(f.long * 0.5, -1), a.facing("back"))
    a.at_wall("loom", before=1.0)
    a.stand("easel", *f.at(f.long * 0.65, f.broad * 0.25), a.facing("back"))
    a.at_wall("firewood")
    a.heap(["crate", "barrel", "sacks"], 4)
    a.heap(["cloth", "crate"], 2)
    a.at_wall("drawers")
    a.at_wall("stool", many=2)
    lit(a, 4)


def parlor(a):
    """Music, paintings and soft seats"""
    f = a.frame
    a.rug(f.long * 0.6, 0, "round rug")
    a.stand("harp", *f.at(f.long * 0.72, -1.2), a.facing("back"))
    a.stand("stool", *f.at(f.long * 0.72, -2.1), a.facing("back"))
    a.at_wall("couch", many=3, before=1.0, apart=4)
    a.round(f.long * 0.3, f.broad * 0.22, 3)
    a.at_wall("birdcage")
    a.at_wall("fireplace", before=1.4)
    a.corner("plant")
    a.hang("painting", many=6, apart=2.6)
    lit(a, 4)


def den(a):
    """A camp in a cave: a fire, places to sleep, what was carried in here"""
    f = a.frame
    fire = a.near("campfire", f.long * 0.5, 0, more=1.2)
    u, v = f.of(fire[0].x, fire[0].y) if fire else (f.long * 0.5, 0)
    a.ring(u, v, "log" if a.style != "wild" else "rock", 3, 2.2, 60)
    a.ring(u, v, "bedroll", 6, 3.6, 30)
    a.heap(["crate", "barrel", "sacks"], 5)
    a.heap(["barrel", "crate"], 3)
    a.at_wall("chest")
    a.at_wall("weapon rack")
    a.loose("bones", 4 if a.style == "wild" else 2, 0.2)
    if a.style == "wild":
        a.ring(u, v, "skull pole", 4, 5, 45)
        a.loose("skulls", 2, 0.2)
        a.loose("skeleton", 1, 0.2)
    a.at_wall("firewood", many=2)
    a.at_wall("brazier", many=2, apart=6)
    a.loose("mushrooms", 3, 0.2, 0.7)


def lair(a):
    """Where something lives that eats people"""
    f = a.frame
    a.loose("bones", 7, 0.2)
    a.loose("skulls", 3, 0.2)
    a.loose("skeleton", 3, 0.2)
    a.loose("treasure", 4, 0.1, 0.8, (f.long * 0.7, 0, 5))
    a.at_wall("chest", many=2, near=(f.long, 0))
    a.loose("mushrooms", 4, 0.3)
    a.at_wall("rock", many=5, before=0.3)


def cavern(a):
    """What grows and lies in a cave where nobody lives"""
    a.loose("mushrooms", 5, 0.3)
    a.at_wall("rock", many=6, before=0.3)
    a.loose("bones", 1, 0.2)
    a.at_wall("crystal", many=2, before=0.3) if a.style in ("drow", "elf") else None


def stable(a):
    f = a.frame
    a.heap(["hay", "hay", "hay"], 6)
    a.heap(["hay", "sacks"], 4)
    a.at_wall("trough", many=2)
    a.at_wall("wagon wheel", before=0.3)
    a.at_wall("wheelbarrow", before=0.3)
    a.at_wall("barrel", many=3)
    a.stand("sawhorse", *f.at(f.long * 0.5, f.broad * 0.2), 20)
    lit(a, 3)


# (the words for it, the recipe): the first one that fits
ROOMS = ((r"(?:rooms?|chambers?|quarters)\b[^,.;]*\bwhere\b[^,.;]*\b(?:sleeps?|sleeping|lives?)|[\w-]+['’]s? (?:bed ?rooms?|bed ?chambers?|sleeping \w+)", bedroom),  # "the cook's bedroom" is no kitchen
         (r"dining ?(?:halls?|rooms?)|banquet\w*|feast\w*|mess ?halls?|great halls?|mead ?halls?|refector\w+", dining_hall), (r"throne ?(?:rooms?|halls?)|audience\w*|grand halls?|(?:king|queen|lord|lady|ladie|prince|princess|duke|baron)\W?s?\W? halls?|royal halls?|halls? of (?:the )?(?:\w+ )?(?:king|queen|lord)s?", throne_room),
         (r"court ?rooms?|court ?houses?|tribunals?|courts? of (?:law|justice)", courtroom), (r"class ?rooms?|lecture\w*|school ?rooms?", classroom), (r"(?:dressing|changing|costume|make ?up|powder) ?(?:rooms?|chambers?)|cloak ?rooms?|wardrobe rooms?", dressing_room), (r"theat(?:er|re)s?|auditoriums?|opera\w*|playhouse|concert\w*|stages?", theater),
         (r"kitchens?|cook\w*|scullery|galleys?", kitchen), (r"guest ?rooms?|dormitor\w+|infirmar\w+|sick ?rooms?|hospital\w*", guest_room), (r"bed ?(?:rooms?|chambers?)|(?<!log )(?<!hunting )cabins?|sleeping\w*|chambers? of the (?:king|queen|lord|lady)|nursery", bedroom),
         (r"librar\w+|archives?|scriptorium", library), (r"stud(?:y|ys|ies)|offices?|den of a (?:scholar|noble)", study), (r"barracks|guard ?(?:rooms?|houses?)|garrison", barracks), (r"armou?r(?:y|ies)|training\w*|arsenal", armory),
         (r"smith\w*|forges?|blacksmith\w*", smithy), (r"temples?|chapels?|church\w*|shrines?|sanctuar\w+|cathedral|altars?|sanctum", temple), (r"crypts?|tombs?|mausoleum\w*|burial\w*|catacombs?|ossuar\w+|graves?|coffins?|barrows?", crypt),
         (r"jails?|prisons?|dungeons?|torture\w*|cells?", prison), (r"treasur\w+|vaults?|hoard", treasury), (r"laborator\w+|labs?|alchem\w+|wizards?|mages?|sorcer\w+|warlocks?|observator\w+|arcane\w*|ritual\w*|summoning\w*", laboratory),
         (r"bath(?:ing)? ?(?:houses?|halls?|rooms?|chambers?)|(?:public|thermal|roman|hot|royal) baths|baths|spas?|saunas?|wash ?rooms?", bathhouse), (r"brew\w*|distiller\w+|still ?rooms?|vat ?rooms?", brewery), (r"taverns?|tasting ?rooms?|tap ?rooms?|inns?|pubs?|bar ?rooms?|common ?rooms?|ale ?houses?|bordello|brothel", tavern), (r"shops?|stores?(?! ?rooms?)|markets?|boutique|trader\w*|merchants?", shop),
         (r"storages?|store ?rooms?|cellars?|warehouses?|cargo\w*|pantr\w+|larders?|basements?|attics?|(?:hay ?)?lofts?|closets?|hold", storage), (r"council\w*|meeting ?\w*|war ?rooms?|conference|map ?rooms?|strategy", council),
         (r"entrance ?(?:halls?|rooms?|chambers?)?|lobb(?:y|ies)|foyer|vestibule|galler(?:y|ies)|corridors?|hall ?ways?|museum", entrance), (r"music\w*|parlou?rs?|salons?|ball ?rooms?|drawing ?rooms?", parlor),
         (r"living ?rooms?|sitting ?rooms?|homes?|houses?|cottages?|huts?|farm\w*", living_room), (r"workshops?|tailor\w*|carpenter\w*|atelier|weaver\w*", workshop), (r"stables?|barns?|stalls?", stable),
         (r"camps?|hide ?outs?|dens?|bandits?|goblins?|kobolds?|orcs?|smugglers?|refuge", den), (r"lairs?|nests?|beasts?|monsters?|ogres?|trolls?|dragons?", lair),
         (r"(?!dead\b|fallen\b|ancestors?\b)[a-z-]+['’]s? (?:(?:own|small|little|large|private) )?(?:rooms?|chambers?|quarters)|(?:rooms?|chambers?|quarters) of (?:the|an?|his|her) (?!dead\b|fallen\b|ancestors?\b)[a-z-]+", bedroom))  # whose it is, and nothing of what they do there
# what a room is where the words say no more than that it is one: in a castle, in a house, in a dungeon
VARIED = {"rich": (entrance, study, armory, bedroom, storage, parlor, council), "livingroom": (living_room, bedroom, storage, study, guest_room), "": (entrance, storage, prison, armory, laboratory)}


# what stands in a room and who is there tell what it is for, too: (the words, what such a room is called)
HINTS = ((r"thrones?|kings?|queens?", "throne room"), (r"altars?|priests?|priestess(?:es)?|clerics?|acolytes?", "temple"), (r"stoves?|ovens?|cooks?", "kitchen"), (r"anvils?|forges?|(?:black)?smiths?", "smithy"), (r"coffins?|sarcophag\w+|tombs?|mumm(?:y|ies)", "crypt"),
         (r"cages?|prisoners?|jailers?", "prison"), (r"bookcases|bookshelves|librarians?|scribes?", "library"), (r"(?:weapon|sword|armou?r|shield) racks", "armory"), (r"inn ?keepers?|bar ?(?:keepers?|tenders?|maids?)", "tavern"),
         (r"wizards?|mages?|alchemists?|warlocks?|sorcer(?:er|ess)\w*", "laboratory"), (r"merchants?|traders?|shop ?keepers?", "shop"), (r"(?<!flower )beds?", "bedroom"), (r"treasures?|hoard", "treasury"))
CREATURES = ((r"dragons?|ogres?|trolls?|wolves|wolf|bears?|beasts?|monsters?|spiders?", "lair"), (r"goblins?|kobolds?|orcs?|bandits?|smugglers?", "den"))


def hinted(words, natural=False):
    """What a room is for, by what somebody wants in it: "a king on his throne" -> "throne room", "" if that says nothing. natural: a cave, where only those who live there tell it"""
    return next((called for said, called in (*CREATURES, *(() if natural else HINTS)) if re.search(rf"\b(?:{said})\b", words)), "")


def recipe_of(words):
    """The recipe that these words ask for, or None"""
    return next((recipe for said, recipe in ROOMS if re.search(rf"\b(?:{said})\b", str(words).lower().replace("_", " "))), None)


def for_all(goal, without_names=False):
    """The words for all of a new place, as far as its rooms know them. without_names: without the rooms that have a name of their own"""
    return next((kind.whole[without_names] for kind in goal.kinds.values() if kind.whole), goal.said)


def for_what(goal, name):
    """The recipe for the whole place. What it is comes before how it is called, for "a dark crypt called the Silent Vault" is no treasury. Where the words only say "a hall with a kitchen", or name one room after the other, the name tells more than what is in it"""
    said = for_all(goal, without_names=True)
    first, *others = [recipe_of(re.split(r"\b(?:and|with)\b", part)[0]) for part in re.split(r"[,;.:]", said or "")]
    return (first if first is not entrance and not any(others) else None) or recipe_of(name) or recipe_of(said)


HOUSES = r"\b(?:temple|church|chapel|shrine|abbey|monastery|cathedral|castle|palace|manor|keep|inn|tavern|mill|smithy|shop|barn|cemetery|graveyard)e?s?\s*$"


def of_all(goal):
    """The words for all of a new place that tell the style of each room. A temple in the village makes no smithy holy, and a chapel no kitchen: what is said of one place is that one's"""
    if goal.set.interior:
        return for_all(goal, without_names=furniture.style_of(for_all(goal)) == "holy")
    first, *parts = re.split(r"[,;.]|\b(?:and|with|around|beside|near|next to|behind)\b", for_all(goal))
    return ", ".join([first, *(part.strip() for part in parts if not re.match(rf"\s*(?:an?|the|its|one|{whereto.COUNTS})\s", part) and not re.search(HOUSES, part, re.I))])


# Whose camp has cages for others. That of an army, of travellers or of woodcutters got a rack as well
CAPTORS = re.compile(r"\b(?:goblins?|hobgoblins?|orcs?|orcish|ogres?|gnolls?|kobolds?|bugbears?|trolls?|giants?|lizard ?(?:folk|men|man)|bandits?|brigands?|outlaws?|robbers?|raiders?|slavers?|slave|pirates?|smugglers?|cultists?|"
                     r"drow|duergar|hide-?outs?|hide outs?|prison|captives?|monsters?)\b", re.I)


SOLD_THERE = re.compile(r"\b(?:markets?|bazaars?)\b(?!\s+(?:towns?|halls?|villages?))", re.I)


def recipes(goal, name):
    """{number of a room: its recipe or None} for the rooms of a plan that have no furniture of their own: by the words for the room, else by those for the whole place. In the
    camp of goblins they live in the largest cave and keep their things in the next one"""
    grounds, natural = {goal.set.called.get(n, n).lower() for n in goal.set.terrains}, bool(re.search(r"\b(?:caves?|caverns?|mines?|underdark|grotto|beholder)\b", goal.set.title, re.I))
    out = {n: recipe_of(kind.about) or recipe_of(kind.said) for n, kind in goal.kinds.items() if not (kind.ready or kind.bare)}
    whole = for_what(goal, name)
    if not goal.set.interior and not natural and whole not in (den, lair):  # a clearing is no parlour: outside only what works there
        sold = {n for n, kind in goal.kinds.items() if re.search(r"\b(?:markets?|bazaars?|(?:market|food|fish|merchants?'?) stalls?|fairs?)\b", f"{kind.about} {kind.said}".lower())}
        out |= dict.fromkeys(sold & out.keys(), market)  # no bookcases on the grass
        return {n: recipe for n, recipe in out.items() if recipe in (den, lair, market, shop, smithy, storage, stable)}
    if natural or whole in (crypt, temple, prison, den, lair):
        out = {n: None if recipe is entrance else recipe for n, recipe in out.items()}
    else:  # a secret room behind the bookcase was an entrance hall with twelve statues
        out |= {n: study for n, recipe in out.items() if not recipe and re.search(r"\b(?:secret|hidden|concealed) (?:[\w-]+ )?(?:rooms?|chambers?)\b", goal.kinds[n].said, re.I)}
    roomy = lambda n: len(goal.rooms[n]) + 3 * bool(re.search(r"\bhalls?\b", goal.kinds[n].said, re.I)) - 3 * bool(re.search(r"\b(?:chambers?|niches?|side ?rooms?|closets?)\b", goal.kinds[n].said, re.I))
    left = sorted((n for n in out if not out[n]), key=lambda n: (-roomy(n), n))  # of "a temple with a hall and a chamber" the altar stands in the hall
    if natural and left and SOLD_THERE.search(f"{name}, {for_all(goal)}"):  # "a goblin market in a cave" was a cave with mushrooms
        out[left.pop(0)] = market
    if whole in (den, lair):
        plan = [whole, *([storage] if whole is den and len(left) > 2 else [])]
        plan += [cavern if natural else prison] * len(left) if natural or goal.set.interior else [prison] * (len(left) > 3 and bool(CAPTORS.search(f"{name} {goal.said}")))  # outdoors the other clearings stay green, and one has their cages
    elif natural:
        plan = [cavern] * len(left)
    elif whole in (crypt, temple, prison):
        plan = [whole] + [crypt if whole is temple and "livingroom" not in grounds and "rich" not in grounds else whole if whole is not temple else study] * len(left)
    else:
        varied = next(those for ground, those in VARIED.items() if not ground or ground in grounds)
        used = {recipe for recipe in out.values() if recipe}
        rest = [recipe for recipe in varied if recipe not in used and recipe is not whole] or list(varied)
        plan = [*([whole] if whole and whole not in used else []), *(rest * len(left))]
    return out | dict(zip(left, plan))


def shared_out(goal, recipes, name):
    """What was named for each room -> ({number of a room: its asks}, {number of a room: the kinds that it brings none of}). What was said of all the place comes into the room that it is about: "a tavern with
    ten stools" has them at its tables, not in its entrance, and nowhere else is one"""
    asks, place, whole = {n: [*kind.asks] for n, kind in goal.kinds.items()}, next((kind.place for kind in goal.kinds.values() if kind.place), ()), for_what(goal, name)
    about = max((n for n in recipes if whole and recipes[n] is whole), key=lambda n: (len(goal.rooms[n]), -n), default=None)
    have = next((n for n, those in asks.items() if place and all(ask in those for ask in place)), None)
    if place and about is not None and have not in (None, about):
        for ask in place:
            asks[have].remove(ask)
        asks[about] += place
        have = about
    numbers = {role for role, many, _ in place if many and isinstance(many, furniture.Only)}
    return asks, {n: numbers - {role for role, *_ in those} for n, those in asks.items() if have is not None and n != have}


BESIDE_IT = re.compile(r"\s+(?:(?:stands?|lies?|lie|sits?|hangs?|burns?|grows?|are|is)\s+)?(?:in an? (?:\w+ )?(?:circle|ring)\s+)?(?:around|round|beside|next to|near|before|in front of|behind)\s+(?=(?:an?|the|its|his|her|their)\s)")


SO_CALLED = (("plc_emptywagon", r"(?:(?:hand|push|farm|wooden|empty|small|old) ?)?carts?"), ("x0_fencerural", r"(?:(?:wooden|rural|low|farm|garden) )?fences?(?! (?:all |goes |runs )*a?round)"))  # as people call it. The palette says "Wagon" and "Rural Fence"
FENCED = re.compile(r"\b(?:(?:an?|the|some) )?(?:[\w'’-]+ )?(?:palisades?|stockades?|fences?|railings?)\b", re.I)


def in_palette(part, rows):
    """The longest name of the palette that is in these words -> {its role: the words for it}, or {}"""
    names = {name: row["resref"].lower() for row in rows for name in (row["path"][-1].lower(), re.split(r"[,(]", row["path"][-1].lower())[0].strip()) if len(name) > 2}
    hits = [name for name in names if re.search(rf"\b{re.escape(name)}(?:e?s)?\b", part)]
    if hits:
        return {f"{(name := max(hits, key=len))}={names[name]}": f"{re.escape(name)}(?:e?s)?"}
    return next(({f"{furniture.one_of(hit[0].split()[-1])}={code}": said} for code, said in SO_CALLED if any(row["resref"].lower() == code for row in rows) and (hit := re.search(rf"\b(?:{said})\b", part))), {})


def wished(words, rows=()):
    """What shall come into a room that is there already: (its recipe or None, [(role, how many, where)], [the words that nobody understood]). rows: of the palette, whose
    names are understood, too"""
    from rooms import wanted  # which needs furniture, too
    recipe, asks, lost = None, [], []
    text = re.sub(r"\bwithout (?:any )?", "no ", " ".join(re.sub(r"[_-]", " ", str(words).lower()).split()))
    of_animals = furniture.STABLED.search(text) and "market" not in text  # "a stable with four stalls"
    for part in (part.strip() for part in re.split(r"[,;.\n]|\band\b|\bwith\b|\bplus\b", text)):
        if not re.search(r"[a-z]{3}", part):
            continue
        room, more, there = next(((hit, one) for said, one in ROOMS if (hit := re.search(rf"\b(?:{said})\b", part))), None), {}, furniture.spans(part)
        if room and not there and (at := BESIDE_IT.search(part)) and at.start() < room[0].start() and in_palette(part[:at.start()], rows):
            room = None  # "two carts beside the inn" made an inn, with a bar and forty stools
        if room and not any(start < room[0].start() or start == room[0].start() and end >= room[0].end() or start == room[0].end() + 1 for start, end, _ in there):  # not "a chest for the kitchen", "a kitchen table", "a market stall"
            recipe, part = recipe or room[1], part[room[0].end():]
            there = furniture.spans(part)
        elif not there and (like := furniture.ready_made(its := part[at.end():] if (at := BESIDE_IT.search(part)) else part)):  # a logbook is a book
            more = {next(role for role, said in furniture.CALLED.items() if re.fullmatch(said, like) or role == like): re.escape(like if at and like in its else its)}
        elif not there:
            more = in_palette(part, rows)
            lost += [part] * (not more)
        if (at := BESIDE_IT.search(part)) and (there or more) and not furniture.spans(part[:at.start()]) and not any("=" in role for role in more):  # "eight tents around a campfire": the fire is known here, and nobody missed the tents
            its = in_palette(part[:at.start()], rows)
            more = {**its, **more}
            lost += [part[:at.start()]] * (not its)
        made = dict(madeof.left_over(part))  # "an iron chest": the game's are of wood, and make_thing makes one
        each = next((many for role, many, _ in reversed(asks) if role in TABLES), 1) if re.search(r"\beach\b(?! (?:side|end|corner|wall))|\bat each\b", part) else 1  # "two tables with four chairs each"
        asks += [(ask.role, wanted(ask, each if ask.role in furniture.SEATS else 1), ask.where or f"beside {ask.role}" * bool(re.search(r"\b(?:another|second)\b", ask.before))) for ask in furniture.asked(part, more) if not (of_animals and ask.role == "market stall") and ask.role not in made]
        if ONE_TABLE.search(part):
            asks = [(role, many, ONE_TOP if role in ON_TOP and many == 1 and where == "top" else where) for role, many, where in asks]
        lost += made.values()
    for role in dict.fromkeys(role for role, *_ in asks if role not in (*furniture.SEATS, *ON_TOP)):  # "two bakery stalls and a stall with bread" are three
        if len(its := [ask for ask in asks if ask[0] == role and ask[1] and not ask[2]]) > 1:
            asks = [(role, type(its[0][1])(sum(many for _, many, _ in its)), "") if ask is its[0] else ask for ask in asks if ask is its[0] or not any(ask is one for one in its)]
    return recipe, asks, [one for one in lost if not any(one in name.lower() for _, name in furniture.shown(words))]  # "a portrait of the king and his queen"


ONE_TABLE, ONE_TOP = re.compile(r"\b(?:an?|one)\s+(?:[\w'’-]+\s+){1,3}?(?:up)?on\s+(?:the|his|her|its|an?)\s+(?:[\w'’-]+\s+)?(?:table|desk|altar|counter)\b", re.I), "top one"  # "a candle on the table" is one candle


CEREMONY = ("altar", "lectern", "throne")  # people come to see what happens there


def sitting(asks):
    """How many sit at each kind of table, as far as somebody said so: "a long table with six chairs, a round table and three stools" -> {"long table": ("chair", 6), "round table": ("stool", 3)}"""
    tables, out = [role for role, many, _ in asks if many and role in TABLES], {}
    for n, (role, many, where) in enumerate([ask for ask in asks if ask[1] and ask[0] in furniture.SEATS and ask[2] in ("", *(f"beside {table}" for table in tables))]):
        if tables:
            out.setdefault(where.removeprefix("beside ") or tables[min(n, len(tables) - 1)], (role, many))
    return out


HILL = 2.5  # meters: from there on the ground is another level, and no uneven meadow


def usual(room):
    """How high most of the ground of a place lies"""
    return collections.Counter(round(high) for high in room.high.values()).most_common(1)[0][0] if room.high else 0


def raised(room, there):
    """How far above the usual ground each thing of a place stands"""
    low = usual(room)
    return [room.high[cell] - low for thing in there if (cell := room.cell(thing.x, thing.y)) in room.high]


def on_one_level(room, up):
    """Keeps only the ground at the foot of a hill, or with up that on top of it: a fire stood at the edge, with one bed above the cliff and one below"""
    if not room.high or max(room.high.values()) - min(room.high.values()) < HILL:
        return
    low, top = usual(room), max(room.high.values())
    own = {cell: high for cell, high in room.high.items() if (high > top - 1 if up else abs(high - low) < 1)}
    if len(own) >= 100:
        room.high = own


def furnish(ground, tiles, doors, words, name="", mood="", store=None, first=None, seed="", asks=(), recipe=None, there=(), busy=(), none=(), at=None, names=None, him=None, stuff=None, up=False):
    """-> the Layout of a furnished room, or None if there is no recipe for these words. ground: a Walk of the area, tiles: those of the room, doors: [(x, y)] of the area,
    first: a spot that people come from. name, mood: of the area, they tell the style where the words of the room don't. asks: [(role, how many, where)] that shall be in it, 0: not.
    recipe: another one than the words ask for, False: none. there, busy: see Layout. none: the kinds that it brings none of. at: (x, y) where
    what is asked for shall stand, for whoever names a spot means it. names: of what stands there, for a place under the open sky, see openair.Scene. him: the Thing for whoever is "somebody" in asks. stuff: {role: what it shall be made of}, else the words tell it. up: on the hill, see on_one_level. Its .missing are those that found no place, its .kind says what it is"""
    recipe, room = recipe_of(words) if recipe is None else recipe, space.Room(space.Space(ground), tiles, doors, first)
    if not ground.set.interior and at is None:
        on_one_level(room, up or 2 * sum(high > 1 for high in raised(room, there)) > len(raised(room, there)) > 0)
    if not (recipe or asks) or len(room.high) < 100:
        return None
    none = [*none, *dict(madeof.left_over(words))]  # "a throne room with a throne of ice": that one is made, and there is no second one
    if names is not None:
        openair.opened(room, doors)
    there = [thing for thing in there if cells(thing.x, thing.y, thing.piece.wide + 1, thing.piece.deep + 1, thing.turn) & room.high.keys()]  # not the throne of another room
    asks = sorted(asks, key=lambda ask: (ask[0] in furniture.SEATS, names is not None and ask[0] not in CEREMONY))  # first the table, then who sits at it, and out there what all look at before everything else
    watch = names is not None and (any(ask[0] in CEREMONY for ask in asks) or any(openair.LOOKED_AT.search(names.get((round(thing.x, 1), round(thing.y, 1)), "")) for thing in there))
    ahead, style = [], furniture.style_of(words, *([] if (seen := furniture.style_seen([thing.piece.code for thing in there if room.cell(thing.x, thing.y) in room.high])) else [f"{name}, {mood}"]))
    style = style if style != "plain" or seen else worlds.now(name).style(furniture.style_of) or style
    guests = sitting([ask for ask in asks if not (watch and ask[0] in ("bench", "pew") and not ask[2])])  # the benches of a wedding stand before the altar, and not at the table with the food
    own = {*guests, *(seat for seat, _ in guests.values())}  # "a long table with twelve chairs" is one, and it is set as it was said, not as the room would do it
    alike = lambda role: furniture.same(role) | ({"coffin"} if recipe is crypt and role == "tomb" else set())  # "a crypt with two sarcophagi" has two dead: the game calls both so
    if recipe is crypt and ("coffin" in none or any(role == "coffin" and isinstance(many, furniture.Only) for role, many, _ in asks)) and all(role != "tomb" for role, *_ in asks):
        none = [*none, "tomb"]  # and one with three coffins has no fourth
    said = {role: (alike(role) - {other for other, *_ in asks} | {role}, sum(many for other, many, _ in asks if other == role)) for role, many, _ in asks if many and (isinstance(many, furniture.Only) or role in guests)}
    for _ in range(2):
        layout = Layout(room, seen if style == "plain" and seen else style, random.Random(zlib.crc32(f"{words}|{name}|{seed}|{min(tiles)}".encode())), store or furniture.Store(ground.haks), there, busy)
        layout.ways_to(("altar", "throne"))
        layout.in_rows = {role: (many, int(where.split()[1])) for role, many, where in asks if where.startswith("rows ") and many}
        layout.guests, layout.only, layout.at, layout.him, layout.strayed, layout.tight, layout.cut = guests, [*said.values()], at and layout.frame.of(*at), him, [], [], []
        layout.stuff = {role: what for role, what in (madeof.named(words) if stuff is None else stuff).items() if madeof.pieces(role, what)}
        layout.doors, layout.asked = doors, {role for role, many, _ in asks if many}
        layout.sky = None if names is None else openair.Scene(layout, names)
        for role, many, where in ahead:  # what found no place, or not enough of them, comes first in the second try
            if not tableless(layout, role, where):
                asked_for(layout, role, many, where)
        if recipe:  # it brings no more than was said, and leaves those that have a place of their own to the words
            late = lambda role: sum(many for other, many, where in asks if other == role and (where or role in own)) - sum(many for other, many, where in ahead if other == role and (where or role in own))
            layout.only = [*((those, many - late(role)) for role, (those, many) in said.items()), *((alike(role), 0) for role in (*none, *(other for role in layout.in_rows if role != "desk" for other in (("bench", "pew") if role in ("bench", "pew") else (role,)))))]  # rows that were asked for stand where its own ones would
            layout.guards = layout.sky is None  # what a room brings by itself leaves a way, too: one in six had a corner where nobody got to
            recipe(layout)
            layout.guards, layout.refused = False, False
            layout.only = [*said.values()]
        layout.missing, layout.kind = [], recipe.__name__.replace("_", " ") if recipe else "room"
        for role, many, where in asks:
            have = sum(thing.role in (said[role][0] if role in said else (role, *furniture.ALIKE.get(role, ()))) and not madeof.is_other(thing.piece.code, layout.stuff.get(role, "")) for thing in layout.new) + layout.own * (role == "table" and role not in layout.stuff)  # a tavern has tables of its own, and none of stone
            if many and (have < many or where and not ahead) and not tableless(layout, role, where):
                have += asked_for(layout, role, max(many - have, many if where else 0), where)
            if have < many:
                layout.missing.append((role, many - have, where))
        layout.cut = layout.cut_off([thing for thing in layout.new if thing.role in furniture.SEATS]) if asks and layout.sky is None else []
        if not layout.missing or ahead:
            break
        ahead = [ask for ask in layout.missing if ask[0] not in ON_TOP]
        if not ahead:
            break
    layout.finish()
    if gone := {role for role, many, _ in asks if not many}:
        gone |= {other for role in gone for other in furniture.ALIKE.get(role, ()) if role in ("rug", "banner", "chair", "table", "bed", "barrel")}  # "no rugs": no round ones either
        layout.things[layout.old:] = [thing for thing in layout.new if thing.role not in gone]
    return layout


def tableless(a, role, where):
    """Whether these seats belong to a table that found no place. Two stools in the middle of nowhere are not what somebody meant by "a table with two stools" """
    its = [table for table, (seat, _) in a.guests.items() if seat == role and where in ("", f"beside {table}")]
    return bool(its) and not any(thing.role in (table, *furniture.ALIKE.get(table, ())) for table in its for thing in a.new)


TABLES = ("long table", "round table", "table")
INSTEAD = {"throne": ("throne", "armchair", "chair"), "armchair": ("chair", "stool"), "large bed": ("bed", "bunk"), "great statue": ("statue",), "great banner": ("banner",)}  # what gives way to something better, if there is no other place
ON_TOP = ("plate", "cup", "candle", "food", "roast", "bottle", "books", "open book", "scales", "crystal ball", "maps", "scroll", "flowers")
HANGING = ("banner", "great banner", "painting", "trophy", "shield", "torch", "wall map", "dartboard", "window")
TOPS = ("long table", "table", "round table", "side table", "desk", "altar", "bar", "counter", "night table", "sideboard")  # what these can stand on
LYING = ("flower bed", "bones", "skulls", "mushrooms", "treasure", "skeleton", "rock", "web", "bedroll", "log", "hay", "fish")
FREE = ("altar", "lectern", "pedestal", "fountain", "orb", "campfire", "tomb", "coffin", "bar", "counter", "throne", "anvil", "dummy", "drum", "harp", "easel", "sawhorse", "vat", "cauldron", "market stall")  # nothing has to be behind them
HEAP = 10  # so many barrels lie together, and more of them make another heap
CROWD = 4  # more seats than these, and nobody says at what: they stand in rows
USUAL = {"altar": "head", "throne": "head", "great statue": "head", "lectern": "head", "campfire": "middle", "fountain": "middle", "orb": "middle", "long table": "middle", "round table": "middle",
         "table": "middle", "market stall": "middle"}  # where something new belongs in a room, if nobody says it. All others stand at a wall


def near_it(thing, asks):
    """Whether something that is asked for shall stand beside this thing, before it or behind it, and no such thing is asked for as well"""
    others = {where.partition(" ")[2] for _, many, where in asks if many and " " in where} - {role for role, many, _ in asks if many}
    return any(thing.role in (other, *furniture.ALIKE.get(other, ())) or furniture.serves(thing.piece.code, other) for other in others)


def thrones(a, many, where):
    """The king sits at the head of the table or of the hall, the queen beside the king -> how many found a place, or were there"""
    f, done = a.frame, 0
    if where != "beside throne":
        if there := [thing for thing in a.things[:a.old] if thing.role == "throne" and thing.piece.code == a.piece("throne", 0).code][:many]:
            a.had += there
            done = len(there)
        elif a.instead("throne", INSTEAD["throne"], (f.long, 0)) or not any(thing.role == "throne" for thing in a.things) and a.key("throne", f.long - 2.0, 0, a.facing("back")):
            done = 1
    for first in [thing for thing in a.things if thing.role == "throne"][:1]:
        for side in (1, -1, 2, -2, 3, -3)[:max(0, many - done) and 6]:
            far, turn = side * (first.piece.wide + 0.2), math.radians(first.turn)
            if done < many and a.instead("throne", ("armchair", "chair", "stool", "standing light", "plant"), None, (first.x + far * math.cos(turn), first.y + far * math.sin(turn), first.turn)):
                done += 1
    return done


def in_rows(a, role, many):
    """Seats for an audience: rows across the room with a way between them -> how many of them found a place"""
    f, before = a.frame, len(a.things)
    a.rows(role, 2.2, f.long - 2.6, 1.15, aisle=0.7)
    return min(many, len(a.things) - before)


def set_in_rows(a, role, many, rows):
    """"three rows of desks": so many rows across the room, looking at its head, each desk with a chair behind it -> the pieces of that kind"""
    f, piece, out = a.frame, a.piece(role, 0), []
    seats = role in (*furniture.SEATS, "pew")
    least = piece.deep + (0.7 if seats else 1.7 if role == "desk" else 1.2)  # from one row to the next
    last = f.long - (4.6 if any(thing.role in ("desk", "altar", "lectern", "throne") for thing in a.things) else 2.6)
    across = max(1, min(3, math.ceil(many / rows / 2))) if isinstance(many, furniture.Only) else 2
    for apart, aisle in ((least + 0.9, 1.0), (least, 1.0), (least, 0.5)):
        first = max(1.6, last - (rows - 1) * apart)
        if not out and (first > 1.6 or apart == least):
            out = a.rows(role, first, first + (rows - 1) * apart, apart, aisle, "ahead" if seats else "back", across)
    for thing in out if role == "desk" else ():
        a.seat(thing)
    return out


def along(a, role, many, rows, close=False):
    """Pillars or statues in rows from the way in to the head of a room, each with another one across the aisle, and all look into it -> how many of them found a place. They are as far from each other as the
    room allows, up to 5 m, or right beside each other if they are close, as barrels are. What stands there already may part a row, and only then the two sides differ"""
    f, piece, each = a.frame, a.piece(role, 0), math.ceil(many / rows)
    least = piece.wide + (0.3 if close else 1.2)
    broad = min(f.broad, 20.0)  # on a square nobody sees that the other row belongs to it
    shares = (0.3, 0.27, 0.33, 0.24, 0.36, 0.2, 0.4, 0.43)
    lines = [[s * share * broad for s in (-1, 1)] for share in shares if share * broad - piece.deep / 2 > 0.9] if rows == 2 else [[side * share * broad] for share in shares for side in (1, -1)] + [[0.0]] if rows == 1 else [
        [(n - (rows - 1) / 2) * share * broad * 2 / (rows - 1) for n in range(rows)] for share in (0.36, 0.32, 0.4, 0.28)]
    first, step = piece.wide / 2 + 0.6, 0.25
    steps = int((f.long - 2 * first) / step) + 1 if f.long > 2 * first else 0
    under = lambda n, v, more=0.0: cells(*f.at(first + n * step, v), piece.wide + more, piece.deep + more, a.facing("left" if v > 0 else "right"))
    free = {v: {n for n in range(steps) if a.free(under(n, v, 0.0 if close else 0.3), guarded=False)} for line in lines for v in line}

    def spread(those, far):
        """So many of these spots, at least so far from each other"""
        out = []
        for n in sorted(those):
            if len(out) < each and (not out or n - out[-1] >= far):
                out.append(n)
        return out if len(out) == each else []

    def even(both, far):
        """The same, all as far from each other, and around the middle of the room"""
        return next(([n + k * far for k in range(each)] for n in sorted(range(steps - (each - 1) * far), key=lambda n: abs(2 * n + (each - 1) * far - steps + 1)) if all(n + k * far in both for k in range(each))), [])

    def put(line, sides):
        spots = [(n, v) for some in zip(*sides) for n, v in zip(some, line)][:many]
        if a.closes(set().union(*(under(*spot) for spot in spots))):
            return 0
        return sum(bool(a.stand(role, *f.at(first + n * step, v), a.facing("left" if v > 0 else "right"), number=0)) for n, v in spots)
    near = math.ceil(least / step - 1e-6)
    fars = [near] if close or each < 2 else range(max(near, int(min(5.0, (steps - 1) * step / (each - 1)) / step)), near - 1, -1)
    for way in (even, spread):
        for far in fars:
            for line in lines:
                if (some := way(set.intersection(*(free[v] for v in line)), far)) and (done := put(line, [some] * len(line))):
                    return done
    for far in fars:
        for line in lines:
            if all(sides := [spread(free[v], far) for v in line]) and (done := put(line, sides)):
                return done
    return 0


def under_the_sky(a, role, many, where):
    """The same as extra where no walls are, see openair.py -> how many found a place, or None if it goes as in a room"""
    sky, f, before = getattr(a, "sky", None), a.frame, len(a.things)
    if sky and not a.at and where in ("", "middle") and role in ("rug", "round rug", "runner"):  # the line from a door to the far end, along which it lies in a hall, may lead over a dune
        (u, v), clear = f.of(*sky.heart), lambda x, y: all(math.dist((x, y), (thing.x, thing.y)) > max(thing.piece.wide, thing.piece.deep) / 2 + 1.8 for thing in a.things)
        around = [(u + far * math.cos(step), v + far * math.sin(step)) for far in (0, 1.5, 3, 4.5, 6, 7.5, 9, 12, 15) for step in (n * math.pi / 6 for n in range(12 if far else 1))]
        for _ in range(many):
            next((True for at in around if clear(*f.at(*at)) and a.rug(*at, role)), None)
        return len(a.things) - before
    if not sky or a.at or where not in ("", "middle") or role in ON_TOP or role in HANGING or role in ("rug", "round rug", "runner") or any(role == seat for seat, _ in a.guests.values()):
        return None
    if role in (*furniture.SEATS, "pew"):
        if sky.focus:
            return sky.rows(role, many)
        if role != "bench" and any(thing.role in furniture.AT_IT for thing in a.things):
            return None  # they come to the tables
        goal = sky.middle
        return sky.ring(role, many, (goal.x, goal.y) if goal else sky.heart, max(goal.piece.wide, goal.piece.deep) / 2 + 1.6 if goal else 4.0)
    if role in CEREMONY and not sky.focus and (end := sky.far_end(2.0, 1.0)):
        a.stand(role, *end)
    elif role in openair.AROUND and not sky.focus and not sky.middle:
        a.stand(role, *sky.heart, 0.0, 1.0)
    elif role == "flower bed" and sky.focus:
        sky.beside_it(role, min(many, 4))
    elif role in LYING and role not in openair.HEAPED:
        a.loose(role, many, 0.1, near=(*f.of(*sky.heart), 9))
    left = many - (len(a.things) - before)
    seat, guests = a.guests.get(role, ("chair", None))
    size = max(a.piece(role, 0).wide, a.piece(role, 0).deep) + (2.0 if role in TABLES else 0.4) if left > 0 else 0
    for x, y, turn in itertools.islice(sky.spots(4.5 if role in TABLES else 6.0, size=size), 600) if left > 0 else ():
        u, v = f.of(x, y)
        if role in TABLES:
            its = (guests + left - 1) // many if guests is not None else 0 if a.left(seat) < 1 else None
            left -= bool(a.round(u, v, 4 if its is None else its, chair=seat) if role == "round table" else a.table(u, v, role=role, chair=seat, guests=its))
        elif role in openair.HEAPED and left > 1:
            left -= len(a.near(role, u, v, min(left, HEAP), far=2.5))
        else:
            left -= bool(a.stand(role, x, y, turn, 0.6))
        if left <= 0:
            break
    return many - left


ASTRAY = 4.0  # m: farther away nobody sees that a picture belongs to somebody
GIVE_WAY = ("banner", "great banner", "shield", "trophy", "painting", "wall map", "window")  # what a room brings for its walls


def aside(spot, thing):
    """How far something hangs to the side of the line through a thing and its back, in meters. What hangs before it hangs as far from there as it is"""
    way, x, y = math.radians(thing.turn), spot[0] - thing.x, spot[1] - thing.y
    return abs(x * math.cos(way) + y * math.sin(way)) if y * math.cos(way) - x * math.sin(way) > 0 else math.hypot(x, y)


def in_line(piece):
    """So many meters to the side something still hangs behind this piece"""
    return max(1.5, piece.wide / 2)


def at_his(a, role, him):
    """A table right before somebody, across the way they look -> it, or None"""
    number = min(range(4), key=lambda n: max(a.piece(role, n).wide, a.piece(role, n).deep))  # nobody needs a table for fourteen
    piece, way = a.piece(role, number), math.radians(him.turn)
    turn, deep = him.turn + 90 * (piece.deep > piece.wide), min(piece.deep, piece.wide)
    spots = [(him.x + math.sin(way) * (far + deep / 2), him.y - math.cos(way) * (far + deep / 2)) for far in (0.5, 0.7, 0.9, 1.2, 1.6)]
    for spot in spots:
        if thing := a.stand(role, *spot, turn, number=number):
            return thing
    return next((a.put(piece, *spot, turn, role) for spot in spots if a.takes(role) and a.on_its_way(piece, *spot, turn)), None)


def asked_for(a, role, many, where=""):
    """The same as extra, but where it cuts off no part of the room, if there is such a spot. a.tight: the roles for which there was none"""
    a.guards, a.refused = True, False
    done = extra(a, role, many, where)
    a.guards = False
    if done < many and a.refused and (more := extra(a, role, many - done, where)) > 0:
        a.tight.append(role)
        done += more
    return done


def extra(a, role, many, where=""):
    """Furniture that was named. where: as in furniture.Ask -> how many of it found a place"""
    if (done := under_the_sky(a, role, many, where)) is not None:
        return done
    where, _, side = where.partition(" ") if where in ("corner left", "corner right") else (where, "", "")
    f, before, had, kept = a.frame, len(a.things), sum(thing.role == role for thing in a.things), len(a.had)
    spots = {"head": (f.long, 0), "door": (0.3, 0) if role not in FREE and "table" not in role else (3.0, 3.2), "middle": (f.long / 2, 0)}
    walls = SIDES
    if where in ("left", "right"):
        spots[where], walls = f.of(*leftright.spot(a.room, a.doors, where)), (leftright.wall(a.room, a.doors, where),)
    if a.at and where in ("", "middle"):
        spots |= {"": a.at, "middle": a.at}
    relation, _, other = where.partition(" ")
    if relation in ("along", "close"):
        return along(a, role, many, int(other), relation == "close") or extra(a, role, many)
    if relation == "rows":
        if not (done := a.rowed.pop(role, None) or len(set_in_rows(a, role, many, int(other)))):  # what stands there leaves no room for rows
            return extra(a, role, many)
        return done
    beside = getattr(a, "him", None) if other == furniture.SOMEBODY else next((thing for thing in a.things if other and (thing.role in (other, *furniture.ALIKE.get(other, ())) or furniture.serves(thing.piece.code, other))), None)
    if relation == "stage":  # at the far end, where those who come in look, with the actors' things beside it
        piece = a.piece(role, 0)
        for away in (1.7, 0.8, 2.6, 3.6, 4.8):
            if a.stand(role, *f.at(f.long - piece.deep / 2 - away, 0), a.facing("back"), number=0):
                break
        return len(a.things) - before or extra(a, role, many, "head")
    if relation == "circle":  # "three wagons stand in a circle", around nothing: in a hall they stand in its middle
        size = max((piece := a.piece(role, 0)).wide, piece.deep)
        far = max(2.5, size / 2 + 1.5, many * (size + 1.2) / (2 * math.pi))
        if not a.sky:
            far = min(far, f.broad / 2 - size / 2 - 0.3)

        def places(x, y):
            ways = [2 * math.pi * (n + 0.5) / many for n in range(many)]
            return [(*at, openair.to_heart(*at, (x, y))) for at in ((x + far * math.cos(way), y + far * math.sin(way)) for way in ways)]

        good = lambda spot, **how: sum(a.free(openair.cells(x, y, piece.wide, piece.deep, turn), **how) for x, y, turn in places(*spot))
        if a.sky:
            middles = [a.sky.heart, *(one[:2] for one in itertools.islice(a.sky.spots(3.0), 300))]
        else:  # the middle of the room first, then farther and farther from it
            middles = [f.at(u, v) for u, v in sorted(itertools.product([f.long * n / 20 for n in range(2, 19)], [f.broad * n / 20 for n in range(-7, 8)]), key=lambda one: math.dist(one, (f.long / 2, 0)))]
        spots = sorted(middles, key=lambda spot: -good(spot, guarded=False))  # the nearest first of those with room for all
        done = sum(bool(a.stand(role, *place, number=0)) for place in places(*max(spots[:5], key=good)))
        return done or extra(a, role, many)
    if relation == "around":
        if beside and a.sky:
            size, half = max((piece := a.piece(role, 0)).wide, piece.deep), max(beside.piece.wide, beside.piece.deep) / 2
            far = half + 1.6 if size < 2.5 else max(half + size / 2 + 3, many * (size + 1.2) / (2 * math.pi))  # between a fire and the tents around it somebody sits
            return a.sky.ring(role, many, (beside.x, beside.y), far)
        where, relation = f"beside {other}", "beside"
    if beside:
        u, v = f.of(beside.x, beside.y)
        back = f.of(beside.x - math.sin(math.radians(beside.turn)), beside.y + math.cos(math.radians(beside.turn)))
        back = back[0] - u, back[1] - v
        deep, wide = beside.piece.deep / 2 + 0.3, beside.piece.wide / 2 + 0.3
        spots[where] = {"before": (u - back[0] * (deep + 0.6), v - back[1] * (deep + 0.6)), "behind": (u + back[0] * deep, v + back[1] * deep)}.get(relation, (u, v))
    if role == "throne" and where in ("", "head", "beside throne"):
        return thrones(a, many, where)
    if role in ON_TOP:
        tops = [thing for thing in a.things if thing.piece.top and not thing.up and thing.role in ((other,) if beside else TOPS)]
        for n in range(max(many, len(tops)) if where == "top" and tops else many):
            if tops:
                thing = tops[-1] if where == ONE_TOP else tops[n % len(tops)]  # the last one that was made is spoken of
                a.on(thing, role, (n // len(tops) + 1) // 2 * (-1) ** (n // len(tops)) * 0.8 + 0.15)
        return len(a.things) - before
    if role in HANGING and beside and relation in ("behind", "above"):
        back = a.behind(beside)
        a_thing = other != furniture.SOMEBODY
        far_off = lambda thing: aside((thing.x, thing.y), beside) if a_thing else min(math.dist(f.of(thing.x, thing.y), spot) for spot in (back, f.of(beside.x, beside.y)))
        most = in_line(beside.piece) + (many // 2) * max(1.5, a.piece(role, 0).wide + 0.1) if a_thing else ASTRAY  # several hang to both sides
        close = [thing for thing in a.things[:a.old] if thing.role == role and (far_off(thing) <= 2 * ASTRAY if a_thing else math.dist(f.of(thing.x, thing.y), back) <= ASTRAY)]
        if there := [thing for thing in close if not a_thing or far_off(thing) <= most][:many]:  # it hangs there already
            a.had += there
            many -= len(there)
        if many < 1:
            return len(there)
        if relation == "above" and other != furniture.SOMEBODY:
            a.over(role, beside)
        # the banners that a new room brings of itself make way for what was asked for, and hang there again if it left them room
        loose = [thing for thing in a.new if a_thing and thing.role in GIVE_WAY and thing.role not in {role, *a.asked} and aside((thing.x, thing.y), beside) < most + 3 and math.dist(f.of(thing.x, thing.y), back) < most + 3]
        a.things[:] = [thing for thing in a.things if not any(thing is one for one in loose)]
        hung = a.hang(role, SIDES, many - (len(a.things) - before + len(loose)), apart=1.5, near=back)
        a.things += [thing for thing in loose if all(math.dist((thing.x, thing.y), spot) >= far for spot, far in a.beside(thing.piece, thing.role, 0))]
        beyond = [thing for thing in hung if far_off(thing) > most]
        for thing, other_one in zip(list(beyond), sorted((thing for thing in close if all(thing is not one for one in a.had)), key=far_off)):
            if far_off(other_one) <= far_off(thing) + 0.5:  # another one would hang no better than what is there
                a.things[:] = [one for one in a.things if one is not thing]
                a.had.append(other_one)  # and it counts as found
                beyond[next(n for n, one in enumerate(beyond) if one is thing)] = other_one
        a.strayed += [(role, where, far_off(thing)) for thing in beyond]
    elif role in HANGING or role.startswith("thing=") and where == "wall" and a.piece(role, 0).box[2] > 1.2:  # crossed swords of our own hung over a painting
        a.hang(role, ("head",) if where == "head" else ("entry",) if where == "door" else walls, many, apart=1.5, near=spots.get(where))
    elif role in ("rug", "round rug", "runner"):
        for n in range(many):
            u, v = spots.get(where) or (f.long * (n + 0.5) / many, 0)
            for off in (0, 1, -1, 2, -2, 3, -3):
                if a.rug(u + off, v, role):
                    break
    elif role in TABLES and where == f"before {furniture.SOMEBODY}" and beside:
        at_his(a, role, beside)  # or none: one at the other end of the hall isn't theirs
    elif role in TABLES and where not in ("wall", "corner"):
        seat, guests = a.guests.get(role, ("chair", None))
        for n in range(many):
            its = (guests + many - 1 - n) // many if guests is not None else 0 if a.left(seat) < 1 else None
            if not any(a.round(u, v, 4 if its is None else its, chair=seat) if role == "round table" else a.table(u, v, role=role, chair=seat, guests=its) for u, v in a.around(*(spots.get(where) or (f.long / 2, 0)), 0.75)):
                break  # where one finds no place the next one doesn't either
    elif role in furniture.SEATS and where in ("", f"beside {other}") and (place := beside or next((thing for thing in reversed(a.things) if thing.role in furniture.AT_IT), None)) and place.role in furniture.AT_IT:
        left = many - len(a.seats(place, role, many))
        if left > CROWD and not beside:  # so many don't sit around one small table
            left -= in_rows(a, role, left)
        if left > 0:
            a.near(role, *f.of(place.x, place.y), left, beside=None)
    elif role == "pew":
        a.rows(role, 3.0, f.long - 5, 1.7)
    elif role in ("chair", "stool") and not where and many > CROWD and (lost := many - in_rows(a, role, many)) >= 0:
        a.near(role, f.long * 0.5, 0, lost, a.facing("back")) if lost else None
    elif where == "corner":
        corners = leftright.corners(a.room, a.doors, side) if side else ()
        a.corner(role, many, at=corners)
        near = f.of(*corners[0]) if side else [(u, v) for u in (f.long, 0) for v in (f.broad / 2, -f.broad / 2)]  # statues may stand in one corner, and the next one has room
        a.at_wall(role, many=many - (len(a.things) - before), before=0.3, near=near) if len(a.things) - before < many else None
    elif beside or role in FREE or where == "middle" or a.at and not where and role not in LYING and a.room.away.get(a.room.cell(*f.at(*a.at)), 0) > 1.5 and many < 3:  # not at a wall, if somebody has named a spot away from it
        a.near(role, *(spots.get(where) or (f.long * 0.6, 0)), many, a.facing("back") if role != "throne" or where != "door" else None, beside if relation == "beside" else None)
    elif role in LYING:
        a.loose(role, many, 0.1, near=(*spots[where], 4) if where in spots else None)
    elif many > 2 and role in ("barrel", "crate", "sacks", "pots", "keg"):
        left = many
        while left > 0 and (heaped := a.heap([role], min(left, HEAP), near=spots.get(where))):  # thirty barrels are three heaps
            left -= len(heaped)
    else:
        a.at_wall(role, walls, many, before=0.5, near=spots.get(where))
        if len(a.things) - before < many:
            a.near(role, *(spots.get(where) or (f.long / 2, 0)), many - (len(a.things) - before), a.facing("back"))
        if role == "desk":
            for desk in a.things[before:]:
                a.seat(desk)
    while role in INSTEAD and sum(thing.role == role for thing in a.things) - had < many and a.instead(role, INSTEAD[role], spots.get(where) or (f.long, 0)):
        pass
    return sum(thing.role == role for thing in a.things) - had + len(a.had) - kept


# how one sees what a room is: the first of these that is in it, so often
SIGNS = (("bar", 1, "tavern"), ("stove", 1, "kitchen"), ("forge", 1, "smithy"), ("anvil", 1, "smithy"), ("altar", 1, "chapel"), ("long table", 2, "dining hall"), ("throne", 1, "throne room"), ("tomb", 1, "crypt"), ("coffin", 1, "crypt"),
         ("bunk", 1, "barracks"), ("bed", 3, "guest room"), ("large bed", 1, "bedroom"), ("bed", 1, "bedroom"), ("alchemy", 1, "laboratory"), ("counter", 1, "shop"), ("torture", 1, "prison"), ("bookcase", 3, "library"),
         ("treasure", 3, "treasury"), ("weapon rack", 2, "armory"), ("campfire", 1, "camp"), ("long table", 1, "dining hall"), ("desk", 1, "study"), ("couch", 1, "living room"), ("fireplace", 1, "living room"),
         ("hay", 2, "stable"), ("crate", 2, "storage room"), ("barrel", 2, "storage room"))


ITS_ROOMS = {"cage": ("prison", "barracks"), "torture": ("prison",), "bookcase": ("library", "study"), "pew": ("chapel",), "lectern": ("chapel", "classroom"), "cauldron": ("laboratory", "kitchen"), "vat": ("brewery",),
             "dummy": ("armory", "barracks"), "target": ("armory", "barracks"), "weapon rack": ("armory", "barracks"), "bed": ("bedroom", "guest room"), "loom": ("workshop",), "sawhorse": ("workshop",),
             "urn": ("crypt",)}  # where such a thing belongs, the best first, and it is no sign: a bookcase alone makes no library


def rooms_for(asks):
    """The recipes of the rooms that the first thing with a room of its own belongs to, the best first -> (the thing, [recipe])"""
    for role, many, where in asks:
        kinds = ITS_ROOMS.get(role) or [kind for sign, least, kind in SIGNS if sign == role]
        if many and kinds:
            return role, list(dict.fromkeys(filter(None, map(recipe_of, kinds))))
    return "", []


CLEAR = ("tavern", "kitchen", "smithy", "chapel", "throne room", "crypt", "barracks", "guest room", "bedroom", "laboratory")  # who sees one of their things looks no further
PAIRS = (({"desk": 1, "bench": 4}, "classroom"), ({"runner": 1, "statue": 3}, "entrance hall"), ({"statue": 2, "bench": 4, "wardrobe": 1}, "bathhouse"))  # what no single thing tells


def kind_of(roles):
    """What a room is in which these things stand, or "" """
    many = collections.Counter(roles)
    kind = next((kind for role, least, kind in SIGNS if many[role] >= least), "")
    return kind if kind in CLEAR else next((pair for those, pair in PAIRS if all(many[role] >= least for role, least in those.items())), kind)


