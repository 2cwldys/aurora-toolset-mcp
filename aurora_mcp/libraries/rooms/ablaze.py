"""What burns and what bubbles: "two wagons burn", "a burning house", "the village is in flames", "a cauldron bubbles". The thing itself is made or built as any other one, and then the flames, the smoke and the
bubbles of the game go onto it: on a house over its whole roof, on a thing as many as it is large"""
import math
import re

import chimneys
import demands
import furniture
import onground
import tilesense
import walk
from demands import MISSING, THERE, Demand
from scenes import adjusted
from terrain import TILE

LAND = r"(?:villages?|hamlets?|towns?|city|cities)"  # all of its houses
HOMES = r"(?:houses?|huts?|cottages?|homes?|cabins?|barns?|stables?|mills?|windmills?|inns?|taverns?|churches|church|temples?|chapels?|towers?|farms?|farmhouses?|smith(?:y|ies)|shops?|warehouses?|buildings?|roofs?|ruins?)"
THINGS = (r"(?:wagons?|carts?|carriages?|caravans?|ships?|boats?|wrecks?|shipwrecks?|tents?|trees?|bush(?:es)?|stumps?|logs?|crates?|barrels?|boxes|hay ?(?:stacks?|bales?|carts?)|hay|fences?|palisades?|barricades?|bridges?|scarecrows?|corn|"
          r"bookcases?|bookshel(?:f|ves)|books|tables?|chairs?|beds?|desks?|tapestr(?:y|ies)|curtains?|banners?|gallows|stakes?|pyres?|catapults?|siege towers?|ballistas?|market stalls?|stalls?|debris|rubble|furniture)")
A_FIRE = r"(?:burns?(?!\s+(?:down|out|with|in the (?:windows?|hearth|fireplace)|(?:in\s+)?(?:blue|green|violet|purple|red|white|black))\b)|burning|(?:is|are|stands?|lies?)\s+(?:burning|ablaze|aflame|on fire|in flames|alight)|ablaze|aflame|on fire|in flames|catch(?:es)? fire)"
POTS = r"(?:cauldrons?|kettles?|pots?|vats?)"
ITS = rf"(?:{demands.FIRST}|{demands.NUMBER.pattern})"
WORDS = r"(?:(?!(?:and|or|of|with|in|on|at|by|near|that|which|who)\b)[\w'’-]+\s+){0,3}?"
SAID = tuple((re.compile(rf"(?<![\w'’-]){words}(?![\w'’-])", re.I), call) for words, call in (
    (rf"(?P<many>{ITS})\s+{WORDS}(?P<noun>{HOMES}|{LAND}|{THINGS})\s+(?P<does>(?:(?:that|which)\s+)?{A_FIRE})", "fire on"), (rf"(?P<many>{ITS}\s+)?(?:[\w'’-]+\s+){{0,2}}?(?P<does>burning|blazing|flaming)\s+{WORDS}(?P<noun>{HOMES}|{LAND}|{THINGS})", "fire on"),
    (rf"(?P<many>{ITS})\s+{WORDS}(?P<noun>{POTS})\s+(?P<does>(?:(?:that|which)\s+)?(?:bubbles?|boils?|simmers?|steams?|bubbling|boiling|simmering)(?:\s+away)?(?:\s+(?P<over>over\s+(?:(?:an?|the|its)\s+)?(?:(?:small|open|low|hot|big|large)\s+)?(?:fire|flames|coals|campfire|hearth)))?)", "bubbles in"),
    (rf"(?P<many>{ITS}\s+)?(?:[\w'’-]+\s+){{0,2}}?(?P<does>bubbling|boiling|simmering)\s+{WORDS}(?P<noun>{POTS})", "bubbles in")))
