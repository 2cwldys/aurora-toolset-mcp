"""Plans ground, heights and roads before anything is clicked: which tiles a tileset has, what fits where, and how a road gets there.

A tile is known by its four corners (terrain and height) and what crosses its four edges (road, stream, wall ...). The toolset can
only show a combination that the tileset has a tile for, so all of it can be worked out from the tileset's file."""
import copy
import heapq
import random
import re

import shelf
from module_check import load_gff
from terrain import TILE, buildings

AROUND = ((0, 1), (1, 1), (1, 0), (0, 0))  # corners of a tile, clockwise from the northwest
SIDES = ((0, 1), (1, 0), (0, -1), (-1, 0))  # north, east, south, west: the order of its edges
SIDE_NAMES = ("north", "east", "south", "west")
LIKE = {"paint": '"what": "Water", "box": [2, 2, 5, 5]', "path": '"what": "Road", "tiles": [[0, 2], [7, 5]]', "rooms": '"what": "a hall and three small chambers"', "mood": '"what": "stormy night"',
        "light": '"what": "torchlight", "room": 1', "look": '"what": "trees", "box": [2, 2, 5, 5]', "erase": '"tiles": [[4, 3]]', "remove": '"tiles": [[4, 3]]', "size": '"what": "20 x 16"', "tileset": '"what": "Rural Winter"'}  # for who left something out


def edge(x, y, side):
    """One name for an edge from either of its two tiles: 'h' lies at the south of tile (x, y), 'v' at its west."""
    return [(x, y + 1, "h"), (x + 1, y, "v"), (x, y, "h"), (x, y, "v")][side]


def shape(corners, edges):
    """The same for every height a tile can be lifted to."""
    low = min(h for _, h in corners)
    return tuple((name, h - low) for name, h in corners), tuple(edges)


def turned(four, turns):
    """What is where after quarter turns counterclockwise."""
    return four[turns:] + four[:turns]


