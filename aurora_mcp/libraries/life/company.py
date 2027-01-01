"""Where people belong in a room or outside, as it stands: the king on his throne, guests on the chairs of the table, guards on both sides of the door, the jester where everybody sees him.
Nobody stands in a doorway, in the way of one, in a thing or in somebody else, and two never share a seat. They keep a natural distance unless a crowd was asked for."""
import collections
import functools
import itertools
import math
import random
import re
from typing import NamedTuple

import cages
import doing
import furniture
import leftright
import ontop
import openair
import riding
import roomsense
import space
import walk
import whereto
from arrange import Layout, Thing, cells
from jobs import names_of, spot_of
from module_check import load_gff
from space import STEP, TILE, degrees

GAP, TALK, CLOSE = 2.6, 1.5, 1.0  # meters between two people: usually, in a talk, in a crowd
NARROW, BACK = 0.65, 0.5  # meters on a stage: between two people at least, and from its front edge
BODY = 0.3  # as far as somebody reaches to each side
SOFT = ("chair", "stool", "armchair", "throne", "bench", "pew", "couch", "footstool")  # what one sits on
WIDE_SEAT = 0.8  # meters of a bench for each of them
MOST_STOPS = 8  # houses that a guard passes on the way through a village
DOOR = r"(?:door|gate|entrance|doorway|gateway|exit)s?"
HOUSE = r"inn|tavern|kitchen|smithy"  # in a street these are a building, and in a hall what stands in such a room
SAME = {"fire": ("fireplace", "campfire", "brazier", "stove"), "hearth": ("fireplace", "campfire", "stove"), "forge": ("forge", "anvil"), "anvil": ("anvil", "forge"), "smithy": ("forge", "anvil"), "table": ("long table", "table", "round table", "side table", "desk"),
        "bed": ("bed", "large bed", "bunk", "bedroll"), "bedroom": ("large bed", "bed", "bunk"), "seat": SOFT, "chair": ("chair", "armchair", "stool"), "throne": ("throne",), "bar": ("bar", "counter"), "counter": ("counter", "bar"), "tavern": ("bar", "round table", "table"),
        "inn": ("bar", "round table", "table"), "stall": ("market stall", "counter", "side table", "table"), "kitchen": ("stove", "cauldron", "campfire"), "stove": ("stove", "cauldron", "campfire", "fireplace"), "altar": ("altar", "lectern"), "cell": ("cage",), "well": ("fountain",), "stage": ("round rug", "rug")}
NIGHTLY = {"sleep": ("large bed", "bed", "bunk", "bedroll")}  # where one does it, if nothing is said
AT = {"couple": ("altar", "lectern"), "witness": ("altar", "lectern"), "cook": ("stove", "cauldron", "campfire", "fireplace", "table", "side table"), "smith": ("anvil", "forge"), "priest": ("altar", "lectern"), "worshipper": ("altar", "statue", "great statue"), "innkeeper": ("bar", "counter"), "merchant": ("market stall", "counter", "bar", "side table", "crate"),
      "scholar": ("lectern", "bookcase", "desk"), "pet": ("fireplace", "campfire", "brazier"), "bard": ("fireplace", "harp"), "prisoner": ("cage",), "farmer": ("trough", "hay", "sacks", "crate", "barrel")}
WORKPLACES = ("alchemy", "anvil", "forge", "loom", "stove", "cauldron", "desk", "lectern", "bookcase", "telescope")  # where somebody works of whom no trade is said: a gnome in the laboratory
BEHIND = ("innkeeper", "merchant")  # they look over it at whoever comes in
UNDER = ("under", "underneath", "beneath")
OPEN_BELOW = re.compile(r"\b(?:arch|archway|gate|canopy|awning|pavilion|gazebo|baldachin|bower|sun ?(?:shade|sail|roof))\b", re.I)  # there is room for somebody right below it
AROUND = ("campfire", "cauldron", "fountain", "statue", "great statue", "brazier", "anvil", "round table", "harp")  # these have no front that counts


class Someone(NamedTuple):
    """Somebody who needs a place"""
    trade: str
    act: object = None  # a doing.Act, its .how and .what say where, if it was said
    many: int = 1
    title: str = ""
    huddle: bool = False
    talks: bool = False
    spot: tuple | None = None  # (x, y) in meters, if that was said: it counts as it is. A third number is how they are turned, for whoever stays where they stand
    low: bool = False  # sits on the ground where no seat is: a beggar, or villagers around a fire
    leaves: str = ""  # why they can't be put on a stage, "he goes away at night": nobody gets down from it
    abreast: tuple = (0, 1)  # the number among so many who stand before the same: bride and groom are side by side
    row: bool = False  # all of them on one line
    circle: str = ""  # "half" or "whole": all of them around what they stand at
    beast: bool = False  # an animal: no chair is for it, it sits where it is
    rides: bool = False  # on a horse, which is longer than whoever sits on it is wide


class Seat(NamedTuple):
    x: float
    y: float
    turn: float  # the way one looks who sits there, in degrees counterclockwise from north
    thing: object = None  # the Thing it is, None for one that belongs to a tile
    number: int | None = None  # of the thing in the Placeable List
    whole: bool = False  # the thing itself can be sat on: one place, and its front is where the game takes it to be
    role: str = ""


class Place(NamedTuple):
    x: float  # where somebody stands at first
    y: float
    turn: float  # degrees counterclockwise from north
    seat: Seat | None = None
    at: str = ""  # in words: "at the door"
    stations: tuple = ()  # ((x, y, turn), ...) of a patrol
    bed: tuple = ()  # (x, y, turn, meters up) of whoever lies in one
    low: bool = False  # sits on the ground
    up: float = 0.0  # meters above it: on a stage
    cage: tuple = ()  # of whoever is in one that stands there closed, see cages.py


class Target(NamedTuple):
    """Something people can stand at"""
    x: float
    y: float
    turn: float | None = None  # as of a Thing: 0 looks to the south. None: it has no front
    wide: float = 0.6
    deep: float = 0.6
    name: str = ""
    kind: str = "thing"  # or "door", "wall", "corner", "side", "middle", "end", "somebody", "room", "between", "stage"
    thing: object = None


def toward(x, y, to_x, to_y):
    return degrees((to_x - x, to_y - y)) if math.dist((x, y), (to_x, to_y)) > 0.05 else 0.0


LONG_ENOUGH = 1.5  # meters of a slab on which somebody lies: feet may hang over its edge
FEET, CROWN = 0.6, 1.35  # meters from where somebody stands to their feet and to the top of their head, once they lie on their back (deadbck). Measured at the game's own bodies, the tallest of them


def is_bed(words):
    return bool(re.search(r"\b(?:bed|bunk|bedroll|cot)s?$", words))


def lying(piece):
    """Where somebody lies in a bed that looks to the south -> (meters to the right of its spot, meters behind it, meters up). They fall on their back, the head to the pillow, and all of them has to be on it: not every
    bed has its spot in its middle, and in a short one there is just room enough. A narrow board is its end and no pillow"""
    flat = [box for high, box in piece.tops if 0.2 < high < 1.2 and box[2] - box[0] > piece.wide / 2 and box[3] - box[1] > 0.25] or [(piece.box[0], piece.box[1], piece.box[3], piece.box[4])]
    left, low, right, high = min(box[0] for box in flat), min(box[1] for box in flat), max(box[2] for box in flat), max(box[3] for box in flat)
    along = max(high - CROWN, low + FEET) if high - low > CROWN else (low + high) / 2 + (CROWN - FEET) / 2
    return (left + right) / 2, along, max((up for up, box in piece.tops if 0.2 < up < 1.0 and (box[2] - box[0]) * (box[3] - box[1]) > 0.6), default=0.0)


def upon(piece):
    """Where somebody lies on an altar, a table or a slab that looks to the south -> (meters to the right of its spot, meters behind it, meters up, degrees that their feet point to, from north). None: nobody
    has room on it. They lie along its longer side, in the middle of it"""
    flat = [(high, box, (box[2] - box[0]) * (box[3] - box[1])) for high, box in piece.tops if 0.3 < high < 1.6]
    if not flat:
        return None
    main = max(flat, key=lambda one: one[2])[0]
    those = [(high, box) for high, box, _ in flat if abs(high - main) < 0.15]  # an old altar is broken into pieces, each a little higher or lower than the next
    left, low, right, high = min(box[0] for _, box in those), min(box[1] for _, box in those), max(box[2] for _, box in those), max(box[3] for _, box in those)
    wide, deep = right - left, high - low
    if max(wide, deep) < LONG_ENOUGH or min(wide, deep) < 0.4:
        return None
    x, y, up, half = (left + right) / 2, (low + high) / 2, max(high for high, _ in those), (CROWN - FEET) / 2  # so far from where they stand is the middle of a body
    return (x - half, y, up, 90) if wide >= deep else (x, y - half, up, 180)


def there(git_data, ground, store):
    """What stands in an area: ([(number in the Placeable List, Thing)], [(x, y)] of its people, the names of all: [(name, x, y)])"""
    root, things, named = load_gff(git_data)[0], [], []
    for n, entry in enumerate(root.get("Placeable List", ())):
        x, y, z = (float(entry.get(axis, 0)) for axis in "XYZ")
        if found := store.standing(entry):
            things.append((n, Thing.placed(*found, x, y, z, math.degrees(float(entry.get("Bearing", 0))), z if (floor := ground.up(x, y)) is None or floor > z else floor)))
    for key in ("Placeable List", "Creature List", "Door List", "StoreList", "WaypointList"):
        for entry in root.get(key, ()):
            named += [(name, *spot_of(entry)) for name in dict.fromkeys((str(entry.get("Tag", "")), *names_of(entry))) if name]
    return things, [spot_of(entry) for entry in root.get("Creature List", ())], named


def as_used(things):
    """The same Things, but a table with goods or kegs behind it is a bar or a counter: the game has none of its own, so a file doesn't tell"""
    out = []
    for thing in things:
        if thing.role in ("long table", "table", "side table", "desk") and (furniture.serves(thing.piece.code, "bar") or furniture.serves(thing.piece.code, "counter")):
            turn, behind = math.radians(thing.turn), set()
            for other in things:
                a, b = other.x - thing.x, other.y - thing.y
                along, back = a * math.cos(turn) + b * math.sin(turn), b * math.cos(turn) - a * math.sin(turn)
                if abs(along) < thing.piece.wide / 2 + 0.6 and thing.piece.deep / 2 < back < thing.piece.deep / 2 + (1.0 if other.role in SOFT else 2.8):
                    behind.add(other.role)
            if not behind & set(SOFT) and (found := behind & {"keg", "barrel", "barrels", "sideboard", "bookcase", "chest", "crate"}):
                thing = thing._replace(role="bar" if "keg" in found or "barrel" in found else "counter")
        out.append(thing)
    return out


def stages_in(git_data, rows, store):
    """-> [(its Thing, the ground within its edge)] of the stages on which somebody can stand. rows: as there() gives them"""
    listed = load_gff(git_data)[0].get("Placeable List", ())
    return [(thing, box) for n, thing in rows if thing.piece.tops and thing.piece.scale == 1 and (box := walk.stage(walk.model_of(listed[n], store.haks), tuple(store.haks)))]