CALL = re.compile(r"(?P<what>fire on|bubbles in) (?P<many>[\w-]+) (?P<noun>(?:(?!over\b)[\w-]+ ?)+?)(?P<over> over a fire)?(?=\W*$|\")", re.I)
FLAMES = {"plc_flamelarge": 2.2, "plc_flamemedium": 0.9, "plc_flamesmall": 0.0}  # for what is that long, in meters
BUBBLES = {"nw_plc_bubbleslg": 1.6, "nw_plc_bubblesmd": 0.7, "nw_plc_bubblessm": 0.0}
MOST = 10  # houses: each has its flames and its smoke, and a town of forty in flames would have hundreds of them
ON_A_ROOF = 12


def said_in(wish):
    """[(the hit, "fire on two houses")], each word once"""
    out = []
    for pattern, call in SAID:
        for hit in pattern.finditer(wish):
            if any(hit.start("does") < other.end("does") and other.start("does") < hit.end("does") for other, _ in out):
                continue
            noun, many = hit["noun"].lower(), (hit["many"] or "").strip().lower()
            if re.fullmatch(LAND, noun):
                noun, many = "houses", "all"
            alone = many in ("a", "an", "one") or not many and not noun.endswith("s")
            out.append((hit, f"{call} {'one' if alone else demands.number(f'{many} {noun}', noun) if many != 'the' and demands.NUMBER.fullmatch(many) else 'the'} {noun}{' over a fire' * bool(hit.groupdict().get('over'))}"))
    return sorted(out, key=lambda one: one[0].start("does"))


def hears(wish, so_far=()):
    """demands.WHOLE: only that it burns. What burns is heard as everything else that stands there"""
    return [Demand(hit["does"], "thing", start=hit.start("does"), how=f'furnish(area="AREA", what="{call}")') for hit, call in said_in(wish)]


def box_of(store, entry):
    """(middle x, middle y, along, across, height, the angle it is turned by) of something that stands there, in meters, or None"""
    if not (found := store.standing(entry)):
        return None
    piece, way = found[0], float(entry.get("Bearing", 0)) - math.radians(found[0].turn)
    x, y = (piece.box[0] + piece.box[3]) / 2, (piece.box[1] + piece.box[4]) / 2
    return float(entry["X"]) + x * math.cos(way) - y * math.sin(way), float(entry["Y"]) + x * math.sin(way) + y * math.cos(way), piece.wide, piece.deep, piece.box[5], way


def sized(kinds, long):
    return next(code for code, least in kinds.items() if long >= least)


def faces_of(entry, haks):
    """The faces of something that stands there, as large as it is, before it is turned"""
    scale = adjusted(entry).get("scale", (1,))[0]
    return [(picture, [tuple(v * scale for v in spot) for spot in corners]) for picture, corners in tilesense.faces_of(walk.model_of(entry, haks), haks)]


def burning_at(plan, entry, box):
    """[(x, y, meters above its foot, which)] in the area"""
    way = float(entry.get("Bearing", 0))
    turned = lambda a, b: (float(entry["X"]) + a * math.cos(way) - b * math.sin(way), float(entry["Y"]) + a * math.sin(way) + b * math.cos(way))
    return [(*turned(a, b), c, code) for a, b, c, code in on_thing(box, faces_of(entry, plan.haks()))]


def boiling_at(plan, entry, box, over=False):
    """[(x, y, meters above its foot, which)]: the bubbles on what is in the pot, and small flames all around under it"""
    x, y, wide, deep, high, _ = box
    within = [z for a, b, z in looking_up(faces_of(entry, plan.haks()), 0.15 * high, high) if math.hypot(a, b) < 0.3 * min(wide, deep)]
    under = [(x + 0.27 * wide * math.cos(n * math.tau / 5), y + 0.27 * deep * math.sin(n * math.tau / 5), 0.0, "plc_flamesmall") for n in range(5)] if over else []
    return [(x, y, min(within, default=0.8 * high) + 0.03, sized(BUBBLES, 0.5 * min(wide, deep))), *under]


