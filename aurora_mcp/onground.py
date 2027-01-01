"""Things that stand by a path, a stream or a lake, or in its water: "a signpost by the path", "a statue in the water". Paths and streams cross the edges of tiles and are no objects, so nothing could be put beside them.
One can wade through a stream. The lakes of the game are too deep to stand in: what shall be in one stands at its shore, and the answer says so"""
import contextlib
import math
import re

import enclosing
import terrain
import walk
from module_check import load_gff
from terrain import TILE

ROADS, STREAMS, LAKES = r"(?:foot ?)?paths?|roads?|roadside|wayside|streets?|lanes?|trails?", r"streams?|brooks?|creeks?|rivers?", r"water|waterside|lakes?|ponds?|pools?|sea|shores?|banks?"
VERB = r"\s*\b(?:(?:stands?|lies?|lie|hangs?|burns?|grows?|is|are)\s+)?"
ACROSS = r"(?:blocks?|bars|obstructs?|closes?|cuts?)(?: off)?|(?:right |lying |just )?(?:across|in the (?:middle|cent(?:er|re)) of|in the way on|on)"  # on the road itself, and not beside it
OF = r"(?:the|its)\s+(?:(?!(?:and|or|with|of)\b)[a-z-]+\s+)?"
BY = re.compile(rf"{VERB}(?P<how>(?:right |close |just )?(?:by|beside|next to|near|along|alongside|at (?:the (?:side|edge|bank|shore) of)?)\s*{OF}(?:(?P<road>{ROADS})|(?P<stream>{STREAMS})|(?P<lake>{LAKES})))\b(?!\s*['’]|\s+(?:house|bed|barrel|mill|wheel|gate|sign|lamp)s?\b)", re.I)
IN = re.compile(rf"{VERB}(?P<how>(?:half )?(?:in|into) (?:the (?:middle|cent(?:er|re)) of )?{OF}(?:(?P<stream>{STREAMS})|(?P<lake>{LAKES.replace('|shores?|banks?', '').replace('waterside|', '')}))|(?:{ACROSS})\s+{OF}(?P<road>{ROADS.replace('|roadside|wayside', '')}|way|pass|track))\b(?!\s*['’]|\s+(?:barrel|jug|bucket|trough|house)s?\b)", re.I)
A_ROAD = re.compile(rf"(?:(?:the|an?|its|old|muddy|dusty|narrow|main|village|forest)\s+)*(?:{ROADS})(?:['’]?s? (?:edge|side))?", re.I)
NAMES = {"road": r"road|street|path|trail|track", "stream": r"stream|river|brook"}
BESIDE, FAR = {"road": 3.4, "stream": 4.4}, 6.5  # meters from the middle of a road or a stream. So near to it the check still says that something stands by it
ALONG = re.compile(r"torch|lantern|lamp|light|\balong\b|\btrees?\b|\bbench|\bflags?\b|banner|statues|signposts|milestone|graves", re.I)
TURNS = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 45)]


def bare(pattern):
    """The same pattern as a part of a larger one: its groups have no names there"""
    return re.sub(r"\?P<\w+>", "?:", pattern.pattern)


def ways(land, kind):
    """{tile: the sides over which a road or a stream leaves it}"""
    like = lambda name: re.search(NAMES[kind], str(land.set.called.get(str(name), name)).lower() + f" {name}".lower())
    return {tile: those for tile in land.tiles() if (those := [side for side, name in enumerate(land.edges_of(*tile)) if name and like(name)])}


def blades(files, areas, haks=()):
    """How high the grass of these areas grows, in meters, or 0. The game draws it on the ground wherever something stands, so it comes up through what is lower"""
    out = [0.0]
    for data in (data for area in areas if (data := files.get(f"{str(area).lower()}.are"))):
        with contextlib.suppress(ValueError, KeyError):
            book = terrain.found_file(f"{terrain.load_gff(data)[0]['Tileset']}.set".lower(), tuple(haks))[0].decode("cp1252", "replace")
            grass = dict(re.findall(r"(?mi)^\s*(\w+)\s*=\s*([\d.]+)\s*$", re.split(r"(?m)^\s*\[", book.partition("[GRASS]")[2])[0]))
            out.append(float(grass.get("Height", 0)) if grass.get("Grass") == "1" else 0.0)
    return max(out)


