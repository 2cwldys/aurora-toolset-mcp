"""Tools and pieces of nature in a wish that no furniture word and no palette knows, such as picks, shovels and ore, and things that glow: for demands.HEARS and demands.CHECKS. The shapes of recipes.py
are the words. Furniture and all that the palette has, the library rooms hears"""
import re

import creatures
import demands
import recipes
import walk
from demands import MISSING, THERE, Demand
from shelf import bench

KNOWN = {name: shape for name, shape in recipes.SHAPES.items() if shape.group in ("tools", "nature")}  # words such as "ring", "market" or "steps" mean too much else
SAID = re.compile("|".join(shape.words.pattern for shape in KNOWN.values()), re.I)
GLOWING = re.compile(r"\b(?:glowing|luminous|shining|gleaming|phosphorescent)\b", re.I)
REFERS = re.compile(r"\b(?:before|behind|beside|near|next to|by|at|on|under|over|around|to|through|from)\s+(?:(?:the|an?|his|her|its|their|each|every)\s+)?(?:[\w-]+\s+)?$", re.I)


def hears(wish, so_far=()):
    taken, out = [(one.start, one.end) for one in so_far if one.kind and not (one.kind == "thing" and SAID.fullmatch(one.words.split()[-1]) or one.kind == "looks" and GLOWING.fullmatch(one.words))], []
    for hit in SAID.finditer(wish):
        start = demands.whole(wish, hit.start())
        if all(hit.end() <= a or start >= b for a, b in taken) and not REFERS.search(wish[:hit.start()]):
            words = wish[start:hit.end()]
            taken.append((start, hit.end()))
            if not any(one.start == start and one.kind == "thing" and one.words == words for one in so_far if "furnish" in one.how):  # that one was heard by somebody who can furnish with it
                out.append(Demand(words, "thing", 1 if hit[0].lower() in ("ore", "firewood", "lumber") else demands.number(words, hit[0].lower()), start=start, how=f'make_thing(what="{words}", area="AREA")'))
    for hit in GLOWING.finditer(wish):
        if one := next((one for one in (*so_far, *out) if one.kind == "thing" and one.many and not one.about and hit.start() < one.end and re.fullmatch(r"[\s\w-]*", wish[hit.end():max(hit.end(), one.start)]) and one.start - hit.end() < 12), None):
            out.append(Demand(hit[0], "looks", about=one.words, start=hit.start(), how=f'make_thing(what="glowing {re.sub(rf"^{demands.FIRST} ", "", one.words, flags=re.I)}", area="AREA")'))
    return out


def lit(entry, haks):
    """Whether something shines: by the table of the game or of a hak, or by its own name"""
    rows = walk.column("placeables", "LightColor", haks)
    row = int(entry.get("Appearance", -1))
    return 0 <= row < len(rows) and rows[row] not in (None, "", "****") or bool(GLOWING.search(creatures.called(entry)))


def checks(demand, files, areas):
    areas = [area for area in areas if f"{area}.git" in files]
    if demand.kind == "looks" and GLOWING.fullmatch(demand.words):
        those = [one for _, one in demands.meant(demand.about, files, areas)] + [one for shape in shapes_of(demand.about) for one in named(shape, files, areas)]
        haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
        return (MISSING, "nothing there is one") if not those else (THERE, "") if any(lit(one, haks) for one in those) else (demands.WRONG, "none of them gives light")
    if demand.kind != "thing" or demand.about or not demand.many or not (shapes := shapes_of(demand.words)):
        return None
    have = max(len(named(shape, files, areas)) for shape in shapes)
    return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")


def shapes_of(words):
    return [shape for shape in KNOWN.values() if (hit := [*shape.words.finditer(words.lower())]) and hit[-1].end() == len(words)]


def named(shape, files, areas):
    return [one for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if shape.words.search(creatures.called(one).lower())]
