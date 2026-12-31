"""A gorge, a chasm or a river that cuts the land in two from one edge to the other, and the one bridge that leads over it: "a stone bridge over a deep gorge, a camp, on the other side a watchtower". What is said
for this side lies where people come in, all else beyond. rooms.py plans the rest of the land. Library "rooms"."""
import copy
import math
import re
import types
from typing import NamedTuple

import jobs
import tilesense
from land import AROUND, SIDE_NAMES, SIDES, edge, turned
from openair import ADJECTIVES, BEYOND, DEEP, HERE

WET = re.compile(r"\b(?:rivers?|canals?)\b")
BRIDGE = re.compile(r"\b(?:foot)?bridges?\b")
BROKEN = re.compile(r"\b(?:broken|collapsed|ruined|fallen|destroyed|burnt|burned|shattered|half)(?:[ -](?!(?:and|or|with|over)\b)[a-z]+){0,2} (?:foot)?bridge\b|\bbridge (?:that |which )?(?:is|has|lies)(?: \w+)? (?:broken|collapsed|ruined|fallen|destroyed|burnt)\b")
ISLANDS = re.compile(r"\b(?:islands?|islets?|platforms?)\b")  # these are joined by bridges, and nothing lies on this side or the other
AT = r"(?:(?:at|by|near|beside|around|with|and|before|along) )?"
TAIL = r"(?: (?:that|which|running|runs|flowing|flows|from|cutting|cuts|dividing|divides|splitting|splits|winding|winds|through|in the middle)\b[^,;.]*?(?=[,;.]|$| (?:and|with) (?:an?|the|one|two|three)\b))?"
ACROSS = rf"(?: (?!(?:and|with)\b)[\w'’-]+){{0,4}}? ?\b(?:over|across|above|spanning|crossing|spans|crosses) (?:an?|the|this|that|one)? ?{ADJECTIVES}{DEEP}\b{TAIL}"
CROSSING = re.compile(rf"\b{AT}(?:(?:an?|the|one|its) )?{ADJECTIVES}(?:foot)?bridges?{ACROSS}")  # "at an old bridge that leads over a deep gorge"
A_BRIDGE = re.compile(rf"(?:\b(?:with|and|at|by|near) |(?<![^,;.])\s*)(?:an?|one|a single|only one) {ADJECTIVES}(?:foot)?bridge\b(?: (?:that |which )?(?:leads?|goes|spans?|cross(?:es)?|runs|is|over|across)\b[^,;.]*)?")  # "a gorge, a bridge leads over it"
A_GORGE = re.compile(rf"\b(?:(?:over|across|above|along|at|by|near|beside|around|with|and|before) )?(?:(?:an?|the|one|its) )?{ADJECTIVES}{DEEP}\b{TAIL}")
RUNS = re.compile(r"\bfrom (?:the )?(north|south|east|west)\w* to (?:the )?(north|south|east|west)")
WIDE, NARROW = re.compile(r"\b(?:wide|broad|huge|vast|great|mighty|giant|enormous)\b"), re.compile(r"\b(?:narrow|small|little)\b")
CAMPS = r"(?:camps?|encampments?|campsites?|hide ?outs?)"
# what gets open ground of its own on its side of the gorge, whether the tileset has a building for it or not
PLACE = re.compile(rf"\b(?P<what>{CAMPS}|(?:(?:watch|guard|wizard|mage|look ?out|bell) ?)?towers?|ruins?|shrines?|temples?|chapels?|church(?:es)?|altars?|graves?|graveyards?|cemeter(?:y|ies)|tombs?|crypts?|mausoleums?|(?:stone|standing) (?:circles?|stones?)|obelisks?"
                   r"|monuments?|outposts?|forts?|fortress(?:es)?|keeps?|castles?|gate ?houses?|guard ?(?:houses?|posts?)|toll ?(?:houses?|gates?|booths?)|farms?|farmhouses?|farmsteads?|barns?|(?:wind|water)?mills?|inns?|taverns?|houses?|homes?|cottages?|huts?|cabins?"
                   r"|lodges?|hovels?|shacks?|villages?|hamlets?|settlements?|markets?|quarr(?:y|ies)|orchards?|gardens?|fields?)$")
