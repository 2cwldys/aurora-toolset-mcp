"""Traps for a level: which one, where, and from words such as "three traps in the corridor and one on the chest, no gas". On chests and doors they are fields, on the ground triggers where people
have to pass. Library "levels"."""
import functools
import math
import random
import re
from typing import NamedTuple

from nwn import gff

import hoard
import palette
import roomsense
import yardstick
from module_check import load_gff, with_variables

MARK = "AU_TRAP"  # the level of a trap that this library set
NUMBERS = {"a": 1, "an": 1, "one": 1, "another": 1, "two": 2, "a couple of": 2, "three": 3, "a few": 3, "some": 3, "several": 4, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "many": 6}
COUNT = r"(?:(\d+|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")\b)?"
KINDS = {"fire": r"fire|flame|burning", "electrical": r"electric\w*|lightning|shock", "frost": r"frost|cold|ice|freezing", "acid": r"acid", "sonic": r"sonic|sound|noise", "holy": r"holy|divine",
         "negative": r"negative|necrotic|unholy", "gas": r"gas|poison\w*", "spike": r"spikes?|pits?|darts?|arrows?|blades?", "tangle": r"tangle|nets?|webs?|slowing"}
WAY = re.compile(r"\b(?:corridors?|passages?|passageways?|hall(?:way)?s?|floor|ground|path|way|road|tunnels?|stairs|doorways?|entry|bridge)\b", re.I)
BEFORE = re.compile(r"\b(?:before|in front of|next to|near|around|by)\b", re.I)
DOOR = re.compile(r"\b(?:doors?|gates?|portcullis)\b", re.I)
OUT = re.compile(r"\b(?:ways? out|exits?)\b", re.I)  # "before each way out": where it leads into another area, too
GONE = re.compile(r"\b(?:remove|take away|get rid of|clear|delete)\b[^,;]*?\btraps?\b|\b(?:no|without)(?: any)?(?: more)? traps?\b(?! (?:with|of))", re.I)
JOINT = re.compile(r"\s*(?:[,;.]|\band\b|\bbut\b)\s*", re.I)
WITHOUT = re.compile(r"\b(?:no|not|without|never)\b(?:\s+[\w-]+){0,3}?\s+KIND(?:\s*(?:\bor\b|\bnor\b|/)\s*(?:\w+\s+)?KIND)*(?:\s+(?:traps?|ones?)\b)?".replace("KIND", rf"\b(?:{'|'.join(KINDS.values())})\b"), re.I)
# where a room is only the goal: "at the entrance of room 5", "before room 5", "on the way to room 5". But "add a trap to room 5" lies in it
TOWARDS = re.compile(r"\b(?:(?P<entry>before|in front of|outside(?: of)?|(?:entrance|entry|doorway|archway|way in|threshold|mouth) (?:of|to|into))|towards?|(?:leading|way|path|road|route|corridors?|passages?|passageways?|hall(?:way)?s?|"
                     r"tunnels?|stairs|steps|bridge)(?: that leads?| leading)? (?:to|into|towards?))\s+(?=(?:the )?(?:rooms?|chambers?|caves?|caverns?|cells?|halls?) (?:number |no\.? ?|#)?\d)", re.I)
ELSEWHERE = re.compile(r"\b(?:back|end|last|farthest|front|first|entrance|nearest|other|another|every|each|all)\b", re.I)  # "one on the chest at the back" is not about the room that was just spoken of
ONE_MORE = re.compile(rf"\s*(?:(?:put|set|place|lay|add|hide)\s+)?{COUNT}(?:\s+(?:new|more))?(?=\s+(?:on|in|at|before|by|near|under|behind)\b)", re.I)  # "and one at the entrance"
NEAREST, APART, DEEP = 7.0, 4.0, 2.0  # meters: from the entrance, from one to the next, and how long one is on the way
FREE = 15.0  # from the entrance, if nobody wants one on the way in
WORSE = r"(?:harder|stronger|worse|deadlier|nastier|(?:more )?dangerous)"  # what a wish says of them, the deeper they lie
WAY_IN = re.compile(r"\b(?:but )?(?:never|not|no|none|nothing)(?: traps?)?(?: (?:right|directly|near|close to|at|on|in|by|around|the))+ (?:way in|entrance|entry|entryway)\b", re.I)
ALL = 99


