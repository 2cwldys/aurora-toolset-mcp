"""Buildings from everyday words: which one of a tileset "a cottage" or "House 3" is, and those that the words for a new area outside speak of"""
import collections
import heapq
import json
import math
import re

import demands
import furniture
import people
import shelf
import tilebook
import tilesense
from land import turned

# words for the same kind of building. The first tilesets that know none of them simply have none
# "churches" was no word for anything
SAME = [re.compile(rf"\b(?:{words})s?\b", re.I) for words in (
    "house|cottage|home|hut|cabin|hovel|dwelling|shack|lodge|farmhouse", "well", "inn|tavern|pub|alehouse", "temple|church(?:e(?=s))?|chapel|shrine", "barn|stable|granary", "watchtower|guard tower|lighthouse|light tower|tower", "windmill|mill",
    "farm|farmstead", "market|market stall|stall|bazaar", "field|crop", "garden", "grave|graveyard|cemetery", "barracks|garrison", "mausoleum|crypt|tomb", "camp|campsite|encampment", "ship|boat", "fountain", "wagon|cart|caravan",
    "bridge|footbridge", "sewer entrance|manhole|sewer grate|sewer hole", "cave|cavern|grotto", "city gate|castle gate|gate", "manor house|manor|mansion|villa", "castle(?! wall| crosser| gate)")]
PIERS = re.compile(r"\b(?:piers?|jett(?:y|ies)|docks?|whar(?:f|fs|ves)|quays?)\b", re.I)
A_PIER = re.compile(r"^(?!.*\b(?:door|ship|boat|crane)).*\b(?:pier|jetty|docks?|wharf|quay)\b|^ship docked 2\b", re.I)  # the second one lies at a pier of planks on posts, the first one has a gangway to the grass
AT_THE_PIER = re.compile(r"\b(?:boat|ship)s?$", re.I)
OWN_BOAT = re.compile(rf"\b(?:{demands.SHADES}|painted|rowing|row)\s+(?:(?:rowing|row|fishing|wooden|little|small)\s+)*$", re.I)  # before "boat": the ships of the game are brown and large, so make_thing builds this one
GRAND = SAME[-2]  # few tilesets have one by that name: it is the largest house then
SMALL = re.compile(r"\b(?:turf|slum|thatched|farm ?house|halfling|round ?house|boat ?house|gate ?house|light ?house|tower|two houses|near raised|hut|wall)\b", re.I)
ROAD = re.compile(r"\b(?:roads?|streets?|paths?|trails?|lanes?)\b(?! ?side)", re.I)
BRIDGE = re.compile(r"\b(?:foot)?bridges?$", re.I)
BROKEN = re.compile(r"\b(?:broken|collapsed|ruined|fallen|destroyed|burnt|burned|shattered|half)(?:[ -](?!(?:and|or|with|over)\b)[a-z]+){0,2} (?:foot)?bridges?$", re.I)  # no tileset has one, and a whole one stood there
FOOT = re.compile(r"\b(?:at|by|near) (?:the|its) (?:foot|bottom|base)\b|\bbelow (?:it|the hill)\b", re.I)
HILL = re.compile(r"\b(?:an?|the|one) (?:[a-z]+ ){0,2}hill\b", re.I)
GATE = re.compile(r"\bgates?$", re.I)
UNLIKE = re.compile(r"\b(?:burned|destroyed|ruined|ruin|evil|breach|door|gate|webbed|wizard|floating|exit)\b", re.I)  # only who says so means such a one
APART = re.compile(r"[,;.\n]|\b(?:and|with|around|beside|near|next to|behind|between|along|by|at|in|on|of)\b")
LARGEST = 8  # of one kind, from one word
# the place itself is one, and it doesn't only lie near one. How many buildings make it one
SETTLED = re.compile(r"\b(village|hamlet|settlement|town)s?(?: (?:square|green|market|center|centre|place))*$")
MANY = {"hamlet": 3, "village": 4, "settlement": 4, "town": 6}
NO_HOUSE = re.compile(r"\b(?:wells?|fountains?|fields?|crops?|gardens?|graves?|graveyards?|cemeter(?:y|ies)|camps?|campsites?|encampments?|ships?|boats?|wagons?|carts?|caravans?|(?:foot)?bridges?|markets?|(?:market )?stalls?|bazaars?)$")
FOLK = re.compile(r"\b(halfling|el(?=[fv])|dwar(?=[fv])|goblin|orc)")