HOLY = re.compile("shrine|temple|chapel|church|altar")
HOMES = {"village": 4, "settlement": 4, "hamlet": 3}  # houses that nobody has counted
LEAST = 9, 6  # tiles: so far it is from edge to edge over the gorge, and along it
ENDS = "Near end of the bridge", "Far end of the bridge"


class Crossing(NamedTuple):
    """A gorge that was asked for"""
    parts: list  # [(whether it lies beyond: True, False or None if nobody said, the words)] for all that isn't about the gorge itself
    called: str  # "deep gorge"
    deep: str    # its ground
    other: bool  # the tileset has none such, and takes this one
    ground: str  # what one stands on beside it
    over: str    # what crosses the edges of the tiles as a bridge
    road: str    # the road that leads up to it, or ""
    wide: int    # corners
    runs: str    # "north" from north to south, "east" from east to west, "" as it comes
    built: list  # the buildings that were chosen, for the next one to be another
    broken: str = ""  # "a broken bridge": what is left of it stands at both rims, and nothing leads over


class Spot(NamedTuple):
    """Where a building belongs: into that room of the wish, or on that side of the gorge"""
    room: dict | None
    beyond: bool | None


class Cut(NamedTuple):
    """The gorge of one plan"""
    band: frozenset   # its corners
    side: dict        # {corner: whether it lies beyond}
    tiles: tuple      # those of the bridge, from this side to the other
    heads: tuple      # the corners of open ground before and behind it
    ends: tuple       # the middle of the gorge at both edges of the area, as corners
    near: str         # where people come in: "south"


def spans(tileset, ground, deep, roads):
    """(what leads over this deep, the road that leads up to that or "") on whole tiles, or None. A tileset without bridges has a road over its water"""
    has = lambda corners, edges: all((turned(tuple((name, 0) for name in corners), n), turned(edges, n)) in tileset.shapes for n in range(4))
    shore = deep, deep, ground, ground
    if not has(shore, ("",) * 4):
        return None
    names = {str(what).lower(): str(tileset.called.get(str(what).lower(), what)).lower() for what in tileset.crossers}
    for over in [*(name for name, said in names.items() if BRIDGE.search(f"{name} {said}")), *roads]:
        if has((deep,) * 4, (over, "", over, "")) and (has(shore, (over, "", "", "")) or has(shore, (over, "", over, ""))):
            road = next((road for road in roads if has(shore, (over, "", road, ""))), "")
            if road or has(shore, (over, "", "", "")):
                return over, road
    return None


def heard(text, tileset, tiles, solid, open_, gaps, roads):
    """-> (the Crossing that these words ask for, the words without it), or (None, the same words). tiles: how many the area has. solid: what lies between its rooms, open_: the grounds of rooms, the usual one
    first, gaps: {"chasm": what the tileset calls it, or None}, roads: what it calls its roads"""
    if not BRIDGE.search(text) or not (word := re.search(rf"\b{DEEP}\b", text)) or ISLANDS.search(text) or tileset.interior or solid in (None, "rock", "black", "wall"):
        return None, text
    kinds = [gaps.get(kind) for kind in (("water",) if WET.search(word[0]) else ("chasm", "pit"))]
    found = next(((deep, ground, way) for deep in dict.fromkeys(filter(None, [*kinds, *gaps.values()])) for ground in open_ if (way := spans(tileset, ground, deep, roads))), None)
    if not found:
        return None, text
    deep, ground, (over, road) = found
    about = " ".join(hit[0] for hit in A_GORGE.finditer(text))
    called = re.search(rf"((?:(?!(?:an?|the|one|its|over|across|above|along|at|by|near|beside|around|with|and|before)\b)[\w'’-]+ ){{0,2}}){DEEP}\b", text)[0]
    runs = RUNS.search(about)
    rest = A_BRIDGE.sub(" ", CROSSING.sub(" ", text))
    parts = sided(rest)
    return Crossing(parts, called, deep, deep not in kinds, ground, over, road, 4 if WIDE.search(called) else 2 if NARROW.search(called) or tiles < 400 else 3, "" if not runs else "north" if runs[1] in ("north", "south") else "east", [], "a broken bridge" if BROKEN.search(text) else ""), ", ".join(words for _, words in parts)


