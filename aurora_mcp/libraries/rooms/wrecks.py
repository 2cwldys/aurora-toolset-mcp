"""What happened to a room: "a tavern after a brawl", "a throne room in ruins", "the tables are overturned", "the throne lies broken". The furniture that stands there tips over as it would fall, or the broken
one of the game takes its place. What is broken and new is made by things/maker.py"""
import math
import re

import creatures
import demands
import furniture
import pieces
import ruined
from ablaze import apart, faces_of, in_room, those_of
from demands import MISSING, THERE, Demand
from jobs import COMPASS
from nwn import gff
from scenes import adjusted, sized
from shelf import MAKERS
from terrain import TILE, found_file

RUBBLE = ("x3_plc_rubble1", "x3_plc_rubble2", "x3_plc_rubble3", "nw_pl_rubble001")
TIPS = r"(?:arm ?)?chairs?|stools?|footstools?|tables?|desks?|bench(?:es)?|barrels?|kegs?|crates?|cabinets?|dressers?|candelabras?|braziers?|statues?|bookcases?|bookshel(?:f|ves)|lecterns?|urns?|vases?|weapon racks?"  # what falls over in a brawl, and isn't a part of the house
OVER = 50  # degrees: so far it has to lean to have fallen over
MOST = 14  # of them in one room
BRAWL, RUIN, LEFT = "after a brawl", "in ruins", "long abandoned"

FIGHT = r"(?:(?:an?|the)\s+)?(?:(?:great|wild|bloody|big|heavy|terrible|drunken|long|last|recent|bar|tavern)\s+)*(?:brawl|fight|battle|riot|raid|robbery|burglary|break-in|fisticuffs|attack)"
WAS = r"(?:(?:that|which)\s+)?(?:(?:is|lies|stands|was|has been|looks)\s+)?"
STATES = ((re.compile(rf"(?<=\w)[\s,]+(?P<does>{WAS}(?:shortly\s+|right\s+|just\s+)?after\s+{FIGHT})\b", re.I), BRAWL),
          (re.compile(rf"(?<=\w)[\s,]+(?P<does>{WAS}(?:(?:ransacked|looted|plundered|devastated|ravaged|vandali[sz]ed|trashed|turned upside down)(?:\s+by\s+(?:an?\s+|the\s+)?\w+)?))(?=\s*(?:$|[.,;:!?]|and\b))", re.I), BRAWL),
          (re.compile(rf"(?<=\w)[\s,]+(?P<does>{WAS}(?:half\s+|all\s+)?in\s+ruins)\b", re.I), RUIN))
INSIDE = ((re.compile(r"\b(?:ransacked|looted|plundered|devastated|ravaged|vandali[sz]ed|trashed)\b", re.I), BRAWL), (re.compile(r"\b(?:ruined|destroyed|crumbling|decayed|dilapidated|derelict)\b", re.I), RUIN),
          (re.compile(r"\b(?:abandoned|deserted|forsaken|long forgotten)\b", re.I), LEFT))  # "a ruined throne room" is called so
OUTSIDE = re.compile(r"\b(?:village|town|city|hamlet|camp|forest|meadow|farm|farmstead|castle|keep|fort|fortress|tower|bridge|road|street|harbou?r|ship|wagon|caravan|cart|field|garden|graveyard|cemetery)s?\b", re.I)

