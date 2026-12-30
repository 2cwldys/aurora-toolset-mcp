"""A hedge, a fence or a wall all around a place: where each piece of it stands, and where the gap is through which one comes in. Only numbers in meters: jobs.py knows the area. Engine."""
import math
from typing import NamedTuple

GAP = 2.0  # so wide is the way in
MOST = 160  # pieces


class Ring(NamedTuple):
    pieces: list  # [(x, y, a spot to which its front looks)]
    gap: tuple  # its middle
    side: str  # on which it is
    left_out: int  # so many pieces have no room


def sides(box):
    """[(its name, where it begins, where it ends, the way out)] of a box (left, low, right, high)"""
    left, low, right, high = box
    return [("south", (left, low), (right, low), (0, -1)), ("east", (right, low), (right, high), (1, 0)), ("north", (left, high), (right, high), (0, 1)), ("west", (left, low), (left, high), (-1, 0))]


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


def ring(box, wide, deep, way, middle, free):
    """box: the line on which the pieces stand. way: the spots by which one comes to what is inside. free(x, y): whether something can stand there -> Ring"""
    name, at = opening(box, way, middle)
    pieces, left_out, gap = [], 0, None
    for side, a, b, out in sides(box):
        flat = side in ("south", "north")
        start, end = (a[0], b[0]) if flat else (a[1], b[1])
        spot = (lambda at, line=a[1]: (at, line)) if flat else (lambda at, line=a[0]: (line, at))
        lines = [(start, end)]
        if side == name:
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
                else:
                    left_out += 1
    return Ring(pieces, (round(gap[0], 1), round(gap[1], 1)), name, left_out)


def best(boxes, wide, deep, way, middle, free):
    """The ring on the first of these lines on which every piece has room, or on the one with the fewest holes, or None: with a third of it missing it closes nothing"""
    found = None
    for box in boxes:
        one = ring(wide_enough(box, wide, deep), wide, deep, way, middle, free)
        holes = one.left_out + 3 * (not free(*one.gap))  # what stands in the way in is worse than a hole
        if len(one.pieces) <= MOST and (found is None or holes < found[0]):
            found = holes, one
        if not holes:
            break
    return found[1] if found and 2 * found[1].left_out <= len(found[1].pieces) else None
