"""The space of a room, with its depth: how far each wall is and how high it goes, where the floor is free, which doors lead in, where the room ends for whoever comes
in, and what is flat enough to sit on or to put something on. Read from the walk maps and the shapes of the tiles, so it is right for custom tilesets, too."""
import functools
import itertools
import math
from collections import Counter, defaultdict

import tilebook
import tilesense
import walk
from terrain import TILE, while_same

STEP = 0.25  # meters: a cell of the floor
CELLS = round(TILE / STEP)
HEIGHTS = (0.4, 1.2, 2.0, 2.8, 4.2)  # meters above the floor, at which the walls are looked at
FAR = 3.0  # as far as a wall may be behind the end of the floor
SEAT, TOP = (0.3, 0.62), (0.63, 1.25)  # how high seats and tabletops are
KNEES = 0.2  # no seat has a tabletop this close above it
LEAN = 0.2  # meters from the edge of a table to the middle of who sits at it on a bench
WAYS = {"north": (0, 1), "west": (-1, 0), "south": (0, -1), "east": (1, 0)}  # counterclockwise from north


def turned(x, y, turns):
    """A spot of a tile after so many quarter turns counterclockwise"""
    for _ in range(turns % 4):
        x, y = -y, x
    return x, y


def degrees(way):
    """Counterclockwise from north"""
    return round(math.degrees(math.atan2(-way[0], way[1])), 1) % 360


def looking(turn):
    """The way somebody looks who is turned so many degrees counterclockwise from north"""
    return -math.sin(math.radians(turn)), math.cos(math.radians(turn))


# ---- one tile ------------------------------------------------------------------------
@functools.lru_cache(maxsize=20000)
@while_same(of=tilesense.faces_of)
def cut(model, high, haks=()):
    """[(x1, y1, x2, y2)]: what a tile shows, cut through at this height, seen from above. Meters from its middle"""
    out = []
    for picture, corners in tilesense.faces_of(model, haks):
        above = [p[2] - high for p in corners]
        if min(above) > 0 or max(above) <= 0:
            continue
        ends = []
        for n in range(3):
            a, b = corners[n], corners[(n + 1) % 3]
            if (above[n] > 0) != (above[(n + 1) % 3] > 0):
                part = above[n] / (above[n] - above[(n + 1) % 3])
                ends.append((a[0] + part * (b[0] - a[0]), a[1] + part * (b[1] - a[1])))
        if len(ends) == 2 and math.dist(*ends) > 0.01:
            out.append((*ends[0], *ends[1]))
    return out


@functools.lru_cache(maxsize=6000)
@while_same(of=walk.floor)
def floor(model, turns=0, haks=()):
    """CELLS x CELLS heights of a tile, row by row from the southwest, None where nobody walks. None if it has no walk map"""
    if turns:
        flat = floor(model, 0, haks)
        for _ in range(turns % 4 if flat else 0):
            flat = tuple(flat[(CELLS - 1 - col) * CELLS + row] for row in range(CELLS) for col in range(CELLS))
        return flat
    if (ground := walk.floor(model, haks)) is None:
        return None
    out, half = [None] * (CELLS * CELLS), TILE / 2
    for (a, b, c), free in ground:
        whole = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if not free or abs(whole) < 1e-9:
            continue
        cells = lambda side: range(max(0, math.ceil((min(a[side], b[side], c[side]) + half) / STEP - 0.5 - 1e-6)),
                                   min(CELLS - 1, math.floor((max(a[side], b[side], c[side]) + half) / STEP - 0.5 + 1e-6)) + 1)
        for row in cells(1):
            y = (row + 0.5) * STEP - half
            for col in cells(0):
                x = (col + 0.5) * STEP - half
                v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / whole
                w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / whole
                if v >= -1e-6 and w >= -1e-6 and v + w <= 1 + 1e-6:
                    z, now = a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2]), out[row * CELLS + col]
                    out[row * CELLS + col] = z if now is None else max(z, now)
    return tuple(out)


