"""Puts places into a module on which players found towns of their own. foundwords.py understands the sentence, scripts/au_found_do_inc.nss does it in the game. Such a place has the variables of a settlement, only no name, so as soon as there is a town
all the rules of towns.py and building.py hold for it, and no others are needed. In the module stands only the stone: where the rest will be there are waypoints. What players have founded lies in the campaign database au_town, and nothing
here touches that"""
import math

from nwn import gff

import building
import foundwords
import living
import module_check
import partsetup
import questing
import towns
from module_check import variables_of, with_variables

RISES, MOST = "AU_RISES_", 9  # so many places: the talk has room for no more neighbors
FRONTS = (("vaults", "vault", 1), ("boards", "board", 1), ("stalls", "stall", 2), ("markets", "market", 0))
WORDS = {"vault": "a storage", "board": "a notice board", "stall": "store front", "market": "a market for goods", "plot": "plot for a house"}


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def sites(module):
    return [one for one in str(towns.info(module).get("AU_SITES", "")).split(",") if one]


def area_of(module, key):
    """Where the stone of a place stands"""
    return next((area for area, _, one in towns.those_of(module, key) if variables_of(one).get("AU_FRONT") == "site"), "")


def rules_of(module, key):
    had = towns.info(module)
    return foundwords.Rules(**{field: int(had.get(f"AU_TOWN_{key}_{field.upper()}", 0)) for field in foundwords.Rules._fields})


def rising(module, key, kind=""):
    """[(area, waypoint)] of what stands there as soon as there is a town"""
    return [(area, one) for area in sorted(module.titles) for one in module.git(area).get("WaypointList") or () if str(one.get("Tag", "")) == RISES + key and kind in ("", variables_of(one).get("AU_FRONT"))]


def free_areas(module, named=()):
    """The areas in which there can be a place, those that were named first: under the open sky, and without a settlement. Where players come into the world is the last one"""
    start = str(module.root(towns.FILE).get("Mod_Entry_Area", "")).lower()
    open_ones = [area for area in sorted(module.titles, key=lambda one: (one == start, one)) if not towns.is_inside(module, area) and not variables_of(module.git(area)).get("AU_TOWN")]
    return [*named, *(area for area in open_ones if area not in named)]


# ---- what is written -------------------------------------------------------------------------------------------------------------
def lowered(module, key):
    """All that belongs to the town is taken away, but the stone, and a waypoint stays for each: the game puts it there again when the town is founded"""
    for area in sorted(module.titles):  # the script turns a thing as its waypoint is turned, and the Bearing of a thing begins in the east, where a waypoint counts from the north
        mine = [one for one in module.git(area).get("Placeable List") or () if (had := variables_of(one)).get("AU_TOWN") == key and had.get("AU_FRONT") not in (None, "site")]
        if not mine:
            continue
        its, marks = module.git(area, changes=True), []
        mine = [one for one in its["Placeable List"] if (had := variables_of(one)).get("AU_TOWN") == key and had.get("AU_FRONT") not in (None, "site")]
        for one in mine:
            had = {name: value for name, value in variables_of(one).items() if name.startswith("AU_") and name != "AU_MADE"}
            marks.append(living.waypoint(RISES + key, float(one["X"]), float(one["Y"]), float(one["Z"]), round(math.degrees(float(one["Bearing"])) - 90, 1), had, f"Once players have founded a town here: {WORDS[had['AU_FRONT']]}"))
        its["Placeable List"] = gff.List([one for one in its["Placeable List"] if not any(one is other for other in mine)])
        its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), *marks])


def begun(module, area, key, rules, town):
    """One more place: its stone, its area, where the banished go, and its rules -> what was done"""
    spot = next(iter(partsetup.floor_of(module, area).somewhere(1, 2.5)), None)
    if not spot:
        return ""
    root = module.root(towns.FILE)
    with_variables(root, {"AU_SITES": ",".join([*sites(module), key]), f"AU_TOWN_{key}_SITE": 1} | {f"AU_TOWN_{key}_{field.upper()}": value for field, value in rules._asdict().items()})
    module.changed.add(towns.FILE)
    towns.written(module, key, town)
    for one in towns.with_houses(module, area):
        towns.belongs(module, one, key)
    towns.put_front(module, area, key, "", "site", spot=spot, number=f"{key}_F1")
    told = [line for line in towns.sent_away(module, key) if line.startswith("STILL OPEN")]
    return "\n".join([f"Place for a town in {module.titles[area]}: the founding stone stands at {spot[0]:.0f}, {spot[1]:.0f} m.", *told])