def kin(land, what):
    """The buildings of a tileset that are of this kind, the smallest first"""
    said = re.sub(r"\d+|x\d+", " ", what.lower())
    kind = next((same for same in SAME if same.search(said)), None)
    if PIERS.search(said):
        return [one for one in land.set.entries if A_PIER.search(one["path"][-1])]
    size = lambda entry: (info := land.set.groups[entry["group"]])["columns"] * info["rows"]
    if kind is GRAND and not any(kind.search(one["path"][-1]) for one in land.set.entries):
        those = [one for one in kin(land, "house") if not SMALL.search(one["path"][-1])]
        return [one for one in those if size(one) == max(map(size, those))]
    those = [one for one in land.set.entries if kind and kind.search(one["path"][-1]) and all(word in said for word in UNLIKE.findall(one["path"][-1].lower()))]
    those = [one for one in those if FOLK.findall(one["path"][-1].lower()) == FOLK.findall(said)] or those  # a mound with a round door was the church of a village
    own = [one for one in those if furniture.one_of(said.split()[-1]) in one["path"][-1].lower()] if said.split() else []
    level = [one for one in own or those if not hasattr(land.set, "group_tiles") or "a slope" not in tilebook.needs(land.set, one["group"])]  # "a tower" of a city was one that only stands on a slope, and the city is level
    return sorted(level or own or those, key=lambda entry: (any(poor in entry["path"][-1].lower() and poor not in said for poor in ("slum", "shrine")), size(entry)))


def alike(land, what, standing=()):
    """For jobs.ALIKE: another building for a name that the tileset doesn't have, each time another one: "House 3" of a tileset with two becomes its turf house"""
    those = kin(land, what)
    many = [sum(land.set.groups[one["group"]]["name"] == other["name"] for other in standing) for one in those]
    return those[many.index(min(many))] if those else None


def named(land, words):
    """[(the building, how many, is it in the middle)] that these words speak of"""
    out, low = [], words.lower()
    for hit in re.finditer("|".join(same.pattern.removeprefix(r"\b") if n else same.pattern for n, same in enumerate(SAME)), low):
        before, after = APART.split(low[:hit.start()])[-1], low[hit.end():]
        if re.match(r"['’]|\s+(?:interior|inside|door|yard|square|keeper|green)\b", after) or re.search(r"\b(?:no|without)\b", low[:hit.start()][-20:]) or not kin(land, hit[0]):
            continue
        if "bridge" in hit[0] and (BROKEN.search(low[:hit.end()]) or any("bridge" in str(what).lower() for what in land.edge.values()) or land.crossings()):  # the plan of the ground has led one over the water already
            continue
        if re.fullmatch("boats?", hit[0]) and OWN_BOAT.search(before):
            continue
        clause = re.split(r"[,;.]|\b(?:and|with|around|beside|near|next to|behind|between)\b", after)[0]
        number = max((people.number_in(before[n.start():] + " x")[0] for n in re.finditer(r"\b\w+", before)), default=1)
        plural = hit[0].endswith("s") and number == 1 and hit[0] != "barracks"
        out.append((hit[0], min(3 if plural else number, LARGEST), bool(re.search(r"\b(?:middle|center|centre|heart)\b", clause))))
    if (hit := PIERS.search(low)) and not re.search(r"\b(?:no|without)\s+(?:an?\s+)?$", low[:hit.start()]) and (pier := kin(land, hit[0])):
        if AT_THE_PIER.search(re.sub(r"\W*\d+(?:x\d+)?|\W*docked", "", pier[0]["path"][-1].lower())):  # one of the boats lies at it already
            boat = next((one for one in reversed(out) if AT_THE_PIER.search(one[0])), None)
            out = [(what, many - (one is boat), middle) for one in out for what, many, middle in (one,) if one is not boat or many > 1]
        out.append((hit[0], 1, False))
    return sorted([*{one[0]: one for one in reversed(out)}.values()][::-1], key=lambda one: -one[2])


KEEP = re.compile(r"\bcastles?\b(?! (?:walls?|gates?|crosser))", re.I)


COUNTED = re.compile(r"\b(?:house|home|cottage)s?$")  # "a village with a house" has one. "A hut stands by the pond" is not all of the village


