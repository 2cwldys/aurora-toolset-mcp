"""Left and right in a room, as whoever comes in by its door sees them. Whoever furnishes a room, whoever sends somebody to a side of it and whoever checks afterwards ask here, so that all of them mean the same side"""
import math

import furniture
import space
import walk
from module_check import load_gff

IN_CORNER = 5  # meters from where its walls meet: something may stand there already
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


def corner_named(words):
    """ "the left corner" -> "left", or "" for one without a side and for all that is no corner"""
    part, _, side = furniture.part_of(words).partition(" ")
    return side if part == "corner" else ""


def corners(room, doors, side):
    """-> [(x, y)] of the two corners on that side, the one farther from the door first"""
    frame = seen(room, doors)
    return [frame.at(u, frame.broad / 2 * (-1 if side == "left" else 1)) for u in (frame.long, 0)]


def on_side(room, doors, side):
    """-> whether(x, y) for the spots of a room: do they lie on that side of its middle line?"""
    frame = seen(room, doors)
    return lambda x, y: (frame.of(x, y)[1] < 0) == (side == "left")


def frame_at(plan, area, x, y):
    """The space.Frame of the room in which a spot is, as whoever comes in sees it. None outside, and where no room is"""
    files, tileset = plan.drv.check.files(), plan.tileset(area)
    if not tileset.interior:
        return None
    tiles = next((tiles for tiles, _ in plan.rooms_in(area, ()).values() if (int(x // space.TILE), int(y // space.TILE)) in tiles), None)
    if not tiles:
        return None
    doors = [(float(one["X"]), float(one["Y"])) for one in load_gff(files[f"{area}.git"])[0].get("Door List", ())]
    room = space.Room(space.Space(walk.Walk(files[f"{area}.are"], tileset, plan.haks())), tiles, doors)
    return seen(room, doors) if room.high else None


def in_corner(plan, area, x, y, side):
    """Whether a spot is in one of the two corners on that side of its room. None where no room is"""
    if not (frame := frame_at(plan, area, x, y)):
        return None
    return min(math.dist((x, y), frame.at(u, frame.broad / 2 * (-1 if side == "left" else 1))) for u in (0, frame.long)) <= IN_CORNER


def lies(plan, area, x, y):
    """On which side of its room a spot is: "left", "right" or "middle". None outside, and where no room is"""
    if not (frame := frame_at(plan, area, x, y)):
        return None
    v = frame.of(x, y)[1]
    return "middle" if abs(v) < frame.broad * ASIDE else "left" if v < 0 else "right"