def looking_up(faces, low, high=math.inf):
    """[(x, y, z)] all over what looks up at the sky between two heights: each face at its middle and halfway to its corners, for a whole side of a roof is one face"""
    out = []
    for picture, corners in faces:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = corners
        across = (by - ay) * (cz - az) - (bz - az) * (cy - ay), (bz - az) * (cx - ax) - (bx - ax) * (cz - az), (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if across[2] < 0.3 * math.hypot(*across) or across[2] < 0.01 or tilesense.kind_of(picture) in ("leaves", "bark", "water"):
            continue
        middle = tuple(sum(v) / 3 for v in zip(*corners))
        out += [spot for spot in (middle, *(tuple((m + v) / 2 for m, v in zip(middle, corner)) for corner in corners)) if low <= spot[2] <= high]
    return out


def apart(spots, many):
    """So many of these, as far from each other as they can be, and none at the very edge: a flame is a meter wide"""
    if not spots:
        return []
    (x1, x2), (y1, y2) = ((min(spot[i] for spot in spots), max(spot[i] for spot in spots)) for i in (0, 1))
    inner = [spot for spot in spots if x1 + 0.12 * (x2 - x1) <= spot[0] <= x2 - 0.12 * (x2 - x1) and y1 + 0.12 * (y2 - y1) <= spot[1] <= y2 - 0.12 * (y2 - y1)] or spots
    out = [max(inner, key=lambda spot: spot[2])]
    while len(out) < min(many, len(set(inner))):
        out.append(max(inner, key=lambda spot: min(math.dist(spot, other) for other in out)))
    return out


def on_thing(box, faces):
    """[(x, y, meters above its foot, which)] of the flames on a thing, and smoke over what is large. The shaft of a wagon is a part of it, and so low that nothing burns there"""
    x, y, wide, deep, high, way = box
    long = max(wide, deep)
    spots = apart(looking_up(faces, 0.3 * high), max(1, min(5, round(long)))) or [(0.0, 0.0, 0.5 * high)]
    code = sized(FLAMES, long)
    out = [(a, b, c, code) for a, b, c in spots]
    return out + ([(out[0][0], out[0][1], high + up, chimneys.PLUME) for up in (0.0, 0.7, 1.6)] if long > 1.5 else [])


def on_roof(plan, area, covers):
    """[(x, y, meters above 0, which)] on the roof of a house"""
    its = plan.tileset(area)
    tiles = {(x, y): rest for x, y, *rest in tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], its)[0]}
    spots = []
    for col, row in covers:
        number, turn, up = tiles[int(col), int(row)]
        faces = tilesense.faces_of(its.models.get(number, ""), its.haks)
        for x, y, z in looking_up(faces, chimneys.LOW) or looking_up(faces, 1.2):  # a house of turf is no higher than a man
            for _ in range(turn):
                x, y = -y, x
            spots.append((round((col + 0.5) * TILE + x, 2), round((row + 0.5) * TILE + y, 2), round(up + z, 2)))
    out = apart(spots, ON_A_ROOF)
    return [(x, y, z - 0.15, "plc_flamelarge") for x, y, z in out] + [(x, y, z + up, chimneys.PLUME) for n, (x, y, z) in enumerate(out[:3]) for up in (0.5, 1.5, 2.6)]


def houses(plan, area, many):
    """[its entry] of the houses, however each of them is called: in a village that burns the log house burns, too"""
    those = [one for one in plan.standing(area) if not onground.NO_HOUSE.search(one["name"])]
    middle = lambda covers, n: (sum(tile[n] for tile in covers) / len(covers) + 0.5) * TILE
    return [{"X": middle(one["covers"], 0), "Y": middle(one["covers"], 1), "Z": 0.0, "Building": True, "Covers": one["covers"]} for one in those][:many]


