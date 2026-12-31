"""Puts furniture into a room so that it makes sense: backs to the wall, chairs to their table, plates on it, banners at the wall above what is low, and the doorways and the
ways between them stay free. Each piece knows its size, each spot how far the wall is and what is there already."""
import collections
import heapq
import math
from typing import NamedTuple

import furniture
import madeof
from space import STEP, WAYS, degrees

DOOR_WIDE, DOOR_DEEP = 1.5, 2.6  # meters to each side of the middle of a doorway, and before it, that stay free
HALF_WAY, PART = 2, 24  # cells to each side of a way of 1 m, and so many of those in its middle are a part of a room where somebody can be
WAY_WIDE = 0.8  # to each side of the way from door to door
SEATED = 0.45  # from the edge of a table to the middle of a seat at it
ELBOWS = 0.9  # from who sits at one table to who sits at the next one
SERVED = {"bar": 1.1, "counter": 1.1}  # meters at the back of it that stay free, for whoever serves there
BEHIND = {**SERVED, "bench": 0.6, "pew": 0.6}  # and between two rows, for the knees of those who sit in the second one
MOST = 240  # things in a room, so that the game runs well, and for each of its tiles
EACH = 24
SIDES = ("left", "right", "head", "entry")


class Bay(NamedTuple):
    """A stretch of wall without corners and pillars"""
    way: tuple  # to the wall
    start: float  # along the wall, x or y in meters
    end: float
    wall: float  # where it stands, y or x
    high: float  # how far up it goes, as far as it was looked at
    free: bool  # nothing of the tile stands before it


class Thing(NamedTuple):
    """A piece where it stands"""
    piece: furniture.Piece
    role: str
    x: float  # of its middle
    y: float
    floor: float  # how high the floor is there
    up: float  # meters above it
    turn: float  # 0: its front looks to the south, counterclockwise
    entry: int | None = None  # which one of the area's objects it is, if it may go for something better

    @property
    def low(self):
        return self.up + self.piece.box[2]

    @property
    def high(self):
        return self.up + self.piece.box[5]

    def told(self):
        """As it goes into the area"""
        (x1, y1, _, x2, y2, _), cos, sin = self.piece.box, math.cos(math.radians(self.turn)), math.sin(math.radians(self.turn))
        a, b = (x1 + x2) / 2, (y1 + y2) / 2
        return {"what": self.piece.code, "x": round(self.x - a * cos + b * sin, 2), "y": round(self.y - a * sin - b * cos, 2), "z": round(self.floor + self.up, 2), "turn": round((self.turn + self.piece.turn) % 360, 1),
                "scale": self.piece.scale, "role": self.role}

    @classmethod
    def placed(cls, piece, role, x, y, z, turn, floor):
        """The same the other way: something that stands in an area at this spot with this Bearing, in degrees"""
        (x1, y1, _, x2, y2, _), turn = piece.box, (turn - piece.turn) % 360
        a, b, cos, sin = (x1 + x2) / 2, (y1 + y2) / 2, math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return cls(piece, role, x + a * cos - b * sin, y + a * sin + b * cos, floor, z - floor, turn)

OPENED, REACH = ("chest", "wardrobe", "drawers"), 0.7  # what somebody opens, and so many meters before it stay free for them


def near_to(spot, near):
    """How far a spot is from this one, or from the closest of several"""
    return min(math.dist(spot, one) for one in ([near] if isinstance(near[0], (int, float)) else near))


def cells(x, y, wide, deep, turn=0.0):
    """The cells under something whose middle is at x, y"""
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    far_x, far_y = (abs(wide * cos) + abs(deep * sin)) / 2, (abs(wide * sin) + abs(deep * cos)) / 2
    out, most_wide, most_deep = set(), wide / 2 + STEP / 4, deep / 2 + STEP / 4
    rows = [(row, dy * sin, dy * cos) for row in range(math.floor((y - far_y) / STEP), math.floor((y + far_y) / STEP) + 1) for dy in ((row + 0.5) * STEP - y,)]
    for col in range(math.floor((x - far_x) / STEP), math.floor((x + far_x) / STEP) + 1):
        dx = (col + 0.5) * STEP - x
        aside, ahead = dx * cos, dx * sin
        for row, a, b in rows:  # a hall asks this some ten thousand times
            if abs(aside + a) <= most_wide and abs(b - ahead) <= most_deep:
                out.add((col, row))
    return out


class Walked:
    """Where one can walk in a room between its furniture. It follows what is put there, for to look at the whole floor again for each spot took seconds. half: so many cells to each side of whoever walks are free,
    away: and so many meters to the wall"""
    def __init__(self, room, half=HALF_WAY, away=HALF_WAY * STEP):
        self.half, self.floor, self.things = half, [cell for cell, far in room.away.items() if far >= away], None
        self.of, self.size, self.spot = {}, {}, room.spot  # {cell: the number of its part of the room}, {that number: its cells}

    def broader(self, those):
        """These cells with those around them where the middle of nobody can be"""
        way = range(-self.half, self.half + 1)
        return {(x + dx, y + dy) for x, y in those for dx in way for dy in way}

    def follow(self, things):
        """Takes in what was put there since, or all of it anew if something is gone"""
        solid = [thing for thing in things if thing.low < 1.2 and not thing.piece.flat]  # without the free ring around it that .taken has
        if self.things is not None and solid[:len(self.things)] == self.things:
            for thing in solid[len(self.things):]:
                self.take(cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn))
        else:
            shut = self.broader(set().union(*(cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn) for thing in solid)))
            left, self.of, self.size = {cell for cell in self.floor if cell not in shut}, {}, {}
            while left:
                start = left.pop()
                todo, number = [start], len(self.size)
                for x, y in todo:  # it grows meanwhile
                    for one in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if one in left:
                            left.discard(one)
                            todo.append(one)
                self.size[number] = len(todo)
                self.of.update(dict.fromkeys(todo, number))
        self.things = solid

    def take(self, those):
        """Something stands on these cells from now on"""
        parts = self.parts(those)
        for number, own in parts.whole():
            if own is not None:
                self.size[number] -= len(own)
                new = max(self.size) + 1
                self.size[new] = len(own)
                self.of.update(dict.fromkeys(own, new))
        for cell in parts.shut:
            if (number := self.of.pop(cell, None)) is not None:
                self.size[number] -= 1

    def parts(self, those):
        return Parts(self, those)