class Order(NamedTuple):
    many: int    # ALL: as many as there are
    kind: str    # "fire" or ""
    where: str   # "way", "before", "door", "chest"; with rooms also "entry", where one comes into them, and "to", on the way there
    what: str    # the words for the place
    more: bool   # besides those that are there
    rooms: tuple = ()    # the numbers of the rooms, () anywhere
    among: bool = False  # so many in all of them together, not in each
    near: tuple = ()     # the rooms that were just spoken of: "three in the last chamber and one on the chest"


class Said(NamedTuple):
    orders: list   # [Order]
    never: set     # kinds that nobody wants
    gone: bool     # whether those that are there shall go
    rest: str      # the sentence without what was about traps
    rooms: tuple = ()  # where those that are there shall go, or fit. () everywhere
    apart: float = NEAREST  # meters from the entrance that stay free


AS_THEY_ARE = Said([], set(), False, "")  # those that are there shall only fit the level


def in_full(what):
    """The same sentence with the word that people leave out: "two traps in the hall, one at the door" -> "two traps in the hall, one trap at the door". So nothing is lost when it is taken apart"""
    out, at, about = "", 0, False
    for joint in [*JOINT.finditer(what), None]:
        clause = what[at:joint.start() if joint else len(what)]
        if re.search(r"\btrap(?:s|ped)?\b", clause, re.I):
            about = True
        elif about and (hit := ONE_MORE.match(clause)) and hit[1]:
            clause = f"{hit[0]} trap{'' if hit[1].lower() in ('a', 'an', 'one', 'another', '1') else 's'}{clause[hit.end():]}"
        out += clause + (joint[0] if joint else "")
        at = joint.end() if joint else at
    return out


def its_rooms(clause):
    """The rooms that a part of a sentence is about. Those that it only names as a goal, "two traps on the way to room 6", are not among them"""
    goal = next((hit for hit in TOWARDS.finditer(clause) if not hit["entry"]), None)
    return {*roomsense.parted(clause[:goal.start()] if goal else clause)[1]}


def read(what):
    apart, what = FREE if WAY_IN.search(what) else NEAREST, WAY_IN.sub(" ", what)
    orders, never, rest, about, there, near, going = [], set(), [], False, {True: [], False: []}, (), False
    goes, at = [hit.end() for hit in GONE.finditer(what)], 0
    for joint in [*JOINT.finditer(what), None]:
        start, end = at, joint.start() if joint else len(what)
        at = joint.end() if joint else end
        clause, rooms, among = roomsense.parted(what[start:end])
        kinds = {kind for kind, words in KINDS.items() if re.search(rf"\b(?:{words})\b", clause, re.I)}
        going = any(start < spot <= end for spot in goes) or going and re.match(r"\s*(?:the|those|these|all|every|its|both)\b.*\btraps?\b", clause, re.I) is not None  # "remove the fire trap and the gas trap"
        if going:
            there[True].append(rooms)
            about, left = True, GONE.sub(" ", clause)
            rest += [left] if left.strip() and not re.search(r"\btraps?\b", left, re.I) else []  # "make this fit for level 5 without traps"
            continue
        if bad := WITHOUT.search(clause):
            hated = {kind for kind, words in KINDS.items() if re.search(rf"\b(?:{words})\b", bad[0], re.I)}
            never, kinds, clause = never | hated, kinds - hated, f"{clause[:bad.start()]} {clause[bad.end():]}"
            if not re.search(r"\btrap", clause, re.I):  # but "two traps without gas"
                continue
        has = re.search(r"\btrap(?:s|ped)?\b", clause, re.I)
        found = re.search(rf"\b{COUNT}\s*(?:more\s+)?(?:[\w-]+\s+){{0,3}}?traps?\b", clause, re.I) if has else re.match(
            rf"\s*(?:(?:put|set|place|lay|add|hide)\s+)?{COUNT}\s*(?:(?:new|more)\s+)?(?:ones?\s+)?(?:(?:on|in|at|before|by|near|under|behind)\b|in front of\b{'|$' if rooms else ''})", clause, re.I) if about else None
        if not (has or found and found[1]):
            rest.append(what[start:end])
            continue
        about, place = True, clause[has.end():] if has and re.search(r"\b(?:on|in|at|before|by|near|under|behind|front)\b", clause[has.end():], re.I) else re.sub(r"\btrap\w*\b", " ", clause)
        if re.search(r"\b(?:the|these|those|its|all|existing) traps\b", clause, re.I) and not re.search(r"\b(?:on|in|at|before|by|near|front)\b", place, re.I):
            there[False].append(rooms)  # those that are there
            continue
        chest = re.search(hoard.RICH.pattern + "|" + hoard.POOR.pattern + r"|\bcontainers?\b", place, re.I)
        if goal := TOWARDS.search(what, start, end) if rooms and not chest and not DOOR.search(place) else None:
            rooms = tuple(roomsense.numbers(roomsense.NUMBERS.match(what, goal.end())[0]))
        where = "before" if BEFORE.search(place) and (chest or DOOR.search(place) or OUT.search(place)) else ("entry" if goal["entry"] else "to") if goal else "way" if WAY.search(place) else "chest" if chest else "door" if DOOR.search(place) else "way"
        number = (found[1] or "").lower() if found else ""
        many = int(number) if number.isdigit() else NUMBERS.get(number, 0)
        those = r"(?:chests|doors|gates|barrels|crates|containers)\b"
        every = re.search(r"\b(?:all|every|each)\b", clause, re.I) or where in ("chest", "door") and not many and re.search(rf"\bthe (?:[\w-]+ )?{those}", place, re.I)  # "trap the chests": all of them
        plural = re.search(r"\btraps\b", clause, re.I) or where in ("chest", "door") and re.search(rf"\b{those}", place, re.I)
        orders.append(Order(ALL if every else many or (3 if plural else 1), next(iter(sorted(kinds)), ""), where, " ".join(place.split()).lower(), bool(re.search(r"\b(?:more|another|also|too)\b", clause, re.I)),
                            rooms, among, () if rooms or ELSEWHERE.search(place) else near))
        near = rooms or near
    gone = bool(goes)
    return Said(orders, never, gone, ", ".join(rest), () if () in there[gone] else tuple(sorted({n for rooms in there[gone] for n in rooms})), apart)