def sided(text):
    """The words in pieces, each with the side of the gorge that it is for -> [(beyond, its words without that)]. "On this side a camp, a hut" are both here; "a camp, a tower on the other side" is a
    tower there; "a mill, a tower and a hut on the other side" are two there"""
    said, now, joint = [], None, ""
    for piece in re.split(r"([,;.]|\band\b)", text):
        if re.fullmatch(r"[,;.]|and", piece):
            joint = piece
            continue
        hit = next((hit for hit in (BEYOND.search(piece), HERE.search(piece)) if hit), None)
        words = " ".join(A_GORGE.sub(" ", f"{piece[:hit.start()]} {piece[hit.end():]}" if hit else piece).split())
        side = hit.re is BEYOND if hit else now
        if hit and not re.search(r"\w", piece[:hit.start()]):  # it stands first, so what follows is there, too
            now = side
            words = re.sub(r"^(?:there )?(?:is|are|lies|lie|stands?|waits?) ", "", words)
        elif hit and joint == "and" and len(said) > 1 and said[-1][0] is None:  # of two the first is where people come in
            said[-1] = side, *said[-1][1:]
        words = re.sub(r" (?:is|are|lies|lie|stands?|waits?)$", "", re.sub(r"^(?:that|which) ", "", words))
        if re.search(r"[a-z\ue300-\ue3ff]{2}|[\ue300-\ue3ff]", words):
            said.append((side, words, " and " if joint == "and" else f"{joint or ','} "))
        joint = ""
    out = []
    for side, words, between in said:  # one text again for each side: what is said of one may be about the one before
        if out and out[-1][0] is side:
            out[-1] = side, f"{out[-1][1]}{between}{words}"
        else:
            out.append((side, words))
    return out


def place(wish, part, beyond):
    """Open ground for a camp, a tower, a shrine .. of these words, with the buildings that the tileset has for it -> whether they name one"""
    head = re.split(r" (?:of|with|for|in|on|at|by|near|beside|behind|before|around|where|who|which|that)\b", part)[0].strip()
    if not (hit := PLACE.search(head)) or re.match(r"(?:no|without)\b", head):
        return False
    from rooms import many, number_in
    what = re.sub(r"(?<!s)s$", "", hit["what"])
    count = HOMES.get(what) or min(max(1, many(head, hit["what"])), 6)
    if what in HOMES and (hit_ := re.search(r"\bwith ((?:[a-z]+|\d+) )(?:houses|cottages|huts)\b", part)):
        count = min(number_in(hit_[1], count), 6)
    room = {"size": None, "ground": wish.crossing.ground, "called": re.sub(r"^(?:an?|the|one|its) ", "", head).capitalize(), "said": part, "kind": hit["what"] if re.fullmatch(CAMPS, hit["what"]) else None, "beyond": beyond}
    size, door = 1, False
    for _ in range(count):
        if not (one := building(wish, "house" if what in HOMES else head)):
            if asks := wish.counted(part) or [("altar", 1, "")] * bool(HOLY.search(what)):
                wish.asks[len(wish.rooms)] = asks
            elif not room["kind"]:
                wish.unknown.append(part)  # there is a clearing for it, and nothing stands there yet
            break
        group = wish.set.groups[one["group"]]
        size, door = max(size, group["columns"], group["rows"]), door or bool(doorway(wish.set, one["group"]))
        wish.landmarks.append((one, Spot(room, beyond)))
    deep = max(3, min(size + 1, 6))
    room |= {"side": deep, "long": min(deep * count, 9) if count > 1 else deep + 1 + 2 * door}
    wish.rooms.append(room)
    return True


