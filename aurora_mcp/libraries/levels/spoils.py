"""Traps, loot and levels in a wish, and whether an area has them: for demands.HEARS and demands.CHECKS. What grade does to an area is written in the variables of its things (AU_LEVEL, AU_LOOT). It reads the
.git files of the module or of a preview"""
import re

import creatures
import demands
import grading
import hoard
import snares
import stash
import wardrobe
import yardstick
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

TRAPS = re.compile(r"\b(?:(?!and\b|with\b)[\w-]+\s+)?traps?\b(?! ?doors?)", re.I)
LEVEL = re.compile(r"\b(?:for\s+)?(?:(?:an?|the)\s+)?(?:(?:party|group|team|heroes|players?|characters?|adventurers?)\s+(?:of|at|on)\s+)?(?:levels?|lvl)\s*(?P<low>\d+)(?:\s*(?:to|-|or|and)\s*(?P<high>\d+))?(?:\s+(?:party|group|team)(?:\s+of\s+(?:\d|two|three|four|five|six|seven|eight)\b)?)?", re.I)
BEST = re.compile(r"\bthe best(?:\s+(?:one|loot|chest|things?|treasures?|of (?:it|them|all)))?\b", re.I)
LOOT = re.compile(r"\b(?:loot|treasures?|riches)\b(?:\s+that\s+(?:fits|suits)(?:\s+(?:them|it|the level))?)?", re.I)
NOUN = r"(?:(?:war|great|battle|long|short|throwing |light )?(?:hammer|sword|axe|bow)|dagger|mace|spear|staff|flail|scimitar|rapier|crossbow|halberd|shield|helmet|helm|crown|ring|amulet|necklace|cloak|boots|gloves|gauntlets|belt|armou?r|robe|wand|rod|book|tome|scroll|potion|gem)"
ITEM = re.compile(rf"\b(?P<magic>(?:magic(?:al)?|enchanted|cursed|legendary)\s+)(?:(?!of\b)[\w-]+\s+)?(?P<noun>{NOUN})s?\b(?P<own>\s+of\s+(?:our|my|its|his|her|their)\s+own)?|\b(?P<noun2>{NOUN})\s+of\s+(?:our|my)\s+own\b", re.I)
MAKES = 'make_thing(what="{0}", name="its name") makes its shape; edit_blueprint("its code", kind="item", effects=[...]) gives it magic; edit_blueprint("who has it", kind="creature", wears=["its code"]) hands it to somebody'
NO = re.compile(r"\b(?:no|without(?: any)?)\s+$", re.I)
NEAR = 2  # levels: so close to what was said the fights of an area are right. Nobody can hit it exactly


def hears(wish, so_far=()):
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk")]
    hits = sorted((hit.start(), hit.end(), kind, hit) for kind, said in (("trap", TRAPS), ("level", LEVEL), ("best", BEST), ("loot", LOOT)) for hit in said.finditer(wish))
    kept, things = [], []
    for hit in ITEM.finditer(wish):  # a find that has to be made: "a magic hammer of our own"
        start = demands.whole(wish, hit.start())
        if all(hit.end() <= a or start >= b for a, b in taken):
            taken.append((start, hit.end()))
            things.append(Demand(wish[start:hit.end()], "loot", start=start, how=MAKES.format(re.sub(r"\b(?:magic(?:al)?|enchanted|cursed|legendary)\s+|\s+of\s+\w+\s+own$", "", wish[start:hit.end()], flags=re.I))))
    for start, end, kind, hit in hits:
        if kind == "trap":
            start = demands.whole(wish, end - len(hit[0].split()[-1]))
        if all(end <= a or start >= b for a, b in (*taken, *((one[0], one[1]) for one in kept))):
            no = NO.search(wish[:start]) or kind == "trap" and re.match(r"(?:no|without)\s", hit[0], re.I) and hit
            kept.append((no.start() if no else start, end, kind, hit, bool(no)))
    said = [part.strip() for part in re.split(r"(?<=[.;!?])\s+|\n", wish)]
    about = " ".join(part for part in said if any(wish[a:b] in part for a, b, *_ in kept)).replace('"', "'")  # one call for all of it: how deep, how hard and where not stand in the same sentences
    how = f'grade(area="AREA", what="{about}")'
    return [Demand(wish[a:b], "trap" if kind == "trap" else "loot", 0 if no else demands.number(wish[a:b], hit[0].split()[-1].lower()) if kind == "trap" else 1, start=a, how=how) for a, b, kind, hit, no in kept] + things


