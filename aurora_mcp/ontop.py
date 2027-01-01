"""Small things stand on something: the king's goblet on the table before him, a candle "on the altar" on the altar, and a second one beside the first. Engine: it only knows the shapes of
what stands in an area, as placed.py reads them."""
import math

import space
from arrange import Thing

SMALL, LOW = 0.45, 0.95  # m: "next to the king" means the floor for whatever is wider or higher
REACH, SEAT = 1.6, 1.3  # m from somebody to a table that is theirs, and to a seat: who is about to sit down stands behind the chair
SEATS = ("chair", "stool", "armchair", "bench", "throne", "pew", "couch", "footstool")
EDGE, GAP, STEP = 0.1, 0.06, 0.08
NO_TABLE = (*SEATS, "bed", "large bed", "bunk", "fireplace", "stove", "forge", "brazier", "campfire", "cauldron", "fountain", "bookcase", "stage")  # high enough, but nobody puts a goblet there


def middle(box):
    """Of a Piece's box around its spot"""
    return (box[0] + box[3]) / 2, (box[1] + box[4]) / 2


def is_small(piece):
    return max(piece.wide, piece.deep) <= SMALL and piece.high - piece.box[2] <= LOW


def corner(thing, a, b):
    """Where a spot of a Thing's top is in the area"""
    (left, near), cos, sin = middle(thing.piece.box), math.cos(math.radians(thing.turn)), math.sin(math.radians(thing.turn))
    return thing.x + (a - left) * cos - (b - near) * sin, thing.y + (a - left) * sin + (b - near) * cos


def away(thing, spot):
    """How far somebody is from the top of a Thing"""
    (left, near), cos, sin = middle(thing.piece.box), math.cos(math.radians(thing.turn)), math.sin(math.radians(thing.turn))
    dx, dy, (x1, y1, x2, y2) = spot[0] - thing.x, spot[1] - thing.y, thing.piece.top[1]
    a, b = dx * cos + dy * sin + left, dy * cos - dx * sin + near
    return math.dist((a, b), (min(max(a, x1), x2), min(max(b, y1), y2)))


HIGH = 4.2  # m: up to here somebody may have put something with a ladder


FRONT = ("bookcase", "sideboard", "fireplace")  # people see these from one side


def top_of(thing):
    """(height, box) of what things are put on: the top of a table, and that of a case, a chest of drawers or a shelf where nothing lower is free above. None without any"""
    if thing.role not in ("bookcase", "sideboard"):
        return thing.piece.top
    return max(((high, box) for high, box in thing.piece.tops if high <= HIGH and min(box[2] - box[0], box[3] - box[1]) > 0.25), default=None, key=lambda one: one[0])


def free_spot(thing, piece, things, near=None):
    """The free spot on a Thing for something with the shape of this Piece: the closest to near, or to the middle -> (x, y), or None. things: all that stands there"""
    if not top_of(thing):
        return None
    high, (x1, y1, x2, y2) = top_of(thing)
    half = max(piece.wide, piece.deep) / 2
    if min(x2 - x1, y2 - y1) < 1.4 * half:
        return None
    on_it = [one for one in things if one != thing and abs(one.low - thing.up - high) < 0.2]

    def steps(low, up):
        room = up - low - 2 * (half + EDGE)
        many = max(1, int(room / STEP))
        return [low + half + EDGE + n * room / many for n in range(many + 1)] if room > 0 else [(low + up) / 2]
    spots = [corner(thing, a, b) for a in steps(x1, x2) for b in steps(y1, y2)]
    free = [spot for spot in spots if all(math.dist(spot, (one.x, one.y)) >= half + GAP + 0.45 * max(one.piece.wide, one.piece.deep) for one in on_it)]
    return min(free, key=lambda spot: math.dist(spot, near or corner(thing, (x1 + x2) / 2, (y1 + y2) / 2)), default=None)


def table_of(things, spot, piece):
    """The table that somebody at this spot has before them, or before the seat beside them, with room for such a Piece -> (it, the spot they sit at), or None"""
    seat = min((one for one in things if one.role in SEATS and math.dist((one.x, one.y), spot) <= SEAT), key=lambda one: math.dist((one.x, one.y), spot), default=None)
    for at in ([(seat.x, seat.y)] if seat else []) + [spot]:
        those = [one for one in things if one.piece.top and space.TOP[0] <= one.up + one.piece.top[0] <= space.TOP[1] and one.role not in NO_TABLE and away(one, at) <= REACH]
        if found := next((one for one in sorted(those, key=lambda one: away(one, at)) if free_spot(one, piece, things, at)), None):
            return found, at
    return None


ABOVE = 0.45  # meters between a desk and the lowest of the books that float over it


def put(thing, piece, things, near=None, many=1, floats=False):
    """So many of a Piece on top of a Thing, each where it is free -> [Thing], fewer if there is no more room. On a shelf or a chimney they look the same way as it does, on a table to the south. floats: it hangs in the air over the middle, whatever lies below"""
    turn = thing.turn if thing.role in FRONT else (360 - piece.turn) % 360
    out = []
    if floats:
        return [Thing(piece, "", thing.x, thing.y, thing.floor, thing.up + top_of(thing)[0] - piece.box[2] + ABOVE, turn)]
    for _ in range(many):
        if not (spot := free_spot(thing, piece, [*things, *out], near)):
            break
        out.append(Thing(piece, "", *spot, thing.floor, thing.up + top_of(thing)[0] - piece.box[2], turn))
    return out
