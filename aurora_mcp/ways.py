"""How people walk through an area: how far something is from where they come in, and which way leads there. Engine."""
import collections
import heapq
import math

import walk
from module_check import load_gff
from shelf import Hook
from terrain import TILE

WALKERS = Hook("ways.WALKERS", tools=False)  # libraries that know who walks about once the game runs, see strolling: walkers({name: bytes} of the module, area, haks) -> {"creature/3": {"day": [station], "night": .., "pace": meters a second}}

FOUR = ((1, 0), (-1, 0), (0, 1), (0, -1))
SEARCHED = 60000  # spots at most, for one narrow way
ROUND = 3.0  # meters. A narrow way that saves less than that is none
DOORWAY_SHUT = 1.6  # meters around the middle of a door that stays shut: as wide as the doorways of the tilesets, so nobody gets by beside it
STEP = TILE / 14  # meters. Shorter than the room that somebody needs (twice walk.ROOM), so no step goes over a fence, and short enough for a doorway. It fits into a tile, so equal tiles are looked at once


def entrances(root, code, files, entry=None):
    """Where players come in: at the start of the module, and through doors and transitions from other areas. entry: plans.Plan.entry, where they will begin in the first area of a module. While that
    is only shown the module names none yet, and what is shown shall be what is made"""
    spots, areas = [], [name[:-4].lower() for name in files if name.endswith(".are")]
    start = load_gff(files["module.ifo"])[0] if "module.ifo" in files else {}
    if (first := str(start.get("Mod_Entry_Area", "")).lower()) == code.lower():
        spots.append((float(start["Mod_Entry_X"]), float(start["Mod_Entry_Y"])))
    elif entry and first not in areas and areas[0] == code.lower():
        spots.append(tuple(entry(code)[1:3]))
    for one in root.get("Door List") or ():
        if str(one.get("LinkedTo", "")):
            spots.append((float(one["X"]), float(one["Y"])))
    for one in root.get("TriggerList") or ():
        if int(one.get("Type", 0)) == 1 and (corners := one.get("Geometry")):
            middle = [sum(float(corner[f"Point{axis}"]) for corner in corners) / len(corners) for axis in "XY"]
            spots.append((float(one["XPosition"]) + middle[0], float(one["YPosition"]) + middle[1]))
    return spots


