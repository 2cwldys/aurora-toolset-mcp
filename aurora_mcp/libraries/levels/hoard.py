"""What lies in the containers of an area: three lists of the game's own things, by their price, and which container draws from which. The script au_loot draws. Library "levels"."""
import collections
import functools
import random
import re
from pathlib import Path

from nwn import gff

import palette
import roomsense
import yardstick
from module_check import keeps_in, load_gff, scripts_of, set_script, with_variables

SCRIPT = "au_loot"
CODE = Path(__file__).with_name("au_loot.nss")
LISTS = {"common": 16, "good": 12, "best": 8}  # how many things each holds
APART = re.compile(r"creature item|plot|tutorial|npc|tradeskill|crafting|custom", re.I)  # folders of the palette with things that no chest should hold
SMALL = re.compile(r"potion|scroll|gem|ammunition|kit|throwing|other", re.I)
RICH = re.compile(r"\b(?:chests?|coffers?|strongbox|treasure|safe|sarcophag\w*|tomb|hoard|lockbox)\b", re.I)
POOR = re.compile(r"\b(?:barrels?|crates?|box(?:es)?|baskets?|sacks?|bags?|urns?|pots?|corpse|garbage|remains)\b", re.I)
EVENTS = ("OnOpen", "OnDeath", "OnUsed", "OnInvDisturbed", "OnClosed", "OnDamaged")
# "the chest at the back is the best one", "room 5 has the best loot", "put the best loot into room 5"
BEST = re.compile(r"\b(?:(?:the|one|a) |(?=(?:room|chamber|cave|cavern|cell|hall) \d))(?P<who>(?:(?!\b(?:and|but)\b)[\w'&+ ])+?) (?:is|shall be|should be|has|holds|gets|with) the best\b(?: (?:one|loot|treasure|things?|items?|chest)\b)?|"
                  r"\bbest (?:loot|treasure|one|things?|items?|chest) (?:is |goes |lies |shall be |should be )?(?:in|into|inside|to) (?:the )?(?P<where>[\w'&+ ]+)", re.I)


@functools.lru_cache(maxsize=4)
def of_the_palette(haks):
    """[(blueprint, name, folder, price, whether it has powers)] of the items that the game's palette offers, as cheap ones first"""
    yard, out = yardstick.Yard(haks), {}
    for row in palette.rows("item", {}, haks):
        code = row["resref"].lower()
        if row["tab"] == "Standard" and not any(APART.search(part) for part in row["path"][:-1]) and (data := yard.get(f"{code}.uti")):
            fields = load_gff(data)[0]
            if (price := yardstick.price_of(code, {}, yard, fields)) and not any(int(fields.get(bad, 0)) for bad in ("Plot", "Cursed", "Stolen")):
                out[code] = (code, row["path"][-1], " > ".join(row["path"][:-1]), price, bool(fields.get("PropertiesList")))
    return sorted(out.values(), key=lambda one: (one[3], one[0]))


def mixed(rows, many, draw):
    """So many of them, and of each folder about as many as of the others"""
    folders = collections.defaultdict(list)
    for row in rows:
        folders[row[2]].append(row)
    names, out = sorted(folders), []
    draw.shuffle(names)
    for one in folders.values():
        draw.shuffle(one)
    while len(out) < many and any(folders.values()):
        out += [folders[name].pop() for name in names if folders[name]]
    return out[:many]


