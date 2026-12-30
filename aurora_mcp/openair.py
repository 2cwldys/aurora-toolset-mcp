"""Where things go under the open sky. No wall tells there what belongs together, so each tool found a corner of its own: the arch of a wedding stood thirty meters from the bride. A place has a heart
here, the middle of its open ground, and that is the same one for whoever asks. What everybody looks at stands at the far end of it, seats stand in rows before that, and all the rest goes around. Engine."""
import math
import re

import space
from arrange import cells

LOOKED_AT = re.compile(r"\b(?:arch|archway|altar|stage|pulpit|podium|lectern|gallows|scaffold|throne|shrine)\b", re.I)  # people come to see what happens there, the first of these before the others
CENTRAL = re.compile(r"\b(?:maypole|fountain|well|campfire|bonfire|camp fire|statue|obelisk|monument)\b", re.I)  # people come together around it
FAR_END = 8.0  # meters from the heart to what is looked at
STANDS_BEFORE = 4.6  # meters that stay free before it, for whoever speaks there or gets married
AUDIENCE = 4.4, 12.0  # so far to each side of it, and so far before it, nothing but seats
APART = 7.0  # meters to the next thing that make no more difference
HEAPED = ("barrel", "barrels", "crate", "sacks", "keg", "pots", "hay", "log")  # these lie together
AROUND = ("campfire", "fountain", "statue", "great statue")
# a gorge or a river has two sides
DEEP = r"(?:chasms?|abyss|gorges?|ravines?|canyons?|rivers?|canals?)"
ADJECTIVES = r"(?:(?!(?:an?|the|and|with|at|by|near|over|across|above|of|in|on|to|from|behind|beside|before)\b)[\w'’-]+ ){0,3}?"
OF_IT = rf"(?: of (?:it|(?:the|that|this) {ADJECTIVES}(?:(?:foot)?bridge|{DEEP}|water)))?"
BANK = rf"(?:side|bank|shore|edge|end|rim){OF_IT}"
BEYOND = re.compile(rf"\b(?:(?:on|at|in|to|from) the (?:other|far|farther|further|opposite|distant) {BANK}|(?:beyond|behind|across|past|over|after) the {ADJECTIVES}(?:(?:foot)?bridge|{DEEP})\b|(?:beyond|across) it\b|over there\b)")
HERE = re.compile(rf"\b(?:(?:on|at|in|to) (?:this|the near|the nearer|the first|our|the same) {BANK}|(?:before|in front of) the {ADJECTIVES}(?:(?:foot)?bridge|{DEEP})\b)")


def name_of(said):
    """What a place of a plan is called: "a small traveler's camp with a fire" -> "traveler's camp" """
    head = re.split(r"[,.;:(]|\b(?:with|and|where|who|that|which|for|over|in|on|at|by|near|beside|behind)\b", re.sub(r"^(?:near|far) end of the ", "", " ".join(str(said).lower().split())))[0]
    return re.sub(r"^(?:(?:an?|the|one|its|small|large|big|little|old) )+", "", head.strip()).strip()


def called(name, names):
    """The number of the place with that name, or 0. names: {number: how it is called}. "The bridge" is where one comes to it, the end that is told first"""
    word = re.sub(r"^\s*(?:the|an?)\s+", "", str(name).lower()).strip()
    return next((n for n, its in sorted(names.items()) if word and re.search(rf"(?:^|\s){re.escape(word)}$", str(its).lower())), 0)


def heart(room):
    """The middle of the open ground of a space.Room -> (x, y): much room on all sides, and not far from the middle of all of it. Nothing that stands there changes it"""
    if not hasattr(room, "heart"):
        middle = [sum(v) / len(room.high) for v in zip(*room.high)]
        room.heart = room.spot(max(room.high, key=lambda cell: (round(min(room.away[cell], 10) - 0.2 * space.STEP * math.dist(cell, middle), 3), cell)))
    return room.heart


def opened(room, doors):
    """Out there the floor goes on at every edge, and that is no way in: only real doors keep something free before them. doors: [(x, y)] of the area -> the space.Room"""
    room.doors = [door for door in room.doors if any(math.dist(door[:2], spot) < 0.1 for spot in doors)]
    return room


def names_in(root):
    """What stands in an area is called, for Scene. root: of its .git"""
    from jobs import names_of  # which needs this file, too
    return {(round(float(one.get("X", 0)), 1), round(float(one.get("Y", 0)), 1)): " ".join(sorted(names_of(one))) for one in root.get("Placeable List", ())}


def to_heart(x, y, goal):
    """The turn of a Thing whose front looks to a spot"""
    return math.degrees(math.atan2(goal[0] - x, y - goal[1])) % 360