def building(wish, words):
    """The building of the tileset for these words, another one each time, or None. It stands on level open ground, so none that needs a slope. One with a piece of road at its door only if there is no other"""
    land, crossing = types.SimpleNamespace(set=wish.set), wish.crossing
    tiles = lambda one: [number for number in wish.set.group_tiles[one["group"]] if number >= 0]
    name = lambda one: {"name": wish.set.groups[one["group"]]["name"]}
    level = lambda one: all(corner == (crossing.ground, 0) for number in tiles(one) for corner in wish.set.tiles[number])
    found, stand = [one for one in wish.feature(words) if level(one)], [*crossing.built]
    while not found and (one := next(filter(None, (alike(land, words, stand) for alike in jobs.ALIKE)), None)) and stand.count(name(one)) < 99:
        rest = [] if level(one) and not doorway(wish.set, one["group"]) else [name(one)] * 99  # not this one again
        found, stand = [] if rest else [one], stand + rest
    if not found and (roads := [one for one in wish.set.entries if level(one) and stand.count(name(one)) >= 99]):
        found = [min(roads, key=lambda one: (crossing.built.count(name(one)), len(tiles(one))))]
    if found:
        crossing.built.append(name(found[0]))
    return found[0] if found else None


def doorway(tileset, group):
    """What leads out of a building, such as a piece of road: [(its column, its row, side, what crosses there)]"""
    from rooms import openings
    return openings(tileset, group)


def at_the_door(draft, group, x, y, turns):
    """Draws what a building has at its door, for the ground has to fit when it comes"""
    cover = draft.land.covers(group, x, y, turns)
    for (a, b), number in cover.items():
        for (dx, dy), what, side in zip(SIDES, turned(draft.land.set.edges[number], turns), range(4)):
            if what and (a + dx, b + dy) not in cover:
                draft.land.edge[edge(a, b, side)] = what
                draft.laid.add(edge(a, b, side))


def shared(rooms, ground):
    """Each room gets its side. If nobody said any, the first half lies where people come in. Where nothing is named there is a clearing, for a bridge leads somewhere"""
    if any(room.get("beyond") is not None for room in rooms):
        for room in rooms:
            room["beyond"] = bool(room.get("beyond"))
    else:
        for n, room in enumerate(rooms):
            room["beyond"] = n >= math.ceil(len(rooms) / 2)
    for beyond in (False, True):
        if all(room["beyond"] is not beyond for room in rooms):
            rooms.append({"size": "small", "ground": ground, "said": "", "beyond": beyond})