def homes_of(land, words, those):
    """How many houses a village needs of which nobody says a word, 0 if it is none, has some or shall have none. those: the buildings that the words name, see named"""
    low = re.sub(r"^(?:an? )?(?:[a-z]+ )?clearings?, ", "", " ".join(words.lower().split()))  # the plan of the ground puts that before the words of a small list
    parts = re.split(r"[,;.:]|\b(?:with|by|in|on|at|of|along|around|and)\b", re.sub(r"\b(?:near|beside|next to|behind|between|to|from|outside|before|above|below|past)\b[^,;.]*", " ", low))  # "Millbrook, a village"
    parts = parts[:3 if KEEP.search(parts[0]) and HILL.search(low) else 2]  # "a castle on a hill, a village": of the village nobody built a house
    part, hit = next(((part, hit) for part in parts if (hit := SETTLED.search(part.strip()))), ("", None))
    if not hit or any(many > 1 or COUNTED.search(what) for what, many, _ in those if SAME[0].search(what)) or re.search(r"\b(?:no|without(?: any)?) (?:houses?|homes?|buildings?)\b", low) or not kin(land, "house") or any(name == "building" for name, _ in land.corner.values()):
        return 0
    return max(2, (3 if re.search(r"\b(?:small|tiny|little)\b", part) else MANY[hit[1]]) - sum(many for what, many, _ in those if not NO_HOUSE.search(what)))


def lacking(wish, area, work):
    """For jobs.LACKS: buildings that a wish names and that aren't there"""
    land, there = work.land(area), [one["name"] for one in work.standing(area)]
    if land.set.interior or re.search(r"\b(?:remove|delete|inside|interior)\b", wish.lower()):
        return []
    lacks = [(what, many, have) for what, many, _ in named(land, wish) if (have := sum(name in {land.set.groups[one["group"]]["name"] for one in kin(land, what)} for name in there)) < many]
    todo = [{"kind": "building", "what": furniture.one_of(what)} for what, many, have in lacks for _ in range(many - have)]
    return [f"IMPORTANT: the wish names {', '.join(f'{what} ({have} of {many})' for what, many, have in lacks)}, and they aren't in {area}. place(area=\"{area}\", things={json.dumps(todo[:LARGEST])}), "
            "each finds its spot by itself"] if lacks else []


WOOD, SHUT = re.compile("tree|forest|wood", re.I), re.compile("water|building|cliff|chasm|pit|wall|castle|keep|sea", re.I)


def clear(land):
    """The tiles of open ground: no wood, no water, no wall"""
    wide, deep = land.size
    names = {spot: str(name) for spot, (name, _) in land.corner.items()}
    shut = SHUT if not any(not WOOD.search(name) and not SHUT.search(name) for name in names.values()) else re.compile(f"{WOOD.pattern}|{SHUT.pattern}", re.I)  # in a forest one walks on what is called so
    open_ = lambda x, y: not shut.search(names.get((x, y), "water"))
    return [(x, y) for x in range(wide) for y in range(deep) if all(open_(x + i, y + j) for i in (0, 1) for j in (0, 1))]


def over_bridges(plan, area):
    """{each tile of a bridge: what crosses its sides}. As long as that stays, people get over it"""
    land = plan.land(area)
    return {tuple(tile): tuple(land.edges_of(*tile)) for tiles in plan.bridges(area) for tile in tiles}


def on_roads(plan, area):
    """{each tile of a road: the sides that it crosses}"""
    land = plan.land(area)
    is_road = lambda what: bool(what) and bool(ROAD.search(str(land.set.called.get(what, what))) or ROAD.search(str(what)))
    return {tile: sides for tile in land.tiles() if (sides := {side for side, what in enumerate(land.edges_of(*tile)) if is_road(what)})}


