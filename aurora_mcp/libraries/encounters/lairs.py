"""Where an ambush lies: the strip of ground that people walk into, and the spots out of their sight from where the others come. All of it is worked out from the area as it is saved: the ways that lead
there, how wide they are, and what stands or rises between somebody who comes along and those who wait. Library "encounters"."""
import contextlib
import functools
import heapq
import math
import re
from typing import NamedTuple

import ambushes
import walk
from terrain import TILE
from ways import course

DEEP = 5.0          # meters of the way that the strip covers, so that nobody runs over it between two looks of the game
WIDE = 20.0         # and across it, if the ground is that open
NEAREST, FARTHEST, BEST = 8.0, 28.0, 13.0  # meters on foot from the strip to where they wait
SEEN = 14.0         # so many meters before the strip people must not see them yet
EYE, HEAD = 1.7, 1.2  # meters over the ground: who looks, and what is seen of who waits
HIDES = 0.8         # a thing at least so wide hides somebody
OPPOSITE = 100      # degrees between two sides
BROAD = 60          # and so many to each side of "from the left"
TURNED = {ambushes.AHEAD: 0, ambushes.LEFT: 90, ambushes.BEHIND: 180, ambushes.RIGHT: -90}  # degrees counterclockwise from the way people walk
THERE = {ambushes.AHEAD: "ahead of them", ambushes.LEFT: "to their left", ambushes.BEHIND: "behind them", ambushes.RIGHT: "to their right"} | {point: point.replace("from", "in") for point in ambushes.POINTS}
APART = 10.0        # meters on the way between two places that are compared, of which there are up to five
ALONE = 20.0        # so far from the next one an ambush is a fight of its own
ENOUGH = 6          # so many spots out of sight are as good as any more of them
# What a place can be called that is the area itself, or all over it: then nobody has to have built it
LAND = re.compile(r"\b(?:forests?|woods?|jungle|caves?|caverns?|crypts?|dungeons?|sewers?|mines?|swamps?|marsh(?:land)?|deserts?|mountains?|hills?|fields?|plains?|grass(?:land)?|meadows?|city|town|village|castle|keep|tower|ruins?|mausoleum|tomb|"
                  r"temple|graveyard|cemetery|island|beach|canyon|valley|lair|maze|labyrinth|area|map|place|wilderness|countryside|highway|roads?|paths?|way|streets?|pass|tunnels?|corridors?|passages?|here|nowhere|anywhere|somewhere|snow|ice)\b", re.I)
PART = re.compile(r"^(?:the\s+)?(?:very\s+|far\s+)*(?P<part>end|back|bottom|top|beginning|start|entrance|entry|mouth|middle|cent(?:er|re)|heart|exit)(?:\s+(?:of|to|into)\s+(?P<of>.+))?$", re.I)
BY_COMPASS = re.compile(rf"(?:the\s+)?(?:far\s+)?(?P<point>{ambushes.A_POINT})(?:\s+(?:part|side|end|half|corner|edge))?(?:\s+of\s+(?P<of>.+))?", re.I)
AT = {"end": 0.92, "back": 0.92, "bottom": 0.92, "top": 0.92, "exit": 0.92, "beginning": 0.0, "start": 0.0, "entrance": 0.0, "entry": 0.0, "mouth": 0.0, "middle": 0.5, "center": 0.5, "centre": 0.5, "heart": 0.5}
LEAD = re.compile(rf"^(?P<on_the_way>on\s+the\s+(?:way|road|path|route)\s+(?:to|from|into|towards?)\s+)?(?:(?:{ambushes.FROM}|{ambushes.AT})\s+)?(?P<name>.*)$", re.I)
ARTICLE = re.compile(r"^(?:the|a|an|this|that|our|my|its|their|his|her|some|both|all)\s+", re.I)
ALL_OVER = re.compile(r"\b(?:trees?|woods?|bush(?:es)?|undergrowth|thicket|rocks?|boulders?|stones?|shadows?|dark(?:ness)?|walls?|cliffs?|ledges?|corners?|hills?|ridges?|grass|reeds?|holes?|ground|earth|water|river|lake|sea|swamp|cracks?|tunnels?|sides?)\b", re.I)


class Strip(NamedTuple):
    x: float
    y: float
    z: float
    corners: tuple   # meters from there
    eyes: tuple      # where people are while they come along
    told: str        # "on the way to the inn, where it is 6 m wide"


