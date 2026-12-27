"""Triggers: an outline on the ground. Whoever walks into it sets a script off or comes to another area. In the toolset it is drawn corner by corner. Here it is written into the file of its area, and that
comes into the open module as a whole, so it needs no window. Which one, where and how it is linked: Plan.outlined and Plan.link in plans.py. Engine."""
import math
import re

from nwn import gff

USUAL = 4.0       # meters wide and deep, if nobody says how large
MARGIN = 0.05     # meters that a corner stays inside of the area
ABOVE = 0.025     # meters above the ground, as the toolset draws them
PLAIN, WAY = "newgeneric", "newtransition"  # the two of the palette that are no traps
NAMES = {"trigger": PLAIN, "generic": PLAIN, "generic trigger": PLAIN, "transition": WAY, "area transition": WAY, "transition trigger": WAY, "area transition trigger": WAY}  # what people call them

SIDES = ("north", "east", "south", "west")
ROADS = re.compile(r"road|street|path|trail|track|bridge", re.I)  # what tilesets call that which people walk on from one tile to the next


def side_of(said):
    """0 to 3, north to west, if these words name one side of an area, such as "east" or "the road in the east". None for all else, such as a tag"""
    hits = [n for n, name in enumerate(SIDES) if re.search(rf"\b{name}(?:ern|wards?)?\b", str(said).lower())]
    return hits[0] if len(hits) == 1 else None


def corners(thing, wide, deep, turn=0.0):
    """[(x, y)] in meters, counterclockwise as the toolset has them: "corners" as they were told, or "size" [to the east, to the north] around x and y, turned so many degrees counterclockwise.
    wide, deep: of the area in meters"""
    if thing.get("corners"):
        out = [(float(x), float(y)) for x, y in thing["corners"]]
        if len(out) < 3:
            raise ValueError("An outline has three corners at least")
    else:
        size = thing.get("size") or USUAL
        (across, along), x, y, way = [abs(float(side)) for side in (size if isinstance(size, (list, tuple)) else (size, size))], float(thing["x"]), float(thing["y"]), math.radians(turn)
        out = [(x + a * across * math.cos(way) - b * along * math.sin(way), y + a * across * math.sin(way) + b * along * math.cos(way)) for a, b in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]
    (left, right), (low, high) = [(min(side), max(side)) for side in zip(*out)]
    if right <= 0 or high <= 0 or left >= wide or low >= deep:
        raise ValueError(f"All of it is outside of the area, which is {wide:g} x {deep:g} m")
    out = [(round(min(max(x, MARGIN), wide - MARGIN), 2), round(min(max(y, MARGIN), deep - MARGIN), 2)) for x, y in out]
    if crossed(out):
        raise ValueError("Its edges cross each other. Give the corners in the order in which one walks around it")
    if abs(area_of(out)) < 0.25:
        raise ValueError("It is so narrow that nobody would walk into it")
    return out if area_of(out) > 0 else out[::-1]


def area_of(points):
    """In square meters, less than 0 if they go around clockwise"""
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1])) / 2


def crossed(points):
    """Whether two edges that aren't neighbors meet"""
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    edges, many = [*zip(points, points[1:] + points[:1])], len(points)
    return any(side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0 for n, (a, b) in enumerate(edges) for k, (c, d) in enumerate(edges) if k > n + 1 and (n, k) != (0, many - 1))


def of(one, sides="XY"):
    """[(x, y)] in meters: the corners of a trigger that is there, or of an encounter, whose fields have other names"""
    return [tuple(round(float(one.get(f"{side}Position", 0)) + float(corner.get(f"Point{side}", corner.get(side, 0))), 2) for side in sides) for corner in one.get("Geometry", ())]


def middle(points):
    return tuple(round(sum(side) / len(points), 2) for side in zip(*points))


def within(points):
    """Spots a meter apart, all over the rectangle that these corners lie in"""
    sides = [[low + (n + 0.5) * (high - low) / many for many in (max(1, round(high - low)),) for n in range(many)] for low, high in ((min(side), max(side)) for side in zip(*points))]
    return [(x, y) for x in sides[0] for y in sides[1]]


def written(fields, points, high):
    """What an area has of a trigger with these fields of its blueprint: it stands at its first corner, and all are counted from there. high: (x, y) -> how high the ground is"""
    (x, y), up = points[0], high(*points[0])
    return gff.Struct(1, **fields, XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(up), XOrientation=gff.Float(0), YOrientation=gff.Float(0), ZOrientation=gff.Float(0),
                      Geometry=gff.List([gff.Struct(3, PointX=gff.Float(a - x), PointY=gff.Float(b - y), PointZ=gff.Float(high(a, b) - up + ABOVE)) for a, b in points]))


def outside(points, size, free):
    """A spot beside it where those arrive who come from the other side: on free ground, as near to the middle of the area as that is, or None. size: of the area in meters, free: (x, y) -> whether
    somebody can stand there"""
    (left, right), (low, high) = [(min(side), max(side)) for side in zip(*points)]
    x, y, center = (left + right) / 2, (low + high) / 2, [side / 2 for side in size]
    for gap in (2.5, 1.5, 4.0, 6.0):
        spots = [(left - gap, y), (right + gap, y), (x, low - gap), (x, high + gap)]
        if some := [spot for spot in spots if all(1 < at < end - 1 for at, end in zip(spot, size)) and free(*spot)]:
            return min(some, key=lambda spot: math.dist(spot, center))
    for far in range(2, 21):  # it lies in a wall, or other things are all around it: the nearest one that isn't in it
        turns = [2 * math.pi * step / (8 + 4 * far) for step in range(8 + 4 * far)]
        spots = [(round(x + far * math.cos(turn), 2), round(y + far * math.sin(turn), 2)) for turn in turns]
        if some := [(a, b) for a, b in spots if not (left - 1 < a < right + 1 and low - 1 < b < high + 1) and 1 < a < size[0] - 1 and 1 < b < size[1] - 1 and free(a, b)]:
            return min(some, key=lambda spot: math.dist(spot, center))
    return None
