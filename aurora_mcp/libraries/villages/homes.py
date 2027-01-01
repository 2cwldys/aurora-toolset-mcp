"""Houses, roads and water in a wish, and whether an area outside has them: for demands.HEARS, demands.CHECKS and demands.MEANT. Which building "a cottage" is, hamlet.py knows. It reads the files of the
module or of a preview"""
import json
import math
import re

import creatures
import demands
import furniture
import hamlet
import onground
import plans
import terrain
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

TILE = 10
TOWN = r"villages?|towns?|cit(?:y|ies)|hamlets?|settlements?|ports?|harbou?rs?"
MORE = r"smith(?:y|ies)|warehouses?|shops?|stores?|bakery|lighthouses?|guild ?halls?|boat ?houses?|boats?|ships?|town ?halls?|libraries|library|school|towers?|gatehouses?"
FEW = r"fields?|gardens?|crops?|camps?|graves?|carts?|wagons?|caravans?|crypts?|tombs?|stalls?|wells?|fountains?|homes?|footbridges?|grottos?|bazaars?|encampments?|garrisons?"  # these can be things or rooms as well, and others hear them
OF_MARKET = r"halls?|squares?|gates?|tents?|cross(?:es)?|carts?|wagons?|streets?|roads?|days?|towers?"  # "two market halls" are two halls, and were "two market" as well
# "A hut stands beside the road" was the stand of a hut, and nobody built the hut
WHERE_IT_STANDS = r"(?:there|here|beside|by|near|next|in|on|at|behind|before|under|above|between|around|close|high|alone|all|empty|open|deep|outside|over|along|across|against|among|amid|opposite|right|left|half|somewhere|where|atop|upon)"
HOUSES = re.compile(rf"\b(?!(?:{FEW})\b)(?!(?:(?<=\bto )|(?<=\bcan )|(?<=\bmay )|(?<=\bcould ))store\b)(?!market\s+(?:{OF_MARKET})\b)(?:{'|'.join(same.pattern[5:-5].replace('|', 's?|') + 's?' for same in hamlet.SAME[:-1])}|{MORE})\b(?!['’]|\s+(?:interior|inside|door|gates?|yard|keeper|table|bell|stalls?|stands?(?!\s+{WHERE_IT_STANDS}\b)|(?<=\bmarket )stands?|booths?|{TOWN})\b)", re.I)
SIGNED = r"warehouse|shop|store|bakery|library|school"
AT_THE_SMITHY = "a forge next to Smithy, an anvil next to the forge, a trough next to the forge, a weapon rack next to the anvil"
ELSE_SIGNED = r"church|temple|chapel|inn|tavern"  # most tilesets have one, and in the others a house with a sign is it. It was an altar between the trees
OTHERS = re.compile(r"\b(?:wells?|fountains?|gardens?|fields?|graveyards?|camps?)\b(?!['’])", re.I)  # where nobody knows a thing of that name, it can still be a part of the ground
# words for the ground: what the terrains and the crossings of a tileset are called then
GROUND = {r"rivers?|streams?|brooks?|creeks?": "stream|river|water", r"lakes?|ponds?|seas?|oceans?|water|bays?|shores?|coast|beach": "water|sea|lake|sand|beach", r"quays?|piers?|docks?|jett(?:y|ies)|whar(?:f|ves)": "dock|pier|quay|wharf",
          r"roads?|streets?|paths?|lanes?|alleys?": "road|street|path|cobble|trail", r"(?:market |town |village )?squares?|plazas?": "cobble|road|plaza|square|floor", r"forests?|woods|trees|groves?": "tree|forest|wood",
          r"hills?|cliffs?|mountains?": "", r"(?:city |town |castle )walls?|palisades?": "wall|palisade|fence", r"(?:cart |railway |mine )?tracks?|(?:cart |railway |mine |iron )?rails": "track|rail", r"tunnels?|corridors?|passages?": "corridor|tunnel|passage|floor", r"bridges?": "bridge",
          r"gorges?|chasms?|ravines?|canyons?|abyss": "chasm|pit|gorge|canyon|ravine|abyss|water|lava"}