def cut(box, crossing, deal, side=None):
    """Where the gorge runs in one plan, and where the bridge is -> Cut. side: where people come in, if that was said"""
    x1, y1, x2, y2 = box
    fits = {"north": x2 - x1 >= LEAST[0] and y2 - y1 >= LEAST[1], "east": y2 - y1 >= LEAST[0] and x2 - x1 >= LEAST[1]}
    runs = crossing.runs or ("east" if side in ("north", "south") else "north" if side in ("east", "west") else "")
    ways = [way for way in ([runs] if runs else fits) if fits[way]]
    if not ways:
        raise ValueError(f"A gorge with land on both sides needs {LEAST[0]} tiles from its near side to its far one and {LEAST[1]} along it, and here are {x2 - x1} x {y2 - y1}{f' with the way in at the {side}' if side else ''}. Make the area larger, 12 x 12 is enough")
    runs = deal.choice(ways)
    (a1, a2, b1, b2), at = ((x1, x2, y1, y2), lambda a, b: (a, b)) if runs == "east" else ((y1, y2, x1, x2), lambda a, b: (b, a))
    wide = max(2, min(crossing.wide, (b2 - b1 - 6) // 3))
    low, high = b1 + 4, b2 - 3 - wide
    if b2 - b1 > 16:  # in a wide land both sides are wide
        low, high = b1 + (b2 - b1) // 3, b2 - (b2 - b1) // 3 - wide
    bridge = deal.randint(a1 + max(2, (a2 - a1) // 4), a2 - 1 - max(2, (a2 - a1) // 4))
    begin = dict.fromkeys(range(bridge - 1, bridge + 3), deal.randint(low, high))
    for step, first in ((-1, bridge - 2), (1, bridge + 3)):  # it winds, but not at the bridge
        turn = deal.choice((-1, 0, 1))
        for a in range(first, a1 - 1 if step < 0 else a2 + 1, step):
            turn = deal.choice((-1, 0, 1)) if deal.random() < 0.5 else turn
            begin[a] = min(high, max(low, begin[a - step] + turn))
    first = side in ("south", "west") if side else deal.random() < 0.5  # people come in where b is small
    band = frozenset(at(a, b) for a in range(a1, a2 + 1) for b in range(begin[a], begin[a] + wide))
    sides = {at(a, b): (b >= begin[a]) == first for a in range(a1, a2 + 1) for b in range(b1, b2 + 1)}
    tiles, heads = [at(bridge, b) for b in range(begin[bridge] - 1, begin[bridge] + wide)], [frozenset(at(bridge + n, b + k) for n in (0, 1) for k in (0, 1)) for b in (begin[bridge] - 2, begin[bridge] + wide)]
    near = ("south" if first else "north") if runs == "east" else "west" if first else "east"
    middle = lambda a: at(a, begin[a] + (wide - 1) / 2)
    return Cut(band, sides, tuple(tiles if first else tiles[::-1]), tuple(heads if first else heads[::-1]), (middle(a1), middle(a2)), near)


def dig(land, crossing, gorge, solid, box):
    """Draws the gorge and its bridge into land that has its rooms already. Trees stay at the rim as far as the tileset has them there -> whether all of it fits"""
    land.paint(gorge.band, crossing.deep)
    for head in gorge.heads:
        land.paint(head, crossing.ground)
    land.link(gorge.tiles, crossing.over)
    x1, y1, x2, y2 = box
    todo = {(x + dx, y + dy) for x, y in (*gorge.band, *gorge.heads[0], *gorge.heads[1]) for dx in (-1, 0) for dy in (-1, 0) if x1 <= x + dx < x2 and y1 <= y + dy < y2}
    while wrong := next((tile for tile in sorted(todo) if not land.fits(*tile)), None):
        wood = [(wrong[0] + dx, wrong[1] + dy) for dx, dy in AROUND if land.corner[wrong[0] + dx, wrong[1] + dy][0] == solid]
        if not wood:
            return False
        land.paint(wood, crossing.ground)
        todo |= {(x + dx, y + dy) for x, y in wood for dx in (-1, 0) for dy in (-1, 0) if x1 <= x + dx < x2 and y1 <= y + dy < y2}
    return True


def lead(draft):
    """A road from the one edge to the other, over the bridge -> whether there is one"""
    land, crossing, gorge = draft.land, draft.wish.crossing, draft.cut
    if not crossing.road:
        return False
    before, laid, ways = (dict(land.corner), dict(land.edge)), set(draft.laid), []
    x1, y1, x2, y2 = draft.box
    rim = {(x, y) for x in range(x1, x2) for y in range(y1, y2) if x in (x1, x2 - 1) or y in (y1, y2 - 1)}
    shores = {(x + dx, y + dy) for x, y in gorge.band for dx in (-1, 0) for dy in (-1, 0)}
    held = draft.reserved & {*gorge.tiles, *draft.heads()}
    draft.reserved -= held
    for end, beyond in ((gorge.tiles[0], False), (gorge.tiles[-1], True)):
        gate = next((draft.rooms[n] for n in draft.entered if draft.rooms[n].name.startswith("Way out") and gorge.side[min(draft.rooms[n].spots)] is beyond), None)
        starts = gate.tiles & rim if gate else {(x + dx, y + dy) for cover in draft.doorsteps for x, y in cover for dx, dy in SIDES if gorge.side[x, y] is beyond}  # in a wood one comes in between the trees, by a door
        starts = [(x, y) for x, y in sorted(starts - shores - draft.reserved) if draft.inside(x, y) and (gate or all(land.corner[x + dx, y + dy][0] == crossing.ground for dx, dy in AROUND))]
        way = starts and draft.lane(starts, {end}, crossing.road, crossing.ground, shores - {end})
        if not way or not draft.lay("road", way, crossing.road, crossing.ground):
            land.corner, land.edge = before
            draft.laid, draft.lanes = laid, [one for one in draft.lanes if one[0] != "road"]
            draft.reserved |= held
            return False
        ways.append(way)
    draft.reserved |= held
    draft.lanes = [one for one in draft.lanes if one[0] != "road"] + [("road", [*ways[0], *gorge.tiles[1:-1], *ways[1][::-1]])]
    return True


def only_way(land, draft, rooms, built):
    """Whether nobody gets to the rooms beyond without the bridge. rooms: {number: its tiles}, built: rooms.as_built"""
    trial = copy.copy(land)
    trial.edge = {line: what for line, what in land.edge.items() if line not in {edge(*a, SIDES.index((b[0] - a[0], b[1] - a[1]))) for a, b in zip(draft.cut.tiles, draft.cut.tiles[1:])}}
    beyond = {number for number, tiles in rooms.items() if draft.cut.side[min(next(room for room in draft.rooms if room.tiles == tiles).spots)]}
    return {*tilesense.cut_off(built(trial, draft)[0], land.set, *land.size, rooms)} == beyond


def broken_down(land, draft):
    """Takes the bridge out again, for a broken one. The plan had it, so both sides are as for a whole one: a road leads to the rim, as near as the tileset has an end for it -> {the tiles that changed}"""
    gorge, changed = draft.cut, set()
    if not draft.wish.crossing.broken:
        return changed
    roads = [way for kind, way in draft.lanes if kind == "road"]
    draft.lanes = [one for one in draft.lanes if one[0] != "road"] + [("road", part) for way in roads for whole in ("".join(" " if tile in gorge.tiles else "x" for tile in way),) for part in (way[hit.start():hit.end()] for hit in re.finditer("x+", whole)) if len(part) > 1]
    back = lambda a, b: (2 * a[0] - b[0], 2 * a[1] - b[1])
    for a, b in zip(gorge.tiles, gorge.tiles[1:]):
        land.edge.pop(edge(*a, SIDES.index((b[0] - a[0], b[1] - a[1]))), None)
        changed |= {a, b}
    for a, b in ((gorge.tiles[0], gorge.tiles[1]), (gorge.tiles[-1], gorge.tiles[-2])):
        seen = {b}
        while land.inside(*a) and not land.fits(*a):  # no tile has the end of a road there: it ends one tile before
            way = next((n for n, (dx, dy) in enumerate(SIDES) if land.edge.get(edge(*a, n)) and (a[0] + dx, a[1] + dy) not in seen), None)
            if way is None:
                break
            del land.edge[edge(*a, way)]
            seen.add(a)
            a = a[0] + SIDES[way][0], a[1] + SIDES[way][1]
            changed.add(a)
    return changed


def stumps(draft):
    """What is left of a broken bridge, in words for make_thing: at both rims, and each looks over the gorge"""
    gorge = draft.cut
    out = []
    for a, b in ((gorge.tiles[0], gorge.tiles[1]), (gorge.tiles[-1], gorge.tiles[-2])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        out.append(f"{draft.wish.crossing.broken} 3 m wide and 6 m deep at {a[0] * 10 + 5 - 3 * dx}, {a[1] * 10 + 5 - 3 * dy} facing {SIDE_NAMES[SIDES.index((dx, dy))]}")
    return out


def told(draft, order):
    """The gorge and its bridge in words"""
    crossing, gorge = draft.wish.crossing, draft.cut
    spot = lambda at: f"x {at[0] * 10:g}, y {at[1] * 10:g}"
    heads = [spot([sum(v) / 4 for v in zip(*head)]) for head in gorge.heads]
    lies = [[str(number) for number, n in enumerate(order, 1) if gorge.side[min(draft.rooms[n].spots)] is beyond] for beyond in (False, True)]
    out = [f"The {crossing.called} runs from {spot(gorge.ends[0])} to {spot(gorge.ends[1])}, from edge to edge" + (f", as {draft.wish.called[crossing.deep]}: this tileset has nothing closer to it" if crossing.other else "")]
    if crossing.broken:
        return [*out, f"The bridge over it is broken: what is left of it stands at {heads[0]} and at {heads[1]}, and nothing leads across. People come in on this side, with rooms {', '.join(lies[0])}. Beyond it lie {', '.join(lies[1])}, with a way in of their own. Nobody can walk there from this side"]
    return [*out, f"The bridge is the only way across. Its near end is at {heads[0]}, its far end at {heads[1]}, its middle at {spot([sum(v) / 2 for v in zip(*(([sum(w) / 4 for w in zip(*head)]) for head in gorge.heads))])}. "
                  f"People come in on this side, with rooms {', '.join(lies[0])}. Beyond it lie {', '.join(lies[1])}"]