def those_of(noun, files, areas):
    """[(area, its entry)] of what is called so there. A wagon is found by the word for one of them"""
    noun = "house" if re.fullmatch(r"(?:roofs?|buildings?|homes?)", noun) else noun
    return demands.meant(noun, files, areas) or demands.meant(furniture.one_of(noun), files, areas)


def in_room(plan, area, those, where):
    """Those of them that stand in that room, or all if none does or there is no such room"""
    found = plan.room_meant(area)(str(where))
    every = plan.as_told(area) if found else {}
    tiles = {tile for n in found[0] for tile in every[n]} if found else ()
    return [one for one in those if tuple(int(v // TILE) for v in demands.spot(one)[:2]) in tiles] or those


def lit(plan, area, words, where=""):
    """Flames or bubbles on what stands there, or in one room of it -> [what is told], or None if the words say nothing of it"""
    if not (hit := CALL.fullmatch(words.strip(" .,!"))):
        return None
    fire, files = hit["what"].lower() == "fire on", plan.drv.check.files()
    those, store = [one for _, one in those_of(hit["noun"], files, [area])], furniture.Store(plan.haks(), plan.drv.check.kept)
    many = demands.number(f"{hit['many']} {hit['noun']}", hit["noun"]) if hit["many"].lower() not in ("the", "all") else MOST
    if re.fullmatch(r"(?:houses?|homes?|buildings?|roofs?)", hit["noun"]) and len(those) < many:
        those = houses(plan, area, many) or those
    those = in_room(plan, area, those, where) if where and those else those
    if not those:
        raise ValueError(f"No {hit['noun']} in {plan.shown(area)}, so nothing {'burns' if fire else 'bubbles'} there. Make it first, then say this again. Nothing was changed.")
    there, new, told = flames_in(files, area, FLAMES if fire else BUBBLES), [], []
    for one in those[:many]:
        x, y = demands.spot(one)[:2]
        if one.get("Building"):
            spots = on_roof(plan, area, one["Covers"]) if fire else []
        else:
            box = box_of(store, one)
            foot = float(one.get("Z", 0))
            spots = [] if not box else [(a, b, foot + c, code) for a, b, c, code in burning_at(plan, one, box)] if fire else [(a, b, foot + c, code) for a, b, c, code in boiling_at(plan, one, box, bool(hit["over"]))]
        if spots and not any(math.dist(spot[:2], at[:2]) < 0.5 for spot in spots for at in there):
            new += spots
            told.append(f"{x:g}, {y:g}")
    if new:
        plan.place(area, [{"kind": "placeable", "what": code, "x": round(x, 2), "y": round(y, 2), "z": round(z - plan.on_ground(area, x, y), 2)} for x, y, z, code in new])
    does = "burns" if fire else "bubbles"
    return [f"OK, saved: {hit['noun']} in {plan.shown(area)}: {len(told)} of {len(those)} {does[:-1] if len(told) > 1 else does} now, at {'; '.join(told)}" if told else f"{hit['noun'].capitalize()} in {plan.shown(area)}: it {does} already"]


def flames_in(files, area, kinds):
    return [demands.spot(one) for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if str(one.get("TemplateResRef", "")).lower() in kinds]


def checks(demand, files, areas):
    """demands.CHECKS: flames on the roof, or right on the thing"""
    if demand.kind != "thing" or not (hit := re.search(rf'what="{CALL.pattern}"', demand.how, re.I)):
        return None
    fire = hit["what"].lower() == "fire on"
    for area, one in those_of(hit["noun"], files, areas):
        x, y = demands.spot(one)[:2]
        for a, b, _ in flames_in(files, area, FLAMES if fire else BUBBLES):
            if (int(a // TILE), int(b // TILE)) in {(int(c), int(r)) for c, r in one["Covers"]} if one.get("Building") else math.dist((a, b), (x, y)) < (4 if fire else 1):
                return THERE, ""
    return MISSING, f"no {hit['noun']} there {'burns' if fire else 'bubbles'}"