def place_around(module, area, x, y, size):
    """A spot for one more thing around the stone, as on a market: first behind it, then on both sides, and its front stays open as long as it can. None if nothing is free"""
    ground = partsetup.floor_of(module, area)
    here = ground.up(x, y) or 0.0
    for far in (5, 6.5, 8, 4):
        for way in sorted(range(0, 360, 15), key=lambda way: abs((way + 180) % 360 - 180)):
            spot = round(x - far * math.sin(math.radians(way)), 2), round(y + far * math.cos(math.radians(way)), 2)
            inner = [(x + (spot[0] - x) * part, y + (spot[1] - y) * part) for part in (0.4, 0.6, 0.8)]
            if ground.free(*spot, size + 0.5) and not ground.wet(*spot) and abs((ground.up(*spot) or 0.0) - here) < 0.6 and all(ground.stands(*one) is not False for one in inner):
                return spot
    return None


def stands(module, key, kind, wanted, rent):
    """So many of a kind stand there once there is a town -> what couldn't be placed. They are put there as things, and lowered() takes them away again"""
    area, there = area_of(module, key), rising(module, key, kind)
    stone = next(one for _, _, one in towns.those_of(module, key) if variables_of(one).get("AU_FRONT") == "site")
    x, y = float(stone["X"]), float(stone["Y"])
    near, size = (x, y, 0, (-0.6, -0.6, 0.6, 0.6)), towns.room_for(kind)
    for _ in range(wanted - len(there)):
        spot = place_around(module, area, x, y, size) or next(iter(partsetup.floor_of(module, area).beside(near, size)), None)
        try:
            towns.put_front(module, area, key, "", kind, near, rent.get(kind, 0), spot=spot, turn=math.degrees(math.atan2(spot[0] - x, y - spot[1])) if spot else None)  # all of them look to the stone
        except ValueError:
            return f"STILL OPEN: {module.titles[area]} has no more free floor for a {towns.LOOKS[kind][1].lower()}."
    for where, one in there[::-1][:max(0, len(there) - wanted)]:
        its = module.git(where, changes=True)
        its["WaypointList"] = gff.List([other for other in its["WaypointList"] if other is not one])
    return ""


def cleared(module, key):
    """A place for a town is a place like any other again"""
    for area in sorted(module.titles):
        its = module.git(area)
        if any(str(one.get("Tag", "")) == RISES + key or str(one.get("Tag", "")).startswith(f"AU_PLOT_{key}_P") for one in its.get("WaypointList") or ()):
            its = module.git(area, changes=True)
            its["WaypointList"] = gff.List([one for one in its["WaypointList"] if str(one.get("Tag", "")) != RISES + key and not str(one.get("Tag", "")).startswith(f"AU_PLOT_{key}_P")])
    with_variables(module.root(towns.FILE), {"AU_SITES": ",".join(one for one in sites(module) if one != key) or None})
    module.changed.add(towns.FILE)
    towns.off(module, key)
    building.done_with(module)
    towns.unwired(module)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def counted(n, word):
    return word if n == 1 and word.startswith("a ") else f"{n} {word}{'s' if n > 1 else ''}"