class Den(NamedTuple):
    spots: tuple     # ((x, y, z, the way they look), ...), first those of one side
    hidden: bool
    told: str
    first: int = 0   # so many are on the first of two sides

    def side(self, n):
        return int(n >= self.first)


class Lairs:
    """ways: ways.Ways of the area. things(name): the boxes of all that is called so, as walk.away takes them; it raises ValueError with what there is. rooms: {number: its tiles} of a house or a cave"""
    def __init__(self, ways, things, rooms=None, name=""):
        self.ways, self.things, self.rooms, self.name = ways, things, rooms or {}, name.lower()
        self.ground = ways.ground
        self.high = functools.cache(lambda x, y: self.ground.up(x, y))

    # ---- the strip ------------------------------------------------------------------------------
    def narrow(self, way, told, low=0.35, high=0.75):
        """Between two parts of a way: where it is narrow and somebody can hide beside it -> Strip"""
        first, last = round(low * (len(way) - 1)), round(high * (len(way) - 1))
        wide, some = [round(self.ways.wide(*spot)) for spot in way], []
        inside = lambda n: min(next((k for k in range(1, 99) if not 0 <= n + side * k < len(way) or wide[n + side * k] > wide[n]), 99) for side in (-1, 1))
        for n in sorted(range(first, last + 1), key=lambda n: (wide[n], -min(round(inside(n) * self.ways.step), 5), abs(n - (first + last) / 2))):  # in a corridor rather than at its end, where one sees the whole hall
            if len(some) < 5 and all(abs(n - other) * self.ways.step >= APART for other in some):
                some.append(n)
        strips = [self.across(way, n, told) for n in some]
        return max(strips, key=lambda strip: (self.cover(strip), -math.dist(strip.corners[1], strip.corners[2])))

    def cover(self, strip):
        """How many spots near it are out of sight, up to ENOUGH"""
        out = 0
        for cell, far in self.on_foot(strip).items():
            if NEAREST <= far <= 20 and self.looked_at(cell) and not any(self.sees(eye, self.ways.spot(cell)) for eye in strip.eyes):
                out += 1
                if out == ENOUGH:
                    break
        return out

    def looked_at(self, cell):
        """Of a fine grid only every second or third spot: that is where one creature stands beside the next"""
        few = max(1, round(1.5 / self.ways.step))
        return not cell[0] % few and not cell[1] % few

    def longest(self):
        far = max(self.ways.far, key=lambda cell: (self.ways.far[cell], cell))
        return self.ways.way(*self.ways.spot(far))

    def along(self, way, share):
        """That part of a way. At its beginning people get a few steps first"""
        return min(len(way) - 1, max(round(share * (len(way) - 1)), min(len(way) - 1, round(12 / self.ways.step))))

    def strip(self, place):
        """place: in their words, "at the bridge", "on the way to the inn", "in room 3", "at 45, 30" or "" -> Strip"""
        said = LEAD.match(" ".join(place.split()))
        name, plain = said["name"], ARTICLE.sub("", said["name"]).lower()
        if hit := re.fullmatch(r"(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)", name):
            return self.beside((float(hit[1]), float(hit[2]), 0, (-0.5, -0.5, 0.5, 0.5)), f"at {hit[1]}, {hit[2]}")
        if hit := re.fullmatch(r"room (\d+)", plain):
            return self.behind_the_door(int(hit[1]))
        if said["on_the_way"]:
            x, y = middle_of(self.one(name))
            way = self.ways.way(x, y)
            return self.narrow(way, f"on the way to {name}") if len(way) * self.ways.step > 3 * SEEN / 2 else self.beside(self.one(name), f"at {name}")
        if (hit := BY_COMPASS.fullmatch(name)) and (not hit["of"] or LAND.search(hit["of"])):
            return self.in_the(hit["point"], place.strip())
        part = PART.match(name)
        where = AT[part["part"].lower()] if part else None
        of = (part["of"] or "") if part else name
        if of:
            try:
                return self.beside(self.one(of), place.strip())
            except LookupError:
                pass
            except ValueError:
                if not LAND.search(of.split(" of ")[0]) and not (self.name and ARTICLE.sub("", of).lower() in self.name):
                    raise
        way = self.longest()
        if len(way) * self.ways.step < 10:
            raise ValueError("Nobody can walk far enough in this area for an ambush. Nothing was changed.")
        return self.narrow(way, place.strip() or "on the way through the area, where it is narrow") if where is None else self.across(way, self.along(way, where), place.strip())

    def elsewhere(self, spots):
        """For one more ambush when nobody says where: narrow, too, but as far from the spots of the others as this area allows -> Strip"""
        way = self.longest()
        those = [self.strip("")]
        for number in self.rooms:
            with contextlib.suppress(ValueError, LookupError):  # a room that nobody can walk into
                those.append(self.behind_the_door(number))
        for low, high in ((0.1, 0.4), (0.4, 0.7), (0.7, 0.95)):
            if (high - low) * len(way) >= 1:
                those.append(self.narrow(way, "on the way through the area, where it is narrow", low, high))
        apart = lambda strip: min(math.dist((strip.x, strip.y), spot) for spot in spots)
        return max(those, key=lambda strip: (min(apart(strip), ALONE), self.cover(strip)))

    def one(self, name):
        """The thing of this name, of several the one that people pass first"""
        some = self.things(name)
        return min(some, key=lambda thing: self.ways.meters(*middle_of(thing)))

    def in_the(self, point, told):
        """In the third of the area that lies there: "in the north" """
        turn = math.radians(45 * ambushes.POINTS.index(ambushes.by_compass(point)))
        lies = lambda spot: spot[0] * math.cos(turn) + spot[1] * math.sin(turn)
        spots = sorted((self.ways.spot(cell) for cell in self.ways.far), key=lies)
        way = self.ways.way(*spots[-1])
        begins = next((n for n, spot in enumerate(way) if lies(spot) >= lies(spots[-1]) - (lies(spots[-1]) - lies(spots[0])) / 3), len(way) - 1)
        return self.narrow(way, told, begins / len(way), 1.0) if (len(way) - begins) * self.ways.step > SEEN / 2 else self.across(way, (begins + len(way) - 1) // 2, told)

    def beside(self, thing, told):
        """At a thing, or on it if people walk over it, as over a bridge"""
        x, y = middle_of(thing)
        cells = [cell for cell in self.ways.far if walk.away(thing, *self.ways.spot(cell)) <= 5]
        if not cells:
            raise ValueError(f"Nobody gets to that spot on foot ({told if re.match(r"at \d", told) else f"{told}, {x:.0f}, {y:.0f}"} m). Say another place. Nothing was changed.")
        on = [cell for cell in cells if walk.away(thing, *self.ways.spot(cell)) == 0]
        cell = min(on or cells, key=lambda cell: (round(walk.away(thing, *self.ways.spot(cell))), math.dist(self.ways.spot(cell), (x, y)) if on else self.ways.far[cell]))
        way = self.ways.way(*self.ways.spot(cell))
        return self.across(way, len(way) - 1, told)

    def behind_the_door(self, number):
        """In a room: a few steps behind where one comes in"""
        tiles = self.rooms.get(number)
        if not tiles:
            raise ValueError(f"There is no room {number}. Nothing was changed.")
        inside = [cell for cell in self.ways.far if tile_of(self.ways.spot(cell)) in tiles]
        if not inside:
            raise ValueError(f"Nobody gets into room {number} on foot. Nothing was changed.")
        middle = [(sum(v) / len(tiles) + 0.5) * TILE for v in zip(*tiles)]
        way = self.ways.way(*self.ways.spot(min(inside, key=lambda cell: math.dist(self.ways.spot(cell), middle))))
        first = next(n for n, spot in enumerate(way) if tile_of(spot) in tiles)
        return self.across(way, min(len(way) - 1, first + round(4 / self.ways.step)), f"in room {number}")

    def across(self, way, at, told):
        """From one side of the way to the other, wherever nobody walks any more, and a little further"""
        turn = course(way, at)
        along, over = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
        x, y = way[at]
        open_ = lambda side: next((n / 2 for n in range(1, int(WIDE)) if self.ways.cell(x + side * over[0] * n / 2, y + side * over[1] * n / 2) not in self.ways.far), WIDE / 2)
        right, left = open_(-1), open_(1)
        x, y = x + over[0] * (left - right) / 2, y + over[1] * (left - right) / 2
        half = max(1.5, min((left + right) / 2 + 0.5, WIDE / 2))
        corners = tuple((round(a * DEEP / 2 * along[0] + b * half * over[0], 3), round(a * DEEP / 2 * along[1] + b * half * over[1], 3)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        steps = round(SEEN / self.ways.step)
        eyes = tuple(way[max(0, at - steps):at + 1][::-1][::max(1, round(3 / self.ways.step))])
        return Strip(round(x, 2), round(y, 2), round(self.high(x, y) or self.high(*way[at]) or 0.0, 2), corners, eyes, told)

    # ---- where they wait --------------------------------------------------------------------------------
    def on_foot(self, strip):
        """{cell: meters on foot from the strip}"""
        start = self.ways.near(strip.x, strip.y)
        out, todo = {}, [(0.0, start)] if start else []
        while todo:
            far, here = heapq.heappop(todo)
            if here in out:
                continue
            out[here] = far
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                there = here[0] + a, here[1] + b
                if there in self.ways.far and there not in out and far < 1.6 * FARTHEST:
                    heapq.heappush(todo, (far + math.hypot(a, b) * self.ways.step, there))
        return out

    def sees(self, eye, spot):
        """Whether somebody at eye sees who waits at a spot: no ground that is higher than the line between them, and nothing broad on it"""
        far = math.dist(eye, spot)
        low, high = (self.high(*eye) or 0) + EYE, (self.high(*spot) or 0) + HEAD
        for n in range(1, int(far)):
            x, y = (round(a + (b - a) * n / far, 1) for a, b in zip(eye, spot))
            ground = self.high(x, y)
            if ground is None or ground > low + (high - low) * n / far:
                return False
        return not any(broad(thing) and crosses(thing, eye, spot) for thing in self.near_things(eye, spot))

    def near_things(self, eye, spot):
        x, y, far = (eye[0] + spot[0]) / 2, (eye[1] + spot[1]) / 2, math.dist(eye, spot) / 2 + 3
        return [thing for thing in self.ground.things if math.dist(middle_of(thing), (x, y)) <= far]

    def from_there(self, strip, around, side):
        """(cell) -> whether those who wait there come from that side. The spot lies there, and so does the last of their way on foot: what is to the left of a corridor may be the next one, and from there they come around the corner"""
        (x1, y1), (x2, y2) = strip.corners[:2]
        wanted = 45 * ambushes.POINTS.index(side) if side in ambushes.POINTS else math.degrees(math.atan2(y2 - y1, x2 - x1)) + TURNED[side]
        lasts = {}

        def off(cell):
            x, y = self.ways.spot(cell)
            return abs((math.degrees(math.atan2(y - strip.y, x - strip.x)) - wanted + 180) % 360 - 180)

        def last(cell):
            trail = []
            while cell not in lasts and around[cell] > DEEP:
                trail.append(cell)
                cell = min(((cell[0] + a, cell[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (cell[0] + a, cell[1] + b) in around), key=around.get)
            lasts.update(dict.fromkeys([*trail, cell], lasts.get(cell, cell)))
            return lasts[cell]
        return lambda cell: off(cell) <= BROAD and off(last(cell)) <= BROAD

    def dens(self, strip, many, said="", room=1.0, taken=()):
        """Spots for so many, out of sight as far as there are some. said: "behind the rocks", "from both sides", "from behind" or "". taken: where others wait already -> Den"""
        thing, side = ambushes.apart(" ".join(said.split()))
        name, notes, across = LEAD.match(thing)["name"], [], re.search(r"\b(?:both|two|all) sides\b", thing, re.I)
        both = bool(across) or side == ambushes.BOTH_SIDES
        those, around = [], self.on_foot(strip)
        if name and not across:
            try:
                those = [thing for thing in self.things(ARTICLE.sub("", name)) if math.dist(middle_of(thing), (strip.x, strip.y)) <= FARTHEST + 12]
                notes += [] if those else [f"{name} is too far from there"]
            except (ValueError, LookupError):
                notes += [] if ALL_OVER.search(name) else [f"nothing there is called {name}"]
        nobody = lambda cell: any((cell[0] + a, cell[1] + b) not in self.ways.far for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        low, high = (4.0, 1.6 * FARTHEST) if those else (NEAREST, FARTHEST)
        cells = [cell for cell, far in around.items() if low <= far <= high and math.dist(self.ways.spot(cell), (strip.x, strip.y)) >= min(low, 6.0)]
        if those:
            cells = [cell for cell in cells if min(walk.away(thing, *self.ways.spot(cell)) for thing in those) <= 4]
            notes += [] if cells or notes else [f"nobody gets to {name} on foot"]
        elif name and not across and ALL_OVER.search(name):
            cells = [cell for cell in cells if nobody(cell)] or cells
        if not cells:
            cells = [cell for cell, far in around.items() if NEAREST <= far <= FARTHEST] or sorted(around, key=around.get)[-max(many, 8):]
        cells = [cell for cell in cells if self.looked_at(cell)] or cells
        if side and not both:
            fits = self.from_there(strip, around, side)
            some = [cell for cell in cells if fits(cell)] or [cell for cell, far in around.items() if not those and 4 <= far < NEAREST and fits(cell)]
            notes += [] if some else [f"no {ARTICLE.sub('', name)} {THERE[side]}" if those else f"there is no open ground {THERE[side]}"]
            cells = some or cells
        seen = functools.cache(lambda cell: sum(self.sees(eye, self.ways.spot(cell)) for eye in strip.eyes) / max(1, len(strip.eyes)))
        cells.sort(key=lambda cell: (abs(around[cell] - BEST), cell))
        some, hidden = [], 0
        for cell in cells:  # from the best distance on, until there are plenty of good ones
            some.append(cell)
            hidden += not seen(cell)
            if not both and hidden >= 12 + 6 * many:
                break
        best = sorted(some, key=lambda cell: (seen(cell), abs(around[cell] - BEST), cell))
        way = lambda cell: math.degrees(math.atan2(self.ways.spot(cell)[1] - strip.y, self.ways.spot(cell)[0] - strip.x))
        groups = [best]
        if both and best:
            other = [cell for cell in best if abs((way(cell) - way(best[0]) + 180) % 360 - 180) >= OPPOSITE]
            groups = [[cell for cell in best if cell not in set(other)], other] if other else [best]
            notes += [] if other else [f"{name if those else 'there is open ground'}{' is' * bool(those)} on one side only, so all of them come from there"]
        out, apart, first = [], 2 * room + 0.4, 0
        for n, some in enumerate(groups):
            wanted, got = many // len(groups) + (n < many % len(groups)), []
            for near in (True, False):  # together first, and further off if there is no room for all
                for cell in some:
                    spot = self.ways.spot(cell)
                    if len(got) < wanted and (not near or not got or math.dist(spot, got[0][:2]) <= 7 + many / 2) and self.ground.free(*spot, room) and all(math.dist(spot, one[:2]) >= apart for one in (*out, *got, *taken)):
                        got.append((*spot, seen(cell)))
            out += got
            first = first or len(got)
        if not out:
            raise ValueError("There is no free ground near that place where somebody could wait. Say another place. Nothing was changed.")
        spots = tuple((round(x, 2), round(y, 2), round(self.high(x, y) or strip.z, 2), round(math.atan2(strip.y - y, strip.x - x), 3)) for x, y, _ in out)
        hidden = sum(seen for *_, seen in out) / len(out) <= 0.25
        far = round(sum(math.dist((x, y), (strip.x, strip.y)) for x, y, _ in out) / len(out))
        told = f"{said.strip()}, {far} m away" if said and not notes else f"{far} m away"
        told += ", out of sight" if hidden else "" if side == ambushes.BEHIND or those and ambushes.SOURCE.search(name) else ", in plain view, for nothing there hides them"  # out of a grave everybody may see them come
        return Den(spots, hidden, "; ".join([told, *notes]), first)


def middle_of(thing):
    x, y, turn, (left, low, right, high) = thing
    a, b = (left + right) / 2, (low + high) / 2
    return x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)


def tile_of(spot):
    return int(spot[0] // TILE), int(spot[1] // TILE)


def broad(thing):
    left, low, right, high = thing[3]
    return max(right - left, high - low) >= HIDES


def crosses(thing, eye, spot):
    """Whether the line between two spots goes through its ground"""
    far = math.dist(eye, spot)
    return any(walk.away(thing, *(a + (b - a) * n / far / 2 for a, b in zip(eye, spot))) == 0 for n in range(1, int(far * 2)))
