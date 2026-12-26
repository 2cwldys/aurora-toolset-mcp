"""Buildings from everyday words: which one of a tileset "a cottage" or "House 3" is, and those that the words for a new area outside speak of"""
import json
import re

import furniture
import people
import shelf

# words for the same kind of building. The first tilesets that know none of them simply have none
SAME = [re.compile(rf"\b(?:{words})s?\b", re.I) for words in (
    "house|cottage|home|hut|cabin|hovel|dwelling|shack|lodge|farmhouse", "well", "inn|tavern|pub|alehouse", "temple|church|chapel|shrine", "barn|stable|granary", "watchtower|guard tower|tower", "windmill|mill",
    "farm|farmstead", "market|market stall|stall|bazaar", "field|crop", "garden", "grave|graveyard|cemetery", "barracks|garrison", "mausoleum|crypt|tomb", "camp|campsite|encampment", "ship|boat", "fountain", "wagon|cart|caravan",
    "bridge|footbridge")]
UNLIKE = re.compile(r"\b(?:burned|destroyed|ruined|ruin|evil|breach|door|gate|webbed|wizard|floating|exit)\b", re.I)  # only who says so means such a one
APART = re.compile(r"[,;.\n]|\b(?:and|with|around|beside|near|next to|behind|between|along|by|at|in|on|of)\b")
LARGEST = 8  # of one kind, from one word
# the place itself is one, and it doesn't only lie near one. How many buildings make it one
SETTLED = re.compile(r"\b(village|hamlet|settlement|town)s?(?: (?:square|green|market|center|centre|place))*$")
MANY = {"hamlet": 3, "village": 4, "settlement": 4, "town": 6}
NO_HOUSE = re.compile(r"\b(?:wells?|fountains?|fields?|crops?|gardens?|graves?|graveyards?|cemeter(?:y|ies)|camps?|campsites?|encampments?|ships?|boats?|wagons?|carts?|caravans?|(?:foot)?bridges?|markets?|(?:market )?stalls?|bazaars?)$")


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
        if "bridge" in hit[0] and (any("bridge" in str(what).lower() for what in land.edge.values()) or crossed(land)):  # the plan of the ground has led one over the water already
            continue
        clause = re.split(r"[,;.]|\b(?:and|with|around|beside|near|next to|behind|between)\b", after)[0]
        number = max((people.number_in(before[n.start():] + " x")[0] for n in re.finditer(r"\b\w+", before)), default=1)
        plural = hit[0].endswith("s") and number == 1 and hit[0] != "barracks"
        out.append((hit[0], min(3 if plural else number, LARGEST), bool(re.search(r"\b(?:middle|center|centre|heart)\b", clause))))
    return sorted([*{one[0]: one for one in reversed(out)}.values()][::-1], key=lambda one: -one[2])


def crossed(land):
    """Whether a road leads over a stream or over water: where a tileset has no bridges of its own, that is one"""
    said = lambda what: str(land.set.called.get(what, what)).lower()
    roads = {(x, y) for x, y in land.tiles() if any("road" in said(what) for what in land.edges_of(x, y))}
    return any(len({what for what in land.edges_of(*tile) if what}) > 1 or all(said(name) == "water" for name, _ in land.corners_of(*tile)) for tile in roads)


def homes_of(land, words, those):
    """How many houses a village needs of which nobody says a word, 0 if it is none, has some or shall have none. those: the buildings that the words name, see named"""
    low = " ".join(words.lower().split())
    parts = re.split(r"[,;.:]|\b(?:with|by|in|on|at|of|along|around|and)\b", re.sub(r"\b(?:near|beside|next to|behind|between|to|from|outside|before|above|below|past)\b[^,;.]*", " ", low))[:2]  # "Millbrook, a village"
    part, hit = next(((part, hit) for part in parts if (hit := SETTLED.search(part.strip()))), ("", None))
    if not hit or any(SAME[0].search(what) for what, *_ in those) or re.search(r"\b(?:no|without(?: any)?) (?:houses?|homes?|buildings?)\b", low) or not kin(land, "house") or any(name == "building" for name, _ in land.corner.values()):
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


def built(plan, area, words):
    """For jobs.MORE: puts them into the new area, each with its door: what is in the middle first, the others around it"""
    land = plan.land(area)
    if land.set.interior:
        return []
    those = named(land, words)
    if homes := homes_of(land, words, those):
        those.append(("houses", homes, False))
    if not those:
        return []
    start, near = len(plan.notes), next((what for what, _, middle in those if middle), "")
    before = plan.standing(area)  # the plan of the ground has put those there that are called exactly so
    there = [one["name"] for one in before]
    stand = {what: sum(name in {land.set.groups[one["group"]]["name"] for one in kin(land, what)} for name in there) for what, *_ in those}
    todo = [{"kind": "building", "what": what} | ({"next_to": near} if near and what != near else {}) for what, many, _ in those for _ in range(many - stand[what])]
    out = []
    for thing in todo:
        out += plan.place(area, [thing])[0]
    doors = plan.hang_doors(area, {tuple(tile): shelf.planner().door(one["name"], land.set) for one in plan.standing(area) if one not in before for tile in one["covers"]}) if out and not re.search(r"\b(?:no|without) doors\b", words.lower()) else []
    lost, plan.notes = plan.notes[start:], plan.notes[:start]
    return ([f"Buildings from the words: {'; '.join(out)}"] if out else []) + ([f'Nobody said how many houses, so there are {homes}. The same words with "six houses" or "without houses" change that'] if homes and out else []) + doors + [line for line in lost if "NOT POSSIBLE" in line]
