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
APART, DEEP = 4.0, 2.0  # meters: from one to the next, and how long one is on the way
WORSE = r"(?:harder|stronger|worse|deadlier|nastier|(?:more )?dangerous)"
DEEPER = re.compile(rf"\b(?:deeper|farther|further)\b[^.;]*\b{WORSE}\b|\b{WORSE}\b[^.;]*\b(?:deeper|farther|further)\b", re.I)
WAY_IN = re.compile(r"\b(?:but )?(?:never|not|no|none|nothing)(?: traps?)?(?: (?:right|directly|near|close to|at|on|in|by|around|the))+ (?:way in|entrance|entry|entryway)\b", re.I)


class Order(NamedTuple):
    many: int
    kind: str    # "fire" or ""
    where: str   # "way", "before", "door", "chest"
    what: str    # the words for the place
    more: bool   # besides those that are there
    deeper: bool = False  # the deeper, the harder
    apart: float = 7.0    # meters from the entrance that stay free


def read(what):
    """-> ([Order], {kinds that nobody wants}, whether all shall go, the sentence without what was about traps)"""
    orders, never, rest, about = [], set(), [], False
    deeper, apart = bool(DEEPER.search(what)), 15.0 if WAY_IN.search(what) else 7.0
    gone = bool(re.search(r"\b(?:remove|take away|get rid of|clear|delete)\b[^,;]*\btraps?\b|\b(?:no|without)(?: any)?(?: more)? traps?\b(?! (?:with|of))", what, re.I))
    for clause in re.split(r"\s*(?:[,;.]|\band\b|\bbut\b)\s*", WAY_IN.sub(" ", what)):
        kinds = {kind for kind, words in KINDS.items() if re.search(rf"\b(?:{words})\b", clause, re.I)}
        if re.search(r"\b(?:no|not|without|never)\b", clause, re.I) and kinds:
            never |= kinds
            continue
        has = re.search(r"\btrap(?:s|ped)?\b", clause, re.I)
        found = re.search(rf"\b{COUNT}\s*(?:more\s+)?(?:[\w-]+\s+){{0,3}}?traps?\b", clause, re.I) if has else re.match(rf"\s*{COUNT}\s*(?:(?:on|in|at|before|by|near|under|behind)\b|in front of\b)", clause, re.I) if about else None
        if not (has or found and found[1]) or gone:
            rest += [clause] if not has else []
            continue
        about, place = True, clause[has.end():] if has and re.search(r"\b(?:on|in|at|before|by|near|under|behind|front)\b", clause[has.end():], re.I) else re.sub(r"\btrap\w*\b", " ", clause)
        if re.search(r"\b(?:the|these|those|its|all|existing) traps\b", clause, re.I) and not re.search(r"\b(?:on|in|at|before|by|near|front)\b", place, re.I):
            continue  # those that are there
        chest = re.search(hoard.RICH.pattern + "|" + hoard.POOR.pattern + r"|\bcontainers?\b", place, re.I)
        where = "before" if BEFORE.search(place) and (chest or DOOR.search(place)) else "way" if WAY.search(place) else "chest" if chest else "door" if DOOR.search(place) else "way"
        number = (found[1] or "").lower() if found else ""
        many = int(number) if number.isdigit() else NUMBERS.get(number, 0)
        every = re.search(r"\b(?:all|every|each)\b", clause, re.I)
        plural = re.search(r"\btraps\b", clause, re.I) or where in ("chest", "door") and re.search(r"\b(?:chests|doors|gates|barrels|crates|containers)\b", place, re.I)
        orders.append(Order(99 if every else many or (3 if plural else 1), next(iter(sorted(kinds)), ""), where, " ".join(place.split()).lower(), bool(re.search(r"\b(?:more|another|also|too)\b", clause, re.I)), deeper, apart))
    return orders, never, gone, ", ".join(rest)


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
    """Those that the words mean, or all if they mean none of them"""
    parts = {part.rstrip("s") for part in re.findall(r"[a-z]{3,}", words)}
    return [one for one in entries if parts & {part.rstrip("s") for part in yardstick.name_of(one).lower().split()}] or list(entries)


def is_trap(entry):
    return bool(int(entry.get("TrapFlag", 0)))


def ours(entry):
    return bool(hoard.variable(entry, MARK))


def disarm(entry):
    entry["TrapFlag"] = gff.Byte(0)
    with_variables(entry, {MARK: None})