def told(module):
    keys = sites(module)
    if not keys:
        return []
    rules, town = rules_of(module, keys[0]), towns.rules_of(module, keys[0])
    lines = [f"Players can found towns of their own at {len(keys)} {'place' if len(keys) == 1 else 'places'}: {', '.join(module.titles.get(area_of(module, key), key) for key in keys)}.",
             f"- A charter costs {rules.price} gold, which the founders put together, and takes {rules.founders} {'name' if rules.founders == 1 else 'names'}. Whoever begins it clicks on the founding stone and says the name of the town in the chat. The others sign it at the stone. After a week without a town everybody "
             "gets their gold back."]
    kinds = [counted(n, WORDS[kind].replace("plot for a house", "plot for houses") if n == 1 else WORDS[kind] if kind != "plot" else "plot") for kind in ("vault", "board", "market", "stall", "plot") if (n := len(rising(module, keys[0], kind)))]
    lines.append(f"- Then the stone is the office of the town, and beside it stand {', '.join(kinds)}." if kinds else "- Then the stone is the office of the town.")
    who = f"the first {town.seats} who signed are each called {town.leader}" if town.seats > 1 else f"whoever began it is called {town.leader}"
    lines.append(f"- From then on it is a settlement like any other: {who}" + (f" for {town.term} days, then the citizens vote" if town.votes else ", and only a dungeon master names others")
                 + f". To become a citizen costs {town.fee} gold, of each sale the town gets {town.tax} %, and the treasury begins with {town.gold} gold.")
    why = [f"fewer than {rules.least} {'citizen' if rules.least == 1 else 'citizens'} are left"] * (rules.least > 0) + [f"it can't pay its upkeep of {rules.upkeep} gold for each real week"] * (rules.upkeep > 0)
    lines.append(f"- It falls if for {rules.grace} days {' or '.join(why)}. Then the place is free again, and what people had there is kept for them: each storage of a town and each founding stone gives it back." if why else "- It never falls by itself. A dungeon master can end it at the stone.")
    return lines


def nobody_said(rules, order):
    said = dict(order.rules)
    usual = {"price": f"a charter costs {rules.price} gold", "founders": f"it takes {rules.founders} founders", "least": f"a town needs {rules.least} citizens", "upkeep": f"it pays {rules.upkeep} gold a week", "grace": f"it falls after {rules.grace} days in which something is wrong"}
    return [what for field, what in usual.items() if field not in said and not (field == "grace" and not rules.least and not rules.upkeep)]


def looked_over(module):
    """[(area or "", what is wrong)]"""
    out, keys = [], sites(module)
    if not keys:
        return out
    if towns.SCRIPT not in module_check.scripts_of(module.root(towns.FILE), "Mod_OnPlrChat"):
        out.append(("", f"the script {towns.SCRIPT} doesn't run at Mod_OnPlrChat, so nobody can say the name of a town that they want to found"))
    for key in keys:
        area = area_of(module, key)
        if not area:
            out.append(("", f"the place {key} for a town has no founding stone"))
            continue
        stone = next(one for _, _, one in towns.those_of(module, key) if variables_of(one).get("AU_FRONT") == "site")
        if str(stone.get("Tag", "")) != f"{key}_F1":
            out.append((area, f"the founding stone in {module.titles[area]} needs the tag {key}_F1, or else nobody can name a town there"))
        if variables_of(module.git(area)).get("AU_TOWN") != key:
            out.append((area, f"{module.titles[area]} doesn't know that a town can be founded there: its variable AU_TOWN is not {key}"))
        for where, mark in rising(module, key):
            near = [one for one in module.git(where).get("Placeable List") or () if math.dist((float(one["X"]), float(one["Y"])), (float(mark["XPosition"]), float(mark["YPosition"]))) < 0.8]
            out += [(where, f"{next(iter(towns.full_names(one)), 'something')} stands where {WORDS.get(str(variables_of(mark).get('AU_FRONT')), 'something')} of a town will be") for one in near[:1]]
    return out


def names_in(module, named):
    """The areas that were named -> [area]"""
    out = []
    for words in named:
        area = partsetup.area_called(module, words) or questing.area_called(module, words)
        if not area:
            raise ValueError(f"No area is called {words!r}. There are: {', '.join(module.titles.values())}. {towns.STANDS}")
        if key := variables_of(module.git(area)).get("AU_TOWN"):
            if key in sites(module):
                raise ValueError(f"{module.titles[area]} has a place for a town already. Each town needs an area of its own. {towns.STANDS}")
            raise ValueError(f"{module.titles[area]} is a settlement already, so nobody can found a town there. {towns.STANDS}")
        out.append(area)
    return list(dict.fromkeys(out))


__all__ = ["begun", "cleared", "free_areas", "looked_over", "names_in", "nobody_said", "stands", "told"]