def items_of(entry):
    """The codes of all that somebody wears or carries and that lies in a chest"""
    return {str(one.get("EquippedRes") or one.get("InventoryRes") or one.get("TemplateResRef") or "").lower(): one for part in ("Equip_ItemList", "ItemList") for one in entry.get(part) or ()}


def item_checked(hit, files, roots):
    """Whether somebody has it or a chest holds it. "Of our own" is what stands in the module as a blueprint, and magic what has properties"""
    noun, why = (hit["noun"] or hit["noun2"]).lower(), "nobody has one, and no chest holds one"
    haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
    for root in roots:
        lying = {str(one.get("TemplateResRef", "")).lower(): one for one in root.get("List") or ()}
        for code, one in [*lying.items(), *(row for part in ("Creature List", "Placeable List") for who in root.get(part) or () for row in items_of(who).items())]:
            fields = one if "BaseItem" in one else None
            try:
                fields = fields or (demands.opened(files[f"{code}.uti"]) if f"{code}.uti" in files else wardrobe.blueprint(code, files, haks))
                label = str(wardrobe.base_items(haks).get(int(fields.get("BaseItem", -1)), {}).get("label") or "")
            except ValueError:  # its blueprint or the table of the game is gone
                label = ""
            if not fields or noun not in f"{creatures.called(fields)} {label}".lower():
                continue
            if hit["magic"] and not fields.get("PropertiesList"):
                why = f"{creatures.called(fields)} has no magic"
            elif (hit["own"] or hit["noun2"]) and f"{code}.uti" not in files:
                why = f"{creatures.called(fields)} is one of the game"
            else:
                return THERE, ""
    return MISSING, why


def who_fights(demand, files, roots, low, high):
    """What is wrong with those who fight there, for a wish that names a level, or "". Somebody who asks for no previews gets their monsters as the palette has them: nobody can tell then who is new, so the call has to name them"""
    try:
        yard = yardstick.Yard(tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
        party = grading.understood(said[1]).party if (said := re.search(r'what="(.*)"', demand.how, re.S)) else yardstick.PARTY
        for root in roots:
            its = yardstick.level_there(root, files, party, yard)
            if its and not low - NEAR <= its <= high + NEAR:
                goal = yard.fair(low if its < low else high, party)
                names = dict.fromkeys(name for one in yardstick.fights(root, files, yard) if not one.calls and abs(one.hard - goal) > NEAR for name, _ in one.foes)
                return f"its fights suit level {its}" + (f". To make them fit, too, say so in what: \"also {' and '.join(f'the {name}' for name in [*names][:4])}\". Leave out whoever is the user's own work" if names else "")
    except ValueError:  # a table of the game is gone, or no such level is there
        pass
    return ""


def checks(demand, files, areas):
    if demand.kind not in ("trap", "loot") or demand.kind == "trap" and not TRAPS.search(demand.words):
        return None  # how the traps lie, depths.py says
    if stash.whose(demand):  # it is not enough that some chest holds something
        return None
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
    if hit := ITEM.search(demand.words):
        return item_checked(hit, files, roots)
    chests = [one for one in of("Placeable List") if yardstick.opened(one)]
    if hit := LEVEL.fullmatch(demand.words):
        low, high = int(hit["low"]), int(hit["high"] or hit["low"])
        made = {int(hoard.variable(one, name)) for one in of("Placeable List", "TriggerList", "Door List", "Encounter List", "Creature List") for name in (yardstick.OURS, snares.MARK) if hoard.variable(one, name).isdigit()}
        off = "nothing there was made for a level" if not made else "" if all(low <= one <= high for one in made) else f"made for level {', '.join(map(str, sorted(made)))}"
        why = "; ".join(filter(None, (off, who_fights(demand, files, roots, low, high))))
        return MISSING if not made else WRONG if why else THERE, why
    if not chests:
        return MISSING, "there is nothing that a player can open"
    if BEST.fullmatch(demand.words):
        return (THERE, "") if any(hoard.variable(one, "AU_LOOT") == "best" for one in chests) else (MISSING, "no chest is the best one")
    empty = [one for one in chests if hoard.RICH.search(yardstick.name_of(one) or "") and not one.get("ItemList") and not hoard.variable(one, "AU_LOOT") and not any(yardstick.TREASURE.match(str(one.get(event, ""))) for event in hoard.EVENTS)]
    return (THERE, "") if not empty else (MISSING, f"{len(empty)} chests are empty")