def fitting(yard, level, kind="", never=()):
    """The traps that fit a level, the strongest of them first: those whose time has not passed yet, if there are any"""
    alike = lambda trap, one: trap.name.startswith(one) or one in trap.name
    every = [(yard.level_of_trap(trap), trap) for trap in yard.traps.values() if trap.strength in yardstick.STRENGTHS and not any(alike(trap, bad) for bad in never)]
    some = [(least, trap) for least, trap in every if least <= level and (not kind or alike(trap, kind))]
    if not some:
        easiest = min((one for one in every if not kind or alike(one[1], kind)), default=None, key=lambda one: one[0])
        raise ValueError(f"No {kind} trap is for level {level}" + (f": the weakest one, {easiest[1].strength} {easiest[1].name}, begins at level {easiest[0]}" if easiest else "") + ". Leave the kind open, or take another one. Nothing was changed.")
    some.sort(key=lambda one: (-one[0], one[1].row))
    return [trap for _, trap in [one for one in some if one[0] > level - 5] or some[:4]]


def chosen(yard, level, many, seed, kind="", never=()):
    """So many, each time another kind if there are several"""
    some, draw = fitting(yard, level, kind, never), random.Random(f"{seed} {level} {kind}")
    draw.shuffle(some)
    kinds = {}
    for trap in some:
        kinds.setdefault(trap.name, trap)
    first = [*kinds.values()]
    return [(first + [trap for trap in some if trap not in first])[n % len(some)] for n in range(many)]


@functools.lru_cache(maxsize=4)
def blueprints(haks):
    """{kind of trap: the fields of its trigger in the palette}"""
    yard, out = yardstick.Yard(haks), {}
    for row in palette.rows("trigger", {}, haks):
        if data := yard.get(f"{row['resref'].lower()}.utt"):
            fields = load_gff(data)[0]
            if int(fields.get("TrapFlag", 0)):
                out.setdefault(int(fields.get("TrapType", 0)), fields)
    return out


def arm(entry, trap, level):
    entry["TrapFlag"], entry["TrapOneShot"], entry["TrapDetectable"], entry["TrapDisarmable"] = (gff.Byte(1) for _ in range(4))
    entry["TrapType"], entry["TrapDetectDC"], entry["DisarmDC"] = gff.Byte(trap.row), gff.Byte(trap.find), gff.Byte(trap.undo)
    with_variables(entry, {MARK: level})


