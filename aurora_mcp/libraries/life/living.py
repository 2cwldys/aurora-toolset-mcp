"""Brings an area to life: people get the places that belong to them (company.py) and do what was said or what their trade does (doing.py). All of it is written into the files of the area at
once: variables, scripts, waypoints, seats. And doors that lead nowhere are locked and say so, until they are linked.
Part of the library "life" (company, doing, living, scripts), which needs the library of rooms (furniture, interiors). The engine doesn't know it: it registers itself at the end of this file."""
import collections
import functools
import math
import re
from typing import NamedTuple

from nwn import gff

import cages
import company
import demands
import doing
import furniture
import palette
import parcel
import placed
import plans
import reacting
import riding
import roomsense
import scenes
import speaking
import jobs
import walk
import whereto
import whole
import wiring
from jobs import full_names, names_of, spot_of
from module_check import load_gff, packed, variables_of, with_variables
from shelf import Hook, Wish, own_face
from terrain import TILE, found_file

SEAT, SPOT = "au_seat", "au_spot"  # how the tags of seats and spots begin that were made here
SIT = "x2_plc_used_sit"  # the game's own script for a player who clicks on a chair
BARRED = "Barred from the other side."
USUAL = "as usual"  # the title of a wish that says nothing about what they do
PLAYERS = "players"  # the title of a wish that players can sit on the chairs, too
MOST_SEATS = 60  # of a room that players can use, too: each thing that isn't static costs the game a little
MANNERED = r"\b(?:nobles?\w*|lords?|lad(?:y|ies)|courtiers?|dukes?|duchess\w*|barons?|baroness\w*|counts?|countess\w*|advis[oe]rs?|ministers?|ambassadors?|royal|king'?s|queen'?s)\b"


class Part(NamedTuple):
    """One line of the wish, understood"""
    wish: Wish
    rest: str
    does: doing.Doing
    trade: str
    title: str


# ---- the fields of a file --------------------------------------------------------------------------
def stood(entry, x, y, z, turn):
    """Puts somebody or a waypoint there, turned so many degrees counterclockwise from north"""
    for name, value in zip(("XPosition", "YPosition", "ZPosition", "XOrientation", "YOrientation"), (x, y, z, -math.sin(math.radians(turn)), math.cos(math.radians(turn)))):
        entry[name] = gff.Float(value)
    return entry


def lifted(entry, up):
    """Draws somebody so many meters above the ground on which the game keeps everybody: on a stage. au_life.nss and au_react.nss read AU_HIGH, too. What somebody else moved them by stays, if they were on none"""
    had = float(variables_of(entry).get("AU_HIGH", 0) or 0)
    if not up and not had:
        return
    look = scenes.adjusted(entry)
    x, y, z = look.get("off", (0, 0, 0))
    tilt, off, times = look.get("tilt", (0, 0, 0)), (x, y, round(z - had + up, 3)), look.get("scale", (1,))[0]
    entry.pop("VisTransformList", None)
    if any((*tilt, *off)) or times != 1:
        entry["VisTransformList"] = scenes.sized(tilt, off, times)
    with_variables(entry, {"AU_HIGH": float(up)} if up else {}, lambda name: name == "AU_HIGH")


def looks(entry):
    """How somebody is turned now, as stood() takes it"""
    return round(math.degrees(math.atan2(-float(entry.get("XOrientation", 0)), float(entry.get("YOrientation", 1)))) % 360, 1)


def waypoint(tag, x, y, z, turn, variables, name=""):
    entry = gff.Struct(5, Appearance=gff.Byte(1), LinkedTo=gff.CExoString(""), TemplateResRef=gff.ResRef("nw_waypoint001"), Tag=gff.CExoString(tag), LocalizedName=whole.words(name or tag), Description=whole.words(),
                       HasMapNote=gff.Byte(0), MapNote=whole.words(), MapNoteEnabled=gff.Byte(0))
    with_variables(entry, variables | {"AU_MADE": 1})
    return stood(entry, x, y, z, turn)


def can_be_sat_on(entry):
    """A chair that its sitter and a click of a player can use"""
    entry["Static"], entry["Useable"] = gff.Byte(0), gff.Byte(1)
    if not str(entry.get("OnUsed") or ""):
        entry["OnUsed"] = gff.ResRef(SIT)


def unseen_seat(tag, seat, z, haks):
    """An invisible thing on a bench, for the game lets only one sit on each thing"""
    entry = gff.Struct(9, **load_gff(found_file("plc_invisobj.utp", haks)[0])[0])
    entry["Tag"], entry["LocName"], entry["TemplateResRef"], entry["Plot"] = gff.CExoString(tag), whole.words("Seat"), gff.ResRef("plc_invisobj"), gff.Byte(1)
    entry["X"], entry["Y"], entry["Z"], entry["Bearing"] = (gff.Float(value) for value in (seat.x, seat.y, z, math.radians((seat.turn + 180) % 360)))
    can_be_sat_on(entry)
    return entry


# ---- which room ---------------------------------------------------------------------------------------
def roles_for(part, act):
    """The furniture that this one needs, the best first"""
    if act and (act.what or act.stations):
        named = lambda words: company.SAME.get(re.sub(r"(?<=[^s])s$", "", words)) or next(((role,) for role, known in furniture.CALLED.items() if re.fullmatch(known, words)), ())
        alike = lambda said: named(said) or named(said.partition(" ")[2])  # the main throne is a throne, as in company.without_its_first_word
        return tuple(role for said in ((act.what,) if act.what else act.stations) for role in alike(said))
    do = act.do if act else ""
    if do == "sleep" and not act.dead:
        return company.NIGHTLY["sleep"]
    if part.trade in ("ruler", "consort"):
        return ("throne", "armchair")
    if do == "sit":
        return ("long table", "round table", "table", "bench", "pew", "chair", "couch")
    return company.AT.get(part.trade, ())


def middle(ground, land):
    """Where a village comes together, if nothing is said, or None if nobody can stand there"""
    try:
        return ground.look_out(*(side * TILE / 2 for side in land.size), None)[:2]
    except ValueError:
        return None


