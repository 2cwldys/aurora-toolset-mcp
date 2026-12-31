"""A hedge, a fence or a wall all around a place: where each piece of it stands, and where the gap is through which one comes in. Only numbers in meters: jobs.py knows the area. Engine."""
import math
import re
from typing import NamedTuple

GAP = 2.0  # so wide is the way in
ROAD_GAP = 4.0  # and so wide where a road goes through: a cart has to pass
MOST = 160  # pieces
ROAD = re.compile(r"\b(?:roads?|streets?|paths?|trails?|lanes?)\b(?! ?side)", re.I)  # what crosses the sides of a tile
SETTLED = re.compile(r"(?:the |this |my |our )?(?:(?:whole|entire|little|small|old|fishing|mining|farming) )*(?:(?P<camp>(?:en)?camp(?:ment)?|camp ?site)|villages?|hamlets?|towns?|settlements?|farms?|farmsteads?|homesteads?|outposts?|(?:(?:farm|barn|court) ?)?yards?)", re.I)  # places that are no room and no thing


SIDE = r"(?:in|on|at|to|towards?|facing)\s+(?:the\s+|its\s+)?(?P<side>north|south|east|west)(?:ern)?(?:\s+(?:side|end|wall))?\b"
WAY_IN = rf"(?:an?|one|the)\s+(?P<how>(?:(?!(?:and|or|of|with|in|on|at|by|for|the)\b)[\w'’-]+\s+){{0,2}}?)(?P<what>gap|gate|gateway|opening|entrance|way\s+in)\b(?:\s+{SIDE})?"
UNNAMED = re.sub(r"\?P<\w+>", "?:", WAY_IN)
IN_THE_GAP = re.compile(r"\s+(?:in|at)\s+the\s+gap\s+(?:of|in)\s+the\s+(?P<what>hedge|fence|railing|palisade|wall)s?\b", re.I)
NEXT = 4.6  # meters from the middle of one piece of a ring to that of the next one, at most: over the gap it is more


class Ring(NamedTuple):
    pieces: list  # [(x, y, a spot to which its front looks)]
    gap: tuple  # its middle
    side: str  # on which it is
    left_out: int  # so many pieces have no room
    shut: int = 0  # and so many need none, for rocks, trees or water close it there


def sides(box):
    """[(its name, where it begins, where it ends, the way out)] of a box (left, low, right, high)"""
    left, low, right, high = box
    return [("south", (left, low), (right, low), (0, -1)), ("east", (right, low), (right, high), (1, 0)), ("north", (left, high), (right, high), (0, 1)), ("west", (left, low), (left, high), (-1, 0))]


def side_said(words):
    """"a palisade with a gap in the north" -> "north", or None"""
    hit = re.search(WAY_IN, words, re.I)
    return hit["side"].lower() if hit and hit["side"] else None


def rows(spots):
    """The spots of pieces, parted into those that stand in one row or ring"""
    left, out = [*spots], []
    while left:
        row = [left.pop()]
        for one in row:
            near = [spot for spot in left if math.dist(one, spot) < NEXT]
            left = [spot for spot in left if spot not in near]
            row += near
        out.append(row)
    return out


def ways_in(spots, wide):
    """[(x, y, its side, how wide)] of the gaps that ring() leaves for people or for a road, those as wide as that first. A wider hole is one that trees, rocks or water close. spots: the middles of its pieces, each so wide"""
    if len(spots) < 4:
        return []
    box, lines = (min(x for x, _ in spots), min(y for _, y in spots), max(x for x, _ in spots), max(y for _, y in spots)), []
    if min(box[2] - box[0], box[3] - box[1]) < 2:
        return []
    for side, a, b, _ in sides(box):
        flat = side in ("south", "north")
        start, end, line = (a[0], b[0], a[1]) if flat else (a[1], b[1], a[0])
        lines.append((side, flat, start, end, line, sorted(x if flat else y for x, y in spots if abs((y if flat else x) - line) < 0.3 and start + 0.3 < (x if flat else y) < end - 0.3)))
    out = []
    for side, flat, start, end, line, those in lines:
        edges = [start, *(edge for one in those for edge in (one - wide / 2, one + wide / 2)), end]
        out += [(*(((low + high) / 2, line) if flat else (line, (low + high) / 2)), side, high - low) for low, high in zip(edges[::2], edges[1::2]) if GAP - 0.4 < high - low < ROAD_GAP + 1.5]
    return sorted(out, key=lambda one: min(abs(one[3] - GAP), abs(one[3] - ROAD_GAP)))