def beside_bridges(plan, area, thing):
    """place() for one building, but never on a bridge or a road nor where these go on: there the ground suits many, and the bridge would be gone or the road cut in two. Then it stands as near to that spot as it can
    -> [what place() tells]"""
    before, roads, kept, noted = over_bridges(plan, area), on_roads(plan, area), dict(plan.drv.check.kept), [*plan.notes]

    def whole():
        now = on_roads(plan, area)
        return before.items() <= over_bridges(plan, area).items() and all(sides <= now.get(tile, set()) for tile, sides in roads.items())

    def back():
        plan.drv.check.kept.clear()
        plan.drv.check.kept.update(kept)
        plan.notes[:] = noted
    there = plan.standing(area)
    told = plan.place(area, [thing])[0]
    if not told or not before and not roads or whole():
        return told
    new = next((one for one in plan.standing(area) if one not in there), None)
    back()
    if new:
        land, (a, b) = plan.land(area), min(map(tuple, new["covers"]))
        entry = next(one for one in land.set.entries if land.set.groups[one["group"]]["name"] == new["name"] and len(land.covers(one["group"], a, b, 0)) == len(new["covers"]))
        near = lambda spot: min(math.dist(tile, (a, b)) for tile in land.covers(entry["group"], *spot))
        free = [spot for spot in land.spots_for(entry["group"]) if not (before.keys() | roads.keys()) & land.covers(entry["group"], *spot).keys()]
        for x, y, turns in sorted(free, key=lambda spot: (round(near(spot), 3), spot))[:24]:
            name = " > ".join(entry["path"]) + (f"#{entry['number']}" if entry["number"] else "")
            told = plan.place(area, [{one: what for one, what in thing.items() if one != "next_to"} | {"what": name, "x": x, "y": y, "turns": turns}])[0]
            if told and whole():
                return told
            back()
    plan.notes.append(f"NOT POSSIBLE, {thing['what']}: it would only fit where a {'bridge' if before else 'road'} is, and the {'bridge' if before else 'road'} stays")
    return []


def onto_a_stream(plan, area, thing):
    """A bridge goes over the stream that is there, and gets no pond of its own: onto a straight piece of it with open ground on both banks, as near to the middle of the area as it can -> [what place() tells]"""
    land = plan.land(area)
    wet = lambda edges: tuple("stream" in str(land.set.called.get(what, what)).lower() for what in edges)
    straight = {tile: way for tile in land.tiles() if tile not in land.fixed and (way := wet(land.edges_of(*tile))) in ((True, False) * 2, (False, True) * 2)}
    open_, middle = {*clear(land)}, ((land.size[0] - 1) / 2, (land.size[1] - 1) / 2)
    banks = lambda x, y: sum(tile in open_ and tile not in land.fixed for tile in (((x + 1, y), (x - 1, y)) if straight[x, y][0] else ((x, y + 1), (x, y - 1))))
    others = [tile for one in plan.standing(area) if BRIDGE.search(re.sub(r"[\s\d]+$", "", one["name"])) for tile in map(tuple, one["covers"])]
    beside = lambda tile: any(math.dist(tile, other) < 4 for other in others)  # a second one leads over elsewhere
    for x, y in sorted(straight, key=lambda tile: (-banks(*tile), beside(tile), math.dist(tile, middle), tile)):
        for entry in kin(land, "bridge"):
            for turns in range(4):
                there = land.covers(entry["group"], x, y, turns)
                if len(there) > 1 or wet(turned(land.set.edges[there[x, y]], turns)) != straight[x, y] or land.group_problem(entry["group"], x, y, turns):
                    continue
                name = " > ".join(entry["path"]) + (f"#{entry['number']}" if entry["number"] else "")
                kept, noted = dict(plan.drv.check.kept), [*plan.notes]
                if told := [line for line in plan.place(area, [thing | {"what": name, "x": x, "y": y, "turns": turns}])[0] if "NOT POSSIBLE" not in line]:
                    return told
                plan.drv.check.kept.clear()
                plan.drv.check.kept.update(kept)
                plan.notes[:] = noted
    return []