def buildings(plan, area, acts, doors):
    """-> [(the word for it, x, y, meters wide)] of the buildings outdoors that somebody shall be at: a well or an inn can be a part of the ground there, and no object. What has a door counts as its door"""
    rows, out = [(one["name"], one["covers"]) for one in plan.standing(area)] + [("Bridge", tiles) for tiles in plan.bridges(area)], []
    for word in dict.fromkeys(doing.shorter(word) for act in acts if act for word in (act.what, act.to, *act.stations) if word):
        for _, covers in rows if re.fullmatch(doing.VILLAGE, word) else plan.called_so(area, word, rows):
            its = [door[:2] for door in doors if (int(door[0] // TILE), int(door[1] // TILE)) in {tuple(tile) for tile in covers}]
            out.append((word, *(its[0] if its else ((sum(v) / len(covers) + 0.5) * TILE for v in zip(*covers))), 3.0))
        if whereto.IS_GREEN.fullmatch(word) and (green := plan.green(area)):
            out.append((word, *green, 3.0))
    return out


def rooms_said(part, act, every):
    """The numbers of the rooms that the user named for this one: those of what they do, "sleeps in room 3", before those of the whole sentence. A patrol begins in its first one.
    every: {number: anything} of the rooms there are"""
    own = [n for words in ((act.what, *act.stations[:1]) if act else ()) for n in roomsense.numbers(words)]
    return [n for n in own or part.wish.rooms if n in every]


def its_shore(plan, area, acts):
    """Where land and water meet, as they mean it: "by the river" is no edge of the lake that lies in the same area"""
    river = next((words for act in acts if act for words in (act.what, *act.stations) if doing.RIVER.match(words)), "")
    return plan.shore(area, river) if river else plan.shore(area)


def at_shore(plan, area, ground, act=None):
    """[the shore nearest to the middle where somebody can stand]: at a steep bank, or under a pier, nobody can"""
    shore = its_shore(plan, area, (act,))
    return [spot for spot in shore if ground is not None and any(ground.free(spot[0] + a, spot[1] + b) for a in range(-4, 5, 2) for b in range(-4, 5, 2))][:1] or shore[:1]


def at_trees(plan, area, ground):
    """[the spot at the edge of the trees nearest to the middle where somebody can stand]"""
    return [spot for spot in plan.woods(area) if ground is None or ground.free(*spot)][:1]


def with_others(out, parts, acts):
    """Who plays beside the soldiers is where they are, and not in a tent of their own. So is who talks to them"""
    for n, act in enumerate(acts):
        whom = act and (act.what or (act.to if act.do == "talk" else ""))
        if whom and not parts[n].wish.spots and (other := next((m for m, part in enumerate(parts) if m != n and company.is_called(whom, part.title)), None)) is not None:
            out[n] = out[other]
    return out


def where(plan, area, ground, parts, acts, things, gate=None, known=()):
    """The tiles for each of them: [(tiles, a spot near which it is or None)]. gate: see company.way_in, known: buildings(). Inside it is the room that has what they need, first of all the one that suits most of them"""
    goal, named = plan.land(area), company.there(plan.drv.check.kept[f"{area}.git"], ground, furniture.Store(plan.haks(), plan.drv.check.kept))[2] + [one[:3] for one in known]
    acts, rooms = [cages.its_water(act, [name for name, *_ in named]) for act in acts], plan.rooms_in(area, things) if goal.set.interior else {}
    if every := {n: tiles for n, (tiles, _) in rooms.items()}:
        at = lambda x, y: next((n for n, tiles in every.items() if (int(x // TILE), int(y // TILE)) in tiles), None)
        they = collections.Counter(at(*spot_of(one)) for one in load_gff(plan.drv.check.kept[f"{area}.git"])[0].get("Creature List", ()))  # who is there already
        seen = {n: collections.Counter(thing.role for thing in things if (int(thing.x // TILE), int(thing.y // TILE)) in tiles) for n, tiles in every.items()}

        def laid(n, wanted):
            """Whether seats stand at such a table there: the small ones at the wall of a store have none"""
            here = [thing for thing in things if (int(thing.x // TILE), int(thing.y // TILE)) in every[n]]
            return any(math.dist((one.x, one.y), (seat.x, seat.y)) < max(one.piece.wide, one.piece.deep) / 2 + 1.5 for one in here if one.role in wanted for seat in here if seat.role in (*furniture.SEATS, "pew"))

        def worth(n, part, act):
            wanted, called = roles_for(part, act), act.what if act and not re.fullmatch(rf"{company.DOOR}|{doing.ROOMS}", act.what) else ""
            called = called or (act.to if act and act.do == "guard" else "")  # "guard the pearl": no furniture is called so, and it lies in one of the rooms all the same
            best = next((3 - 0.3 * k for k, role in enumerate(wanted) if seen[n][role]), 0) + (act is not None and act.do == "sit" and laid(n, wanted)) + (part.trade not in company.AT and they[n] > 0 and they[n] == max(they.values()))  # servants and guests come to the king, not to the table in the kitchen
            return best + 3 * any((whereto.fits(called, name) or " " in called and whereto.fits(called.partition(" ")[2], name)) and (int(x // TILE), int(y // TILE)) in every[n] for name, x, y in named if called)
        free = [(part, act) for part, act in zip(parts, acts) if not rooms_said(part, act, every)] or list(zip(parts, acts))  # a cook in the kitchen is no reason for a merchant to stand there, too
        its_name = {word for word in re.findall(r"[a-z]{4,}", plan.shown(area).lower())} - {"hall", "room", "rooms", "chamber", "house", "entrance", "large", "small"}  # the theater of a theater is what it is for, and not its entrance hall
        called = getattr(plan.drv.rooms.get(area), "names", None) or {}  # as it was told: a theater looks like a throne room
        suits = {n: 1.5 * bool(its_name & set(re.findall(r"[a-z]{4,}", f"{kind} {called.get(n, '')}".lower()))) for n, (_, kind) in rooms.items()}
        most = max(every, key=lambda n: (round(sum((worth(n, part, act) + suits[n]) * part.wish.many for part, act in free), 2), sum(seen[n].values()) > 0, len(every[n]), -n))
        out = []
        for part, act in zip(parts, acts):
            if said := rooms_said(part, act, every):
                out.append(set().union(*(every[n] for n in said)))
                continue
            spot = part.wish.spots[0] if part.wish.spots else None
            own = at(*spot[:2]) if spot else next((n for n, (_, kind) in rooms.items() if kind and re.search(rf"\b(?:in|at|inside|by|behind|around|from) the {re.escape(kind)}\b", part.wish.who.lower())), None)  # "a cook, busy in the kitchen"
            if own is None and act and re.fullmatch(r"exits?", act.what or ""):
                own = next((n for _, x, y, _ in known if (n := at(x, y)) is not None), None)
            if own is None and act and doing.shore(act.what, named):  # a lake in a cave
                own = next((n for x, y in its_shore(plan, area, (act,)) for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)) if (n := at(x + a, y + b)) is not None), None)
            better = max(every, key=lambda n: (worth(n, part, act), n == most, len(every[n])))
            out.append(every[own if own is not None else better if round(worth(better, part, act) - worth(most, part, act), 2) >= 0.9 else most])  # a fireplace beside the king is no stove
        return with_others(out, parts, acts)
    out, places = [], {n: tiles for n, (tiles, _) in plan.rooms_in(area, things).items()} if any(part.wish.rooms or act and any(roomsense.numbers(words) for words in (act.what, *act.stations)) for part, act in zip(parts, acts)) else {}
    for part, act in zip(parts, acts):  # outside: around what was named, or what they need
        if said := rooms_said(part, act, places):  # the smithy of a village: at its anvil
            its = set().union(*(places[n] for n in said))
            tools = [(thing.x, thing.y) for role in roles_for(part, act and act._replace(what="", stations=())) for thing in things if thing.role == role and (int(thing.x // TILE), int(thing.y // TILE)) in its]
            out.append(tools[0] if tools else frozenset(its))  # the end of a bridge and the camp behind it are two places, however near they are
            continue
        spots = [spot for words in (*(act.stations if act else ()), act.what if act else "", act.to if act else "") if words and not doing.shore(words, named) for name, *spot in named if whereto.fits(words, name)]
        if act and any(doing.shore(words, named) for words in (*act.stations, act.what)):
            spots += at_shore(plan, area, ground, act)  # who mends a net at the water has no use for the smith's anvil
        if act and any(doing.wooded(words, named) for words in (*act.stations, act.what)):
            spots += at_trees(plan, area, ground)
        if act and any(doing.by_a_road(words, named) for words in (*act.stations, act.what)):
            spots += [spot[:2] for spot in plan.roads(area)[0] if ground is None or ground.free(*spot[:2])][:1]
        roles = dict.fromkeys(roles_for(part, act) if not spots else ())
        spots += [(thing.x, thing.y) for role in roles for thing in things if thing.role == role][:3]
        if gate is not None and not spots and any(re.fullmatch(company.DOOR, words) and "door" not in words for words in (*(act.stations if act else ()), act.what if act else "")):
            spots = [gate[:2]]
        if not spots and any(re.search(company.DOOR, words) for words in (*(act.stations if act else ()), act.what if act else "")):
            spots = [door[1:] for door in named if door[1:] in [spot_of(one) for one in load_gff(plan.drv.check.kept[f"{area}.git"])[0].get("Door List", ())]][:1]
        if not spots and act and (re.fullmatch(doing.WATER, act.what or "") or act.do == "work" and not act.what and re.search(doing.AT_WATER, f"{part.title} {part.wish.who}", re.I)):
            spots = at_shore(plan, area, ground, act)
        spots = [*part.wish.spots, *spots] or [other for other in out if isinstance(other, tuple) and other[:2] != (gate or ())[:2]][:1] or [(thing.x, thing.y) for thing in things if thing.role in ("campfire", "fountain", "statue", "bench")][:1] or [plan.at_the_oasis(area, ground) or middle(ground, goal) or plan.entry(area)[1:3]]
        out.append(tuple(spots[0]) if len(spots) == 1 or not (act and act.stations) else tuple(map(tuple, spots)))
    out, tiles = with_others(out, parts, acts), []
    fixed = list(dict.fromkeys(spots for spots in out if isinstance(spots, frozenset)))
    for spots in out:
        if isinstance(spots, frozenset):
            tiles.append(spots)
            continue
        spots = spots if isinstance(spots[0], tuple) else (spots,)
        cols, rows = ([int(spot[i] // TILE) for spot in spots] for i in (0, 1))
        around = {(x, y) for x in range(min(cols) - 1, max(cols) + 2) for y in range(min(rows) - 1, max(rows) + 2) if goal.inside(x, y)}
        tiles.append(next((its for its in fixed if (cols[0], rows[0]) in its), None) or around.difference(*fixed))
    joined = []  # those whose parts overlap share one, so that nobody stands in somebody else
    for some in tiles:
        if some in fixed:
            continue
        near = [other for other in joined if other & some and len(other | some) <= 49]
        for other in near:
            joined.remove(other)
        joined.append(set().union(some, *near))
    return [some if some in fixed else next(whole_ for whole_ in joined if some <= whole_) for some in tiles]


def begins(plan, area):
    """-> (x, y, east, north): where players come into this area and how they look then, or None if nobody begins there"""
    if planned := getattr(plan, "starts", {}).get(area):  # its rooms are known only while it is planned
        return planned[1], planned[2], *planned[4:]
    if not (start := plan.start_in(area)):
        return None
    way = math.radians(start[2])
    return start[0], start[1], -math.sin(way), math.cos(way)


def a_bed_each(rooms, parts, acts, beds, every):
    """Whoever sleeps lies where a bed is free, for each room of an inn has one: five guests took the bed of one room, and four of them the ground beside it. beds: the free ones, every: the tiles of each room
    -> [(the number of a part, the tiles of a room, how many of them)]"""
    out, left = [], [*beds]
    for n, (part, act) in enumerate(zip(parts, acts)):
        many, mine = part.wish.many, {}
        if act and act.do == "sleep" and not act.dead and not part.wish.spots and not rooms_said(part, act, every) and (not act.what or company.is_bed(act.what)):
            lie = lambda tiles: [bed for bed in left if (int(bed.x // TILE), int(bed.y // TILE)) in tiles]
            for tiles in [rooms[n], *sorted(every.values(), key=lambda tiles: -len(lie(tiles)))]:
                if here := lie(tiles)[:many]:
                    left = [bed for bed in left if bed not in here]
                    mine[frozenset(tiles)], many = len(here), many - len(here)
        if many or not mine:  # all others are where they would have been
            mine[frozenset(rooms[n])] = mine.get(frozenset(rooms[n]), 0) + many
        out += [(n, tiles, some) for tiles, some in mine.items()]
    return out


def located(plan, area, parts, acts, apart=(), taken=()):
    """-> ([[company.Place]] for each of them, notes)"""
    kept, store = plan.drv.check.kept, furniture.Store(plan.haks(), plan.drv.check.kept)
    root = load_gff(kept[f"{area}.git"])[0]
    ground = walk.Walk(kept[f"{area}.are"], plan.tileset(area), plan.haks())
    doors = [spot_of(door) for door in root.get("Door List", ())]
    things = company.as_used(placed.standing(kept[f"{area}.git"], ground, store)[0])
    land = plan.land(area)
    start = None if land.set.interior else begins(plan, area)
    gate = start and company.way_in(start, doors, [side * TILE for side in land.size])
    leaves = [("exit", *spot_of(door), 3.0) for door in root.get("Door List", ()) if str(door.get("LinkedTo", ""))]
    known = leaves if land.set.interior else buildings(plan, area, acts, doors)  # inside, where a door leads to another area: "guards the exit"
    out, notes, rooms = [None] * len(parts), [], where(plan, area, ground, parts, acts, things, gate, known)
    halls = {}
    if any(roomsense.numbers(words) for act in acts if act for words in (act.what, act.to, *act.stations)):  # also rooms beyond the one they are in: a patrol goes there
        free = walk.Walk(kept[f"{area}.are"], plan.tileset(area), plan.haks(), kept[f"{area}.git"])
        halls = {n: (free.somewhere(1, walk.ROOM, tiles) or [roomsense.middle(tiles)])[0] for n, (tiles, _) in plan.rooms_in(area, things).items()}
    names = getattr(plan.as_told(area), "names", None) or {}
    in_rooms = [" ".join(names.get(n, "") for n in roomsense.numbers(act.what)) if act else "" for act in acts]
    acts = [act._replace(what="", how="") if act and roomsense.numbers(act.what) else act for act in acts]  # the room is known now, and all of it is theirs
    free = [thing for thing in things if company.is_bed(thing.role) and not any(math.dist((thing.x, thing.y), spot) < thing.piece.deep / 2 for spot in taken)]
    shares = a_bed_each(rooms, parts, acts, free, {n: tiles for n, (tiles, _) in plan.rooms_in(area, things).items()} if land.set.interior else {})
    for tiles in dict.fromkeys(tiles for _, tiles, _ in shares):
        those = [(n, many) for n, its, many in shares if its == tiles]
        crowd = []
        for n, many in those:
            part, act = parts[n], acts[n]
            talks = part.does.talks or act is not None and act.do == "talk"
            together = act is not None and act.do == "spar"  # two and two, near the first of these spots: in a row nobody saw who fought whom
            for spot in part.wish.spots[:1 if together else None] or (None,):
                crowd.append(company.Someone(part.trade, act, len(part.wish.spots) or many if together else 1 if part.wish.spots else many, part.title, part.does.huddle, talks, spot, sits_low(part, land.set.interior, in_rooms[n]), "" if act is None else errand(part), row=part.does.row, circle=part.does.circle, beast=doing.is_beast(part.wish.who), rides=riding.taken(part.wish.who)[1] is not None))
        found, said = company.places(ground, kept[f"{area}.git"], store, crowd, set(tiles), doors, None, apart, taken, land.set.interior, its_shore(plan, area, acts), gate, known, halls, plan.woods(area) if any(re.search(doing.WOODS, f"the {words}") for act in acts if act for words in (act.what, *act.stations)) else (), plan.roads(area) if any(doing.by_a_road(words, known) for act in acts if act for words in (act.what, *act.stations)) else ((), ()))
        notes += said
        for n, _ in those:
            some = 1 if acts[n] is not None and acts[n].do == "spar" else max(1, len(parts[n].wish.spots))
            out[n], found = [*(out[n] or ()), *(place for places in found[:some] for place in places)], found[some:]
    return out, notes


def errand(part):
    """Why somebody can't be put on a stage, from which nobody gets down: they have something to do elsewhere. "" if nothing speaks against it"""
    return part.wish.leaves or ("another place is theirs at night" if part.does.night else "")


def sits_low(part, inside, room=""):
    """Whether somebody sits on the ground if no seat is there: whoever begs or plays does it anywhere, whoever is locked up too, and outside everybody who is no lord. room: the name of the one that a number
    in their act stands for, "room 4" of "the first cell" """
    act = part.does.day or part.does.night
    return part.trade in ("beggar", "child", "prisoner", "drunk", "farmer") or bool(act and re.search(r"\b(?:cells?|cages?|dungeons?|pits?|caves?|sewers?|drains?)$", room or act.what or "", re.I)) or not inside and part.trade not in ("ruler", "consort") and not re.search(MANNERED, part.wish.who, re.I)


# ---- everybody -------------------------------------------------------------------------------------------
@functools.lru_cache(4096)
def title_of(data):
    return palette.spoken(load_gff(data)[0].get("Name"))


def titles(files):
    """{area: what it is called}"""
    return {name[:-4]: title_of(bytes(files[name])) or name[:-4] for name in sorted(files) if name.endswith(".are") and f"{name[:-4]}.git" in files}


def read(line, names, areas, here=()):
    """reacting.read, to which the other areas are known, too: "at night sleeps in the Old Mill". By day it is where somebody stands, which is no business of this: "Rolf works in the Old Mill" """
    line, horse = riding.apart(line)
    if horse:  # "a guard on a gray horse stands at the gate": the horse is no place to go to
        rest, *more = read(line, names, areas, here)
        return f"{rest} {horse}", *more
    if riding.left_outside(line):  # what they do is taken out of the sentence here, and make_person would put them on horses at the table
        rest, *more = reacting.read(line, names, here)
        return f"{rest} on foot", *more
    others = {doing.shorter(area.lower(), False) for area in areas} - {str(name).lower() for name in names}
    if not any(area in line.lower() for area in others):
        return reacting.read(line, names, here)
    out = reacting.read(line, [*names, *others], here)
    if (day := out[1].day) and day.what in others and not day.to and not day.stations:  # said without that name, "in the Rusty Inn" was a place of this area, for an inn is one
        return f"{out[0]} {day.how} the {day.what}".strip(), out[1]._replace(day=day._replace(how="", what="")), *out[2:]
    return reacting.read(line, names, here) if day and {day.what, day.to, *day.stations} & others or not out[1].night or out[1].night.what not in others else out


HEAD = re.compile(r"(?:an?|the|one|his|her|their|our|my)\s+(?:[a-z'-]+\s+){0,4}?(?P<noun>[a-z-]+)", re.I)
BY_WHAT = r"(?P<how>\b(?:beside|next\s+to|behind|before|in\s+front\s+of|near|by|with|to|at|around|facing)\s+)the\s+(?P<noun>[a-z-]+)(?![\w'’-])"


def by_name(wishes, names, areas, here):
    """These sentences with "beside Judge Harrow" where they say "beside the judge", if exactly one of the others is a judge, by the name or by what was said of them"""
    asked = {hit["noun"] for wish in wishes for hit in re.finditer(BY_WHAT, wish.who)} - {str(name).lower() for name in names}
    if len(wishes) < 2 or not asked:
        return wishes
    known = collections.defaultdict(list)  # {"judge": [the title of each]}
    for wish in wishes:
        first, *more = str(wish.title).split() or [""]
        said = HEAD.fullmatch(re.split(r"\s+(?:who|with|in|of|from|called|named)\b|,", re.sub(r"^[^:]{1,40}:\s*", "", read(wish.who, names, areas, here)[0]).strip())[0])
        for noun in {first.lower() if more and re.fullmatch(demands.OF_RANK, first) else "", said["noun"].lower() if said else ""} & asked:
            known[noun] += [wish.title] * wish.many
    one = {noun: titles[0] for noun, titles in known.items() if len(titles) == 1 and titles[0] and titles[0].lower() != noun and doing.trade_of(f"the {noun}") not in ("ruler", "consort")}  # a throne has rules of its own
    swap = lambda title: lambda hit: f"{hit['how']}{one[hit['noun']]}" if one.get(hit["noun"], title) != title else hit[0]
    return [wish._replace(who=re.sub(BY_WHAT, swap(wish.title), wish.who)) for wish in wishes] if one else wishes


def understood(wishes, names=(), ruled=False, here=(), areas=()):
    """-> [Part]. ruled: a king is there already, here: see doing.understood. areas: what the others are called"""
    out, wishes = [], by_name(wishes, names, areas, here)
    names = [*names, *(word for wish in wishes if len(wishes) > 1 for word in called_in(wish))]  # "a bard plays beside the soldiers", and all of them come with one call
    for wish in wishes:
        rest, does, reacts = read(wish.who, names, areas, here)
        if reacts.does and not (does.day and does.day.do):  # until responding.py knows whom to follow or where to lead
            does = does._replace(day=doing.Act("stand", "near", reacts.does[2]) if reacts.does[0] == "follow" else doing.Act("stand"))
        if wish.keeps:  # "Tobin sleeps in the hut at night" says nothing about his day
            does = does._replace(day=doing.Act(wish.keeps))
        trade = doing.trade_of(rest) or doing.trade_of(wish.title)
        if trade == "child" and does.day is not None and does.day.do == "play" and not re.search(doing.MUSIC, wish.who, re.I):  # who plays is no bard then
            does = does._replace(day=does.day._replace(do="cheer"))
        out.append((wish, rest, does, trade))
    ruled = ruled or sum(trade == "ruler" for *_, trade in out) > 1
    kings = [n for n, (_, rest, _, trade) in enumerate(out) if trade == "ruler" and doing.trade_of(rest, True) == "ruler"]
    done = []
    for n, (wish, rest, does, trade) in enumerate(out):
        if trade == "ruler" and ruled and n not in kings[:1]:
            trade = "consort" if doing.trade_of(rest, True) == "consort" or kings else trade
        usual, day = doing.usual(trade), does.day
        if usual and (day is None or not day.do or day.do in doing.BESIDES and usual.do == "sit" and not does.huddle):  # nothing was said, or only where, or only that they talk
            also = does.also if day is None or not day.do else tuple(dict.fromkeys((day.do, *does.also)))
            does = does._replace(day=(usual if day is None or wish.spots and usual.do == "sit" and not day.what else usual._replace(how=day.how, what=day.what, to=day.to)), also=also)
            if day is not None and day.what and usual.do == "sit" and (not sittable(day.what) or re.search(r"thrones?$", day.what) and day.how not in ("", "on", "in", "at")):  # beside the throne nobody sits
                does = does._replace(day=day._replace(do=day.do or "stand"))
            elif wish.spots and usual.do == "sit":
                does = does._replace(day=doing.Act("stand"))
        elif day is not None and not day.do:
            does = does._replace(day=day._replace(do="stand"))
        done.append(Part(wish, rest, does, trade, wish.title or rest))
    return done


def called_in(wish):
    """How others of the same call speak of them: "Dock Master" and "dock master", "two soldiers" and "the soldiers" """
    name = str(wish.title).lower().strip()
    return [name, f"{name}s"] if name and re.fullmatch(r"[\w' -]{3,40}", name) and not re.fullmatch(doing.ROOMS, name) else []


def sittable(words):
    said = re.sub(r"(?<=[^s])s$", "", words)
    return said in ("table", "bar", "head", "end", "fire", "fireplace") or bool(set(company.SAME.get(said, ())) & {*company.SOFT, *furniture.AT_IT}) or any(re.fullmatch(furniture.CALLED[role], words) for role in (*company.SOFT, *furniture.AT_IT) if role in furniture.CALLED)


def those_called(root, name, files=()):
    """The numbers in the Creature List of those who are called so: "the king", "the guards". files: of the module, and then "the baker" is also Berta, who was made as "Berta, a baker" """
    said, those = doing.shorter(name, False), root.get("Creature List", ())  # with its capitals: "the groom Tomas" is Tomas
    found = whereto.meant_by(said, [{str(entry.get("Tag", "")).lower(), str(entry.get("TemplateResRef", "")).lower(), *names_of(entry)} for entry in those])
    return found or (whereto.meant_by(said, [jobs.made_as(files, entry) for entry in those]) if files else [])


def known_in(files, area):
    """The names of what stands in an area"""
    return [name for name, *_ in names_in(load_gff(files[f"{area}.git"])[0])]


def spoken_of(line):
    """[what others in the same call may call them]: "guard" and "guards" for "two dwarf guards at the door", for beside the guards stands who comes with them, whoever is named first"""
    name, _, rest = line.partition(":") if re.match(r"\s*[\w' -]{2,40}:\s", line) else ("", "", line)
    first = re.split(rf"[,.;:\"“]|\b(?:{doing.WHERE}|who|that|with|and|for|to|from)\b", rest, maxsplit=1)[0].split()
    if len(first) > 2 and any(re.fullmatch(said, first[-1], re.I) for said in doing.VERBS.values()):  # "a priest stands under an arch": the priest
        first.pop()
    said = [name.strip()] if name.strip() else [first[-1]] if len(first) > 1 and first[-1].isalpha() and len(first[-1]) > 2 else []
    return [form.lower() for one in said for form in (one, furniture.one_of(one), f"{furniture.one_of(one)}s")]


STAYS = re.compile(r"[\s,]*\b(?:right |exactly |just )?(?:where (?:he|she|it|they) (?:is|are|stands?)(?: (?:right )?now)?|on the spot)\b(?!\s+\w)", re.I)  # "Ada sweeps where she stands": else a place is looked for that fits


def there_already(files, area, sentences, home=True):
    """[Wish] if each of these sentences is about somebody who stands in the area, and what they shall do: "the king sits on the throne". Else None. home: the wish is about this area, so whoever is a
    baker there is "the baker" whatever their name is. In another one only somebody who is called so"""
    root, out = load_gff(files[f"{area}.git"])[0], []
    names = [name for name, *_ in names_in(root)]
    for sentence in sentences:
        sentence, stays = STAYS.subn("", sentence)
        rest, does, reacts = read(sentence, names, [title for its, title in titles(files).items() if its != area])
        who = rest.strip(" .:")
        room = re.search(r"[\s,]*\b(?:of|in|into)\s+(rooms?\s+\d[\d+, and]*)$", who, re.I)  # "the king stands in the middle of room 2": without this a second king stood there
        who = who[:room.start()] if room else who
        if not (does.day or does.night or does.says or reacts) or not who or re.match(r"(?:an?|some|two|three|four|five|six|another|\d+)\b", who, re.I) or not (entries := those_called(root, who, files if home else ())):
            return None
        first = root["Creature List"][entries[0]]
        rounds = any(str(one.get("Tag", "")).startswith(f"WP_{first.get('Tag', '')}_") for one in root.get("WaypointList", ()))  # the game's own walk has no variable
        keeps = str(variables_of(first).get("AU_DO", "patrol" if rounds else "stand")) if does.night and not does.day else ""
        spots = tuple((*spot_of(entry), looks(entry)) for entry in (root["Creature List"][n] for n in entries)) if stays or keeps else ()
        out.append(Wish(sentence, "", len(entries), who, spots, tuple(entries), tuple(roomsense.numbers(room[1])) if room else (), keeps))
    return out or None


def names_in(root):
    return [(name, *spot_of(entry)) for key in ("Placeable List", "Creature List", "Door List", "StoreList", "WaypointList") for entry in root.get(key, ()) for name in dict.fromkeys((str(entry.get("Tag", "")), *names_of(entry))) if name]


def groups_of(spots, far=7.0):
    """{number of a spot: the number of its group}: those who are close enough to talk with each other. spots: {number: (area, x, y)}"""
    out = {}
    for n in spots:
        todo = [n] if n not in out else []
        for one in todo:  # it grows meanwhile
            out[one] = out.get(n, n)
            todo += [other for other in spots if other not in out and other not in todo and spots[other][0] == spots[one][0] and math.dist(spots[other][1:], spots[one][1:]) < far]
    return out


def chatty(part):
    """Whether somebody talks with those who are near, without being told what to say"""
    return part.does.talks or part.trade in doing.TALKERS and part.does.day is not None and part.does.day.do in ("sit", "stand", "dance", *doing.BESIDES)


def elsewhere(plan, area, act):
    """Another area that is meant with "in the inn" or by its name, or None"""
    if not act or not act.what or act.how not in ("in", "at", "inside", "outside") or roomsense.numbers(act.what):
        return None
    if named := next((other for other in plan.drv.areas() if other != area and doing.shorter(str(plan.shown(other)).lower(), False) == act.what), None):
        return named
    if not re.fullmatch(doing.FAR, act.what):
        return None
    words = re.sub(r"(?<=[^s])s$", "", act.what)
    hits = [other for other in plan.drv.areas() if other != area and re.search(rf"\b{re.escape(words)}s?\b", str(plan.shown(other)).lower())]
    return hits[0] if hits else None


def called(names):
    """These names, and the last word of each: "the guests" are the Noble Guests"""
    return [*names, *(name.split()[-1] for name in names if len(name.split()) > 1 and name[-1].isalpha())]


def for_players(line):
    """Whether a sentence says that players can sit there"""
    return bool(re.match(r"\W*(?:the |all )?players?\b.*\bsit\b", line, re.I))


def settle(plan, area, wishes, placed=None):
    """Puts people into an area and lets them live there. plan: a plans.Plan, its files are changed. placed: a dict that gets {number of a wish: [the numbers of its people in the Creature List]}. -> [what is told], and the module needs the scripts that are in its files then"""
    if len(people := [wish for wish in wishes if wish.title != PLAYERS]) < len(wishes):
        told = settle(plan, area, people, placed) if people else []
        many = seats_for_players(plan, area)
        return told + [f"Players can sit on {many} chairs, with a click" if many else "NOT as said: no chair, stool or throne stands there on which a player could sit"]
    kept = plan.drv.check.kept
    root, kind = load_gff(kept[f"{area}.git"])
    creatures = list(root.get("Creature List", ()))
    seated = {str(value) for entry in creatures for name, value in variables_of(entry).items() if name.startswith("AU_AT")}
    moved = {n for wish in wishes for n in wish.entries}
    ruled = any(doing.trade_of(" ".join(name for name, *_ in names_in({"Creature List": [entry]}))) == "ruler" for n, entry in enumerate(creatures) if n not in moved)
    rows = [] if plan.land(area).set.interior else [(one["name"], ()) for one in plan.standing(area)]
    here = [word for word in dict.fromkeys(re.findall(rf"\b(?:{doing.WHERE}) the ([a-z]+)\b", " ".join(wish.who for wish in wishes).lower())) if rows and plan.called_so(area, word, rows)]
    parts = understood(wishes, called([*(name for name, *_ in names_in(root)), *(wish.title for wish in wishes if wish.title)]), ruled, here, [plan.shown(other) for other in plan.drv.areas() if other != area])
    old = {str(value) for n in moved for name, value in variables_of(creatures[n]).items() if name.startswith("AU_AT")}
    taken = [spot_of(thing) for name in ("Placeable List", "WaypointList") for thing in root.get(name, ()) if str(thing.get("Tag", "")) in seated - old]  # a chair, and the mark on a bed
    days, notes = located(plan, area, parts, [part.does.day for part in parts], moved, taken)
    nights, away = [None] * len(parts), {}
    for n, part in enumerate(parts):  # the night may be in another area
        if part.does.night:
            away.setdefault(elsewhere(plan, area, part.does.night) or area, []).append(n)
            if re.fullmatch(doing.FAR, part.does.night.what or "") and not elsewhere(plan, area, part.does.night) and part.does.night.what not in ("room", "hall", "bedroom", "kitchen") and not roomsense.numbers(part.does.night.what):
                notes.append(f"NOT as said: no area here is called {part.does.night.what!r}: {part.title} stays in this one at night")
    for other, those in away.items():
        inside = [part.does.night._replace(what="") if other != area or re.fullmatch(doing.FAR, part.does.night.what or "") and not roomsense.numbers(part.does.night.what) else part.does.night for part in (parts[n] for n in those)]
        found, more = located(plan, other, [parts[n]._replace(wish=parts[n].wish._replace(spots=())) for n in those], inside, moved if other == area else (), taken if other == area else ())
        notes += more
        for n, places in zip(those, found):
            nights[n] = (other, places)
    writer, told, talkers, lives = Writer(plan, area), [], {}, []
    used, ruler = set(), any(part.trade == "ruler" for part in parts) or ruled
    for n, part in enumerate(parts):
        fields = load_gff(kept.get(f"{part.wish.code}.utc") or found_file(f"{part.wish.code}.utc", plan.haks())[0])[0] if part.wish.code else None
        entries = list(part.wish.entries)
        for k, place in enumerate(days[n]):
            if place is None:
                continue
            lives.append((n, k, place, writer.somebody(fields) if fields else writer.known(entries[k]) if k < len(entries) else None))
    lives = [life for life in lives if life[3] is not None]
    for m, (n, k, place, entry) in enumerate(lives):
        if chatty(parts[n]):
            talkers[m] = (area, *(place.seat[:2] if place.seat else place[:2]))
    groups = groups_of(talkers)
    sizes = collections.Counter(groups.values())
    for m, (n, k, place, entry) in enumerate(lives):
        part = parts[n]
        says = list(part.does.says) or ([str(value) for name, value in variables_of(entry).items() if re.fullmatch(r"AU_SAY_\d+", name)] if part.wish.keeps else [])
        together = sizes[groups[m]] > 1 if m in groups else False
        if not says and chatty(part):
            common = not ruler and not re.search(MANNERED, part.wish.who, re.I)
            says = doing.lines_for(part.trade or "guest", 4, f"{part.title}{k}", used, common)
        says += [line for word, line in (("laugh", "*laughs*"), ("drink", "*raises a cup*"), ("cheer", "*cheers*")) if (word in part.does.also or part.does.day and part.does.day.do == word and says) and line not in says]
        night = nights[n] and (nights[n][0], nights[n][1][k % len(nights[n][1])]) if nights[n] and nights[n][1] else None
        writer.live(entry, part, place, night if night and night[1] else None, says, f"talk{groups[m]}" if together else "", 12 if together else 30)
    if placed is not None:
        for n, _, _, entry in lives:
            placed.setdefault(n, []).append(next(k for k, one in enumerate(writer.git(area)["Creature List"]) if one is entry))
    writer.done()
    for n, part in enumerate(parts):
        its = [place for place in days[n] if place]
        if not its:
            continue
        ways = collections.Counter(place.at for place in its)
        do = "dead" if part.does.day and part.does.day.dead else part.does.day.do if part.does.day else ""
        do = do if do != "sit" or any(place.seat for place in its) else "low" if its[0].low else "stand"
        spots = ", ".join(f"({x:.1f}, {y:.1f})" for x, y, *_ in ((place.seat or place) for place in its[:12]))
        line = f"{part.title}: {f'{len(its)}, ' if len(its) > 1 else ''}{SAYS.get(do, do or 'stand')} {', '.join(f'{many} {at}' if len(ways) > 1 else at for at, many in ways.items())}, {spots}"
        line += "".join(f", {word}" for word in part.does.also) + (f", says {len(part.does.says)} line{'s' * (len(part.does.says) > 1)}" if part.does.says else "")
        if do == "patrol" and its[0].stations:
            line += f", by {len(its[0].stations)} waypoints"
        if nights[n]:
            line += f"; at night {SAYS.get(part.does.night.do, part.does.night.do)}{f' in {plan.shown(nights[n][0])}' if nights[n][0] != area else ''} {next((place.at for place in nights[n][1] if place), '')}".rstrip()
        told.append(line)
        notes += [better for one in BETTER if part.does.day and not (do == "play" and its[0].seat) and (better := one(do, part.wish.who, part.title))]  # the movement for a lute is none for a piano
    return told + [*dict.fromkeys(notes)] + writer.notes


BETTER = Hook("living.BETTER", within="make_person")  # of libraries that can do more of what somebody does than the game: better(what they do, a word of doing.py, the sentence about them, their name) -> a line about it, or ""


SAYS = {"low": "sit on the ground", "sit": "sit", "talk": "talk", "dance": "dance", "spar": "fight for practice", "guard": "stand guard", "patrol": "patrol", "work": "work", "sweep": "sweep", "pray": "pray", "worship": "worship", "read": "read", "play": "make music", "beg": "beg", "rest": "sit on the floor", "sleep": "sleep", "dead": "lie dead", "sway": "sway like a drunk"}


def of_a_kind(wish):
    """Whether more like this one may come from the palette, also by hand: two guards, or "a guard". Sir Roland has a name of his own, and is there once"""
    return not wish.entries and (wish.many > 1 or bool(re.search(rf"\b(?:an?|another|one)\b[^,:;]*\b{re.escape(wish.title)}", wish.who, re.I)))


class Writer:
    """Writes people, their seats, waypoints and scripts into the files of a plan"""
    def __init__(self, plan, area):
        self.plan, self.area, self.open, self.notes, self.needs, self.seats = plan, area, {}, [], set(), {}
        self.tags = collections.Counter()  # of all creatures of the module
        self.marks = set()  # of all waypoints and things
        for name, data in plan.drv.check.kept.items():
            if name.endswith(".git"):
                root = load_gff(data)[0]
                self.tags.update(str(entry.get("Tag", "")) for entry in root.get("Creature List", ()))
                self.marks |= {str(entry.get("Tag", "")) for key in ("Placeable List", "WaypointList") for entry in root.get(key, ())}

    def git(self, area):
        if area not in self.open:
            self.open[area] = load_gff(self.plan.drv.check.kept[f"{area}.git"])
            for key in ("Creature List", "Placeable List", "WaypointList"):
                self.open[area][0][key] = gff.List(self.open[area][0].get(key, ()))
        return self.open[area][0]

    def mark(self, start):
        n = next(n for n in range(1, 10 ** 6) if f"{start}_{n}" not in self.marks)
        self.marks.add(f"{start}_{n}")
        return f"{start}_{n}"

    def somebody(self, fields):
        those = self.git(self.area)["Creature List"]
        entry = gff.Struct(4, **{name: value for name, value in (fields | own_face(those, fields, self.plan.haks(), self.plan.drv.check.kept)).items() if name not in whole.ONLY_BLUEPRINT})  # what they wear is only a name in here: the engine makes it whole, see whole.py
        those.append(entry)
        self.tags[str(entry.get("Tag", ""))] += 1
        return entry

    def known(self, number):
        return self.git(self.area)["Creature List"][number]

    def own_tag(self, entry, always=False):
        """The game finds the waypoints of somebody by the tag, so two with one tag would share them. always: not the tag of the palette either, for the next one from there has it, too"""
        tag = str(entry.get("Tag", ""))
        if self.tags[tag] > 1 or not tag or always:
            self.tags[tag] -= 1
            base = re.sub(r"\W", "_", tag or "Somebody")[:24]
            tag = next(f"{base}_{n}" for n in range(1, 10 ** 6) if not self.tags[f"{base}_{n}"])
            self.tags[tag] += 1
            entry["Tag"] = gff.CExoString(tag)
        return tag

    def cleared(self, entry):
        """Takes away what an earlier call made for somebody: seats that nobody sees, spots, and waypoints under this tag"""
        tag, had = str(entry.get("Tag", "")), variables_of(entry)
        marks = {str(had[name]) for name in ("AU_AT", "AU_AT_N") if name in had}
        its = re.compile(rf"(?:(?:WP|WN)_{re.escape(tag)}_\d\d|(?:POST|NIGHT)_{re.escape(tag)})")
        for area in [self.area] if self.tags[tag] > 1 else self.plan.drv.areas() if marks or f"POST_{tag}" in self.marks or f"WP_{tag}_01" in self.marks else ():
            root = self.git(area)
            root["WaypointList"] = gff.List([one for one in root["WaypointList"] if not (str(one["Tag"]) in marks or self.tags[tag] == 1 and its.fullmatch(str(one["Tag"])))])
            root["Placeable List"] = gff.List([one for one in root["Placeable List"] if not (str(one["Tag"]) in marks and str(one.get("TemplateResRef", "")).lower() == "plc_invisobj")])

    def seat(self, area, place):
        """The tag of the seat, which is made fit for it"""
        root, seat = self.git(area), place.seat
        key = area, round(seat.x, 2), round(seat.y, 2)
        if key in self.seats:
            return self.seats[key]
        if seat.whole and seat.number is not None:
            entry = min(root["Placeable List"], key=lambda one: math.dist(spot_of(one), self.spot_as_saved(seat)))
            store = furniture.Store(self.plan.haks(), self.plan.drv.check.kept)
            if placed.plain(entry, store) or str(entry.get("OnUsed") or "").lower() == SIT:
                tag = str(entry.get("Tag", ""))
                if not tag.startswith(SEAT):
                    tag = self.mark(SEAT)
                    entry["Tag"] = gff.CExoString(tag)
                can_be_sat_on(entry)
                self.seats[key] = tag
                return tag
        tag, thing = self.mark(SEAT), seat.thing
        ground = self.ground(area).up(*place[:2])  # the floor beside it: at a booth of a tavern the walk map has the tabletop over the bench, and who sat there had their feet on the table
        root["Placeable List"].append(unseen_seat(tag, seat, thing.floor if thing is not None else ground or 0.0, self.plan.haks()))
        self.seats[key] = tag
        return tag

    @staticmethod
    def spot_as_saved(seat):
        told = seat.thing.told()  # its spot in the file, which isn't always its middle
        return told["x"], told["y"]

    def ground(self, area):
        return walk.Walk(self.plan.drv.check.kept[f"{area}.are"], self.plan.tileset(area), self.plan.haks())

    def goal(self, area, place, entry, act, home):
        """(the tag of where it is done, meters above the floor). home: it stands there already"""
        if place.seat:
            return self.seat(area, place), 0.0
        if place.bed:
            x, y, turn, up = place.bed
        elif home or act.do in doing.WALKS:
            return "", 0.0
        else:
            (x, y, turn), up = place[:3], 0.0
        tag = self.mark(SPOT)
        self.git(area)["WaypointList"].append(waypoint(tag, x, y, self.ground(area).up(x, y) or 0.0, turn, {}, "Bed" if place.bed else "Spot"))
        return tag, up

    def live(self, entry, part, place, night, says, group, every):
        """All that one of them needs. night: (area, Place) or None. How they react stays as it is"""
        for area, its in ((self.area, place), *([night] if night else ())):
            if its.cage:
                self.git(area)["Placeable List"] = cages.opened(self.git(area)["Placeable List"], its.cage, self.plan.haks())
        held = wiring.off(entry)
        self.does(entry, part, place, night, says, group, every)
        if held:
            wiring.on(entry, held)
            self.needs |= wiring.scripts(entry)

    def does(self, entry, part, place, night, says, group, every):
        ground = self.ground(self.area)
        self.cleared(entry)
        stood(entry, place.x, place.y, ground.up(place.x, place.y) or 0.0, place.turn)
        lifted(entry, place.up)
        if not part.does.day and not says and not night:
            return
        act = part.does.day or doing.Act("stand")
        if act.do == "play" and place.seat:  # at the keys of an organ
            act = act._replace(do="sit")
        if act.do == "sit" and not place.seat:
            act = act._replace(do="rest" if place.low else "talk" if says else "stand")
        walks = act.do in doing.WALKS or night and part.does.night.do in doing.WALKS
        tag, high = self.own_tag(entry, of_a_kind(part.wish) and (part.wish.many > 1 or walks)), lambda area, x, y: self.ground(area).up(x, y) or 0.0
        spot = lambda area, one: {"x": one[0], "y": one[1], "z": high(area, *one[:2]), "turn": one[2]}
        at, up = self.goal(self.area, place, entry, act, True)
        later, at_night = part.does.night, ""
        if night:
            if later.do == "play" and night[1].seat:
                later = later._replace(do="sit")
            if later.do == "sit" and not night[1].seat:
                later = later._replace(do="stand")
            at_night, up_night = self.goal(night[0], night[1], entry, later, False)
            up = up_night or up
            if not at and act.do not in doing.WALKS:  # to come back in the morning, maybe from another area
                at = self.goal(self.area, place, entry, act, False)[0]
        life = doing.applied(tag, "dead" if act.dead else act.do, later.do if night else None, at, at_night, post=spot(self.area, place), post_night=night and spot(night[0], night[1]), route=[spot(self.area, one) for one in place.stations],
                             route_night=[spot(night[0], one) for one in night[1].stations] if night else (), says=says, group=group, trade=part.trade, every=every, before=entry, up=up, goal=act.what or "")
        with_variables(entry, life.variables, lambda name: doing.OURS.fullmatch(name) or name == "NW_GENERIC_MASTER" and life.variables == {})
        for field in ("ScriptHeartbeat", "ScriptDialogue"):
            if field in life.scripts:
                entry[field] = gff.ResRef(life.scripts[field])
            elif str(entry.get(field) or "").startswith("au_"):  # it no longer needs that one
                entry[field] = gff.ResRef({"ScriptHeartbeat": "nw_c2_default1", "ScriptDialogue": "nw_c2_default4"}[field])
        for one in life.waypoints:
            in_area = night[0] if night and one["tag"].startswith(("WN_", "NIGHT_")) or night and act.do not in doing.WALKS else self.area
            self.git(in_area)["WaypointList"].append(waypoint(one["tag"], one["x"], one["y"], one["z"], one["turn"], one["variables"]))
        self.needs |= set(life.needs)

    def done(self):
        for area, (root, kind) in self.open.items():
            self.plan.drv.check.kept[f"{area}.git"] = packed(root, kind)
        if self.needs:
            self.plan.drv.check.kept |= doing.script_files(sorted(self.needs))


def seats_for_players(plan, area, most=MOST_SEATS):
    """Lets players sit on the chairs of an area, too -> how many of them there are, with those on which they could already"""
    kept, store, many = plan.drv.check.kept, furniture.Store(plan.haks(), plan.drv.check.kept), 0
    root, kind = load_gff(kept[f"{area}.git"])
    for entry in root.get("Placeable List", ()):
        code = str(entry.get("TemplateResRef", "")).lower()
        if str(entry.get("OnUsed") or "").lower() == SIT and code != "plc_invisobj":
            many += 1
        elif many < most and furniture.ROLE_OF.get(code) in ("chair", "stool", "armchair", "throne") and code not in furniture.BACK and placed.plain(entry, store):
            can_be_sat_on(entry)
            many += 1
    if many:
        kept[f"{area}.git"] = packed(root, kind)
    return many


# ---- doors that lead nowhere --------------------------------------------------------------------------------
def leads_on(ground, door, room=24.0, around=12.0):
    """Whether there is a room on both sides of a door, so many m2 at least: up to 20 lie behind many a way out and at the foot of stairs, and a bedroom of one tile has 36. A nook is none either: behind the
    door of many a house one can't go straight on, and gets out beside it, so many meters on foot from the front of the door"""
    (x, y), way = spot_of(door), float(door.get("Bearing", 0)) - math.pi / 2
    ahead = math.cos(way), math.sin(way)
    before = lambda far: (x + far * ahead[0], y + far * ahead[1])
    free = lambda a, b: ground.up(a, b, free=True) is not None
    middle = lambda cell: (cell[0] / 2 + 0.25, cell[1] / 2 + 0.25)  # of half a meter. Never on the seam of two tiles, where many a floor has a gap
    begin = {sign: next((cell for far in (1.0, 1.5, 2.0) if free(*middle(cell := tuple(math.floor(v * 2) for v in before(sign * far))))), None) for sign in (1, -1)}

    def side(cell):
        """(on which side of the door a cell lies, how far beside it)"""
        dx, dy = (a - b for a, b in zip(middle(cell), (x, y)))
        return dx * ahead[0] + dy * ahead[1] > 0, abs(dy * ahead[0] - dx * ahead[1])

    def beyond(sign):
        nook = not all(free(*before(sign * far)) for far in (2.5, 3.0, 3.5, 4.0))
        todo, steps = [begin[sign]], {begin[sign]: 0}
        for a, b in todo:  # it grows meanwhile
            if nook and (a, b) == begin[-sign]:
                return False
            if len(todo) >= room * 4 and not (nook and steps[a, b] < around * 2):
                break
            here, beside = side((a, b))
            for near in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                there, off = side(near)
                if near not in steps and not (here != there and min(off, beside) < 2.5) and free(*middle(near)):  # nobody goes through the door itself
                    steps[near] = steps[a, b] + 1
                    todo.append(near)
        return len(todo) >= room * 4
    return None not in begin.values() and beyond(1) and beyond(-1)


def doors(plan, area, before=None):
    """Locks the doors of an area that lead nowhere, and opens those again that were locked for that and are linked now -> ([the barred ones: (tag, x, y)], [those that are open again]).
    before: the files of the module as they were. A door that hung there already stays as its owner has it"""
    kept = plan.drv.check.kept
    root, kind = load_gff(kept[f"{area}.git"])
    if not root.get("Door List"):
        return [], []
    goals = collections.Counter(str(one.get("LinkedTo") or "") for name, data in kept.items() if name.endswith(".git") for key in ("Door List", "TriggerList") for one in load_gff(data)[0].get(key, ()) if int(one.get("LinkedToFlags", 0)) == 1)
    old = [spot_of(door) for door in load_gff(before[f"{area}.git"])[0].get("Door List", ())] if before and f"{area}.git" in before else []
    barred, free = [], []
    try:
        ground = walk.Walk(kept[f"{area}.are"], plan.tileset(area), plan.haks())
    except (ValueError, OSError):  # its tileset is in no hak that is there, so nobody can tell what lies behind a door: none is locked for it, and the change itself goes on
        ground = None
    for door in root["Door List"]:
        tag, had = str(door.get("Tag", "")), variables_of(door)
        linked = bool(str(door.get("LinkedTo") or "")) or goals[tag] > 0 and sum(str(other.get("Tag", "")) == tag for other in root["Door List"]) == 1
        if "AU_BARRED" in had:
            if linked:
                door["Locked"], door["KeyRequired"], door["Plot"] = (gff.Byte(int(value)) for value in str(had.get("AU_WAS") or "0,0,0").split(","))
                door["OnFailToOpen"] = gff.ResRef("")
                with_variables(door, {}, lambda name: name in ("AU_BARRED", "AU_WAS", "AU_TEXT"))
                free.append((tag, *spot_of(door)))
            continue
        own = any(str(door.get(name) or "") for name in ("Conversation", "OnClick", "OnOpen", "OnFailToOpen", "OnUnlock", "KeyName"))
        if not ground or linked or own or int(door.get("Locked", 0)) or any(math.dist(spot_of(door), spot) < 0.3 for spot in old) or leads_on(ground, door):
            continue
        with_variables(door, {"AU_BARRED": 1, "AU_WAS": ",".join(str(int(door.get(name, 0))) for name in ("Locked", "KeyRequired", "Plot")), "AU_TEXT": BARRED})
        door["Locked"] = door["KeyRequired"] = door["Plot"] = gff.Byte(1)
        door["OnFailToOpen"] = gff.ResRef("au_barred")
        barred.append((tag, *spot_of(door)))
    if barred or free:
        kept[f"{area}.git"] = packed(root, kind)
    if barred:
        kept |= doing.script_files(["au_barred"])
    return barred, free


def barred_in(files, area):
    """Whether a door there is locked because it led nowhere"""
    return b"AU_BARRED" in files.get(f"{area}.git", b"")


def loose_ends(files):
    """shelf.LOOSE: people who say nothing when a player clicks on them, and doors that lead nowhere yet, area by area"""
    mute, shut = [], []
    for area in sorted(name[:-4] for name in files if name.endswith(".git") and f"{name[:-4]}.are" in files):
        if many := len(speaking.silent(files, area)):
            mute.append(f"{many} in {parcel.title(files[f'{area}.are']) or area}")
        if barred_in(files, area) and (many := sum("AU_BARRED" in variables_of(door) for door in load_gff(files[f"{area}.git"])[0].get("Door List", ()))):
            shut.append(f"{many} in {parcel.title(files[f'{area}.are']) or area}")
    return [*([f"people who say nothing: {', '.join(mute[:8])}{f' and {len(mute) - 8} more areas' * (len(mute) > 8)}"] if mute else []),
            *([f"doors that are locked because they lead nowhere yet: {', '.join(shut[:8])}{f' and {len(shut) - 8} more areas' * (len(shut) > 8)}"] if shut else [])]


def in_the_air(files, haks, area, wish=""):
    """tilesense.REMARKS: who was put on a stage that somebody has moved, changed or taken away since"""
    if b"AU_HIGH" not in (files.get(f"{area}.git") or b""):
        return []
    git, store = bytes(files[f"{area}.git"]), furniture.Store(haks, files)
    ground = walk.Walk(files[f"{area}.are"], plans.Plan(files, haks).tileset(area), haks)
    stages, those = company.stages_in(git, company.there(git, ground, store)[0], store), {}
    for entry in load_gff(git)[0].get("Creature List", ()):
        if not (up := float(variables_of(entry).get("AU_HIGH", 0) or 0)):
            continue
        if abs(up - (boards := company.boards_at(stages, *spot_of(entry)))) > 0.1:
            said = f"{next(iter(full_names(entry)), '') or str(entry.get('Tag', ''))} at ({', '.join(f'{v:.1f}' for v in spot_of(entry))})"
            those.setdefault((round(up, 1), boards), []).append(said)
    return [(3, f"{', '.join(names)}: {up:.1f} m above the ground, and {f'the stage below is {boards:.1f} m high now' if boards else 'no stage is below any more'}. make_person with \"... stands on the stage\" puts them on it, any other place back on the ground")
            for (up, boards), names in those.items()]


def told_of_doors(barred, free, shown=""):
    """The same in words -> [lines]"""
    where_ = lambda some: ", ".join(f"{tag} at ({x:.1f}, {y:.1f})" for tag, x, y in some[:8]) + (f" and {len(some) - 8} more" if len(some) > 8 else "")
    here = f" in {shown}" if shown else ""
    return ([f"{len(barred)} door{'s' * (len(barred) > 1)}{here} lead{'s' * (len(barred) == 1)} nowhere yet, so {'they are' if len(barred) > 1 else 'it is'} locked and say{'s' * (len(barred) == 1)} \"{BARRED}\": {where_(barred)}. "
             "new_area(inside_of=...) builds what is behind, link_areas joins two; both unlock them."] if barred else []) + ([f"Unlocked again, for it leads somewhere now: {where_(free)}"] if free else [])


# ---- what the engine calls and hands over ------------------------------------------------------------------
POSES = {"sit": "sit", "talk": "tlknorm", "listen": "listen", "dance": "victoryfr", "spar": "nwslashl", "drink": "drink", "work": "getmid", "sweep": "getlow", "pray": "meditate", "worship": "worship", "sleep": "deadbck", "dead": "deadbck", "rest": "sitcrossps",
         "read": "read", "play": "tlklaugh", "laugh": "tlklaugh", "beg": "tlkplead", "cheer": "victoryfr", "sway": "pausepsn"}  # the movement in the models that shows what doing.py lets somebody do


def pose_of(entry, things=()):
    """How somebody who was placed is seen by day: (the name of a movement or "", the thing they sit on, where they lie, or None). things: the placeables and waypoints of the area"""
    has = {str(one["Name"]): str(one["Value"]) for one in entry.get("VarTable") or ()}
    seat = next((thing for thing in things if str(thing.get("Tag", "")) == has["AU_AT"]), None) if has.get("AU_DO") == "sit" and has.get("AU_AT") else None
    if own := doing.own_movement(has.get("AU_DO")):
        return own[0], None
    if has.get("AU_DO") in ("sleep", "dead") and (mark := next((one for one in things if str(one.get("Tag", "")) == has.get("AU_AT") and "XPosition" in one), None)):  # they stand beside the bed, and au_life lays them into it
        turn = math.atan2(float(mark.get("YOrientation", 1)), float(mark.get("XOrientation", 0))) - 1.5 * math.pi
        return POSES["sleep"], {"X": mark["XPosition"], "Y": mark["YPosition"], "Z": float(mark.get("ZPosition", 0)) + float(has.get("AU_UP") or 0), "Bearing": turn}
    if has.get("AU_DO") == "spar" and any(getattr(one, "struct_id", 0) == 16 for one in entry.get("Equip_ItemList") or ()):  # with what is in the right hand
        return "1hslashl", None
    return ("" if has.get("AU_DO") == "sit" and seat is None else POSES.get(has.get("AU_DO", ""), "")), seat


def lived(work, area, wishes):
    """People of an area of the open module get their places and what they do. work: a jobs.Jobs -> [what is told]"""
    plan = work.plan()
    said = settle(plan, area, wishes)
    return said + work.brought(plan, area)


def unbarred(work, *areas):
    """Opens doors of the open module that were locked because they led nowhere, once they are linked -> [what is told]"""
    those, before = {work.area(area) for area in areas}, work.drv.check.files()
    if not any(barred_in(before, area) for area in those):
        return []
    plan = work.plan()
    said = [line for area in those for line in told_of_doors([], doors(plan, area, before)[1])]
    return said + work.brought(plan) if said else []



def finish(plan, area, before):
    """jobs.FINISHES: doors that lead nowhere are locked"""
    return told_of_doors(*doors(plan, area, before), plan.shown(area))


def heard(lines, name, files, home, others, together=None):
    """shelf.Life.heard: what the people of these sentences shall do"""
    split, out, lives, known, before = whereto.apart(lines, together), [], {}, [], []
    if name and len(lines) == 1 < len(split) and ":" not in split[0]:
        split[0] = f"{name}: {split[0]}"
    for n, line in enumerate(split):
        if for_players(line):
            known.append((home, Wish(line, title=PLAYERS)))
            continue
        said = f"{name} {line}" if name and len(split) == 1 else line
        if there := next(((its, wish[0]) for its in [home, *others] if (wish := there_already(files, its, [said], its == home))), None):
            known.append(there)
            continue
        rest, does, reacts = read(line, [*known_in(files, home), *before, *(word for k, other in enumerate(split) if k != n and not for_players(other) for word in spoken_of(other))], [title for its, title in titles(files).items() if its != home])
        before += together.names_of(line) if together else []  # "a jester dances before the king", of whom the same text tells
        usual = doing.usual(doing.trade_of(rest) or doing.trade_of(name))
        if does.day and (does.day.do or usual or does.day.what and (does.day.how in ("behind", "in front of", "before") or doing.is_ground(does.day.what) or does.day.how in cages.INTO and cages.HOLDS.search(does.day.what))) or does.night or does.also or does.says or reacts:
            lives[len(out)], line = Wish(line), free_hands(rest, does)
        elif says := speaks_to(line, [other for other in split if other is not line]):  # the captain at the fire gave orders, and the messenger who got them stood across the forest
            lives[len(out)] = Wish(f"{line.rstrip(' .,')} stands beside the {says[0]}") if says[1] else Wish(line, title=USUAL)
        elif usual or any(re.search(rf"\b(?:{doing.WHERE})\s+(?:the\s+)?{re.escape(word)}\b", other, re.I) for word in spoken_of(line) for other in split if other is not line):  # what they do was not said. If no place is said either, they get the one that belongs to them
            lives[len(out)] = Wish(line, title=USUAL)
        out.append(line)
    return out, lives, known


def speaks_to(line, others):
    """-> (what the one is called who talks to whoever this line is about, whether that one has a place for it), or None if nobody does"""
    its = spoken_of(line)
    for other in others if its else ():
        rest, does = doing.understood(other)
        if (day := does.day) and day.do == "talk" and day.to in its and (name := spoken_of(rest)):
            return name[0], bool(day.what and day.what != day.to)
    return None


def free_hands(who, does):
    """Who somebody is, and that they have no weapon if they make music: the rapier of a bard was in the hand that plays the lute"""
    plays = does.day and does.day.do in ("play", "dance") and re.search(r"\b(?:bards?|troubadours?)\b", who, re.I)
    return f"{who.rstrip(' .,')} without a weapon" if plays and not re.search(rf"\b(?:{doing.ARMS})\b|\bweapons?\b|\barmed\b", who, re.I) else who


def without(line):
    """The sentence without what somebody does, or None if it makes nobody: "when it rains they go inside" """
    text, reacts = reacting.opened(line)
    if reacts and (not text or re.fullmatch(rf"{reacting.EVERY}|whoever keeps the shop", text.strip(" .,"), re.I)):
        return None
    rest, does = doing.understood(text)
    return free_hands(rest, does) or text
