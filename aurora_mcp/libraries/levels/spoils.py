"""Traps, loot and levels in a wish, and whether an area has them: for demands.HEARS and demands.CHECKS. What grade does to an area is written in the variables of its things (AU_LEVEL, AU_LOOT). It reads the
.git files of the module or of a preview"""
import re

import demands
import hoard
import snares
import yardstick
from demands import MISSING, THERE, WRONG, Demand

TRAPS = re.compile(r"\b(?:(?!and\b|with\b)[\w-]+\s+)?traps?\b(?! ?doors?)", re.I)
LEVEL = re.compile(r"\b(?:for\s+)?(?:(?:an?|the)\s+)?(?:(?:party|group|team|heroes|players?|characters?|adventurers?)\s+(?:of|at|on)\s+)?(?:levels?|lvl)\s*(?P<low>\d+)(?:\s*(?:to|-|or|and)\s*(?P<high>\d+))?", re.I)
BEST = re.compile(r"\bthe best(?:\s+(?:one|loot|chest|things?|treasures?|of (?:it|them|all)))?\b", re.I)
LOOT = re.compile(r"\b(?:loot|treasures?|riches)\b(?:\s+that\s+(?:fits|suits)(?:\s+(?:them|it|the level))?)?", re.I)
NO = re.compile(r"\b(?:no|without(?: any)?)\s+$", re.I)


def hears(wish, so_far=()):
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk")]
    hits = sorted((hit.start(), hit.end(), kind, hit) for kind, said in (("trap", TRAPS), ("level", LEVEL), ("best", BEST), ("loot", LOOT)) for hit in said.finditer(wish))
    kept = []
    for start, end, kind, hit in hits:
        if kind == "trap":
            start = demands.whole(wish, end - len(hit[0].split()[-1]))
        if all(end <= a or start >= b for a, b in (*taken, *((one[0], one[1]) for one in kept))):
            no = NO.search(wish[:start]) or kind == "trap" and re.match(r"(?:no|without)\s", hit[0], re.I) and hit
            kept.append((no.start() if no else start, end, kind, hit, bool(no)))
    said = [part.strip() for part in re.split(r"(?<=[.;!?])\s+|\n", wish)]
    about = " ".join(part for part in said if any(wish[a:b] in part for a, b, *_ in kept)).replace('"', "'")  # one call for all of it: how deep, how hard and where not stand in the same sentences
    how = f'grade(area="AREA", what="{about}")'
    return [Demand(wish[a:b], "trap" if kind == "trap" else "loot", 0 if no else demands.number(wish[a:b], hit[0].split()[-1].lower()) if kind == "trap" else 1, start=a, how=how) for a, b, kind, hit, no in kept]


def checks(demand, files, areas):
    if demand.kind not in ("trap", "loot") or demand.kind == "trap" and not TRAPS.search(demand.words):
        return None  # how the traps lie, depths.py says
    roots = [demands.opened(files[f"{area}.git"]) for area in areas if f"{area}.git" in files]
    if not roots:
        return MISSING, "there is no area yet"
    of = lambda *kinds: [one for root in roots for kind in kinds for one in root.get(kind, ())]
    if demand.kind == "trap":
        have = sum(map(snares.is_trap, of("TriggerList", "Placeable List", "Door List")))
        if demand.many == 0:
            return (WRONG, f"{have} still there") if have else (THERE, "")
        if have < demand.many:
            return MISSING, f"{have} of {demand.many}"
        return None if any(re.search(rf"\b(?:{said})\b", demand.words, re.I) for said in snares.KINDS.values()) else (THERE, "")  # which kind it is, only the tables of the game tell
    chests = [one for one in of("Placeable List") if yardstick.opened(one)]
    if hit := LEVEL.fullmatch(demand.words):
        low, high = int(hit["low"]), int(hit["high"] or hit["low"])
        made = {int(hoard.variable(one, name)) for one in of("Placeable List", "TriggerList", "Door List", "Encounter List") for name in (yardstick.OURS, snares.MARK) if hoard.variable(one, name).isdigit()}
        return (MISSING, "nothing there was made for a level") if not made else (THERE, "") if all(low <= one <= high for one in made) else (WRONG, f"made for level {', '.join(map(str, sorted(made)))}")
    if not chests:
        return MISSING, "there is nothing that a player can open"
    if BEST.fullmatch(demand.words):
        return (THERE, "") if any(hoard.variable(one, "AU_LOOT") == "best" for one in chests) else (MISSING, "no chest is the best one")
    empty = [one for one in chests if hoard.RICH.search(yardstick.name_of(one) or "") and not one.get("ItemList") and not hoard.variable(one, "AU_LOOT") and not any(yardstick.TREASURE.match(str(one.get(event, ""))) for event in hoard.EVENTS)]
    return (THERE, "") if not empty else (MISSING, f"{len(empty)} chests are empty")