LAND = re.compile(rf"\b(?:{'|'.join(f'(?P<g{n}>{said})' for n, said in enumerate(GROUND))})\b(?!['’]|\s+of\s+(?!(?:the|an?|his|her|their|its)\b)(?-i:[a-z])|\s+as\s+(?:an?\s+|the\s+)?(?:scenery|backdrop|decoration))", re.I)  # "rivers of lava" and "a mountain of gold" are no land
DRAWN = re.compile(r"\b(?:painted|drawn|carved|embroidered)\s+$|\b(?:painting|picture|drawing|model|map)s?\s+of\s+(?:(?:the|an?)\s+)?(?:[\w-]+\s+)?$", re.I)  # "a painted forest as scenery" has no trees
ON_IT = re.compile(rf"\b(?:{onground.ACROSS})\s+(?:the|its)\s+$", re.I)  # where a thing stands or somebody lies, and no second place
TOWNS = re.compile(rf"\b(?:(?:harbou?r|fishing|mining|farming|mountain|market|trading|port|desert|forest)\s+)?(?:{TOWN})(?:\s+(?:streets?|alleys?|lanes?|roads?))?\b(?!['’]|\s+(?:gates?|walls?|squares?|guards?|masters?|hall|watch|folk|houses?|interior)\b)", re.I)
KNOWN = re.compile(r"\b(?:between|at|to|from|by|near|on|in|over|behind|before|beside|around|of|watch(?:es)?|guards?|into|through|along|beyond)\s+(?:the|his|her|their|its)\s+(?:[\w-]+\s+)?$", re.I)  # "walks to the inn" asks for a walk
NEW_THERE = re.compile(r"(?:^|[.;!?\n])\s*outside\s*,?\s+(?:in|on|at|along)\s+(?:the|its)\s+(?:[\w-]+\s+)?$", re.I)  # "Outside, in the market square": nobody spoke of one before
IN_THE_WILD = re.compile(rf"(?:^|[.;!?\n])\W*(?:an?|the|one)\s+(?:[\w'’-]+\s+){{0,3}}?(?:(?:camps?|encampments?)(?=.*(?:mountains|hills)$)|{TOWN}|farm)\s+(?:(?:high|deep|hidden|somewhere)\s+)?(?:up\s+)?in\s+the\s+"
                         r"(?:[\w-]+\s+)?(?:mountains|hills|woods|forest)$", re.I)  # "a village in the mountains": nobody spoke of them before, and yet they are wanted. A camp in the forest gets the tileset of it
IN_WATER = re.compile(r"\s+(?:(?:that|which)\s+)?(?:(?:lies?|floats?|swims?|drifts?|is|are)\s+)?(?:(?:in|on)\s+(?P<water>(?:the|an?)\s+(?:lake|pond|stream|river|brook|creek|sea|water))|(?:at|by)\s+(?P<pier>(?:the|an?)\s+(?:pier|jetty|dock|wharf|quay)))\b", re.I)
NO = re.compile(r"\b(?:no|without(?: any)?)\s+$", re.I)