def ground_of(plan, area):
    return walk.Walk(plan.drv.check.files()[f"{area}.are"], plan.tileset(area), plan.haks())


def rim(land, stands, here, there):
    """[(x, y)] on the ground of one kind, as near to that of another kind as somebody can stand: at the shore of a lake, or before the houses along a paved street"""
    out = []
    for (x, y), (name, _) in land.corner.items():
        for dx, dy in walk_sides() if here(name) else ():
            if (next_one := land.corner.get((x + dx, y + dy))) and there(next_one[0]):
                spots = [(x * TILE + dx * far, y * TILE + dy * far) for far in (7, 6, 5, 4, 3, 2, 1, 0)]
                out += [next(spot for spot in spots if stands(*spot))] if any(stands(*spot) for spot in spots) else []
    return out


def shore(land, stands):
    wet = terrain.wet(land.set)
    return rim(land, stands, lambda name: name not in wet, lambda name: name in wet)


def pavement(land, stands):
    paved = lambda name: bool(re.search("cobble|street|plaza", f"{land.set.called.get(name, '')} {name}".lower()))
    return rim(land, stands, paved, lambda name: not paved(name))


def together(spots):
    """The first of these spots, and around it more for what stands there with it"""
    return [(round(x + a * 1.6, 1), round(y + b * 1.6, 1)) for x, y in spots[:1] for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))] + spots[1:]


def walk_sides():
    return (0, 1), (1, 0), (0, -1), (-1, 0)


