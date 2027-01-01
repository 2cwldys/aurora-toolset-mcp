"""Smoke over the roofs: "smoke rises from the chimneys" puts a plume of the game on top of each house. Few houses of the game have smoke of their own. Where a model has a chimney, that is an upright
piece of brick or stone above all around it. Else the smoke comes from the ridge"""
import functools
import math
import re

import demands
import onground
import tilesense
from demands import MISSING, THERE, Demand
from terrain import TILE

ROOFS = r"(?:chimneys?|chimney[- ]?(?:tops?|pots?|stacks?)|smoke ?stacks?|roof ?tops?|roofs?)"
ITS = r"(?:(?:the|its|their|all|every|each|a|of)\s+)*(?:[a-z-]+\s+)?"
SMOKES = re.compile(rf"(?:(?:some|thick|thin|black|white|gray|grey|blue)\s+)*smoke\s+(?:(?:that\s+)?(?:rises?|rising|comes?|coming|curls?|curling|drifts?|drifting|climbs?|climbing|billows?|billowing|pours?|puffs?|goes|hangs?|is|stands?)\s+)?(?:up\s+)?"
                    rf"(?:from|out of|over|above|on|at)\s+{ITS}{ROOFS}(?:\s+of\s+{ITS}(?:houses|cottages|huts|homes|cabins|village|town|hamlet))?|smok(?:ing|y)\s+{ROOFS}|{ITS}{ROOFS}\s+(?:that\s+)?smok(?:es?|ing)(?![\w'’-])", re.I)
PLUME = "tm_pl_smoke_plum"  # 0.8 m wide, it rises 3.5 m and fades
COLUMN = (-0.2, 0.3, 1.0, 1.9)  # meters above the chimney: one plume alone is so thin that nobody sees it from the street
MOST = 16  # chimneys: a whole town needs no more
MASONRY = re.compile(r"bri[ck]k?|st(?:o|)ne?|chim|rock|cobb|marb|wall", re.I)
NO_HEARTH = re.compile(r"\b(?:towers?|church|temple|cathedral|chapel|shrine|keep|castle|fort|walls?|gates?|gatehouse|barn|stables?|windmill|ruins?|ruined|destroyed|burnt|burned|statues?|monument|monolith|obelisk|gazebo|docks?|pier|stairs?|ramp|tent|tree|graves?|crypt|tombs?|mausoleum|arena|pit)\b", re.I)
HEARD = re.compile(rf"(?<![\w'’-]){SMOKES.pattern}(?![\w'’-])", re.I)
LOW = 3.0  # meters: below that it is a stove beside the house


def pieces(faces):
    """The faces that hang together by their corners, as lists of corners"""
    of, groups = {}, {}
    for n, corners in enumerate(faces):
        those = {of[spot] for spot in {tuple(round(v, 2) for v in spot) for spot in corners} if spot in of}
        mine = groups[n] = list(corners)
        for other in those:
            mine += groups.pop(other)
        of.update({tuple(round(v, 2) for v in spot): n for spot in mine})
    return list(groups.values())


@functools.lru_cache(maxsize=500)
@tilesense.while_same(of=tilesense.faces_of)
def tops_of(model, haks=()):
    """([(x, y, z)] in the tile, whether these are chimneys) where smoke leaves the house on this tile. Nothing if nothing stands there as high as a roof"""
    faces = [(picture, corners) for picture, corners in tilesense.faces_of(model, haks) if tilesense.kind_of(picture) not in ("leaves", "bark", "water")]
    found = []
    for spots in pieces([corners for picture, corners in faces if MASONRY.search(picture) and max(z for *_, z in corners) > LOW]):
        low, high = ([side(spot[i] for spot in spots) for i in range(3)] for side in (min, max))
        wide, deep, tall = (b - a for a, b in zip(low, high))
        x, y = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
        if 0.25 < wide < 2.2 and 0.25 < deep < 2.2 and tall > 0.7:
            near = max((z for _, corners in faces for a, b, z in corners if math.dist((a, b), (x, y)) < 1.6 and not (low[0] - 0.05 <= a <= high[0] + 0.05 and low[1] - 0.05 <= b <= high[1] + 0.05)), default=0)
            if high[2] > max(near, LOW):
                found.append((round(x, 2), round(y, 2), round(high[2], 2)))
    if found:
        return sorted(found, key=lambda spot: -spot[2])[:3], True
    top = max((z for _, corners in faces for *_, z in corners), default=0)
    if top < LOW:
        return [], False
    ridge = [spot for _, corners in faces for spot in corners if spot[2] > top - 0.15]
    return [(*(round((min(spot[i] for spot in ridge) + max(spot[i] for spot in ridge)) / 2, 2) for i in (0, 1)), round(top - 0.1, 2))], False


