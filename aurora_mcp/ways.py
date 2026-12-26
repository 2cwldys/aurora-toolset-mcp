"""How people walk through an area: how far something is from where they come in, and which way leads there. Engine."""
import heapq
import math

from module_check import load_gff
from terrain import TILE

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


def course(way, at, reach=2.0):
    """The angle in which a way leads at one of its spots: from so many meters before it to as many behind it, for from one spot to the next it only goes straight or aslant"""
    far = lambda side: next((spot for spot in side if math.dist(spot, way[at]) >= reach), side[-1] if side else way[at])
    (x1, y1), (x2, y2) = far(way[:at][::-1]), far(way[at + 1:])
    return math.atan2(y2 - y1, x2 - x1)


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
        heapq.heapify(todo)
        while todo:
            far, here, before = heapq.heappop(todo)
            if here in self.far:
                continue
            self.far[here], self.back[here] = far, before  # (): it begins there
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                there = here[0] + a, here[1] + b
                if there in self.far:
                    continue
                if there not in free:
                    free[there] = self.ground.stands(*self.spot(there)) is not False
                if free[there]:
                    heapq.heappush(todo, (far + math.hypot(a, b) * self.step, there, here))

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
