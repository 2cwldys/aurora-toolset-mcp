"""Buildings from everyday words: which one of a tileset "a cottage" or "House 3" is, and those that the words for a new area outside speak of"""
import json
import math
import re

import furniture
import people
import shelf

# words for the same kind of building. The first tilesets that know none of them simply have none
SAME = [re.compile(rf"\b(?:{words})s?\b", re.I) for words in (
    "house|cottage|home|hut|cabin|hovel|dwelling|shack|lodge|farmhouse", "well", "inn|tavern|pub|alehouse", "temple|church|chapel|shrine", "barn|stable|granary", "watchtower|guard tower|tower", "windmill|mill",
    "farm|farmstead", "market|market stall|stall|bazaar", "field|crop", "garden", "grave|graveyard|cemetery", "barracks|garrison", "mausoleum|crypt|tomb", "camp|campsite|encampment", "ship|boat", "fountain", "wagon|cart|caravan",
    "bridge|footbridge", "cave|cavern|grotto", "city gate|castle gate|gate")]
ROAD = re.compile(r"\b(?:roads?|streets?|paths?|trails?|lanes?)\b(?! ?side)", re.I)
UNLIKE = re.compile(r"\b(?:burned|destroyed|ruined|ruin|evil|breach|door|gate|webbed|wizard|floating|exit)\b", re.I)  # only who says so means such a one
APART = re.compile(r"[,;.\n]|\b(?:and|with|around|beside|near|next to|behind|between|along|by|at|in|on|of)\b")
LARGEST = 8  # of one kind, from one word


def kin(land, what):
    """The buildings of a tileset that are of this kind, the smallest first"""
    said = re.sub(r"\d+|x\d+", " ", what.lower())
    kind = next((same for same in SAME if same.search(said)), None)
    size = lambda entry: (info := land.set.groups[entry["group"]])["columns"] * info["rows"]
    those = [one for one in land.set.entries if kind and kind.search(one["path"][-1]) and all(word in said for word in UNLIKE.findall(one["path"][-1].lower()))]
    own = [one for one in those if furniture.one_of(said.split()[-1]) in one["path"][-1].lower()] if said.split() else []
    return sorted(own or those, key=lambda entry: ("slum" in entry["path"][-1].lower() and "slum" not in said, size(entry)))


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
        if "bridge" in hit[0] and any("bridge" in str(what).lower() for what in land.edge.values()):  # the plan of the ground has led one over the water already
            continue
        clause = re.split(r"[,;.]|\b(?:and|with|around|beside|near|next to|behind|between)\b", after)[0]
        number = max((people.number_in(before[n.start():] + " x")[0] for n in re.finditer(r"\b\w+", before)), default=1)
        plural = hit[0].endswith("s") and number == 1 and hit[0] != "barracks"
        out.append((hit[0], min(3 if plural else number, LARGEST), bool(re.search(r"\b(?:middle|center|centre|heart)\b", clause))))
    return sorted([*{one[0]: one for one in reversed(out)}.values()][::-1], key=lambda one: -one[2])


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


def hill(plan, area, what):
    """A building that needs a slope, such as the mouth of a cave: a piece of ground at the edge of the open land is raised for it, away from the way in -> [what place() tells]"""
    land, (_, x, y, *_) = plan.land(area), plan.entry(area)
    wide, deep = land.size
    names, kept = {spot: str(name) for spot, (name, _) in land.corner.items()}, dict(plan.drv.check.kept)
    ground = next((name for name in names.values() if not WOOD.search(name) and not SHUT.search(name)), "")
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


def road(plan, area):
    """A road from the way in past the buildings and on to another end of the area, where the tileset has one and none is there yet -> [what is told]"""
    land = plan.land(area)
    kind = next((name for name in land.set.crossers if re.search("road|street|path|trail", name, re.I)), "")
    if not kind or sum(str(what).lower() == kind.lower() for what in land.edge.values()) > 4:  # a bridge has a piece of it
        return []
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


def built(plan, area, words):
    """For jobs.MORE: puts them into the new area, each with its door: what is in the middle first, the others around it"""
    land = plan.land(area)
    if land.set.interior:
        return []
    those = named(land, words)
    start, near = len(plan.notes), next((what for what, _, middle in those if middle), "")
    before = plan.standing(area)  # the plan of the ground has put those there that are called exactly so
    there = [one["name"] for one in before]
    stand = {what: sum(name in {land.set.groups[one["group"]]["name"] for one in kin(land, what)} for name in there) for what, *_ in those}
    todo = [{"kind": "building", "what": what} | ({"next_to": near} if near and what != near else {}) for what, many, _ in those for _ in range(many - stand[what])]
    out = []
    for thing in todo:
        told = plan.place(area, [thing])[0]
        if not told and re.search(r"cave|cavern|grotto", thing["what"]) and (told := hill(plan, area, thing["what"])):
            plan.notes[start:] = [line for line in plan.notes[start:] if not ("NOT POSSIBLE" in line and thing["what"] in line)]
        out += told
    doors = plan.hang_doors(area, {tuple(tile): shelf.planner().door(one["name"], land.set) for one in plan.standing(area) if one not in before for tile in one["covers"]}) if out and not re.search(r"\b(?:no|without) doors\b", words.lower()) else []
    way = road(plan, area) if ROAD.search(words) else []
    lost, plan.notes = plan.notes[start:], plan.notes[:start]
    return way + ([f"Buildings from the words: {'; '.join(out)}"] if out else []) + doors + [line for line in lost if "NOT POSSIBLE" in line]