def spread(spots):
    """MOST of these, as far from each other as they can be: smoke over the whole town, and not over one street"""
    out = spots[:1]
    far = {spot: math.inf for spot in spots}
    while out and len(out) < min(MOST, len(spots)):
        far = {spot: min(near, math.dist(spot[1:3], out[-1][1:3])) for spot, near in far.items()}
        out.append(max(far, key=far.get))
    return out


def tops(plan, area):
    """[(name of the house, x, y, meters above 0, whether it is a chimney)] of the area: each chimney, and one spot on a house without any. The houses of a city are its ground, and have no names"""
    its, out = plan.tileset(area), []
    tiles = {(x, y): rest for x, y, *rest in tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], its)[0]}
    those = [one for one in plan.standing(area) if not onground.NO_HOUSE.search(one["name"])]
    those = [house for house in those if not NO_HEARTH.search(house["name"])] or those
    for one in those or [{"name": "a house", "covers": [at]} for at, (number, *_) in tiles.items() if tops_of(its.models.get(number, ""), its.haks)[1]]:
        found = []
        for col, row in one["covers"]:
            number, turn, up = tiles[col, row]
            spots, chimney = tops_of(its.models.get(number, ""), its.haks)
            for x, y, z in spots:
                for _ in range(turn):
                    x, y = -y, x
                found.append((chimney, round(up + z, 2), round((col + 0.5) * TILE + x, 2), round((row + 0.5) * TILE + y, 2)))
        out += [(one["name"], x, y, z, chimney) for chimney, z, x, y in [one for one in found if one[0]] or sorted(found)[-1:]]
    return spread(out)


def smoking(plan, area, words):
    """A plume over each house -> [what is told], or None if the words say nothing of it or no house stands there"""
    if not SMOKES.fullmatch(words.strip(" .,!")) or not (those := tops(plan, area)):
        return None
    there = [(float(one["X"]), float(one["Y"])) for one in plan.drv.check.fields(f"{area}.git", "Placeable List") if str(one["TemplateResRef"]).lower() == PLUME]
    new = [one for one in those if not any(math.dist(one[1:3], at) < 1 for at in there)]
    if new:
        plan.place(area, [{"kind": "placeable", "what": PLUME, "x": x, "y": y, "z": round(z + up - plan.on_ground(area, x, y), 2)} for _, x, y, z, _ in new for up in COLUMN])
    return [f"OK, saved: smoke rises from the roofs of {plan.shown(area)}: " + "; ".join(f"{name} at {x:g}, {y:g}, {z:g} m up" for name, x, y, z, _ in new) if new else f"Smoke rises from all houses of {plan.shown(area)} already"]


def hears(wish, so_far=()):
    """demands.WHOLE: the chimneys of "smoke rises from the chimneys" were fireplaces that stood in the snow"""
    return [Demand(hit[0].strip(), "thing", start=hit.start() + len(hit[0]) - len(hit[0].lstrip()), how='furnish(area="AREA", what="smoke from the chimneys")') for hit in HEARD.finditer(wish)]


def checks(demand, files, areas):
    """demands.CHECKS: a plume stands there"""
    if demand.kind != "thing" or not SMOKES.fullmatch(demand.words):
        return None
    plumes = [one for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if str(one.get("TemplateResRef", "")).lower() == PLUME]
    return (THERE, "") if plumes else (MISSING, "no smoke over the roofs")
