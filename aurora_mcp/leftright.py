"""Left and right in a room, as whoever comes in by its door sees them. Whoever furnishes a room, whoever sends somebody to a side of it and whoever checks afterwards ask here, so that all of them mean the same side"""
import math

import furniture
import space
import walk
from module_check import load_gff

IN_CORNER = 5  # meters from where its walls meet: something may stand there already
OWN = 4  # meters: so far from its opening may the door of a room stand
BESIDE_THEM = 0.6  # tiles from the way straight ahead, at least: else it lies in front of whoever comes in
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


def room_side(rooms, start, n):
    """On which side of all the others room n of an area lies, as whoever comes in sees it: "left", "right", "middle", or "" if nobody can tell. rooms: {number: its tiles}, start: where one comes in, in tiles"""
    others = [tile for k, tiles in rooms.items() if k != n and len(tiles) > 1 for tile in tiles]  # a way in of one tile is no room
    if not others or not rooms.get(n):
        return ""
    (ahead_x, ahead_y), (x, y) = (tuple(sum(v) / len(those) + 0.5 - at for v, at in zip(zip(*those), start)) for those in (others, rooms[n]))
    far = math.hypot(ahead_x, ahead_y)
    off = (ahead_x * y - ahead_y * x) / far if far > 0.5 else 0
    return "" if far <= 0.5 else "middle" if abs(off) < BESIDE_THEM else "left" if off > 0 else "right"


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


def in_part(plan, area, x, y, part):
    """Whether a spot is in this part of its room: "left", "right", "middle", "wall", "corner", "corner left". None if nobody can tell. The room is as wide as the open floor around it: whatever stands there doesn't count"""
    if part in ("left", "right"):
        side = lies(plan, area, x, y)
        return side and side == part
    if part.startswith("corner "):
        return in_corner(plan, area, x, y, part.partition(" ")[2])
    ground = walk.Walk(plan.drv.check.files()[f"{area}.are"], plan.tileset(area), plan.haks())
    far = lambda way: sorted(ground.open_for(x + a * math.cos(math.radians(way)), y + a * math.sin(math.radians(way)), way, 40) for a in (-1.5, 0, 1.5))[1]  # a door is no end of the wall
    north, west, south, east = map(far, (0, 90, 180, 270))
    if part == "middle":
        return all(abs(a - b) <= 0.5 * (a + b) + 2 for a, b in ((north, south), (west, east)))
    if part == "wall":
        return min(north, west, south, east) <= 3
    return max(min(north, south), min(west, east)) <= 5 if part == "corner" else None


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