def middle_of(tile):
    return (tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE


def beside(plan, area, hit):
    """[(x, y)] by the ground that these words name, those nearest to the middle of the area first"""
    land, ground = plan.land(area), ground_of(plan, area)
    stands, out = (lambda x, y: bool(ground.stands(x, y)) and not ground.wet(x, y)), []
    kind = next(kind for kind in ("road", "stream", "lake") if hit.groupdict().get(kind))
    for kind in {"lake": ("lake", "stream"), "stream": ("stream", "lake")}.get(kind, (kind,)):  # a river may be a stream or as wide as a lake, and "the water" is either
        out += shore(land, stands) if kind == "lake" else []
        for tile, those in ways(land, kind).items() if kind != "lake" else ():
            (x, y), leads = middle_of(tile), [walk_sides()[side] for side in those]
            free = [(dx, dy) for dx, dy in TURNS if all(dx * a + dy * b < 0.1 for a, b in leads)] or [(dx, dy) for dx, dy in TURNS if all(dx * a + dy * b < 0.8 for a, b in leads)]
            out += [spot for dx, dy in free if stands(*(spot := (round(x + dx * BESIDE[kind], 1), round(y + dy * BESIDE[kind], 1))))][:2]
        if out:
            break
    out = out or (pavement(land, stands) if kind == "road" else [])
    return nearest(land, out)


def around_it(ground, middle, covers, small):
    """[(x, y)] around something that is a part of the ground, as near to its middle as somebody can stand. small: a well is the middle of its tile, and a house fills it"""
    half = TILE * min(len({x for x, _ in covers}), len({y for _, y in covers})) / 2
    far = [step / 5 for step in range(9 if small else int(half * 2.5), int(half * 5 + 25))]
    out = [(round(middle[0] + dx * r, 1), round(middle[1] + dy * r, 1), r) for dx, dy in TURNS if (r := next((r for r in far if ground.stands(middle[0] + dx * r, middle[1] + dy * r)), None))]
    near = min((r for *_, r in out), default=0)
    return [(x, y) for x, y, r in sorted(out, key=lambda one: one[2]) if r <= near + 2]


NO_HOUSE = re.compile(r"\b(?:wells?|fountain|bridge|boat|ship|cave|field|garden|graveyard|camp|wagon|cart|exit|road|stream|market|stall)\b", re.I)


def front_of(plan, area, covers):
    """The door of the building on these tiles, and the way in which one comes out: ((x, y), (1, 0)), or None if it has none"""
    doors = [(float(one["X"]), float(one["Y"])) for one in load_gff(plan.drv.check.files()[f"{area}.git"])[0].get("Door List") or ()]
    those = [(x, y) for x, y in doors if (int(x // TILE), int(y // TILE)) in {tuple(cell) for cell in covers}]
    if not those:
        return None
    x, y = those[0]
    at = (sum(x for x, _ in covers) / len(covers) + 0.5) * TILE, (sum(y for _, y in covers) / len(covers) + 0.5) * TILE
    return (x, y), ((math.copysign(1, x - at[0]), 0) if abs(x - at[0]) > abs(y - at[1]) else (0, math.copysign(1, y - at[1])))


def by_the_door(front, aside, far=1.6):
    """[(x, y)] on both sides of a door: so far aside of it, and so far before it"""
    (x, y), ahead = front
    return [(round(x + far * ahead[0] + side * aside * ahead[1], 1), round(y + far * ahead[1] + side * aside * ahead[0], 1)) for side in (-1, 1)]


A_HOUSE = r"(?:inns?|taverns?|houses?|cottages?|huts?|temples?|church(?:es)?|chapels?|cathedral|castle|keep|towers?|(?:wind|water)?mills?|smith(?:y|ies)|forges?|shops?|stores?|bakery|barns?|stables?|farm(?:house)?s?|manor|mansion|villa|palace|school|barracks|town hall|guild ?hall|monastery|abbey)"
AT_HOUSE = re.compile(rf"\s*\b(?:hangs?|stands?|burns?|lies?|lie|are|is)?\s*(?P<how>outside(?: of)?|at the doors? of|in the (?:(?!(?:middle|corner)\b)[a-z]+ )?(?:gardens?|(?:back|court)?yards?) (?:of|behind|beside))\s+(?P<who>(?:the|an?|his|her|its|their)\s+(?:[\w'’-]+\s+){{0,2}}?{A_HOUSE})(?![\w'’-])(?!\s*['’]|\s+(?:door|gate|wall|yard|garden)s?\b)", re.I)  # "barrels outside the inn"


BY_HOUSE = re.compile(rf"\s*\b(?:hangs?|stands?|burns?|lies?|lie|are|is)?\s*(?P<how>before|in front of|behind|beside|next to|near|by)\s+(?P<who>(?:the|an?|his|her|its|their)\s+(?:[\w'’-]+\s+){{0,2}}?{A_HOUSE})(?![\w'’-])(?!\s*['’]|\s+(?:door|gate|wall|yard|garden)s?\b)", re.I)


def spots_at(plan, area, one, how):
    """[(x, y)] for what shall be before a building, behind it or beside it. one: its entry, see homes.py"""
    around = around_it(ground_of(plan, area), (one["X"], one["Y"]), one["Covers"], bool(NO_HOUSE.search(one["Tag"])))
    if re.match(r"by|beside|next to|near|around", how, re.I) or not (front := front_of(plan, area, one["Covers"])):
        return around
    (x, y), (ahead, up) = front
    if re.match(r"in the|behind", how, re.I):  # a garden is behind the house, where nobody comes out
        return sorted(around, key=lambda spot: (spot[0] - x) * ahead + (spot[1] - y) * up)
    return [spot for far in (1.6, 2.9) for aside in (2.0, 3.2, 4.4) for spot in by_the_door(front, aside, far)]


def on_that_side(plan, area, one, how, at):
    """Whether a spot is on the side of a building that these words name: "before" is where its door is, and "behind" is not"""
    if not (front := front_of(plan, area, one["Covers"])):
        return True
    (x, y), (ahead, up) = front
    if re.match(r"before|in front|at the door", how, re.I):
        return (at[0] - x) * ahead + (at[1] - y) * up > -0.5
    return not re.match(r"behind|in the", how, re.I) or (at[0] - one["X"]) * ahead + (at[1] - one["Y"]) * up < 0


def gaps_of(pieces, haks=()):
    """Where one comes in through a hedge, a fence or a wall that goes around something, see enclosing.gaps_of. pieces: their entries in the file of an area"""
    wide = max((box[2] - box[0] for one in pieces if (box := walk.ground_of("placeable", one, haks))), default=3.0)
    return enclosing.gaps_of([(float(one["X"]), float(one["Y"])) for one in pieces], wide)


def from_building(entry, at):
    """How far a spot is from a building: from the middle of a well, and from the ground that a house covers"""
    x, y = entry["X"], entry["Y"]
    if re.search(r"\b(?:well|fountain)\b", str(entry.get("Tag", "")), re.I):
        return math.dist(at, (x, y))
    return min(math.dist(at, (min(max(at[0], a * TILE), (a + 1) * TILE), min(max(at[1], b * TILE), (b + 1) * TILE))) for a, b in entry["Covers"])


def on_the_road(plan, area):
    """{(x, y): in which direction something looks that lies across} in the middle of the road, and where it goes straight on if it does anywhere. What blocks it is met by whoever comes along"""
    land, ground = plan.land(area), ground_of(plan, area)
    tiles = {tile: those for tile, those in ways(land, "road").items() if ground.stands(*middle_of(tile)) and not ground.wet(*middle_of(tile))}
    straight = {tile: those for tile, those in tiles.items() if sorted(those) in ([0, 2], [1, 3])} or tiles
    return {middle_of(tile): 90 if 0 in those or 2 in those else 0 for tile, those in straight.items()}


def within(plan, area, hit=None):
    """[(x, y)] in water through which one can wade, or on the road if the words name that"""
    land, ground = plan.land(area), ground_of(plan, area)
    if hit and hit.groupdict().get("road"):
        return nearest(land, [*on_the_road(plan, area)])
    return nearest(land, [spot for tile in land.tiles() for dx, dy in ((0, 0), (2.5, 0), (-2.5, 0), (0, 2.5), (0, -2.5)) if ground.wet(*(spot := (middle_of(tile)[0] + dx, middle_of(tile)[1] + dy))) and ground.stands(*spot)])


def down_the_road(land):
    """[(x, y)] along the middle of the road, from one of its ends to the other: the longest way there is, for who walks along it"""
    tiles = ways(land, "road")
    beyond = lambda tile: [other for side in tiles[tile] if (other := (tile[0] + walk_sides()[side][0], tile[1] + walk_sides()[side][1])) in tiles]
    def farthest(first):
        came, line = {first: None}, [first]
        for tile in line:
            for other in beyond(tile):
                if other not in came:
                    came[other] = tile
                    line.append(other)
        out = [line[-1]]
        while came[out[-1]] is not None:
            out.append(came[out[-1]])
        return out
    return [middle_of(tile) for tile in max((farthest(farthest(tile)[0]) for tile in tiles), key=len, default=[])]


def nearest(land, spots):
    at = land.size[0] * TILE / 2, land.size[1] * TILE / 2
    return sorted(dict.fromkeys(spots), key=lambda spot: math.dist(spot, at))


def lies_by(plan, area, words, x, y):
    """Whether this spot is by, or in, the ground of these words. None if the area has none"""
    inner = IN.fullmatch(words)
    hit = inner or BY.fullmatch(words)
    if not hit:
        return None
    land, ground = plan.land(area), ground_of(plan, area)
    if inner and inner["road"] and not ways(land, "road") and "street" in words.lower() and re.search(r"city", str(land.set.title), re.I):  # there all is street that is no house
        return bool(ground.stands(x, y)) and not ground.wet(x, y)
    if inner and inner["road"]:
        return min(math.dist((x, y), spot) for spot in spots) <= 3 if (spots := [middle_of(tile) for tile in ways(land, "road")]) else None
    if inner:
        return bool(ground.wet(x, y)) if within(plan, area) or terrain.wet(land.set) & {name for name, _ in land.corner.values()} else None
    spots = beside(plan, area, hit)
    return min(math.dist((x, y), spot) for spot in spots) <= FAR if spots else None