def trigger(trap, level, x, y, z, corners, given=None):
    """One on the ground. corners: meters from its middle, given: its fields in the palette"""
    empty = {name: gff.ResRef("") for name in ("OnDisarm", "OnTrapTriggered", "OnClick", "ScriptHeartbeat", "ScriptOnEnter", "ScriptOnExit", "ScriptUserDefine", "TemplateResRef")}
    fields = {"Tag": gff.CExoString("AU_TRAP"), "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {}), "AutoRemoveKey": gff.Byte(0), "Faction": gff.Dword(1), "Cursor": gff.Byte(0), "HighlightHeight": gff.Float(0.0),
              "KeyName": gff.CExoString(""), "LinkedTo": gff.CExoString(""), "LinkedToFlags": gff.Byte(0), "LoadScreenID": gff.Word(0), "PortraitId": gff.Word(0)} | empty
    entry = gff.Struct(1, **(fields | {name: value for name, value in (given or {}).items() if name not in ("PaletteID", "Comment")}))
    entry["Type"] = gff.Int(2)
    arm(entry, trap, level)
    entry["XPosition"], entry["YPosition"], entry["ZPosition"] = gff.Float(x), gff.Float(y), gff.Float(z)
    entry["XOrientation"], entry["YOrientation"], entry["ZOrientation"] = gff.Float(0.0), gff.Float(0.0), gff.Float(0.0)
    entry["Geometry"] = gff.List([gff.Struct(3, PointX=gff.Float(a), PointY=gff.Float(b), PointZ=gff.Float(0.025)) for a, b in corners])
    return entry


