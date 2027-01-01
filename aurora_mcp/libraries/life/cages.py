"""A cage with somebody in it. The one that stands there closed is one block, and the game puts nobody inside of a block. The game's own campaigns build it of four sides of bars and a lid around
whoever is caught, all of them pieces that every player has. So the closed one makes way for these as soon as somebody shall be inside."""
import itertools
import math
import re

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


BATH = re.compile(r"\b(?:pools?|(?:bath|wash|hot)[ -]?tubs?|tubs?|baths?)$", re.I)  # made here, with a floor of stone under the water. Who sits on the ground in there has the water up to the chest
FOLD = re.compile(rf"(?:\b|(?<=pig)|(?<=sheep))(?:pens?|st(?:y|ies)|folds?|paddocks?|corrals?|enclosures?)$|{BATH.pattern}", re.I)  # rails around a piece of ground: who is "in" it stands on that ground
HOLDS = re.compile(rf"{FOLD.pattern}|\bcages?$", re.I)  # a goat in one of these is there, whether it stands or not
OFF_THE_RAILS = 0.55


def its_water(act, names):
    """The same deed, if the water in which they bathe is that of a pool or tub among these names"""
    bath = act and act.what == "water" and act.how in INTO and act.do in ("rest", "sit") and next((str(name).lower() for name in names if BATH.search(str(name))), "")
    return act._replace(what=bath) if bath else act


def in_bath(thing, people):
    """-> (x, y, turn) in the water of a pool or a tub, or None if none has room: around the edge, and each looks at the middle. In a tub there is room for one"""
    far = min(thing.piece.wide, thing.piece.deep) / 2 - 0.75
    those = [one for one in people if math.dist((thing.x, thing.y), one[:2]) < far + 1]
    spots = [tuple(v + w for v, w in zip((thing.x, thing.y), turned(far * math.sin(math.radians(k)), -far * math.cos(math.radians(k)), thing.turn))) for k in ((0, 180, 90, 270, 45, 225, 135, 315) if far >= 0.3 else ())] or [(thing.x, thing.y)]
    x, y = max(spots, key=lambda spot: min([9, *(round(math.dist(spot, one[:2]), 2) for one in those)]))
    if any(math.dist((x, y), one[:2]) < APART for one in those):
        return None
    return round(x, 2), round(y, 2), round(math.degrees(math.atan2(y - thing.y, x - thing.x)) + 90) % 360 if far >= 0.3 else thing.turn % 360


def in_fold(thing, people, floor, n, beast):
    """-> (x, y, turn) within the rails of a pen, or None if none has room. Each keeps away from the others and as near as that allows to the middle. Four sheep "in the pen" stood around it"""
    a_far, b_far = (side / 2 - (0.9 if beast and side > 3 else OFF_THE_RAILS) for side in (thing.piece.wide, thing.piece.deep))  # a sheep is long, and its head was outside
    if min(a_far, b_far) < 0.2:
        return None
    spots = []
    for a in range(-int(a_far / 0.2), int(a_far / 0.2) + 1):
        for b in range(-int(b_far / 0.2), int(b_far / 0.2) + 1):
            x, y = (v + w for v, w in zip((thing.x, thing.y), turned(a * 0.2, b * 0.2, thing.turn)))
            if (math.floor(x / STEP), math.floor(y / STEP)) in floor:
                spots.append((min([1.5, *(math.dist((x, y), one[:2]) for one in people)]), -math.hypot(a, b), round(x, 2), round(y, 2)))
    if not spots or (best := max(spots))[0] < APART:
        return None
    return best[2], best[3], (thing.turn + 180 + (137 * n if beast else 0)) % 360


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