class Parts:
    """What the floor falls into if something stands on these cells. .starts: [(the number of a part of the room, [cells])] of what hangs together right around it"""
    def __init__(self, walked, those):
        self.walked, of, half = walked, walked.of, walked.half + 1
        if not those:  # a coin or a ring covers nothing
            self.starts, self.shut = [], set()
            return
        x1, x2 = min(x for x, _ in those) - half, max(x for x, _ in those) + half
        y1, y2 = min(y for _, y in those) - half, max(y for _, y in those) + half
        self.starts = []
        if len(those) == (x2 - x1 + 1 - 2 * half) * (y2 - y1 + 1 - 2 * half):  # it stands straight: once around it
            self.shut = None
            self.box = x1 + 1, y1 + 1, x2 - 1, y2 - 1
            ring = [*((x, y1) for x in range(x1, x2)), *((x2, y) for y in range(y1, y2)), *((x, y2) for x in range(x2, x1, -1)), *((x1, y) for y in range(y2, y1, -1))]
            run = None
            for cell in ring:
                if cell not in of:
                    run = None
                elif run is None:
                    run = [cell]
                    self.starts.append((of[cell], run))
                else:
                    run.append(cell)
            if len(self.starts) > 1 and ring[0] in of and ring[-1] in of:
                self.starts[0] = self.starts[0][0], self.starts.pop()[1] + self.starts[0][1]
        else:
            self.shut = walked.broader(those)
            left = {one for x, y in self.shut for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (one := (x + dx, y + dy)) in of and one not in self.shut}
            while left:
                run = [left.pop()]
                for x, y in run:  # it grows meanwhile
                    for one in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if one in left:
                            left.discard(one)
                            run.append(one)
                self.starts.append((of[run[0]], run))

    def whole(self):
        """[(the number of the part it was, its cells, or None for all the rest of that part)]. Looked for from all sides at once, so a small corner is known soon, and the hall is never walked"""
        if self.shut is None:
            x1, y1, x2, y2 = self.box
            self.shut = {(x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1)}
        of, shut, out = self.walked.of, self.shut, {}
        for number in dict.fromkeys(number for number, _ in self.starts):
            those = [n for n, (one, _) in enumerate(self.starts) if one == number]
            up, todo = {n: n for n in those}, {n: collections.deque(self.starts[n][1]) for n in those}
            owner = {cell: n for n in those for cell in self.starts[n][1]}

            def first(n, up=up):
                while up[n] != n:
                    n = up[n]
                return n
            going = set(those)
            while len(going) > 1:
                for n in sorted(going):
                    if n not in going or len(going) < 2:
                        continue
                    for _ in range(40):
                        if not todo[n]:
                            going.discard(n)
                            break
                        x, y = todo[n].popleft()
                        for one in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            if one in owner:
                                if (other := first(owner[one])) != n:  # they meet: one of them goes on for both
                                    up[other] = n
                                    todo[n] += todo.pop(other)
                                    going.discard(other)
                            elif of.get(one) == number and one not in shut:
                                owner[one] = n
                                todo[n].append(one)
            done = collections.defaultdict(set)
            for cell, n in owner.items():
                done[first(n)].add(cell)
            for root, own in done.items():
                out[min(n for n in those if first(n) == root)] = number, None if root in going else own
        self.found = [out[n] for n in sorted(out)]
        return self.found

    def rest(self, number):
        return [own for one, own in self.found if one == number and own is not None]

    def size(self, part):
        number, own = part
        return len(own) if own is not None else self.walked.size[number] - sum(self.walked.of.get(cell) == number for cell in self.shut) - sum(map(len, self.rest(number)))

    def near(self, part, spot, far):
        """Whether one of its cells is nearer to a spot than so many meters"""
        (number, own), many = part, math.ceil(far / STEP) + 1
        col, row, others = int(spot[0] // STEP), int(spot[1] // STEP), self.rest(number) if own is None else ()
        for x in range(col - many, col + many + 1):
            for y in range(row - many, row + many + 1):
                one = x, y
                if (one in own if own is not None else self.walked.of.get(one) == number and one not in self.shut and not any(one in other for other in others)) and math.dist(self.walked.spot(one), spot) < far:
                    return True
        return False


class Layout:
    """One room that is being furnished. there: the Things that stand in it already, busy: [(x, y, meters)] that stay free, too, such as where somebody stands"""
    def __init__(self, room, style, deal, store, there=(), busy=()):
        self.room, self.style, self.deal, self.store = room, style, deal, store
        self.formal = style in ("royal", "rich", "holy", "dark", "drow", "elf")  # there everything has its opposite
        self.things, self.taken, self.rugs, self.aisle, self.tables, self.rounds, self.most = [], set(), set(), set(), [], [], len(there) + min(MOST, 40 + EACH * len(room.tiles))
        self.frame, self.ways, self.walls, self.old, self.gone = room.frame(), self.free_ways(), self.bays(), len(there), []  # gone: those of there that made way
        self.reach = set()  # the cells before what is opened
        self.walked = Walked(room)
        self.guards, self.refused = False, False  # guards: nothing new may cut off a part of the room, see closes. refused: that kept something from its spot
        self.stuff = {}  # {role: what it shall be made of}, see madeof.py
        self.in_rows, self.rowed = {}, {}  # {role: (how many, how many rows)} that shall stand so, and {role: how many} the room has set already
        self.had, self.only, self.own = [], [], 0  # had: those of there that are what was asked for, only: [({role}, how many)], the numbers that were said, own: so many tables of the tileset have seats now
        for x, y, wide in busy:
            self.ways |= cells(x, y, wide, wide)
        for thing in there:
            self.things.append(thing)
            if thing.piece.flat and thing.up < 0.1:
                self.rugs |= cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn)
            elif thing.low < 1.2:
                self.taken |= cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn)
                self.reach |= self.before(thing.piece, thing.role, thing.x, thing.y, thing.turn)

    @property
    def new(self):
        """The Things that weren't there before"""
        return self.things[self.old:]

    # ---- what has to stay free ----------------------------------------------------------------
    def free_ways(self):
        """The cells before the doorways, and those of the ways between them"""
        out = set()
        for x, y, way in self.room.doors:
            out |= cells(x + way[0] * DOOR_DEEP / 2, y + way[1] * DOOR_DEEP / 2, *((DOOR_DEEP, 2 * DOOR_WIDE) if way[0] else (2 * DOOR_WIDE, DOOR_DEEP)))
        starts = [self.room.cell(x + 2 * way[0], y + 2 * way[1]) for x, y, way in self.room.doors]
        for start in starts[1:]:
            out |= self.broad(self.path(starts[0], start))
        return out & self.room.high.keys()

    @staticmethod
    def broad(path):
        """The cells of a way, so wide that people can pass there"""
        far = round(WAY_WIDE / STEP)
        return {(x + dx, y + dy) for x, y in path for dx in range(-far, far + 1) for dy in range(-far, far + 1)}

    def ways_to(self, roles):
        """What comes from now on doesn't stand in the way from the door to these: a dining table filled the aisle of a chapel"""
        for x, y, way in self.room.doors[:1]:
            for goal in [thing for thing in self.things if thing.role in roles]:
                path = self.path(self.room.cell(x + 2 * way[0], y + 2 * way[1]), self.room.cell(goal.x, goal.y), self.taken)
                self.ways |= self.broad(path) - cells(goal.x, goal.y, goal.piece.wide + 2, goal.piece.deep + 2, goal.turn)

    def path(self, start, end, around=()):
        """The cells of a way that keeps away from the walls a little. around: cells that it only crosses if there is no other"""
        todo, came = [(0, start, None)], {}
        while todo and end not in came:
            cost, cell, before = heapq.heappop(todo)
            if cell in came:
                continue
            came[cell] = before
            for dx, dy in WAYS.values():
                near = cell[0] + dx, cell[1] + dy
                if near in self.room.high and near not in came:
                    heapq.heappush(todo, (cost + 1 + 3 * max(0, 1.2 - self.room.away[near]) + 40 * (near in around), near, cell))
        out, cell = [], end if end in came else None
        while cell:
            out.append(cell)
            cell = came[cell]
        return out

    # ---- walls ---------------------------------------------------------------------------------
    def bays(self):
        out = []
        for way, ends in self.room.edge.items():
            across, sign, runs = 0 if way[0] else 1, sum(way), []
            for cell in sorted(ends, key=lambda c: (c[1 - across], c[across])):
                hits = ends[cell]
                walls = [hits[high] for high in (1.2, 2.0) if hits[high] is not None]
                if len(walls) < 2 or abs(walls[0] - walls[1]) > 0.3:
                    continue
                wall, up = min(walls, key=lambda at: at * sign), 2.0
                for high in (2.8, 4.2):
                    if hits[high] is None or abs(hits[high] - wall) > 0.35:
                        break
                    up = high
                one = cell[1 - across], wall, up, hits[0.4] is None or abs(hits[0.4] - wall) <= 0.3
                run = next((run for run in runs if run[-1][0] == one[0] - 1 and abs(run[-1][1] - wall) <= 0.13 and abs(run[0][1] - wall) <= 0.3 and run[-1][3] == one[3]), None)
                if run:
                    run.append(one)
                else:
                    runs.append([one])
            out += [Bay(way, run[0][0] * STEP, (run[-1][0] + 1) * STEP, min((one[1] for one in run), key=lambda at: at * sign), min(one[2] for one in run), run[0][3]) for run in runs if len(run) * STEP >= 0.75]
        return out

    def wavy(self, wide):
        """Stretches so wide along walls that aren't straight, such as those with half pillars. Their wall is what stands out most -> [Bay]"""
        out = []
        for way, ends in self.room.edge.items():
            across, sign, runs = 0 if way[0] else 1, sum(way), []
            for cell in sorted(ends, key=lambda c: (c[1 - across], c[across])):
                walls = [at for high, at in ends[cell].items() if high <= 2.0 and at is not None]
                if walls:
                    wall = min(walls, key=lambda at: at * sign)
                    run = next((run for run in runs if run[-1][0] == cell[1 - across] - 1 and abs(run[-1][1] - wall) <= 1.0), None)
                    if run:
                        run.append((cell[1 - across], wall))
                    else:
                        runs.append([(cell[1 - across], wall)])
            many = math.ceil(wide / STEP)
            for run in runs:
                for n in range(0, len(run) - many + 1, 2):
                    those = [wall for _, wall in run[n:n + many]]
                    if max(those) - min(those) <= 1.1:
                        out.append(Bay(way, run[n][0] * STEP, (run[n + many - 1][0] + 1) * STEP, min(those, key=lambda at: at * sign), 2.8, True))
        return out

    def side(self, bay):
        """Which wall a stretch belongs to: "head" at the end, "entry" where people come in, "left" or "right" """
        back, left = (tuple(-v for v in way) for way in (self.frame.ahead, self.frame.right))
        return {self.frame.ahead: "head", back: "entry", self.frame.right: "right", left: "left"}[bay.way]

    def along(self, bay, wide):
        """The spots along a wall where something so wide can be, from its middle outwards: (along, meters from the middle)"""
        middle = (bay.start + bay.end) / 2
        for n in range(int(max(0, bay.end - bay.start - wide + 0.2) / 2 / STEP) + 1):
            for spot in dict.fromkeys((middle + n * STEP, middle - n * STEP)):
                if spot - wide / 2 >= bay.start - 0.12 and spot + wide / 2 <= bay.end + 0.12:
                    yield spot, n * STEP

    @staticmethod
    def at_bay(bay, piece, along, gap=0.1):
        """-> (x, y, turn) of a piece with its back to a wall"""
        far = bay.wall - sum(bay.way) * (furniture.GAPS.get(piece.code, gap) + piece.deep / 2)
        return (far, along, degrees(bay.way)) if bay.way[0] else (along, far, degrees(bay.way))

    # ---- floor -------------------------------------------------------------------------------------
    def free(self, those, at_wall=False, guarded=True):
        """Whether nothing stands on these cells and nobody has to pass there. at_wall: some of them may be beyond the floor"""
        inside = those & self.room.high.keys()
        return bool(inside) and (at_wall or len(inside) == len(those)) and not inside & self.ways and not those & self.taken and not those & self.reach and not inside & self.aisle and self.level(inside) and not (guarded and self.guards and self.closes(those))

    def closes(self, those, seat=None):
        """Whether something on these cells cuts off a part of the room to which one could walk before, on a way of 1 m: one where somebody can be, or where a seat stands. seat: (x, y) where somebody will
        sit at it, and nobody gets to them if that is cut off already"""
        self.walked.follow(self.things)
        parts = self.walked.parts(those)
        if len(parts.starts) < 2 and not seat:
            return False
        whole = parts.whole()
        starts = [(x + 2 * way[0], y + 2 * way[1]) for x, y, way in self.room.doors]
        by_size = sorted(whole, key=parts.size, reverse=True)
        main = next((part for part in by_size if any(parts.near(part, start, 1) for start in starts)), None) if starts else next(iter(by_size), None)
        closed = seat and not (main and parts.near(main, seat, 1.6))
        if not closed and len(whole) > 1:
            label, seats = (main or by_size[0])[0], [(thing.x, thing.y) for thing in self.things if thing.role in furniture.SEATS]
            closed = any(part is not main and part[0] == label and (parts.size(part) >= PART or any(parts.near(part, spot, 1.2) for spot in seats)) for part in whole)
        self.refused = self.refused or bool(closed)
        return bool(closed)

    def cut_off(self, things):
        """Those of these seats to which nobody gets from a door, not even on a way of 0.75 m"""
        self.walked.follow(self.things)
        of, doors = self.walked.of, [(x + 1.5 * way[0], y + 1.5 * way[1]) for x, y, way in self.room.doors]
        near = lambda spot, far: [(col + dx, row + dy) for col, row in [self.room.cell(*spot)] for dx in range(-far, far + 1) for dy in range(-far, far + 1)]
        from_door = {of[cell] for spot in doors for cell in near(spot, 4) if cell in of}
        doubtful = [thing for thing in things if doors and not any(of.get(cell) in from_door for cell in near((thing.x, thing.y), 8))]
        if not doubtful:  # whoever gets there on a way of 1 m needs no other
            return []
        narrow = Walked(self.room, 1, 1.5 * STEP)
        narrow.follow(self.things)
        from_door = {narrow.of[cell] for spot in doors for cell in near(spot, 4) if cell in narrow.of}
        return [thing for thing in doubtful if not any(narrow.of.get(cell) in from_door for cell in near((thing.x, thing.y), 8))]

    @staticmethod
    def before(piece, role, x, y, turn):
        """The cells before what is opened, none for anything else: a barrel right before a chest touches nothing, and nobody gets at the chest"""
        far, way = (piece.deep + REACH) / 2, math.radians(turn)
        return cells(x + far * math.sin(way), y - far * math.cos(way), piece.wide * 0.8, REACH, turn) if role in OPENED else set()

    def level(self, those):
        high = [self.room.high[cell] for cell in those if cell in self.room.high]
        return not high or max(high) - min(high) < 0.12

    def up(self, x, y):
        """How high the floor is there, or beside it"""
        (col, row), high = self.room.cell(x, y), self.room.high
        for far in range(0, 9):
            if near := [high[col + dx, row + dy] for dx in range(-far, far + 1) for dy in range(-far, far + 1) if (col + dx, row + dy) in high]:
                return max(near)
        return 0.0

    # ---- pieces ----------------------------------------------------------------------------------------
    def piece(self, role, number=None):
        its = {role: {"*": those}} if (those := role in self.stuff and madeof.pieces(role, self.stuff[role], self.style)) else None  # "a stone bench"
        return self.store(*furniture.pick(role, self.style, self.deal, number, its))

    def left(self, role):
        """How many more of these may come before a number is reached that somebody said"""
        return min((many - sum(thing.role in those for thing in self.new) - self.own * ("table" in those) for those, many in self.only if role in those), default=self.most)

    def takes(self, role):
        """Whether one more of these may come"""
        return len(self.things) < self.most and self.left(role) > 0

    def put(self, piece, x, y, turn, role, up=0.0, more=0.0, floor=None):
        """Puts a piece there, whatever there is. up: meters above the floor. more: meters around it that are taken, too"""
        thing = Thing(piece, role, x, y, self.up(x, y) if floor is None else floor, up, turn % 360)
        self.things.append(thing)
        if piece.flat and not up:
            self.rugs |= cells(x, y, piece.wide, piece.deep, turn)
            if role in ("runner", "round rug"):  # people walk and dance there
                self.aisle |= cells(x, y, piece.wide, piece.deep, turn)
        elif thing.low < 1.2:
            self.taken |= cells(x, y, piece.wide + 2 * more, piece.deep + 2 * more, turn)
            self.reach |= self.before(piece, role, x, y, turn) if not up else set()
        return thing

    def stand(self, role, x, y, turn=0.0, more=0.0, number=None, behind=0.0, opens=False):
        """Puts a piece there if there is room -> it or None. behind: so many meters at its back are free, too, and stay so. opens: only where one gets at it, see before"""
        piece, way = self.piece(role, number), math.radians(turn)
        far = (piece.deep + behind) / 2
        back = cells(x - far * math.sin(way), y + far * math.cos(way), piece.wide, behind, turn) if behind else set()
        if self.takes(role) and self.free(cells(x, y, piece.wide + 2 * more, piece.deep + 2 * more, turn)) and (not back or self.free(back)) and not (opens and self.before(piece, role, x, y, turn) & self.taken):
            self.ways |= back
            return self.put(piece, x, y, turn, role)

    def facing(self, way):
        """The turn of something whose front looks "ahead" (to the head of the room), "back" (to those who come in), "left" or "right" """
        return (self.frame.way(way) + 180) % 360

    def on_its_way(self, piece, x, y, turn):
        """Whether it may stand on one of the ways between the doors: there is floor, nothing else is there, and people get past it. For what somebody wants right there"""
        its, round_it = cells(x, y, piece.wide, piece.deep, turn), cells(x, y, piece.wide + 1, piece.deep + 1, turn)
        near = {self.room.cell(x + way[0] * 0.5, y + way[1] * 0.5) for x, y, way in self.room.doors}
        if not its <= self.room.high.keys() or its & self.taken or its & near:
            return False
        starts = [self.room.cell(x + 2 * way[0], y + 2 * way[1]) for x, y, way in self.room.doors]
        return all((path := self.path(starts[0], start, round_it | self.taken)) and not round_it & {*path} for start in starts[1:])

    # ---- along the walls ----------------------------------------------------------------------------------
    def at_wall(self, role, walls=SIDES, many=1, before=0.5, near=None, apart=0.0, number=None):
        """Stands pieces with their backs to the walls, in a formal room opposite of each other. before: so many meters in front of them are free. near: a spot (u, v) of the
        frame they shall be close to, or several of which any will do -> [things]"""
        out = []
        for n in range(min(many, max(0, self.left(role)))):
            piece, best = self.piece(role, number if number is not None else n // 2 if self.formal else None), None
            for bays in (lambda: self.walls, lambda: self.wavy(piece.wide)) if len(self.things) < self.most else ():  # first where the wall is straight
                for bay in bays() if best is None else ():
                    if self.side(bay) not in walls or not bay.free or bay.high < 2.8 < piece.high:
                        continue
                    for along, off in self.along(bay, piece.wide):
                        x, y, turn = self.at_bay(bay, piece, along)
                        if not self.free(its := cells(x, y, piece.wide, piece.deep, turn), at_wall=True, guarded=False):
                            continue
                        ahead = (piece.deep + before) / 2
                        strip = cells(x - bay.way[0] * ahead, y - bay.way[1] * ahead, piece.wide * 0.8, before, turn)
                        if strip & self.taken or not strip <= self.room.high.keys() or self.covers(piece, x, y):
                            continue
                        worth = self.worth(self.frame.of(x, y), [self.frame.of(thing.x, thing.y) for thing in out], near, apart)
                        if worth is not None and (best is None or worth - 0.8 * off + 0.2 * min(bay.end - bay.start, 5) > best[0]):
                            if self.guards and (self.closes(its) or role == "desk" and self.closes(cells(x - bay.way[0] * 0.5, y - bay.way[1] * 0.5, piece.wide, piece.deep + 1.0, turn), (x - bay.way[0] * 1.2, y - bay.way[1] * 1.2))):
                                continue  # a desk with its chair. Asked for each spot of a wall, and not only for the best one, it took as long as all the rest
                            best = worth - 0.8 * off + 0.2 * min(bay.end - bay.start, 5), x, y, turn
            best = best or not self.walls and self.at_edge(piece, near)
            if not best:
                break
            out.append(self.put(piece, *best[1:], role))
        return out

    def at_edge(self, piece, near=None):
        """The same in a cave, whose walls aren't straight -> (worth, x, y, turn) or None"""
        far, best = piece.deep / 2 + 0.3, None
        some = [cell for cell, away in self.room.away.items() if far <= away <= far + 0.5]
        for cell in self.deal.sample(some, min(len(some), 60)):
            x, y = self.room.spot(cell)
            way = min(range(0, 360, 30), key=lambda way: next((n for n in range(1, 12) if self.room.cell(x - n * STEP * math.sin(math.radians(way)), y + n * STEP * math.cos(math.radians(way))) not in self.room.high), 12))
            worth = -near_to(self.frame.of(x, y), near) if near else self.deal.uniform(0, 3)
            if (best is None or worth > best[0]) and self.free(cells(x, y, piece.wide, piece.deep, way)):
                best = worth, x, y, way + self.deal.uniform(-8, 8)
        return best

    def worth(self, spot, others, near, apart):
        """How good a spot (u, v) at a wall is for one more of these, or None"""
        if apart and any(math.dist(spot, other) < apart for other in others):
            return None
        if near:
            return -near_to(spot, near)
        if self.formal and len(others) % 2:  # opposite of the one before
            return -3 * abs(spot[0] - others[-1][0]) - (4 if spot[1] * others[-1][1] > 0 else 0)
        return -0.4 * abs(spot[0] - self.frame.long / 2) if self.formal else self.deal.uniform(0, 3)

    def covers(self, piece, x, y):
        """Whether it would stand before something that hangs there"""
        return any(thing.low < piece.high - 0.2 and math.dist((x, y), (thing.x, thing.y)) < (piece.wide + thing.piece.wide) / 2 for thing in self.things if thing.low >= 1.2)

    def behind(self, thing):
        """Where the wall is that one sees behind a thing or somebody, in the frame: as far back as the floor goes"""
        far, way = 0.0, math.radians(thing.turn)
        spots = [(thing.x - math.sin(way) * n * STEP, thing.y + math.cos(way) * n * STEP) for n in range(int(60 / STEP))]
        for n, spot in enumerate(spots):
            if self.room.cell(*spot) in self.room.high:
                far = n
            elif n - far > 2 / STEP:  # a pillar, or the piece itself
                break
        return self.frame.of(*spots[int(far)])

    def over(self, role, thing):
        """Hangs one above a thing that stands at a wall: on its own front where that goes up as high, as a chimney does, else on the wall over it -> it or None"""
        piece, shelf, high = self.piece(role, 0), thing.up + (thing.piece.top[0] if thing.piece.top else 0), thing.high
        low = max(piece.box[2], shelf + 0.15)
        tall, way = piece.high - piece.box[2], math.radians(thing.turn)
        if high > low + 0.05 and (front := self.store.face(thing.piece, piece.wide * 0.3, low - thing.up, low + tall - thing.up)) is not None:
            far = front + piece.deep / 2 + 0.01
            return self.put(piece, thing.x + math.sin(way) * far, thing.y - math.cos(way) * far, thing.turn, role, low - piece.box[2]) if self.takes(role) else None
        return next(iter(self.hang(role, SIDES, 1, 0, self.behind(thing), up=max(0.0, high + 0.1 - piece.box[2]))), None)

    def hang(self, role, walls=SIDES, many=99, apart=3.0, near=None, number=None, up=0.0):
        """Hangs pieces on the walls, over what is lower than they are, away from the doorways -> [things]. up: so much higher than the piece hangs by itself"""
        out = []
        for n in range(min(many, max(0, self.left(role)))):
            piece, best = self.piece(role, number if number is not None else n // 2 if self.formal else None), None
            others = self.beside(piece._replace(box=(*piece.box[:2], piece.box[2] + up, *piece.box[3:5], piece.box[5] + up)), role, apart)
            for bay in self.walls if len(self.things) < self.most else ():
                if self.side(bay) not in walls or bay.high < 2.8 and piece.high + up > 3.1:
                    continue
                for along, off in self.along(bay, piece.wide):
                    x, y, turn = self.at_bay(bay, piece, along, 0.02)
                    if any(math.dist((x, y), spot) < far for spot, far in others):
                        continue
                    worth = self.worth(self.frame.of(x, y), [self.frame.of(thing.x, thing.y) for thing in out], near, 0) - 0.8 * off
                    if best is None or worth > best[0]:
                        best = worth, x, y, turn
            if not best:
                break
            out.append(self.put(piece, *best[1:], role, up))
        return out

    def beside(self, piece, role, apart):
        """[(spot, meters)]: what this one can't hang close to: a doorway, one like it, and what is as high as it is"""
        out = [(door[:2], math.nextafter(DOOR_WIDE + 0.3 + piece.wide / 2, math.inf)) for door in self.room.doors]
        for thing in self.things:
            touches = thing.high > 0.1 and (thing.low >= 1.2 or thing.high > piece.box[2] - 0.05)
            far = max(apart if thing.role == role else 0, (piece.wide + max(thing.piece.wide, thing.piece.deep if thing.low < 1.2 else 0)) / 2 + 0.1 if touches else 0)
            if far > 0:
                out.append(((thing.x, thing.y), far))
        return out

    def corner(self, role, many=4, number=None, at=()):
        """Stands pieces into the corners -> [things]. at: only close to these spots, for a wall with a nook has more corners than the room"""
        spots = []
        for one in self.walls:
            for other in self.walls:
                if one.way[0] and other.way[1] and one.free and other.free:
                    x, y = one.wall, other.wall
                    if min(abs(x - other.start), abs(x - other.end)) < 1.5 and min(abs(y - one.start), abs(y - one.end)) < 1.5 and (not at or min(math.dist((x, y), spot) for spot in at) < 4):
                        spots.append((x, y, one.way[0], other.way[1]))
        out = []
        for x, y, right, up in sorted(spots, key=lambda spot: self.frame.of(*spot[:2])[0], reverse=True):
            piece = self.piece(role, number)
            x, y = x - right * (piece.wide / 2 + 0.15), y - up * (piece.deep / 2 + 0.15)
            if len(out) < many and self.takes(role) and self.free(cells(x, y, piece.wide, piece.deep), at_wall=True):
                out.append(self.put(piece, x, y, 0, role))
        return out

    # ---- on the floor ------------------------------------------------------------------------------------
    def heap(self, roles, many, near=None, walls=SIDES):
        """Things close together at a wall, as somebody has put them down there. near: a spot (u, v) of the frame -> [things]"""
        out, may = [], [role for role in roles if self.left(role) > 0]
        if may:
            out = self.at_wall(may[0], walls, 1, before=0.3, near=near or (self.deal.uniform(0, self.frame.long), self.deal.choice((-1, 1)) * self.frame.broad / 2))
        while out and len(out) < many and (may := [role for role in may if self.left(role) > 0]):
            role = self.deal.choice(may)
            piece, best = self.piece(role), None
            if role == "crate" and piece.wide < 0.9 and self.deal.random() < 0.5 and (under := [thing for thing in out if thing.role == "crate" and thing.up == 0 and thing.piece.wide >= piece.wide and not any(
                    other.up and math.dist(other[2:4], thing[2:4]) < 0.3 for other in out)]):
                below = self.deal.choice(under)
                out.append(self.put(piece, below.x, below.y, below.turn + self.deal.uniform(-20, 20), role, below.piece.high, floor=below.floor))
                continue
            for _ in range(40):
                beside, way, turn = self.deal.choice([thing for thing in out if not thing.up]), self.deal.uniform(0, 2 * math.pi), out[0].turn + self.deal.uniform(-12, 12)
                far = (max(beside.piece.wide, beside.piece.deep) + max(piece.wide, piece.deep)) / 2 * self.deal.uniform(0.85, 1.1)
                x, y = beside.x + far * math.cos(way), beside.y + far * math.sin(way)
                worth = -self.room.away.get(self.room.cell(x, y), 0) - 0.7 * math.dist((x, y), out[0][2:4])
                if (best is None or worth > best[0]) and self.free(cells(x, y, piece.wide, piece.deep, turn), at_wall=True) and self.room.cell(x, y) in self.room.high:
                    best = worth, x, y, turn
            if not best or len(self.things) >= self.most:
                break
            out.append(self.put(piece, *best[1:], role))
        return out

    def ring(self, u, v, role, many, far, start=0.0, open_side=None):
        """Things around a spot that look at it. open_side: degrees that stay open towards those who come in -> [things]"""
        out, (x, y) = [], self.frame.at(u, v)
        for n in range(many):
            way = start + 360 * n / many + (0 if self.formal else self.deal.uniform(-8, 8))
            if open_side and abs((way - self.frame.way("back") + 180) % 360 - 180) < open_side / 2:
                continue
            a, b = x - far * math.sin(math.radians(way)), y + far * math.cos(math.radians(way))
            if thing := self.stand(role, a, b, way):
                out.append(thing)
        return out

    def rows(self, role, first, last, apart, aisle=1.4, front="ahead", across=99):
        """Rows of the same thing across the room with an aisle in the middle, such as pews, coffins or shelves. first, last: how far into the room they go. aisle: meters to each
        side of the middle line. across: so many on each side at most -> [things]"""
        out, piece = [], self.piece(role, 0)
        many = int((last - first) / apart + 1e-6) + 1 if last >= first else 0
        for n in range(many) if self.left(role) >= self.most else reversed(range(many)):  # "four pews": those before the altar
            for side in (-1, 1):
                for k in range(min(across, max(0, int((self.frame.broad / 2 - aisle - 0.2) / (piece.wide + 0.15))))):
                    spot = self.frame.at((first + last) / 2 + (n - (many - 1) / 2) * apart, side * (aisle + (k + 0.5) * (piece.wide + 0.15)))
                    if thing := self.stand(role, *spot, self.facing(front), number=0):
                        out.append(thing)
        return out

    def loose(self, role, many, room=0.4, away=0.6, near=None):
        """Here and there on the floor. near: a spot (u, v) of the frame and how far from it -> [things]"""
        out, free = [], [cell for cell, far in self.room.away.items() if far >= away and cell not in self.taken and cell not in self.ways]
        if near:
            middle = self.frame.at(*near[:2])
            free = [cell for cell in free if math.dist(self.room.spot(cell), middle) < near[2]]
        for _ in range(many * 6 if free else 0):
            if len(out) < many and (thing := self.stand(role, *self.room.spot(self.deal.choice(free)), self.deal.uniform(0, 360), room)):
                out.append(thing)
        return out

    def around(self, u, v, step=0.5, far=8.0):
        """The spots around one in the frame, the nearest first, both sides of the middle line in turn: (u, v)"""
        many = int(far / step)
        some = [(u + a * step, v + b * step) for a in range(-many, many + 1) for b in range(-many, many + 1)]
        return sorted((spot for spot in some if self.room.cell(*self.frame.at(*spot)) in self.room.high), key=lambda spot: (round(math.dist(spot, (u, v)), 2), -spot[1]))

    def near(self, role, u, v, many=1, turn=None, beside=None, far=6.0, more=0.0):
        """Stands pieces at the free spots nearest to one in the frame. beside: a thing that has them at its two sides and looks the same way. more: meters around each that are
        free, too -> [things]"""
        out = []
        if beside:
            cos, sin = math.cos(math.radians(beside.turn)), math.sin(math.radians(beside.turn))
            for n in range(2 * many):
                piece = self.piece(role, 0)
                off = (-1) ** n * (beside.piece.wide / 2 + piece.wide / 2 + 0.35 + n // 2 * (piece.wide + 0.3))
                for more in (0, 0.3, 0.7, 1.2):
                    a, b = off + math.copysign(more, off), (beside.piece.deep - piece.deep) / 2
                    if len(out) < many and (thing := self.stand(role, beside.x + a * cos - b * sin, beside.y + a * sin + b * cos, beside.turn, number=0)):
                        out.append(thing)
                        break
        spots = self.around(u, v, far=far) if len(out) < many else ()
        for behind, opens in dict.fromkeys(((BEHIND.get(role, 0.0), role in OPENED), (0.0, False))):  # where nobody could stand behind it, or before it, it comes all the same
            for spot in spots:
                if len(out) >= many:
                    break
                if thing := self.stand(role, *self.frame.at(*spot), self.deal.uniform(0, 360) if turn is None else turn, more, behind=behind, opens=opens):
                    out.append(thing)
        return out

    def seat(self, thing, role="chair", side=-1, out=0.0):
        """A chair at a desk or counter that looks at it. side: -1 before its front, 1 behind it"""
        piece = self.piece(role, 0)
        far, turn = thing.piece.deep / 2 + SEATED + (piece.box[1] + piece.box[4]) / 2 + out, math.radians(thing.turn)
        x, y = thing.x - side * far * math.sin(turn), thing.y + side * far * math.cos(turn)
        those = cells(x, y, piece.wide, piece.deep * 0.7, thing.turn)
        return self.put(piece, x, y, thing.turn + (0 if side > 0 else 180), role) if those <= self.room.high.keys() and not those & self.taken and self.takes(role) else None

    def seats(self, thing, role, many):
        """Chairs or stools at a table, bar or desk that stands there already: where one sits at it, its middle first, then at the ends -> [things]"""
        out, piece, turned = [], self.piece(role, 0), thing.piece.deep > thing.piece.wide
        long, half, turn = max(thing.piece.wide, thing.piece.deep), min(thing.piece.wide, thing.piece.deep) / 2, math.radians(thing.turn + 90 * turned)
        each = max(1, int((long - 0.1) / (piece.wide + 0.25)))
        spots = [((k - (each - 1) / 2) * min(long / each, piece.wide + 0.6), side * (half + SEATED), side) for k in range(each) for side in ((-1,) if thing.role in ("bar", "counter", "desk") else (-1, 1))]
        spots = sorted(spots, key=lambda one: abs(one[0])) + [(end * (long / 2 + SEATED), 0, 0) for end in ((-1, 1) if thing.role not in ("bar", "counter", "desk") else ())]
        for a, b, side in spots:
            x, y = thing.x + a * math.cos(turn) - b * math.sin(turn), thing.y + a * math.sin(turn) + b * math.cos(turn)
            way = math.degrees(math.atan2(-(x - thing.x), y - thing.y)) if not side else math.degrees(turn) + (0 if side > 0 else 180)
            those = cells(x, y, piece.wide * 0.8, piece.deep * 0.7, way)
            if len(out) < many and self.takes(role) and those <= self.room.high.keys() and not those & (self.taken | self.ways):
                out.append(self.put(piece, x, y, way, role))
        return out

    def instead(self, role, kinds, spot, at=None):
        """Something better takes the place of a plain thing of its kind: the throne that of the chair at the head of the table. kinds: what may go for it, spot: (u, v) of
        the frame that it shall be close to, at: (x, y, turn) if it is known where exactly -> it or None"""
        better, new = self.piece(role), {id(thing) for thing in self.new}
        may = [thing for thing in self.things if thing.role in kinds and thing.piece.code != better.code and (thing.entry is not None or id(thing) in new)]
        under = lambda thing: cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn)
        for old in [None] if at else sorted(may, key=lambda thing: math.dist(self.frame.of(thing.x, thing.y), spot))[:2]:
            if old:
                back, turn = (better.deep - old.piece.deep) / 2, math.radians(old.turn)  # its front stays where that of the other one was
                at = old.x - back * math.sin(turn), old.y + back * math.cos(turn), old.turn
            its = cells(*at[:2], better.wide * 0.9, better.deep * 0.8, at[2])
            goes = [thing for thing in may if thing is old or its & under(thing)]
            others = set().union(*(under(one) for one in self.things if one not in goes and one.low < 1.2 and not one.piece.flat and math.dist((one.x, one.y), at[:2]) < 8))
            if old and math.dist(self.frame.of(*at[:2]), spot) >= max(4.0, self.frame.long * 0.45) or not its <= self.room.high.keys() or its & ((others | self.ways) - (under(old) if old else set())):
                continue  # a seat stands under the edge of its table a little
            for thing in goes:
                self.taken = self.taken - under(thing) | others
                n = self.things.index(thing)
                del self.things[n]
                if n < self.old:
                    self.old -= 1
                    self.gone.append(thing)
            return self.put(better, *at, role)
        return None

    def key(self, role, u, v, turn=None, more=0.0):
        """What a room is about: as near to this spot of the frame as there is room -> it or None"""
        return next(iter(self.surely(lambda: self.near(role, u, v, 1, turn, more=more))), None)

    def surely(self, some):
        """What a room is about comes also where it leaves only a narrow way, if there is no better spot: no council without its table. some: puts it there -> what that gives"""
        self.refused, guards = False, self.guards
        if (made := some()) or not guards or not self.refused:
            return made
        self.guards = False
        try:
            return some()
        finally:
            self.guards = guards

    def own_tables(self, chair="stool"):
        """The tables that the tileset has put into the room get two to four seats each and something to drink -> how many"""
        for x, y, high, wide, deep in self.room.tabletops():
            seat, out, many = self.piece(chair, 0), 0, 4 if self.formal else self.deal.choice((2, 3, 3, 4))
            for n, (side, way) in enumerate((((1, 0), 270), ((-1, 0), 90), ((0, 1), 0), ((0, -1), 180))):
                far = (wide if side[0] else deep) / 2 + SEATED
                a, b, turn = x + side[0] * far, y + side[1] * far, way + (0 if self.formal else self.deal.uniform(-12, 12))
                if out < many and len(self.things) < self.most - 2 and self.takes(chair) and self.free(cells(a, b, seat.wide, seat.deep * 0.8, turn)):
                    self.put(seat, a, b, turn, chair)
                    out += 1
            if out:
                self.own += 1
                near = min(self.room.high, key=lambda cell: math.dist(self.room.spot(cell), (x, y)))
                for n, role in enumerate(("candle", "cup", "bottle")[:1 + min(out, 2)]):
                    if self.left(role) < 1:
                        continue
                    piece = self.piece(role)
                    self.put(piece, x + (0, 0.22, -0.2)[n], y + (0, 0.12, 0.16)[n], self.deal.uniform(0, 360), role, high - piece.box[2], floor=self.room.high[near])
        return self.own

    def round(self, u, v, seats=4, role="round table", chair="chair", far=None, rug=None):
        """A small table with chairs around it, set for those who sit there -> it or None"""
        piece, seat, (x, y) = self.piece(role), self.piece(chair, 0), self.frame.at(u, v)
        half = max(piece.wide, piece.deep) / 2
        out, seats, asked = 2 * (half + SEATED + 0.5), min(seats, max(0, self.left(chair))), seats
        if asked and not seats or not self.takes(role) or len(self.things) + seats + 1 > self.most or not self.free(around := cells(x, y, out, out)):  # nobody needs a table without seats
            return None
        if rug:
            self.rug(u, v, rug)
        table, start = self.put(piece, x, y, self.facing("back"), role), 0 if self.formal else self.deal.uniform(0, 90)
        far = half + SEATED + (seat.box[1] + seat.box[4]) / 2
        for n in range(seats):
            way = start + 360 * n / seats + (0 if self.formal else self.deal.uniform(-10, 10))
            self.put(seat, x - far * math.sin(math.radians(way)), y + far * math.cos(math.radians(way)), way, chair)
        self.rounds.append((table, seats, start, half))
        self.taken |= around
        return table

    def rug(self, u, v, role="rug", along="ahead"):
        """Lays a rug if the floor is even there and no other one lies there. along: the way its long side runs"""
        piece, (x, y) = self.piece(role), self.frame.at(u, v)
        turn = self.frame.way(along) + (0 if piece.deep >= piece.wide else 90)
        those = cells(x, y, piece.wide - 0.3, piece.deep - 0.3, turn)
        if self.left(role) > 0 and those <= self.room.high.keys() and self.level(those) and not those & self.rugs:
            return self.put(piece, x, y, turn, role)

    def on(self, thing, role, a=0.0, b=0.0, turn=None, number=None):
        """Puts something on top of a thing, a meters along its long side and b across it -> it or None"""
        piece, (high, box) = self.piece(role, number), thing.piece.top or (thing.piece.high, thing.piece.box[:2] + thing.piece.box[3:5])
        if thing.piece.deep > thing.piece.wide:
            a, b = -b, a
        cos, sin = math.cos(math.radians(thing.turn)), math.sin(math.radians(thing.turn))
        if self.takes(role):
            return self.put(piece, thing.x + a * cos - b * sin, thing.y + a * sin + b * cos, self.deal.uniform(0, 360) if turn is None else turn, role, high - piece.box[2], floor=thing.floor)

    def fits_table(self, u, v, role="long table"):
        """Whether there is room for one that runs ahead, with seats on both sides, or it stands there already"""
        piece, (x, y) = self.piece(role, 0), self.frame.at(u, v)
        if any(thing.role == role and math.dist((x, y), (thing.x, thing.y)) < 0.1 for thing in self.things):
            return True
        return self.free(cells(x, y, 2 * (min(piece.wide, piece.deep) / 2 + SEATED + 0.55), max(piece.wide, piece.deep) - 0.5, degrees(self.frame.ahead)))

    def table(self, u, v, along="ahead", role="long table", chair="chair", sides=(1, -1), ends=(), head=None, setting=True, rug=None, guests=None):
        """A table with chairs that look at it and what is on it. u, v: of its middle in the frame. sides: 1 the one to the right of the way it runs, -1 the other one.
        ends: 1 the far end, -1 the near one. head: who sits in the middle of the first side has this instead of a chair. guests: so many seats and no more, opposite of each other
        in its middle, and at its ends if the sides are full -> it with its seats, or None if there is no room"""
        piece, (x, y) = self.piece(role), self.frame.at(u, v)
        long, half = max(piece.wide, piece.deep), min(piece.wide, piece.deep) / 2
        ahead = {"ahead": self.frame.ahead, "right": self.frame.right}[along]
        right, turn = (ahead[1], -ahead[0]), (degrees(ahead) + (0 if piece.deep > piece.wide else 90)) % 360
        seat = self.piece(chair)
        pitch = seat.wide + 0.05 if seat.wide > 1.2 else max(0.95, seat.wide + (0.3 if self.formal else 0.2))
        many = max(1, int((long + (0.7 if seat.wide > 1.2 else -0.1)) / pitch))
        few = (left := max(0, self.left(chair))) < (many * len(sides) + len(ends) if guests is None else guests)
        if few and not left and not head or not self.takes(role):  # nobody needs a table without seats
            return None
        guests = left if few else guests
        if guests is not None:
            ends = (1, -1)[:max(0, guests - many * len(sides))]
        out, middle = half + SEATED + 0.55, sum(sides) / 2 * (SEATED + 0.55) / 2  # the seats need room, too
        around = cells(x + right[0] * middle, y + right[1] * middle, 2 * out - abs(middle) * 2, long - 0.5 + 1.6 * len(ends), degrees(ahead))  # another one may stand end to end with it
        its = many if guests is None else min(many, -(-guests // len(sides)))
        far, wide = half + SEATED + (seat.box[1] + seat.box[4]) / 2, (its - 1) / 2 * min(long / max(1, its), pitch + 0.25)
        corners = [(x + a * ahead[0] + side * far * right[0], y + a * ahead[1] + side * far * right[1]) for side in sides for a in (-wide, wide)] if its else []
        close = any(math.dist(spot, (thing.x, thing.y)) < ELBOWS for thing in self.things if thing.role in furniture.SEATS for spot in corners)  # two that stand past each other: their last seats would be back to back
        if len(self.things) >= self.most - 12 or not self.free(around) or close:
            return None
        if rug:
            self.rug(u, v, rug, along)
        table, seats = self.put(piece, x, y, turn, role), []
        for n, side in enumerate(sides):
            its = many if guests is None else min(many, (guests + len(sides) - 1 - n) // len(sides))
            spots = [(k - (its - 1) / 2) * min(long / its, pitch + 0.25) for k in range(its)]
            if head and not n:  # the one in the middle needs more room
                wide = self.piece(head).wide / 2 + seat.wide / 2 + 0.25
                spots = [0.0] + [sign * (wide + k * pitch) for k in range(20) for sign in (1, -1) if wide + k * pitch + seat.wide / 2 <= long / 2 + 0.1]
            for k, a in enumerate(spots):
                seats.append((self.sit(head if head and not n and not k else chair, x, y, ahead, right, a, side * half, side), a, side))
        for end in ends:
            seats.append((self.sit(chair, x, y, right, ahead, 0, end * long / 2, end), end, 0))
        if setting:
            self.tables.append((table, long, half, seats))
        self.taken |= around
        return table, [thing for thing, *_ in seats]

    def sit(self, role, x, y, along, across, a, b, side):
        """A chair at a table that looks at it: a meters along it, its edge b meters across"""
        piece = self.piece(role, 0 if self.formal else None)
        b += side * (SEATED + (piece.box[1] + piece.box[4]) / 2)
        jitter = 0 if self.formal else self.deal.uniform(-9, 9)
        return self.put(piece, x + a * along[0] + b * across[0], y + a * along[1] + b * across[1], degrees(tuple(side * v for v in across)) + jitter, role)

    def set(self, table, long, half, seats, room):
        """Candles, food and flowers along its middle, plates and cups for those who sit there. room: for how many things"""
        line = ("candle", "food", "bottle", "food") if not self.formal else ("flowers", "candle", "food", "bottle", "candle")
        many = max(1, min(round((long - 0.6) / 0.9), room // 3))
        apart = min(1.6, (long - 0.8) / max(1, many - 1))
        for n in range(many):
            step = int(abs(n - (many - 1) / 2) + 0.01)
            self.on(table, line[step % len(line)], (n - (many - 1) / 2) * apart, 0 if self.formal else self.deal.uniform(-0.12, 0.12), number=step)
        places = []
        for thing, a, side in seats:
            those = max(1, int(thing.piece.wide / 0.9)) if side else 0  # a bench has several
            places += [(a + ((k + 0.5) / those - 0.5) * thing.piece.wide * (those > 1), side) for k in range(those)]
        places = sorted((one for one in places if abs(one[0]) < long / 2 - 0.15), key=lambda one: (one[1], one[0]))
        those = min(len(places), max(0, (room - many) // 2))
        for n in range(those):
            a, side = places[int((n + 0.5) * len(places) / those)]
            self.on(table, "plate", a, -side * (half - 0.27), number=n)
            self.on(table, "cup", a + 0.27, -side * (half - 0.4), number=n)

    def finish(self):
        """The small things at last, shared out among the tables"""
        for n, one in enumerate(self.tables):
            self.set(*one, (self.most - len(self.things)) // (len(self.tables) - n))
        for table, seats, start, half in self.rounds:
            if len(self.things) + 2 <= self.most:
                self.on(table, "candle" if self.formal else self.deal.choice(("candle", "bottle", "candle")))
            for n in range(seats):
                way = math.radians(start + 360 * n / seats - table.turn)
                if len(self.things) + 2 <= self.most and (self.formal or self.deal.random() < 0.7):
                    a, b = -(half - 0.35) * math.sin(way), (half - 0.35) * math.cos(way)
                    self.on(table, "cup", *((b, -a) if table.piece.deep > table.piece.wide else (a, b)), number=n)
        self.tables, self.rounds = [], []
