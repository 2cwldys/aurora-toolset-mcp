"""A cage with somebody in it. The one that stands there closed is one block, and the game puts nobody inside of a block. The game's own campaigns build it of four sides of bars and a lid around
whoever is caught, all of them pieces that every player has. So the closed one makes way for these as soon as somebody shall be inside."""
import itertools
import math

from nwn import gff

import furniture
import whole
from arrange import cells
from module_check import load_gff
from space import STEP
from terrain import found_file

SIDE, LID = "x0_cagewall", "x0_cagetop"
WIDE = 2.0  # meters from one side to the other
SIDES = ((0.04, 0.91, 180), (-0.03, -0.93, 0), (-0.92, 0.02, 270), (0.92, -0.03, 90))  # where each stands from the middle, and how it is turned
WITHIN = ((0, 0), (-0.45, 0), (0.45, 0), (0, 0.45), (0, -0.45), (-0.45, 0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, -0.45))  # spots inside, the best first
INTO = ("in", "inside", "into", "within")
APART = 0.62  # meters between two who share one


def turned(a, b, turn):
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return a * cos - b * sin, a * sin + b * cos


def is_open(thing):
    return thing.piece.code == LID


def as_open(thing, x, y, store):
    return thing._replace(piece=store(LID), x=x, y=y, entry=None)


def spots_for(thing, others, floor):
    """The middles that an open one can have where this closed one stands, the nearest first: it is wider, so it comes away from the wall. others: the cells that are taken, floor: those one can stand on"""
    for ahead, aside in sorted(itertools.product((0, 0.3, 0.6, 0.9, 1.2, 1.6, 2, 2.5, 3), (0, 0.3, -0.3, 0.6, -0.6, 1, -1, 1.5, -1.5, 2, -2)), key=lambda one: abs(one[0] - 0.3) + abs(one[1])):
        a, b = turned(aside, -ahead, thing.turn)
        under = cells(thing.x + a, thing.y + b, WIDE - 0.2, WIDE - 0.2, thing.turn)
        if under <= floor and not under & others:
            yield round(thing.x + a, 2), round(thing.y + b, 2)


def place_in(goals, things, people, floor, doorways):
    """-> (x, y, turn, cage) inside of one of these cages, or None if none has room. cage: (x, y of the closed one as its file has it, the middle of the open one and its turn), () if it is open already"""
    for goal in goals:
        thing = goal.thing
        if thing is None or thing.role != "cage":
            continue
        if is_open(thing):
            middles, cage = [(thing.x, thing.y)], lambda x, y: ()
        else:
            taken = set().union(*(cells(one.x, one.y, one.piece.wide, one.piece.deep, one.turn) for one in things if one is not thing and one.up < 2))
            taken |= {(math.floor(x / STEP), math.floor(y / STEP)) for x, y, *_ in people if math.dist((x, y), (thing.x, thing.y)) > 0.7}
            told = thing.told()
            middles, cage = [*spots_for(thing, taken | doorways, floor), *spots_for(thing, taken, floor)], lambda x, y, told=told, turn=thing.turn: (told["x"], told["y"], x, y, turn)
        for x, y in middles:
            for a, b in WITHIN:
                p, q = (v + w for v, w in zip((x, y), turned(a, b, thing.turn)))
                if all(math.dist((p, q), one[:2]) >= APART for one in people):
                    return round(p, 2), round(q, 2), (thing.turn + 180) % 360, cage(x, y)
            break
    return None


def piece(code, x, y, z, turn, haks, name):
    entry = gff.Struct(9, **load_gff(found_file(f"{code}.utp", haks)[0])[0])
    entry["TemplateResRef"], entry["LocName"] = gff.ResRef(code), whole.words(name)
    entry["X"], entry["Y"], entry["Z"], entry["Bearing"] = (gff.Float(value) for value in (x, y, z, math.radians(turn % 360)))
    return entry


def opened(placeables, cage, haks):
    """The things of an area with four sides and a lid where that closed cage stands"""
    old_x, old_y, x, y, turn = cage
    near = lambda one: math.dist((float(one["X"]), float(one["Y"])), (old_x, old_y))
    closed = min((one for one in placeables if str(one.get("TemplateResRef", "")).lower() not in (SIDE, LID)), key=near, default=None)
    if closed is None or near(closed) > 0.1:  # somebody else in this call has opened it
        return placeables
    z = float(closed["Z"])
    lid = piece(LID, x, y, z, turn, haks, "Cage")
    lid["VarTable"] = gff.List([gff.Struct(0, Name=gff.CExoString(furniture.GOES_FOR), Type=gff.Dword(3), Value=gff.CExoString("cage"))])
    bars = [piece(SIDE, x + a, y + b, z, turn + more, haks, "Iron Bars") for dx, dy, more in SIDES for a, b in (turned(dx, dy, turn),)]
    return gff.List([*(one for one in placeables if one is not closed), lid, *bars])