class Land:
    """The ground of an area as it could be. Change it, then ask missing() what the tileset has no tile for."""
    def __init__(self, are_data, tileset):
        self.set, self.corner, self.edge, self.fixed = tileset, {}, {}, {}
        self.looks = {}  # {tile: (its number in the tileset, quarter turns)}
        root, _ = load_gff(are_data)
        self.width, self.height = int(root["Width"]), int(root["Height"])
        self.size = self.width, self.height
        for index, tile in enumerate(root["Tile_List"]):
            x, y, number = index % self.width, index // self.width, int(tile["Tile_ID"])
            if number not in tileset.tiles:
                continue
            turn, lift = int(tile["Tile_Orientation"]) % 4, int(tile.get("Tile_Height", 0))
            self.looks[(x, y)] = number, turn
            for (dx, dy), (name, high) in zip(AROUND, turned(tileset.tiles[number], turn)):
                self.corner.setdefault((x + dx, y + dy), (name, high + lift))
            for side, what in enumerate(turned(tileset.edges[number], turn)):
                if what:
                    self.edge[edge(x, y, side)] = what
        for building in buildings(are_data, tileset):
            for spot in building["covers"]:
                self.fixed[tuple(spot)] = building["name"]
        self.remove, self.clear, self.wear = [], [], {}  # tiles whose building goes, that get their plainest look, {tile: what it should show}
        self.place = ""  # words for the kind of place it is
        self.lights, self.mood, self.rooms, self.doors = {}, None, {}, {}  # {tile: its four lights}, words for the whole area, {number of a planned room: its tiles}, {tile: the door for its doorways}
        self.way_in, self.passages = set(), {}  # the tiles of a planned way in, where the door is that leads out; {tile: the looks that let one through}
        self.kinds, self.said = {}, ""  # {number of a planned room: rooms.Kind}, the words for all of them
        self.extras = []  # features that are put there as soon as the ground is right, as for place: stairs, doors and ready-made rooms
        self.was = copy.copy(self.corner), copy.copy(self.edge)

    def inside(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def tiles(self):
        return [(x, y) for y in range(self.height) for x in range(self.width)]

    def corners_of(self, x, y):
        return [self.corner[(x + dx, y + dy)] for dx, dy in AROUND]

    def edges_of(self, x, y):
        return [self.edge.get(edge(x, y, side), "") for side in range(4)]

    def crossings(self):
        """The tiles where a road leads over a stream or over water: where a tileset has no bridges of its own, that is one"""
        said = lambda what: str(self.set.called.get(what, what)).lower()
        wet = re.compile(r"\b(?:streams?|rivers?|brooks?|creeks?|canals?|water)\b")
        roads = {tile for tile in self.tiles() if any("road" in said(what) for what in self.edges_of(*tile) if what)}
        return {tile for tile in roads if any(wet.search(said(what)) for what in self.edges_of(*tile) if what) or all(said(name) == "water" for name, _ in self.corners_of(*tile))}

    def fits(self, x, y, edges=None):
        """Is there a tile for this place as it is now? Under a building nothing may change."""
        if (x, y) in self.fixed:
            now = self.corner, self.edge
            here = self.corners_of(x, y), edges or self.edges_of(x, y)
            self.corner, self.edge = self.was
            before = self.corners_of(x, y), self.edges_of(x, y)
            self.corner, self.edge = now
            return here == before
        return shape(self.corners_of(x, y), edges or self.edges_of(x, y)) in self.set.shapes

    def missing(self):
        """[(tile, why)]: places that would have no tile."""
        out = []
        for x, y in self.tiles():
            if self.fits(x, y):
                continue
            if (x, y) in self.fixed:
                out.append(((x, y), f"{self.fixed[(x, y)]} stands there"))
                continue
            corners = [f"{side} {name}" + (f" {high}" if len({h for _, h in self.corners_of(x, y)}) > 1 else "")
                       for side, (name, high) in zip(("NW", "NE", "SE", "SW"), self.corners_of(x, y))]
            crossing = [f"{what} to the {side}" for side, what in zip(SIDE_NAMES, self.edges_of(x, y)) if what]
            out.append(((x, y), "no tile has " + ", ".join(corners) + (" with " + ", ".join(crossing) if crossing else "")))
        return out

    # ---- changing it ---------------------------------------------------
    def paint(self, corners, name):
        for spot in corners:
            self.corner[spot] = (name, self.corner[spot][1])

    def set_heights(self, heights):
        """{corner: level}. Next to them the ground follows, as in the toolset: neighbours never differ by more than one level."""
        if not self.set.heights:
            raise ValueError("This tileset is flat: its ground can't be raised or lowered")
        for spot, high in heights.items():
            self.corner[spot] = (self.corner[spot][0], max(0, high))
        todo, keep = list(heights), set(heights)
        while todo:
            x, y = todo.pop()
            high = self.corner[(x, y)][1]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    spot = (x + dx, y + dy)
                    if spot not in self.corner or spot in keep:
                        continue
                    name, now = self.corner[spot]
                    to = min(max(now, high - 1), high + 1)
                    if to != now:
                        self.corner[spot] = (name, to)
                        todo.append(spot)

    def link(self, tiles, what):
        """Lead a road, stream or wall from the middle of each tile to the next one."""
        for (x, y), (x2, y2) in zip(tiles, tiles[1:]):
            if (x2 - x, y2 - y) not in SIDES:
                raise ValueError(f"({x}, {y}) and ({x2}, {y2}) aren't next to each other")
            self.edge[edge(x, y, SIDES.index((x2 - x, y2 - y)))] = what

    def route(self, start, end, what, straight=0.3):
        """The shortest way for a road or such, over slopes only where the tileset has a tile for it: (tiles, None). If there is none,
        (None, the nearest tile it could reach). It may use pieces of the same kind that are there already, which costs less."""
        if not self.inside(*start) or not self.inside(*end):
            raise ValueError(f"A path runs from tile to tile inside the area, 0 to {self.width - 1} and 0 to {self.height - 1}")

        def with_edges(tile, sides):
            edges = self.edges_of(*tile)
            for side in sides:
                if side is not None:
                    if edges[side] not in ("", what):
                        return None
                    edges[side] = what
            return edges
        queue, seen = [(0, 0, start, None, (start,))], set()
        count = 0
        while queue:
            cost, _, tile, came, way = heapq.heappop(queue)
            if tile == end:
                edges = with_edges(tile, [came])
                if edges and self.fits(*tile, edges):
                    return list(way), None
                continue
            if (tile, came) in seen:
                continue
            seen.add((tile, came))
            for side, (dx, dy) in enumerate(SIDES):
                to = tile[0] + dx, tile[1] + dy
                if side == came or not self.inside(*to) or to in way:
                    continue
                edges = with_edges(tile, [came, side])
                if not edges or not self.fits(*tile, edges):
                    continue
                there = self.edge.get(edge(*tile, side)) == what
                bend = straight if came is not None and side != (came + 2) % 4 else 0
                count += 1
                heapq.heappush(queue, (cost + (0.2 if there else 1) + bend, count, to, (side + 2) % 4, (*way, to)))
        reached = [t for t, came in seen if came is not None and self.fits(*t, with_edges(t, [came]) or ["?"] * 4)]
        return None, min(reached, key=lambda t: abs(t[0] - end[0]) + abs(t[1] - end[1]), default=None)

    # ---- buildings and features ------------------------------------------
    def covers(self, group, x, y, turns):
        """{tile of the area: number of the tile that lies there} for a feature or group whose first tile is at x, y"""
        place = {}
        for index, number in enumerate(self.set.group_tiles[group]):
            if number < 0:
                continue
            dx, dy = index % self.set.groups[group]["columns"], index // self.set.groups[group]["columns"]
            for _ in range(turns):
                dx, dy = -dy, dx
            place[(x + dx, y + dy)] = number
        return place

    def put(self, group, x, y, turns):
        """Now it stands there, and the terrain below and what crosses the edges follow. Ask group_problem() first"""
        for spot, number in self.covers(group, x, y, turns).items():
            for (a, b), (name, _) in zip(AROUND, turned(self.set.tiles[number], turns)):
                self.corner[(spot[0] + a, spot[1] + b)] = name, self.corner[(spot[0] + a, spot[1] + b)][1]
            for side, what in enumerate(turned(self.set.edges[number], turns)):
                self.edge.pop(edge(*spot, side), None)
                if what:
                    self.edge[edge(*spot, side)] = what
            self.fixed[spot], self.looks[spot] = self.set.groups[group]["name"], (number, turns)

    def group_problem(self, group, x, y, turns, exact=False):
        """Why a feature or group can't stand there with this turn, or None if it can. Like the toolset, it changes the terrain below
        and lets the tiles around follow: a gate brings the ends of its wall along. Heights stay. exact: only if everything around fits already."""
        place = self.covers(group, x, y, turns)
        if outside := [spot for spot in place if not self.inside(*spot)]:
            return f"it needs {len(place)} tiles and {outside[0]} is outside the area"
        if taken := sorted({self.fixed[spot] for spot in place if spot in self.fixed}):
            return f"{' and '.join(filter(None, (', '.join(taken[:-1]), taken[-1])))} {'stand' if taken[1:] else 'stands'} there"
        lifts, new, below, reasons = set(), {}, {}, []
        for spot, number in place.items():
            corners, edges = turned(self.set.tiles[number], turns), turned(self.set.edges[number], turns)
            lifts.add(min(h for _, h in self.corners_of(*spot)) - min(h for _, h in corners))
            here = self.corners_of(*spot)
            if shape(corners, "")[0] != shape(here, "")[0]:
                want = ", ".join(f"{side} {name} {high}" for side, (name, high) in zip(("NW", "NE", "SE", "SW"), corners))
                have = ", ".join(f"{side} {name} {high}" for side, (name, high) in zip(("NW", "NE", "SE", "SW"), self.corners_of(*spot)))
                reasons.append(f"the ground of tile {spot} doesn't fit: it needs {want} and has {have}")
                if exact or [h - min(h for _, h in corners) for _, h in corners] != [h - min(h for _, h in here) for _, h in here]:
                    return reasons[-1]
                below.update({(spot[0] + a, spot[1] + b): (name, now[1]) for (a, b), (name, _), now in zip(AROUND, corners, here)})
            for side, (dx, dy) in enumerate(SIDES):
                if (spot[0] + dx, spot[1] + dy) in place:
                    continue
                if (here := self.edge.get(edge(*spot, side), "")) != edges[side]:
                    new[edge(*spot, side)] = (spot[0] + dx, spot[1] + dy), edges[side], (
                        f"at the {SIDE_NAMES[side]} of tile {spot} it needs {edges[side] or 'nothing crossing'}, and there is {here or 'nothing'}")
        if len(lifts) > 1:
            return "its tiles would lie at different heights"
        reasons += [why for _, _, why in new.values()]
        if exact or not reasons:
            return reasons[0] if reasons else None
        before = self.corner, self.edge
        self.corner, self.edge = {**self.corner, **below}, {**self.edge, **{line: what for line, (_, what, _) in new.items()}}
        try:
            around = {(a + dx, b + dy) for a, b in place for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(place)
            return reasons[0] if any(self.inside(*spot) and not self.fits(*spot) for spot in around) else None
        finally:
            self.corner, self.edge = before

    def comes_along(self, group, x, y, turns):
        """What changes around a feature or group that stands there, in words, or "" if all of it fits already. "It needs wall1, and there is nothing" is why
        it could not stand there; where it can, whoever reads that goes and repairs a gate that is as it should be."""
        place, goes, ends, ground = self.covers(group, x, y, turns), {}, {}, set()
        for spot, number in place.items():
            corners, edges = turned(self.set.tiles[number], turns), turned(self.set.edges[number], turns)
            if shape(corners, "")[0] != shape(self.corners_of(*spot), "")[0]:
                ground |= {name for name, _ in corners}
            for side, (dx, dy) in enumerate(SIDES):
                here = self.edge.get(edge(*spot, side), "")
                if (spot[0] + dx, spot[1] + dy) not in place and here != edges[side]:
                    for what, where in ((edges[side], goes), (here, ends)):
                        if what:
                            where.setdefault(what, []).append(SIDE_NAMES[side])
        said = [f"{what} goes on from it to the {' and '.join(sides)}" for what, sides in goes.items()]
        said += [f"{what} ends at its {' and '.join(sides)}" for what, sides in ends.items()]
        return ", ".join(said + [f"the ground under it is {' and '.join(sorted(ground))} now"] * bool(ground))

    def prepared(self, group, x, y, turns):
        """This land with the heights and terrain the building needs there, as a new Land, or None if its tiles can't lie there. The tileset
        may still have no tiles for it: ask missing()."""
        want = {}
        for spot, number in self.covers(group, x, y, turns).items():
            if not self.inside(*spot) or spot in self.fixed:
                return None
            for (a, b), corner in zip(AROUND, turned(self.set.tiles[number], turns)):
                if want.setdefault((spot[0] + a, spot[1] + b), corner) != corner:
                    return None
        lifts = sorted(self.corner[s][1] - h for s, (_, h) in want.items())
        lift = max(0, lifts[len(lifts) // 2], *(-h for _, h in want.values()))  # as little change as possible
        goal = copy.copy(self)
        goal.corner, goal.edge, goal.fixed = dict(self.corner), dict(self.edge), dict(self.fixed)
        for spot, (name, _) in want.items():
            goal.corner[spot] = name, goal.corner[spot][1]
        if any(goal.corner[s][1] != h + lift for s, (_, h) in want.items()):
            goal.set_heights({s: h + lift for s, (_, h) in want.items()})
        return goal

    def moved(self, group, x, y, turns):
        """(how many corners get another ground when this stands there, whether it brings water to where there is none)"""
        want = {(spot[0] + a, spot[1] + b): name for spot, number in self.covers(group, x, y, turns).items() for (a, b), (name, _) in zip(AROUND, turned(self.set.tiles[number], turns))}
        wet = {at for at, name in want.items() if re.search("water|sea", name, re.I)}
        return sum(self.corner[at][0] != name for at, name in want.items()), bool(wet) and not any(self.corner[at][0] == want[at] for at in wet)

    def spots_for(self, group):
        """[(x, y, turns)] where it fits. If it fits somewhere without any change around it, such as a gate in a wall, only those."""
        every = [(x, y, turns) for x, y in self.tiles() for turns in range(4) if not self.group_problem(group, x, y, turns)]
        return [spot for spot in every if not self.group_problem(group, *spot, exact=True)] or every

    def ready(self, group, x, y, turns):
        """The land with the ground this building needs there, if the tileset has tiles for all of it"""
        try:
            goal = self.prepared(group, x, y, turns)
        except ValueError:
            return None
        return goal if goal and not goal.missing() and not goal.group_problem(group, x, y, turns) else None

    def room_for(self, group):
        """[(x, y, turns)] wherever it can stand, also where the ground is made ready for it first"""
        return [(x, y, turns) for x, y in self.tiles() for turns in range(4) if not self.group_problem(group, x, y, turns) or self.ready(group, x, y, turns)]

    # ---- what to click -----------------------------------------------------
    def clicks(self):
        """[(brush, button, [(x, y) in meters with the height of the ground there])] from the ground as it was to what it should be."""
        before, crossing = self.was
        out, now = [], dict(before)
        if gone := [e for e in sorted(crossing) if e not in self.edge]:
            out.append(("Eraser", "left", [self.middle_of(e) for e in gone]))
        if self.remove:
            out.append(("Eraser", "left", [((x + 0.5) * TILE, (y + 0.5) * TILE, before[(x, y)][1]) for x, y in self.remove]))
        for name in sorted(dict.fromkeys(n for n, _ in self.corner.values()), key=self.set.usual["default"].lower().__eq__):  # rock last: the toolset never gives up the last spot of floor
            if spots := [s for s in sorted(self.corner) if self.corner[s][0] == name != before[s][0]]:
                out.append((name, "left", [(x * TILE, y * TILE, before[(x, y)][1]) for x, y in spots]))
        heights = {s: h for s, (_, h) in now.items()}
        for step, button in ((1, "left"), (-1, "right")):  # level by level, so that no slope is ever too steep
            spots, tops = [], range(0, 40) if step > 0 else range(40, 0, -1)
            for high in tops:
                for s in sorted(self.corner):
                    if heights[s] == high and (self.corner[s][1] - high) * step > 0:
                        spots.append((s[0] * TILE, s[1] * TILE, high))
                        heights[s] = high + step
            if spots:
                out.append(("Raise/Lower", button, spots))
        for what in dict.fromkeys(self.edge.values()):
            lines = [e for e in sorted(self.edge) if self.edge[e] == what != crossing.get(e)]
            if lines:
                out.append((what, "left", [self.middle_of(e) for e in lines]))
        return out

    def middle_of(self, line):
        """The middle of an edge, in meters, and its height level."""
        x, y, direction = line
        other = (x + 1, y) if direction == "h" else (x, y + 1)
        return (x + other[0]) / 2 * TILE, (y + other[1]) / 2 * TILE, (self.corner[(x, y)][1] + self.corner[other][1]) / 2

    def high_at(self, x, y):
        """Height level of the ground at a spot given in meters."""
        col, row = min(int(x // TILE), self.width - 1), min(int(y // TILE), self.height - 1)
        a, b = x / TILE - col, y / TILE - row
        nw, ne, se, sw = (h for _, h in self.corners_of(col, row))
        return (sw * (1 - a) + se * a) * (1 - b) + (nw * (1 - a) + ne * a) * b

    def differs(self, other):
        """What is not yet as in another Land: corners and edges."""
        return ([s for s in self.corner if self.corner[s] != other.corner.get(s)]
                + [e for e in {*self.edge, *other.edge} if self.edge.get(e) != other.edge.get(e)])

    def plan(self, steps):
        """Change it by steps in words, see shape_terrain. -> [what was decided on the way]"""
        notes = []
        for number, step in enumerate(steps, 1):
            try:
                self._step(step, notes)
            except (ValueError, KeyError, TypeError) as err:
                like = f'{err} is missing, such as {{"do": "{step.get("do")}", {LIKE.get(step.get("do"), LIKE["paint"])}}}' if isinstance(err, KeyError) else err
                raise ValueError(f"Step {number}: {like}. Nothing was changed.") from err
        for thing in self.extras:
            if why := self.group_problem(self.group_of(thing), thing["x"], thing["y"], thing["turns"], exact=True):
                raise ValueError(f"A later step takes the ground from {thing['what']} at tile ({thing['x']}, {thing['y']}): {why}. Nothing was changed.")
        return notes

    def group_of(self, thing):
        import tilebook
        return tilebook.find(self.set, thing["what"])[0]["group"]

    def finished(self):
        """How it looks with the features on it that are put there at the end"""
        goal = copy.copy(self)
        goal.corner, goal.edge, goal.fixed, goal.looks = dict(self.corner), dict(self.edge), dict(self.fixed), dict(self.looks)
        for thing in self.extras:
            goal.put(self.group_of(thing), thing["x"], thing["y"], thing["turns"])
        return goal

    def _name(self, what, among):
        plain = lambda text: str(text).lower().replace(" ", "").replace("_", "")
        called = self.set.called
        hits = [n for n in among if plain(what) in (plain(n), plain(called.get(n.lower(), n)))]
        if not hits:
            raise ValueError(f"This tileset has no {what!r} here. It has: {', '.join(called.get(n.lower(), n) for n in among)}")
        return hits[0].lower()

    def _corners(self, step):
        if box := step.get("box"):
            x1, y1, x2, y2 = (int(v) for v in box)
            spots = [(x, y) for x in range(min(x1, x2), max(x1, x2) + 1) for y in range(min(y1, y2), max(y1, y2) + 1)]
        else:
            spots = [(int(x), int(y)) for x, y, *_ in step["corners"]]
        if bad := [s for s in spots if s not in self.corner]:
            raise ValueError(f"{bad[0]} is outside. Corners go from (0, 0) to ({self.width}, {self.height})")
        return spots

    def standing_on(self, tile):
        """All tiles of the building or feature on a tile"""
        name, out, todo = self.fixed[tile], set(), [tile]
        while todo:
            x, y = todo.pop()
            if (x, y) not in out and self.fixed.get((x, y)) == name:
                out.add((x, y))
                todo += [(x + dx, y + dy) for dx, dy in SIDES]
        return out

    def one_tile_each(self, x1, y1, x2, y2):
        """A tile of each building and feature that stands in a box, two boats are two of them"""
        out, seen = [], set()
        for tile in sorted(self.fixed):
            if x1 <= tile[0] < x2 and y1 <= tile[1] < y2 and tile not in seen:
                out.append(tile)
                seen |= self.standing_on(tile)
        return out

    def _tiles(self, step):
        """The tiles a step is about: single ones, those of a room, or those within the corners of a box. A room is known by its number in this plan, or by one of its tiles"""
        if step.get("room") is not None:
            if isinstance(step["room"], (list, tuple)):
                import roomsense
                tile = tuple(int(v) for v in step["room"])
                if not (hits := [tiles for tiles in (self.rooms or roomsense.found(self)).values() if tile in tiles]):
                    raise ValueError(f"Tile {tile} isn't in a room")
                return sorted(min(hits, key=len))
            if int(step["room"]) not in self.rooms:
                raise ValueError(f"There is no room {step['room']}: " + (f"this plan has 1 to {len(self.rooms)}" if self.rooms else "only a step \"rooms\" before it in the same call gives them numbers"))
            return sorted(self.rooms[int(step["room"])])
        if "tiles" in step and "box" not in step:
            tiles = [(int(x), int(y)) for x, y in step["tiles"]]
            if bad := [t for t in tiles if not self.inside(*t)]:
                raise ValueError(f"Tile {bad[0]} is outside. Tiles go from (0, 0) to ({self.width - 1}, {self.height - 1})")
            return tiles
        if "box" not in step and "corners" not in step:
            return self.tiles()
        spots = set(self._corners(step))
        return [t for t in self.tiles() if all((t[0] + a, t[1] + b) in spots for a, b in AROUND)]

    def _step(self, step, notes):
        do = step["do"]
        if not step.get("what") and (said := next((step[key] for key in ("value", "text", "words", "name") if step.get(key)), None)):  # what small models call it
            step = {**step, "what": said}
        if do == "paint":
            self.paint(self._corners(step), self._name(step["what"], self.set.terrains))
        elif do in ("raise", "lower"):
            by = int(step.get("height") or 1) * (1 if do == "raise" else -1)
            self.set_heights({s: self.corner[s][1] + by for s in self._corners(step)})
        elif do == "level":
            spots = self._corners(step)
            if any(len(one) > 2 for one in step.get("corners") or ()):  # each has a level of its own
                own = {(int(one[0]), int(one[1])): int(one[2] if len(one) > 2 else self.corner[(int(one[0]), int(one[1]))][1]) for one in step["corners"]}
                self.set_heights(own)
                notes.append(f"{len(own)} corners with a height of their own, {min(own.values())} to {max(own.values())}")
                return
            heights = sorted(self.corner[s][1] for s in spots)
            high = heights[len(heights) // 2] if step.get("height") is None else int(step["height"])
            self.set_heights({s: high for s in spots})
            notes.append(f"leveled at height {high}")
        elif do == "path":
            what = self._name(step["what"], self.set.crossers)
            stops = [tuple(int(v) for v in t) for t in step["tiles"]]
            way = stops[:1]
            for a, b in zip(stops, stops[1:]):
                leg, near = self.route(a, b, what)
                if not leg:
                    raise ValueError(f"no way for {what} from {a} to {b}: the tileset has no fitting tiles, or something is in the way. "
                                     + (f"It could get to {near}" if near else f"It can't even leave {a}"))
                self.link(leg, what)
                way += leg[1:]
            notes.append(f"{what} over tiles " + " ".join(f"({x},{y})" for x, y in way))
        elif do == "rooms":
            self.said = str(step["what"])
            made = shelf.planner().rooms(self, self.said, step.get("box"))
            self.rooms, self.doors, self.way_in, self.passages, self.kinds = made.rooms, made.doors, made.way_in, made.passages, made.kinds
            notes += made.said
            self.extras += made.extras
        elif do == "mood":
            self.mood, self.place = str(step["what"]), str(step.get("place") or "")
        elif do == "light":
            import moods
            tiles, (main, second, lamp) = self._tiles(step), moods.lights(step["what"])
            self.lights.update(dict.fromkeys(tiles, (main[0], second[0], lamp[0], lamp[0])))
            notes.append(f"light {step['what']} on {len(tiles)} tiles")
        elif do == "erase":
            tiles = {tuple(int(v) for v in t) for t in step["tiles"]}
            for x, y in tiles:
                for side in range(4):
                    self.edge.pop(edge(x, y, side), None)
        elif do == "remove":
            for tile in {tuple(int(v) for v in t) for t in step["tiles"]}:
                if tile not in self.fixed:
                    raise ValueError(f"no feature or building stands on tile {tile}. area_map lists them")
                name = self.fixed[tile]
                self.remove.append(tile)
                for spot in self.standing_on(tile):
                    del self.fixed[spot]
                notes.append(f"{name} on tile {tile} goes")
        elif do == "clear":
            self.clear += [t for t in self._tiles(step) if t not in self.fixed and t not in self.clear]
        elif do == "look":
            what, share = str(step["what"]).lower().strip(), float(step.get("share") or 1)
            tiles = [t for t in self._tiles(step) if t not in self.fixed]
            if what == "bare":
                self.clear += [t for t in tiles if t not in self.clear]
            else:  # always the same ones for the same place, so that a plan is what gets built
                chosen = random.Random(f"{what}{tiles}").sample(tiles, max(1, round(len(tiles) * min(1, share)))) if tiles else []
                self.wear.update({t: what for t in chosen})
        else:
            raise ValueError(f"do is paint, raise, lower, level, path, rooms, mood, light, erase, remove, clear or look, not {do!r}")

    def as_tiles(self, looks=None):
        """[(x, y, tile, quarter turns, meters up)], to draw it. Where the ground changes, any look that fits: the toolset deals them at random."""
        out = []
        for x, y in self.tiles():
            corners, edges = self.corners_of(x, y), self.edges_of(x, y)
            fits = self.set.shapes.get(shape(corners, edges), [])
            now = self.looks.get((x, y))
            if (x, y) not in self.fixed and now not in fits or (x, y) in (looks or {}):
                now = (looks or {}).get((x, y)) or (fits[(x * 7 + y * 13) % len(fits)] if fits else None)
            if now:
                own = min(h for _, h in self.set.tiles[now[0]])
                out.append((x, y, *now, (min(h for _, h in corners) - own) * self.set.step))
        return out

    # ---- in words ------------------------------------------------------------
    def picture(self):
        """Text maps: the corners with height, and one of what crosses the tiles."""
        names = sorted({name for name, _ in self.corner.values()})
        marks = {n: "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i % 26] for i, n in enumerate(names)}
        lines = ["Corners (letter = terrain, digit = height level):"]
        lines += [f"{y:>3} " + " ".join(f"{marks[self.corner[(x, y)][0]]}{self.corner[(x, y)][1] or ' '}" for x in range(self.width + 1))
                  for y in range(self.height, -1, -1)]
        lines += ["    " + " ".join(f"{x:<2}" for x in range(self.width + 1)), "Key: " + ", ".join(f"{m} = {self.set.called.get(n, n)}" for n, m in marks.items())]
        for what in sorted(set(self.edge.values())):
            lines.append(f"{self.set.called.get(what, what)}, tile by tile (its lines go to the sides it crosses):")
            for y in range(self.height - 1, -1, -1):
                lines.append(f"{y:>3} " + "".join(LINES[sum(1 << side for side in range(4) if self.edge.get(edge(x, y, side)) == what)]
                                                  for x in range(self.width)))
        return "\n".join(lines)


LINES = "·╵╶└╷│┌├╴┘─┴┐┤┬┼"  # by which sides are crossed: 1 north, 2 east, 4 south, 8 west
