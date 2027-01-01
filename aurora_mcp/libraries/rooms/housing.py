"""What the engine asks this library: which rooms belong into a new place, what lies behind a door, and furniture for the rooms of an area. The knowledge stands in insides.py, rooms.py and interiors.py"""
import collections
import contextlib
import math
import os
import re
import weakref
from typing import NamedTuple

import ablaze
import chimneys
import demands
import fixed
import flooding
import furniture
import insides
import interiors
import madeof
import measures
import onground
import openair
import placed
import rooms
import roomsense
import ships
import statuary
import walk
import worlds
import wrecks
from arrange import Thing
from jobs import names_of, spot_of
from module_check import load_gff, packed
from nwn import gff
from rooms import SQUARE
from terrain import TILE


def space(work, name, kind, rooms, width, height):
    """How many tiles a side the rooms of an inside need. One of the game is as large as they are, one from a hak has its usual size if they fit into it"""
    if not insides.roofed(kind):
        with contextlib.suppress(ValueError):
            work.tried(name, kind, width, height, [{"do": "rooms", "what": rooms}])
            return max(width, height)
    return work.roomy(name, kind, rooms)


NO_PLAN = re.compile(r"No plan worked out|rooms don't fit into")
FEWER = re.compile(r"only about (\d+) do")
AGAIN = 6  # so many shorter lists are tried before a place is refused