CALL = re.compile(rf"(?:the\s+(?:room|place|furniture)\s+(?P<state>{BRAWL}|{RUIN}|{LEFT})|(?P<many>the|all|one|{demands.NUMBER.pattern})\s+(?P<noun>[a-z][a-z -]*?)\s+(?P<how>overturned|broken))", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE: what happened to a room. A single thing that lies there is heard by things/toppled.py"""
    out = []
    for pattern, state in STATES:
        for hit in pattern.finditer(wish):
            begin = max((m.end() for m in re.finditer(r"[.;:!?\n]", wish[:hit.start()])), default=0)
            around = wish[begin:hit.start()] if wish[hit.start()] in " ," else wish[hit.end():hit.end() + 30]
            if not OUTSIDE.search(around):
                out.append(Demand(hit["does"], "thing", start=hit.start("does"), how=f'furnish(area="AREA", what="the room {state}")'))
    return out


def settles(wish, so_far=()):
    """demands.PLACED: "a ransacked library" is called so, and looks so"""
    out = [*so_far]
    for room in so_far:
        if room.kind == "room" and not OUTSIDE.search(room.words):
            out += [Demand(hit[0], "looks", about=room.words, start=room.start + hit.start(), how=f'furnish(area="AREA", what="the room {state}")', place=room.place)
                    for words, state in INSIDE if (hit := words.search(room.words))][:1]
    return out


# ---- what tips over -----------------------------------------------------------------------------
def leans(entry):
    return max(abs(v) for v in adjusted(entry).get("tilt", (0, 0, 0))[1:])


def is_wrecked(entry):
    return leans(entry) >= OVER or str(entry.get("TemplateResRef", "")).lower() in ruined.BROKEN or bool(re.match(r"(?:broken|overturned)\b", creatures.called(entry) or "", re.I))


def tipped(entry, haks, n):
    """-> (degrees, meters up) for the window Adjust Location: it was knocked over, falls over one of its edges until it rests, and lies on the floor and not in it"""
    faces = [("", None, [(p, (0, 0, 1), (0, 0)) for p in corners]) for _, corners in faces_of(entry, haks)]
    (x1, x2), (y1, y2), _ = ruined.room(faces)
    ways = [((0.0, -1.0), 1, 0), ((0.0, 1.0), -1, 0), ((1.0, 0.0), 0, 1), ((-1.0, 0.0), 0, -1)]
    ways = ways[:2] if x2 - x1 > 1.15 * (y2 - y1) else ways[2:] if y2 - y1 > 1.15 * (x2 - x1) else ways
    along, ahead, left = ways[n % len(ways)]
    far = ruined.falls(faces, along, 0.9)
    low = min(leaned(p, ahead * far, left * far)[2] for _, _, rows in faces for p, _, _ in rows)
    return [0, round(math.degrees(ahead * far), 1), round(math.degrees(left * far), 1)], round(-low, 2)


def leaned(p, a, b):
    """Where a corner is then, see stage.lowest"""
    x, y, z = p
    x, z = x * math.cos(b) + z * math.sin(b), z * math.cos(b) - x * math.sin(b)
    return x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)


# ---- all of it ----------------------------------------------------------------------------------
def untouched(files, area, entry):
    """Somebody sits on it or stands at it, or it does something: that one stays as it is"""
    here = demands.spot(entry)[:2]
    return any(math.dist(here, demands.spot(one)[:2]) < 0.9 for one in demands.opened(files[f"{area}.git"]).get("Creature List") or ()) or bool(entry.get("ItemList")) or bool(str(entry.get("Conversation", ""))) \
        or any(str(value) for name, value in entry.items() if name.startswith("On"))


def can_be_built(name):
    """Whether somebody makes such a thing from words"""
    return any(maker.claims("", f"a {name.lower()}", {}) for maker in MAKERS if maker.last)


def kind_of(store, entry):
    """What it is, in a word: as the furniture of a room is known, else by its name"""
    found = store.standing(entry)
    return found and found[1] or ruined.plain_name(creatures.called(entry) or "")


def ready(name, haks):
    """The broken ones that this game and its haks have for it. What is taken away and has none would be gone"""
    out = []
    for code in ruined.broken_one(name):
        try:
            out.append(found_file(f"{code}.utp", haks)[0] and code)
        except ValueError:
            continue
    return out


def chosen(those, state, name):
    """[(its entry, "overturned" or "broken")] after a brawl or in a ruin: some of them still stand. After a brawl that is one table with its chairs: somebody always goes on drinking. name: gives what one of them is"""
    its = lambda one, words: re.search(rf"\b(?:{words})s?\b", name(one), re.I)
    tables, seats = ([one for one in those if its(one, words)] for words in ("table", "chair|stool|bench"))
    if state == BRAWL and seats:
        near = lambda table: sorted(seats, key=lambda one: math.dist(demands.spot(one)[:2], demands.spot(table)[:2]))[:4]
        kept = min(tables, key=lambda table: sum(math.dist(demands.spot(one)[:2], demands.spot(table)[:2]) for one in near(table)[:2])) if len(tables) > 1 else None
        stays = [kept, *(one for one in near(kept) if math.dist(demands.spot(one)[:2], demands.spot(kept)[:2]) < 2.2)] if kept else seats[:2]
        those = [one for one in those if not any(one is other for other in stays)]
    how = {BRAWL: ("overturned", "broken", "overturned", ""), RUIN: ("broken", "overturned", ""), LEFT: ("", "", "overturned", "", "broken")}[state]
    return [(one, how[n % len(how)]) for n, one in enumerate(those) if how[n % len(how)]][:MOST]


def where_they_sat(plan, area, those, name):
    """Of several rooms the one with the most seats and tables: nobody fights in the bedrooms of an inn"""
    rooms = [set(tiles) for tiles, _ in plan.rooms_in(area).values()]
    inside = lambda one, tiles: tuple(int(v // TILE) for v in demands.spot(one)[:2]) in tiles
    counts = [sum(inside(one, tiles) and bool(re.search(r"chair|stool|bench|table", name(one), re.I)) for one in those) for tiles in rooms]
    return [one for one in those if inside(one, rooms[counts.index(max(counts))])] if any(counts) else those


def wrecked(plan, area, words, where=""):
    """What happened to what stands there -> [what is told], or None if the words say nothing of it"""
    if not (hit := CALL.fullmatch(words.strip(" .,!"))):
        return None
    files, state = plan.drv.check.files(), (hit["state"] or "").lower()
    every = [one for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or ()]
    store = furniture.Store(plan.haks(), plan.drv.check.kept)
    name, haks = lambda one: kind_of(store, one), tuple(plan.haks())
    if state:
        those = [one for one in every if re.search(rf"\b(?:{TIPS if state == BRAWL else TIPS + '|' + '|'.join(w for w, _ in ruined.INSTEAD)})\b", name(one), re.I) and not is_wrecked(one) and not untouched(files, area, one)]
        those = sorted(in_room(plan, area, those, where) if where else where_they_sat(plan, area, those, name) if state == BRAWL else those, key=lambda one: (round(demands.spot(one)[0]), round(demands.spot(one)[1])))
        todo = [(one, how if how == "overturned" or ready(name(one), haks) or can_be_built(name(one)) else "overturned") for one, how in chosen(those, state, name)]
    else:
        noun, how = hit["noun"].lower(), hit["how"].lower()
        those = [one for _, one in those_of(noun, files, [area]) if not one.get("Building")]
        if not those:
            raise ValueError(f"No {noun} in {plan.shown(area)}. Nothing was changed. For a new one: make_thing(what=\"{ruined.in_words(furniture.one_of(noun), 1, how)}\", area=\"{plan.shown(area)}\")")
        those = in_room(plan, area, those, where) if where else those
        many = 1 if hit["many"].lower() == "one" else MOST if hit["many"].lower() in ("the", "all") else demands.number(f"{hit['many']} {noun}", noun)
        todo = [(one, how) for one in sorted(those, key=is_wrecked)[:many] if not is_wrecked(one)]
    new, lost = changed(plan, area, todo, name)
    if new:
        plan.place(area, new)
    told = [f"{count} {how}" for how in ("overturned", "broken") if (count := sum(one == how for _, one in todo) - (len(lost) if how == "broken" else 0))]
    out = [f"OK, saved: {hit['noun'] or 'the furniture'} in {plan.shown(area)}: {' and '.join(told)}, at {'; '.join(f'{x:.4g}, {y:.4g}' for x, y, _ in (demands.spot(one) for one, _ in todo))}"] if told else []
    rest = []
    for name, entry in lost:  # the game has no broken one of these, so the library that makes things gets these words, as with what is left of a bridge
        x, y, _ = demands.spot(entry)
        rest.append(f"{ruined.in_words(furniture.one_of(name.lower()), 1, 'broken')} at {x:.4g}, {y:.4g} facing {looks_to(entry)}")
    if state in (RUIN, LEFT):
        out += strewn(plan, area, where, state)
    if rest:
        out.append(f"Not understood: {'; '.join(rest)}")
    return out or [f"{(hit['noun'] or 'Furniture').capitalize()} in {plan.shown(area)}: nothing there that could {'break' if state else 'be changed'}, or it is so already"]


def looks_to(entry):
    """The side to which something looks, in a word"""
    way = math.degrees(float(entry.get("Bearing", 0))) + 180  # the front of a model looks to the south
    return min(COMPASS, key=lambda side: abs((way - COMPASS[side] + 180) % 360 - 180))


def changed(plan, area, todo, called):
    """Tips over what shall lie there, and takes away what gets a broken one -> ([what place shall put there], [(its name, its entry)] of what has no broken one)"""
    files, haks = plan.drv.check.files(), tuple(plan.haks())
    root, kind, rows = pieces.listed(files, area, "Placeable List")
    gone, new, lost = [], [], []
    for n, (entry, how) in enumerate(todo):
        at = next(i for i, one in enumerate(rows) if demands.spot(one) == demands.spot(entry) and str(one.get("Tag")) == str(entry.get("Tag")) and i not in gone)
        name, (x, y, z) = called(rows[at]), demands.spot(rows[at])
        on_it = [one for one in rows if one is not rows[at] and 0.25 < demands.spot(one)[2] - z < 1.6 and math.dist(demands.spot(one)[:2], (x, y)) < 1.3]
        codes = ready(name, haks) if how == "broken" else ()
        if how == "overturned":
            tilt, up = tipped(rows[at], haks, n)
            rows[at]["Static"], rows[at]["VisTransformList"] = gff.Byte(0), sized(tilt, (0, 0, up), adjusted(rows[at]).get("scale", [1])[0])
        else:
            gone.append(at)
            if codes:
                new.append({"kind": "placeable", "what": codes[n % len(codes)], "x": round(x, 2), "y": round(y, 2), "facing": round((math.degrees(float(rows[at].get("Bearing", 0))) + 180) % 360)})
            else:
                lost.append((name, rows[at]))
        for k, one in enumerate(on_it):  # the jugs fall off the table
            far = 0.9 + 0.25 * (k % 3)
            side = 2.4 * k + n
            one |= {"X": gff.Float(x + far * math.cos(side)), "Y": gff.Float(y + far * math.sin(side)), "Z": gff.Float(z)}
    root["Placeable List"] = gff.List([one for i, one in enumerate(rows) if i not in gone])
    for name, data in pieces.files_with(files, area, root, kind).items():
        plan.drv.check.kept[name] = data
    return new, lost


def strewn(plan, area, where, state):
    """Rubble in a ruin, each far from the other: in each room, or in that one. Where only nobody lives any more there is less of it"""
    every, ground, new = plan.rooms_in(area), plan.ground(area), []
    found = plan.room_meant(area)(str(where)) if where else None
    for n in (found[0] if found else sorted(every, key=lambda n: -len(every[n][0]))[:4]):
        spots = apart([(x, y, 0.0) for x, y, *_ in ground.somewhere(60, 0.8, {*every[n][0]})], (1 if state == LEFT else 2) + min(3, len(every[n][0]) // (2 if state == LEFT else 1)))
        for k, (x, y, _) in enumerate(spots):
            new.append({"kind": "placeable", "what": RUBBLE[(n + k) % len(RUBBLE)], "x": x, "y": y, "facing": 80 * k + 30 * n})
    if new:
        plan.place(area, new)
    return [f"Rubble lies at {'; '.join(f'{x:.4g}, {y:.4g}' for x, y in ((one["x"], one["y"]) for one in new))}"] if new else []


def checks(demand, files, areas):
    """demands.CHECKS: whether it lies there, or is a broken one"""
    if demand.kind not in ("thing", "looks") or not (hit := re.search(rf'furnish\(area="[^"]*", what="{CALL.pattern}"', demand.how, re.I)):
        return None
    if hit["state"]:
        those = [one for area in areas for one in (demands.opened(files[f"{area}.git"]).get("Placeable List") or () if f"{area}.git" in files else ())]
        many = 2
    else:
        those, many = [one for _, one in those_of(hit["noun"].lower(), files, areas)], 1
        those += [one for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if str(one.get("TemplateResRef", "")).lower() in ruined.broken_one(furniture.one_of(hit["noun"].lower()))]
    have = sum(is_wrecked(one) for one in those)
    return (THERE, "") if have >= many else (MISSING, f"{hit['noun'] or 'nothing'} there {'is' if hit['state'] else 'not'} {'broken or overturned' if hit['state'] else hit['how']}")