def parted(ground, feet, reach=12.0, least=1.5):
    """Whether things on these feet, each as walk.Walk.things has them, would cut off a piece of the ground that is one now. So many meters around them the way past them has to lead, for one that goes around half the area is none.
    least: a corner of fewer square meters isn't missed"""
    middle = [sum(foot[n] for foot in feet) / len(feet) for n in (0, 1)]
    far = max(math.dist(foot[:2], middle) for foot in feet) + reach
    col, row, many = int(middle[0] // STEP), int(middle[1] // STEP), math.ceil(far / STEP)
    spot = lambda one: ((one[0] + 0.5) * STEP, (one[1] + 0.5) * STEP)
    near = [thing for thing in ground.things if math.dist(thing[:2], middle) < far + 15]
    free = {one for a in range(-many, many + 1) for b in range(-many, many + 1) if math.hypot(a, b) <= many and ground.stands(*spot(one := (col + a, row + b))) is not False and all(walk.away(thing, *spot(one)) >= walk.SLIM for thing in near)}

    def parts(cells):
        left, out = set(cells), []
        while left:
            part = [left.pop()]
            for one in part:
                new = {(one[0] + a, one[1] + b) for a, b in FOUR} & left
                left -= new
                part += new
            out.append(part)
        return out
    still = {one for one in free if all(walk.away(foot, *spot(one)) >= walk.ROOM for foot in feet)}
    return any(sum(len(part) * STEP ** 2 >= least for part in parts(still.intersection(whole))) > 1 for whole in parts(free))


def strolling(files, area, haks):
    """Who walks about in an area by all that libraries know: {"creature/3": {"day": [station], "night": [station], "pace": meters a second}}. A station is [x, y, how many degrees from north they look there or None], and
    [.., {"does": the movement in the models that shows what they do there, "on": whether they are on the spot itself, such as a seat, "up": meters above the floor}] if they do something. A library may know only the
    day or only the night of somebody. Whoever has no other place at night stays with that of the day, and without one by day they are where they were put"""
    out = {}
    for walkers in WALKERS:
        for key, its in walkers(files, area, haks).items():
            out[key] = {**its, **out.get(key, {})}
    return {key: {"day": [], **its, "night": its.get("night", its.get("day", []))} for key, its in out.items()}


def course(way, at, reach=2.0):
    """The angle in which a way leads at one of its spots: from so many meters before it to as many behind it, for from one spot to the next it only goes straight or aslant"""
    far = lambda side: next((spot for spot in side if math.dist(spot, way[at]) >= reach), side[-1] if side else way[at])
    (x1, y1), (x2, y2) = far(way[:at][::-1]), far(way[at + 1:])
    return math.atan2(y2 - y1, x2 - x1)


def between(ground, start, goal, known=None, reach=2.5, leaves=0.0, shut=()):
    """The spots at which somebody turns who walks from one place to another, both with it: as straight as the walls let them. [] if no way leads there. ground: a walk.Walk, known: {} that several such questions
    share, so each spot of the ground is looked at once. Where no way is wide enough for everybody, a narrow one counts that a person gets through. reach: whoever is sent to a spot in a wall goes as near to it as that. leaves: and whoever stands in one gets out of it so far, for a door hangs deep in its wall. shut: [(x, y)] of the doors that stay shut, through which no way leads"""
    barred = lambda x, y: any(math.dist((x, y), door) < DOORWAY_SHUT for door in shut)
    known, cell, spot = {} if known is None else known, lambda at: (int(at[0] // STEP), int(at[1] // STEP)), lambda one: ((one[0] + 0.5) * STEP, (one[1] + 0.5) * STEP)

    def open_(one):
        if one not in known:
            known[one] = ground.stands(*spot(one)) is not False
        return known[one] and not barred(*spot(one))  # known is only the ground, for a door may be open the next time

    def beside(at, reach=reach):
        (col, row), many = cell(at), math.ceil(reach / STEP)
        around = sorted((math.dist(spot((col + a, row + b)), at), (col + a, row + b)) for a in range(-many, many + 1) for b in range(-many, many + 1))
        return next((one for far, one in around if far <= reach and open_(one)), None)

    def clear(a, b):
        steps = math.ceil(math.dist(a, b) / STEP * 2) or 1
        return all(through(a[0] + (b[0] - a[0]) * n / steps, a[1] + (b[1] - a[1]) * n / steps) for n in range(1, steps))
    through = lambda x, y: open_(cell((x, y)))
    begin, end = beside(start, max(reach, leaves)), beside(goal)
    if not begin or not end:
        return []
    left = lambda one: (max(dx := abs(one[0] - end[0]), dy := abs(one[1] - end[1])) + (math.sqrt(2) - 1) * min(dx, dy))
    todo, far, back = [(left(begin), begin)], {begin: 0.0}, {begin: None}
    done = set()
    while todo:
        _, here = heapq.heappop(todo)
        if here == end:
            break
        if here in done:
            continue
        done.add(here)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            there, so_far = (here[0] + a, here[1] + b), far[here] + math.hypot(a, b)
            if so_far < far.get(there, math.inf) and open_(there):
                far[there], back[there] = so_far, here
                heapq.heappush(todo, (so_far + left(there), there))
    steps, slips = [], getattr(ground, "slips", None)
    if slips and shut:
        slips = lambda x, y, wide=slips: wide(x, y) and not barred(x, y)
    if here != end:
        thin = narrow(slips, [end], lambda one: one in done) if slips else []
        if not thin:
            return []
        steps, end = [((a + 0.5) * STEP / 2, (b + 0.5) * STEP / 2) for a, b in thin], (thin[-1][0] // 2, thin[-1][1] // 2)
        through = slips
    while end:
        steps.append(spot(end))
        end = back[end]
    steps, out = [*steps[::-1], goal if clear(steps[0], goal) else steps[0]], [start if clear(steps[-1], start) else steps[-1]]
    for before, after in zip(steps, steps[1:]):  # a corner stays only where the straight way would go through something
        if not clear(out[-1], after) and before != out[-1]:
            out.append(before)
    return [*out, steps[-1]] if steps[-1] != out[-1] else out


def narrow(slips, begins, arrived):
    """The spots of a way on which only a slim person gets from one of these cells to one for which arrived(cell) says so, in half steps: [(col, row)]. [] if there is none. Never aslant, so whoever
    knows only whole cells comes from each to the next"""
    todo = collections.deque((2 * col + a, 2 * row + b) for col, row in begins for a in (0, 1) for b in (0, 1))
    came = {one: None for one in todo}
    while todo and len(came) < SEARCHED:
        here = todo.popleft()
        if arrived((here[0] // 2, here[1] // 2)):
            out = [here]
            while came[out[-1]]:
                out.append(came[out[-1]])
            return out[::-1]
        for a, b in FOUR:
            there = here[0] + a, here[1] + b
            if there not in came and slips((there[0] + 0.5) * STEP / 2, (there[1] + 0.5) * STEP / 2):
                came[there] = here
                todo.append(there)
    return []


def before(files):
    """{area: how many areas lie between it and the beginning}, along its doors and transitions. Where no way leads is not in it. It begins where players do, or in the first area while the module names none"""
    codes = [name[:-4] for name in files if name.endswith(".git")]
    roots = {code: load_gff(files[f"{code}.git"])[0] for code in codes}
    tags = {str(one.get("Tag", "")).lower(): code for code in reversed(codes) for part in ("WaypointList", "TriggerList", "Door List") for one in roots[code].get(part) or ()}
    leads = {code: {tags.get(str(one.get("LinkedTo", "")).lower()) for part in ("Door List", "TriggerList") for one in roots[code].get(part) or () if str(one.get("LinkedTo", ""))} - {None, code} for code in codes}
    first = str(load_gff(files["module.ifo"])[0].get("Mod_Entry_Area", "")).lower() if "module.ifo" in files else ""
    todo = [next((code for code in codes if code.lower() == first), codes[0])] if codes else []
    out = {code: 0 for code in todo}
    for code in todo:  # which grows on the way
        for other in sorted(leads[code] - out.keys()):
            out[other] = out[code] + 1
            todo.append(other)
    return out


class Ways:
    """ground: a walk.Walk, or None if nobody knows the ground: then a way is straight"""
    def __init__(self, ground, starts):
        self.ground, self.starts, self.far, self.back = ground, list(starts), {}, {}
        self.thin = {}  # {cell: the spot in it where a slim person gets through}, for its middle may lie beside the stairs
        self.guessed = not self.starts  # whether nobody knows where they come in
        if not ground:
            return
        self.step = STEP
        if not self.starts:  # nobody knows where they come from: from the lowest open corner
            self.starts = [spot for x in range(5, int(ground.width * TILE), 5) for y in range(5, int(ground.height * TILE), 5) if ground.stands(*(spot := (float(x), float(y))))][:1]
        self.walk()

    def cell(self, x, y):
        return int(x // self.step), int(y // self.step)

    def spot(self, cell):
        return (cell[0] + 0.5) * self.step, (cell[1] + 0.5) * self.step

    def near(self, x, y, reach=4.0):
        """The closest place on a way, for a chest itself stands where nobody walks"""
        col, row = self.cell(x, y)
        many = math.ceil(reach / self.step)
        those = [(col + a, row + b) for a in range(-many, many + 1) for b in range(-many, many + 1) if (col + a, row + b) in self.far]
        return min(those, key=lambda one: math.dist(self.spot(one), (x, y)), default=None)

    def walk(self):
        free, todo = {}, []
        around = range(-math.ceil(2.5 / self.step), math.ceil(2.5 / self.step) + 1)  # a door itself stands where nobody walks
        for x, y in self.starts:
            col, row = self.cell(x, y)
            for a in around:
                for b in around:
                    if self.ground.stands(*self.spot((col + a, row + b))):
                        todo.append((math.hypot(a, b) * self.step, (col + a, row + b), ()))
        self.spreads(todo, free)
        if slips := getattr(self.ground, "slips", None):
            self.squeezes(slips, free)

    def spreads(self, todo, free):
        """Over all the ground that is wide enough, from what is to do -> the cells that are new"""
        new = []
        heapq.heapify(todo)
        while todo:
            far, here, before = heapq.heappop(todo)
            if here in self.far:
                continue
            self.far[here], self.back[here] = far, before  # (): it begins there
            new.append(here)
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                there = here[0] + a, here[1] + b
                if there in self.far:
                    continue
                if there not in free:
                    free[there] = self.ground.stands(*self.spot(there)) is not False
                if free[there]:
                    heapq.heappush(todo, (far + math.hypot(a, b) * self.step, there, here))
        return new

    def squeezes(self, slips, free):
        """And on through what is narrow, such as the stairs of a ship: along all walls in half steps, and what leads to more ground or is much shorter than the way around belongs to the ways from now on"""
        half, came, todo, new = self.step / 2, {}, collections.deque(), [*self.far]
        cell, spot = lambda one: (one[0] // 2, one[1] // 2), lambda one: ((one[0] + 0.5) * half, (one[1] + 0.5) * half)
        while new:
            for col, row in new:
                if any((col + a, row + b) not in self.far for a, b in FOUR):
                    for one in ((2 * col + a, 2 * row + b) for a in (0, 1) for b in (0, 1)):
                        came[one] = None, (col, row), 0
                        todo.append(one)
            new = []
            while todo and not new:
                here = todo.popleft()
                for a, b in FOUR:
                    there = here[0] + a, here[1] + b
                    if there in came or (over := cell(there)) in self.far or not slips(*spot(there)):
                        continue
                    came[there] = here, came[here][1], came[here][2] + 1
                    if over not in free:
                        free[over] = self.ground.stands(*self.spot(over)) is not False
                    if free[over]:  # wide ground to which nobody came so far
                        last = self.joins(here, came, cell, spot)
                        new = self.spreads([(self.far[last] + self.step, over, last)], free)
                        todo.appendleft(here)
                        break
                    todo.append(there)
        for here, (_, root, deep) in came.items():
            for a, b in FOUR[::2]:
                there = here[0] + a, here[1] + b
                if there in came and abs(self.far[root] - self.far[came[there][1]]) > (deep + came[there][2] + 1) * half + ROUND:
                    self.joins(here, came, cell, spot)
                    self.joins(there, came, cell, spot)

    def joins(self, one, came, cell, spot):
        """A narrow way belongs to the ways, from the wide ground up to here -> its last cell"""
        way = [one]
        while cell(way[-1]) not in self.far:
            way.append(came[way[-1]][0])
        last = cell(way.pop())
        for one in reversed(way):
            if (over := cell(one)) != last:
                self.thin[over], self.far[over], self.back[over] = spot(one), self.far[last] + self.step, last
                last = over
        return last

    def map(self, most=60000):
        """{"step": meters between two spots, "there": [x, y, z, ...] of the ground that is reached on foot from where one comes in, "cut": the same of ground where somebody can stand and no way leads}. What stands
        in the area isn't counted. most: spots. A larger area gets every second or third one"""
        cols, rows = (int(side * TILE / self.step) for side in (self.ground.width, self.ground.height))
        each, out = math.ceil(math.sqrt(cols * rows / most)), {"there": [], "cut": []}
        for row in range(0, rows, each):
            for col in range(0, cols, each):
                spot = self.thin.get((col, row)) or self.spot((col, row))
                if (col, row) in self.far or self.ground.stands(*spot):
                    out["there" if (col, row) in self.far else "cut"] += [round(value, 1) for value in (*spot, self.ground.up(*spot) or 0)]
        return {"step": round(self.step * each, 3), **out}

    def meters(self, x, y):
        """From the nearest entrance to that spot, on foot"""
        if self.ground and (cell := self.near(x, y)):
            return self.far[cell]
        return min((math.dist(start, (x, y)) for start in self.starts), default=0.0)

    def way(self, x, y):
        """The spots on the way from the nearest entrance, the entrance first"""
        cell, out = self.near(x, y) if self.ground else None, []
        while cell:
            out.append(self.spot(cell))
            cell = self.back[cell]
        return out[::-1]

    def wide(self, x, y, most=6):
        """How many meters of open ground lie across a spot, at the narrowest. most: so far to each side"""
        col, row = self.cell(x, y)

        def across(a, b):
            step = math.hypot(a, b) * self.step
            open_ = lambda side: next((n for n in range(1, round(most / step) + 1) if (col + side * a * n, row + side * b * n) not in self.far), round(most / step) + 1) - 1
            return (1 + open_(1) + open_(-1)) * step
        return min(across(a, b) for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)))