def lists(items, yard, level, seed):
    """{"common": [items], "good", "best"} for a level. In "good" more than half is worth more than what somebody two levels lower may have, in "best" all, and nothing in "good" is dearer than the least of the "best" ones"""
    draw, most, below, low = random.Random(f"{seed} {level}"), yard.dearest(level), yard.dearest(level - 2) or yard.dearest(level) // 2, yard.dearest(level - 4)
    fits = [one for one in items if one[3] <= most]
    if not fits:
        raise ValueError(f"No thing of the palette is worth {most} or less, which is the most for level {level}. Nothing was changed.")
    dear = [one for one in fits if one[3] > below and one[4]] or [one for one in fits if one[3] > below] or fits[-LISTS["best"]:]
    fair = [one for one in fits if low < one[3] <= below and one[4]] or [one for one in fits if one[3] <= below]
    small = [one for one in fits if SMALL.search(one[2]) and one[3] <= max(60, most // 15)] or fits[:LISTS["common"]]
    best = mixed(dear[-max(LISTS["best"], len(dear) // 2):], LISTS["best"], draw)  # the dearer half: nothing in a good chest may be worth more than what the best one gives
    good = mixed([one for one in dear if one not in best and one[3] <= min(row[3] for row in best)] or dear, LISTS["good"] * 2 // 3, draw)
    return {"common": mixed(small, LISTS["common"], draw), "good": good + mixed(fair, min(LISTS["good"] - len(good), max(0, len(good) - 1)), draw), "best": best}


def gold(yard, level, kind):
    return max(5, yard.dearest(level) * {"common": 1, "good": 3, "best": 6}[kind] // 100)


# ---- which container gets what ----------------------------------------------------------------------
def by_hand(entry):
    """Why somebody made this one, and not this library or the game's palette: a text for the table, or \"\" """
    own = sorted({one for event in EVENTS for one in scripts_of(entry, event) if not yardstick.TREASURE.fullmatch(one) and one != SCRIPT and not keeps_in(one, event)})  # who watches a chest doesn't fill it
    if own:
        return f"has the script {own[0]}"
    return "holds things put in by hand" if entry.get("ItemList") else ""


def ranked(entries, ways):
    """The containers as good hiding places, the best one first: far from the entrance, behind a lock, and rather a chest than a barrel"""
    far = {id(one): ways.meters(*yardstick.spot(one)) for one in entries}
    most = max(far.values(), default=0) or 1
    kind = lambda one: 1 if RICH.search(yardstick.name_of(one)) else -1 if POOR.search(yardstick.name_of(one)) else 0
    return sorted(entries, key=lambda one: (-(2 * far[id(one)] / most + int(bool(one.get("Locked", 0))) + kind(one)), yardstick.spot(one)))


def named_best(words, entries, ways, every=None):
    """The container of "the chest at the back is the best one". every: {number of a room: its tiles}"""
    if not (found := BEST.search(words)):
        return None
    said, rooms, _ = roomsense.parted((found["who"] or found["where"]).lower())
    if rooms and not (entries := [one for one in entries if yardstick.within(every, rooms)(*yardstick.spot(one))]):
        raise ValueError(f"Room {' and '.join(map(str, rooms))} has no container that players can open, so the best one can't be there. Put a chest there first, or name another place. Nothing was changed.")
    those = [one for one in entries if any(re.search(rf"\b{re.escape(part)}s?\b", said) for part in yardstick.name_of(one).lower().split())] or entries
    back = sorted(those, key=lambda one: -ways.meters(*yardstick.spot(one)))
    return (back[-1] if re.search(r"\b(?:front|first|entrance|nearest)\b", said) else back[0]) if re.search(r"\b(?:back|end|last|farthest|front|first|entrance|nearest)\b", said) else ranked(those, ways)[0]


def shared(those, ways, wish, words, every, first=None):
    """{id of a container: which kind of list it draws from}. Not every chest holds a treasure: a good one for two of the party, and the best. In a house with forty chests they would else be rich after
    one evening"""
    order = ranked(those, ways)
    before = next((one for one in those if variable(one, "AU_LOOT") == "best"), None)
    top = first or before or (order[0] if order and not POOR.search(yardstick.name_of(order[0])) else None)
    rest = [one for one in order if one is not top]
    return {id(top): "best"} | {id(one): "good" if n < min((len(rest) + 1) // 3, max(1, wish.party // 2)) else "common" for n, one in enumerate(rest)}


def filled(root, files, yard, wish, words, ways, items, seed, hands, every=None, inside=lambda *_: True, whole=None):
    """Gives each container of an area, or of those of its rooms that are meant, its list. hands: yardstick.Hands, every: {number of a room: its tiles}, inside(x, y): whether that spot is meant, whole: all
    that share the good ones, if this is only one part of them -> ([(name, spot, what becomes of it)], whether something was changed, the end of the names of its lists)"""
    all_ = [one for one in root.get("Placeable List") or () if yardstick.opened(one)]
    there = [one for one in all_ if inside(*yardstick.spot(one))]
    mine, rows, by = [], [], {id(one): by_hand(one) for one in there}
    for one in there:
        script = by[id(one)].startswith("has")
        if script or (why := hands.off(one, bool(by[id(one)]))):
            rows.append((yardstick.name_of(one), yardstick.spot(one), f"stays, {f'it {by[id(one)]}' if script or by[id(one)] and not hands.named(one) else why}"))
        else:
            mine.append(one)
    if not mine:
        return rows, False, ""
    order, level = ranked(mine, ways), wish.level
    first = named_best(words, mine if whole is None else whole, ways, every)
    kinds = shared(mine if whole is None else whole, ways, wish, words, every, first)
    old = {str(one["Name"]): str(one["Value"]) for one in root.get("VarTable") or ()}
    # The lists of the area are for one level. A room of another level than the rest has its own ones, with that level at the end of their names
    here = {id(one) for one in mine}
    others = {yardstick.made_level(one) for one in all_ if id(one) not in here and variable(one, "AU_LOOT")}
    end = f"_{level}" if old.get(yardstick.OURS, str(level)) != str(level) and int(old[yardstick.OURS]) in others else ""
    names = {kind: f"AU_LOOT_{kind.upper()}{end}" for kind in LISTS}
    changed = False
    if not all(old.get(name) for name in names.values()) or not end and old.get(yardstick.OURS) != str(level):
        made = lists(items, yard, level, seed)
        with_variables(root, ({} if end else {yardstick.OURS: level}) | {names[kind]: " ".join(one[0] for one in some) for kind, some in made.items()})
        changed = True
    unused = [name for name in old if (hit := re.fullmatch(r"AU_LOOT_[A-Z]+_(\d+)", name)) and int(hit[1]) not in others and name not in names.values()]
    if unused:
        with_variables(root, dict.fromkeys(unused))
        changed = True
    for one in order:
        was = (yardstick.made_level(one), variable(one, "AU_LOOT"))
        kind = kinds[id(one)] if first or was[0] != level or not was[1] else was[1]
        again = int(variable(one, "AU_LOOT_AGAIN") or 0) if wish.again is None else wish.again
        wanted = {yardstick.OURS: level, "AU_LOOT": kind, "AU_LOOT_MANY": 2 if wish.rich > 0 else 1, "AU_LOOT_GOLD": gold(yard, level, kind) * (2 if wish.rich > 0 else 1) // (2 if wish.rich < 0 else 1), "AU_LOOT_AGAIN": again or None}
        if was == (level, kind) and wish.rich == 0:
            wanted |= {name: int(variable(one, name) or 0) for name in ("AU_LOOT_MANY", "AU_LOOT_GOLD")}
        gone = [thing for thing in one.get("ItemList") or () if (price := yardstick.price_of(str(thing.get("InventoryRes") or thing.get("TemplateResRef") or "?"), files, yard, thing)) and price > yard.dearest(level)]
        if all(str(variable(one, name) or "") == str(value or "") for name, value in wanted.items()) and SCRIPT in scripts_of(one, "OnOpen") and not gone:
            rows.append((yardstick.name_of(one), yardstick.spot(one), f"{kind}, stays as it is"))
            continue
        for event in EVENTS:
            if yardstick.TREASURE.fullmatch(str(one.get(event, ""))):
                one[event] = gff.ResRef("")
        for event in ("OnOpen", "OnDeath"):
            set_script(one, event, SCRIPT)
        with_variables(one, wanted)
        if by[id(one)]:
            hands.changed.append(one)
        if gone:
            one["ItemList"] = gff.List([thing for thing in one["ItemList"] if thing not in gone])
        rows.append((yardstick.name_of(one), yardstick.spot(one), f"{kind}: {wanted['AU_LOOT_MANY']} of the {kind} list, up to {wanted['AU_LOOT_GOLD']} gold"
                     + (f", again after {again // 60} minutes" if again else "") + (f"; too dear, so taken out: {', '.join(called(thing, files) for thing in gone)}" if gone else "") + (". What else is in it stays" if one.get("ItemList") else "")))
        changed = True
    return rows, changed, end


def called(thing, files):
    """The name of something in a container, which often only says its blueprint"""
    code = str(thing.get("InventoryRes") or thing.get("TemplateResRef") or "?").lower()
    fields = load_gff(files[f"{code}.uti"])[0] if f"{code}.uti" in files else {}
    return yardstick.store.spoken(thing.get("LocalizedName")) or yardstick.store.spoken(fields.get("LocalizedName")) or code


def variable(entry, name):
    return next((str(one["Value"]) for one in entry.get("VarTable") or () if str(one.get("Name")) == name), "")


def listed(entry, root, kind):
    """[the blueprints] of the list of that kind that a container draws from, as the script finds it: that of its own level, or that of the area"""
    return (variable(root, f"AU_LOOT_{kind.upper()}_{yardstick.made_level(entry)}") or variable(root, f"AU_LOOT_{kind.upper()}")).split()


def drawable(entry, root):
    """[the blueprints that the script can draw for a container]: the whole list, for a check by luck is none"""
    kind = variable(entry, "AU_LOOT")
    return [code for one in dict.fromkeys((kind, *(("good",) if kind == "best" and int(variable(entry, "AU_LOOT_MANY") or 0) > 1 else ()))) for code in listed(entry, root, one)]


def worth(root, files, yard):
    """What a party finds in all of them together each time, about, in gold"""
    total = 0
    for one in root.get("Placeable List") or ():
        many, good = int(variable(one, "AU_LOOT_MANY") or 0), variable(one, "AU_LOOT") == "best"
        if many and (first := listed(one, root, variable(one, "AU_LOOT"))):
            middle = lambda some: sum(yardstick.price_of(code, files, yard) or 0 for code in some) / len(some)
            total += middle(first) + (many - 1) * middle(listed(one, root, "good") if good else first) + int(variable(one, "AU_LOOT_GOLD") or 0) * 0.75
    return round(total, -2 if total > 1000 else 0)


def told(entry, root, files, yard, level):
    """What a container of this library holds, and what of it doesn't fit: for yardstick.holds"""
    if SCRIPT not in scripts_of(entry, "OnOpen"):
        return None
    priced = [(code, yardstick.price_of(code, files, yard)) for code in drawable(entry, root)]
    if not priced:
        return "its list is empty", ["the area has no list for it, call grade once more"]
    most, bad = yard.dearest(level), []
    bad += [f"{code} isn't there any more" for code, price in priced if price is None]
    if dear := [(price, code) for code, price in priced if price and price > most]:
        own = yardstick.made_level(entry)
        bad.append(f"{len(dear)} of {len(priced)} things that may lie in it are too dear for level {level}: {max(dear)[1]} is worth {max(dear)[0]}, the limit is {most}"
                   + (f". Its room was made for level {own}, other than the rest" if variable(root, f"AU_LOOT_{variable(entry, 'AU_LOOT').upper()}_{own}") else ""))
    kind, known = variable(entry, "AU_LOOT"), [price for _, price in priced if price]
    if kind != "common" and known and max(known) <= yard.dearest(level - 3):
        bad.append(f"poor for level {level}: the best thing is worth {max(known)}")
    return f"{kind} loot for level {yardstick.made_level(entry)}, {variable(entry, 'AU_LOOT_MANY')} of {len(priced)} things worth {min(known, default=0)} to {max(known, default=0)}", bad


yardstick.FILLED.append(told)