def stage_below(stages, x, y):
    """The one of these stages on which somebody at this spot stands, or None"""
    for thing, (left, low, right, high) in stages:
        (a, b), turn = ontop.middle(thing.piece.box), math.radians(thing.turn)
        across, deep = (x - thing.x) * math.cos(turn) + (y - thing.y) * math.sin(turn) + a, (y - thing.y) * math.cos(turn) - (x - thing.x) * math.sin(turn) + b
        if left < across < right and low < deep < high:
            return thing, (left, low, right, high)
    return None


def boards_at(stages, x, y):
    """How many meters above the ground somebody stands there: 0 beside all stages"""
    stage = stage_below(stages, x, y)
    return round(stage[0].up + stage[0].piece.tops[0][0], 2) if stage else 0.0


class Company:
    """One room, or a part of the outside, and who comes there. git_data: the area as it stands, tiles: those of the room, doors: [(x, y)] of the area's doors, first: a spot people come from,
    apart: numbers in its Creature List that don't count, for they get a new place, halls: {number of a room of the area: its middle}, where somebody may walk to"""
    def __init__(self, ground, git_data, store, tiles, doors=(), first=None, apart=(), taken=(), inside=True, shore=(), gate=None, buildings=(), halls=None, woods=(), roads=((), ())):
        self.ground, self.notes, self.inside, self.shore, self.woods, self.roads, self.gate, self.halls = ground, [], inside, shore, woods, roads, gate, halls or {}  # gate: (x, y, the way in) where one walks into a place outdoors
        self.rows, people, self.named = there(git_data, ground, store)
        self.buildings = tuple(buildings)
        self.named += [one[:3] for one in buildings]
        self.wide = {(round(x, 1), round(y, 1)): wide for _, x, y, wide in buildings}
        room = space.Room(space.Space(ground), tiles, doors, first)
        if not room.high:
            raise ValueError("Nobody can stand there: it has no free floor. Nothing was changed.")
        if not inside:  # out there the floor goes on at every edge, and that is no way in
            openair.opened(room, doors)
        room.doors.sort(key=lambda door: min((math.dist(door[:2], spot) for spot in doors), default=0) // 12)  # first a way out with a door in it or near it, then those to other rooms
        self.people = [spot for n, spot in enumerate(people) if n not in apart]
        near = [(n, thing) for n, thing in self.rows if cells(thing.x, thing.y, thing.piece.wide + 1, thing.piece.deep + 1, thing.turn) & room.high.keys()]
        self.layout = Layout(room, "plain", random.Random(1), store, [thing for _, thing in near], ())
        self.sky = None if inside else openair.Scene(self.layout, openair.names_in(load_gff(git_data)[0]))
        self.room, self.frame, self.things = room, self.layout.frame, list(zip([n for n, _ in near], as_used([thing for _, thing in near])))
        self.seats, self.used, self.rulers, self.mates = self.all_seats(), [], [], {}  # mates: {who: the seats of those who came with them}, used: the seats that are taken, rulers: [(x, y, turn)] whom others look at
        for x, y in taken:
            self.used += [seat for seat in self.seats if math.dist((seat.x, seat.y), (x, y)) < 0.4]
            self.used += [Seat(thing.x, thing.y, 0, thing) for _, thing in self.things if thing.role in SAME["bed"] and math.dist((thing.x, thing.y), (x, y)) < thing.piece.deep / 2]
        self.lines = {}  # {title: the spots of those who stand in a row}
        self.placed = []  # [(x, y, the group it belongs to or None)]
        self.rides, self.riders = False, []  # whether the one who gets a place now sits on a horse, and where the riders are
        self.rounds = {}  # {id of a Someone: the stations of their patrol}
        self.bends = {}  # {id of a Someone: the spot by the road where the first of them went}
        self.stages = stages_in(git_data, self.rows, store)
        self.doorways = set()
        for x, y, way in room.doors:
            self.doorways |= cells(x + way[0] * 1.3, y + way[1] * 1.3, *((2.6, 2.4) if way[0] else (2.4, 2.6)))

    # ---- seats ---------------------------------------------------------------------------------
    def all_seats(self):
        out = []
        for n, thing in self.things:
            if thing.role not in SOFT or thing.up > 0.3:
                continue
            piece, turn, look = thing.piece, math.radians(thing.turn), (thing.turn + 180) % 360
            high = next((box for up, box in piece.tops if space.SEAT[0] - 0.05 <= up <= space.SEAT[1] + 0.05), None)
            wide = high[2] - high[0] if high else piece.wide
            many = max(1, int(wide / WIDE_SEAT + 0.15)) if wide > 1.25 else 1
            if many == 1:
                out.append(Seat(thing.x, thing.y, look, thing, n, piece.turn == 0, thing.role))
            for k in range(many) if many > 1 else ():
                along = ((k + 0.5) / many - 0.5) * wide
                out.append(Seat(thing.x + along * math.cos(turn), thing.y + along * math.sin(turn), look, thing, n, False, thing.role))
        out += [Seat(x, y, way, None, None, False, "chair") for x, y, _, way in self.room.space.seats(self.room.tiles)]
        return out

    def table_of(self, seat):
        """The table that one looks at from a seat, or None"""
        way = space.looking(seat.turn)
        tables = [thing for _, thing in self.things if thing.role in furniture.AT_IT and self.gap_to(thing, seat.x + 0.6 * way[0], seat.y + 0.6 * way[1]) < 0.45]
        return min(tables, key=lambda thing: self.gap_to(thing, seat.x, seat.y), default=None)

    @staticmethod
    def gap_to(thing, x, y):
        """Meters from the edge of a thing"""
        turn = math.radians(thing.turn)
        a, b = (x - thing.x) * math.cos(turn) + (y - thing.y) * math.sin(turn), (y - thing.y) * math.cos(turn) - (x - thing.x) * math.sin(turn)
        return math.hypot(max(0, abs(a) - thing.piece.wide / 2), max(0, abs(b) - thing.piece.deep / 2))

    def seat_for(self, one, goal):
        """The best free seat, or None. goal: the Target that was named, or None"""
        free = [seat for seat in self.seats if seat not in self.used and all(math.dist((seat.x, seat.y), other) > 0.5 for other in self.people)]
        if goal and goal.thing is not None and goal.thing.role in SOFT:
            free = [seat for seat in free if seat.thing is not None and seat.thing.role == goal.thing.role] or free
        elif goal and goal.kind == "side":
            u, v = self.frame.of(goal.x, goal.y)
            free = [seat for seat in free if self.frame.of(seat.x, seat.y)[1] * v > 0 and abs(self.frame.of(seat.x, seat.y)[1]) > self.frame.broad * leftright.ASIDE] or free
        elif goal:
            free = [seat for seat in free if math.dist((seat.x, seat.y), (goal.x, goal.y)) < max(goal.wide, goal.deep) / 2 + (4 if goal.kind == "somebody" else 2)] or free
        rules = one.trade in ("ruler", "consort")
        said_throne = goal and goal.thing is not None and goal.thing.role == "throne"
        if not rules and not said_throne:  # nobody else takes the throne
            free = [seat for seat in free if seat.role != "throne"]
        if not free:
            return None
        head = self.rulers[0][:2] if self.rulers else self.frame.at(self.frame.long)
        has_table = {id(seat): self.table_of(seat) is not None for seat in free}

        def worth(seat):
            u, v = self.frame.of(seat.x, seat.y)
            far = math.dist((seat.x, seat.y), head)
            if one.trade == "ruler" or rules and not self.rulers:
                return ("throne", "armchair").index(seat.role) if seat.role in ("throne", "armchair") else 2 + (not has_table[id(seat)]), -round(u, 1), abs(v)
            if rules:
                return 0 if far < 2.6 else 1, seat.role not in ("throne", "armchair"), far
            if one.act and one.act.how == doing.APART and not goal:  # "sits alone in the corner": nobody near, and far from the middle
                near = min((math.dist((seat.x, seat.y), other[:2]) for other in (*self.placed, *self.people, *self.used)), default=9)
                table = self.table_of(seat)  # the seats of a tile have their table in the tile, and at the bar nobody is alone
                return bool(table and table.role == "bar") or not table and seat.thing is not None, -min(round(near / 2), 3), -round(math.dist((seat.x, seat.y), self.frame.middle), 1), abs(v)
            if goal and not goal.thing:
                far = math.dist((seat.x, seat.y), (goal.x, goal.y))
            if mates := self.mates.get(one.title) if one.talks or one.huddle else None:  # they talk, so they sit together, and rather across the table than in one row
                x, y = (sum(other[i] for other in mates) / len(mates) for i in (0, 1))
                return not has_table[id(seat)], round(math.dist((seat.x, seat.y), (x, y)) + (0.8 if any(abs(seat.turn - other.turn) < 1 for other in mates) else 0), 1), abs(v)
            alone = one.many > 1 and one.talks and sum(math.dist((seat.x, seat.y), (other.x, other.y)) < 3.3 for other in free) < min(one.many, 6)  # not all of them fit at that table
            beside = sum(math.dist((seat.x, seat.y), (other.x, other.y)) < 0.95 and not one.huddle for other in self.used)
            return not has_table[id(seat)], alone, beside, round(far + (0 if one.talks or one.huddle else 0.4 * abs(v))), abs(v)
        return min(free, key=worth)

    def table_for(self, one, goals, title, n):
        """The table where the next of several sits: one with a seat for each of them if there is one, or else the one with the most, and then those beside it. None if all seats are taken"""
        def free(table):
            return [seat for seat in self.seats if all(math.dist(seat[:2], other[:2]) > 0.62 for other in self.used) and all(math.dist(seat[:2], other) > 0.5 for other in self.people) and math.dist(seat[:2], table[:2]) < max(table.wide, table.deep) / 2 + 1.2]
        if (key := (id(one), "tables")) not in self.bends:
            beside = lambda table: min((math.dist(table[:2], other[:2]) for other in goals if other is not table and free(other)), default=0)
            first = min(goals, key=lambda table: (-min(one.many, len(free(table))), beside(table) if len(free(table)) < one.many else 0))
            self.bends[key] = sorted(goals, key=lambda table: math.dist(table[:2], first[:2]))
            if (one.huddle or one.talks or not one.act.what.endswith("s")) and 0 < (room := len(free(first))) < one.many:
                self.note(f"no table has a free seat for all {one.many} of {title}: {room} sit at one and the others beside it. furnish(area, 'a long table with {one.many} chairs') brings one")
        return next((table for table in self.bends[key] if free(table)), None)

    def sits_far(self, seat, goal, act):
        """Whether that seat is nowhere near the thing or the person it was named beside: the ground there is better. A table has its own chairs, and who sits "in the hall" may sit anywhere"""
        if not goal or goal.kind not in ("thing", "somebody") or act.how in ("on", "in", "upon") or goal.thing is not None and (goal.thing.role in furniture.AT_IT or goal.thing.role in SOFT):
            return False
        return math.dist((seat.x, seat.y), (goal.x, goal.y)) > max(goal.wide, goal.deep) / 2 + 4

    # ---- what was named --------------------------------------------------------------------------
    def door_targets(self):
        return [Target(x, y, (degrees(way) + 180) % 360, 2.4, 0.3, "the door", "door") for x, y, way in self.room.doors]

    def thing_targets(self, roles, name=""):
        out = [Target(thing.x, thing.y, None if thing.role in AROUND else thing.turn, thing.piece.wide, thing.piece.deep, name or f"the {thing.role}", "thing", thing) for role in roles for _, thing in self.things if thing.role == role and thing.up < 0.5]
        return out

    def tables_of_the_floor(self, name):
        """The tables of the inns of a tileset belong to its floor, so no thing is there. But two seats or more look at one spot -> [Target], first where most seats are free"""
        spots = []
        for seat in self.seats:
            way = space.looking(seat.turn)
            x, y = seat.x + 0.9 * way[0], seat.y + 0.9 * way[1]
            if not any(self.gap_to(thing, x, y) < 0.6 for _, thing in self.things if thing.role not in SOFT and thing.up < 0.5):  # they look at a bar, or into a fire, and not at the candle on their table
                spot = next((spot for spot in spots if any(math.dist(other, (x, y)) < 1.3 for other in spot[0])), None)  # a long table with two on each side is one
                spot = spot or spots.append(([], [])) or spots[-1]
                spot[0].append((x, y))
                spot[1].append(seat)
        tables = sorted((seats for _, seats in spots if len(seats) > 1), key=lambda seats: -sum(seat not in self.used for seat in seats))
        middle = lambda seats, axis: sum(getattr(seat, axis) for seat in seats) / len(seats)
        ahead = lambda seats, n: sum(0.9 * space.looking(seat.turn)[n] for seat in seats) / len(seats)
        return [Target(middle(seats, "x") + ahead(seats, 0), middle(seats, "y") + ahead(seats, 1), None, 1.4, 1.4, name, "somebody") for seats in tables]

    def named_target(self, words, titles=()):
        """-> [Target] that these words mean, the best first; [] if nothing like it is there. titles: [(what somebody is called, x, y, turn)] of those who are placed already"""
        said = doing.shorter(words)
        one = re.sub(r"(?<=[^s])s$", "", said)
        f = self.frame
        if there := [self.halls[n] for n in roomsense.numbers(said) if n in self.halls]:
            return [Target(x, y, None, name=said, kind="room") for x, y in there]
        if self.shore and doing.shore(said, self.named):
            return [Target(x, y, None, name="the water", kind="water") for x, y in self.shore if self.near(x, y, 5)]
        if self.woods and doing.wooded(said, self.named):
            return [Target(x, y, None, name="the edge of the trees", kind="wood") for x, y in self.woods if self.near(x, y, 5)]
        if self.roads[0] and doing.by_a_road(said, self.named):
            return [Target(x, y, way, name=f"the {said}", kind="road") for x, y, way in self.roads[0] if self.near(x, y, 3)]
        if re.fullmatch(DOOR, said) or re.search(r"\b(?:door|gate)s?$", said):
            out = [] if self.gate is None or re.search("door", said) else [Target(*self.gate[:2], (degrees(self.gate[2]) + 180) % 360, 2.4, 0.3, "the way in", "door")]  # the gate of a village is no house door
            if own := [(x, y) for word, x, y, _ in self.buildings if word == said and "gate" in said and self.near_floor(x, y)]:  # it stands there as a building, and its door is the gate
                out = sorted((door for door in self.door_targets() if min(math.dist(door[:2], spot) for spot in own) < 5), key=lambda door: math.dist(door[:2], own[0])) or [Target(*own[0], None, 3.0, 3.0, f"the {said}")]
                return [goal._replace(name=f"the {said}") for goal in out]
            leaves = [(x, y) for word, x, y, _ in self.buildings if word == "exit"] if self.inside and one == "exit" else []
            return out + sorted(self.door_targets(), key=lambda door: min((math.dist(door[:2], spot) for spot in leaves), default=0) > 3)
        if one == "wall":
            return [Target(*f.at(f.long / 2), None, name="the wall", kind="wall")]
        side = leftright.corner_named(said)
        if one == "corner" or side:
            out = [Target(*f.at(u, v), None, name="the corner", kind="corner") for u, v in ((f.long, -f.broad / 2), (f.long, f.broad / 2), (0, -f.broad / 2), (0, f.broad / 2))]
            return [goal._replace(name=f"the {side} corner") for goal in out if leftright.on_side(self.room, (), side)(*goal[:2])] if side else out
        if row := re.search(r"\b(?P<which>last|back|rear|first|front)\s+rows?\b", said):  # of seats: the last one is farthest from what all of them look at
            seats = self.thing_targets(("pew", "bench", "chair", "stool"))
            ahead = lambda seat: seat.x * math.sin(math.radians(seat.turn or 0)) - seat.y * math.cos(math.radians(seat.turn or 0))
            if seats := [seat for seat in seats if seat.thing.role == max((one.thing.role for one in seats), key=[one.thing.role for one in seats].count)]:
                edge = (max if row["which"] in ("first", "front") else min)(map(ahead, seats))
                return [seat._replace(name=f"the {row['which']} row") for seat in seats if abs(ahead(seat) - edge) < 0.6]
        if side := leftright.side_named(said):  # the doors of the room are in the order in which one comes in
            return [Target(*leftright.spot(self.room, (), side), None, name=f"the {side}", kind="side")]
        if re.search(r"\b(?:stage|platform|podium|dais)$", one) and (found := self.by_name(said) or self.by_name(one.split()[-1]) or self.by_name("stage")):  # one that was made stands somewhere, any other is just the open middle
            return [goal._replace(kind="stage") for goal in found]
        if re.search(r"middle|cent(?:er|re)|floor|ground|dance|hall$|room$|stage|courtyard|square", said) and not self.thing_targets(SAME.get(one, ())):
            return [Target(*self.open_spot(), None, name="the middle", kind="middle")]
        if one in ("head", "end"):
            return [Target(*f.at(f.long), None, name="the end of the room", kind="end")]
        houses = not self.inside and re.fullmatch(HOUSE, one)  # "near the inn" is at its door, and not at the table of the smith
        if houses and (found := self.by_name(said)):
            return found
        roles = () if houses and one != "smithy" else SAME.get(one) or next(((role, *furniture.ALIKE.get(role, ())) for role, known in sorted(furniture.CALLED.items(), key=lambda row: -len(row[1])) if re.fullmatch(known, said)), ())
        if one not in roles and not any(whereto.fits(said, name) for name, *_ in self.named[:len(self.named) - len(self.buildings)]) and (there := [Target(x, y, None, wide, wide, f"the {said}") for word, x, y, wide in self.buildings if word == said and self.near_floor(x, y)]):
            return there  # outside the inn is a house, and not the table that an inn would have
        if one == "stall" and (made := self.by_name(said)):  # "Bread Stall": the baker went to one that is painted on the market of the tileset
            return made
        if found := self.thing_targets(roles, f"the {said}") or ("table" in roles and self.tables_of_the_floor(f"the {said}")):
            return found
        for name, x, y, turn in titles:
            if whereto.fits(said, name) or one in str(name).lower().split():
                return [Target(x, y, (turn + 180) % 360, 0.7, 0.7, f"the {said}", "somebody")]
        if trade := doing.trade_of(said):
            for name, x, y, turn in titles:
                if doing.trade_of(name) == trade:
                    return [Target(x, y, (turn + 180) % 360, 0.7, 0.7, f"the {said}", "somebody")]
        return self.by_name(said) or self.without_its_first_word(said, titles)

    def by_name(self, said):
        """-> [Target] of the things and buildings with such a name"""
        thing_at = {(round(float(thing.x), 1), round(float(thing.y), 1)): thing for _, thing in self.things}
        inside = [(name, x, y) for name, x, y in self.named if whereto.fits(said, name) and self.near_floor(x, y)]
        out = [Target(x, y, None, *((thing.piece.wide, thing.piece.deep) if (thing := thing_at.get((round(x, 1), round(y, 1)))) else (self.wide.get((round(x, 1), round(y, 1)), 0.9),) * 2), f"the {said}") for name, x, y in inside]
        if not doing.IS_KEYED.search(said) and not cages.FOLD.search(said):
            return out
        near = lambda goal: min((thing for _, thing in self.things if math.dist(goal[:2], (thing.x, thing.y)) < 0.3), key=lambda thing: math.dist(goal[:2], (thing.x, thing.y)), default=None)
        return [Target(thing.x, thing.y, thing.turn, thing.piece.wide, thing.piece.deep, goal.name, thing=thing) if (thing := near(goal)) else goal for goal in out]  # one plays before its keys, and not at its side. And a pen has an inside

    def farther_off(self, words):
        """-> [Target] of the buildings with such a name in other parts of a village, each at a free spot before it. Nobody else is sent so far, but a patrol goes there as it goes to another room"""
        said = doing.shorter(words)
        spots = () if self.inside else [self.ground.nearest(x, y) for name, x, y in self.named if whereto.fits(said, name)]
        return [Target(*spot, None, name=f"the {said}", kind="room") for spot in spots if spot]

    def without_its_first_word(self, said, titles):
        """The main throne is a throne, "the other throne" is the second one, and "the king's throne" the one next to him -> [Target], see named_target"""
        first, _, rest = said.partition(" ")
        found = self.named_target(rest, titles) if rest else []  # and an "old broken cart" is the cart
        if first in ("other", "second") and len(found) > 1:
            return [*found[1:], found[0]]
        whose = re.sub(r"['’]s?$", "", first)
        if whose != first and (his := next(((x, y) for name, x, y, _ in titles if whose in str(name).lower().split() or doing.trade_of(whose) and doing.trade_of(name) == doing.trade_of(whose)), None)):
            return sorted(found, key=lambda one: math.dist(one[:2], his))
        return found

    def between(self, stations, title, titles):
        """Halfway from one thing to another: "sweeps between the table and the fireplace" -> [Target]. Only one of them is there: that one. None: []"""
        ends = []
        for words in stations:
            if found := self.named_target(words, titles):
                ends.append(min(found, key=lambda one: math.dist(one[:2], ends[-1][:2])) if ends else found[0])
            else:
                self.note(f"no {words} is there for {title}: another place was taken")
        if len(ends) < 2:
            return ends
        x, y = (sum(end[i] for end in ends) / len(ends) for i in (0, 1))
        if len(ends) == 2:  # as far from the edge of the one as from that of the other
            a, b = ends
            x, y = min(((a.x + (b.x - a.x) * n / 40, a.y + (b.y - a.y) * n / 40) for n in range(41)), key=lambda spot: abs(self.gap_to_target(a, *spot) - self.gap_to_target(b, *spot)))
        return [Target(x, y, (toward(x, y, *ends[0][:2]) + 180) % 360, name=f"between {', '.join(end.name for end in ends[:-1])} and {ends[-1].name}", kind="between")]

    def near_floor(self, x, y, far=8):
        col, row = self.room.cell(x, y)
        return any((col + a, row + b) in self.room.high for a in range(-far, far + 1, 2) for b in range(-far, far + 1, 2))

    # ---- free ground --------------------------------------------------------------------------------
    def fits(self, x, y, gap=GAP, body=BODY, group=None, way=False):
        """Whether somebody can stand there. way: also on the way between two doors, for whoever walks along it"""
        those = cells(x, y, 2 * body, 2 * body)
        if not those <= self.room.high.keys() or those & self.layout.taken or those & (self.doorways if way else self.layout.ways) or not self.layout.level(those):
            return False
        if self.ground.stands(x, y) is False:
            return False
        if any(math.dist((x, y), (seat.x, seat.y)) < min(gap, 1.0) for seat in self.used):
            return False
        if any(math.dist((x, y), other) < 2 * riding.ROOM for other in self.riders) if self.rides else any(math.dist((x, y), other) < riding.ROOM + 0.3 for other in self.riders):
            return False
        return all(math.dist((x, y), spot) >= min(gap, 1.2) for spot in self.people) and all(math.dist((x, y), other[:2]) >= (gap if group is None or other[2] != group else min(gap, TALK * 0.75)) for other in self.placed)

    def near(self, x, y, reach=3.0, gap=GAP, body=BODY, group=None, ok=None, way=False):
        """The nearest spot to there where somebody can stand -> (x, y) or None. First with the whole gap, then with less of it. Who says nothing of water gets dry ground if there is some"""
        if ok is None:
            return self.near(x, y, reach, gap, body, group, self.dry, way) or self.near(x, y, reach, gap, body, group, lambda x, y: True, way)
        for far, pocket in ((reach, False), (2 * reach, False), (reach, True)) if reach >= 4 else ((reach, False),):  # behind an altar or between shelves only if nothing else is free, also a little farther off
            many = math.ceil(far / STEP)
            offsets = sorted(((a * STEP, b * STEP) for a in range(-many, many + 1) for b in range(-many, many + 1) if math.hypot(a, b) * STEP <= far), key=lambda one: (round(math.hypot(*one), 2), one))
            if far > reach and self.can_be_met(x, y, 3.0):
                continue
            for less in dict.fromkeys((gap, max(min(gap, 1.0), gap * 0.6), min(gap, 0.9))):
                for a, b in offsets:
                    if ok(x + a, y + b) and self.fits(x + a, y + b, less, body, group, way) and (pocket or self.can_be_met(x + a, y + b)):
                        return round(x + a, 2), round(y + b, 2)
        return None

    def wades(self, x, y):
        """Whether somebody stands in water there, with water all around them"""
        return all(self.ground.wet(x + a, y + b) for a, b in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)))

    def dry(self, x, y):
        return not self.ground.wet(x, y)

    @functools.cached_property
    def walked(self):
        """The cells of the floor to which somebody gets from the doorways, a meter from side to side"""
        wide = lambda cell: self.room.away[cell] > 0.4 and not cells(*self.room.spot(cell), 1.0, 1.0) & self.layout.taken
        todo = [cell for cell in self.doorways & self.room.high.keys() if wide(cell)]
        seen = set(todo)
        for col, row in todo:  # it grows meanwhile
            for near in ((col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)):
                if near in self.room.high and near not in seen and wide(near):
                    seen.add(near)
                    todo.append(near)
        return seen if len(seen) > len(self.room.high) / 8 else set()  # two barrels in the passage: then nothing can be said of this room, and everybody would come to stand in its door

    def can_be_met(self, x, y, near=3.4):  # also over a bar with its stools before it
        """Whether players get close enough to talk with somebody there. Outside, and in a room without a doorway, everybody can be met"""
        if not self.inside or not self.walked:
            return True
        col, row = self.room.cell(x, y)
        far = math.ceil(near / STEP)
        return any((col + a, row + b) in self.walked for a in range(-far, far + 1) for b in range(-far, far + 1) if math.hypot(a, b) <= far)

    def open_spot(self):
        """The middle of the largest free floor, before the throne if there is one"""
        throne = next((thing for _, thing in self.things if thing.role == "throne"), None)
        free = [cell for cell in self.room.high if cell not in self.layout.taken and cell not in self.doorways and self.room.away[cell] > 1.0] or list(self.room.high)
        if throne:
            front = -math.sin(math.radians(throne.turn + 180)), math.cos(math.radians(throne.turn + 180))
            goal = throne.x + 5 * front[0], throne.y + 5 * front[1]
        else:
            goal = self.sky.heart if self.sky else self.frame.at(self.frame.long * 0.55)
        near = sorted(map(self.room.spot, free), key=lambda spot: round(math.dist(spot, goal), 3))  # of two that are equally near the first: a turn of 270 and one of -90 differ in the last digits
        return next((spot for spot in near if not cells(*spot, 2.2, 2.2) & self.layout.taken), near[0])  # a village has ten thousand cells, and mostly the first is free

    def focus(self):
        """What matters in the room: where one looks who has nothing else to look at"""
        if self.rulers:
            return self.rulers[0][:2]
        if self.sky and (seen := self.sky.focus or self.sky.middle):
            return seen.x, seen.y
        for role in ("throne", "altar", "bar", "campfire", "fireplace", "long table", "table"):
            if found := self.thing_targets([role]):
                return found[0].x, found[0].y
        return self.open_spot()

    # ---- at a thing -----------------------------------------------------------------------------------
    @staticmethod
    def side(goal, way, far=0.6):
        """A spot at a thing: "front", "back", "left" or "right" of it, so many meters from its edge -> (x, y)"""
        turn = math.radians(goal.turn or 0)
        front, right = (math.sin(turn), -math.cos(turn)), (math.cos(turn), math.sin(turn))
        out, step = {"front": (front, goal.deep), "back": (tuple(-v for v in front), goal.deep), "right": (right, goal.wide), "left": (tuple(-v for v in right), goal.wide)}[way]
        return goal.x + out[0] * (step / 2 + far), goal.y + out[1] * (step / 2 + far)

    def flanking(self, goal, n, gap, wall=False):
        """The n-th of those who guard something: on both sides, looking the way it looks. A door: beside it at the wall, looking into the room"""
        turn, look = math.radians(goal.turn or 0), ((goal.turn or 0) + 180) % 360
        right, front = (math.cos(turn), math.sin(turn)), (math.sin(turn), -math.cos(turn))
        sign, more = (1, -1)[n % 2], n // 2 * 1.8
        tries = [(k, on) for k in range(10) for on in ((0.75, 1.0, 1.3, 1.7) if goal.kind == "door" else (0.0, 0.3, 0.6, -0.3, 1.0))]
        if goal.kind == "door":  # at the end of a passage: at its mouth
            tries += [(k, on / 2) for on in range(4, 15) for k in range(5)]
        else:  # chairs on both sides: behind them, and not before the king with the back to his guests
            tries += [(k, on) for on in (-0.9, -1.2, -1.5, -1.9) for k in range(8)]
        for k, on in tries:
            out = goal.wide / 2 + 0.6 + more + k * 0.25
            x, y = goal.x + sign * right[0] * out + front[0] * on, goal.y + sign * right[1] * out + front[1] * on
            if self.fits(x, y, min(gap, 1.6)):
                return round(x, 2), round(y, 2), look
        spot = self.near(goal.x + front[0] * 2, goal.y + front[1] * 2, 6, min(gap, 1.6))
        return (*spot, look) if spot else None

    @staticmethod
    def as_one(goals):
        """Two thrones side by side as one: whoever stands beside them stands on both sides of the pair, and not between king and queen"""
        first, turn = goals[0], math.radians(goals[0].turn or 0)
        those = [(one.x - first.x) * math.cos(turn) + (one.y - first.y) * math.sin(turn) for one in goals if one.kind == "thing" and one.turn == first.turn and math.dist(one[:2], first[:2]) < 4]
        if first.turn is None or len(those) < 2:
            return first
        middle = (min(those) + max(those)) / 2
        return first._replace(x=first.x + middle * math.cos(turn), y=first.y + middle * math.sin(turn), wide=max(those) - min(those) + first.wide)

    def at_target(self, one, goal, how, n):
        """-> (x, y, turn) at something that was named or that suits the trade, or None"""
        gap, group = CLOSE if one.huddle else TALK if one.talks else 1.6, one.title if one.huddle or one.talks else None
        if goal.kind == "stage" and goal.turn is None and how in ("before", "in front of") and (stage := self.stage_of(goal)):
            goal = goal._replace(turn=stage[0].turn)  # it was found by its name, and that tells no front: people stood behind it
        if goal.kind == "thing" and goal.turn is None and how in ("before", "in front of"):
            goal = goal._replace(turn=self.open_side(goal))  # a prisoner stood on one side of the gallows, and all who watched on the other
        if goal.kind == "between":
            spot = self.near(goal.x, goal.y, 5, gap, group=group)
            return spot and (*spot, (goal.turn + 180) % 360)
        if how in UNDER and (below := self.below(goal, one.many)):
            return below
        if how in ("before", "in front of") and one.abreast[1] > 1 and (beside := self.abreast(goal, *one.abreast)):
            return beside
        if goal.kind == "door" or one.trade == "guard" and goal.turn is not None and how not in ("behind", "before", "in front of"):
            return self.flanking(goal, n, gap)
        if goal.kind == "wall":
            return self.at_wall(one, n, None)
        if goal.kind in ("corner", "side"):
            spot = self.near(goal.x, goal.y, 8, gap, group=group)
            return spot and (*spot, toward(*spot, *self.frame.middle))
        if goal.kind == "middle":
            return self.in_the_middle(one, n)
        if how in ("around", "round", "all around", "on both sides of") or goal.turn is None and one.many > 1:
            far = max(goal.wide, goal.deep) / 2 + 1.0
            for off in range(0, 360, 20):
                way = math.radians((360 / max(3, one.many) * n + off) % 360)
                x, y = goal.x + far * math.sin(way), goal.y - far * math.cos(way)
                if self.fits(x, y, min(gap, CLOSE)):
                    return round(x, 2), round(y, 2), toward(x, y, goal.x, goal.y)
        behind = how == "behind" or not how and one.trade in BEHIND and goal.thing is not None and goal.thing.role in ("bar", "counter", "market stall", "side table", "table")
        ways = ("back", "left", "right") if behind else ("right", "left", "front") if how in ("beside", "next to", "by", "near", "close to") else ("front", "right", "left", "back")
        if one.trade in ("priest", "witness") and goal.thing is not None and goal.thing.role == "altar" and not how:
            ways = ("right", "left", "front")  # before it is the place of who gets married
        focus = self.frame.at(0) if one.trade == "priest" else None
        before = how in ("before", "in front of")
        front, right = ((math.sin(math.radians(goal.turn)), -math.cos(math.radians(goal.turn))), (math.cos(math.radians(goal.turn)), math.sin(math.radians(goal.turn)))) if goal.turn is not None else ((0, 0), (0, 0))
        beside = sorted((k * 1.6 for k in range(-3, 4) if abs(k) * 1.6 <= goal.wide / 2 + 0.6), key=abs) if goal.kind == "stage" else (0,)  # those who listen stand all along its front, and not in one line behind each other
        for far, along in itertools.product((0.8, 1.6, 2.4, 3.2, 4.0, 5.0, 6.0), beside) if before and goal.turn is not None else ():  # a table may stand before a throne: then beyond it
            x, y = self.side(goal, "front", far)
            if spot := self.near(x + right[0] * along, y + right[1] * along, 0.8, gap, group=group, ok=lambda a, b: (a - goal.x) * front[0] + (b - goal.y) * front[1] > goal.deep / 2 + 0.25):
                return *spot, toward(*spot, goal.x, goal.y)
        for less in (gap, 1.0):
            for way in ways:
                x, y = self.side(goal, way)
                if spot := self.near(x, y, 1.2, less, group=group, ok=lambda a, b, way=way: self.gap_to_target(goal, a, b) > 0.25):
                    look = toward(*spot, *focus) if focus else (goal.turn + 180) % 360 if goal.turn is not None and (behind or goal.kind == "somebody" and not (one.act and one.act.to)) else toward(*spot, goal.x, goal.y)
                    look = (look + 180) % 360 if goal.kind == "stage" and not before else look  # whoever speaks or plays there looks at those who listen
                    return *spot, look
        spot = self.near(goal.x, goal.y, max(goal.wide, goal.deep) / 2 + 4, gap, group=group)
        return spot and (*spot, toward(*spot, goal.x, goal.y))

    def below(self, goal, many=1):
        """-> (x, y, turn) right under an arch, looking the way it looks, or None: under a tree is beside its trunk. Under a roof that is wide enough there is room for several, who look at each other"""
        thing = next((thing for _, thing in self.things if math.dist((thing.x, thing.y), goal[:2]) < 0.1), None)
        called = " ".join(name for name, x, y in self.named if math.dist((x, y), goal[:2]) < 0.1)
        if not thing or not OPEN_BELOW.search(called) or thing.piece.box[5] < 2:
            return None
        wide, deep = (max(0, int((size / 2 - 0.6) / STEP)) for size in (thing.piece.wide, thing.piece.deep))
        cos, sin, apart = math.cos(math.radians(thing.turn)), math.sin(math.radians(thing.turn)), 0.7 if many > 1 and max(wide, deep) * STEP >= 0.7 else 0
        spots = sorted(((a * STEP, b * STEP) for a in range(-wide, wide + 1) for b in range(-deep, deep + 1)), key=lambda one: (round(abs(math.hypot(*one) - apart), 2), abs(one[1]), one))
        for gap, (a, b) in ((gap, spot) for gap in ((1.3, 0.9) if apart else (0.9,)) for spot in spots):
            x, y = goal.x + a * cos - b * sin, goal.y + a * sin + b * cos
            if all(math.dist((x, y), other[:2]) >= gap for other in (*self.placed, *self.people)) and self.ground.stands(x, y) is not False:
                return round(x, 2), round(y, 2), toward(x, y, goal.x, goal.y) if a or b else (thing.turn + 180) % 360
        return None

    def abreast(self, goal, n, many):
        """-> (x, y, turn) of the n-th of those who stand side by side before something or somebody, and look there, or None"""
        thing = next((thing for _, thing in self.things if math.dist((thing.x, thing.y), goal[:2]) < 0.1), None)
        if (turn := goal.turn if goal.turn is not None else thing and thing.turn) is None or many > 6:
            return None
        way, off = math.radians(turn), (n - (many - 1) / 2) * 1.3
        for far in (1.3, 1.8, 2.4):
            out = goal.deep / 2 + far
            x, y = goal.x + math.sin(way) * out + math.cos(way) * off, goal.y - math.cos(way) * out + math.sin(way) * off
            if self.fits(x, y, 1.0):
                return round(x, 2), round(y, 2), turn % 360
        return None

    @staticmethod
    def gap_to_target(goal, x, y):
        turn = math.radians(goal.turn or 0)
        a, b = (x - goal.x) * math.cos(turn) + (y - goal.y) * math.sin(turn), (y - goal.y) * math.cos(turn) - (x - goal.x) * math.sin(turn)
        return math.hypot(max(0, abs(a) - goal.wide / 2), max(0, abs(b) - goal.deep / 2))

    def at_wall(self, one, n, close_to):
        """Along the walls, looking into the room, on both sides in turn. close_to: a spot they shall be near"""
        best, middle = None, self.frame.middle
        gap = CLOSE if one.huddle else GAP
        side = (n + len(self.placed)) % 2 * 2 - 1
        row = [other[:2] for other in self.placed if one.huddle and other[2] == one.title]  # "in a row at the wall": beside each other, and not on both sides
        wall = lambda x, y: min(space.WAYS.values(), key=lambda way: next((k for k in range(1, 9) if self.room.cell(x + way[0] * k * STEP, y + way[1] * k * STEP) not in self.room.high), 9))
        into = wall(*row[0]) if row else (0, 0)
        for cell, away in self.room.away.items():
            if not 0.45 <= away <= 0.95 or cell[0] % 2 or cell[1] % 2:
                continue
            x, y = self.room.spot(cell)
            u, v = self.frame.of(x, y)
            worth = -math.dist((x, y), row[-1]) - math.dist((x, y), row[0]) / 3 - 3 * abs((x - row[0][0]) * into[0] + (y - row[0][1]) * into[1]) if row else -math.dist((x, y), close_to or middle) - (3 if v * side < 0 else 0) - (4 if u < 3 else 0)
            if best is None or worth > best[0]:
                worth -= 0 if self.dry(x, y) else 1000  # the edge of a pool counts as a wall, too: in it only if nothing else is left
                if (best is None or worth > best[0]) and self.fits(x, y, gap):
                    best = worth, x, y
        if not best:
            spot = self.near(*(close_to or middle), 12, 1.0)
            return spot and (*spot, toward(*spot, *middle))
        _, x, y = best
        way = wall(x, y)
        return round(x, 2), round(y, 2), degrees((-way[0], -way[1]))

    def in_row(self, one, n, found, kind):
        """The spot of the n-th of those who stand in a row: side by side on one line, all with the same look. Found is where the first of them would stand alone. None: the line has no room for this one"""
        if n and one.title in self.lines:
            line = self.lines[one.title]
            return line[n] if n < len(line) else None
        if not found:
            return None
        starts, high = [found], self.room.high
        behind = lambda x, y, turn: kind != "wall" or any(self.room.cell(x + math.sin(math.radians(turn)) * k * STEP, y - math.cos(math.radians(turn)) * k * STEP) not in high for k in range(1, 6))  # the wall goes on there
        if kind == "wall":  # any place along the walls will do: the one with enough room that is nearest
            inner = [cell for cell, away in self.room.away.items() if 0.45 <= away <= 0.95 and not cell[0] % 3 and not cell[1] % 3]
            for x, y in sorted(map(self.room.spot, inner), key=lambda spot: math.dist(spot, found[:2])):
                way = min(space.WAYS.values(), key=lambda way: next((k for k in range(1, 9) if self.room.cell(x + way[0] * k * STEP, y + way[1] * k * STEP) not in self.room.high), 9))
                starts.append((round(x, 2), round(y, 2), degrees((-way[0], -way[1]))))
        else:
            turn, back = math.radians(found[2]), [far / 2 for far in range(9)]
            starts += [(round(found[0] + math.sin(turn) * far, 2), round(found[1] - math.cos(turn) * far, 2), found[2]) for far in back[1:]]
        best = []
        for x, y, turn in starts:
            along = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            free = lambda far, gap, x=x, y=y, along=along, turn=turn: self.fits(x + along[0] * far, y + along[1] * far, gap) and behind(x + along[0] * far, y + along[1] * far, turn)
            for gap in (CLOSE, 0.8):
                line = [0.0] if free(0.0, gap) else []
                for way in (1, -1):
                    last = 0.0
                    while line and len(line) < 2 * one.many and (far := next((last + way * (gap + k / 4) for k in range(5) if free(last + way * (gap + k / 4), gap)), None)) is not None:  # past a plant or a post
                        line.append(far)
                        last = far
                line = sorted(sorted(line, key=abs)[:one.many])
                if len(line) > len(best):
                    best = [(round(x + along[0] * far, 2), round(y + along[1] * far, 2), turn) for far in line]
                if len(line) >= one.many:
                    break
            if len(best) >= one.many:
                break
        self.lines[one.title] = best
        if len(best) < one.many:
            self.note(f"only {len(best)} of {one.many} {one.title} have room in one row")
        return best[0] if best else None

    def open_side(self, goal):
        """The front of something of which nobody knows one: where the floor is"""
        return (toward(goal.x, goal.y, *self.open_spot()) + 180) % 360

    def in_circle(self, one, n, goal):
        """The spot of the n-th of those who kneel in a half circle before an altar, or stand in a circle around a fire: all as far from it, and each looks at it. None: there is no room for that"""
        if n and one.title in self.lines:
            line = self.lines[one.title]
            return line[n] if n < len(line) else None
        whole = one.circle == "whole" and (goal.turn is None or goal.thing is not None and goal.thing.role in AROUND)
        front = goal.turn if goal.turn is not None and not whole else self.open_side(goal)  # an altar has a front, and before anything else they are where the floor is
        span, best = 2 * math.pi if whole else math.radians(170), []
        for more in range(9):
            far = max(max(goal.wide, goal.deep) / 2 + 1.0, 1.05 * (one.many - (not whole)) / span) + more / 2
            there = []
            for k in range(int(math.degrees(span) / 3) + (not whole)):  # where the lectern stands, and in the middle aisle, is no room for one: the others move up
                way = math.radians(front) - span / 2 + math.radians(3 * k)
                spot = round(goal.x + math.sin(way) * far, 2), round(goal.y - math.cos(way) * far, 2)
                if all(math.dist(spot, other[:2]) >= CLOSE for other in there[-1:] + there[:1] * whole) and self.fits(*spot, CLOSE * 0.9):
                    there.append((*spot, toward(*spot, goal.x, goal.y)))
            if len(there) >= one.many:
                best = [there[round(k * len(there) / one.many) if whole else round(k * (len(there) - 1) / (one.many - 1))] for k in range(one.many)]
                break
            best = there if len(there) > len(best) else best
        self.lines[one.title] = best = best if len(best) > 2 and len(best) >= one.many * 0.6 else []  # two of eleven are no circle
        return best[0] if best else None

    def sparring(self, one, n, goal):
        """Two and two, a blade apart, and each looks at the other. Of five the last three are together. goal: where they do it, or with whom"""
        pairs = self.lines.setdefault(("spar", one.title), {})
        pair = min(n // 2, max(0, one.many // 2 - 1))
        foe = pairs.get(pair) or goal and goal.kind == "somebody" and goal.turn is not None and (goal.x, goal.y, (goal.turn + 180) % 360)
        if not foe:
            spot = None
            if one.spot and not pair:
                spot = self.near(*one.spot[:2], 5, 2.0)
            elif pair and (first := pairs.get(0)):  # five guards before a house stood in one line, and nobody could tell who fought whom
                spot = self.near(*first[:2], 9, 3.4)
            elif goal and goal.kind in ("door", "side", "thing") and goal.turn is not None:  # before it, and with room for both
                spot = self.near(*self.side(goal, "front", 3.0), 6, 2.0)
            pairs[pair] = (*spot, 0) if spot else self.at_target(one, goal, "", pair) if goal else self.in_free_parts(one, n, None)
            return pairs[pair]
        for turn in (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180):
            way = math.radians(foe[2] + turn)
            spot = round(foe[0] - 1.5 * math.sin(way), 2), round(foe[1] + 1.5 * math.cos(way), 2)
            if self.fits(*spot, 1.3):
                return *spot, toward(*spot, *foe[:2])
        spot = self.near(*foe[:2], 4, 1.3)
        return spot and (*spot, toward(*spot, *foe[:2]))

    def in_the_middle(self, one, n):
        spot = self.near(*self.open_spot(), 7, CLOSE if one.huddle else 1.8, 0.6 if one.act and one.act.do == "dance" else BODY)
        return spot and (*spot, toward(*spot, *self.focus()))

    @functools.cached_property
    def watched(self):
        """The cells before what everybody looks at. Only those stand there who have to do with it"""
        return self.sky.before(self.sky.focus.x, self.sky.focus.y, self.sky.focus.turn) if self.sky and self.sky.focus else set()

    def aside(self, x, y):
        return self.room.cell(x, y) not in self.watched

    def behind(self, x, y):
        """Whether it is behind what everybody looks at, so that they look at whoever stands there as well"""
        if not (self.sky and (seen := self.sky.focus)):
            return False
        way = math.radians(seen.turn)
        return (x - seen.x) * math.sin(way) - (y - seen.y) * math.cos(way) < 0

    def of_group(self, one):
        """What those who stay together are known by, or None"""
        return one.title if one.talks or one.huddle or self.sky and one.trade == "bard" else None

    def as_players(self, one):
        """Who makes music out there is at one side of what everybody looks at, or of the middle, and all of them together -> (x, y, turn) or None"""
        seen = self.sky.focus or self.sky.middle
        if not seen:
            return None
        mine, way = [other for other in self.placed if other[2] == one.title], math.radians(seen.turn)
        front, right = (math.sin(way), -math.cos(way)), (math.cos(way), math.sin(way))
        if mine:
            begins, reach = [tuple(sum(other[i] for other in mine) / len(mine) for i in (0, 1))], 4
        else:
            wide = max(seen.piece.wide, seen.piece.deep) / 2
            begins, reach = [(seen.x + a * right[0] + b * front[0], seen.y + a * right[1] + b * front[1]) for a, b in (((wide + 2.6, 0.6), (-wide - 2.6, 0.6)) if self.sky.focus else ((0, -wide - 4.5), (wide + 4.5, 0), (-wide - 4.5, 0), (0, wide + 4.5)))], 2
        goal = (seen.x + 2.5 * front[0], seen.y + 2.5 * front[1]) if self.sky.focus else (seen.x, seen.y)
        spot = next((spot for x, y in begins if (spot := self.near(x, y, reach, 1.4, group=one.title, ok=self.aside))), None) or self.near(*begins[0], 9, 1.4, group=one.title, ok=self.aside)
        return spot and (*spot, toward(*spot, *goal))

    def far_off(self):
        """Seven meters from everybody, but where they still see what goes on -> (x, y, turn) or None"""
        seen, others = self.focus(), [other[:2] for other in (*self.placed, *self.people)]
        worth = lambda spot: min([7.0, *(math.dist(spot, other) for other in others)]) - 0.15 * math.dist(spot, seen) - 5 * self.behind(*spot)
        those = [self.room.spot(cell) for cell in self.room.high if sum(cell) % 2 == 0 and self.room.away[cell] > 0.6]
        spot = next((spot for spot in sorted(those, key=lambda spot: (round(-worth(spot), 2), spot)) if self.aside(*spot) and self.fits(*spot, 1.0) and self.can_be_met(*spot)), None)
        return spot and (*(round(v, 2) for v in spot), toward(*spot, *seen))

    def in_free_parts(self, one, n, group):
        """Where there is room and they are seen, looking at what matters. Those who talk stand in small rings and look at each other"""
        mine = [other for other in self.placed if other[2] == group]
        if (one.talks or one.huddle) and mine and len(mine) % (12 if one.huddle else 4):
            ring = mine[-(len(mine) % (12 if one.huddle else 4)):]
            x, y = (sum(other[i] for other in ring) / len(ring) for i in (0, 1))
            if spot := self.near(x, y, 4, CLOSE if one.huddle else TALK * 0.8, group=group):
                return *spot, toward(*spot, x, y)
        focus = self.focus()
        begin = focus if len(self.placed) % 2 else self.open_spot()
        good = lambda x, y: math.dist((x, y), focus) > 2.2 and self.aside(x, y)
        spot = next((spot for ok in (lambda x, y: good(x, y) and self.dry(x, y), good) if (spot := self.near(*begin, 14, GAP + (0.8 if one.talks else 0), group=None, ok=ok))), None) or self.near(*self.frame.middle, 14, 1.0)
        return spot and (*spot, toward(*spot, *focus))

    # ---- everybody --------------------------------------------------------------------------------------
    def places(self, crowd):
        """-> [[a Place for each of them, None if there is none] for each Someone]. What couldn't be as wished is told in self.notes"""
        beside = lambda n: any(m != n and crowd[n].act and is_called(crowd[n].act.what, other.title) for m, other in enumerate(crowd))
        first = lambda n: (bool(crowd[n].act) and crowd[n].act.how == doing.APART, beside(n) and crowd[n].trade not in ("ruler", "consort"), crowd[n].spot is None, crowd[n].trade != "ruler", crowd[n].trade != "consort", not (crowd[n].act and crowd[n].act.do == "sit"), crowd[n].trade != "guard", crowd[n].trade not in AT, n)
        out, titles = [None] * len(crowd), []
        rows = collections.defaultdict(list)  # {before what: [who stands there alone]}
        for n, one in enumerate(crowd):
            if one.act and one.act.how in ("before", "in front of") and one.act.what and one.many == 1 and one.spot is None and one.act.do in ("", "stand", "talk", "pray", "listen"):
                rows[doing.shorter(one.act.what)].append(n)
        crowd = [one._replace(abreast=next(((its.index(n), len(its)) for its in rows.values() if n in its), (0, 1))) for n, one in enumerate(crowd)]
        waits = {n: {m for m, other in enumerate(crowd) if m != n and whereto.fits(one.act.what or one.act.to, str(other.title or other.trade))} if one.act else set() for n, one in enumerate(crowd)}
        order, todo = [], sorted(range(len(crowd)), key=first)
        while todo:  # who stands before the king comes after him, and who stands behind that one later still
            order.append(todo.pop(next((k for k, n in enumerate(todo) if not waits[n] - {*order}), 0)))
        for n in order:
            one = crowd[n]
            out[n] = [self.place_one(one, k, titles) for k in range(one.many)]
            titles += [(one.title or one.trade, place.seat.x if place.seat else place.x, place.seat.y if place.seat else place.y, place.seat.turn if place.seat else place.turn) for place in out[n] if place]
        for n, one in enumerate(crowd):  # the talkers of a ring look at its middle, now that all are there
            ring = [place for place in out[n] if place and not place.seat and not place.stations]
            if one.talks and len(ring) > 1 and not (one.act and one.act.what) and one.spot is None:
                for k in range(0, len(ring), 4):
                    few = ring[k:k + 4]
                    x, y = (sum(place[i] for place in few) / len(few) for i in (0, 1))
                    out[n] = [place._replace(turn=toward(place.x, place.y, x, y)) if place in few else place for place in out[n]]
        return out

    def place_one(self, one, n, titles):
        act, title = one.act or doing.Act(""), one.title or one.trade or "somebody"
        goals, goal, low, self.rides = [], None, False, one.rides
        act = cages.its_water(act, [name for name, *_ in self.named]) if act.what == "water" else act
        if act.stations and act.do != "patrol":
            goals = self.between(act.stations, title, titles)
            goal = goals[0] if goals else None
        elif act.what or act.to and act.do in ("guard", "sit", "stand", "play", "spar", "talk", ""):
            goals = self.named_target(act.what or act.to, titles)
            if not goals and act.what:
                self.note(f"no {act.what} is there for {title}: another place was taken")
            goal = goals[0] if goals else None
        if not goal and act.do == "work" and re.search(doing.AT_WATER, title, re.I) and (goals := self.named_target("water", titles)):
            goal = goals[0]
        if one.spot and act.do == "sit" and (seat := min((seat for seat in self.seats if seat not in self.used and math.dist((seat.x, seat.y), one.spot[:2]) < 1.6), key=lambda seat: math.dist((seat.x, seat.y), one.spot[:2]), default=None)):
            self.used.append(seat)  # who sits and stays there keeps that chair
            return Place(*self.beside(seat), seat.turn, seat, "where they are")
        if one.spot and one.leaves and (stage := self.stage_under(*one.spot[:2])):  # who stands on it and has to go somewhere from now on comes down
            goal, act = Target(stage[0].x, stage[0].y, None, stage[0].piece.wide, stage[0].piece.deep, "the stage", "stage"), act._replace(how="before", what="stage")
            self.note(f"{title} stands before the stage and no longer on it, because {one.leaves}: nobody gets down from there")
        elif one.spot and act.do != "patrol" and not (act.do == "spar" and one.many > 1):  # a round has its own beginning
            x, y, *faces = one.spot
            turn = toward(x, y, goal.x, goal.y) if goal and goal.kind != "wall" else faces[0] if faces else toward(x, y, *self.focus())
            return self.settled(one, Place(round(x, 2), round(y, 2), turn, at="where they are" if faces else f"at {x:g}, {y:g}", up=self.high_at(x, y)))
        if goal and act.how in ("on", "upon", "in", "from") and act.do not in ("sit", "sleep", "patrol", "sweep") and (stage := self.stage_of(goal)):
            if one.leaves:
                self.note(f"{title} stands before {goal.name} and not on it, because {one.leaves}: nobody gets down from there")
            elif place := self.on_stage(stage, one, n, goal.name):
                return place
            else:
                self.note(f"no more people have room on {goal.name}: {title} stands before it")
            act, goal = act._replace(how="on"), goal._replace(kind="stage")
        if goal and goal.thing is not None and goal.thing.role == "cage" and act.how in cages.INTO:
            if caught := cages.place_in(goals, [thing for _, thing in self.things], [*self.people, *self.placed], self.room.high.keys(), self.doorways):
                if caught[3]:  # the next one of them goes into the same
                    old_x, old_y, x, y, turn = caught[3]
                    self.things = [(m, cages.as_open(thing, x, y, self.layout.store) if (told := thing.told())["x"] == old_x and told["y"] == old_y else thing) for m, thing in self.things]
                return self.settled(one, Place(*caught[:3], at="in the cage", low=act.do in ("sit", "rest") and not one.beast, cage=caught[3]))
            self.note(f"no room is left in {goal.name} for {title}: {'they stand' if one.many > 1 else 'stands'} beside it. furnish(area, 'a cage') brings one more", True)
            act, low = act._replace(how="beside", do="rest" if act.do == "sit" else act.do), act.do == "sit"
        if goal and goal.thing is not None and act.how in cages.INTO and cages.FOLD.search(act.what or act.to or ""):
            for other in goals:
                if other.thing is not None and (spot := cages.in_bath(other.thing, [*self.people, *self.placed]) if cages.BATH.search(act.what or act.to or "") else cages.in_fold(other.thing, [*self.people, *self.placed], self.room.high.keys(), n, one.beast)):
                    return self.settled(one, Place(*spot, at=f"in {other.name}", low=act.do in ("sit", "rest") and not one.beast))
            self.note(f"no room is left in {goal.name} for {title}: {'they stand' if one.many > 1 else 'stands'} beside it", True)
            act = act._replace(how="beside", do="rest" if act.do == "sit" else act.do)
        if act.do == "play" and goal and not one.beast and (seat := self.at_the_keys(goal)):
            self.used.append(seat)
            return Place(*self.beside(seat), seat.turn, seat, f"at {goal.name}")
        if act.do == "sit" and one.beast:  # a stray cat was given a stool at the bar
            act = act._replace(do="stand", how="next to" if act.how in ("on", "in", "upon", "at") else act.how)
        if act.do == "sit":
            if goal and one.many > 1 and (goal.kind == "thing" and goal.thing is not None and goal.thing.role in ("table", "long table", "round table", "desk") or goal.thing is None and doing.shorter(act.what or act.to or "") in ("table", "tables")):  # "around the tables"
                goal = self.table_for(one, goals, title, n) or goal
            seat = self.seat_for(one, goal)
            if seat and self.sits_far(seat, goal, act):  # "an old woman sits by the fire" was given a bench eleven meters away from it
                act, seat, low = act._replace(do="rest", how="beside"), None, True
            elif seat and self.rulers and one.trade == "consort" and not goal and math.dist((seat.x, seat.y), self.rulers[0][:2]) > 4:  # a queen sat on a bench at the wall, 12 m away from her king
                self.note(f"no seat is free beside the throne for {title}: stands there{' instead' if act != doing.usual(one.trade) else ''}. furnish(area, 'a second throne') brings one", act != doing.usual(one.trade))
                x, y, turn = self.rulers[0]
                act, goal = act._replace(how="next to"), Target(x, y, (turn + 180) % 360, 1.2, 1.2, "the throne", "somebody")
                goals = [goal]
            elif seat:
                self.used.append(seat)
                self.mates.setdefault(one.title, []).append(seat)
                spot = self.beside(seat)
                name = "throne" if seat.role == "throne" else "table" if self.table_of(seat) else seat.role
                if one.trade == "ruler" and seat.role != "throne":
                    self.note(f"no throne is free for {title}: a {seat.role} {'at the table ' if name == 'table' else ''}was taken. furnish(area, 'a throne') brings one", act != doing.usual(one.trade))
                if one.trade in ("ruler", "consort"):
                    self.rulers.append((seat.x, seat.y, seat.turn))
                return Place(*spot, seat.turn, seat, f"{'on' if name in ('throne', 'bench', 'couch', 'stool', 'pew') else 'at' if name == 'table' else 'on'} the {name}")
            elif self.inside or act != doing.usual(one.trade):  # villagers in the snow stand, and nobody said that they sit
                said = act != doing.usual(one.trade)
                at_it = act.how in ("at", "on", "around", "") and goal and goal.thing is not None and goal.thing.role in furniture.AT_IT and not re.search(r"\bspit\b", goal.name, re.I)  # around a roast on its spit they sit as around a fire
                low = said and one.low and not at_it  # nobody sits on the ground at a table, and a beggar does near a stall
                low or self.note(f"no free seat for {title}: {'they stand' if one.many > 1 else 'stands'}{' instead' if said else ''}. furnish(area, 'chairs') brings some", said)
            act = act._replace(how="next to") if act.how in ("on", "in", "upon") else act  # "Queen: stand on the throne", while the king sits there
        if act.do == "patrol":
            route = self.rounds[id(one)] = self.rounds.get(id(one)) or self.route(act, titles)  # one for all of them: those who stand there already were in the way of the next one's
            begins = [(x + a, y + b) for x, y, _ in route for a, b in ((0, 0), (3, 0), (0, 3), (-3, 0), (0, -3))] if one.rides else [route[0][:2]]  # four riders began their round on one spot, each horse in the next
            spot = next((spot for at in begins if (spot := self.near(*at, 2.5, 1.0, way=True))), None) or route[n % len(route) if one.rides else 0][:2]
            return self.settled(one, Place(*spot, route[0][2], at="on patrol", stations=tuple(route)))
        if act.do == "sleep" and (beds := [other for other in (goals or [] if act.dead else goals or self.thing_targets(NIGHTLY["sleep"])) if other.thing is not None and other.thing.role in SAME["bed"] and (other.x, other.y) not in [seat[:2] for seat in self.used]]):
            bed = beds[0]
            self.used.append(Seat(bed.x, bed.y, 0, bed.thing))
            spot = self.near(bed.x, bed.y, 4, 0.8) or (bed.x, bed.y)
            aside, along, up = lying(bed.thing.piece)
            cos, sin = math.cos(math.radians(bed.thing.turn)), math.sin(math.radians(bed.thing.turn))
            at = round(bed.x + aside * cos - along * sin, 2), round(bed.y + aside * sin + along * cos, 2)
            return self.settled(one, Place(*spot, toward(*spot, bed.x, bed.y), at=f"in {bed.name}", bed=(*at, (bed.thing.turn + 180) % 360, up)))
        if act.do == "sleep" and goal and goal.thing is not None and goal.thing.role in SAME["bed"]:  # all are taken: "in the bed" would be inside of somebody
            self.note(f"no free bed for {title}: {'they lie' if one.many > 1 else 'lies'} on the ground beside it. furnish(area, 'a bed') brings one", True)
            act, goal = act._replace(how="next to"), goals[n % len(goals)]
        if act.do == "sleep" and act.how in ("on", "upon", "across") and not one.beast and (slabs := [(other, its) for other in goals or [] if other.thing is not None and other.thing.role != "stage" and (its := upon(other.thing.piece))]):
            if free := next(((other, its) for other, its in slabs if (other.x, other.y) not in [seat[:2] for seat in self.used]), None):
                slab, (aside, along, up, feet) = free
                self.used.append(Seat(slab.x, slab.y, 0, slab.thing))
                spot = self.near(slab.x, slab.y, 4, 0.8) or (slab.x, slab.y)
                cos, sin = math.cos(math.radians(slab.thing.turn)), math.sin(math.radians(slab.thing.turn))
                at = round(slab.x + aside * cos - along * sin, 2), round(slab.y + aside * sin + along * cos, 2)
                return self.settled(one, Place(*spot, toward(*spot, slab.x, slab.y), at=f"on {slab.name}", bed=(*at, (slab.thing.turn + feet) % 360, up)))
            self.note(f"somebody lies on the {slabs[0][0].name} already, so {title} {'lie' if one.many > 1 else 'lies'} on the ground beside it", True)
        found, at = None, ""
        if act.do == "spar" and (one.many > 1 or goal and goal.kind == "somebody"):
            found, at = self.sparring(one, n, goal), goal.name if goal else "there" if one.spot else "in the open"
        elif goal and goal.kind == "between":
            found, at = self.at_target(one, goal, "", n), goal.name
        elif goal and goal.kind == "water":
            into = act.how in ("in", "inside", "into") and act.do != "work"  # who washes clothes in the river kneels beside it
            spot = next((spot for ok in (self.wades, self.ground.wet) for other in goals if (spot := self.near(other.x, other.y, 8, CLOSE, ok=ok))), None) if into else None
            if into and not spot:
                self.note(f"the water is too deep to stand in, so {title} {'are' if one.many > 1 else 'is'} at its edge. A stream is shallow", True)
            found = spot and (*spot, toward(*spot, *min(self.shore, key=lambda one: math.dist(one, spot))) + 180)  # and looks to where it is deeper
            spot = spot or next((spot for ok in (self.dry, lambda x, y: True) for other in goals if (spot := self.near(other.x, other.y, 5, CLOSE, ok=ok))), None)  # a stream is so shallow that frogs beside it sat under water
            found, at = found or spot and (*spot, toward(*spot, *min(self.shore, key=lambda one: math.dist(one, spot)))), goal.name
        elif goal and goal.kind == "wood":  # who works there turns to the trees, and all others look out from under them
            spot = next((spot for other in goals if (spot := self.near(other.x, other.y, 5, CLOSE))), None)
            found, at = spot and (*spot, (toward(*spot, *self.frame.middle) + 180 * (act.do == "work")) % 360), goal.name
        elif goal and goal.kind == "road":
            on = 3.4 if act.how in ("on", "in", "along") else 0.0  # who waits by the road looks to whoever comes along it
            ahead = lambda other: (other.x - on * math.sin(math.radians(other.turn)), other.y + on * math.cos(math.radians(other.turn)))
            crowded = lambda other: any(math.dist(ahead(other), somebody[:2]) < 5 for somebody in self.placed) or any(self.gap_to(thing, *ahead(other)) < 1.5 for _, thing in self.things)
            first = self.bends.setdefault(id(one), next((other for other in goals if not crowded(other)), goal))  # a road is long: wolves, a monk and a bandit don't share one bend of it
            found = next(((*spot, other.turn) for other in (first, *goals) if (spot := self.near(*ahead(other), 4, CLOSE))), None)
            at = goal.name
        elif goal and goal.kind == "door" and one.trade != "guard" and act.do != "guard" and one.many == 1 and act.how in ("by", "near", "at", "beside", "next to", ""):
            found, at = self.flanking(goal, n, GAP), goal.name
        elif goal and goal.kind == "thing" and len(goals) > 1 and act.what.endswith("s") and act.how in ("beside", "next to", "by") and (both := self.as_one(goals)) != goal:
            found, at = self.flanking(both, n, 1.6) if one.trade == "guard" else self.at_target(one, both, act.how, n), f"{goal.name.removesuffix('s')}s"
        elif goal and act.do == "guard" and goal.turn is not None:
            two = [other for other in goals if other.kind == "door"] if act.what.endswith("s") else goals[:1]  # "the doors": some at each
            found, at = self.flanking(two[n // 2 % len(two)] if len(two) > 1 else goal, n % 2 + n // 2 // max(1, len(two)) * 2 if len(two) > 1 else n, 1.6), goal.name
        elif goal:
            spread = goals[n % len(goals)] if one.many > 1 and len(goals) > 1 and act.how in ("at", "by", "near", "behind") and goal.kind == "thing" else goal
            found, at = self.at_target(one, spread, act.how, n), goal.name
        elif one.trade == "guard" or act.do == "guard":
            found, at = self.on_guard(one, n)
        elif act.how == doing.APART:
            found, at = self.far_off(), "away from the others"
        elif self.sky and one.trade in ("cook", "servant") and (table := self.thing_targets(("stove", "cauldron", "long table", "table"))):  # they argue where the food is, and not beside the bride
            found, at = self.at_target(one, table[0], "", n), f"at {table[0].name}"
        elif self.sky and one.trade == "bard" and (found := self.as_players(one)):
            at = "at the side"
        elif one.huddle or one.talks and act.do in ("talk", "drink", "laugh", "cheer"):
            found, at = self.in_free_parts(one, n, one.title or None), "in the open"
        elif act.do == "dance" or one.trade in ("jester", "child"):
            found, at = self.in_the_middle(one, n), "in the open middle"
        elif own := self.thing_targets(AT.get(one.trade, ()) or (WORKPLACES if act.do == "work" and self.inside else ())):
            found, at = self.at_target(one, own[n % len(own)] if own[n % len(own)].thing.role == own[0].thing.role else own[0], "", n), f"{'behind' if one.trade in BEHIND else 'at'} {own[0].name}"
        elif one.trade == "servant":
            table = self.thing_targets(("long table", "table", "round table", "bar"))
            found, at = self.at_wall(one, n, self.rulers[0][:2] if self.rulers and n < 2 else (table[n % len(table)].x, table[n % len(table)].y) if table else None), "along the wall"
        elif one.trade in ("beggar", "prisoner") and self.inside:
            corners = [self.frame.at(u, v) for u, v in ((0, -self.frame.broad / 2), (0, self.frame.broad / 2), (self.frame.long, self.frame.broad / 2), (self.frame.long, -self.frame.broad / 2))]
            corners = corners if one.trade == "beggar" else corners[::-1]
            spot = self.near(*corners[n % 4], 8)
            found, at = spot and (*spot, toward(*spot, *self.frame.middle)), "near the entrance" if one.trade == "beggar" else "in the corner"
        found = found or self.in_free_parts(one, n, one.title if one.talks or one.huddle else None)
        if one.row and one.many > 1:
            found = self.in_row(one, n, found, goal.kind if goal else "") or found
        elif one.circle and one.many > 2 and goal and goal.kind == "thing":
            found = self.in_circle(one, n, goal) or found
        if not found:
            self.note(f"no room was left for {title}")
            return None
        # nobody walks onto a thing: the game keeps everybody on the ground, so who wasn't put on the stage has it behind them
        how = "before" if goal and goal.kind == "stage" and act.how in ("on", "at", "in", "") else "at" if goal and goal.kind in ("water", "wood") and act.how in ("on", "in", "under") else act.how or "at"  # whoever stands on a pier that nobody has stands at the water
        return self.settled(one, Place(*found, at=(f"{how} {at}" if goal and goal.kind != "between" and at else at) or "in the open", low=low))

    # ---- on a stage ------------------------------------------------------------------------------------------
    def stage_of(self, goal):
        """The stage that is meant -> (its Thing, the ground within its edge), or None: one of a tileset is ground as any other"""
        return min((one for one in self.stages if self.gap_to(one[0], *goal[:2]) < 0.1), key=lambda one: math.dist((one[0].x, one[0].y), goal[:2]), default=None)

    def stage_under(self, x, y):
        """The stage on which somebody at this spot stands, or None"""
        return stage_below(self.stages, x, y)

    def high_at(self, x, y):
        return boards_at(self.stages, x, y)

    def on_stage(self, stage, one, n, name):
        """A place near the front of it, where players can talk to them from below: nobody gets up there. None: no room is left"""
        thing, (left, low, right, high) = stage
        side = (right - left) / 2 - BODY + 0.05
        gap = min(CLOSE, 2 * side / (one.many - 1)) if one.many > 1 else 0
        want, there = (n - (one.many - 1) / 2) * gap, [*self.people, *self.placed]
        front = min(low + BACK, (low + high) / 2)
        for deep in (front, front + CLOSE) if front + CLOSE < high - BODY else (front,):
            spots = [(abs(k * 0.05 - want), *ontop.corner(thing, (left + right) / 2 + k * 0.05, deep)) for k in range(-int(side / 0.05), int(side / 0.05) + 1)]
            if free := [spot for spot in spots if all(math.dist(spot[1:], other[:2]) >= NARROW for other in there)]:
                _, x, y = min(free)
                return self.settled(one, Place(round(x, 2), round(y, 2), (thing.turn + 180) % 360, at=f"on {name}", up=self.high_at(x, y)))
        return None

    def on_guard(self, one, n):
        """The first two at the way in, two beside the throne, two at each other door, and the others along the walls"""
        posts = self.door_targets()[:1] + self.thing_targets(["throne"])[:1] + self.door_targets()[1:4]
        while n // 2 < len(posts):
            goal = posts[n // 2]
            if found := self.flanking(goal, n % 2, 1.6):
                if math.dist(found[:2], (goal.x, goal.y)) < max(goal.wide, goal.deep) / 2 + (7 if goal.kind == "door" else 3):
                    if all(math.dist(found[:2], other[:2]) > 1.2 for other in self.placed):
                        return found, f"at {goal.name}"
            n += 1
        return (self.at_wall(one, n, None), "along the wall") if self.inside else (self.in_free_parts(one, n, None), "in the open")

    def settled(self, one, place):
        self.placed.append((place.x, place.y, self.of_group(one)))
        if one.rides:
            self.riders.append((place.x, place.y))
        if one.trade == "ruler":
            self.rulers.append((place.x, place.y, place.turn))
        return place

    def at_the_keys(self, goal):
        """The bench that is one piece with an organ or a piano, as things/stately.py makes them, or None. Who sits there looks at the keys, and not where the front of it looks"""
        if goal.thing is None or not doing.IS_KEYED.search(goal.name):
            return None
        piece, turn = goal.thing.piece, math.radians(goal.thing.turn)
        board, under = (self.layout.store.face(piece, 0.1, low, low + 0.015) for low in (0.395, 0.2))  # from its middle to the front, at the height of a seat and between the legs of the bench
        if board is None or under is not None and board - under < 0.3:
            return None
        far = board - 0.16
        seat = Seat(goal.thing.x + far * math.sin(turn), goal.thing.y - far * math.cos(turn), goal.thing.turn % 360, goal.thing, None, False, "bench")
        return None if seat in self.used else seat

    def beside(self, seat):
        """Where somebody stands before sitting down: behind the seat or beside it"""
        way = space.looking(seat.turn)
        spot = None
        for far in (0.9, 0.6, 1.3):
            x, y = seat.x - far * way[0], seat.y - far * way[1]
            spot = spot or self.near(x, y, 0.8, 0.6, 0.3, way=True)
        spot = spot or self.near(seat.x, seat.y, 5, 0.5, 0.3, way=True) or (round(seat.x, 2), round(seat.y, 2))
        self.placed.append((*spot, "seated"))
        return spot

    def route(self, act, titles):
        """The stations of a patrol: [(x, y, turn)]. What was named, else once around the room"""
        spots = []
        whole = not self.inside and not act.stations and re.fullmatch(doing.VILLAGE, act.what)  # past its houses, always to the nearest one that is left
        left = [(goal.x, goal.y) for goal in self.farther_off(act.what)] if whole else []
        while left and len(spots) < MOST_STOPS:
            spots.append(left.pop(left.index(min(left, key=lambda spot: math.dist(spot, spots[-1])) if spots else left[0])))
        if self.roads[1] and act.how in ("along", "on", "in") and doing.by_a_road(act.what, self.named):  # to one of its ends and back
            down = [spot[:2] for at in self.roads[1] if (spot := self.ground.nearest(*at))]
            spots = [down[round(n * (len(down) - 1) / (MOST_STOPS - 1))] for n in range(MOST_STOPS)] if len(down) > MOST_STOPS else down
        for words in act.stations or ((act.what,) if act.what and act.how in ("at", "between", "around") and not whole else ()):
            goals = self.named_target(words, titles) or self.farther_off(words)
            if not goals:
                self.note(f"no {words} is there to patrol to")
                continue
            goal = goals[1] if len(goals) > 1 and spots and act.stations.count(words) > 1 else goals[0]
            if goal.kind in ("wall", "middle", "end") and len(act.stations) < 2:
                continue
            ahead = self.side(goal, "front", 2.0) if goal.kind == "door" else (goal.x, goal.y)
            if act.how == "around" and len(act.stations) < 2:
                far = max(goal.wide, goal.deep) / 2 + 1.5
                spots += [spot for a, b in ((far, 0), (0, far), (-far, 0), (0, -far)) if (spot := self.near(goal.x + a, goal.y + b, 1.5, 0.4, way=True))]
            elif spot := self.near(*ahead, max(goal.wide, goal.deep) / 2 + 3, 0.4, way=True) or goal.kind == "room" and ahead:  # another room is beyond the cells of this one
                spots.append(spot)
        if len(spots) < 2:
            f, side, end = self.frame, max(0.5, self.frame.broad / 2 - 1.6), max(1.0, self.frame.long - 1.6)
            around = [spot for u, v in ((1.8, -side), (f.long / 2, -side), (end, -side), (end, side), (f.long / 2, side), (1.8, side)) if (spot := self.near(*f.at(u, v), 3, 0.4, way=True))]
            if len(act.stations) == 1 and spots and around:  # "walks to the well": from the far side of the place, and back
                around = [max(around, key=lambda spot: math.dist(spot, spots[0]))]
            spots = list(dict.fromkeys([*spots, *around])) or [self.near(*f.middle, 12, 0.4, way=True) or f.middle]
        return [(x, y, toward(x, y, *(spots[n + 1] if n + 1 < len(spots) else spots[n - 1]))) if len(spots) > 1 else (x, y, 0.0) for n, (x, y) in enumerate(spots)]

    def note(self, text, said=True):
        """said: somebody wished for it, so the answer says that it isn't as said. A queen who is only named stands beside her king, and that is nothing that went wrong"""
        text = f"NOT as said: {text}" if said else text
        if text not in self.notes:
            self.notes.append(text)


def is_called(words, title):
    """Whether "the soldiers" are they who are called Soldier"""
    one = lambda text: re.sub(r"(?<=[^s])s$", "", doing.shorter(text)).lower()
    return bool(words and title) and one(words) == one(str(title))


def way_in(start, doors, size):
    """-> (x, y, the way in) where one walks into a place outdoors, or None. start: (x, y, east, north) where players begin there and how they look. size: of the area in meters"""
    x, y, *way = start
    if near := [door for door in doors if math.dist(door[:2], (x, y)) < 8]:
        return *min(near, key=lambda door: math.dist(door[:2], (x, y)))[:2], way
    return (x - 3 * way[0], y - 3 * way[1], way) if min(x, y, size[0] - x, size[1] - y) < 2.5 * TILE else None  # who begins in the middle came through no gate


def places(ground, git_data, store, crowd, tiles, doors=(), first=None, apart=(), taken=(), inside=True, shore=(), gate=None, buildings=(), halls=None, woods=(), roads=((), ())):
    """-> ([[a Place for each] for each Someone], [what couldn't be as wished]). See Company"""
    room = Company(ground, git_data, store, tiles, doors, first, apart, taken, inside, shore, gate, buildings, halls, woods, roads)
    return room.places(crowd), room.notes