def hill(plan, area, what):
    """A building that needs a slope, such as the mouth of a cave: a piece of ground at the edge of the open land is raised for it, away from the way in -> [what place() tells]"""
    land, (_, x, y, *_) = plan.land(area), plan.entry(area)
    wide, deep = land.size
    names, kept = {spot: str(name) for spot, (name, _) in land.corner.items()}, dict(plan.drv.check.kept)
    ground = meadow(land)
    houses = {(a + i, b + j) for one in plan.standing(area) for a, b in one["covers"] for i in (0, 1) for j in (0, 1)}
    spots = []
    for a in range(0, wide - 4):
        for b in range(0, deep - 4):
            around = {(a + i, b + j) for i in range(5) for j in range(5)}
            opened = sum(names.get(one) == ground for one in around)
            if opened >= 3 and not around & houses and not any(SHUT.search(names.get(one, "water")) for one in around):
                spots.append((opened > 20, opened < 6, -min(math.dist((a * 10 + 20, b * 10 + 20), (x, y)), 90), a, b))
    for *_, a, b in sorted(spots)[:24:2]:
        try:
            plan.shape(area, [{"do": "paint", "what": ground, "box": [a, b, a + 4, b + 4]}, {"do": "raise", "box": [a + 1, b + 1, a + 3, b + 3]}])
            if done := [line for line in plan.place(area, [{"kind": "building", "what": what}])[0] if "NOT POSSIBLE" not in line]:
                return done
        except (ValueError, RuntimeError):
            pass
        plan.drv.check.kept.clear()
        plan.drv.check.kept.update(kept)
    return []


def heights(land):
    """The corners of the hills: those that lie higher than most of the ground"""
    usual = collections.Counter(high for _, high in land.corner.values()).most_common(1)[0][0]
    return {spot for spot, (_, high) in land.corner.items() if high > usual}


def not_on_the_hill(plan, area, thing):
    """beside_bridges(), but at the foot of the hill -> [what place() tells]"""
    there, kept, noted = plan.standing(area), dict(plan.drv.check.kept), [*plan.notes]
    told = beside_bridges(plan, area, thing)
    top = heights(plan.land(area))
    if not any((x + i, y + j) in top for one in plan.standing(area) if one not in there for x, y in one["covers"] for i in (0, 1) for j in (0, 1)):
        return told
    plan.drv.check.kept.clear()
    plan.drv.check.kept.update(kept)
    plan.notes[:] = noted
    return by_a_hill(plan, area, thing, False)


