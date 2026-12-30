"""Left and right in a room, as whoever comes in by its door sees them. Whoever furnishes a room, whoever sends somebody to a side of it and whoever checks afterwards ask here, so that all of them mean the same side"""
import math

import furniture
import space
import walk
from module_check import load_gff

OWN = 4  # meters: so far from its opening may the door of a room stand
ASIDE = 1 / 8  # of the width: nearer to the middle line nobody says "on the left"


def seen(room, doors):
    """The floor of a space.Room -> its space.Frame. doors: [(x, y)] of the area. The way in is a door of its own, or else the opening that lies nearest to one"""
    row = sorted(room.doors, key=lambda door: min((math.dist(door[:2], spot) for spot in doors), default=0) // OWN)
    return room.frame(door=row[0] if row else None)


def spot(room, doors, side, far=0.32):
    """-> (x, y) in the middle of that side. far: how far from the middle line, as a part of the width"""
    frame = seen(room, doors)
    return frame.at(frame.long / 2, frame.broad * far * (-1 if side == "left" else 1))


def wall(room, doors, side):
    """The name that arrange.Layout has for the wall on that side: one of its SIDES. A room can be laid out as seen from another door than the way in"""
    way, frame = seen(room, doors).right, room.frame()
    way = way if side == "right" else tuple(-v for v in way)
    return {frame.ahead: "head", tuple(-v for v in frame.ahead): "entry", frame.right: "right"}.get(way, "left")


def side_named(words):
    """ "the left side" -> "left", or "" """
    hit = furniture.LEFT_OR_RIGHT.search(str(words))
    return hit["side"].lower() if hit else ""


def in_part(plan, area, x, y, part):
    """Whether a spot is in this part of its room: "left", "right", "middle", "wall", "corner". None if nobody can tell. The room is as wide as the open floor around it: whatever stands there doesn't count"""
    if part in ("left", "right"):
        side = lies(plan, area, x, y)
        return side and side == part
    ground = walk.Walk(plan.drv.check.files()[f"{area}.are"], plan.tileset(area), plan.haks())
    far = lambda way: sorted(ground.open_for(x + a * math.cos(math.radians(way)), y + a * math.sin(math.radians(way)), way, 40) for a in (-1.5, 0, 1.5))[1]  # a door is no end of the wall
    north, west, south, east = map(far, (0, 90, 180, 270))
    if part == "middle":
        return all(abs(a - b) <= 0.5 * (a + b) + 2 for a, b in ((north, south), (west, east)))
    if part == "wall":
        return min(north, west, south, east) <= 3
    return max(min(north, south), min(west, east)) <= 5 if part == "corner" else None


def lies(plan, area, x, y):
    """On which side of its room a spot is: "left", "right" or "middle". None outside, and where no room is"""
    files, tileset = plan.drv.check.files(), plan.tileset(area)
    if not tileset.interior:
        return None
    tiles = next((tiles for tiles, _ in plan.rooms_in(area, ()).values() if (int(x // space.TILE), int(y // space.TILE)) in tiles), None)
    if not tiles:
        return None
    doors = [(float(one["X"]), float(one["Y"])) for one in load_gff(files[f"{area}.git"])[0].get("Door List", ())]
    room = space.Room(space.Space(walk.Walk(files[f"{area}.are"], tileset, plan.haks())), tiles, doors)
    if not room.high:
        return None
    frame = seen(room, doors)
    v = frame.of(x, y)[1]
    return "middle" if abs(v) < frame.broad * ASIDE else "left" if v < 0 else "right"