def set_up(root, yard, level, orders, never, gone, ways, seed, hands, given=None, up=lambda x, y: 0.0):
    """-> ([(name, spot, what becomes of it)], whether something was changed, [what wasn't possible]). hands: yardstick.Hands"""
    given, rows, lacks, before = given or {}, [], [], repr(root)
    things = lambda key: [one for one in root.get(key) or ()]
    if gone or orders:
        keep = any(order.more for order in orders) and not gone
        for key in ("TriggerList", "Door List", "Placeable List"):
            left = things(key)
            for one in [*left]:
                if not is_trap(one) or keep or not gone and not ours(one):
                    continue
                if not (why := hands.off(one, not ours(one))):
                    rows += [(yardstick.name_of(one), yardstick.spot(one), "its trap goes")] if gone else []
                    hands.changed += [] if ours(one) else [one]
                    disarm(one)
                    left = [other for other in left if other is not one] if key == "TriggerList" else left
                elif gone:
                    rows.append((yardstick.name_of(one), yardstick.spot(one), f"its trap stays, {why}"))
            if len(left) < len(things(key)):
                root[key] = gff.List(left)
    if not orders and not gone:  # those that are there shall fit
        for key in ("TriggerList", "Door List", "Placeable List"):
            for one in things(key):
                trap = yard.traps.get(int(one.get("TrapType", 0))) if is_trap(one) else None
                if not trap:
                    continue
                least, spot, name = yard.level_of_trap(trap), yardstick.spot(one), yardstick.name_of(one)
                fits = least <= level and int(one.get("DisarmDC", 0)) <= yard.skill(level) and int(one.get("TrapDetectDC", 0)) <= yard.skill(level, 15) and (not ours(one) or least > level - 6)
                if fits:
                    continue
                if why := hands.off(one, not ours(one)):
                    rows.append((name, spot, f"stays, though its {trap.strength} {trap.name} trap doesn't fit: {why}"))
                    continue
                hands.changed += [] if ours(one) else [one]
                try:
                    new = fitting(yard, level, trap.name)[0]
                except ValueError:
                    new = fitting(yard, level)[0]
                arm(one, new, level)
                rows.append((name, spot, f"{yardstick.an(new.strength)} {new.name} trap instead of the {trap.strength} {trap.name} one"))
    taken = [yardstick.spot(one) for one in things("TriggerList")]
    for number, order in enumerate(orders):
        rows += put(root, yard, level, order, never, ways, f"{seed} {number}", given, up, taken, lacks)
    return rows, repr(root) != before, lacks


def put(root, yard, level, order, never, ways, seed, given, up, taken, lacks):
    chests = [one for one in root.get("Placeable List") or () if yardstick.opened(one)]
    if order.where in ("chest", "door"):
        those = [one for one in (chests if order.where == "chest" else root.get("Door List") or ()) if not is_trap(one) and not (order.where == "door" and str(one.get("LinkedTo", "")))]
        those = named(those, order.what)
        those = hoard.ranked(those, ways) if order.where == "chest" else sorted(those, key=lambda one: -ways.meters(*yardstick.spot(one)))
        if order.where == "chest" and re.search(r"\b(?:front|first|nearest)\b", order.what):
            those.reverse()
        far = lambda one: ways.meters(*yardstick.spot(one))
        those = [one for one in those if order.apart <= 7 or far(one) >= order.apart][:order.many]
        traps = chosen(yard, level, len(those), seed, order.kind, never)
        if order.deeper:
            those, traps = sorted(those, key=far), by_harm(yard, traps)
        for one, trap in zip(those, traps):
            arm(one, trap, level)
        lost = order.many - len(those) if order.many < 99 else 0
        lacks += [f"NOT POSSIBLE: {lost} more on a {order.where}, for there is no other one without a trap{' that far from the entrance' if order.apart > 7 else ''}"] if lost else []
        return [(yardstick.name_of(one), yardstick.spot(one), told(yard.traps[int(one["TrapType"])])) for one in those]
    goals = named(chests, order.what) if order.where == "before" and not DOOR.search(order.what) else [one for one in root.get("Door List") or () if not str(one.get("LinkedTo", ""))] if order.where == "before" else chests
    goals = [yardstick.spot(one) for one in (hoard.ranked(goals, ways) if goals else [])] or farthest(ways)
    spots = []
    for goal in goals[:6]:
        way = ways.way(*goal)
        for n, spot in enumerate(way):
            left = math.dist(spot, way[-1])
            if ways.meters(*spot) >= order.apart and (left >= 2 if order.where == "way" else 1 <= left <= 5):
                spots.append((ways.wide(*spot) if order.where == "way" else abs(left - 2.5), goals.index(goal), n, spot, way))
    many, out = min(order.many, 12), []
    for tight, _, n, spot, way in sorted(spots, key=lambda one: one[:3]):
        if len(out) == many:
            break
        if all(math.dist(spot, other) >= APART for other in taken):
            taken.append(spot)
            out.append((spot, outline(way, n, ways.wide(*spot))))
    rows, new, traps = [], [], chosen(yard, level, len(out), seed, order.kind, never)
    if order.deeper:
        out, traps = sorted(out, key=lambda one: ways.meters(*one[0])), by_harm(yard, traps)
    for (spot, corners), trap in zip(out, traps):
        new.append(trigger(trap, level, *spot, up(*spot) or 0.0, corners, given.get(trap.row)))
        rows.append(("The ground", (round(spot[0], 1), round(spot[1], 1)), told(trap)))
    root["TriggerList"] = gff.List([*(root.get("TriggerList") or ()), *new])
    if len(out) < many:
        lacks.append(f"NOT POSSIBLE: {many - len(out)} more on the ground, for no other place on the way is far enough from the entrance and from the others")
    return rows


def by_harm(yard, traps):
    """The harmless ones first"""
    return sorted(traps, key=lambda trap: (yard.level_of_trap(trap), trap.harm, trap.row))


def farthest(ways):
    return [ways.spot(max(ways.far, key=ways.far.get))] if ways.far else []


def told(trap):
    return f"{yardstick.an(trap.strength)} {trap.name} trap, " + (f"{trap.harm:g} harm on average" if trap.harm else "no harm by dice") + f", to find {trap.find}, to undo {trap.undo}"