def shorter(work, name, tileset, width, height, rooms):
    """What of these rooms can be built in an area of this size: all of it, or else less, one part after the other left out from the end -> (rooms, [what is told]). A place that was refused took
    everything with it that belongs into it"""
    if not rooms or rooms.startswith("= "):
        return rooms, []
    works = lambda words: work.tried(name, tileset, width, height, [{"do": "rooms", "what": words}])
    parts, trouble = [part.strip() for part in rooms.split(",") if part.strip()], None
    single = [{n} for n in range(len(parts) - 1, -1, -1)][:AGAIN - 2] if len(parts) > 1 else []
    tries, last = collections.deque([set(), *single, *({*range(len(parts) - many, len(parts))} for many in (2, len(parts) - 1) if 1 < many < len(parts))]), len(parts)
    while tries:
        out = tries.popleft()
        words = ", ".join(part for n, part in enumerate(parts) if n not in out) if out else rooms
        try:
            works(words)
        except ValueError as err:
            if not NO_PLAN.search(str(err)):  # what else is wrong is told when it is made
                return rooms, []
            if not trouble and (fit := FEWER.search(str(err))) and 1 < int(fit[1]) < last:  # far too many: one less is no help, and so many are said to fit
                tries = collections.deque({*range(keep, last)} for keep in dict.fromkeys((int(fit[1]), int(fit[1]) - 1, int(fit[1]) // 2, 1)) if keep)
            trouble = trouble or err
            continue
        return words, [f"Left out, for no plan had room for it: {', '.join(part for n, part in enumerate(parts) if n in out)}. Tell the user, or put it into an area of its own"] if out else []
    raise trouble


def left_open(work, name, tileset, width, height, rooms, mood):
    """What the user didn't say about a new area. Words such as "castle", "cave" or "forest" tell the tileset, and what shall be in it how large it must be.
    -> (tileset, width, height, rooms, mood, [what was chosen])"""
    rooms, sizes = measures.taken(rooms)  # "a tavern 30 m wide" is no wide area, but a tavern
    known, other = insides.plainer(name) if not tileset else (name, "")
    rooms, more = insides.plainer(rooms) if not tileset else (rooms, "")
    rooms = rooms or (insides.one_room(known) if not tileset or insides.roofed(tileset) else "")
    found, world = insides.fitting(known, rooms, mood), worlds.now(name)
    unknown = [f"A {(more or other).lower()} is planned like this: {rooms if more else known}. That is the nearest kind of place that is known. If the user wants something else in it, say it in rooms"] if more or other and not rooms else []
    if found and not tileset and found[0] in insides.CLIMATED and (file := insides.in_climate(found[0], world.climate())) != found[0]:
        found = file, *found[1:]
    if not tileset and not found:
        found, became = insides.nearest(name, rooms, mood, getattr(work, "heard", "") or "")
        unknown = [f"Nobody here knows what kind of place {name!r} is, so it became the nearest one that is known: {became}. If that is wrong, make it anew and say in rooms or mood what it is, such as \"a castle hall\", \"a cave with three chambers\" or \"a forest\", or give tileset"]
    if found and tileset and tileset.lower() != found[0] and (plain := insides.fitting(known, rooms, "")) and plain[0] == tileset.lower():
        found = plain  # "snowy" took a monastery for a land, and it lost the chapel that makes it one
    same = found and tileset.lower() in ("", found[0])
    kind = tileset or found[0]
    wide, deep, usual, light = found[1:] if same else (0, 0, "", "")
    rooms = insides.with_its_own(rooms, usual)
    if (not rooms or insides.only_named(rooms)) and usual and not (width and height and (width < wide or height < deep)):  # what such a place mostly has
        rooms, width, height = usual, width or wide, height or deep
    elif not (width and height):
        words = f"{name} {rooms} {mood}"
        under = insides.roofed(kind) or bool(getattr(work.set(kind), "interior", False))  # the list knows only those of the game, and a hak brings its own castles
        sized = lambda words: next((side for said, side in ((r"tiny", 6), (r"small|little", 8), (r"huge|vast|giant", 24), (r"large|big|wide|great", 18)) if re.search(rf"\b(?:{said})\b", words, re.I)), 0)
        side = sized(words) or not insides.roofed(kind) and sized(world.size()) or 12
        side = max(side, 16) if not under and not sized(words) and re.search(r"\b(?:mountains|hills)\b", rooms, re.I) else side  # they stand around what is asked for, and need ground of their own
        side = max(side, 12) if not insides.roofed(kind) and SQUARE.search(words.lower()) else side  # houses stand around a square, too
        if not under and len([part for part in re.split(r",|\band\b", rooms) if part.strip()]) > 3 and not SQUARE.search(words.lower()):  # an inn, a cave, a road and a river need open ground
            side, rooms = max(side, 16 if not sized(words) else 0), rooms if re.search(r"\b(?:clearings?|meadows?|glades?)\b", rooms, re.I) or kind in ("tcn01", "tno01") else f"a large clearing, {rooms}"
        rooms, side = measures.put_back(rooms, sizes), max(side, measures.least(sizes))
        try:
            side = space(work, name, kind, rooms, width or side, height or side) if rooms and under else side
        except ValueError as err:  # there is no size for all of it. What is left out then, begun says
            if not NO_PLAN.search(str(err)):
                raise
        width, height = width or side, height or side
    rooms = measures.put_back(rooms, sizes)
    came = " and ".join(word for word, open_ in (("tileset", not tileset), ("size", True)) if open_)
    return kind, width, height, rooms, mood or light, [*unknown, f"Nobody named {'its' if came == 'size' else 'a'} {came}, so {'they were' if ' and ' in came else 'it was'} chosen to fit. Give your own if the user wants another."]


def begun(work, name, tileset, width, height, rooms, mood):
    """A new area, with what the user left open -> (tileset, width, height, rooms, mood, the mood that such a place mostly has, [what was chosen])"""
    chosen = []
    if tileset and insides.INDOORS.search(rooms) and not work.set(tileset).interior and (inner := insides.under_roof(name, rooms, mood)):
        chosen = [f"{work.set(tileset).title} is a tileset for outside and has no rooms such as {insides.INDOORS.search(rooms)[0]!r}, so this is the inside, in another tileset. The place outside is an area of its own"]
        tileset, width, height = inner, 0, 0
    climate = worlds.now(name).climate() or worlds.climate_of(mood)
    if tileset in insides.CLIMATED and (other := insides.in_climate(tileset, climate)) != tileset:
        here, there = work.set(tileset).title, work.set(other).title
        if work.heard and not re.search(rf"\b{re.escape(here)}\b", work.heard, re.I):  # a small model takes the first name it knows
            chosen, tileset = [*chosen, f"{there} instead of {here}: that has no {climate}, and the user didn't name it"], other
        else:
            chosen = [*chosen, f"{here} has no {climate} on its ground. {there} has"]
    if tileset.lower() == ships.FILE and rooms or not tileset and ships.on_deck(name, rooms):
        wide, deep, more = ships.begun(name, width, height, rooms)
        work.aboard = True
        return ships.FILE, wide, deep, "", mood, "", [*chosen, *more]
    if not (tileset and width and height):
        tileset, width, height, rooms, mood, more = left_open(work, name, tileset, width, height, rooms, mood)
        chosen += more
    rooms, less = shorter(work, name, tileset, width, height, rooms)
    chosen = [*chosen, *less]
    said = "" if rooms.startswith("= ") else rooms  # else a building that is one piece
    return tileset, width, height, rooms, mood, insides.usual(tileset, f"{said} {name}") if said or mood else "", chosen


def behind(work, name, area, called, tileset, rooms, mood):
    """What may lie behind the door of a building or the stairs that are called so -> ([(tileset, width, height, rooms, mood)], tileset, [what is told])"""
    outside, land, given, told = work.tileset(area), work.land(area), "", []
    if tileset and not (work.set(tileset) or outside).interior and not insides.ONWARD.search(called):  # behind the door of a house nobody stands on a meadow
        given, tileset = tileset, insides.under_roof(name, rooms or name, mood)
    those = [one for _, some in insides.BEHIND for one in some if one[0] == tileset.lower()] if tileset else insides.choices(called, outside)
    if not rooms and (tileset or re.search(r"\b(?:house|home|cottage|building|doorway)\b", called, re.I)) and (own := [one for one in insides.choices(name, outside) if not tileset or one[0] == tileset.lower()]):
        those = own  # "Inn", behind the door of a turf house: an inn has other rooms than a house, and any house of that tileset could be an infirmary
    if insides.ONWARD.search(called) and not (those and tileset):
        those = insides.below(name, outside, called) or ([insides.level(called, outside, *land.size, work.shown(area))] if tileset in ("", outside.file) else [])
    if not those and not tileset:
        raise ValueError(f"What is behind {called!r}? Give tileset, width, height and rooms as well. Nothing was made.")
    if given and given.lower() != tileset.lower():
        told.append(f"{given} is a tileset for outside, and this lies behind a door, so it is the inside, in another tileset")
    return those, tileset, told


def furnished(plan, area, goal):
    """Furniture into the rooms of a plan, and then the water that stands in them -> [what is told about each]"""
    return in_place(plan, area, goal) + flooding.flooded(plan, area, goal)


def in_place(plan, area, goal):
    """Furniture into the rooms of a plan, each in the way its words ask for. Ready-made ones have their own. -> [what is told about each]"""
    name, mood, kept, store = plan.shown(area), goal.mood or "", plan.drv.check.kept, furniture.Store(plan.haks(), plan.drv.check.kept)
    recipes = interiors.recipes(goal, name)
    asks, none = interiors.shared_out(goal, recipes, name)
    for n, kind in goal.kinds.items():  # a ready-made parlour that is wanted as a bedroom needs a bed
        if kind.ready and not kind.bare and interiors.recipe_of(kind.said) in (interiors.bedroom, interiors.guest_room) and "bed" not in roomsense.ready(plan.land(area), goal.rooms[n]) and not any("bed" in role for role, *_ in asks.get(n, ())):
            asks[n] = [*asks.get(n, ()), ("bed", 1, "")]
    recipes |= {n: False for n, those in asks.items() if those and n not in recipes}  # nothing but what was named: the room is ready-made, or shall stay empty else
    grown = {n for n, those in asks.items() if recipes.get(n) is False and not goal.set.interior and all(role in interiors.LYING for role, *_ in those)}  # rocks lie among the bushes that the ground has
    plan.bared(area, goal, set().union(*(goal.rooms[n] for n in recipes.keys() - grown)))
    if not recipes:
        return []
    doors = [spot_of(door)[:2] for door in load_gff(kept[f"{area}.git"])[0].get("Door List", [])]
    first = goal.way_in and tuple((sum(v) / len(goal.way_in) + 0.5) * TILE for v in zip(*goal.way_in))
    ground, out, shown = walk.Walk(kept[f"{area}.are"], goal.set, plan.haks()), [], statuary.shown(goal.said)
    stuff, made_there = madeof.named(goal.said), [*dict(madeof.left_over(goal.said))] if len(recipes) == 1 else []
    for n, recipe in sorted(recipes.items(), key=lambda one: one[0]):
        own = own_names(shown, asks, n)
        its = {role: what for role, what in stuff.items() if any(ask[0] == role for ask in asks.get(n, ()))}
        made, own = statuary.fitting(asks[n], own, plan.blueprints("placeable") if own else (), lambda some, n=n, recipe=recipe, its=its: interiors.furnish(
            ground, goal.rooms[n], doors, goal.kinds[n].said, name, f"{interiors.of_all(goal)} {mood}", store, first or None, asks=some, recipe=recipe, none=[*none.get(n, ()), *made_there], stuff=its, up=bool(rooms.CAMP_UP.search(goal.said)),
            names=None if goal.set.interior or recipe else openair.names_in(load_gff(kept[f"{area}.git"])[0])))
        if made:
            plan.layouts[area, n] = made
            kept[f"{area}.git"] = placed.written(kept[f"{area}.git"], (puts := with_names(own, made)[0]), store)
            left = placed.left_over(made)
            what = f"is furnished as {placed.article(made.kind)}, {made.style}" if recipe else "has what was named for it"
            seats = f", with seats at {placed.counted('table', made.own)} of the tileset" if made.own else ""
            out.append(f"Room {n} {what}: {placed.in_words(made.new) or 'nothing'}{seats}" + (f". NO ROOM was left for {left}" if left else "") + f". Spots: {placed.spots(made)}")
            out += [f"In room {n}, {astray(role, its, far)}" for role, its, far in made.strayed] + [f"In room {n}, {line}" for line in [*barred(made), *statuary.told(own, name, puts, made.missing, store)]]
    return out


def own_names(shown, asks, n):
    """Those of furniture.shown that belong into room n, which are taken out of the list: each picture was said of one room, and the rooms come in the order of the words"""
    own = [one for role, _, where in asks.get(n, ()) if (one := next((one for one in shown if (one[0].role, one[0].where) == (role, where)), None)) and not shown.remove(one)]
    here, later = {role for role, *_ in asks.get(n, ())}, {role for k, those in asks.items() if k > n for role, *_ in those}
    own += [one for one in shown if one[0].role in here - later]  # several of a kind were counted together
    shown[:] = [one for one in shown if one not in own]
    return own


def with_names(shown, made):
    """What came into a room, as placed.written takes it, and the names of what hung there before: ([thing.told()], {its number in the area: name}). shown: of furniture.shown. "A portrait of a queen above the fireplace" is the one that hangs there"""
    names = {}
    for ask, name in shown:
        other = ask.where.partition(" ")[2] if ask.where.startswith(("beside", "before", "behind", "above")) else ""
        near = [thing for thing in made.things if other and thing.role == other]
        those = [thing for thing in (*made.new, *made.had) if thing.role in (ask.role, *furniture.ALIKE.get(ask.role, ())) and id(thing) not in names and (thing in made.new or thing.entry is not None)]
        those = sorted(those, key=lambda thing: min((math.dist((thing.x, thing.y), (one.x, one.y)) for one in near), default=0))
        names |= {id(thing): name for thing in those[:rooms.wanted(ask)]}
    return [thing.told() | ({"called": names[id(thing)]} if id(thing) in names else {}) for thing in made.new], {thing.entry: names[id(thing)] for thing in made.had if id(thing) in names}


def part_of_room(where):
    """How something shall lie in a room is no room: "along the walls of the last chamber" -> ("the last chamber", "wall"), "in the corner" -> ("", "corner"), see furniture.Ask.where"""
    if not (hit := re.search(furniture.LIES, where, re.I)):
        return where, ""
    rest = f"{where[:hit.start()]} {where[hit.end():]}".strip(" ,.;")
    return re.sub(r"^(?:of|in|inside|into)\s+", "", rest, flags=re.I), furniture.part_of(hit[0])


def stands(plan, area, data, n, code, many, lies=""):
    """Where so many of a blueprint stand well in room n: at its walls, looking into it, an altar at the far end, or as lies says, see furniture.Ask.where -> ([(x, y, where its front looks to,
    in degrees counterclockwise from north)], the .git with them in it). data: the .git with what stands there"""
    kept, goal = plan.drv.check.kept, plan.land(area)
    store, ground = furniture.Store(plan.haks(), kept), walk.Walk(kept[f"{area}.are"], goal.set, plan.haks())
    there, busy = placed.standing(data, ground, store)
    doors = [spot_of(door)[:2] for door in load_gff(data)[0].get("Door List", [])]
    called = next((row["path"][-1] for row in plan.blueprints("placeable") if row["resref"].lower() == code), "")
    lies = lies or next((interiors.USUAL[ask.role] for ask in furniture.asked(called) if ask.role in interiors.USUAL), "")
    if lies.startswith("rows "):
        lies = lies.replace("rows", "along" if furniture.UPRIGHT.search(f"{called} {made_of(plan, code)}") else "close")
    made = interiors.furnish(ground, plan.rooms_in(area, there)[n][0], doors, "", plan.shown(area), "", store, None, asks=[(f"thing={code}", many, lies)], recipe=False, there=there, busy=busy)
    new = [thing.told() for thing in made.new] if made else []
    return [(one["x"], one["y"], (one["turn"] + 180) % 360) for one in new], placed.written(data, new, store) if new else data


def made_of(plan, code):
    """The words from which a thing of the user's own was made, for its name may be "The Old Guard" """
    data = plan.drv.check.kept.get(f"{code.lower()}.utp")
    return str(load_gff(data)[0].get("Comment") or "").partition(",")[0] if data else ""


def in_rooms(words, meant, named=False):
    """"A bed in the first chamber, a chest in the corner of the last one" -> [("a bed", "room 1"), ("a chest", "in the corner of room 5")], or [] if no room is named. meant: see roomsense.meant,
    named: see roomsense.numbered. "A tavern with a bar, beds in the guest rooms" names no room for the tavern: ("a tavern with a bar", "")"""
    said, those = roomsense.numbered(words, meant, named=named)
    said_as = {f"room {'+'.join(map(str, its))}": name for name, its in those.items()}
    if not those and not re.search(r"\broom \d", said):
        return []
    if lost := next((name for name, its in those.items() if not its), ""):  # the one who looks for it says that it isn't there
        return [(words.replace(name, "", 1), name) for name in [lost]]
    out = []
    for part in re.split(r"(?<=\d)\s*(?:[,;]\s*(?:and\s+)?|\band\s+)(?=[^\W\d])", said):
        if not (hit := re.search(rf"(?P<lies>\s*\b(?:in|inside|into|within|at|on|along|by|near|against)\s+(?:(?!\b(?:in|at|on|along|by|near|against)\s)[^,.;])*?)?(?P<room>\broom \d+(?:[+&]\d+)*)", part)):
            if not out or not out[-1][1] or interiors.recipe_of(part):
                return []
            out[-1] = f"{out[-1][0]}, {part.strip()}", out[-1][1]  # "a table in room 1, two chairs, a barrel": the room was said once for all of them
            continue
        lies = (hit["lies"] or "").strip()
        what, (front, comma, last) = f"{part[:hit.start()]}{part[hit.end():]}".strip(), part[:hit.start()].rpartition(",")
        is_, its = interiors.recipe_of(front) if comma else None, interiors.recipe_of(said_as.get(hit["room"].replace("&", "+"), ""))
        # "a chest, a rug, a bed in room 2, a table in room 3" is one list and a table. Only a room before the comma is a wish of its own: "a tavern with a bar, beds in the guest rooms"
        if is_ and (its and is_ is not its or len(set(re.findall(r"\broom \d+(?:[+&]\d+)*", said))) > 1 and not re.search(r"\band\b", last)):
            out.append((front.strip(), ""))
            what = f"{last}{part[hit.end():]}".strip()
        out.append((what, hit["room"] if re.fullmatch(r"(?:in|inside|into|within|at)?", lies) else f"{lies} {hit['room']}"))
    return out


NEXT_TO = re.compile(r"\b(?P<how>behind|before|in front of|beside|next to|near|above|over|around|by(?=\s+(?:the|his|her|their|an?)\s))\s+(?P<who>(?:(?:the|an?|his|her|their|old)\s+)*[\w'’-]+(?:\s+[\w'’-]+){0,3})", re.I)


def nowhere(words, asks):
    """What to say of a place that these words name and nobody understood: "behind the dragon" where none is. It was hung up somewhere else in silence -> [a line]"""
    if not any(many and not its for _, many, its in asks) or not (hit := NEXT_TO.search(words)):
        return []
    if {role for *_, role in furniture.spans(hit["who"])} & {its.partition(" ")[2] for _, many, its in asks if many}:  # "a throne and a painting behind the throne": it comes along
        return []
    return [f"NOT as said: nobody and nothing there is known as {hit['who']!r}, so {hit['how'].lower()} it was not possible. It stands where there was room; where=\"x, y\" puts it exactly there"]


def called_so(who, files, area):
    """[(area, its entry)] of whoever has this as a part of the name: "Harrow" is Judge Harrow, if there is one of them only"""
    those = [one for one in load_gff(files[f"{area}.git"])[0].get("Creature List") or () if who[:1].isupper() and who.lower() in " ".join(names_of(one)).lower().split()]
    return [(area, those[0])] if len(those) == 1 else []


def somebody(plan, area, words):
    """"A painting behind the judge" -> ("a painting behind somebody", the Thing for the judge, "the judge"), or (words, None, "") if nobody there is meant. A Thing, for what hangs or stands
    next to them needs to know where they are and where they look"""
    files = plan.drv.check.kept
    for hit in NEXT_TO.finditer(words):
        some = hit["who"].split()
        if furniture.spans(re.sub(r"^(?:(?:the|an?|his|her|their|old)\s+)+", "", hit["who"].lower())) and not re.search(r"[A-Z]", hit["who"]) or furniture.part_of(some[-1]):
            continue
        for many in range(len(some), 0, -1):
            who = " ".join(some[:many])
            for where, one in demands.meant(who, files, [area]) or called_so(who, files, area):
                if where == area and "XPosition" in one:
                    x, y, z = demands.spot(one)
                    turn = math.degrees(math.atan2(float(one.get("XOrientation", 0)), -float(one.get("YOrientation", 1))))
                    man = Thing(furniture.Piece(furniture.SOMEBODY, (-0.35, -0.35, 0.0, 0.35, 0.35, 1.8), ()), furniture.SOMEBODY, x, y, z, 0.0, turn % 360)
                    return f"{words[:hit.start('who')]}{furniture.SOMEBODY}{words[hit.start('who') + len(who):]}", man, who
            if one := next((one for where, one in demands.meant(who, files, [area]) if where == area and "X" in one and "Appearance" in one and "FirstName" not in one), None):  # the maypole, or a stage of their own
                store = furniture.Store(plan.haks(), files)
                if (found := store.standing(one)) and one in (load_gff(files[f"{area}.git"])[0].get("Placeable List") or ()):
                    x, y, z = demands.spot(one)
                    man = Thing.placed(found[0], furniture.SOMEBODY, x, y, z, math.degrees(float(one.get("Bearing", 0))), z)
                    return f"{words[:hit.start('who')]}{furniture.SOMEBODY}{words[hit.start('who') + len(who):]}", man, who
    return words, None, ""


HOUSES = r"(?:houses|buildings|cottages|huts|homes)"
BETWEEN = re.compile(rf"\s*\b(?:hangs?|stands?|burns?|lies?|lie|glows?|are strung|strung)?\s*(?:from house to house|(?:in )?between (?:the |all |all the |its |some )?(?:[a-z]+ )?{HOUSES})\b", re.I)  # "lanterns hang between the houses"


def between_houses(plan, area):
    """[(x, y)] halfway from each house to its neighbors, those that are nearest to each other first, and after these at a third of the way"""
    those = [(sum(x for x, _ in b["covers"]) / len(b["covers"]) + 0.5, sum(y for _, y in b["covers"]) / len(b["covers"]) + 0.5) for b in plan.standing(area) if not onground.NO_HOUSE.search(b["name"])]
    those = [(x * TILE, y * TILE) for x, y in those]
    pairs = sorted((math.dist(a, b), a, b) for n, a in enumerate(those) for b in those[n + 1:])
    middle = lambda a, b, part: (round(a[0] + (b[0] - a[0]) * part, 1), round(a[1] + (b[1] - a[1]) * part, 1))
    near = [(a, b) for far, a, b in pairs if far <= 6 * TILE and not any(math.dist(middle(a, b, 0.5), c) < far / 2 - 1 for c in those if c not in (a, b))]  # not across a third one
    return [middle(a, b, part) for parts in ((0.5,), (0.33, 0.67)) for a, b in near for part in parts]


BEFORE = re.compile(rf"\s*\b(?:hangs?|stands?|burns?|lies?|lie|glows?)?\s*(?:before|in front of|outside(?: of)?|at the doors? of) (?:the |all |all the |each of the |some )?(?:[a-z]+ )?{HOUSES}\b", re.I)  # "two torches before the houses"


def before_houses(plan, area):
    """[(x, y)] beside the doors of the houses, on the side where one comes out: one for each house first, and then the other side of each"""
    out = [onground.by_the_door(front, 2.0) for b in plan.standing(area) if not onground.NO_HOUSE.search(b["name"]) and (front := onground.front_of(plan, area, b["covers"]))]
    return [pair[n] for n in (0, 1) for pair in out]


def strung(plan, area, words):
    """What shall be between or before the houses, one at each spot, or smoke over their roofs -> [what is told], or None if the words say nothing of it or there are no such houses"""
    if (smoke := chimneys.smoking(plan, area, words)) is not None:
        return smoke
    if (fire := ablaze.lit(plan, area, words)) is not None:
        return fire
    if by := onground.BY.search(words) or onground.IN.search(words):
        return by_the_ground(plan, area, words, by)
    if not (hit := BETWEEN.search(words) or BEFORE.search(words)):
        return by_a_building(plan, area, words)
    if plan.land(area).set.interior or not (spots := (between_houses if hit.re is BETWEEN else before_houses)(plan, area)):
        return None
    how = "between" if hit.re is BETWEEN else "before"
    return put_there(plan, area, words, hit, spots, f"{how} the houses of {plan.shown(area)}", f"{how} them")


def by_a_building(plan, area, words):
    """What shall be beside the well or before the inn, where that is a part of the ground and no object with a place of its own, or None"""
    if plan.land(area).set.interior:
        return None
    for hit in (*onground.AT_HOUSE.finditer(words), *NEXT_TO.finditer(words)):
        some = hit["who"].split() if not re.match(r"above|over", hit["how"], re.I) else []
        for many in range(len(some), 0, -1):
            those = demands.meant(" ".join(some[:many]), plan.drv.check.files(), [area])
            if those and all(one.get("Building") for _, one in those):
                spots = onground.spots_at(plan, area, those[0][1], hit["how"])
                said = words[:hit.start("who")] + " ".join(some[:many])
                place = re.compile(re.escape(said[hit.start("how"):])).match(words, hit.start("how"))
                return put_there(plan, area, words, place, spots, f"{place[0].lower()}, in {plan.shown(area)}", place[0].lower()) if spots and place else None
            if those:  # an object, see somebody and near_to
                break
    return None


def by_the_ground(plan, area, words, hit):
    """What shall be by the path or in the water, or None if the area has no such ground"""
    inside, named = hit.re is onground.IN, hit["how"].lower()
    spots = onground.within(plan, area, hit) if inside else onground.beside(plan, area, hit)
    spots = spots if onground.ALONG.search(words) else onground.together(spots)  # lanterns go on along the path, and three barrels stand together
    if inside and hit["road"] and not spots:  # a pass without a road, or a street of stone
        return by_the_ground(plan, area, words, onground.BY.search("by the road")) if onground.beside(plan, area, onground.BY.search("by the road")) else None
    if inside and not spots and (spots := onground.beside(plan, area, onground.BY.search(re.sub(r"^.*?\b(?=(?:the|its)\b(?! (?:middle|cent)))", "by ", named)))):
        said = put_there(plan, area, words, hit, spots, f"at the shore, in {plan.shown(area)}", "at the shore")
        return said and [*said, f"NOT {named}: the water here is too deep to stand in"]
    told = put_there(plan, area, words, hit, spots, f"{named}, in {plan.shown(area)}", named) if spots else None
    if told and inside and hit["road"]:
        across(plan, area)
    return told


def across(plan, area):
    """What was put on the road as the last one lies across it, so that nobody gets by"""
    root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
    last = root["Placeable List"][-1]
    looks = next((way for spot, way in onground.on_the_road(plan, area).items() if math.dist(spot, spot_of(last)[:2]) < 4), None)
    if looks is not None:
        last["Bearing"] = gff.Float(math.radians(looks))
        plan.drv.check.kept[f"{area}.git"] = packed(root, kind)


def put_there(plan, area, words, hit, spots, where, there):
    """One thing of these words at each of the spots -> [what is told], or None. hit: the words for where"""
    bare = " ".join(f"{words[:hit.start()]} {words[hit.end():]}".split())
    recipe, asks, lost = interiors.wished(bare, plan.blueprints("placeable"))
    if recipe or not asks or madeof.left_over(bare):
        return None
    out, left, done = [], [role for role, many, _ in asks for _ in range(many)], set()
    for x, y in spots:
        if not left:
            break
        before = plan.drv.check.kept[f"{area}.git"]
        with contextlib.suppress(ValueError):  # there is no room
            into_room(plan, area, bare, f"{x}, {y}", False, None, [(left[0], 1, "")], [])
            new = load_gff(plan.drv.check.kept[f"{area}.git"])[0]["Placeable List"][len(load_gff(before)[0].get("Placeable List") or ()):]
            if not new or min(math.dist(spot_of(one)[:2], (x, y)) for one in new) > 4:  # it stands somewhere else
                plan.drv.check.kept[f"{area}.git"] = before
                continue
            done.add(left[0])
            out.append(f"{left.pop(0).partition('=')[0]} near {x:g}, {y:g}")
    if not out:
        return None
    return [f"OK, saved: {where}: {'; '.join(out)}", *([f"NO ROOM was left {there} for {', '.join(placed.counted(role, many, role in done) for role, many in collections.Counter(left).items())}"] if left else []),
            *([f"Not understood: {'; '.join(lost)}"] if lost else [])]


STAGE = re.compile(r"\W*(?:(?:an?|the|one)\s+)?(?:(?!(?:chairs?|benches|seats)\b)[\w-]+\s+){0,2}stages?\s*(?:$|[,.;]|\b(?:with|for|of|on|in|at|where)\b)", re.I)  # its room has seats for a hundred, and they stood on the village green


def fire_as(words, house):
    """"A big fire" is a fireplace in a house, and a campfire outside and in a cave, as in a new area"""
    return re.sub(rooms.A_FIRE.pattern, "a fireplace" if house else "a campfire", words, flags=re.I)


AT_SPOT = re.compile(r"\s*(?P<what>[^\n;]+?)\s+at\s+\(?(?P<spot>\d+(?:\.\d+)?\s*,\s*\d+(?:\.\d+)?)\)?(?:\s*m(?:eters)?)?\s*(?:[\n;,.]+|\band\b|$)", re.I)


def at_spots(words):
    """[(what, "x, y")] of "a well at 20, 20" and "a campfire at 30, 20" in one call, [] if anything else is in it. The 20 before "a campfire" in the next line made twenty of them"""
    found = [*AT_SPOT.finditer(words)]
    return [(hit["what"], hit["spot"]) for hit in found] if "".join(hit[0] for hit in found) == words else []


def fitted_out(plan, area, words, where="", anew=False):
    """Furniture into a room that is there already, see interiors.wished. where: a room, see room_called, or several, "each cell", and how it lies there: "along the walls". anew: what stands in it goes
    first, if it has no script, no conversation and nothing in it -> [what is told]"""
    if not where and (spots := at_spots(words)):
        return [line for n, (what, spot) in enumerate(spots) for line in fitted_out(plan, area, what, spot, anew and not n)]
    if water := flooding.asked(plan, area, words, where):
        return water
    if not anew and (said := wrecks.wrecked(plan, area, words, where)) is not None:
        return said
    ground = where if onground.BY.fullmatch(str(where)) or onground.IN.fullmatch(str(where)) else f"in {where}" if where and onground.IN.fullmatch(f"in {where}") else ""  # "in the river" may come as the room "the river"
    if (not where or ground) and not anew and (said := strung(plan, area, f"{words} {ground}".strip())):
        return said
    if where and not ground and not anew and (fire := ablaze.lit(plan, area, words, where)) is not None:
        return fire
    said_so, him, who = somebody(plan, area, words)
    if not him and where and NEXT_TO.match(str(where)):  # furnish(what="a painting", where="behind the judge")
        said_so, him, who = somebody(plan, area, f"{words} {where}")
        where = "" if him else where
    came = [] if him or anew else brought_first(plan, area, words, where)
    if came:  # it stands there now
        return came + fitted_out(plan, area, NEXT_TO.sub(lambda hit: re.sub(r"\san?(?=\s)", " the", hit[0], count=1, flags=re.I), words, count=1), where)
    unknown = "" if him else words
    if him:
        words = said_so
    if not where and len(those := in_rooms(words, plan.room_meant(area), len(plan.in_order(area, plan.indoors(area), False)) > 1)) > 1:
        return [line for what, room in those for line in fitted_out(plan, area, what, room, anew)]
    words, where = those[0] if not where and those else (words, where)
    ground = plan.land(area).set
    if not ground.interior and STAGE.match(words):
        raise ValueError(f"A stage is a thing out here: make_thing(what=\"{words}\", area=...) builds one, and benches before it come with furnish(what=\"benches\"). Nothing was changed.")
    words = fire_as(words, ground.interior and not rooms.NATURAL.search(ground.title))
    recipe, asks, lost = interiors.wished(words, plan.blueprints("placeable"))
    if not recipe and not asks and (name := roomsense.name_in(words)) and where and (n := plan.room_called(area, where)[0]):  # nobody knows what stands in "the hall of the chief", but one of the rooms may be it
        plan.name_room(area, n, name)
        return [f"Room {n} is called {name!r} now, so whoever is wanted \"in the {name}\" gets there. Say what shall stand in it, such as \"a throne and two braziers\", or what kind of room it is"]
    if not recipe and not asks and interiors.FENCED.search(words):  # the game has none, or it goes around something
        raise ValueError(f"The game has no such piece. make_thing(what=\"{words}\", area=\"{plan.shown(area)}\") makes it, also all around a place, with a gap to come in. Nothing was changed.")
    if not recipe and not asks and (own := madeof.left_over(words)):
        raise ValueError(f"The game has none that is made of this. make_thing(what=\"{own[0][1]}\", area=\"{plan.shown(area)}\") makes it. Or say it without what it is made of, and the game's own one stands there. Nothing was changed.")
    if not recipe and not asks:
        raise ValueError(f"No furniture and no kind of room is known in {words!r}. Say it such as \"a kitchen\", \"two bookcases and a desk in the corner\". Names in the palette work, too: find_blueprints. "
                         f"make_thing makes what nobody has. Nothing was changed.")
    where, part = part_of_room(str(where or ""))
    asks = [(role, many, its or part) for role, many, its in asks]
    said, those = roomsense.numbered(f"in {roomsense.spelled_out(where)}", plan.room_meant(area))
    several = [words for words, its in those.items() if not its] or roomsense.numbers(said[3:])  # of one that isn't there it is told
    if len(several) < 2:
        try:
            return into_room(plan, area, words, str(several[0]) if several and not isinstance(several[0], int) else where, anew, recipe, asks, lost, him, who) + nowhere(unknown, asks if not recipe else ())
        except ValueError as full:  # nobody named a room, and all its walls are taken: the next one may have a wall for the map
            if where or him or anew or recipe or not ground.interior or not asks or "No room is left" not in str(full) or any(role not in interiors.HANGING or its.startswith(("above ", "behind ")) for role, _, its in asks):
                raise
            for n in plan.rooms_in(area):
                try:
                    return [*into_room(plan, area, words, str(n), anew, recipe, asks, lost), "The largest room has no wall left for it, so it hangs in this one"]
                except ValueError:
                    continue
            raise
    out, full = [], []
    for n in several:
        its = [(role, roomsense.shares(many, several, "+" not in said)[n], part) for role, many, part in asks]
        try:
            out += into_room(plan, area, words, str(n), anew, recipe, its, lost)
        except ValueError as err:  # one room is too small: the others get theirs
            full.append(str(err))
    if not out:
        raise ValueError(full[0])
    return out + full


def astray(role, its, far, who=""):
    """What is said of something that hangs as near as the walls allow, and that isn't where it was wanted"""
    relation, _, other = its.partition(" ")
    return f"NOT as said: the wall has no room right {relation} {who if other == furniture.SOMEBODY else f'the {other}'}, so the {role} hangs {max(far, 1):.0f} m {'to the side' if far < 9 and relation == 'behind' and other != furniture.SOMEBODY else 'from there'}"


def barred(made):
    """Where nobody gets to any more in a room that is so full -> [a line]"""
    if made.cut:
        return [f"NO WAY that is broad enough is left to {' and '.join(f'the {thing.role.partition("=")[0]} at {thing.x:.1f}, {thing.y:.1f}' for thing in made.cut[:3])}{f' and {len(made.cut) - 3} more' if len(made.cut) > 3 else ''}. Fewer things, or another room, leave one"]
    return [f"NO WAY of 1 m is left past the {' and the '.join(dict.fromkeys(role.partition('=')[0] for role in made.tight))}: a part of the room is cut off. Fewer of them, or another room, leave one"] if made.tight else []


BROUGHT = {}  # {(area, the words, where, who): Brought} of what an agent has asked for while this server runs. In the module itself nothing is noted
MANY = 400  # of them are kept
ONE_MORE = re.compile(r"\b(?:another|more|again|additional|extra|further|second|third|fourth|fifth)\b", re.I)


class Brought(NamedTuple):
    """What the same words have brought before"""
    n: int  # the number of the room
    tiles: frozenset
    things: list  # the Things that came
    after: collections.Counter  # {blueprint: how many of it stood in the room then}
    plan: weakref.ref  # by which call: two chairs that are asked for in one are two


def said_before(plan, key, there, asks):
    """Whether these words came before, from an agent that says them twice -> (Brought, [(role, how many, where)] that are gone since), or None if nothing of it stands there: it was only shown, or undone"""
    before = BROUGHT.get(key)
    if not before or before.plan() is plan or ONE_MORE.search(f"{key[1]} {key[2]}") or os.environ.get("AURORA_HAND") == "1":  # who presses twice with their own hand wants two
        return None
    now = collections.Counter(thing.piece.code for thing in there if (int(thing.x // TILE), int(thing.y // TILE)) in before.tiles)
    came = collections.Counter(thing.piece.code for thing in before.things)
    gone = {code: min(many, before.after[code] - now[code]) for code, many in came.items() if now[code] < before.after[code]}
    if sum(gone.values()) >= sum(came.values()):
        return None
    role_of, lost = {thing.piece.code: thing.role for thing in before.things}, collections.Counter()
    for code, many in gone.items():
        lost[role_of[code]] += many
    left = [thing for n, thing in enumerate(before.things) if sum(one.piece.code == thing.piece.code for one in before.things[:n]) < came[thing.piece.code] - gone.get(thing.piece.code, 0)]
    return before._replace(things=left), [(role, many, next((its for one, _, its in asks if one == role), "")) for role, many in lost.items()]


def brought_first(plan, area, words, where):
    """ "Six statues around a well", and there is no well: the well first, if the palette has one -> [what is told], or [] """
    hit = NEXT_TO.search(words)
    who = re.match(r"an?\s+[\w'’-]+(?:\s+[\w'’-]+)?", hit["who"], re.I) if hit and re.search(r"[a-z]", words[:hit.start()], re.I) else None
    if not who or furniture.spans(who[0].lower()):  # of furniture into_room knows by itself what is missing
        return []
    asks = interiors.wished(who[0], plan.blueprints("placeable"))[1]
    return into_room(plan, area, who[0], where, False, None, asks, []) if len(asks) == 1 and "=" in asks[0][0] else []


def not_there_yet(words, role):
    """Whether the words speak of one that nobody has seen: "six chairs around a big table", and not "around the table" """
    return role in furniture.CALLED and bool(re.search(rf"\b(?:beside|next to|around|round|near|before|in front of)\s+an?\s+(?:[\w'’-]+\s+){{0,2}}?(?:{furniture.CALLED[role]})\b", words, re.I))


def into_room(plan, area, words, where, anew, recipe, asks, lost, him=None, who=""):
    """One room of those above. It gets the name in these words if it has none, or if all in it is new"""
    kept = plan.drv.check.kept
    store, goal, name = furniture.Store(plan.haks(), kept), plan.land(area), plan.shown(area)
    n, tiles, near = plan.room_called(area, where, recipe, anew, () if where or recipe or him else interiors.rooms_for(asks)[1])
    there = placed.standing(kept[f"{area}.git"], walk.Walk(kept[f"{area}.are"], goal.set, plan.haks()), store)[0]
    inside = lambda x, y, tiles: (int(x // TILE), int(y // TILE)) in tiles
    key = area, " ".join(words.lower().split()), " ".join(str(where).lower().split()), who
    known = None if anew or any(role in interiors.HANGING and " " in its for role, _, its in asks) else said_before(plan, key, there, asks)  # what hangs behind something is looked for there anyway
    if known:
        (n, tiles, had, *_), asks = known
        if not asks:
            return [f"OK, nothing to do: these words brought {placed.in_words(had)} to {f'room {n} of ' if n else ''}{name} before, {', '.join(f'{thing.role} at {thing.x:.1f}, {thing.y:.1f}' for thing in had[:4])}. "
                    f"Nothing was changed. Once more? Say \"another\" or \"two more\""]
        recipe = None  # only what is gone comes again
    if not goal.set.interior:  # nobody puts vases on a lawn
        asks = [("flower bed" if role == "flowers" and not its else role, many, its) for role, many, its in asks]
        # nor does a torch hang in the air: out here it has a post of its own
        asks = [("standing torch" if role == "torch" and not its.startswith(("behind", "above", "wall")) else role, many, its) for role, many, its in asks]
    along = []
    if not where and not recipe and asks and all(role in interiors.ON_TOP for role, many, _ in asks if many):  # food, wine and candles stand on a table, wherever it is
        tables = [thing for thing in there if thing.piece.top and not thing.up and thing.role in interiors.TOPS]
        if tables and not any(inside(thing.x, thing.y, tiles) for thing in tables):
            n, tiles, _ = plan.room_called(area, f"{tables[-1].x}, {tables[-1].y}")
        elif not tables:
            asks, along = [("table", 1, ""), *asks], ["No table was there, so one came along"]
    if him and not where:
        n, tiles, _ = plan.room_called(area, f"{him.x}, {him.y}")
        near = None  # what is asked for has a place already: next to them
    lacks = {its.partition(" ")[2] for role, many, its in asks if many and (role in interiors.HANGING and its.startswith(("above ", "behind ")) or its.startswith(("beside ", "before ", "around ")) and not_there_yet(words, its.partition(" ")[2]))} - {furniture.SOMEBODY, *(role for role, many, _ in asks if many)}
    for role in sorted(role for role in lacks if not any(interiors.near_it(thing, [("", 1, f"above {role}")]) for thing in there)):  # a picture above the fireplace needs one
        asks, along = [(role, 1, ""), *asks], [*along, f"No {role} was there, so one came along"]
    out, those = along, [thing for thing in there if not recipe and interiors.near_it(thing, asks)]
    if those and not any(inside(thing.x, thing.y, tiles) for thing in those):  # "two statues beside the throne": in the room where the throne is, whatever number was given
        n, tiles, near = plan.room_called(area, f"{those[0].x}, {those[0].y}")
        out += [f"In room {n}, for there is the {those[0].role}"] * bool(where)
    if anew:
        root, kind = load_gff(kept[f"{area}.git"])
        its = lambda one: inside(float(one["X"]), float(one["Y"]), tiles)
        stay = [one for one in root.get("Placeable List", ()) if not its(one) or fixed.is_so(one) or not placed.plain(one, store)]
        held = [str(one.get("Tag", "")) for one in stay if its(one) and fixed.is_so(one)]
        left = sum(map(its, stay)) - len(held)
        gone = len(root.get("Placeable List", ())) - len(stay)
        out += [f"{gone} thing{' that stood there is' if gone == 1 else 's that stood there are'} gone" +
                (f", {left} stay{'s' * (left == 1)}: a script, a conversation or something in {'it' if left == 1 else 'them'}" if left else "")] * bool(gone or left)
        out += [f"Fixed in place, so {'it stays' if len(held) == 1 else 'they stay'}: {', '.join(held)}"] * bool(held)
        root["Placeable List"] = gff.List(stay)
        plan.kept(f"{area}.git", root, kind)
        if goal.set.interior and n:
            plan.bared(area, goal, tiles)
    doors = [spot_of(door)[:2] for door in load_gff(kept[f"{area}.git"])[0].get("Door List", [])]
    those = statuary.shown(words)
    ground = walk.Walk(kept[f"{area}.are"], goal.set, plan.haks())
    there, busy = placed.standing(kept[f"{area}.git"], ground, store)
    names = None if goal.set.interior or recipe else openair.names_in(load_gff(kept[f"{area}.git"])[0])
    made, those = statuary.fitting(asks, those, plan.blueprints("placeable") if those else (), lambda some: interiors.furnish(
        ground, tiles, doors, words, name, "", store, near, asks=some, recipe=recipe or False, there=there, busy=busy, at=None if recipe else near, names=names, him=him))
    if not made:
        raise ValueError(f"There is too little open floor {f'in room {n}' if n else 'around that spot'} of {name}. Nothing was changed.")
    told, there_already = with_names(those, made)
    if there_already:
        kept[f"{area}.git"] = placed.renamed(kept[f"{area}.git"], there_already)
    if not made.new:
        if there_already:
            return [f"OK, saved: what was in {name} already has its name now: {', '.join(there_already.values())}"]
        its = [thing for thing in there if made.room.cell(thing.x, thing.y) in made.room.high and thing.role in {role for role, *_ in made.missing}]
        if have := made.had or not him and not ONE_MORE.search(words) and {role for role, *_ in made.missing} <= {thing.role for thing in its} and its:  # four chairs are no table
            return [f"OK, nothing to do: room {n} of {name} has that already, {', '.join(f'{thing.role} at {thing.x:.1f}, {thing.y:.1f}' for thing in have[:4])}. Nothing was changed; anew=true furnishes it afresh.",
                    *(astray(role, its, far, who) for role, its, far in made.strayed)]
        raise ValueError(f"No room is left in room {n} of {name} for {', '.join(f"{role.partition('=')[0]} {its.replace(furniture.SOMEBODY, who) if him else ''}".strip() for role, _, its in made.missing) or words}, for the ways to the doors, an altar and a throne stay free. Take another room, or anew=true: it takes away ALL that stands there. Nothing was changed.{''.join(f' {one}.' for one in statuary.too_large(those, made.missing, store))}")
    plan.layouts[area, n] = made
    kept[f"{area}.git"] = placed.written(kept[f"{area}.git"], told, store, made.gone)
    after = placed.standing(kept[f"{area}.git"], ground, store)[0]
    BROUGHT.pop(key, None)
    BROUGHT[key] = Brought(n, frozenset(tiles), (had if known else []) + made.new, collections.Counter(thing.piece.code for thing in after if inside(thing.x, thing.y, tiles)), weakref.ref(plan))
    for old in list(BROUGHT)[:-MANY]:
        del BROUGHT[old]
    if recipe and n and (called := roomsense.name_in(words)) and (anew or n not in getattr(plan.as_told(area), "names", {})):
        plan.name_room(area, n, called)
    middle = tuple((sum(v) / len(tiles) + 0.5) * TILE for v in zip(*tiles))
    out.insert(0, f"OK, saved: {f'room {n} of ' if n else ''}{name}, middle at x {middle[0]:.0f}, y {middle[1]:.0f}, has {'now' if anew else 'more'}, {made.style}: {placed.in_words(made.new)}. Spots: {placed.spots(made)}")
    if near and not recipe and not any(its.startswith("around ") for *_, its in asks) and (far := min(math.dist((thing.x, thing.y), near) for thing in made.new)) > 2.5:
        out.append(f"NO ROOM right at {near[0]:g}, {near[1]:g}: it stands {far:.0f} m from there")
    for role, many, its in asks:  # "two bookcases behind the desk", and there is no desk
        relation, _, other = its.partition(" ")
        if many and relation in ("beside", "before", "behind", "above", "around") and other != furniture.SOMEBODY and not any(interiors.near_it(thing, [("", 1, its)]) for thing in made.things):
            out.append(f"NOT as said: no {other} is there, so {placed.counted(role, many)} {relation} it was not possible. It stands where there was room")
    for role, its, far in made.strayed:
        out.append(astray(role, its, far, who))
    out += madeof.not_so(words, [thing.piece.code for thing in made.new])
    out += barred(made) + statuary.told(those, name, told, made.missing, store)
    if made.gone:
        out.append(f"Made way for it: {placed.in_words(made.gone)}")
    if made.missing:
        out.append(f"NO ROOM was left for {placed.left_over(made, lambda its: its.replace(furniture.SOMEBODY, who) if him else '')}")
    if lost:
        out.append(f"Not understood: {'; '.join(lost)}. find_blueprints looks in the palette, make_thing makes what nobody has")
    return out