def hears(wish, so_far=()):
    taken, out, known = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "mood", "doing", "talk")], [], set()

    def add(hit, kind, how, sided=False):
        one = furniture.one_of(hit[0].lower())
        start, end = demands.whole(wish, hit.start()), hit.end()
        if sided:  # "water along the south" was only "water", and lay anywhere
            end = side.end() if (side := AT_SIDE.match(wish, end)) else end
            start = side.start() if end == hit.end() and (side := SIDE_FIRST.search(wish[:start])) else start
        if demands.NAMES_A_THING.match(wish, hit.end()) or re.fullmatch(onground.ROADS, hit[0], re.I) and ON_IT.search(wish[:hit.start()]) or KNOWN.search(wish[:hit.start()]) and not (kind == "area" and (NEW_THERE.search(wish[:hit.start()]) or IN_THE_WILD.search(wish[:hit.end()]))) or one in known or any(start < b and a < end for a, b in taken):
            return
        known.add(one)
        broken = hamlet.BROKEN.search(wish[:hit.end()])  # new_area puts it over a gorge
        no = NO.search(wish[:start])
        start = no.start() if no else start
        taken.append((start, end))
        out.append(Demand(wish[start:end], kind, 0 if no else demands.number(wish[start:end], hit[0].lower()), start=start, how="" if no else 'make_thing(what="a broken bridge", area="AREA")' if broken else how(one)))

    for hit in TOWNS.finditer(wish):
        if not (hit[0][:1].isupper() and re.match(r"(?:\s+[A-Z][\w'’-]*){1,2}\s*,\s+an?\s", wish[hit.end():])):  # "Port Elm, a harbor village" is one place
            add(hit, "area", lambda one: "")
    for hit in HOUSES.finditer(wish):
        if re.search(r"\b(?:stalls?|stands?|booths?)$", hit[0], re.I):  # nobody lives in one, and make_thing builds it
            continue
        if re.match("mill", hit[0], re.I) and re.search(r"\b(?:pepper|coffee|salt|spice|hand|toy)\s+$", wish[:hit.start()], re.I):
            continue
        if re.match("gate", hit[0], re.I) and re.search(r"\b(?:temple|palace|fort|fortress|monastery|town|village|north|south|east|west|main)\s+$", wish[:hit.start()], re.I):  # that is a place, see insides.GATES
            continue
        if hamlet.GATE.search(hit[0]) and any(one.start < hit.start() and re.search(r"\b(?:palisade|stockade|fence|hedge)$", one.words, re.I) for one in so_far):  # it has its own gate
            continue
        if re.fullmatch("boats?", hit[0], re.I) and hamlet.OWN_BOAT.search(wish[:hit.start()]):
            place = IN_WATER.match(wish, hit.end())
            what = wish[demands.whole(wish, hit.start()):hit.end()]
            add(hit, "thing", lambda one: f'make_thing(what="{what[0].lower()}{what[1:]}{(f" in {place['water']}" if place["water"] else f" at {place['pier']}") if place else ""}", area="AREA")')
            continue
        many = min(demands.number(wish[demands.whole(wish, hit.start()):hit.end()], hit[0].lower()), hamlet.LARGEST)
        if re.match(r"(?:watch|look-?out|guard)[ -]?tower", hit[0], re.I) and re.search(r"\bcamps?\b", wish, re.I):  # no tileset with trees has one
            add(hit, "room", lambda one: f'make_thing(what="a {one} beside the campfire", area="AREA")')
            continue
        add(hit, "room", lambda one: f"place(area=\"AREA\", things={json.dumps([{'kind': 'building', 'what': one}] * many)})")
    things = [(one.start, one.end) for one in so_far if one.kind == "thing"]
    for hit in OTHERS.finditer(wish):
        if all(hit.end() <= a or hit.start() >= b for a, b in things):
            add(hit, "room", lambda one: 'furnish(area="AREA", what="a camp")' if one == "camp" else f'place(area="AREA", things=[{{"kind": "building", "what": "{one}"}}])')  # no camp is a building that needs a place of its own
    for hit in LAND.finditer(wish):
        said = wish[demands.whole(wish, hit.start()):hit.end()].lower()
        few = said.endswith(" trees") and not said.startswith("the ") and demands.NUMBER.match(said) and demands.number(said, "trees") <= FEW_TREES  # "three trees" are no wood
        if not few and not DRAWN.search(wish[:hit.start()]) and not FULL_OF.search(wish[:hit.start()]):
            add(hit, "area", lambda one: "", sided=True)
    return out