def gaps_of(spots, wide):
    """The ways_in of all rings that these pieces make. A row that goes all around is a ring of its own. Where trees or roads part one, its pieces stand in several rows, and all of these are one ring"""
    def is_whole(row):
        box = min(x for x, _ in row), min(y for _, y in row), max(x for x, _ in row), max(y for _, y in row)
        return len(row) * wide * 1.15 + 2 * GAP > 2 * (box[2] - box[0] + box[3] - box[1]) > 8 and len(ways_in(row, wide)) == 1
    some = rows(spots)
    rings = [row for row in some if is_whole(row)]
    rings.append([spot for row in some if row not in rings for spot in row])
    return sorted((way for row in rings for way in ways_in(row, wide)), key=lambda one: min(abs(one[3] - GAP), abs(one[3] - ROAD_GAP)))


def run(start, end, wide):
    """The middles of pieces that close a line. The last one overlaps the others a little, rather than to leave a hole"""
    if end - start < 0.05:
        return []
    many = max(1, math.ceil((end - start) / wide - 0.05))
    first, last = start + wide / 2, end - wide / 2
    return [(first + last) / 2] if many == 1 else [first + (last - first) * n / (many - 1) for n in range(many)]


def wide_enough(box, wide, deep):
    """The box, or a larger one around the same middle, for a side needs room for one piece and the gap"""
    least, out = wide + GAP + deep, []
    for low, high in (box[::2], box[1::2]):
        more = max(0.0, least - (high - low)) / 2
        out.append((low - more, high + more))
    return out[0][0], out[1][0], out[0][1], out[1][1]


def opening(box, way, middle):
    """(the side, where on it) at which a way from outside comes in first; without one, toward the middle of the area"""
    left, low, right, high = box
    inside = lambda spot: left < spot[0] < right and low < spot[1] < high
    last = next(((a, b) for a, b in zip(reversed(way[:-1]), reversed(way[1:])) if inside(b) and not inside(a)), None)
    spot = last[0] if last else middle
    heart = (left + right) / 2, (low + high) / 2
    if last:
        name = min(sides(box), key=lambda one: abs((spot[0] - one[1][0]) * one[3][0] + (spot[1] - one[1][1]) * one[3][1]) + 9 * max(0, one[1][0] - spot[0], spot[0] - one[2][0], one[1][1] - spot[1], spot[1] - one[2][1]))[0]
    else:
        name = max(sides(box), key=lambda one: (spot[0] - heart[0]) * one[3][0] + (spot[1] - heart[1]) * one[3][1])[0]
        spot = heart
    return name, spot[0] if name in ("south", "north") else spot[1]


def apart(a, b):
    """The meters between two boxes (left, low, right, high)"""
    return math.hypot(max(0.0, a[0] - b[2], b[0] - a[2]), max(0.0, a[1] - b[3], b[1] - a[3]))


def together(boxes, first, far):
    """Those of the boxes that belong to the first ones: each is less than so far from the next of them"""
    out, left = [*first], [one for one in boxes if one not in first]
    while near := [one for one in left if any(apart(one, other) < far for other in out)]:
        out += near
        left = [one for one in left if one not in near]
    return out


def all_of(boxes):
    """The box around all of them"""
    return min(one[0] for one in boxes), min(one[1] for one in boxes), max(one[2] for one in boxes), max(one[3] for one in boxes)


def through(line, roads):
    """[where on this side a road goes through it]. line: (from, to, flat, where the side lies); roads: [(x, y, does it go north and south, does it go east and west)] of each tile with one, by its middle"""
    start, end, flat, lies = line
    return sorted({x if flat else y for x, y, north, east in roads if (north if flat else east) and abs((y if flat else x) - lies) <= 5.0 and start < (x if flat else y) < end})


