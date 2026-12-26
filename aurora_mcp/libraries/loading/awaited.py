"""Loading screens in a wish, and whether an area has one: for demands.HEARS and demands.CHECKS"""
import re

import demands
import strips
import waiting
from demands import MISSING, THERE, Demand

LIGHT = re.compile(rf"\s*,?\s*(?:{'|'.join(strips.SAID['light'].values())})", re.I)


def hears(wish, so_far=()):
    out, taken = [], [(one.start, one.end) for one in so_far if one.kind == "talk"]
    for hit in strips.WISH.finditer(wish):
        end = more.end() if (more := LIGHT.match(wish, hit.end())) else hit.end()
        start = hit.start() + len(re.match(r"(?:(?:with|has|have|having|gets?|and|give it|paint(?: me)?|make)\s+)*", hit[0], re.I)[0])
        if all(end <= a or start >= b for a, b in taken):
            how = " ".join(wish[hit.end():end].split()).strip(" ,")
            out.append(Demand(wish[start:end], "mood", start=start, how='loading_screen(area="AREA"' + (f', how="{how}"' if how else "") + ")"))
    return out


def checks(demand, files, areas):
    if demand.kind != "mood" or not re.search(rf"\b{strips.SCREEN}\b", demand.words, re.I):
        return None
    ares = [demands.opened(files[f"{area}.are"]) for area in areas if files.get(f"{area}.are")]
    return (THERE, "") if any(int(are.get("LoadScreenID", 0)) and waiting.noted(are) for are in ares) else (MISSING, "players see any picture of the game's while it loads")