FULL_OF = re.compile(r"\b(?:buckets?|pails?|barrels?|kegs?|jugs?|jars?|pitchers?|cups?|mugs?|glass(?:es)?|goblets?|bottles?|flasks?|vials?|bowls?|basins?|tubs?|skins?|drops?)\s+(?:full\s+)?of\s+(?:[\w-]+\s+){0,2}$", re.I)  # "a bucket of water" is no lake
FEW_TREES = 12  # so many stand there one by one, and library things hears them. More are a wood
SIDE = r"(?:the\s+)?(?:far\s+|whole\s+)?(?:(?:north|south)[- ]?(?:east|west)?|east|west)(?:ern)?(?:\s+(?:side|edge|end|shore|border|half|part|corner)\b)?"
AT_SIDE = re.compile(rf"\s+(?:(?:lies?|runs?|flows?)\s+)?(?:along|in|to|on|at|from|across)\s+{SIDE}(?:\s+to\s+{SIDE})?(?![\w'’-])", re.I)
SIDE_FIRST = re.compile(rf"(?<![\w'’-])(?:along|in|to|on|at)\s+{SIDE}\s*,?\s+(?:(?:there\s+)?(?:is|are|lies?|runs?|flows?)\s+)?$", re.I)


def settles(wish, some):
    """demands.PLACED: "a warehouse" of a town for which no tileset has a building is one of its houses with a sign, and only then a yard with crates"""
    towns = {one.place for one in some if one.kind == "area" and one.many and TOWNS.search(one.words)}
    out = []
    for one in some:
        trade = furniture.one_of(one.words.lower().split()[-1]) if one.kind == "room" and one.many == 1 and one.words.split() else ""
        if trade and one.place in towns and re.fullmatch(SIGNED, trade) and "sign" not in one.how:
            one = one._replace(how=", then ".join([with_a_sign(trade), *([one.how] if one.how.startswith("furnish(") else [])]))
        elif trade == "smithy" and one.place in towns and one.how.startswith("furnish("):  # all over the green its racks stood 80 m from its forge
            one = one._replace(how=f'{with_a_sign(trade)}, then furnish(area="AREA", what="{AT_THE_SMITHY}")')
        elif trade and one.place in towns and one.how.startswith("furnish(") and trade != "cave" and HOUSES.fullmatch(trade) and not hamlet.NO_HOUSE.search(trade) and any(same.search(trade) for same in hamlet.SAME):  # in a village a barn is a building, and no yard with hay
            one = one._replace(how=place_one(trade) + f"\n{with_a_sign(trade) if re.fullmatch(ELSE_SIGNED, trade) else one.how}")
        out.append(one)
    return out


def with_a_sign(trade):
    return f'{place_one("house")}, then make_thing(what="a shop sign", name="{trade.title()}", area="AREA", next_to="house")'


def place_one(what):
    return f'place(area="AREA", things=[{{"kind": "building", "what": "{what}"}}])'


def signs(trade, files, areas):
    """How many signs outside say that this is a warehouse"""
    return sum(creatures.called(one).lower() == trade for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ())) if re.fullmatch(rf"smithy|{SIGNED}|{ELSE_SIGNED}", trade) else 0


def plan_of(files):
    return plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())


def meant_by(words, files, areas):
    """demands.MEANT: buildings, which are a part of the ground and no object: the middle of each as if it stood there"""
    noun, out, plan = re.sub(rf"^(?:(?:{demands.FIRST})\s+)+", "", words.lower().strip()), [], plan_of(files)
    for area in areas:
        if f"{area}.are" in files and not plan.tileset(area).interior:
            rows = [(one["name"], one["covers"]) for one in plan.standing(area)] + [("Bridge", tiles) for tiles in plan.bridges(area)]
            for name, covers in plan.called_so(area, furniture.one_of(noun), rows):
                x, y = ((sum(v) / len(covers) + 0.5) * TILE for v in zip(*covers))
                out.append((area, {"Tag": name, "X": x, "Y": y, "Z": 0.0, "Building": True, "Covers": covers}))
    return out


PAVED = re.compile(r"cobble|plaza|street|floor|building", re.I)


def is_quay(land):
    """Whether paving meets water somewhere: a city has no other word for its quay"""
    wet = terrain.wet(land.set)
    return any(any(name in wet for name, _ in corners) and any(PAVED.search(str(name)) for name, _ in corners) for corners in (land.corners_of(*tile) for tile in land.tiles()))