def ring(box, wide, deep, way, middle, free, roads=(), nature=None, wanted=None):
    """wanted: the side on which somebody wants the gap. nature(x, y): whether rocks, trees or water are there, which close it as well. box: the line on which the pieces stand. way: the spots by which one comes to what is inside. free(x, y): whether something can stand there. roads: see through(). Each of them gets a gap -> Ring"""
    name, at = opening(box, way, middle)
    if wanted and wanted != name:
        flat = wanted in ("south", "north")
        (_, a, b, out), name = next(one for one in sides(box) if one[0] == wanted), wanted
        start, end = (a[0], b[0]) if flat else (a[1], b[1])
        goes = lambda at: all(free(at + step * out[0], a[1] + step * out[1]) if flat else free(a[0] + step * out[0], at + step * out[1]) for step in (-1.5, 0, 1.5))
        at = min((start + n / 2 for n in range(int(2 * (wide + 1)), int(2 * (end - start - wide - 1)) + 1)), key=lambda at: (not goes(at), abs(at - (start + end) / 2)), default=(start + end) / 2)  # as near to its middle as people can go through
    pieces, left_out, shut, gap, more = [], 0, 0, None, []
    for side, a, b, out in sides(box):
        flat = side in ("south", "north")
        start, end = (a[0], b[0]) if flat else (a[1], b[1])
        spot = (lambda at, line=a[1]: (at, line)) if flat else (lambda at, line=a[0]: (line, at))
        lines, cut = [(start, end)], through((start, end, flat, a[1] if flat else a[0]), roads)
        more += [(side, spot(one)) for one in cut]
        if cut:
            edges = [start, *(edge for one in cut for edge in (max(start, one - ROAD_GAP / 2), min(end, one + ROAD_GAP / 2))), end]
            lines = [(low, high) for low, high in zip(edges[::2], edges[1::2]) if high - low > 0.3 * wide]
            if side == name:
                gap = spot(min(cut, key=lambda one: abs(one - at)))
        elif side == name:
            hole = GAP / 2
            if end - start - GAP >= 2 * wide:
                at = min(max(at, start + wide + hole), end - wide - hole)
                lines = [(start, at - hole), (at + hole, end)]
            else:  # one piece, and the gap beside it
                hole = (GAP + deep / 2) / 2
                at = start + hole if at < (start + end) / 2 else end - hole
                lines = [(at + hole, end)] if at < (start + end) / 2 else [(start, at - hole)]
            gap = spot(at)
        for low, high in lines:
            for middle_ in run(low, high, wide):
                reach = [middle_ + wide * part for part in (-0.45, -0.25, 0, 0.25, 0.45)]
                if all(free(*spot(one)) for one in reach):
                    x, y = spot(middle_)
                    pieces.append((round(x, 2), round(y, 2), (round(x + 5 * out[0], 2), round(y + 5 * out[1], 2))))
                elif nature and all(nature(*spot(one)) for one in reach):
                    shut += 1
                elif nature and (near := next((middle_ + step * wide * part for part in (0, 0.15, 0.3, 0.45) for step in (1, -1) if free(*spot(middle_ + step * wide * part))
                                               and all(free(*spot(one + step * wide * part)) or nature(*spot(one + step * wide * part)) for one in reach)), None)) is not None:  # it ends in the trees
                    x, y = spot(near)
                    pieces.append((round(x, 2), round(y, 2), (round(x + 5 * out[0], 2), round(y + 5 * out[1], 2))))
                else:
                    left_out += 1
    if nature and not free(*gap):  # nobody comes in through a rock
        name, gap = next(((side, spot) for side, spot in more if free(*spot)), (name, gap))
    return Ring(pieces, (round(gap[0], 1), round(gap[1], 1)), name, left_out, shut)


def cut_off(paths, pieces, wide, deep):
    """The cells of paths (ways.Ways) to which nobody comes any more once these pieces stand there"""
    shut = set()
    for x, y, (_, to_y) in pieces:
        flat = to_y != y
        far, thick = wide / 2 + 0.2, deep / 2 + 0.3
        (a, b), (c, d) = paths.cell(x - (far if flat else thick), y - (thick if flat else far)), paths.cell(x + (far if flat else thick), y + (thick if flat else far))
        shut |= {(col, row) for col in range(a, c + 1) for row in range(b, d + 1)}
    begin = [cell for cell, meters in paths.far.items() if meters < 3 and cell not in shut]
    seen, todo = set(begin), begin
    while todo:
        todo = [one for col, row in todo for one in ((col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)) if one in paths.far and one not in shut and one not in seen and not seen.add(one)]
    return paths.far.keys() - seen - shut


def best(boxes, wide, deep, way, middle, free, roads=(), nature=None, wanted=None):
    """The ring on the first of these lines on which every piece has room, or on the one with the fewest holes, or None: with a third of it missing it closes nothing"""
    found = None
    for box in boxes:
        one = ring(wide_enough(box, wide, deep), wide, deep, way, middle, free, roads, nature, wanted)
        holes = one.left_out + 3 * (not free(*one.gap))  # what stands in the way in is worse than a hole
        if len(one.pieces) <= MOST and (found is None or holes < found[0]):
            found = holes, one
        if not holes:
            break
    return found[1] if found and found[1].pieces and 2 * found[1].left_out <= len(found[1].pieces) + found[1].shut else None