def outline(way, at, wide):
    """Four corners across the way at one of its spots, as wide as the way is there"""
    (x1, y1), (x2, y2) = way[max(0, at - 2)], way[min(len(way) - 1, at + 2)]
    turn, half, deep = math.atan2(y2 - y1, x2 - x1), max(1.5, min(wide, 7.0)) / 2, DEEP / 2
    along, across = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    return [(round(a * deep * along[0] + b * half * across[0], 3), round(a * deep * along[1] + b * half * across[1], 3)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def named(entries, words):
    """Those that the words mean, or all if they mean none of them. Coffers and strongboxes are among "every chest", too"""
    parts = {part.rstrip("s") for part in re.findall(r"[a-z]{3,}", words)}
    if re.search(r"\b(?:every|each|all)\b.*\bchests?\b|\bchests\b", words) and (rich := [one for one in entries if hoard.RICH.search(yardstick.name_of(one))]):
        return rich
    return [one for one in entries if parts & {part.rstrip("s") for part in yardstick.name_of(one).lower().split()}] or list(entries)


def is_trap(entry):
    return bool(int(entry.get("TrapFlag", 0)))


def ours(entry):
    return bool(hoard.variable(entry, MARK))


def disarm(entry):
    entry["TrapFlag"] = gff.Byte(0)
    with_variables(entry, {MARK: None})


def set_up(root, yard, level, said, ways, seed, hands, given=None, up=lambda x, y: 0.0, every=None, limit=(), but=(), there_=None, climbs=0):
    """said: what read() found, every: {number of a room: its tiles}, limit: the rooms that the whole wish is about, but: those that it is not about. hands: yardstick.Hands. there_(x, y): the level at that
    spot, if it isn't the same everywhere. climbs: 1 if they get harder the deeper they lie, -1 if easier
    -> ([(name, spot, what becomes of it)], whether something was changed, [what wasn't possible])"""
    given, every, rows, lacks, before, (orders, never, gone, _, there, apart) = given or {}, every or {}, [], [], repr(root), said
    lies = lambda one, key, inside: inside(*yardstick.spot(one), yardstick.AT_A_DOOR if key == "Door List" else 0.0)
    things = lambda key: [one for one in root.get(key) or ()]
    if gone or orders:
        keep = any(order.more for order in orders) and not gone
        away = yardstick.within(every, there or limit, but) if gone else lambda *_: False
        again = said_before(root, every, orders, limit, but, ways) if orders and not keep else lambda *_: False
        for key in ("TriggerList", "Door List", "Placeable List"):
            left = things(key)
            for one in [*left]:
                if not is_trap(one) or not lies(one, key, away) and not (ours(one) and lies(one, key, again)):
                    continue
                goes = lies(one, key, away)
                if not (why := hands.off(one, not ours(one))):
                    rows += [(yardstick.name_of(one), yardstick.spot(one), "its trap goes")] if goes else []
                    hands.changed += [] if ours(one) else [one]
                    disarm(one)
                    left = [other for other in left if other is not one] if key == "TriggerList" else left
                elif goes:
                    rows.append((yardstick.name_of(one), yardstick.spot(one), f"its trap stays, {why}"))
            if len(left) < len(things(key)):
                root[key] = gff.List(left)
    if not orders and not gone:  # those that are there shall fit
        inside = yardstick.within(every, there or limit, but)
        for key in ("TriggerList", "Door List", "Placeable List"):
            for one in things(key):
                trap = yard.traps.get(int(one.get("TrapType", 0))) if is_trap(one) and lies(one, key, inside) else None
                if not trap:
                    continue
                least, spot, name = yard.level_of_trap(trap), yardstick.spot(one), yardstick.name_of(one)
                fits = least <= level and int(one.get("DisarmDC", 0)) <= yard.skill(level) and int(one.get("TrapDetectDC", 0)) <= yard.skill(level, 15) and (not ours(one) or least > level - 6)
                if fits:
                    continue
                if why := hands.off(one, not ours(one)):
                    rows.append((name, spot, f"stays, though its {trap.strength} {trap.name} trap doesn't fit: {why}"))
                    continue
                try:
                    new = fitting(yard, level, trap.name)[0]
                except ValueError:
                    new = fitting(yard, level)[0]
                if new.row == trap.row and int(one.get("DisarmDC", 0)) == trap.undo and int(one.get("TrapDetectDC", 0)) == trap.find:
                    continue  # there is no better one of its kind
                hands.changed += [] if ours(one) else [one]
                arm(one, new, level)
                rows.append((name, spot, f"{yardstick.an(new.strength)} {new.name} trap instead of the {trap.strength} {trap.name} one"))
    taken = [yardstick.spot(one) for one in things("TriggerList")]
    but = {*but, *(there if gone else ())}  # "no traps in the last chamber": no new ones either
    for number, order in enumerate(orders):
        many = order.many < ALL
        for room, share in (roomsense.shares(order.many, order.rooms or limit, order.among and many) if order.rooms or limit else {0: order.many}).items():
            rows += put(root, yard, there_ or (lambda *_: level), order._replace(many=share if many else ALL), never, ways, f"{seed} {number}{f' {room}' if room else ''}", given, up, taken, lacks, every, (room,) if room else (), but, apart, climbs)
    return rows, repr(root) != before, lacks


def said_before(root, every, orders, limit, but, ways):
    """-> whether(x, y, slack=0) a trap there may come from the same sentence, for said once more it replaces what it made before: in the rooms that it is about, and before their entrance if it is about that"""
    rooms, before = [], []
    for order in orders:
        if order.where in ("entry", "to"):
            before += [spot for n in order.rooms for *_, spot, _ in on_foot(root, order, ways, every, (n,), but)]
        else:
            rooms.append(order.rooms or order.near or limit)
    inside = yardstick.within(every, () if () in rooms else {n for some in rooms for n in some}, but) if rooms else lambda *_: False
    return lambda x, y, slack=0.0: inside(x, y, slack) or any(math.dist(spot, (x, y)) < 1.5 for spot in before)


def goals_of(root, kind, inside):
    """The containers of those rooms, their doors that don't lead out of the area, or those that do. kind: "chest", "door" or "out" """
    key, fits, slack = ("Placeable List", yardstick.opened, 0.0) if kind == "chest" else ("Door List", lambda one: bool(str(one.get("LinkedTo", ""))), yardstick.AT_A_DOOR) if kind == "out" else ("Door List", lambda one: not str(one.get("LinkedTo", "")), yardstick.AT_A_DOOR)
    return [one for one in root.get(key) or () if fits(one) and inside(*yardstick.spot(one), slack)]


def on_foot(root, order, ways, every, room, but, apart=NEAREST):
    """[(how good, which goal, how many steps from the entrance, the spot, its way)] of all places on the ground for an order. room: the number of one, or () for the whole area"""
    inside, allowed, spots = yardstick.within(every, room, () if order.where in ("entry", "to") else but), yardstick.within(every, (), but), []  # on the way to a room that has a level of its own
    goals = goals_of(root, "out", inside) if order.where == "before" and OUT.search(order.what) else goals_of(root, "door", inside) if order.where == "before" and DOOR.search(order.what) else goals_of(root, "chest", inside) if order.where in ("before", "way") else []
    goals = named(goals, order.what) if order.where == "before" and not OUT.search(order.what) else goals
    goals = [yardstick.spot(one) for one in (hoard.ranked(goals, ways) if goals else [])]
    if room and order.where != "before":  # all over the room, for people walk through it, too
        middles = [((x + 0.5) * yardstick.TILE, (y + 0.5) * yardstick.TILE) for x, y in every[room[0]]]
        goals += sorted(middles, key=lambda spot: (-ways.meters(*spot), spot))
    for number, goal in enumerate(goals[:30] if room or order.where == "before" else (goals or farthest(ways))[:6]):
        way = ways.way(*goal)
        if order.where == "before" and OUT.search(order.what) and ways.meters(*goal) <= apart:  # one comes in there, too, so the trap lies a little farther off
            some = [spot for cell, far in ways.far.items() if apart <= far <= apart + 2 and math.dist(spot := ways.spot(cell), goal) <= apart + 2 and inside(*spot) and allowed(*spot)]
            for spot in sorted(some, key=lambda spot: ways.wide(*spot))[:12]:  # where it is narrow, nobody walks around it
                there = ways.way(*spot)
                spots.append((ways.wide(*spot), number, len(there) - 1, spot, there))
            continue
        comes = next((n for n, spot in enumerate(way) if inside(*spot)), 0) if order.where in ("entry", "to") else 0
        for n, spot in enumerate(way):
            left = math.dist(spot, way[-1])
            if order.where in ("entry", "to"):  # just before one comes in, or anywhere before that
                good, score = n < comes and (order.where == "to" or math.dist(spot, way[comes]) <= 5), ways.wide(*spot) if order.where == "to" else comes - n
            else:
                good, score = inside(*spot) and (left >= 2 if order.where == "way" else 1 <= left <= 5), ways.wide(*spot) if order.where == "way" else abs(left - 2.5)
            if good and allowed(*spot) and ways.meters(*spot) >= apart:
                spots.append((score, number, n, spot, way))
    return sorted(spots, key=lambda one: one[:3])


def shared_out(spots, order, many, ways):
    """Groups of those spots, for one trap from each: a group for each chest or door that they lie before, else for so many equal parts of where the way is narrow. So they don't all lie behind the entrance"""
    if order.where == "entry" or not spots:
        return []
    if order.where == "before":
        return [[one for one in spots if one[1] == goal] for goal in sorted({one[1] for one in spots})]
    slim = min(one[0] for one in spots) + 1.5
    spots = [one for one in spots if one[0] <= slim]
    far = [ways.meters(*one[3]) for one in spots]
    low, part, out = min(far), max((max(far) - min(far)) / many, 0.01), []
    for n in range(many):
        some = [(round(one[0]), abs(at - low - (n + 0.5) * part), *one[1:3], one) for at, one in zip(far, spots) if n == min(many - 1, int((at - low) / part))]
        out.append([one for *_, one in sorted(some, key=lambda one: one[:4])])
    return out


def by_harm(yard, traps, spots, climbs):
    """The same traps for these spots, the worst one where the level is highest, and of spots with one level the farthest from the entrance. traps: [(level, trap)], spots: [meters on foot]. None becomes too strong
    for its spot: of the traps for the first so many spots none is for a higher level than the last of these"""
    row = sorted(range(len(traps)), key=lambda n: (traps[n][0], climbs * spots[n]))
    sorted_ = sorted((trap for _, trap in traps), key=lambda trap: (yard.level_of_trap(trap), trap.harm, trap.row))
    return [(traps[n][0], trap) for n, trap in sorted(zip(row, sorted_), key=lambda one: one[0])]


def put(root, yard, level_at, order, never, ways, seed, given, up, taken, lacks, every, room, but, apart=NEAREST, climbs=0):
    def fit(spots):
        """[(level, trap)], each for the level of its own spot"""
        some = [(level, chosen(yard, level, len(spots), seed, order.kind, never)[n]) for n, level in enumerate(level_at(*spot) for spot in spots)]
        return by_harm(yard, some, [ways.meters(*spot) for spot in spots], climbs) if climbs else some
    inside, there = yardstick.within(every, room, but), f" in room {room[0]}" if room else ""
    if order.where in ("chest", "door"):
        those = [one for one in goals_of(root, order.where, inside) if not is_trap(one)]
        those = [one for one in those if yardstick.within(every, order.near)(*yardstick.spot(one), yardstick.AT_A_DOOR)] or those  # "three in the last chamber and one on the chest"
        those = named(those, order.what)
        those = hoard.ranked(those, ways) if order.where == "chest" else sorted(those, key=lambda one: -ways.meters(*yardstick.spot(one)))
        if order.where == "chest" and re.search(r"\b(?:front|first|nearest)\b", order.what):
            those.reverse()
        near = [one for one in those if apart > NEAREST and ways.meters(*yardstick.spot(one)) < apart]
        those = [one for one in those if not any(one is other for other in near)][:order.many]
        for one, (level, trap) in zip(those, fit([yardstick.spot(one) for one in those])):
            arm(one, trap, level)
        lost = order.many - len(those) if order.many < ALL else int(not those)
        lacks += [f"NOT POSSIBLE: {lost} {'more ' if those else ''}on a {order.where}{there}, for there is " + ("no other one without a trap" if goals_of(root, order.where, inside) else "none") + (" that far from the entrance" if near else "")
                  + (f'. One on the ground where people come in: "a trap at the entrance of room {room[0]}"' if room and order.where == "door" else "")] if lost else []
        return [(yardstick.name_of(one), yardstick.spot(one), told(yard.traps[int(one["TrapType"])])) for one in those]
    many, out, spots = min(order.many, 12), [], on_foot(root, order, ways, every, room, but, apart)
    groups = shared_out(spots, order, many, ways)
    for some, each in [*((group, 1) for group in groups), (spots, many if order.many < ALL or order.where != "before" else 0)]:
        for *_, n, spot, way in some:
            if len(out) == many or not each:
                break
            if all(math.dist(spot, other) >= APART for other in taken):
                taken.append(spot)
                out.append((spot, outline(way, n, ways.wide(*spot))))
                each -= 1
    rows, new = [], []
    for (spot, corners), (level, trap) in zip(out, fit([spot for spot, _ in out])):
        new.append(trigger(trap, level, *spot, up(*spot) or 0.0, corners, given.get(trap.row)))
        rows.append(("The ground", (round(spot[0], 1), round(spot[1], 1)), told(trap)))
    if climbs:  # harder is harder to find as well, and that one sees before it hurts
        least = 0
        for one in sorted(new, key=lambda one: climbs * ways.meters(*yardstick.spot(one))):
            least = max(least + 1, int(one["TrapDetectDC"]))
            one["TrapDetectDC"] = gff.Byte(min(250, least))
    root["TriggerList"] = gff.List([*(root.get("TriggerList") or ()), *new])
    goal = "out" if OUT.search(order.what) else "door" if DOOR.search(order.what) else "chest"
    those = goals_of(root, goal, inside) if order.where == "before" else []
    lost = many - len(out) if order.many < ALL else int(not out)
    if those and order.many == ALL:  # one trap is enough for two chests side by side
        lost = sum(all(math.dist(yardstick.spot(one), yardstick.spot(trap)) > (apart + 3 if goal == "out" else 5.5) for trap in root["TriggerList"] if is_trap(trap)) for one in (those if goal == "out" else named(those, order.what)))
    if lost:
        where = f" before a {'way out' if goal == 'out' else goal}{there}" if order.where == "before" else {"entry": f" at the entrance of room {room[0]}", "to": f" on the way to room {room[0]}"}.get(order.where, there) if room else ""
        why = "there is none" if order.where == "before" and not those else "no other place on the way is far enough from the entrance and from the others"
        lacks.append(f"NOT POSSIBLE: {lost} {'more ' if out else ''}on the ground{where}, for {why}")
    return rows


def farthest(ways):
    return [ways.spot(max(ways.far, key=ways.far.get))] if ways.far else []


def told(trap):
    return f"{yardstick.an(trap.strength)} {trap.name} trap, " + (f"{trap.harm:g} harm on average" if trap.harm else "no harm by dice") + f", to find {trap.find}, to undo {trap.undo}"