class Scene:
    """What stands under the open sky in one place. layout: an arrange.Layout of it, names: {(x, y), rounded: what stands there is called}"""
    def __init__(self, layout, names=()):
        self.layout, self.names = layout, dict(names)
        self.heart = heart(layout.room)

    def called(self, thing):
        return f"{self.names.get((round(thing.x, 1), round(thing.y, 1)), '')} {thing.role}"

    def first(self, pattern):
        return next((thing for thing in self.layout.things if not thing.up and pattern.search(self.called(thing))), None)

    @property
    def focus(self):
        """The Thing that everybody looks at, or None"""
        return self.first(LOOKED_AT)

    @property
    def middle(self):
        """The Thing around which people come together, or None"""
        return next((thing for thing in self.layout.things if not thing.up and CENTRAL.search(self.called(thing)) and math.dist((thing.x, thing.y), self.heart) < 4), None)

    @staticmethod
    def before(x, y, turn, start=0.0):
        """The cells before something, where an audience has its place"""
        way, (side, deep) = math.radians(turn), AUDIENCE
        far = (start + deep) / 2
        return cells(x + far * math.sin(way), y - far * math.cos(way), 2 * side, deep - start, turn)

    # ---- where ---------------------------------------------------------------------------------
    def far_end(self, wide, deep):
        """-> (x, y, turn) for what is looked at: across from where people come from, with room for them before it, or None"""
        (hx, hy), high, best = self.heart, self.layout.room.high, None
        doors = self.layout.room.doors
        away = math.degrees(math.atan2(hy - doors[0][1], hx - doors[0][0])) if doors else 90.0
        for off in range(0, 360, 15):
            for far in (FAR_END, FAR_END - 1.5, FAR_END + 1.5, FAR_END - 3):
                x, y = hx + far * math.cos(math.radians(off)), hy + far * math.sin(math.radians(off))
                turn = to_heart(x, y, self.heart)
                if not self.layout.free(cells(x, y, wide + 1.2, deep + 1.2, turn)):
                    continue
                those = self.before(x, y, turn)
                open_ = sum(cell in high and cell not in self.layout.taken for cell in those) / len(those)
                worth = 12 * open_ - abs((off - away + 180) % 360 - 180) / 45 - abs(far - FAR_END) * 0.4
                if best is None or worth > best[0] + 1e-6:
                    best = worth, round(x, 2), round(y, 2), turn
        return best and best[1:]

    def spots(self, near=5.0, far=24.0, size=0.0):
        """(x, y, turn) around the heart, the front to it: the nearest band first, and in it the one farthest from all that stands there already. size: of the thing, so that no end of it stands where
        an audience has its place"""
        (hx, hy), high, focus = self.heart, self.layout.room.high, self.focus
        kept = self.before(focus.x, focus.y, focus.turn) if focus else set()
        others = [(thing.x, thing.y) for thing in self.layout.things if not thing.up]
        ring = near
        while ring < far:
            band = []
            for more in (0.0, 1.0, 2.0):
                many = max(8, int(2 * math.pi * (ring + more) / 1.2))
                for n in range(many):
                    way = 2 * math.pi * n / many
                    x, y = round(hx + (ring + more) * math.cos(way), 2), round(hy + (ring + more) * math.sin(way), 2)
                    if (cell := self.layout.room.cell(x, y)) in high and cell not in kept and not (kept and size and not kept.isdisjoint(cells(x, y, size, size, 0))):
                        band.append((round(0.3 * more - min([APART, *(math.dist((x, y), other) for other in others)]), 3), n, x, y))
            yield from ((x, y, to_heart(x, y, self.heart)) for *_, x, y in sorted(band))
            ring += 3.0

    def spot_for(self, title, wide, deep, ok=lambda x, y: True):
        """-> (x, y, turn) for one thing with such a name, or None. ok: what else has to be right of a spot"""
        if LOOKED_AT.search(title) and not self.focus and (found := self.far_end(wide, deep)) and ok(*found[:2]):
            return found
        if CENTRAL.search(title) and not self.focus and not self.middle and ok(*self.heart) and self.layout.free(cells(*self.heart, wide + 2, deep + 2)):
            return *self.heart, 0.0
        return next(((x, y, turn) for x, y, turn in self.spots(size=max(wide, deep)) if ok(x, y) and self.layout.free(cells(x, y, wide + 1.2, deep + 1.2, turn))), None)

    # ---- furniture -------------------------------------------------------------------------------
    def rows(self, role, many):
        """Seats before what is looked at, on both sides of a way between them -> how many found a place"""
        focus, piece, done = self.focus, self.layout.piece(role, 0), 0
        way = math.radians(focus.turn)
        front, right = (math.sin(way), -math.cos(way)), (math.cos(way), math.sin(way))
        across = max(1, min(int((AUDIENCE[0] - 0.8) / (piece.wide + 0.2)), math.ceil(many / 8)))
        for row in range(12):
            far = focus.piece.deep / 2 + STANDS_BEFORE + row * (piece.deep + 1.0)
            for k in range(across):
                for side in (-1, 1):
                    off = side * (0.9 + (k + 0.5) * (piece.wide + 0.2))
                    done += done < many and bool(self.layout.stand(role, focus.x + far * front[0] + off * right[0], focus.y + far * front[1] + off * right[1], (focus.turn + 180) % 360, number=0))
        return done

    def ring(self, role, many, goal, far):
        """Seats around something, or around the heart, that look at it -> how many found a place"""
        done, piece = 0, self.layout.piece(role, 0)
        each = max(4, min(int(2 * math.pi * far / (piece.wide + 0.4)), max(many, 4)))
        for wider in (0, 0.8, 1.6):  # a house or a stall may stand in the way of one of them
            for n in range(3 * each):
                way = 2 * math.pi * (n % each + (n // each) / 3) / each
                x, y = goal[0] + (far + wider) * math.cos(way), goal[1] + (far + wider) * math.sin(way)
                done += done < many and bool(self.layout.stand(role, x, y, to_heart(x, y, goal), number=0))
        return done

    def beside_it(self, role, many):
        """At both sides of what is looked at, as flowers stand there -> how many found a place"""
        focus, piece, done = self.focus, self.layout.piece(role, 0), 0
        way = math.radians(focus.turn)
        for n in range(2 * many + 4):
            off = (-1) ** n * (focus.piece.wide / 2 + piece.wide / 2 + 0.4 + n // 2 * (piece.wide + 0.4))
            done += done < many and bool(self.layout.stand(role, focus.x + off * math.cos(way), focus.y + off * math.sin(way), focus.turn, number=0))
        return done