@functools.lru_cache(maxsize=6000)
@while_same(of=tilesense.faces_of)
def flats(model, haks=()):
    """What is flat on top in a tile: [(height, m2, (x1, y1, x2, y2), (x, y) of its middle)]"""
    faces, at = [], defaultdict(list)
    for _, corners in tilesense.faces_of(model, haks):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners
        normal = (by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        size = math.hypot(*normal)
        if size > 1e-6 and normal[2] > 0.95 * size:
            for spot in corners:
                at[tuple(round(v, 2) for v in spot)].append(len(faces))
            faces.append((corners, size / 2))
    left, out = set(range(len(faces))), []
    while left:
        todo, those = [left.pop()], []
        while todo:
            n = todo.pop()
            those.append(n)
            near = {m for spot in faces[n][0] for m in at[tuple(round(v, 2) for v in spot)]} & left
            left -= near
            todo += near
        size, spots = sum(faces[n][1] for n in those), [spot for n in those for spot in faces[n][0]]
        x, y, z = (sum(faces[n][1] * sum(spot[i] for spot in faces[n][0]) / 3 for n in those) / size for i in range(3))
        out.append((round(z, 2), round(size, 2), (min(s[0] for s in spots), min(s[1] for s in spots), max(s[0] for s in spots), max(s[1] for s in spots)), (round(x, 2), round(y, 2))))
    return sorted(out)


@functools.lru_cache(maxsize=6000)
@while_same(of=tilesense.faces_of)
def seats(model, haks=()):
    """The chairs, stools and benches that belong to a tile: [(x, y, height, the way one looks who sits there, in degrees counterclockwise from north)]. A bench has several"""
    out, all_flat = [], flats(model, haks)
    ground = max((one for one in all_flat if one[0] < 0.3), key=lambda one: one[1], default=(0,))[0]
    tables = [one for one in all_flat if TOP[0] <= one[0] - ground <= TOP[1] and one[1] > 0.4]
    for high, size, (x1, y1, x2, y2), (x, y) in all_flat:
        wide, deep = max(x2 - x1, y2 - y1), min(x2 - x1, y2 - y1)
        if not (SEAT[0] <= high - ground <= SEAT[1] and 0.1 <= size and (size <= 0.4 and wide < 0.95 or 1.2 <= wide < 5.5 and 0.25 <= deep <= 1.1)):
            continue
        if any(0 <= top - high < KNEES and not outside((x, y), box) for top, _, box, _ in tables):  # the underside of a tabletop: two of a council sat in the middle of their table
            continue
        backs = defaultdict(float)  # which side the backrest is on
        for a, b, c, d in cut(model, round(high + 0.35, 2), haks):
            middle = (a + c) / 2, (b + d) / 2
            if x1 - 0.2 <= middle[0] <= x2 + 0.2 and y1 - 0.2 <= middle[1] <= y2 + 0.2:
                backs[max(WAYS.values(), key=lambda way: way[0] * (middle[0] - x) + way[1] * (middle[1] - y))] += math.hypot(c - a, d - b)
        table = min(tables, key=lambda one: outside((x, y), one[2]), default=None)
        if table and outside((x, y), table[2]) < 1.2:  # they look at it
            spot = max(table[2][0], min(x, table[2][2])), max(table[2][1], min(y, table[2][3]))
            to = spot[0] - x, spot[1] - y
            way = max(WAYS.values(), key=lambda way: way[0] * to[0] + way[1] * to[1])
        elif backs:
            way = tuple(-v for v in max(backs, key=backs.get))
        else:
            way = (0, -1) if x2 - x1 >= y2 - y1 else (1, 0)
        many = 1 if wide < 1.2 else int(wide / 0.9)
        for n in range(many):
            along = (n + 0.5) / many - 0.5
            spot = (x + along * (x2 - x1), y) if x2 - x1 >= y2 - y1 else (x, y + along * (y2 - y1))
            spot = spot if many > 1 else (x, y)
            if many > 1 and table and (far := (max(0.0, LEAN - outside(spot, table[2])))):  # the table of a booth begins over the bench: then they sit against its back
                room = max(0.0, deep / 2 - 0.06)
                spot = spot[0] - way[0] * min(far, room), spot[1] - way[1] * min(far, room)
            out.append((*(round(v, 2) for v in spot), high, degrees(way)))
    return out


def outside(spot, box):
    """How far a spot is from a box (x1, y1, x2, y2)"""
    return math.hypot(max(box[0] - spot[0], 0, spot[0] - box[2]), max(box[1] - spot[1], 0, spot[1] - box[3]))


tilebook.forget += [cut, floor, flats, seats]


# ---- an area -----------------------------------------------------------------------------
class Space:
    """ground: a walk.Walk of the area"""
    def __init__(self, ground):
        self.ground = ground

    def tile(self, col, row):
        """(model, turns, the height it lies at) or None"""
        if not (0 <= col < self.ground.width and 0 <= row < self.ground.height):
            return None
        number, turns = self.ground.tiles[row * self.ground.width + col]
        return self.ground.set.models.get(number, ""), turns, self.ground.levels[row * self.ground.width + col]

    def walls(self, col, row, high):
        """[(x1, y1, x2, y2)] of what a tile of the area shows at so many meters above zero"""
        if not (one := self.tile(col, row)):
            return []
        model, turns, level = one
        a, b = (col + 0.5) * TILE, (row + 0.5) * TILE
        ends = (turned(x1, y1, turns) + turned(x2, y2, turns) for x1, y1, x2, y2 in cut(model, round(high - level, 1), self.ground.haks))
        return [(a + x1, b + y1, a + x2, b + y2) for x1, y1, x2, y2 in ends]

    def seats(self, tiles):
        """The seats that belong to these tiles: [(x, y, height, degrees counterclockwise from north)]"""
        out = []
        for col, row in tiles:
            if one := self.tile(col, row):
                model, turns, level = one
                for x, y, high, way in seats(model, self.ground.haks):
                    x, y = turned(x, y, turns)
                    out.append(((col + 0.5) * TILE + x, (row + 0.5) * TILE + y, level + high, (way + 90 * turns) % 360))
        return out

    def nearest_wall(self, x, y, high=1.0, far=4.0):
        """(how far, the spot of the wall that is nearest) at so many meters above the floor, or None"""
        best, up = None, (self.ground.up(x, y) or 0) + high
        for col, row in itertools.product(range(int((x - far) // TILE), int((x + far) // TILE) + 1), range(int((y - far) // TILE), int((y + far) // TILE) + 1)):
            for x1, y1, x2, y2 in self.walls(col, row, up):
                long = (x2 - x1) ** 2 + (y2 - y1) ** 2
                part = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / long))
                spot = x1 + part * (x2 - x1), y1 + part * (y2 - y1)
                if (away := math.dist((x, y), spot)) <= far and (best is None or away < best[0]):
                    best = away, spot
        return best


# ---- a room ------------------------------------------------------------------------------------
BEHIND = 6.0  # meters: what lies farther behind a door is another room, and no piece of floor between it and the end of the tile
DOORSTEP = 1.5  # meters: on less floor than that behind a door nothing is put


class Room:
    """The floor of some tiles that hangs together. doors: [(x, y)] of the doors of the area, first: a spot that people come from. A cell is (column, row) in the area, STEP
    meters wide. Its own .doors are [(x, y, the way into the room)] of its doorways and openings, the one people come in by first"""
    def __init__(self, space, tiles, doors=(), first=None):
        self.space, self.tiles, self.high = space, set(tiles), {}
        for col, row in self.tiles:
            if (one := space.tile(col, row)) and (flat := floor(one[0], one[1], space.ground.haks)):
                self.high |= {(col * CELLS + n % CELLS, row * CELLS + n // CELLS): z + one[2] for n, z in enumerate(flat) if z is not None}
        self.high = self.largest(self.without_outside(self.high, doors))
        self.away = self.distances(self.high)
        self.doors = [(x, y, way) for x, y in doors if (way := self.inward(x, y))]
        self.doors += [(x, y, way) for x, y, way in self.openings() if all(math.dist((x, y), door[:2]) > 3 for door in self.doors)]
        if first:
            self.doors.sort(key=lambda door: math.dist(door[:2], first))
        self.edge = self.edges()

    def without_outside(self, cells, doors):
        """The same without the floor behind a way out: such a door may stand in the middle of its tile, and what is put behind it nobody sees"""
        inside = [(x, y) for x, y in doors if (int(x // TILE), int(y // TILE)) in self.tiles and all(1 < v % TILE < TILE - 1 for v in (x, y))]
        for (x, y), across in itertools.product(inside, (0, 1)):
            line = {self.cell(*((x, y + n * STEP / 2) if across else (x + n * STEP / 2, y))) for n in range(-16, 17)}  # 2 m to each side, for the gate of a castle
            left = cells.keys() - line
            for start in {(col + a, row + b) for col, row in line for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))} & left:
                behind = [start] if start in left else []
                left.discard(start)
                for col, row in behind:  # it grows meanwhile
                    near = {(col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)} & left
                    left -= near
                    behind += near
                deep = max((abs(self.spot(cell)[0 if across else 1] - (x if across else y)) for cell in behind), default=0)
                goes_on = deep < DOORSTEP or any(math.dist(self.spot(cell), (x, y)) > BEHIND or self.floor_beyond(cell) for cell in behind)
                if behind and not goes_on:
                    cells = {cell: high for cell, high in cells.items() if cell not in behind}
        return cells

    def floor_beyond(self, cell):
        """Whether one walks from this cell onto a tile that isn't of this room"""
        for way in WAYS.values():
            other = cell[0] + way[0], cell[1] + way[1]
            tile = other[0] // CELLS, other[1] // CELLS
            if tile not in self.tiles and (one := self.space.tile(*tile)) and (flat := floor(one[0], one[1], self.space.ground.haks)) and flat[other[1] % CELLS * CELLS + other[0] % CELLS] is not None:
                return True
        return False

    @staticmethod
    def largest(cells):
        """The largest piece of floor that one can walk through"""
        left, best = set(cells), []
        while len(left) > len(best):
            those = [left.pop()]
            for x, y in those:  # it grows meanwhile
                for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if near in left and abs(cells[near] - cells[x, y]) <= 0.5:
                        left.discard(near)
                        those.append(near)
            best = max(best, those, key=len)
        return {cell: cells[cell] for cell in best}

    @staticmethod
    def distances(cells):
        """{cell: meters to the nearest spot where the floor ends}"""
        order, out = sorted(cells, key=lambda c: (c[1], c[0])), {}
        known = out.get
        for x, y in order:  # from one corner to the other: those before it are known, and what isn't is beyond the floor
            out[x, y] = min(known((x - 1, y), 0) + 1, known((x, y - 1), 0) + 1, known((x - 1, y - 1), 0) + 1.414, known((x + 1, y - 1), 0) + 1.414)
        for x, y in reversed(order):  # and back
            out[x, y] = min(out[x, y], known((x + 1, y), 0) + 1, known((x, y + 1), 0) + 1, known((x + 1, y + 1), 0) + 1.414, known((x - 1, y + 1), 0) + 1.414)
        return {cell: (far - 0.5) * STEP for cell, far in out.items()}

    @staticmethod
    def cell(x, y):
        return math.floor(x / STEP), math.floor(y / STEP)

    @staticmethod
    def spot(cell):
        return (cell[0] + 0.5) * STEP, (cell[1] + 0.5) * STEP

    def openings(self):
        """Where the floor goes on beyond the room: [(x, y, the way into the room)]"""
        open_, out = {way: set() for way in WAYS.values()}, []
        for (col, row), way in itertools.product(self.tiles, WAYS.values()):
            beyond = col + way[0], row + way[1]
            if beyond in self.tiles or not (one := self.space.tile(*beyond)) or not (flat := floor(one[0], one[1], self.space.ground.haks)):
                continue
            for n in range(CELLS):
                x, y = (col * CELLS + (CELLS - 1 if way[0] > 0 else 0), row * CELLS + n) if way[0] else (col * CELLS + n, row * CELLS + (CELLS - 1 if way[1] > 0 else 0))
                high = flat[(y + way[1]) % CELLS * CELLS + (x + way[0]) % CELLS]
                if (x, y) in self.high and high is not None and abs(high + one[2] - self.high[x, y]) < 0.5:
                    open_[way].add((x, y))
        for way, those in open_.items():
            while those:
                run = [those.pop()]
                for x, y in run:  # it grows meanwhile
                    for near in ((x + way[1], y + way[0]), (x - way[1], y - way[0])):
                        if near in those:
                            those.discard(near)
                            run.append(near)
                if len(run) >= 3:
                    x, y = self.spot(min(run)), self.spot(max(run))
                    out.append(((x[0] + y[0]) / 2, (x[1] + y[1]) / 2, (-way[0], -way[1])))
        return sorted(out)

    def tabletops(self):
        """The tables that belong to the tiles of this room and have no seats at them: [(x, y, meters above the floor, wide, deep)]"""
        out = []
        for col, row in sorted(self.tiles):
            if not (one := self.space.tile(col, row)):
                continue
            model, turns, _ = one
            low = min((z for z in floor(model, 0, self.space.ground.haks) or () if z is not None), default=0)
            taken = [(x, y) for x, y, *_ in seats(model, self.space.ground.haks)]
            for high, size, (x1, y1, x2, y2), (x, y) in flats(model, self.space.ground.haks):
                if TOP[0] <= high - low <= 1.1 and 0.4 <= size <= 6 and max(x2 - x1, y2 - y1) < 4 and all(outside(spot, (x1, y1, x2, y2)) > 1.1 for spot in taken):
                    (a, b), (wide, deep) = turned((x1 + x2) / 2, (y1 + y2) / 2, turns), (x2 - x1, y2 - y1)[::-1 if turns % 2 else 1]
                    out.append(((col + 0.5) * TILE + a, (row + 0.5) * TILE + b, high - low, wide, deep))
        return out

    def inward(self, x, y):
        """The way into the room from a doorway, or None if it isn't one of this room"""
        found = {way: sum(self.cell(x + way[0] * far / 4, y + way[1] * far / 4) in self.high for far in range(1, 13)) for way in WAYS.values()}
        best = max(found, key=lambda way: found[way] - found[-way[0], -way[1]])  # along the wall it is as far, but to both sides
        return best if found[best] >= 4 else None

    def edges(self):
        """{way: {cell: {height: where along this way something stands behind it}}} for the cells at which the floor ends that way"""
        out = {}
        for way in WAYS.values():
            across, ends, asked = 0 if way[0] else 1, {}, defaultdict(list)
            for x, y in self.high:
                if (x + way[0], y + way[1]) not in self.high:
                    asked[x // CELLS, y // CELLS].append((x, y))
            for (col, row), cells in asked.items():
                near = [(col, row), (col + way[0], row + way[1])]
                for high in HEIGHTS:
                    levels = {round(self.high[cell], 1) for cell in cells}
                    lines = {up: [line for tile in near for line in self.space.walls(*tile, up + high)] for up in levels}
                    for cell in cells:
                        spot = self.spot(cell)
                        ends.setdefault(cell, {})[high] = self.hit(spot, way, across, lines[round(self.high[cell], 1)])
            out[way] = ends
        return out

    @staticmethod
    def hit(spot, way, across, lines):
        """Where a look from a spot straight that way meets something first, as x or y, or None"""
        side, sign, best = 1 - across, way[across], None
        for line in lines:
            a, b = (line[0], line[1]), (line[2], line[3])
            if a[side] == b[side] or not min(a[side], b[side]) <= spot[side] <= max(a[side], b[side]):
                continue
            at = a[across] + (spot[side] - a[side]) / (b[side] - a[side]) * (b[across] - a[across])
            if -0.3 <= (at - spot[across]) * sign <= FAR and (best is None or (at - best) * sign < 0):
                best = at
        return best

    def frame(self, taken=(), door=None):
        """The rectangle that is most of the floor, as whoever comes in sees it -> Frame. door: one of .doors instead of the first"""
        x1, y1, x2, y2 = main_box(set(self.high) - set(taken))
        low, high = (x1 * STEP, y1 * STEP), ((x2 + 1) * STEP, (y2 + 1) * STEP)
        middle, wide, deep = tuple((a + b) / 2 for a, b in zip(low, high)), high[0] - low[0], high[1] - low[1]
        door = door or (self.doors[0] if self.doors else None)
        if door and max(wide, deep) < 1.25 * min(wide, deep):
            ahead = door[2]
        else:
            ahead = (1, 0) if wide >= deep else (0, 1)
            if door and (door[0] - middle[0]) * ahead[0] + (door[1] - middle[1]) * ahead[1] > 0:
                ahead = tuple(-v for v in ahead)
        long, broad = (wide, deep) if ahead[0] else (deep, wide)
        return Frame(middle, ahead, long, broad)


class Frame:
    """A rectangle of floor with a front and a back. u: meters from where people come in to its end, v: meters to the right of its middle line"""
    def __init__(self, middle, ahead, long, broad):
        self.middle, self.ahead, self.right, self.long, self.broad = middle, ahead, (ahead[1], -ahead[0]), long, broad

    def at(self, u, v=0.0):
        """-> (x, y)"""
        u -= self.long / 2
        return tuple(self.middle[i] + u * self.ahead[i] + v * self.right[i] for i in (0, 1))

    def of(self, x, y):
        """-> (u, v)"""
        x, y = x - self.middle[0], y - self.middle[1]
        return x * self.ahead[0] + y * self.ahead[1] + self.long / 2, x * self.right[0] + y * self.right[1]

    def way(self, word):
        """The compass degrees of a way in this rectangle: "ahead", "back", "right", "left" """
        way = {"ahead": self.ahead, "back": tuple(-v for v in self.ahead), "right": self.right, "left": tuple(-v for v in self.right)}[word]
        return degrees(way)


def main_box(cells, size=4):
    """The rectangle that holds most of these cells and little else: (x1, y1, x2, y2). A pillar or a screen of the tileset in it doesn't cut it in two, but free floor runs along
    its sides. size: cells that are looked at together at first"""
    many = Counter((x // size, y // size) for x, y in cells)
    (left, right), (low, high) = ((min(v), max(v)) for v in zip(*many))
    best = 0, left, low, right, high
    for start in range(left, right + 1):
        column = [0] * (high - low + 1)
        for end in range(start, right + 1):
            total = first = 0
            for n in range(len(column)):  # the stretch of rows with the largest sum: free floor counts for it, what is blocked three times against it
                column[n] += 4 * many[end, low + n] - 3 * size * size
                if total <= 0:
                    total, first = 0, n
                total += column[n]
                if total > best[0]:
                    best = total, start, low + first, end, low + n
    box = [best[1] * size, best[2] * size, best[3] * size + size - 1, best[4] * size + size - 1]
    line = lambda side: [(box[side], y) for y in range(box[1], box[3] + 1)] if side % 2 == 0 else [(x, box[side]) for x in range(box[0], box[2] + 1)]
    trimmed = True
    while trimmed and min(box[2] - box[0], box[3] - box[1]) > 6:
        share, side = min((sum(cell in cells for cell in line(side)) / len(line(side)), side) for side in range(4))
        if trimmed := share < 0.93:
            box[side] += 1 if side < 2 else -1
    return tuple(box)


def largest_box(cells):
    """The largest rectangle of cells -> (x1, y1, x2, y2)"""
    if not cells:
        raise ValueError("There is no free floor")
    low, high, best = min(x for x, _ in cells), max(x for x, _ in cells), (0, None)
    column = dict.fromkeys(range(low, high + 2), 0)
    for y in range(min(y for _, y in cells), max(y for _, y in cells) + 1):
        stack = []
        for x in range(low, high + 2):
            column[x] = column[x] + 1 if (x, y) in cells else 0
            start = x
            while stack and stack[-1][1] >= column[x]:
                start, tall = stack.pop()
                if tall * (x - start) > best[0]:
                    best = tall * (x - start), (start, y - tall + 1, x - 1, y)
            stack.append((start, column[x]))
    return best[1]