def by_a_hill(plan, area, thing, up=True):
    """Of "a tower on a hill" the tower stands up there, as near to the middle as it can, and people get to it. up=False: "a tower at the foot of a hill" stands beside it -> [what place() tells]"""
    land, (_, x, y, *_) = plan.land(area), plan.entry(area)
    if not (top := heights(land)):
        return []
    middle, kept, noted = [sum(v) / len(top) for v in zip(*top)], dict(plan.drv.check.kept), [*plan.notes]
    above = lambda tiles: all(((a + i, b + j) in top) is up for a, b in tiles for i in (0, 1) for j in (0, 1))
    bridges, roads = over_bridges(plan, area), on_roads(plan, area)
    for entry in kin(land, thing["what"]):
        spots = [spot for spot in land.room_for(entry["group"]) if above(its := land.covers(entry["group"], *spot)) and not its.keys() & roads.keys()]
        near = lambda spot: math.dist(middle, [sum(v) / len(v) + 0.5 for v in zip(*land.covers(entry["group"], *spot))])
        for a, b, turns in sorted(spots, key=lambda spot: (round(near(spot), 2), spot))[:12]:
            name = " > ".join(entry["path"]) + (f"#{entry['number']}" if entry["number"] else "")
            if told := [line for line in plan.place(area, [thing | {"what": name, "x": a, "y": b, "turns": turns}])[0] if "NOT POSSIBLE" not in line]:
                walk, its = plan.ground(area), land.covers(entry["group"], a, b, turns)
                beside = {(c + i, d + j) for c, d in its for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - its.keys()
                ground = tilesense.Ground([(n % walk.width, n // walk.width, *tile, high) for n, (tile, high) in enumerate(zip(walk.tiles, walk.levels))], walk.set, walk.width, walk.height)
                begin = ground.at(x, y)
                if bridges.items() <= over_bridges(plan, area).items() and any(above([tile]) and ground.at(tile[0] * 10 + 5, tile[1] * 10 + 5) == begin for tile in beside):
                    return told
            plan.drv.check.kept.clear()
            plan.drv.check.kept.update(kept)
            plan.notes[:] = noted
    return []


def meadow(land):
    """What the open ground of an area is called in its tileset"""
    return next((str(name) for name, _ in land.corner.values() if not WOOD.search(str(name)) and not SHUT.search(str(name))), "")


def road(plan, area):
    """A road, where the tileset has one and none is there yet: from the way in to each of the buildings, and a wood gives way to it. Without a way in it goes from end to end of the open ground -> [what is told]"""
    land, begin = plan.land(area), way_in(plan, area)
    kind = next((name for name in land.set.crossers if re.search("road|street|path|trail", name, re.I)), "")
    if not kind or sum(str(what).lower() == kind.lower() for what in land.edge.values()) > 4:  # a bridge has a piece of it
        return []
    if begin and (laid := to_the_houses(plan, area, kind, tuple(map(int, begin)))):
        return laid
    free = {*clear(land)} - {tile for one in plan.standing(area) for tile in one["covers"]}

    def steps(start):
        """The open tiles in the order in which one comes to them: a road keeps to those"""
        way, seen = [start], {start}
        for a, b in way:  # which grows on the way
            new = [one for one in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)) if one in free and one not in seen]
            seen |= {*new}
            way += new
        return way
    left, parts = {*free}, []
    while left:
        parts.append(steps(min(left)))
        left -= {*parts[-1]}
    ways = [[steps(part[-1])[-1 - n], part[-1]] for part in sorted(parts, key=len, reverse=True)[:3] if len(part) > 4 for n in range(0, min(12, len(part) - 2), 3)]
    for tiles in ways:
        try:
            plan.shape(area, [{"do": "path", "what": kind, "tiles": [list(one) for one in tiles]}])
        except (ValueError, RuntimeError):  # a wood, a hill or a house is in the way
            continue
        return [f"{kind} from tile {tiles[0]} to {tiles[1]}, for the words name a road"]
    return []


def one_road(plan, area):
    """The road over a bridge and the road of the village are one: from the end of the one a piece is laid to the other, on the bank where it is nearer -> [what is told]"""
    land = plan.land(area)
    sides, wide, deep = ((0, 1), (1, 0), (0, -1), (-1, 0)), *land.size
    is_road = lambda what: bool(what) and bool(ROAD.search(str(land.set.called.get(what, what))) or ROAD.search(str(what)))

    def parts():
        """[{tiles}] of the roads, each with all that hangs together"""
        left, out = {tile for tile in land.tiles() if any(map(is_road, land.edges_of(*tile)))}, []
        while left:
            way, more = {start := left.pop()}, [start]
            while more:
                x, y = more.pop()
                new = {(x + a, y + b) for what, (a, b) in zip(land.edges_of(x, y), sides) if is_road(what)} & left
                left -= new
                way |= new
                more += new
            out.append(way)
        return out
    over = {tuple(tile) for one in plan.standing(area) if BRIDGE.search(re.sub(r"[\s\d]+$", "", one["name"])) for tile in one["covers"]}
    told = []
    for _ in range(4):  # so many bridges at most
        those = parts()
        others = [part for part in those if not part & over]
        lone = next((part for part in those if part & over and not any(min(part) in one for one in told if isinstance(one, set))), None)
        if not lone or not others:
            break
        goal = set().union(*others)
        built_on = {tuple(tile) for one in plan.standing(area) for tile in one["covers"]}
        ground, shut, joined, tried = meadow(land), set(), False, False
        price = lambda x, y: None if (x, y) in shut or any(what and not is_road(what) for what in land.edges_of(x, y)) else cost_of(land, built_on, ground, x, y)
        for _ in range(6):
            queue, came = [(0, tile, None) for tile in sorted(lone - built_on)], {}
            heapq.heapify(queue)
            leg = []
            while queue and not leg:
                cost, tile, before = heapq.heappop(queue)
                if tile in came:
                    continue
                came[tile] = before
                if tile in goal:
                    leg = [tile]
                    while came[leg[-1]]:
                        leg.append(came[leg[-1]])
                    break
                for i, j in sides:
                    to = tile[0] + i, tile[1] + j
                    if 0 <= to[0] < wide and 0 <= to[1] < deep and to not in came and (more := price(*to)) is not None:
                        heapq.heappush(queue, (cost + more, to, tile))
            if not leg:
                break
            tried = True
            kept, noted, whole = dict(plan.drv.check.kept), [*plan.notes], over_bridges(plan, area)
            kind = next(what for tile in sorted(lone) for what in land.edges_of(*tile) if is_road(what))
            try:
                plan.shape(area, [{"do": "paint", "what": ground, "box": [x, y, x + 1, y + 1]} for x, y in leg if price(x, y) != 1] + [{"do": "path", "what": kind, "tiles": [list(tile) for tile in leg[::-1]]}])
                land = plan.land(area)
                joined = whole.items() <= over_bridges(plan, area).items() and any(leg[0] in part and leg[-1] in part for part in parts())
            except (ValueError, RuntimeError):
                pass
            if joined:
                told.append(f"{kind} from the bridge to the other road, from tile {leg[-1]} to {leg[0]}")
                break
            plan.drv.check.kept.clear()
            plan.drv.check.kept.update(kept)
            plan.notes[:] = noted
            land = plan.land(area)
            shut.add(leg[0])  # perhaps it can be met beside that tile
        if not joined:
            told += [lone, f"NOT POSSIBLE: the road over the bridge ends at {' and '.join(map(str, sorted(tile for tile in lone - over if sum(map(is_road, land.edges_of(*tile))) == 1)[:2])) or 'the bridge'} and does not meet the other road. "
                     + ("This tileset has no tile that joins them there" if tried else "Houses, slopes or a stream lie between, and no way leads around them")]
    return [line for line in told if isinstance(line, str)]


def cost_of(land, built_on, ground, x, y):
    """What a piece of road costs on this tile, None where none can be"""
    around = [land.corner[x + i, y + j] for i in (0, 1) for j in (0, 1)]
    if (x, y) in built_on or len({high for _, high in around}) > 1 or any(SHUT.search(str(name)) for name, _ in around):
        return None
    return 1 + sum(str(name) != ground for name, _ in around) if ground else 1  # in a forest one walks on what is called so, and there is no other ground to paint


def to_the_houses(plan, area, kind, begin):
    """A road that begins where people come in and has a branch to each building -> [what is told]"""
    land = plan.land(area)
    wide, deep = land.size
    houses = [(one["name"], {*map(tuple, one["covers"])}) for one in plan.standing(area)]
    built_on = set().union(*(covers for _, covers in houses))
    ground = meadow(land)
    price = lambda x, y: cost_of(land, built_on, ground, x, y)
    laid, reached, legs = [begin], [], []
    for name, covers in sorted(houses, key=lambda one: min(math.dist(tile, begin) for tile in one[1])):
        ends = {(x + i, y + j) for x, y in covers for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - built_on
        queue, came = [(0, tile, None) for tile in laid], {}
        heapq.heapify(queue)
        while queue:
            cost, tile, before = heapq.heappop(queue)
            if tile in came:
                continue
            came[tile] = before
            if tile in ends:
                leg = [tile]
                while came[leg[-1]]:
                    leg.append(came[leg[-1]])
                reached.append(name)
                if len(leg) > 1:
                    legs.append(leg[::-1])
                    laid += leg[:-1]
                break
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                to = tile[0] + i, tile[1] + j
                if 0 <= to[0] < wide and 0 <= to[1] < deep and to not in came and (more := price(*to)) is not None:
                    heapq.heappush(queue, (cost + more, to, tile))
    done = []
    for leg in legs:  # each by itself: where one can't be laid the others still are
        try:
            plan.shape(area, [{"do": "paint", "what": ground, "box": [x, y, x + 1, y + 1]} for x, y in leg if price(x, y) != 1] + [{"do": "path", "what": kind, "tiles": [list(tile) for tile in leg]}])
            done += leg
        except (ValueError, RuntimeError):
            pass
    return [f"{kind} from the way in at tile {begin} to {', '.join(dict.fromkeys(reached))}, {len({*done})} tiles, for the words name a road"] if done else []


def at_the_way_in(plan, area, thing, words, begin):
    """A gate stands where people come in, over the road if there is one, and nobody needs it in the middle of a meadow -> [what place() tells]"""
    land = plan.land(area)
    bridges = over_bridges(plan, area)
    on_road = {tile for tile in ((x, y) for x in range(land.size[0]) for y in range(land.size[1])) if [bool(ROAD.search(what)) for what in land.edges_of(*tile)] in ([True, False] * 2, [False, True] * 2)} - bridges.keys()
    entry = min(kin(land, thing["what"]), key=lambda entry: bool(ROAD.search(entry["path"][-1])) != bool(on_road))
    for x, y in sorted(on_road or clear(land), key=lambda one: math.dist(one, begin))[:6]:
        if math.dist((x, y), begin) < 1.5:  # players begin there and would stand in it
            continue
        across = land.edges_of(x, y)[0] != ""  # the road goes north there, so the ends of the wall are in the east and in the west
        kept, noted = dict(plan.drv.check.kept), [*plan.notes]
        try:  # they need open ground, too
            plan.shape(area, [{"do": "paint", "what": meadow(land), "box": [x - 1, y, x + 2, y + 1] if across else [x, y - 1, x + 1, y + 2]}])
        except (ValueError, RuntimeError):
            pass
        for turns in range(4):
            if told := [line for line in plan.place(area, [thing | {"what": " > ".join(entry["path"]), "x": x, "y": y, "turns": turns}])[0] if "NOT POSSIBLE" not in line]:
                if bridges.items() <= over_bridges(plan, area).items():
                    return told
                break  # the ends of its wall would lie on a bridge
        plan.drv.check.kept.clear()
        plan.drv.check.kept.update(kept)
        plan.notes[:] = noted
    return []


def way_in(plan, area):
    """The tile where people come into a new area outside, or None if its plan knows none"""
    goal = plan.shaped
    return tuple(sum(v) / len(goal.way_in) for v in zip(*goal.way_in)) if goal and goal.way_in and goal.size == plan.land(area).size else None


def built(plan, area, words):
    """For jobs.MORE: puts them into the new area, each with its door: what is in the middle first, the others around it"""
    land, goal = plan.land(area), plan.shaped
    if land.set.interior:
        return []
    begin = way_in(plan, area)
    those = named(land, words)
    if homes := homes_of(land, words, those):
        those.append(("houses", homes, False))
    start, near = len(plan.notes), next((what for what, _, middle in those if middle), "")
    before = plan.standing(area)  # the plan of the ground has put those there that are called exactly so
    there = [one["name"] for one in before]
    stand, left = {}, list(there)
    for what, many, _ in those:  # one house is not the house and the hut as well
        its = {land.set.groups[one["group"]]["name"] for one in kin(land, what)}
        stand[what] = len(found := [name for name in left if name in its][:many])
        for name in found:
            left.remove(name)
    todo = [{"kind": "building", "what": what} | ({"next_to": near} if near and what != near else {}) for what, many, _ in those for _ in range(many - stand[what])]
    out, way = [], None
    crown = next((thing for thing in todo if KEEP.search(thing["what"])), None) if HILL.search(words) else None  # the hill is the castle's, and the houses take what is left. They were first, and it fitted nowhere
    upon = crown if crown else None if homes or not todo else next((thing for thing in todo if not NO_HOUSE.search(thing["what"])), todo[0])  # of a church with a graveyard the church stands on the hill
    for thing in sorted(todo, key=lambda thing: (thing is not crown, bool(GATE.search(thing["what"])))):
        told = []
        if begin and GATE.search(thing["what"]):
            way = road(plan, area) if ROAD.search(words) and way is None else way
            told = at_the_way_in(plan, area, thing, words, begin)
        if BRIDGE.search(thing["what"]):
            told = onto_a_stream(plan, area, thing)
        if not told and HILL.search(words):
            told = not_on_the_hill(plan, area, thing) if FOOT.search(words) else by_a_hill(plan, area, thing) if thing is upon else told
        told = told or beside_bridges(plan, area, thing)
        if not told and re.search(r"cave|cavern|grotto", thing["what"]) and (told := hill(plan, area, thing["what"])):
            plan.notes[start:] = [line for line in plan.notes[start:] if not ("NOT POSSIBLE" in line and thing["what"] in line)]
        out += told
    doors = plan.hang_doors(area, {tuple(tile): shelf.planner().door(one["name"], land.set) for one in plan.standing(area) if one not in before for tile in one["covers"]}) if out and not re.search(r"\b(?:no|without) doors\b", words.lower()) else []
    way = road(plan, area) if ROAD.search(words) and way is None else way or []
    way = [*way, *one_road(plan, area)] if ROAD.search(words) else way
    plan.shaped = goal  # what was shaped since knows no way in, and players would begin in the middle
    lost, plan.notes = plan.notes[start:], plan.notes[:start]
    return way + ([f"Buildings from the words: {'; '.join(out)}"] if out else []) + ([f'Nobody said how many houses, so there are {homes}. The same words with "six houses" or "without houses" change that'] if homes and out else []) + doors + [line for line in lost if "NOT POSSIBLE" in line]