def checks(demand, files, areas):
    """Of a building "there" is said of one that stands outside. Whether there is a smithy inside, those who know rooms say"""
    if demand.kind not in ("area", "room"):
        return None
    plan, low = plan_of(files), demand.words.lower()
    if hamlet.BROKEN.search(low) and demand.many:  # what is left of it is a thing of ours, and a whole one is none
        some = sum("broken bridge" in creatures.called(one).lower() or "broken bridge" in str(one.get("Tag", "")).lower().replace("_", " ") for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ()))
        return (THERE, "") if some >= demand.many else (MISSING, "no broken one is there")
    outside = [area for area in areas if f"{area}.are" in files and not plan.tileset(area).interior]
    if demand.kind == "area" and TOWNS.search(low):
        if not outside:
            return MISSING, "there is no area outside yet"
        most = max(sum(one["name"].lower() not in ("well", "boat") for one in plan.standing(area)) for area in outside)
        return (THERE, "") if most > 2 or any(name == "building" for area in outside for name, _ in plan.land(area).corner.values()) else (WRONG, f"only {most} buildings stand there", True, 'place(area="AREA", things=[{"kind": "building", "what": "house"}])')
    if demand.kind == "area" and (hit := LAND.search(low)):
        every = [area for area in areas if f"{area}.are" in files]
        if not every:
            return MISSING, "there is no area yet"
        said = [*GROUND.values()][int(hit.lastgroup[1:])]
        lands = [plan.land(area) for area in every]
        if not said:
            good = any(high for land in lands for _, high in land.corner.values())
        else:
            good = any(re.search(said, str(name).lower()) for land in lands for name in (*("water" if corner in terrain.wet(land.set) else corner for corner, _ in land.corner.values()), *land.edge.values()))
        good = good or bool(demands.meant(hit[0], files, areas)) or bool(re.match("quay|dock|whar", hit[0])) and any(map(is_quay, lands))
        pier = bool(hamlet.PIERS.search(hit[0])) and any(hamlet.kin(plan.land(area), hit[0]) for area in outside)
        return ((WRONG, "it is still there") if good else (THERE, "")) if demand.many == 0 else (THERE, "") if good else (MISSING, "the ground has none", True, place_one("pier")) if pier else (MISSING, "the ground has none")
    if demand.kind == "room" and outside and (hit := HOUSES.search(low) or OTHERS.search(low) or re.search(r"\bcastles?$", low)):  # that is only heard where it stands on a hill
        have = sum(bool(one.get("Building")) or "tower" in hit[0].lower() and "Appearance" in one for _, one in demands.meant(hit[0], files, areas)) or signs(furniture.one_of(hit[0]), files, outside)
        if furniture.one_of(hit[0].lower()) == "camp":  # it is no building: a fire with something to sleep on or under beside it
            its = [(demands.spot(one)[:2], f"{creatures.called(one)} {one.get('TemplateResRef', '')} {furniture.ROLE_OF.get(str(one.get('TemplateResRef', '')).lower(), '')}".lower()) for area in outside for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ())]
            have = max(have, sum(any(re.search(r"tent|bed ?roll|log", other) and math.dist(at, there) < 12 for there, other in its) for at, name in its if re.search(r"camp ?fire|campfr|bonfire", name)))
        if furniture.one_of(hit[0].lower()) in ("shop", "store"):  # who sells at a market stall keeps a shop, and no building says so
            have = max(have, sum(len(demands.opened(files[f"{area}.git"]).get("StoreList", ())) for area in areas if f"{area}.git" in files))
        if furniture.one_of(hit[0].lower()) == "smithy":  # the smith works under the sky, at a forge
            have = max(have, sum(re.search(r"\bforge\b", f"{creatures.called(one)} {furniture.ROLE_OF.get(str(one.get('TemplateResRef', '')).lower(), '')}", re.I) is not None for area in outside for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ())))
        if demand.many == 0:
            return (WRONG, f"{have} still there") if have else (THERE, "")
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many} stand there")
    return None
