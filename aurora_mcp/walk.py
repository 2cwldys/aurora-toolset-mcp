"""Where a creature can stand, read from the walk maps of the tiles. The toolset doesn't save an area with a creature anywhere else."""
import functools
import math
import re

from module_check import load_gff
from terrain import TILE, found_file

ROOM = 0.6  # meters a creature needs around it


@functools.cache
def solid():
    """The kinds of ground in surfacemat.2da that nobody can walk on."""
    rows = found_file("surfacemat.2da")[0].decode("latin1").splitlines()[3:]
    return {int(cells[0]) for row in rows if len(cells := row.split()) > 2 and cells[2] == "0"}


@functools.cache
def floor(model, haks=()):
    """[(three corners, is it walkable)] of a tile's ground, in meters from its middle. None if it has no walk map."""
    try:
        text = found_file(f"{model}.wok", haks)[0].decode("latin1")
    except ValueError:
        return None
    block = lambda word: re.search(rf"(?m)^\s*{word}\s+(\d+)\s*$", text)
    verts, faces = block("verts"), block("faces")
    if not verts or not faces:
        return None
    lines = lambda found: [line.split() for line in text[found.end():].split("\n")[1:int(found[1]) + 1]]
    numbers = lambda word: [float(v) for v in m[1].split()] if (m := re.search(rf"(?m)^\s*{word}\s+([-\d.e+ \t]+?)\s*$", text)) else [0.0] * 4
    (px, py, *_), (_, _, axis, angle) = numbers("position"), numbers("orientation")
    cos, sin = math.cos(angle * axis), math.sin(angle * axis)
    spots = [(px + float(x) * cos - float(y) * sin, py + float(x) * sin + float(y) * cos) for x, y, *_ in lines(verts)]
    return [(tuple(spots[int(v)] for v in face[:3]), int(face[7]) not in solid()) for face in lines(faces)]


def inside(spot, corners):
    x, y = spot
    sides = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(corners, corners[1:] + corners[:1])]
    return min(sides) >= -1e-6 or max(sides) <= 1e-6


def stands(model, haks, x, y, turns=0):
    """Whether a creature fits at x, y meters from the middle of a tile that was turned counterclockwise. None: not known."""
    if (ground := floor(model, haks)) is None:
        return None
    around = [(0, 0), (ROOM, 0), (-ROOM, 0), (0, ROOM), (0, -ROOM)]
    for dx, dy in around:
        a, b = x + dx, y + dy
        for _ in range(turns % 4):
            a, b = b, -a
        if max(abs(a), abs(b)) <= TILE / 2 and not any(free and inside((a, b), corners) for corners, free in ground):
            return False
    return True


class Walk:
    """The walk map of a saved area."""
    def __init__(self, are_data, tileset, haks=()):
        root, _ = load_gff(are_data)
        self.width, self.height, self.set, self.haks = int(root["Width"]), int(root["Height"]), tileset, tuple(haks)
        self.tiles = [(int(t["Tile_ID"]), int(t["Tile_Orientation"]) % 4) for t in root["Tile_List"]]

    def stands(self, x, y):
        col, row = int(x // TILE), int(y // TILE)
        if not (0 <= col < self.width and 0 <= row < self.height):
            return False
        number, turns = self.tiles[row * self.width + col]
        return stands(self.set.models.get(number, ""), self.haks, x - (col + 0.5) * TILE, y - (row + 0.5) * TILE, turns)

    def nearest(self, x, y, reach=15):
        """The closest spot where a creature can stand: (x, y) itself if it can, or None if there is none near."""
        if self.stands(x, y) is not False:
            return x, y
        for far in range(1, reach * 2 + 1):
            for step in range(8 + 2 * far):
                angle = 2 * math.pi * step / (8 + 2 * far)
                spot = round(x + far / 2 * math.cos(angle), 2), round(y + far / 2 * math.sin(angle), 2)
                if self.stands(*spot):
                    return spot
        return None
